"""Local point-and-click front end for the build pipeline.

    python -m acrylic_relief gui            # opens http://127.0.0.1:8765 in the browser

Standard library only. The page is served on 127.0.0.1 (this computer only).
Every build runs `python -m acrylic_relief build ...` in a separate process,
so the GUI adds NO engine logic: it only collects the same inputs as the CLI
(input file, config, --set overrides) and shows the files the CLI writes.
Release status, gates and errors are exactly the ones in report.md.
"""
from __future__ import annotations

import io
import json
import mimetypes
import os
import re
import subprocess
import sys
import threading
import time
import uuid
import webbrowser
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA = os.path.join(ROOT, "data")
UPLOADS = os.path.join(DATA, "uploads")
CONFIGS = os.path.join(ROOT, "configs")
OUT = os.path.join(ROOT, "out")
JOBS: dict[str, dict] = {}
_LOCK = threading.Lock()
_SAFE = re.compile(r"[^A-Za-z0-9_.-]+")

# GUI shortcuts -> CLI --set keys (anything else can go in the free "extra" box)
FIELDS = {
    "acrylic_t": "acrylic_t",
    "top_min": "elevation.top_min",
    "top_max": "elevation.top_max",
    "method": "elevation.method",
    "seed": "elevation.seed",
    "retention": "pins.retention",
    "kerf": "kerf",
}


def _safe_name(s: str, default: str = "run") -> str:
    s = _SAFE.sub("_", s or "").strip("._")
    return s[:60] or default


def _inside(base: str, path: str) -> str | None:
    p = os.path.abspath(os.path.join(base, path))
    return p if os.path.commonpath([p, base]) == base else None


def _list(folder: str, exts: tuple[str, ...]) -> list[str]:
    out = []
    for dp, _, fs in os.walk(folder):
        for f in fs:
            if f.lower().endswith(exts):
                out.append(os.path.relpath(os.path.join(dp, f), ROOT).replace(os.sep, "/"))
    return sorted(out)


def _runs() -> list[dict]:
    if not os.path.isdir(OUT):
        return []
    rows = []
    for d in os.listdir(OUT):
        p = os.path.join(OUT, d)
        if os.path.isfile(os.path.join(p, "report.md")):
            rows.append({"name": d, "time": os.path.getmtime(os.path.join(p, "report.md"))})
    return sorted(rows, key=lambda r: -r["time"])


def _summary(run_dir: str) -> dict:
    """Read the numbers the engine itself wrote (design.json report summary)."""
    s = {}
    try:
        with open(os.path.join(run_dir, "design.json"), encoding="utf-8") as fh:
            rep = json.load(fh).get("report", {})
        summ = rep.get("summary", {})
        for k in ("pieces", "pins", "pin_types_used", "errors", "warnings", "tilt_deg_max",
                  "widest_gap_mm", "software_verdict", "overall_status"):
            if k in summ:
                s[k] = summ[k]
        gates = rep.get("gates") or summ.get("gates")
        if isinstance(gates, dict):
            s["gates"] = {k: (v.get("status") if isinstance(v, dict) else v) for k, v in gates.items()}
    except (OSError, ValueError):
        pass
    return s


def _files(run_dir: str) -> list[str]:
    out = []
    for dp, _, fs in os.walk(run_dir):
        for f in fs:
            out.append(os.path.relpath(os.path.join(dp, f), run_dir).replace(os.sep, "/"))
    return sorted(out)


def _start_build(req: dict) -> str:
    inp = _inside(ROOT, req.get("input", ""))
    if not inp or not os.path.isfile(inp):
        raise ValueError("chưa chọn file tranh hợp lệ")
    name = _safe_name(req.get("name") or os.path.splitext(os.path.basename(inp))[0])
    out_dir = os.path.join(OUT, name)
    cmd = [sys.executable, "-u", "-m", "acrylic_relief", "build", inp, "--out", out_dir, "--name", name]
    cfg = req.get("config") or ""
    if cfg:
        cp = _inside(ROOT, cfg)
        if not cp or not os.path.isfile(cp):
            raise ValueError("file cấu hình không tồn tại")
        cmd += ["--config", cp]
    for k, key in FIELDS.items():
        v = str(req.get(k, "")).strip()
        if v:
            cmd += ["--set", f"{key}={v}"]
    dm = req.get("depth_map") or ""
    if dm:
        dp = _inside(ROOT, dm)
        if not dp or not os.path.isfile(dp):
            raise ValueError("depth map không tồn tại")
        cmd += ["--set", "elevation.method=depth_map", "--set", f"elevation.depth_map={json.dumps(dp)}"]
    for line in str(req.get("extra", "")).splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            if "=" not in line:
                raise ValueError(f"tham số phải có dạng khoá=giá_trị: {line}")
            cmd += ["--set", line]
    size = str(req.get("size", "")).strip()
    if size and inp.lower().endswith(".svg"):
        cmd += ["--size", str(float(size))]
    lay = str(req.get("layers", "")).strip()
    if lay:
        n = int(float(lay))
        if not 1 <= n <= 20:
            raise ValueError("số lớp phải từ 1 đến 20")
        cmd += ["--layers", str(n)]
    if req.get("no3d"):
        cmd.append("--no-3d")
    jid = uuid.uuid4().hex[:10]
    head = f"Tranh: {os.path.relpath(inp, ROOT)}\nCấu hình: {os.path.relpath(cp, ROOT) if cfg else 'mặc định'}\n\n"
    job = {"id": jid, "run": name, "cmd": cmd, "log": head, "status": "running", "rc": None,
           "start": time.time(), "end": None}
    with _LOCK:
        JOBS[jid] = job

    def work():
        env = dict(os.environ, PYTHONPATH=ROOT + os.pathsep + os.environ.get("PYTHONPATH", ""),
                   PYTHONIOENCODING="utf-8")
        try:
            pr = subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                  text=True, encoding="utf-8", errors="replace")
            job["pid"] = pr.pid
            for line in pr.stdout:
                job["log"] += line
            rc = pr.wait()
        except OSError as e:
            job["log"] += f"\n{e}\n"
            rc = -1
        job["rc"] = rc
        job["end"] = time.time()
        # rc 2 = build finished but the design has errors (files are still written)
        ok = os.path.isfile(os.path.join(out_dir, "report.md"))
        job["status"] = "done" if ok and rc in (0, 2) else "failed"

    threading.Thread(target=work, daemon=True).start()
    return jid


class Handler(BaseHTTPRequestHandler):
    server_version = "AcrylicReliefGUI/1"

    def log_message(self, fmt, *args):  # keep the terminal quiet
        pass

    # helpers ---------------------------------------------------------------
    def _send(self, code: int, body: bytes, ctype: str, extra: dict | None = None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, code: int = 200):
        self._send(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def _err(self, msg: str, code: int = 400):
        self._json({"error": msg}, code)

    def _file(self, path: str, download: bool = False):
        ctype = mimetypes.guess_type(path)[0] or "application/octet-stream"
        if path.endswith((".md", ".csv", ".log")):
            ctype = "text/plain; charset=utf-8"
        if path.endswith(".glb"):
            ctype = "model/gltf-binary"
        with open(path, "rb") as fh:
            data = fh.read()
        extra = {"Content-Disposition": f'attachment; filename="{os.path.basename(path)}"'} if download else None
        self._send(200, data, ctype, extra)

    # routes ----------------------------------------------------------------
    def do_GET(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        p = unquote(u.path)
        if p in ("/", "/index.html"):
            return self._send(200, PAGE.encode("utf-8"), "text/html; charset=utf-8")
        if p == "/api/state":
            return self._json({
                "inputs": _list(DATA, (".json", ".svg")),
                "depth_maps": _list(DATA, (".png", ".jpg", ".jpeg")),
                "configs": _list(CONFIGS, (".json",)),
                "runs": _runs(),
            })
        if p.startswith("/api/job/"):
            j = JOBS.get(p.rsplit("/", 1)[-1])
            if not j:
                return self._err("không có job", 404)
            el = (j["end"] or time.time()) - j["start"]
            return self._json({k: j[k] for k in ("id", "run", "log", "status", "rc")} | {"elapsed": round(el, 1)})
        if p.startswith("/api/run/"):
            name = _safe_name(p.rsplit("/", 1)[-1])
            d = os.path.join(OUT, name)
            if not os.path.isdir(d):
                return self._err("không có kết quả", 404)
            return self._json({"name": name, "summary": _summary(d), "files": _files(d)})
        if p.startswith("/api/zip/"):
            name = _safe_name(p.rsplit("/", 1)[-1])
            d = os.path.join(OUT, name)
            if not os.path.isdir(d):
                return self._err("không có kết quả", 404)
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
                for f in _files(d):
                    z.write(os.path.join(d, f), f"{name}/{f}")
            return self._send(200, buf.getvalue(), "application/zip",
                              {"Content-Disposition": f'attachment; filename="{name}.zip"'})
        if p.startswith("/out/"):
            f = _inside(OUT, p[len("/out/"):])
            if not f or not os.path.isfile(f):
                return self._err("không có file", 404)
            return self._file(f, download="dl" in q)
        return self._err("không có trang này", 404)

    def do_POST(self):
        p = urlparse(self.path).path
        n = int(self.headers.get("Content-Length") or 0)
        if n > 50 * 1024 * 1024:
            return self._err("file quá lớn (> 50 MB)", 413)
        body = self.rfile.read(n)
        if p == "/api/upload":
            fname = os.path.basename(unquote(self.headers.get("X-Filename", "upload")))
            stem, ext = os.path.splitext(fname)
            ext = ext.lower()
            if ext not in (".json", ".svg", ".png", ".jpg", ".jpeg"):
                return self._err("chỉ nhận .json, .svg (tranh) hoặc ảnh .png/.jpg")
            if ext == ".json":
                try:
                    d = json.loads(body.decode("utf-8-sig"))
                    assert "canvas" in d and "polygons" in d
                except (ValueError, AssertionError, UnicodeDecodeError):
                    return self._err('JSON phải có "canvas" và "polygons" (xem mẫu trong data/)')
            os.makedirs(UPLOADS, exist_ok=True)
            dst = os.path.join(UPLOADS, _safe_name(stem, "upload") + ext)
            with open(dst, "wb") as fh:
                fh.write(body)
            return self._json({"path": os.path.relpath(dst, ROOT).replace(os.sep, "/")})
        if p == "/api/lowpoly":
            try:
                req = json.loads(body.decode("utf-8") or "{}")
                img = _inside(ROOT, req.get("image", ""))
                if not img or not os.path.isfile(img):
                    raise ValueError("chưa có ảnh")
                from .lowpoly import to_svg, write_json
                stem = _safe_name(os.path.splitext(os.path.basename(img))[0], "image")
                dst = os.path.join(UPLOADS, f"{stem}_lowpoly.json")
                from .lowpoly import piece_size_report
                pcs = req.get("pieces")
                d = write_json(img, dst, pieces=int(pcs) if str(pcs).strip() not in ("", "None") else 30,
                               size_mm=float(req.get("size") or 150), seed=int(req.get("seed") or 0),
                               merge_color=float(req.get("merge") or 0),
                               mode=req.get("mode") or "auto", background=req.get("background") or "auto")
                return self._json({"path": os.path.relpath(dst, ROOT).replace(os.sep, "/"),
                                   "count": len(d["polygons"]), "svg": to_svg(d),
                                   "canvas": d["canvas"], "mode": d["source"]["params"]["mode"],
                                   "sizes": piece_size_report(d["polygons"])})
            except (ValueError, OSError) as e:
                return self._err(f"chuyển ảnh lỗi: {e}")
        if p == "/api/build":
            try:
                req = json.loads(body.decode("utf-8") or "{}")
                return self._json({"job": _start_build(req)})
            except ValueError as e:
                return self._err(str(e))
        return self._err("không có API này", 404)


def serve(port: int = 8765, open_browser: bool = True) -> None:
    os.makedirs(OUT, exist_ok=True)
    srv, last = None, None
    for p in [port] + list(range(port + 1, port + 20)) + [0]:
        try:
            srv = ThreadingHTTPServer(("127.0.0.1", p), Handler)
            break
        except OSError as e:  # port taken or reserved by Windows (Hyper-V / WinNAT ranges)
            last = e
            print(f"Cổng {p} không dùng được ({e}); thử cổng khác...", flush=True)
    if srv is None:
        raise SystemExit(f"Không mở được cổng nào: {last}")
    port = srv.server_address[1]
    url = f"http://127.0.0.1:{port}/"
    print(f"Giao diện đang chạy tại {url}  (Ctrl+C để tắt)", flush=True)
    if open_browser:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nĐã tắt giao diện.")
    finally:
        srv.server_close()


PAGE = r"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><title>Acrylic Relief</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
:root{--bg:#f4f5f7;--card:#fff;--ink:#1d2433;--mute:#6b7280;--line:#e3e6eb;--acc:#2a6fdb;--bad:#c0392b;--ok:#1e8e4e;--warn:#b7791f}
*{box-sizing:border-box}body{margin:0;font:14px/1.45 system-ui,Segoe UI,Roboto,sans-serif;background:var(--bg);color:var(--ink)}
header{padding:12px 20px;background:#1d2433;color:#fff;display:flex;gap:16px;align-items:baseline}
header h1{font-size:17px;margin:0}header span{color:#aab3c2;font-size:12px}
main{display:grid;grid-template-columns:340px 1fr;gap:16px;padding:16px;align-items:start}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px}
h2{font-size:14px;margin:0 0 10px}label{display:block;font-size:12px;color:var(--mute);margin:10px 0 3px}
select,input,textarea{width:100%;padding:7px 8px;border:1px solid var(--line);border-radius:6px;font:inherit;background:#fff}
textarea{font:12px ui-monospace,Consolas,monospace;height:64px}
.row{display:grid;grid-template-columns:1fr 1fr;gap:8px}
button{font:inherit;padding:8px 12px;border-radius:6px;border:1px solid var(--line);background:#fff;cursor:pointer}
button.pri{background:var(--acc);border-color:var(--acc);color:#fff;font-weight:600;width:100%;margin-top:14px;padding:10px}
button:disabled{opacity:.5;cursor:default}
.drop{border:2px dashed var(--line);border-radius:8px;padding:12px;text-align:center;color:var(--mute);cursor:pointer}
.drop.hot{border-color:var(--acc);color:var(--acc)}
.hint{font-size:12px;color:var(--mute);margin-top:4px}
.tabs{display:flex;gap:4px;border-bottom:1px solid var(--line);margin:-4px 0 12px;flex-wrap:wrap}
.tabs button{border:none;border-bottom:2px solid transparent;border-radius:0;background:none;color:var(--mute)}
.tabs button.on{color:var(--ink);border-bottom-color:var(--acc);font-weight:600}
#log{background:#111827;color:#d1d5db;font:12px ui-monospace,Consolas,monospace;padding:10px;border-radius:8px;height:160px;overflow:auto;white-space:pre-wrap;margin:0}
.badge{display:inline-block;padding:2px 8px;border-radius:99px;font-size:12px;font-weight:600}
.b-bad{background:#fdecea;color:var(--bad)}.b-ok{background:#e6f4ec;color:var(--ok)}.b-warn{background:#fdf3e1;color:var(--warn)}.b-mute{background:#eef0f3;color:var(--mute)}
.kpis{display:grid;grid-template-columns:repeat(auto-fill,minmax(120px,1fr));gap:8px;margin-bottom:12px}
.kpi{border:1px solid var(--line);border-radius:8px;padding:8px}.kpi b{display:block;font-size:18px}.kpi small{color:var(--mute)}
table{border-collapse:collapse;width:100%;font-size:13px}td{padding:4px 6px;border-bottom:1px solid var(--line)}
#view img{max-width:100%;border:1px solid var(--line);border-radius:8px;background:#fff}
#view iframe{width:100%;height:600px;border:1px solid var(--line);border-radius:8px;background:#20242a}
#view pre{white-space:pre-wrap;font:12px ui-monospace,Consolas,monospace;background:#fafbfc;border:1px solid var(--line);border-radius:8px;padding:12px;max-height:640px;overflow:auto}
.files a{display:inline-block;margin:2px 8px 2px 0}
.note{font-size:12px;color:var(--bad);background:#fdecea;border-radius:6px;padding:8px;margin-top:12px}
.empty{color:var(--mute);padding:40px;text-align:center}
</style></head><body>
<header><h1>Acrylic Relief — Core Engine</h1><span>giao diện chạy trên máy này (127.0.0.1)</span></header>
<main>
<section class="card">
  <h2>1. Tranh đầu vào</h2>
  <div class="drop" id="drop">Kéo thả ảnh .png / .jpg hoặc file .json / .svg vào đây<br>hoặc bấm để chọn file</div>
  <input type="file" id="file" accept=".json,.svg,.png,.jpg,.jpeg" hidden>
  <div id="imgbox" hidden style="margin-top:10px;border:1px solid var(--line);border-radius:8px;padding:10px">
    <b>Ảnh → tranh low-poly</b> <span class="hint" id="imgname"></span>
    <label>Cách chia</label><select id="lp_mode"><option value="auto">Tự động</option><option value="facets">Giữ các mảnh có sẵn (ảnh đã là low-poly)</option><option value="triangulate">Chia tam giác mới (ảnh chụp, tranh thường)</option></select>
    <label style="display:flex;gap:6px;align-items:center;color:var(--ink)"><input type="checkbox" id="lp_bg" checked style="width:auto"> Bỏ nền (trong suốt / trắng sát mép)</label>
    <div class="row">
      <div><label>Số tấm (0 = giữ nguyên)</label><input id="lp_pieces" type="number" value="0" min="0" max="300"></div>
      <div><label>Cạnh dài (mm)</label><input id="lp_size" type="number" value="150" step="10"></div>
    </div>
    <div class="row">
      <div><label>Gộp màu gần nhau (0 = không)</label><input id="lp_merge" type="number" value="0" min="0" step="5"></div>
      <div><label>Biến thể (seed)</label><input id="lp_seed" type="number" value="0"></div>
    </div>
    <div style="display:flex;gap:6px;margin-top:10px"><button id="lp_go" style="flex:1">✂ Chia tấm</button><button id="lp_dm" title="Dùng ảnh xám này để quyết định độ cao">Làm depth map</button></div>
    <div id="lp_prev" class="hint"></div>
  </div>
  <label>File tranh</label><select id="input"></select>
  <label>Cấu hình</label><select id="config"></select>
  <label>Tên kết quả (thư mục out/…)</label><input id="name" placeholder="tự đặt theo tên file">

  <h2 style="margin-top:16px">2. Tham số chính</h2>
  <label>Số lớp (chồng mép như mẫu video)</label><select id="layers"><option value="">theo cấu hình</option><option value="1">1 lớp (ghép mép)</option><option value="5">5 lớp</option><option value="8">8 lớp</option><option value="10">10 lớp</option></select>
  <div class="hint">Nhiều lớp: tấm lớp dưới luồn dưới tấm lớp trên, chốt lớp trên xuyên qua lỗ tấm dưới; chốt dài hơn, đế cao hơn (tự tính). Chưa thử vật lý.</div>
  <div class="row">
    <div><label>Độ dày acrylic (mm)</label><select id="acrylic_t"><option value="">theo cấu hình</option><option>2</option><option>3</option></select></div>
    <div><label>Giữ chốt</label><select id="retention"><option value="">theo cấu hình</option><option>ribs</option><option>cap</option><option>snap</option><option>adhesive</option><option>none</option></select></div>
  </div>
  <div class="row">
    <div><label>Cao thấp nhất (mm)</label><input id="top_min" type="number" step="0.5" placeholder="9"></div>
    <div><label>Cao lớn nhất (mm)</label><input id="top_max" type="number" step="0.5" placeholder="24"></div>
  </div>
  <div class="row">
    <div><label>Cách tạo độ cao</label><select id="method"><option value="">theo cấu hình</option><option value="procedural">vòm + màu</option><option value="luminance">theo độ sáng màu</option><option value="flat">phẳng</option></select></div>
    <div><label>Seed ngẫu nhiên</label><input id="seed" type="number" placeholder="7"></div>
  </div>
  <label>Depth map (tuỳ chọn, ảnh xám: trắng = gần)</label><select id="depth_map"></select>
  <div class="row">
    <div><label>Kerf laser (mm)</label><input id="kerf" type="number" step="0.01" placeholder="0.15"></div>
    <div><label>Cạnh dài SVG (mm)</label><input id="size" type="number" step="10" placeholder="tự động"></div>
  </div>
  <label>Tham số khác (mỗi dòng khoá=giá_trị)</label>
  <textarea id="extra" placeholder="vd: seam=0.5&#10;pins.head_chamfer=0.3"></textarea>
  <label style="display:flex;gap:6px;align-items:center;color:var(--ink)"><input type="checkbox" id="no3d" style="width:auto"> Bỏ qua mô hình 3D (chạy nhanh hơn)</label>
  <button class="pri" id="go">▶ Tạo thiết kế</button>
  <div class="hint" id="jobinfo"></div>
  <div class="note">Phần mềm chưa được kiểm chứng vật lý. Kết quả FAIL / NOT RELEASED nghĩa là <b>chưa dùng để sản xuất bán</b>. Chỉ dùng để xem và cắt/in thử.</div>
</section>

<section>
  <div class="card" style="margin-bottom:16px">
    <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:8px">
      <h2 style="margin:0">Kết quả</h2>
      <div style="display:flex;gap:6px"><select id="runs" style="width:auto"></select><button id="zip">⬇ Tải tất cả (.zip)</button></div>
    </div>
    <div id="sum"><div class="empty">Chưa có kết quả. Chọn tranh và bấm “Tạo thiết kế”.</div></div>
    <pre id="log" hidden></pre>
  </div>
  <div class="card">
    <div class="tabs" id="tabs">
      <button data-t="preview" class="on">Ảnh xem trước</button><button data-t="3d">Mô hình 3D</button>
      <button data-t="map">Sơ đồ lắp</button><button data-t="base">Tấm đế</button>
      <button data-t="report">Báo cáo</button><button data-t="files">File sản xuất</button>
    </div>
    <div id="view"><div class="empty">—</div></div>
  </div>
</section>
</main>
<script>
const $=id=>document.getElementById(id);let cur=null,files=[],tab='preview',timer=null;
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
async function api(u,o){const r=await fetch(u,o);const j=await r.json();if(!r.ok)throw new Error(j.error||r.status);return j}
function fill(sel,items,keep,blank){const v=keep??sel.value;sel.innerHTML=(blank?`<option value="">${blank}</option>`:'')+items.map(x=>`<option>${esc(x)}</option>`).join('');if(v&&items.includes(v))sel.value=v}
async function refresh(selectRun){const s=await api('/api/state');
  fill($('input'),s.inputs,null,'— chọn file tranh —');fill($('config'),s.configs,null,'mặc định');fill($('depth_map'),s.depth_maps,null,'không dùng');
  if(!$('config').dataset.init){$('config').dataset.init=1;if(s.configs.includes('configs/prototype_150.json'))$('config').value='configs/prototype_150.json'}
  const rs=$('runs');rs.innerHTML=s.runs.map(r=>`<option>${esc(r.name)}</option>`).join('')||'<option value="">(chưa có)</option>';
  const want=selectRun||cur||(s.runs[0]&&s.runs[0].name);if(want){rs.value=want;await showRun(want)}}
let img=null;
async function upload(f){try{const j=await api('/api/upload',{method:'POST',headers:{'X-Filename':encodeURIComponent(f.name)},body:await f.arrayBuffer()});
  await refresh();const isImg=/\.(png|jpe?g)$/i.test(j.path);
  if(!$('name').value||isImg)$('name').value=f.name.replace(/\.[^.]+$/,'');
  if(isImg){img=j.path;$('input').value='';$('imgbox').hidden=false;$('imgname').textContent=f.name;$('lp_prev').innerHTML='Bấm “Chia tấm” để biến ảnh thành các tấm acrylic.'}
  else $('input').value=j.path;}catch(e){alert('Tải file lỗi: '+e.message)}}
async function split(){if(!img)return null;$('lp_go').disabled=true;$('lp_prev').textContent='Đang chia…';
  try{const j=await api('/api/lowpoly',{method:'POST',body:JSON.stringify({image:img,pieces:$('lp_pieces').value,size:$('lp_size').value,merge:$('lp_merge').value,seed:$('lp_seed').value,mode:$('lp_mode').value,background:$('lp_bg').checked?'auto':'keep'})});
    await refresh();$('input').value=j.path;split.done=j.path;
    $('lp_prev').innerHTML=`<div style="margin:8px 0">${j.mode==='facets'?'Giữ mảnh có sẵn':'Chia tam giác mới'}: <b>${j.count}</b> tấm, ${j.canvas.width.toFixed(0)}×${j.canvas.height.toFixed(0)} mm. Tấm nhỏ nhất ${j.sizes.area_min_mm2} mm², trung vị ${j.sizes.area_median_mm2} mm². Đã chọn làm file tranh — bấm “Tạo thiết kế”.</div>${j.sizes.area_median_mm2<300?`<div class="note" style="margin:6px 0">Nhiều tấm quá nhỏ để đặt 3 chốt Ø9 (ước tính hình học: tam giác đều nhỏ nhất chứa 3 chốt ≈ 290 mm²). Phần mềm sẽ tự gộp các tấm nhỏ, nên tranh sẽ thô hơn bản xem trước này. Muốn giữ chi tiết: tăng “Cạnh dài (mm)” (vd 300) hoặc giảm “Số tấm”.</div>`:''}<div style="border:1px solid var(--line);border-radius:6px;overflow:hidden;line-height:0">${j.svg.replace(/width="[^"]*mm" height="[^"]*mm"/,'width="100%"')}</div><div style="margin-top:4px">Phần mềm sẽ tự gộp tấm quá nhỏ khi tạo thiết kế. Tăng/giảm “Số tấm” hoặc đổi “Biến thể” rồi chia lại nếu chưa ưng.</div>`;
    return j.path}
  catch(e){$('lp_prev').textContent=e.message;return null}finally{$('lp_go').disabled=false}}
$('lp_go').onclick=()=>split();
$('lp_dm').onclick=()=>{if(img){$('depth_map').value=img;alert('Đã chọn ảnh làm depth map (trắng = gần). Vẫn cần một file tranh để chia tấm.')}};
const drop=$('drop');drop.onclick=()=>$('file').click();$('file').onchange=e=>e.target.files[0]&&upload(e.target.files[0]);
drop.ondragover=e=>{e.preventDefault();drop.classList.add('hot')};drop.ondragleave=()=>drop.classList.remove('hot');
drop.ondrop=e=>{e.preventDefault();drop.classList.remove('hot');e.dataTransfer.files[0]&&upload(e.dataTransfer.files[0])};
$('go').onclick=async()=>{
  if(img&&!$('input').value){$('jobinfo').textContent='Chưa chia ảnh — đang tự chia tấm trước…';if(!await split())return alert('Chia ảnh lỗi, xem khung “Ảnh → tranh low-poly”')}
  const b={};for(const k of['input','config','name','layers','acrylic_t','retention','top_min','top_max','method','seed','depth_map','kerf','size','extra'])b[k]=$(k).value;b.no3d=$('no3d').checked;
  if(!b.input)return alert('Chưa chọn file tranh');
  try{const j=await api('/api/build',{method:'POST',body:JSON.stringify(b)});$('go').disabled=true;$('log').hidden=false;$('log').textContent='Đang chạy…';poll(j.job)}catch(e){alert(e.message)}};
function poll(id){clearTimeout(timer);api('/api/job/'+id).then(async j=>{$('log').textContent=j.log||'Đang chạy…';$('log').scrollTop=1e9;
  $('jobinfo').textContent=(j.status==='running'?'Đang tính… ':j.status==='done'?'Xong sau ':'Lỗi sau ')+j.elapsed+' s';
  if(j.status==='running'){timer=setTimeout(()=>poll(id),1000);return}
  $('go').disabled=false;if(j.status==='done')await refresh(j.run);else alert('Chạy lỗi — xem log phía trên')})}
$('runs').onchange=e=>showRun(e.target.value);
$('zip').onclick=()=>cur&&(location.href='/api/zip/'+encodeURIComponent(cur));
function badge(v){v=String(v??'');const c=/^PASS/.test(v)?'b-ok':/FAIL/.test(v)?'b-bad':/UNVALIDATED|UNKNOWN|NOT/.test(v)?'b-warn':'b-mute';return `<span class="badge ${c}">${esc(v)}</span>`}
async function showRun(name){if(!name)return;cur=name;const r=await api('/api/run/'+encodeURIComponent(name));files=r.files;const s=r.summary;
  const k=(t,v)=>v===undefined?'':`<div class="kpi"><small>${t}</small><b>${esc(v)}</b></div>`;
  let h=`<div class="kpis">${k('Số tấm',s.pieces)}${k('Số chốt',s.pins)}${k('Loại chốt',s.pin_types_used)}${k('Lỗi',s.errors)}${k('Cảnh báo',s.warnings)}${k('Nghiêng max (°)',s.tilt_deg_max)}${k('Khe max (mm)',s.widest_gap_mm)}</div>`;
  h+=`<div style="margin-bottom:8px">Phần mềm: ${badge(s.software_verdict)} &nbsp; Tổng: ${badge(s.overall_status)}</div>`;
  if(s.gates)h+='<table>'+Object.entries(s.gates).map(([g,v])=>`<tr><td>${esc(g)}</td><td>${badge(v)}</td></tr>`).join('')+'</table>';
  $('sum').innerHTML=h;show(tab)}
const u=f=>'/out/'+encodeURIComponent(cur)+'/'+f.split('/').map(encodeURIComponent).join('/');
document.querySelectorAll('#tabs button').forEach(b=>b.onclick=()=>{document.querySelectorAll('#tabs button').forEach(x=>x.classList.toggle('on',x===b));show(b.dataset.t)});
async function show(t){tab=t;const v=$('view');if(!cur){v.innerHTML='<div class="empty">—</div>';return}
  const has=f=>files.includes(f),miss=f=>`<div class="empty">Không có ${f} trong kết quả này.</div>`,bust='?t='+Date.now();
  if(t==='preview')v.innerHTML=has('preview.png')?`<img src="${u('preview.png')+bust}">`:miss('preview.png');
  if(t==='3d')v.innerHTML=has('assembly.glb')&&has('viewer.html')?`<iframe src="${u('viewer.html')+bust}"></iframe><div class="hint">Kéo chuột trái: xoay · cuộn: phóng to · chuột phải: di chuyển. Cần internet để tải thư viện three.js.</div>`:miss('assembly.glb (bỏ chọn "Bỏ qua mô hình 3D")');
  if(t==='map')v.innerHTML=has('assembly_map.svg')?`<img src="${u('assembly_map.svg')+bust}">`:miss('assembly_map.svg');
  if(t==='base')v.innerHTML=has('base_plate.svg')?`<img src="${u('base_plate.svg')+bust}">`:miss('base_plate.svg');
  if(t==='report'){if(!has('report.md')){v.innerHTML=miss('report.md');return}const r=await fetch(u('report.md')+bust);v.innerHTML=`<pre>${esc(await r.text())}</pre>`}
  if(t==='files'){const groups={'Cắt laser (DXF/SVG)':f=>/\.(dxf)$/i.test(f)||/^(pieces|sheets)\/.*\.svg$/i.test(f)||f==='base_plate.svg','In 3D chốt (STL/3MF)':f=>/\.(stl|3mf)$/i.test(f),'Bảng (CSV)':f=>/\.csv$/i.test(f),'Khác':()=>true};
    const used=new Set();let h='';for(const[g,fn]of Object.entries(groups)){const fs=files.filter(f=>!used.has(f)&&fn(f));fs.forEach(f=>used.add(f));if(fs.length)h+=`<h2 style="margin-top:12px">${g} (${fs.length})</h2><div class="files">`+fs.map(f=>`<a href="${u(f)}?dl=1">${esc(f)}</a>`).join('')+'</div>'}
    v.innerHTML=h+'<div class="hint" style="margin-top:12px">File nằm trong thư mục out/'+esc(cur)+'/ trên máy bạn.</div>'}}
refresh();
</script></body></html>
"""
