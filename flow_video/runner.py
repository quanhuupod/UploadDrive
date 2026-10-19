"""Chạy nhiều tab Flow cùng lúc: tab rảnh thì gửi video mới, tab đang chạy thì kiểm tra định kỳ.

Chế độ project:
- manual (mặc định): người dùng dán sẵn link project, mỗi link = 1 tab.
- auto: tool tự bấm "New project" cho mỗi tab, nhớ link để lần sau dùng lại.
- shared: mọi tab dùng chung 1 project (có thể ghép nhầm video nếu Flow hiện video của tab khác).
"""

import queue
import time
from dataclasses import dataclass, field

from selenium.common.exceptions import WebDriverException

from flow_bot import FLOW_HOME, FlowError, FlowLimitError

LIMIT_COOLDOWN = 60


@dataclass
class Tab:
    index: int
    handle: str = ""
    project_url: str = ""
    job_id: str = ""
    ver_id: str = ""
    before: set = field(default_factory=set)
    errors_before: int = 0
    started: float = 0.0
    first_seen: float = 0.0


class Runner:
    def __init__(self, bot, store, jobs_queue, load_config, save_config, load_selectors):
        self.bot = bot
        self.store = store
        self.queue = jobs_queue
        self.load_config = load_config
        self.save_config = save_config
        self.load_selectors = load_selectors
        self.tabs = []
        self.layout = None      # cấu hình tab đang dùng; đổi cài đặt thì mở lại tab
        self.driver = None
        self.claimed = set()    # video đã gắn cho job nào đó (chế độ shared)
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
        """Trả về (chế độ, danh sách link project cố định hoặc None nếu tự tạo, số tab)."""
        mode = cfg.get("project_mode", "manual")
        links = [u.strip() for u in cfg.get("project_urls", []) if u.strip()]
        tabs = max(1, int(cfg.get("tabs", 3)))
        if mode == "manual":
            if not links:
                raise FlowError("Chưa có link project Flow. Vào Cài đặt dán link (mỗi dòng 1 project, mỗi project = 1 tab).")
            return mode, links, len(links)
        if mode == "shared":
            return mode, links[:1] or None, tabs
        return mode, None, tabs

    def project_for(self, tab, mode, links):
        if links:
            return links[0] if mode == "shared" else links[tab.index]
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
        self.claimed = set()

    # ---------- vòng lặp chính ----------

    def tick(self):
        if not self.busy() and self.queue.empty():
            self.status = "Đang rảnh"
            time.sleep(1)
            return
        if self.bot.login_window_open():
            self.status = "Đang chờ đóng cửa sổ Chrome đăng nhập"
            return
        cfg = self.load_config()
        mode, links, count = self.plan(cfg)
        layout = (mode, tuple(links or ()), count, cfg.get("headless", False))
        if layout != self.layout and not self.busy():
            self.bot.quit()
            self.layout = layout
            self.reset_tabs()
        layout_pending = layout != self.layout

        self.bot.sel = self.load_selectors()
        driver = self.bot.ensure_driver(cfg.get("headless", False))
        if driver is not self.driver:
            self.driver = driver
            self.reset_tabs()
        if not self.tabs:
            self.tabs = [Tab(i) for i in range(count)]

        for tab in self.tabs:
            if tab.job_id:
                self.check_tab(tab, cfg)
        for tab in self.tabs:
            if not tab.job_id and not self.queue.empty() and not layout_pending:
                if time.time() < self.cooldown_until:
                    self.status = "Flow đang giới hạn số video tạo cùng lúc, chờ rồi thử lại"
                    break
                if time.time() - self.last_submit < float(cfg.get("submit_gap_seconds", 8)):
                    break
                self.start_on_tab(tab, mode, links)
        running = sum(1 for t in self.tabs if t.job_id)
        if layout_pending:
            self.status = "Cài đặt tab đã đổi, sẽ áp dụng khi các video đang tạo xong"
        elif time.time() >= self.cooldown_until:
            self.status = f"{running}/{len(self.tabs)} tab đang tạo video"

    def next_job(self):
        while True:
            try:
                job_id, ver_id = self.queue.get_nowait()
            except queue.Empty:
                return None, None
            job, ver = self.store.get_version(job_id, ver_id)
            if ver and ver["status"] == "queued":
                return job, ver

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
        self.queue.put((tab.job_id, tab.ver_id))
        self.cooldown_until = time.time() + LIMIT_COOLDOWN
        self.status = f"Flow báo giới hạn: {text}"
        self.finish_tab(tab)

    def start_on_tab(self, tab, mode, links):
        job, ver = self.next_job()
        if not job:
            return
        tab.job_id, tab.ver_id = job["id"], ver["id"]
        self.store.update_version(job["id"], ver["id"], status="running", started=time.time(),
                                  step=f"[Tab {tab.index + 1}] Bắt đầu")
        try:
            if not tab.handle or tab.handle not in self.bot.driver.window_handles:
                tab.handle = self.bot.new_tab()
            self.bot.switch(tab.handle)
            if not tab.project_url:
                tab.project_url = self.project_for(tab, mode, links)
            tab.before, tab.errors_before = self.bot.submit(
                tab.project_url,
                self.store.images_dir / job["image_file"],
                ver["prompt"],
                step=lambda msg: self.set_tab_step(tab, msg),
            )
            tab.before |= self.claimed
            tab.started = self.last_submit = time.time()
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
            self.bot.switch(tab.handle)
            elapsed = time.time() - tab.started
            new, tab.first_seen = self.bot.check(
                tab.before, tab.errors_before, self.claimed, elapsed, tab.first_seen, cfg
            )
            if new is None:
                self.set_tab_step(tab, f"Đang tạo video... {int(elapsed)}s")
                return
            self.claimed.update(new)
            self.set_tab_step(tab, "Tải video về máy")
            job, ver = self.store.get_version(tab.job_id, tab.ver_id)
            names = []
            for i, url in enumerate(new, 1):
                data = self.bot.download(url)
                if job and ver:
                    name = f"{job['id']}_v{ver['n']}_{i}.mp4"
                    (self.store.videos_dir / name).write_bytes(data)
                    names.append(name)
            self.store.update_version(tab.job_id, tab.ver_id, status="done", step="",
                                      videos=names, finished=time.time())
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
