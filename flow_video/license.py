"""Bản quyền theo mã máy: tool gửi mã máy lên máy chủ, admin bấm kích hoạt thì tool mở khoá.

Máy chủ trả về giấy phép ký Ed25519 (kèm selectors). Tool kiểm tra chữ ký bằng khoá công khai
trong license.json, lưu lại để dùng khi mất mạng tới hết hạn offline ghi trong giấy phép.
"""

import base64
import hashlib
import json
import platform
import subprocess
import sys
import threading
import time
from pathlib import Path

import requests
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

APP_VERSION = "1.0"
CHECK_PENDING_SECONDS = 10       # chưa kích hoạt: hỏi lại máy chủ thường xuyên để mở khoá ngay khi admin bấm
CHECK_ACTIVE_SECONDS = 3 * 3600  # đã kích hoạt: hỏi lại định kỳ (để nhận lệnh khoá + selectors mới)


def _windows_ids():
    parts = []
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Cryptography",
                            0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as k:
            parts.append(winreg.QueryValueEx(k, "MachineGuid")[0])
    except OSError:
        pass
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "(Get-CimInstance Win32_BaseBoard).SerialNumber; (Get-CimInstance Win32_Processor).ProcessorId"],
            capture_output=True, text=True, timeout=20, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        ).stdout
        parts += [line.strip() for line in out.splitlines() if line.strip()]
    except (OSError, subprocess.SubprocessError):
        pass
    return parts


def machine_id():
    """Mã máy dạng FV-XXXX-XXXX-XXXX-XXXX: cùng máy luôn ra cùng mã (đổi khi cài lại Windows / thay bo mạch)."""
    if sys.platform == "win32":
        parts = _windows_ids()
    else:
        parts = []
        for f in ("/etc/machine-id", "/var/lib/dbus/machine-id"):
            try:
                parts.append(Path(f).read_text().strip())
                break
            except OSError:
                pass
    if not parts:
        import uuid
        parts = [str(uuid.getnode()), platform.node()]
    digest = hashlib.sha256("|".join(parts).encode()).digest()
    code = base64.b32encode(digest).decode()[:16]
    return "FV-" + "-".join(code[i:i + 4] for i in range(0, 16, 4))


class License:
    def __init__(self, config_file: Path, cache_file: Path):
        cfg = json.loads(config_file.read_text(encoding="utf-8"))
        self.server = cfg.get("server", "").rstrip("/")
        self.public_key = Ed25519PublicKey.from_public_bytes(base64.b64decode(cfg["public_key"])) \
            if cfg.get("public_key") else None
        self.cache_file = cache_file
        self.machine_id = machine_id()
        self.status = "checking"     # checking | active | pending | blocked | error
        self.message = ""
        self.selectors = None
        self.valid_until = 0
        self.lock = threading.Lock()
        self.wake = threading.Event()
        self._load_cache()

    @property
    def active(self):
        # Hết hạn offline (lâu không hỏi được máy chủ) thì tự khoá, kể cả khi tool đang mở.
        return self.status == "active" and time.time() < self.valid_until

    def info(self):
        status = self.status
        if status == "active" and not self.active:
            status = "error"
        return {"machine_id": self.machine_id, "status": status, "message": self.message}

    def _verify(self, lic):
        """Giấy phép hợp lệ (đúng chữ ký, đúng máy, còn hạn offline) thì trả về nội dung, không thì None."""
        if not self.public_key or not lic:
            return None
        try:
            self.public_key.verify(base64.b64decode(lic["sig"]), lic["payload"].encode())
            data = json.loads(lic["payload"])
        except (InvalidSignature, KeyError, ValueError, TypeError):
            return None
        if data.get("machine_id") != self.machine_id or data.get("status") != "active":
            return None
        if data.get("valid_until", 0) < time.time():
            return None
        return data

    def _apply(self, data):
        self.status, self.message, self.selectors = "active", "", data.get("selectors")
        self.valid_until = data["valid_until"]

    def _load_cache(self):
        try:
            data = self._verify(json.loads(self.cache_file.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            data = None
        if data:
            self._apply(data)

    def check(self):
        """Hỏi máy chủ 1 lần và cập nhật trạng thái."""
        if not self.server:
            # Chưa cấu hình máy chủ (chạy thử từ mã nguồn): không khoá.
            with self.lock:
                self.status, self.message, self.valid_until = "active", "Chưa cấu hình máy chủ bản quyền", float("inf")
            return
        if not self.public_key:
            with self.lock:
                self.status, self.message = "error", "Thiếu khoá công khai (public_key) trong license.json"
            return
        try:
            r = requests.post(f"{self.server}/api/check", timeout=20, json={
                "machine_id": self.machine_id, "app_version": APP_VERSION, "hostname": platform.node()})
            res = r.json()
        except (requests.RequestException, ValueError) as e:
            with self.lock:
                # Mất mạng: vẫn dùng giấy phép đã lưu nếu còn hạn offline.
                if not self.active:
                    self.status, self.message = "error", f"Không kết nối được máy chủ bản quyền: {e}"
            return
        with self.lock:
            if res.get("status") == "active":
                data = self._verify(res.get("license"))
                if data:
                    self._apply(data)
                    self.cache_file.write_text(json.dumps(res["license"]), encoding="utf-8")
                else:
                    self.status, self.message = "error", "Giấy phép từ máy chủ không hợp lệ (sai khoá công khai?)"
            elif res.get("status") in ("pending", "blocked"):
                self.status, self.message, self.selectors = res["status"], "", None
                self.cache_file.unlink(missing_ok=True)
            else:
                self.status, self.message = "error", res.get("error") or f"Máy chủ trả lời lạ (HTTP {r.status_code})"

    def run(self):
        """Luồng chạy nền: hỏi máy chủ ngay, rồi định kỳ (hoặc khi bấm "Kiểm tra lại")."""
        while True:
            self.check()
            self.wake.wait(CHECK_ACTIVE_SECONDS if self.active else CHECK_PENDING_SECONDS)
            self.wake.clear()
