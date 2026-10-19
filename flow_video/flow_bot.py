"""Điều khiển Chrome (Selenium) để tạo video trên Google Flow: upload ảnh, nhập prompt, chờ, tải video."""

import base64
import os
import shutil
import subprocess
import time
from pathlib import Path

import requests
from selenium import webdriver
from selenium.common.exceptions import (
    ElementClickInterceptedException,
    ElementNotInteractableException,
    StaleElementReferenceException,
    WebDriverException,
)
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

FLOW_HOME = "https://labs.google/fx/tools/flow"

# Chặn hộp thoại chọn file của Windows: khi trang gọi input.click() cho input file,
# chỉ ghi nhớ input đó để Selenium send_keys đường dẫn ảnh vào.
PATCH_FILE_PICKER_JS = """
if (!window.__fvPatched) {
  window.__fvPatched = true;
  const remember = (el) => {
    window.__fvFileInput = el;
    if (!el.isConnected) { el.style.display = 'none'; document.body.appendChild(el); }
  };
  const origClick = HTMLInputElement.prototype.click;
  HTMLInputElement.prototype.click = function () {
    if (this.type === 'file') { remember(this); return; }
    return origClick.apply(this, arguments);
  };
  if (HTMLInputElement.prototype.showPicker) {
    const origPicker = HTMLInputElement.prototype.showPicker;
    HTMLInputElement.prototype.showPicker = function () {
      if (this.type === 'file') { remember(this); return; }
      return origPicker.apply(this, arguments);
    };
  }
}
"""

VIDEO_SRCS_JS = """
return Array.from(document.querySelectorAll('video')).map(v =>
  v.currentSrc || v.src || (v.querySelector('source') || {}).src || ''
).filter(Boolean);
"""

FETCH_AS_BASE64_JS = """
const [url, done] = arguments;
fetch(url, {credentials: 'include'})
  .then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.blob(); })
  .then(b => { const fr = new FileReader();
               fr.onload = () => done({ok: true, data: fr.result.split(',')[1]});
               fr.readAsDataURL(b); })
  .catch(e => done({ok: false, error: String(e)}));
"""


class FlowError(Exception):
    pass


def find_chrome():
    candidates = []
    for env in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        base = os.environ.get(env)
        if base:
            candidates.append(Path(base) / "Google/Chrome/Application/chrome.exe")
    candidates += [Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")]
    for c in candidates:
        if c.exists():
            return str(c)
    for name in ("chrome", "google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        found = shutil.which(name)
        if found:
            return found
    return None


class FlowBot:
    def __init__(self, profile_dir: Path, debug_dir: Path, load_selectors):
        self.profile_dir = profile_dir
        self.debug_dir = debug_dir
        self.load_selectors = load_selectors
        self.driver = None
        self.login_proc = None
        self.sel = {}

    # ---------- trình duyệt ----------

    def login_window_open(self):
        return self.login_proc is not None and self.login_proc.poll() is None

    def open_login_window(self, url=FLOW_HOME):
        """Mở Chrome thường (không có Selenium) để đăng nhập Google: Google hay chặn đăng nhập trong Chrome bị điều khiển."""
        self.quit()
        chrome = find_chrome()
        if not chrome:
            raise FlowError("Không tìm thấy Google Chrome. Hãy cài Chrome trước.")
        self.login_proc = subprocess.Popen(
            [chrome, f"--user-data-dir={self.profile_dir}", "--profile-directory=Default", url]
        )

    def ensure_driver(self, headless=False):
        if self.login_window_open():
            raise FlowError("Cửa sổ Chrome đăng nhập vẫn đang mở. Đăng nhập xong hãy đóng nó lại rồi tạo lại.")
        if self.driver:
            try:
                self.driver.current_url
                return self.driver
            except WebDriverException:
                self.driver = None
        opts = webdriver.ChromeOptions()
        opts.add_argument(f"--user-data-dir={self.profile_dir}")
        opts.add_argument("--profile-directory=Default")
        opts.add_argument("--disable-blink-features=AutomationControlled")
        opts.add_argument("--window-size=1400,950")
        opts.add_experimental_option("excludeSwitches", ["enable-automation"])
        opts.add_experimental_option("useAutomationExtension", False)
        if headless:
            opts.add_argument("--headless=new")
        try:
            self.driver = webdriver.Chrome(options=opts)
        except WebDriverException as e:
            raise FlowError(
                "Không mở được Chrome. Nếu đang có cửa sổ Chrome khác dùng cùng hồ sơ của tool, hãy đóng nó. "
                f"Chi tiết: {e.msg or e}"
            )
        self.driver.set_script_timeout(300)
        return self.driver

    def quit(self):
        if self.driver:
            try:
                self.driver.quit()
            except WebDriverException:
                pass
            self.driver = None

    # ---------- tìm phần tử theo selectors.json ----------

    def _elements(self, key):
        for s in self.sel.get(key) or []:
            by, value = (By.CSS_SELECTOR, s["css"]) if "css" in s else (By.XPATH, s["xpath"])
            try:
                yield from self.driver.find_elements(by, value)
            except WebDriverException:
                continue

    def find(self, key, timeout=0.0, visible=True):
        end = time.time() + timeout
        while True:
            for el in self._elements(key):
                try:
                    if not visible or el.is_displayed():
                        return el
                except StaleElementReferenceException:
                    continue
            if time.time() >= end:
                return None
            time.sleep(0.5)

    def count_visible(self, key):
        n = 0
        for el in self._elements(key):
            try:
                n += el.is_displayed()
            except StaleElementReferenceException:
                pass
        return n

    def click(self, el):
        try:
            el.click()
        except (ElementClickInterceptedException, ElementNotInteractableException):
            self.driver.execute_script("arguments[0].click();", el)

    def click_if_present(self, key, timeout=0.0):
        el = self.find(key, timeout)
        if el:
            self.click(el)
            return True
        return False

    def video_srcs(self):
        try:
            return set(self.driver.execute_script(VIDEO_SRCS_JS))
        except WebDriverException:
            return set()

    def save_debug(self, tag):
        """Chụp màn hình + lưu HTML khi lỗi để sửa selectors.json."""
        try:
            self.debug_dir.mkdir(parents=True, exist_ok=True)
            base = self.debug_dir / f"{time.strftime('%Y%m%d_%H%M%S')}_{tag}"
            self.driver.save_screenshot(str(base.with_suffix(".png")))
            base.with_suffix(".html").write_text(self.driver.page_source, encoding="utf-8")
            return str(base) + ".png/.html"
        except Exception:
            return ""

    # ---------- các bước tạo video ----------

    def _select_frames_mode(self, step):
        dropdown = self.find("mode_dropdown", 5)
        if not dropdown:
            step("Không thấy menu chọn chế độ, giữ nguyên chế độ hiện tại")
            return
        keywords = self.sel.get("mode_frames_keywords") or []
        if any(k in (dropdown.text or "") for k in keywords):
            return
        self.click(dropdown)
        if not self.click_if_present("mode_frames_option", 5):
            self.driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ESCAPE)
            raise FlowError("Không chọn được chế độ 'Frames to Video'")
        time.sleep(1)

    def _upload_image(self, image_path):
        self.driver.execute_script(PATCH_FILE_PICKER_JS)
        self.driver.execute_script("window.__fvFileInput = null;")
        self.click_if_present("clear_frame_button", 1)

        inp = None
        if self.click_if_present("add_frame_button", 10):
            time.sleep(1)
        if self.click_if_present("upload_button", 5):
            time.sleep(1)
            inp = self.driver.execute_script("return window.__fvFileInput;")
        if not inp:
            inp = self.find("file_input", 5, visible=False)
        if not inp:
            raise FlowError("Không tìm thấy chỗ upload ảnh khung hình đầu")
        inp.send_keys(str(Path(image_path).resolve()))
        self.click_if_present("crop_confirm_button", 10)

    def _prompt_box(self):
        box = self.find("prompt_box", 30)
        if not box:
            raise FlowError("Không tìm thấy ô nhập prompt (chưa đăng nhập Google, hoặc trang chưa tải xong?)")
        return box

    def _type_prompt(self, prompt):
        box = self._prompt_box()
        self.click(box)
        box.send_keys(Keys.CONTROL, "a")
        box.send_keys(Keys.DELETE)
        # Enter trong ô prompt có thể gửi luôn, nên đổi xuống dòng thành dấu cách.
        box.send_keys(" ".join(prompt.split()))

    def _wait_idle(self, timeout=600):
        end = time.time() + timeout
        while self.count_visible("generating_indicator") and time.time() < end:
            time.sleep(3)

    def _submit(self):
        end = time.time() + 120
        while time.time() < end:
            btn = self.find("submit_button")
            try:
                if btn and btn.is_enabled() and btn.get_attribute("aria-disabled") != "true":
                    self.click(btn)
                    return
            except StaleElementReferenceException:
                pass
            time.sleep(1)
        raise FlowError("Nút tạo video không bấm được (ảnh chưa upload xong?)")

    def _wait_for_videos(self, before_srcs, errors_before, expected, timeout, settle, step):
        start = time.time()
        first_seen = None
        while time.time() - start < timeout:
            new = [s for s in self.video_srcs() if s not in before_srcs]
            generating = self.count_visible("generating_indicator")
            if not new and self.count_visible("error_message") > errors_before and not generating:
                el = self.find("error_message")
                raise FlowError("Flow báo lỗi: " + (el.text if el else ""))
            if new:
                first_seen = first_seen or time.time()
                if (len(new) >= expected or time.time() - first_seen > settle) and not generating:
                    return new
            step(f"Đang tạo video... {int(time.time() - start)}s")
            time.sleep(3)
        raise FlowError(f"Quá {timeout}s mà chưa có video")

    def _download(self, url):
        if not url.startswith(("blob:", "data:")):
            session = requests.Session()
            session.headers["User-Agent"] = self.driver.execute_script("return navigator.userAgent;")
            for c in self.driver.get_cookies():
                session.cookies.set(c["name"], c["value"], domain=c.get("domain"), path=c.get("path", "/"))
            try:
                r = session.get(url, timeout=300)
                if r.ok and r.content:
                    return r.content
            except requests.RequestException:
                pass
        res = self.driver.execute_async_script(FETCH_AS_BASE64_JS, url)
        if not res or not res.get("ok"):
            raise FlowError(f"Không tải được video: {res and res.get('error')}")
        return base64.b64decode(res["data"])

    def generate(self, image_path, prompt, cfg, step=lambda msg: None):
        """Tạo video từ 1 ảnh + 1 prompt. Trả về danh sách nội dung file mp4."""
        self.sel = self.load_selectors()
        self.ensure_driver(cfg.get("headless", False))
        try:
            step("Mở Google Flow")
            self.driver.get(cfg.get("project_url") or FLOW_HOME)
            self._prompt_box()  # chờ trang sẵn sàng
            self._wait_idle()
            step("Chọn chế độ Frames to Video")
            self._select_frames_mode(step)
            step("Upload ảnh tham chiếu")
            self._upload_image(image_path)
            step("Nhập prompt")
            self._type_prompt(prompt)
            before = self.video_srcs()
            errors_before = self.count_visible("error_message")
            step("Bấm tạo video")
            self._submit()
            new = self._wait_for_videos(
                before,
                errors_before,
                expected=max(1, int(cfg.get("outputs_per_prompt", 1))),
                timeout=int(cfg.get("timeout_seconds", 600)),
                settle=int(cfg.get("settle_seconds", 30)),
                step=step,
            )
            step("Tải video về máy")
            return [self._download(u) for u in new]
        except FlowError as e:
            debug = self.save_debug("error")
            raise FlowError(f"{e}" + (f" (ảnh chụp lỗi: {debug})" if debug else ""))
        except WebDriverException as e:
            debug = self.save_debug("error")
            self.quit()
            raise FlowError(f"Lỗi trình duyệt: {e.msg or e}" + (f" (ảnh chụp lỗi: {debug})" if debug else ""))
