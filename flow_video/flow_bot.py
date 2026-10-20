"""Điều khiển Chrome (Selenium) để tạo video trên Google Flow: upload ảnh, nhập prompt, chờ, tải video."""

import base64
import json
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
from selenium.webdriver.common.action_chains import ActionChains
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

# Chữ của 1 phần tử, bỏ các icon (mat-icon...) vì chữ của icon dính vào nhãn, vd. "videocamVideo".
LABEL_JS = """
const c = arguments[0].cloneNode(true);
c.querySelectorAll('mat-icon, [data-mat-icon-type], .material-icons, .material-symbols-outlined, .google-symbols')
  .forEach(i => i.remove());
return c.textContent;
"""

# Video trên trang theo thứ tự hiển thị (Flow xếp mới nhất lên đầu).
# Flow mới: mỗi video là 1 ô (flow-video-tile) chỉ có ảnh thu nhỏ .../image/<mã video>, chưa có <video>;
# ô chưa có ảnh thu nhỏ = đang tạo. Trang kiểu cũ: thẻ <video> có sẵn link.
VIDEO_SRCS_JS = """
const [tileSel, thumbSel] = arguments;
const items = [];
let pending = 0;
if (tileSel) document.querySelectorAll(tileSel).forEach(t => {
  const img = t.querySelector(thumbSel);
  if (!img || !img.src) { pending++; return; }
  const m = img.src.match(/\\/image\\/([0-9a-fA-F-]{16,})/);
  items.push('tile:' + (m ? m[1] : img.src.split('?')[0]));
});
document.querySelectorAll('video').forEach(v => {
  if (tileSel && v.closest(tileSel)) return;
  const src = v.currentSrc || v.src || (v.querySelector('source') || {}).src;
  if (src) items.push(src);
});
return {items, pending};
"""

# Link video đang phát bên trong 1 ô (sau khi rê chuột vào) hoặc bất kỳ <video> nào trên trang.
TILE_VIDEO_JS = """
const [img, tileSel] = arguments;
const scope = (img && tileSel && img.closest(tileSel)) || document;
const v = scope.querySelector('video');
return v ? (v.currentSrc || v.src || (v.querySelector('source') || {}).src || '') : '';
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


class FlowNotReady(FlowError):
    """Video đã hiện trên trang nhưng chưa lấy được file (vd. Flow chưa cho phát): thử lại lần kiểm tra sau."""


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

    def _scan_videos(self):
        try:
            res = self.driver.execute_script(VIDEO_SRCS_JS, self.sel.get("video_tile", ""),
                                             self.sel.get("video_tile_thumbnail", "img"))
        except WebDriverException:
            return {}, 0
        out = {}
        for item in res.get("items", []):
            out[item if item.startswith("tile:") else video_key(item)] = item
        return out, int(res.get("pending", 0))

    def video_srcs(self):
        """{định danh video: cách lấy ("tile:<mã>" hoặc link)} của các video đã xong trên trang, mới nhất trước."""
        return self._scan_videos()[0]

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
            base.with_suffix(".json").write_text(json.dumps(self.diagnose(), indent=2, ensure_ascii=False), encoding="utf-8")
            return str(base) + ".png/.html/.json"
        except Exception:
            return ""

    def diagnose(self):
        """Những gì tool "nhìn thấy" trên trang: để biết vì sao không nhận ra video / tưởng Flow vẫn đang tạo."""
        def texts(key):
            out = []
            for el in self._elements(key):
                try:
                    if el.is_displayed():
                        out.append(" ".join((el.text or "").split())[:120])
                except StaleElementReferenceException:
                    pass
            return out
        info = {"url": self.driver.current_url, "videos": list(self.video_srcs().values()),
                "generating_indicator": texts("generating_indicator"), "error_message": texts("error_message"),
                "limit_message": texts("limit_message")}
        try:
            info["media_counts"] = self.driver.execute_script(
                "return {video: document.querySelectorAll('video').length, img: document.querySelectorAll('img').length,"
                " source: document.querySelectorAll('video source').length};")
        except WebDriverException:
            pass
        return info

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

    def _asset_item(self, name, timeout=0.0):
        """Ảnh có tên `name` trong bảng thư viện mở từ nút + (ảnh đã tải lên Flow)."""
        end = time.time() + timeout
        while True:
            for tpl in self.sel.get("asset_item") or []:
                for el in self.driver.find_elements(By.XPATH, tpl.replace("{name}", name)):
                    try:
                        if el.is_displayed():
                            return el
                    except StaleElementReferenceException:
                        continue
            if time.time() >= end:
                return None
            time.sleep(1)

    def _upload_image(self, image_path):
        """Bấm + → (tải ảnh lên nếu thư viện chưa có) → chọn đúng ảnh → "Thêm vào câu lệnh"."""
        image_path = Path(image_path)
        self.driver.execute_script(PATCH_FILE_PICKER_JS)
        self.driver.execute_script("window.__fvFileInput = null;")
        self.click_if_present("clear_frame_button", 1)

        if self.click_if_present("add_frame_button", 10):
            time.sleep(1.5)
        picker = bool(self.sel.get("add_to_prompt_button"))
        item = self._asset_item(image_path.name, 2) if picker else None
        if not item:
            inp = None
            if self.click_if_present("upload_button", 5):
                time.sleep(1)
                inp = self.driver.execute_script("return window.__fvFileInput;")
            if not inp:
                inp = self.find("file_input", 5, visible=False)
            if not inp:
                raise FlowError("Không tìm thấy chỗ tải ảnh lên trong Flow")
            inp.send_keys(str(image_path.resolve()))
            self.click_if_present("crop_confirm_button", 3)
            if picker:
                item = self._asset_item(image_path.name, 120)
                if not item:
                    raise FlowError(f"Đã tải ảnh lên nhưng không thấy \"{image_path.name}\" trong thư viện của Flow")
        if not picker:
            return
        self.click(item)
        time.sleep(0.8)
        end = time.time() + 30
        while True:
            btn = self.find("add_to_prompt_button")
            try:
                if btn and btn.is_enabled() and btn.get_attribute("aria-disabled") != "true":
                    self.click(btn)
                    break
            except StaleElementReferenceException:
                pass
            if time.time() > end:
                raise FlowError("Không bấm được \"Thêm vào câu lệnh\" (ảnh chưa tải xong?)")
            time.sleep(1)
        # Bảng thư viện đóng lại khi đã thêm ảnh vào câu lệnh.
        end = time.time() + 10
        while self.find("add_to_prompt_button") and time.time() < end:
            time.sleep(0.5)
        if self.find("add_to_prompt_button"):
            raise FlowError("Đã bấm \"Thêm vào câu lệnh\" nhưng bảng thư viện vẫn mở")

    # ---------- bảng cài đặt cạnh ô prompt (Video/Hình ảnh, tỉ lệ, model, độ phân giải, thời lượng, xN) ----------

    def _label(self, el):
        """Chữ hiển thị của 1 nút, không lẫn tên icon."""
        text = self.driver.execute_script(LABEL_JS, el) or ""
        text = re.sub(r"\b[a-z]+(?:_[a-z0-9]+)+\b", " ", text)  # icon viết bằng chữ không nằm trong mat-icon
        return " ".join(text.split())

    def _settings_text(self):
        btn = self.find("settings_button", 5)
        return (btn, self._label(btn)) if btn else (None, "")

    def _overlay_click(self, labels, contains=False):
        """Bấm nút/mục trong bảng đang mở có chữ đúng bằng 1 trong labels (contains=True: chỉ cần chứa)."""
        wanted = [l.lower() for l in labels]
        for el in self._elements("settings_option"):
            try:
                if not el.is_displayed():
                    continue
                text = self._label(el).lower()
            except StaleElementReferenceException:
                continue
            words = text.split()
            ok = any(w in text for w in wanted) if contains else any(
                text == w or " ".join(words[:len(w.split())]) == w or " ".join(words[-len(w.split()):]) == w
                for w in wanted)
            if ok:
                self.click(el)
                time.sleep(0.6)
                return True
        return False

    def apply_settings(self, fs, step):
        """Chỉnh bảng cài đặt Flow theo cấu hình của tool rồi đọc lại.
        fs: {"mode": "frames"/"ingredients"/"", "aspect": "9:16"/"", "model": "...", "resolution": "720p"/"",
             "duration": 10/0, "count": 1/0}; giá trị rỗng/0 = giữ nguyên trong Flow.
        Trả về số video mỗi lần tạo (None nếu không đọc được)."""
        fs = fs or {}
        btn, text = self._settings_text()
        if not btn:
            return None
        image_mode = any(k.lower() in text.lower() for k in self.sel.get("image_model_keywords") or [])
        changes = [(k, v) for k, v in fs.items() if v]
        if image_mode or changes:
            step("Chỉnh cài đặt video trên Flow")
            self.click(btn)
            time.sleep(1)
            body = self.driver.find_element(By.TAG_NAME, "body")
            try:
                if not self._overlay_click(["Video"]):
                    raise FlowError("Không mở được bảng cài đặt của Flow (không thấy nút Video)")
                labels = {
                    "mode": {"frames": ["Khung hình", "Frames"], "ingredients": ["Thành phần", "Ingredients"]}.get(fs.get("mode")),
                    "aspect": [fs["aspect"]] if fs.get("aspect") else None,
                    "resolution": [fs["resolution"]] if fs.get("resolution") else None,
                    "duration": [f"{fs['duration']} giây", f"{fs['duration']}s", f"{fs['duration']} sec"] if fs.get("duration") else None,
                    "count": [f"x{fs['count']}"] if fs.get("count") else None,
                }
                names = {"mode": "kiểu tham chiếu", "aspect": "tỉ lệ khung hình", "resolution": "độ phân giải",
                         "duration": "thời lượng", "count": "số video mỗi lần tạo"}
                for key in ("mode", "aspect"):
                    if labels[key] and not self._overlay_click(labels[key]):
                        raise FlowError(f"Không chọn được {names[key]} \"{labels[key][0]}\" trong Flow")
                if fs.get("model"):
                    dropdown = self.find("settings_model_dropdown", 2)
                    if not dropdown:
                        raise FlowError("Không thấy ô chọn model trong bảng cài đặt Flow")
                    if fs["model"].lower() not in self._label(dropdown).lower():
                        self.click(dropdown)
                        time.sleep(0.8)
                        if not self._overlay_click([fs["model"]], contains=True):
                            body.send_keys(Keys.ESCAPE)
                            raise FlowError(f"Không thấy model \"{fs['model']}\" trong danh sách model của Flow")
                for key in ("resolution", "duration", "count"):
                    if labels[key] and not self._overlay_click(labels[key]):
                        raise FlowError(f"Không chọn được {names[key]} \"{labels[key][0]}\" trong Flow")
            finally:
                body.send_keys(Keys.ESCAPE)
                time.sleep(0.8)
            btn, text = self._settings_text()
            for key, ok in (("resolution", fs.get("resolution", "").lower() in text.lower()),
                            ("duration", not fs.get("duration") or re.search(rf"\b{fs.get('duration')}\s*(giây|s\b|sec)", text)),
                            ("count", not fs.get("count") or re.search(rf"x\s*{fs.get('count')}\s*$", text))):
                if not ok:
                    raise FlowError(f"Đã chỉnh nhưng Flow vẫn hiện \"{text}\" (sai {key})")
        if any(k.lower() in text.lower() for k in self.sel.get("image_model_keywords") or []):
            raise FlowError(f"Project vẫn đang ở chế độ tạo ảnh (\"{text}\")")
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

    def _tile_video_url(self, media_id):
        """Link mp4 của ô video có mã media_id: rê chuột vào ô cho Flow phát xem trước;
        không được thì bấm mở video ra rồi quay lại."""
        css = f"{self.sel.get('video_tile', 'flow-video-tile')} {self.sel.get('video_tile_thumbnail', 'img')}[src*='{media_id}']"
        imgs = self.driver.find_elements(By.CSS_SELECTOR, css)
        if not imgs:
            raise FlowNotReady("ô video chưa hiện trên trang")
        img, tile_sel = imgs[0], self.sel.get("video_tile", "")
        self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", img)
        ActionChains(self.driver).move_to_element(img).perform()
        end = time.time() + 8
        while time.time() < end:
            src = self.driver.execute_script(TILE_VIDEO_JS, img, tile_sel)
            if src:
                try:  # đưa chuột ra khỏi ô (về ô prompt) cho Flow dừng xem trước
                    ActionChains(self.driver).move_to_element(self._prompt_box()).perform()
                except WebDriverException:
                    pass
                return src
            time.sleep(0.5)
        # Mở video ra xem (trang chi tiết) để lấy link, rồi quay lại project.
        url_before = self.driver.current_url
        self.click(img)
        try:
            end = time.time() + 20
            while time.time() < end:
                src = self.driver.execute_script(TILE_VIDEO_JS, None, "")
                if src:
                    return src
                time.sleep(0.5)
            raise FlowNotReady("không lấy được link video (rê chuột và mở video đều không thấy)")
        finally:
            if self.driver.current_url != url_before:
                self.driver.back()
                self._prompt_box()
            else:
                self.driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ESCAPE)
            time.sleep(1)

    def download(self, url):
        if url.startswith("tile:"):
            url = self._tile_video_url(url[5:])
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
        handle = self.driver.current_window_handle
        self.switch(handle)
        return handle

    def switch(self, handle):
        """Chuyển sang tab và đưa nó lên trước: Selenium chỉ đổi tab nhận lệnh, còn trên màn hình
        tab cũ vẫn hiện; tab nằm nền bị Chrome coi là ẩn, ngừng vẽ nên bảng/menu của Flow có thể không mở."""
        self.driver.switch_to.window(handle)
        try:
            self.driver.execute_cdp_cmd("Page.bringToFront", {})
        except WebDriverException:
            pass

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

    def submit(self, project_url, image_path, prompt, step, flow_settings=None):
        """Mở lại project, upload ảnh, nhập prompt, bấm tạo.
        Trả về (danh sách video có sẵn, số thông báo lỗi có sẵn, số video mỗi lần tạo đọc từ Flow hoặc None)."""
        step("Mở project Flow")
        self.open_project(project_url)
        expected = self.apply_settings(flow_settings, step)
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
        videos, pending = self._scan_videos()
        new = {k: u for k, u in videos.items() if k not in before and k not in ignore}
        generating = pending or self.count_visible("generating_indicator")
        if not new and self.count_visible("error_message") > errors_before:
            el = self.find("error_message")
            raise FlowError("Flow báo lỗi: " + (el.text if el else ""))
        if new:
            first_seen = first_seen or time.time()
            waited = time.time() - first_seen
            settle = int(cfg.get("settle_seconds", 30))
            need = max(1, expected or int(cfg.get("outputs_per_prompt", 1)))
            # Chỉ nhận khi Flow đã tạo xong (hết hiện %): video cũ có thể hiện muộn trong lúc đang tạo.
            # Flow xếp video mới nhất lên đầu, nên lấy đúng `need` video đầu tiên theo thứ tự trên trang.
            if (not generating and (len(new) >= need or waited > settle)) or waited > settle * 3:
                return dict(list(new.items())[:need]), first_seen
        if elapsed > int(cfg.get("timeout_seconds", 600)):
            raise FlowError(f"Quá {int(elapsed)}s mà chưa có video")
        return None, first_seen
