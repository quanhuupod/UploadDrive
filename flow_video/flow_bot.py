"""Điều khiển Chrome (Selenium) để tạo video trên Google Flow: upload ảnh, nhập prompt, chờ, tải video."""

import base64
import os
import re
import shutil
import subprocess
import time
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import requests
from selenium.common.exceptions import (
    ElementClickInterceptedException,
    ElementNotInteractableException,
    StaleElementReferenceException,
    WebDriverException,
)
# Import thẳng (không qua selenium.webdriver.Chrome) vì selenium nạp lười các module này,
# PyInstaller không thấy sẽ bỏ sót khi đóng gói exe.
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.chrome.webdriver import WebDriver as Chrome
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

FLOW_HOME = "https://flow.google.com"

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


# Tham số chữ ký của link tạm (Google Cloud Storage...) đổi mỗi lần trang tải lại, không dùng để so video.
SIGNATURE_PARAMS = {"expires", "signature", "googleaccessid", "key-pair-id", "policy"}


def video_key(url):
    """Định danh của 1 video: link bỏ phần chữ ký tạm thời."""
    parts = urlsplit(url)
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
             if k.lower() not in SIGNATURE_PARAMS and not k.lower().startswith("x-goog-")]
    return urlunsplit(parts._replace(query=urlencode(query)))


class FlowError(Exception):
    pass


class FlowLimitError(FlowError):
    """Flow báo đang tạo quá nhiều video cùng lúc: đưa job về hàng chờ, thử lại sau."""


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
        if self.driver:
            try:
                self.driver.window_handles
                return self.driver
            except WebDriverException:
                self.driver = None
        opts = ChromeOptions()
        opts.add_argument(f"--user-data-dir={self.profile_dir}")
        opts.add_argument("--profile-directory=Default")
        opts.add_argument("--disable-blink-features=AutomationControlled")
        opts.add_argument("--window-size=1400,950")
        # Không làm chậm các tab đang nằm nền (tool chạy nhiều tab cùng lúc).
        opts.add_argument("--disable-background-timer-throttling")
        opts.add_argument("--disable-backgrounding-occluded-windows")
        opts.add_argument("--disable-renderer-backgrounding")
        opts.add_experimental_option("excludeSwitches", ["enable-automation"])
        opts.add_experimental_option("useAutomationExtension", False)
        if headless:
            opts.add_argument("--headless=new")
        try:
            self.driver = Chrome(options=opts)
        except WebDriverException as e:
            raise FlowError(
                "Không mở được Chrome. Nếu đang có cửa sổ Chrome khác dùng cùng hồ sơ của tool, hãy đóng nó. "
                f"Chi tiết: {e.msg or e}"
            )
        self.driver.set_script_timeout(300)
        return self.driver

    def alive(self):
        try:
            return bool(self.driver and self.driver.window_handles)
        except WebDriverException:
            return False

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
        """{định danh video: link để tải} của các video đang có trên trang."""
        try:
            return {video_key(u): u for u in self.driver.execute_script(VIDEO_SRCS_JS)}
        except WebDriverException:
            return {}

    def stable_video_keys(self, quiet=3, timeout=20):
        """Chờ danh sách video cũ tải xong (trang có thể hiện dần) rồi mới chụp lại."""
        keys, since, end = set(self.video_srcs()), time.time(), time.time() + timeout
        while time.time() - since < quiet and time.time() < end:
            time.sleep(1)
            now = set(self.video_srcs())
            if now != keys:
                keys, since = now, time.time()
        return keys

    def save_debug(self, tag):
        """Chụp màn hình + lưu HTML khi lỗi để sửa selectors.json."""
        if not self.driver:
            return ""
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

    def _read_settings(self):
        """Đọc nút cài đặt cạnh ô prompt (vd. "Veo 3.1 · 9:16 · x2").
        Trả về số video mỗi lần tạo (None nếu không đọc được). Báo lỗi nếu đang chọn model không tạo video."""
        btn = self.find("settings_button", 5)
        if not btn:
            return None
        text = " ".join((btn.text or btn.get_attribute("textContent") or "").split())
        text = re.sub(r"\b[a-z]+(?:_[a-z0-9]+)+\b\s*", "", text)  # bỏ tên icon (vd. crop_9_16) lẫn trong chữ
        keywords = self.sel.get("video_model_keywords") or []
        if keywords and not any(k.lower() in text.lower() for k in keywords):
            raise FlowError(f"Project đang chọn \"{text}\", không phải model tạo video (Veo). "
                            "Mở project trong Flow, bấm vào nút đó chọn model Veo rồi Re-create.")
        m = re.search(r"x\s*(\d+)\s*$", text)
        return int(m.group(1)) if m else None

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

    def download(self, url):
        if not url.startswith(("blob:", "data:")):
            session = requests.Session()
            session.headers["User-Agent"] = self.driver.execute_script("return navigator.userAgent;")
            for c in self.driver.get_cookies():
                session.cookies.set(c["name"], c["value"], domain=c.get("domain"), path=c.get("path", "/"))
            try:
                r = session.get(url, timeout=300)
                # Trang đăng nhập/lỗi trả về HTML: bỏ qua, thử tải bằng trình duyệt.
                if r.ok and r.content and not r.headers.get("Content-Type", "").startswith("text/"):
                    return r.content
            except requests.RequestException:
                pass
        res = self.driver.execute_async_script(FETCH_AS_BASE64_JS, url)
        if not res or not res.get("ok"):
            raise FlowError(f"Không tải được video: {res and res.get('error')}")
        return base64.b64decode(res["data"])

    # ---------- tab và project ----------

    def new_tab(self):
        """Tab đầu dùng luôn tab sẵn có của Chrome, các tab sau mở mới."""
        handles = self.driver.window_handles
        if len(handles) == 1 and self.driver.current_url in ("about:blank", "data:,", "chrome://new-tab-page/"):
            return handles[0]
        self.driver.switch_to.new_window("tab")
        return self.driver.current_window_handle

    def switch(self, handle):
        self.driver.switch_to.window(handle)

    def open_project(self, url):
        self.driver.get(url)
        self._prompt_box()

    def create_project(self):
        """Bấm 'New project' trên trang chủ Flow, trả về link project mới."""
        self.driver.get(FLOW_HOME)
        if not self.click_if_present("new_project_button", 30):
            raise FlowError("Không tìm thấy nút tạo project mới (chưa đăng nhập Google?)")
        end = time.time() + 60
        while time.time() < end:
            url = self.driver.current_url
            if "/project/" in url and self.find("prompt_box"):
                return url
            time.sleep(1)
        raise FlowError("Tạo project mới không thành công")

    # ---------- tạo video: gửi yêu cầu rồi kiểm tra định kỳ ----------

    def submit(self, project_url, image_path, prompt, step):
        """Mở lại project, upload ảnh, nhập prompt, bấm tạo.
        Trả về (danh sách video có sẵn, số thông báo lỗi có sẵn, số video mỗi lần tạo đọc từ Flow hoặc None)."""
        step("Mở project Flow")
        self.open_project(project_url)
        expected = self._read_settings()
        if self.sel.get("mode_dropdown"):
            step("Chọn chế độ Frames to Video")
            self._select_frames_mode(step)
        step("Upload ảnh tham chiếu")
        self._upload_image(image_path)
        step("Nhập prompt")
        self._type_prompt(prompt)
        before = self.stable_video_keys()
        errors_before = self.count_visible("error_message")
        limits_before = self.count_visible("limit_message")
        step("Bấm tạo video")
        self._submit()
        time.sleep(3)
        if self.count_visible("limit_message") > limits_before:
            el = self.find("limit_message")
            raise FlowLimitError(el.text if el else "")
        return before, errors_before, expected

    def check(self, before, errors_before, ignore, elapsed, first_seen, cfg, expected=None):
        """Kiểm tra tab hiện tại. Trả về ({định danh: link} video mới hoặc None nếu chưa xong, lúc thấy video đầu tiên).
        ignore: video đã được tab khác nhận (khi nhiều tab dùng chung 1 project)."""
        new = {k: u for k, u in self.video_srcs().items() if k not in before and k not in ignore}
        generating = self.count_visible("generating_indicator")
        if not new and not generating and self.count_visible("error_message") > errors_before:
            el = self.find("error_message")
            raise FlowError("Flow báo lỗi: " + (el.text if el else ""))
        if new:
            first_seen = first_seen or time.time()
            waited = time.time() - first_seen
            settle = int(cfg.get("settle_seconds", 30))
            if len(new) >= max(1, expected or int(cfg.get("outputs_per_prompt", 1))) or \
                    (waited > settle and not generating) or waited > settle * 3:
                return new, first_seen
        if elapsed > int(cfg.get("timeout_seconds", 600)):
            raise FlowError(f"Quá {int(elapsed)}s mà chưa có video")
        return None, first_seen
