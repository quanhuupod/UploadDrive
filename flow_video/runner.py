"""Chạy nhiều tab Flow cùng lúc: tab rảnh thì gửi video mới, tab đang chạy thì kiểm tra định kỳ.

Chế độ project:
- manual (mặc định): người dùng dán sẵn link project (có thể đặt tên: "A | link"), mỗi link = 1 tab.
  Ảnh được gán project nào thì chỉ chạy ở tab của project đó; ảnh không gán thì tab nào rảnh chạy.
- auto: tool tự bấm "New project" cho mỗi tab, nhớ link để lần sau dùng lại.
- shared: mọi tab dùng chung 1 project (có thể ghép nhầm video nếu Flow hiện video của tab khác).
"""

import hashlib
import time
from dataclasses import dataclass, field

from selenium.common.exceptions import WebDriverException

from flow_bot import FlowError, FlowLimitError, FlowNotReady

LIMIT_COOLDOWN = 60
CHECK_INTERVAL = 5  # giây giữa 2 lần xem 1 tab (mỗi lần xem phải đưa tab lên trước)


@dataclass
class Tab:
    index: int
    handle: str = ""
    project_name: str = ""
    project_url: str = ""
    job_id: str = ""
    ver_id: str = ""
    before: set = field(default_factory=set)
    errors_before: int = 0
    expected: int = 0           # số video mỗi lần tạo đọc từ nút cài đặt của Flow (0 = dùng Cài đặt của tool)
    started: float = 0.0
    first_seen: float = 0.0
    last_check: float = 0.0


def parse_projects(lines):
    """Dòng "A | link" hoặc chỉ "link" -> [(tên, link)]. Dòng không có tên được đặt P1, P2..."""
    projects = []
    for i, line in enumerate(l for l in lines if l.strip()):
        name, url = [p.strip() for p in line.split("|", 1)] if "|" in line else ("", line.strip())
        projects.append((name or f"P{i + 1}", url))
    return projects


class Runner:
    def __init__(self, bot, store, load_config, save_config, load_selectors, allowed=lambda: True):
        self.bot = bot
        self.store = store
        self.load_config = load_config
        self.save_config = save_config
        self.load_selectors = load_selectors
        self.allowed = allowed  # bản quyền: False thì không gửi video mới
        self.tabs = []
        self.layout = None      # cấu hình tab đang dùng; đổi cài đặt thì mở lại tab
        self.driver = None
        self.claimed = None     # định danh video đã tải cho job nào đó (nạp từ store lần đầu dùng)
        self.known_hashes = None  # SHA-1 nội dung các video đã tải: chặn tải trùng 1 video cho 2 ảnh
        self.last_plan = None
        self.paused = False     # tạm dừng: không gửi video mới, video đang tạo vẫn chờ xong
        self.snapshot_requested = False
        self.last_submit = 0.0
        self.cooldown_until = 0.0
        self.status = ""

    def busy(self):
        return any(t.job_id for t in self.tabs)

    def run(self):
        while True:
            try:
                self.tick()
            except FlowError as e:
                self.status = str(e)
                time.sleep(5)
            except WebDriverException as e:
                self.fail_all(f"Chrome bị đóng hoặc lỗi: {e.msg or e}")
                self.bot.quit()
                time.sleep(3)
            except Exception as e:  # không để luồng chạy nền chết
                self.status = f"Lỗi: {e}"
                time.sleep(5)
            time.sleep(1.5)

    # ---------- cấu hình tab ----------

    def plan(self, cfg):
        """Trả về (chế độ, [(tên, link)] cố định hoặc None nếu tự tạo, số tab)."""
        mode = cfg.get("project_mode", "manual")
        projects = parse_projects(cfg.get("project_urls", []))
        tabs = max(1, int(cfg.get("tabs", 3)))
        if mode == "manual":
            if not projects:
                raise FlowError("Chưa có link project Flow. Vào Cài đặt dán link (mỗi dòng 1 project, mỗi project = 1 tab).")
            return mode, projects, len(projects)
        if mode == "shared":
            return mode, projects[:1] or None, tabs
        return mode, None, tabs

    def project_for(self, tab, mode, projects):
        if projects:
            return projects[0][1] if mode == "shared" else projects[tab.index][1]
        # Tự tạo project: dùng lại project đã tạo lần trước nếu còn.
        cfg = self.load_config()
        saved = cfg.get("auto_project_urls", [])
        i = 0 if mode == "shared" else tab.index
        if i < len(saved) and saved[i]:
            return saved[i]
        self.set_tab_step(tab, "Tạo project mới trên Flow")
        url = self.bot.create_project()
        saved = (saved + [""] * i)[:i] + [url]
        cfg["auto_project_urls"] = saved
        self.save_config(cfg)
        return url

    def reset_tabs(self):
        self.tabs = []

    def load_known_videos(self):
        """Nạp định danh + dấu vân tay của mọi video đã tải (kể cả từ lần chạy trước)."""
        if self.known_hashes is not None:
            return
        self.claimed, self.known_hashes = set(), set()
        for job in self.store.snapshot():
            for ver in job["versions"]:
                self.claimed.update(ver.get("video_keys", []))
                hashes = ver.get("video_hashes")
                if hashes is None:  # video tải từ bản cũ chưa lưu dấu vân tay: tính từ file
                    hashes = []
                    for name in ver["videos"]:
                        path = self.store.videos_dir / name
                        if path.exists():
                            hashes.append(hashlib.sha1(path.read_bytes()).hexdigest())
                self.known_hashes.update(hashes)

    # ---------- vòng lặp chính ----------

    def take_snapshots(self):
        """Lưu ảnh chụp + HTML của mọi tab project đang mở (nút "Chụp trang Flow") để sửa selectors."""
        self.snapshot_requested = False
        if not self.bot.alive() or not any(t.handle for t in self.tabs):
            self.status = "Chưa có tab Flow nào đang mở để chụp (cần chạy ít nhất 1 video trước)"
            return
        saved = 0
        for tab in self.tabs:
            if tab.handle in self.bot.driver.window_handles:
                self.bot.switch(tab.handle)
                saved += bool(self.bot.save_debug(f"chup_tab{tab.index + 1}"))
        self.status = f"Đã chụp {saved} tab Flow vào thư mục ảnh lỗi"

    def tick(self):
        if self.snapshot_requested:
            self.take_snapshots()
        locked = not self.allowed()
        if not self.busy() and (self.paused or locked or not self.store.has_queued()):
            self.status = "Chưa kích hoạt bản quyền" if locked else "Đã tạm dừng" if self.paused else "Đang rảnh"
            time.sleep(1)
            return
        if self.bot.login_window_open():
            self.status = "Đang chờ đóng cửa sổ Chrome đăng nhập"
            return
        cfg = self.load_config()
        try:
            mode, projects, count = self.plan(cfg)
            plan_ok = True
        except FlowError as e:
            if not self.busy():
                raise
            # Cài đặt đang sai (vd. xoá hết link): vẫn theo dõi video đang tạo, không nhận việc mới.
            self.status = str(e)
            mode, projects, count = self.last_plan
            plan_ok = False
        self.last_plan = (mode, projects, count)
        layout = (mode, tuple(projects or ()), count, cfg.get("headless", False))
        if mode == "manual" and plan_ok:
            self.fail_unknown_projects({name for name, _ in projects})
        if layout != self.layout and not self.busy():
            self.bot.quit()
            self.layout = layout
            self.reset_tabs()
        layout_pending = layout != self.layout or not plan_ok

        self.bot.sel = self.load_selectors()
        driver = self.bot.ensure_driver(cfg.get("headless", False))
        if driver is not self.driver:
            self.driver = driver
            self.reset_tabs()
        if not self.tabs:
            self.tabs = [Tab(i, project_name=projects[i][0] if mode == "manual" else "") for i in range(count)]

        for tab in self.tabs:
            if tab.job_id and time.time() - tab.last_check >= CHECK_INTERVAL:
                self.check_tab(tab, cfg)
                tab.last_check = time.time()
        for tab in self.tabs:
            if not tab.job_id and not layout_pending and not self.paused and not locked:
                job, ver = self.next_job(tab, mode)
                if not job:
                    continue
                if time.time() < self.cooldown_until:
                    self.status = "Flow đang giới hạn số video tạo cùng lúc, chờ rồi thử lại"
                    break
                if time.time() - self.last_submit < float(cfg.get("submit_gap_seconds", 8)):
                    break
                self.start_on_tab(tab, job, ver, mode, projects)
        running = sum(1 for t in self.tabs if t.job_id)
        if not plan_ok:
            pass
        elif self.paused:
            self.status = f"Đã tạm dừng, chờ {running} video đang tạo dở xong"
        elif layout_pending:
            self.status = "Cài đặt tab đã đổi, sẽ áp dụng khi các video đang tạo xong"
        elif time.time() >= self.cooldown_until:
            self.status = f"{running}/{len(self.tabs)} tab đang tạo video"

    def next_job(self, tab, mode):
        """Job chờ lâu nhất mà tab này được chạy: ảnh gán đúng project của tab, hoặc ảnh không gán project."""
        for job, ver in self.store.queued_versions():
            if mode != "manual" or job.get("project", "") in ("", tab.project_name):
                return job, ver
        return None, None

    def fail_unknown_projects(self, names):
        for job, ver in self.store.queued_versions():
            if job.get("project") and job["project"] not in names:
                self.store.update_version(job["id"], ver["id"], status="error", finished=time.time(),
                                          error=f"Project \"{job['project']}\" không còn trong Cài đặt. "
                                                "Chọn project khác rồi bấm Re-create.")

    def set_tab_step(self, tab, msg):
        if tab.job_id:
            self.store.update_version(tab.job_id, tab.ver_id, step=f"[Tab {tab.index + 1}] {msg}")

    def finish_tab(self, tab):
        tab.job_id = tab.ver_id = ""
        tab.first_seen = 0.0

    def tab_error(self, tab, message):
        debug = self.bot.save_debug(f"tab{tab.index + 1}")
        self.store.update_version(
            tab.job_id, tab.ver_id, status="error", step="", finished=time.time(),
            error=message + (f" (ảnh chụp lỗi: {debug})" if debug else ""),
        )
        self.finish_tab(tab)

    def requeue_limited(self, tab, text):
        self.store.update_version(tab.job_id, tab.ver_id, status="queued",
                                  step="Flow đang giới hạn, sẽ thử lại", started=None)
        self.cooldown_until = time.time() + LIMIT_COOLDOWN
        self.status = f"Flow báo giới hạn: {text}"
        self.finish_tab(tab)

    def start_on_tab(self, tab, job, ver, mode, projects):
        tab.job_id, tab.ver_id = job["id"], ver["id"]
        self.store.update_version(job["id"], ver["id"], status="running", started=time.time(),
                                  tab=tab.index + 1, ran_project=tab.project_name,
                                  step=f"[Tab {tab.index + 1}] Bắt đầu")
        try:
            if not tab.handle or tab.handle not in self.bot.driver.window_handles:
                tab.handle = self.bot.new_tab()
            self.bot.switch(tab.handle)
            if not tab.project_url:
                tab.project_url = self.project_for(tab, mode, projects)
            tab.before, tab.errors_before, tab.expected = self.bot.submit(
                tab.project_url,
                self.store.images_dir / job["image_file"],
                ver["prompt"],
                step=lambda msg: self.set_tab_step(tab, msg),
                flow_settings=job.get("flow"),
            )
            self.load_known_videos()
            tab.before |= self.claimed
            tab.started = tab.last_check = self.last_submit = time.time()
            self.set_tab_step(tab, "Đang tạo video...")
        except FlowLimitError as e:
            self.requeue_limited(tab, str(e))
        except FlowError as e:
            self.tab_error(tab, str(e))
        except WebDriverException as e:
            self.tab_browser_error(tab, e)
        except Exception as e:
            self.tab_error(tab, f"Lỗi: {e}")

    def check_tab(self, tab, cfg):
        try:
            self.load_known_videos()
            self.bot.switch(tab.handle)
            elapsed = time.time() - tab.started
            new, tab.first_seen = self.bot.check(
                tab.before, tab.errors_before, self.claimed, elapsed, tab.first_seen, cfg, tab.expected
            )
            if new is None:
                self.set_tab_step(tab, f"Đang tạo video... {int(elapsed)}s")
                return
            self.set_tab_step(tab, "Tải video về máy")
            downloaded = []
            for key, url in new.items():
                try:
                    data = self.bot.download(url)
                except FlowNotReady as e:
                    if time.time() - tab.started > int(cfg.get("timeout_seconds", 600)):
                        raise FlowError(f"Video đã tạo xong nhưng không tải về được: {e}")
                    self.set_tab_step(tab, f"Video đã xong, đang thử lấy file... ({e})")
                    return
                digest = hashlib.sha1(data).hexdigest()
                if digest in self.known_hashes or digest in (d for _, _, d in downloaded):
                    # Video cũ (đã tải cho ảnh khác) hiện lại trên trang: bỏ qua, chờ đúng video mới.
                    tab.before.add(key)
                    continue
                downloaded.append((key, data, digest))
            if len(downloaded) < len(new):
                tab.first_seen = 0.0
                self.set_tab_step(tab, "Bỏ qua video cũ trùng với video đã tải, chờ video mới...")
                return
            job, ver = self.store.get_version(tab.job_id, tab.ver_id)
            names = []
            for i, (_, data, _) in enumerate(downloaded, 1):
                if job and ver:
                    name = f"{job['id']}_v{ver['n']}_{i}.mp4"
                    (self.store.videos_dir / name).write_bytes(data)
                    names.append(name)
            keys = [k for k, _, _ in downloaded]
            hashes = [d for _, _, d in downloaded]
            self.claimed.update(keys)
            self.known_hashes.update(hashes)
            self.store.update_version(tab.job_id, tab.ver_id, status="done", step="", videos=names,
                                      video_keys=keys, video_hashes=hashes, finished=time.time())
            self.finish_tab(tab)
        except FlowLimitError as e:
            self.requeue_limited(tab, str(e))
        except FlowError as e:
            self.tab_error(tab, str(e))
        except WebDriverException as e:
            self.tab_browser_error(tab, e)
        except Exception as e:
            self.tab_error(tab, f"Lỗi: {e}")

    def tab_browser_error(self, tab, e):
        """Lỗi Selenium ở 1 tab: Chrome còn sống thì chỉ tính lỗi cho video của tab đó."""
        if not self.bot.alive():
            raise e
        self.tab_error(tab, f"Lỗi trình duyệt: {e.msg or e}")

    def fail_all(self, message):
        for tab in self.tabs:
            if tab.job_id:
                self.store.update_version(tab.job_id, tab.ver_id, status="error", step="",
                                          error=message, finished=time.time())
                self.finish_tab(tab)
        self.reset_tabs()
        self.driver = None
        self.status = message
