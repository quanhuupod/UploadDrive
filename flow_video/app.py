"""FlowVideo: giao diện web chạy trên máy (http://127.0.0.1:8765) để tạo video hàng loạt bằng Google Flow (nhiều tab)."""

import io
import json
import os
import socket
import subprocess
import sys
import threading
import time
import webbrowser
import zipfile
from pathlib import Path
from urllib.request import urlopen

from flask import Flask, abort, jsonify, request, send_file, send_from_directory

from flow_bot import FLOW_HOME, FlowBot, FlowError
from license import License
from runner import Runner, parse_projects
from store import Store

APP_NAME = "FlowVideo"
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}
PROJECT_MODES = ("manual", "auto", "shared")
DEFAULT_CONFIG = {
    "project_mode": "manual",   # manual: tự dán link project | auto: tool tự tạo | shared: chung 1 project
    "project_urls": [],         # manual: mỗi link = 1 tab; shared: dùng link đầu tiên
    "tabs": 3,                  # số tab cho chế độ auto / shared
    "submit_gap_seconds": 8,
    "outputs_per_prompt": 1,
    "timeout_seconds": 600,
    "settle_seconds": 30,
    "headless": False,
    "auto_project_urls": [],    # project tool tự tạo, nhớ để lần sau dùng lại
    "flow_defaults": {},        # cấu hình video Flow dùng lần trước, điền sẵn cho lần sau
    "drafts": {},               # prompt đang soạn ở khung "Tạo video mới" (giữ lại khi tắt tool)
}
FLOW_OPTIONS = {
    "mode": ("", "frames", "ingredients"),
    "aspect": ("", "9:16", "16:9"),
    "resolution": ("", "360p", "720p", "1080p"),
    "duration": (0, 4, 6, 8, 10),
    "count": (0, 1, 2, 3, 4),
}


def parse_flow_settings(raw):
    """Kiểm tra cấu hình video Flow gửi từ giao diện."""
    try:
        data = json.loads(raw) if isinstance(raw, str) else (raw or {})
        fs = {
            "mode": str(data.get("mode", "")),
            "aspect": str(data.get("aspect", "")),
            "model": str(data.get("model", "")).strip(),
            "resolution": str(data.get("resolution", "")),
            "duration": int(data.get("duration") or 0),
            "count": int(data.get("count") or 0),
        }
    except (TypeError, ValueError):
        abort(400, "Cấu hình video Flow không hợp lệ")
    for key, allowed in FLOW_OPTIONS.items():
        if fs[key] not in allowed:
            abort(400, f"Cấu hình video Flow không hợp lệ: {key}")
    return fs


def resource_dir():
    """Thư mục chứa index.html / selectors.json (bên trong exe khi đóng gói bằng PyInstaller)."""
    return Path(getattr(sys, "_MEIPASS", Path(__file__).parent))


def app_dir():
    """Thư mục lưu dữ liệu (%APPDATA%\\FlowVideo trên Windows)."""
    base = os.environ.get("APPDATA") or str(Path.home() / ".config")
    path = Path(base) / APP_NAME
    path.mkdir(parents=True, exist_ok=True)
    return path


DATA = app_dir()
CONFIG_FILE = DATA / "config.json"
USER_SELECTORS = DATA / "selectors.json"


def load_config():
    cfg = dict(DEFAULT_CONFIG)
    try:
        cfg.update(json.loads(CONFIG_FILE.read_text(encoding="utf-8")))
    except (OSError, ValueError):
        pass
    old = cfg.pop("project_url", "")  # cấu hình bản cũ chỉ có 1 link
    if old and old.rstrip("/") != FLOW_HOME and not cfg["project_urls"]:
        cfg["project_urls"] = [old]
    return cfg


def save_config(cfg):
    CONFIG_FILE.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")


def load_selectors():
    """Selectors do máy chủ bản quyền gửi xuống (bản trong exe chỉ để dự phòng),
    ghi đè bằng bản người dùng sửa trong thư mục dữ liệu (nếu có)."""
    sel = json.loads((resource_dir() / "selectors.json").read_text(encoding="utf-8"))
    if lic.selectors:
        sel.update(lic.selectors)
    try:
        sel.update(json.loads(USER_SELECTORS.read_text(encoding="utf-8")))
    except OSError:
        pass
    except ValueError as e:
        raise FlowError(f"File {USER_SELECTORS} bị sai định dạng JSON: {e}")
    return sel


def open_path(path):
    if sys.platform == "win32":
        os.startfile(path)
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path)])


lic = License(resource_dir() / "license.json", DATA / "license.dat")
store = Store(DATA)
bot = FlowBot(DATA / "chrome-profile", DATA / "debug", load_selectors)
runner = Runner(bot, store, load_config, save_config, load_selectors, allowed=lambda: lic.active)
app = Flask(__name__, static_folder=None)

# Khi chưa kích hoạt chỉ mở trang chính, trạng thái và các nút về bản quyền.
UNLOCKED_PATHS = {"/", "/api/state", "/api/license/check", "/api/quit"}


@app.before_request
def require_license():
    if request.path not in UNLOCKED_PATHS and not lic.active:
        return jsonify(error="Tool chưa được kích hoạt bản quyền", locked=True), 403


@app.post("/api/license/check")
def license_check():
    lic.wake.set()  # luồng bản quyền hỏi máy chủ ngay
    return jsonify(ok=True)


def project_names(cfg=None):
    """Tên các project gán được cho ảnh (chỉ chế độ tự dán link)."""
    cfg = cfg or load_config()
    if cfg["project_mode"] != "manual":
        return []
    return [name for name, _ in parse_projects(cfg["project_urls"])]


def check_project(name):
    if name and name not in project_names():
        abort(400, f"Không có project \"{name}\" trong Cài đặt")
    return name


def video_download_name(job, ver, index):
    stem = Path(job["image_name"]).stem
    suffix = f"_{index}" if len(ver["videos"]) > 1 else ""
    return f"{stem}_v{ver['n']}{suffix}.mp4"


@app.get("/")
def index():
    return send_from_directory(resource_dir() / "static", "index.html")


@app.get("/api/state")
def state():
    return jsonify(
        jobs=store.snapshot(),
        config=load_config(),
        projects=project_names(),
        login_window_open=bot.login_window_open(),
        paused=runner.paused,
        runner_status=runner.status,
        license=lic.info(),
    )


@app.post("/api/jobs")
def create_jobs():
    files = request.files.getlist("images")
    prompts = request.form.getlist("prompts")
    projects = request.form.getlist("projects") or [""] * len(files)
    if not files:
        abort(400, "Chưa chọn ảnh")
    if len(prompts) != len(files) or not all(p.strip() for p in prompts):
        abort(400, "Mỗi ảnh cần có prompt")
    if len(projects) != len(files):
        abort(400, "Thiếu thông tin project cho ảnh")
    flow = parse_flow_settings(request.form.get("flow", "{}"))
    for f, project in zip(files, projects):
        if Path(f.filename).suffix.lower() not in IMAGE_EXTS:
            abort(400, f"File không phải ảnh: {f.filename}")
        check_project(project)
    created = []
    for f, prompt, project in zip(files, prompts, projects):
        job = store.add_job(Path(f.filename).name, f.read(), prompt.strip(), project, flow)
        store.add_version(job["id"])
        created.append(job["id"])
    cfg = load_config()
    cfg["flow_defaults"] = flow
    save_config(cfg)
    return jsonify(created=created)


@app.post("/api/jobs/<job_id>/recreate")
def recreate(job_id):
    body = request.get_json(silent=True) or {}
    prompt, project = body.get("prompt"), body.get("project")
    if prompt is not None and not prompt.strip():
        abort(400, "Prompt trống")
    if project is not None:
        check_project(project)
    flow = parse_flow_settings(body["flow"]) if "flow" in body else None
    ver = store.add_version(job_id, prompt.strip() if prompt else None, project, flow)
    if not ver:
        abort(404)
    return jsonify(version=ver)


@app.post("/api/jobs/<job_id>/versions/<ver_id>/cancel")
def cancel(job_id, ver_id):
    _, ver = store.get_version(job_id, ver_id)
    if ver and ver["status"] == "queued":
        store.update_version(job_id, ver_id, status="cancelled")
    return jsonify(ok=True)


@app.post("/api/jobs/<job_id>/delete")
def delete(job_id):
    job = store.get(job_id)
    if job and any(v["status"] == "running" for v in job["versions"]):
        abort(409, "Video đang được tạo, chờ xong rồi xoá")
    store.delete_job(job_id)
    return jsonify(ok=True)


@app.post("/api/jobs/delete")
def delete_many():
    """Xoá nhiều ảnh một lúc; ảnh đang tạo video thì bỏ qua."""
    skipped = 0
    for job_id in (request.get_json(silent=True) or {}).get("ids", []):
        job = store.get(job_id)
        if job and any(v["status"] == "running" for v in job["versions"]):
            skipped += 1
        elif job:
            store.delete_job(job_id)
    return jsonify(skipped=skipped)


@app.post("/api/jobs/set-project")
def set_project_many():
    """Chuyển nhiều ảnh sang 1 project: lần chờ tiếp theo / Re-create chạy ở project mới."""
    body = request.get_json(silent=True) or {}
    project = check_project(str(body.get("project", "")))
    changed = running = 0
    for job_id in body.get("ids", []):
        job = store.get(job_id)
        if not job:
            continue
        store.set_project(job_id, project)
        changed += 1
        running += any(v["status"] == "running" for v in job["versions"])
    return jsonify(changed=changed, running=running)


@app.post("/api/drafts")
def save_drafts():
    """Lưu prompt đang soạn (prompt chung, ô dán nhiều prompt, kiểu prompt) để mở lại tool vẫn còn."""
    body = request.get_json(silent=True) or {}
    cfg = load_config()
    drafts = dict(cfg.get("drafts") or {})
    for key in ("prompt_all", "bulk_prompts", "prompt_mode"):
        if key in body:
            drafts[key] = str(body[key])[:20000]
    cfg["drafts"] = drafts
    save_config(cfg)
    return jsonify(ok=True)


@app.post("/api/runner/<action>")
def runner_control(action):
    if action == "pause":
        runner.paused = True
    elif action == "resume":
        # Tiếp tục sau Tạm dừng, và chạy lại các ảnh bị huỷ bởi nút Dừng.
        runner.paused = False
        return jsonify(paused=False, resumed=store.resume_stopped())
    elif action == "stop":
        # Huỷ hàng chờ; video đang tạo dở trên Flow vẫn được chờ và tải về (lượt tạo đã bị trừ).
        cancelled = store.cancel_queued()
        runner.paused = False
        return jsonify(cancelled=cancelled)
    else:
        abort(404)
    return jsonify(paused=runner.paused)


@app.post("/api/debug-snapshot")
def debug_snapshot():
    runner.snapshot_requested = True  # luồng chạy nền chụp ở vòng lặp tới (driver Selenium không dùng chung luồng)
    return jsonify(ok=True)


@app.get("/media/images/<name>")
def media_image(name):
    return send_from_directory(store.images_dir, name)


@app.get("/media/videos/<job_id>/<ver_id>/<int:index>")
def media_video(job_id, ver_id, index):
    job, ver = store.get_version(job_id, ver_id)
    if not ver or index >= len(ver["videos"]):
        abort(404)
    return send_from_directory(
        store.videos_dir,
        ver["videos"][index],
        as_attachment=request.args.get("dl") == "1",
        download_name=video_download_name(job, ver, index + 1),
    )


@app.get("/api/download-all")
def download_all():
    """Zip video của bản mới nhất đã xong của mỗi ảnh (?all=1 để lấy mọi bản)."""
    take_all = request.args.get("all") == "1"
    buf = io.BytesIO()
    count = 0
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as zf:
        for job in store.snapshot():
            done = [v for v in job["versions"] if v["status"] == "done"]
            for ver in done if take_all else done[-1:]:
                for i, name in enumerate(ver["videos"], 1):
                    path = store.videos_dir / name
                    if path.exists():
                        zf.write(path, video_download_name(job, ver, i))
                        count += 1
    if not count:
        abort(404, "Chưa có video nào")
    buf.seek(0)
    return send_file(buf, mimetype="application/zip", as_attachment=True,
                     download_name=f"flow_videos_{time.strftime('%Y%m%d_%H%M%S')}.zip")


@app.post("/api/config")
def update_config():
    cfg = load_config()
    body = request.get_json(silent=True) or {}
    for key, default in DEFAULT_CONFIG.items():
        if key in body and key not in ("auto_project_urls", "flow_defaults", "drafts"):
            try:
                cfg[key] = type(default)(body[key])
            except (TypeError, ValueError):
                abort(400, f"Giá trị không hợp lệ: {key}")
    if cfg["project_mode"] not in PROJECT_MODES:
        abort(400, "Chế độ project không hợp lệ")
    cfg["project_urls"] = [str(u).strip() for u in cfg["project_urls"] if str(u).strip()]
    projects = parse_projects(cfg["project_urls"])
    names = [name for name, _ in projects]
    dup = {n for n in names if names.count(n) > 1}
    if dup:
        abort(400, "Tên project bị trùng: " + ", ".join(sorted(dup)))
    bad = [url for _, url in projects if not url.startswith("http")]
    if bad:
        abort(400, f"Link project không hợp lệ: {bad[0]}")
    cfg["tabs"] = min(max(cfg["tabs"], 1), 10)
    if body.get("forget_auto_projects"):
        cfg["auto_project_urls"] = []
    save_config(cfg)
    return jsonify(config=cfg)


@app.post("/api/login")
def login():
    if runner.busy():
        abort(409, "Đang có video được tạo, chờ xong rồi hãy đăng nhập lại")
    try:
        bot.open_login_window()
    except FlowError as e:
        abort(400, str(e))
    return jsonify(ok=True)


@app.post("/api/open/<what>")
def open_folder(what):
    if what == "selectors":
        if not USER_SELECTORS.exists():
            USER_SELECTORS.write_text((resource_dir() / "selectors.json").read_text(encoding="utf-8"), encoding="utf-8")
        target = USER_SELECTORS
    elif what == "videos":
        target = store.videos_dir
    elif what == "debug":
        target = bot.debug_dir
        target.mkdir(parents=True, exist_ok=True)
    else:
        abort(404)
    open_path(target)
    return jsonify(ok=True)


@app.post("/api/quit")
def quit_app():
    def stop():
        time.sleep(0.5)
        bot.quit()
        os._exit(0)
    threading.Thread(target=stop, daemon=True).start()
    return jsonify(ok=True)


@app.errorhandler(400)
@app.errorhandler(404)
@app.errorhandler(409)
def http_error(e):
    return jsonify(error=e.description), e.code


def running_instance(port=8765):
    """Link của FlowVideo đang chạy sẵn (mở exe 2 lần), hoặc None."""
    url = f"http://127.0.0.1:{port}"
    try:
        with urlopen(url + "/api/state", timeout=2) as r:
            return url if "runner_status" in json.loads(r.read()) else None
    except Exception:
        return None


def free_port(start=8765):
    for port in range(start, start + 50):
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", port)) != 0:
                return port
    return start


def main():
    existing = running_instance()
    if existing:
        # Hai bản cùng chạy sẽ tranh nhau hồ sơ Chrome và file jobs.json: chỉ mở lại trang của bản đang chạy.
        print(f"FlowVideo đã đang chạy tại {existing}, mở lại trang đó.")
        webbrowser.open(existing)
        return
    store.recover_after_restart()
    threading.Thread(target=lic.run, daemon=True).start()
    threading.Thread(target=runner.run, daemon=True).start()
    port = free_port()
    url = f"http://127.0.0.1:{port}"
    print(f"FlowVideo đang chạy tại {url}  (đóng cửa sổ này để thoát)")
    print(f"Dữ liệu lưu ở: {DATA}")
    threading.Timer(1.0, webbrowser.open, [url]).start()
    app.run(host="127.0.0.1", port=port, threaded=True)


if __name__ == "__main__":
    main()
