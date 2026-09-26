"""Giao diện Windows cho upload_avatars: chọn file CSV, bấm Chạy."""

import json
import os
import queue
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from upload_avatars import DEFAULT_FOLDER_NAME, process

APP_NAME = "UploadDrive"


def app_dir():
    """Thư mục lưu token, cache, cấu hình (%APPDATA%\\UploadDrive trên Windows)."""
    base = os.environ.get("APPDATA") or str(Path.home() / ".config")
    path = Path(base) / APP_NAME
    path.mkdir(parents=True, exist_ok=True)
    return path


def exe_dir():
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).parent


CONFIG_FILE = app_dir() / "config.json"
TOKEN_FILE = app_dir() / "token.json"
CACHE_FILE = app_dir() / "avatar_cache.json"


def load_config():
    try:
        return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_config(cfg):
    CONFIG_FILE.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("UploadDrive - Upload avatar lên Google Drive")
        self.geometry("760x560")
        self.minsize(640, 460)

        cfg = load_config()
        default_creds = exe_dir() / "credentials.json"
        self.input_var = tk.StringVar()
        self.output_var = tk.StringVar()
        self.creds_var = tk.StringVar(value=cfg.get("credentials") or (str(default_creds) if default_creds.exists() else ""))
        self.folder_id_var = tk.StringVar(value=cfg.get("folder_id", ""))
        self.folder_name_var = tk.StringVar(value=cfg.get("folder_name", DEFAULT_FOLDER_NAME))
        self.status_var = tk.StringVar(value="Sẵn sàng")

        self.messages = queue.Queue()
        self.stop_event = threading.Event()
        self.worker = None
        self.last_output = None

        self._build()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.after(100, self._poll)

    def _build(self):
        pad = {"padx": 8, "pady": 4}
        form = ttk.Frame(self)
        form.pack(fill="x", padx=8, pady=8)
        form.columnconfigure(1, weight=1)

        rows = [
            ("File CSV đầu vào:", self.input_var, self._pick_input),
            ("File CSV đầu ra:", self.output_var, self._pick_output),
            ("File credentials.json:", self.creds_var, self._pick_creds),
        ]
        for r, (label, var, cmd) in enumerate(rows):
            ttk.Label(form, text=label).grid(row=r, column=0, sticky="w", **pad)
            ttk.Entry(form, textvariable=var).grid(row=r, column=1, sticky="ew", **pad)
            ttk.Button(form, text="Chọn...", command=cmd).grid(row=r, column=2, **pad)

        ttk.Label(form, text="ID thư mục Drive (tùy chọn):").grid(row=3, column=0, sticky="w", **pad)
        ttk.Entry(form, textvariable=self.folder_id_var).grid(row=3, column=1, columnspan=2, sticky="ew", **pad)
        ttk.Label(form, text="Tên thư mục (nếu để trống ID):").grid(row=4, column=0, sticky="w", **pad)
        ttk.Entry(form, textvariable=self.folder_name_var).grid(row=4, column=1, columnspan=2, sticky="ew", **pad)

        buttons = ttk.Frame(self)
        buttons.pack(fill="x", padx=8)
        self.run_btn = ttk.Button(buttons, text="▶ Chạy", command=self._start)
        self.run_btn.pack(side="left", padx=8)
        self.stop_btn = ttk.Button(buttons, text="■ Dừng", command=self._stop, state="disabled")
        self.stop_btn.pack(side="left")
        self.open_btn = ttk.Button(buttons, text="Mở file kết quả", command=self._open_output, state="disabled")
        self.open_btn.pack(side="left", padx=8)
        ttk.Button(buttons, text="Đăng xuất Google", command=self._logout).pack(side="right", padx=8)

        self.progress = ttk.Progressbar(self, mode="determinate")
        self.progress.pack(fill="x", padx=16, pady=(10, 2))
        ttk.Label(self, textvariable=self.status_var).pack(anchor="w", padx=16)

        log_frame = ttk.Frame(self)
        log_frame.pack(fill="both", expand=True, padx=16, pady=8)
        self.log_text = tk.Text(log_frame, height=12, wrap="word", state="disabled")
        scroll = ttk.Scrollbar(log_frame, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scroll.set)
        self.log_text.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

    # --- Chọn file ---
    def _pick_input(self):
        path = filedialog.askopenfilename(title="Chọn file CSV reviews", filetypes=[("CSV", "*.csv"), ("Tất cả", "*.*")])
        if path:
            self.input_var.set(path)
            p = Path(path)
            self.output_var.set(str(p.with_name(f"{p.stem}_drive.csv")))

    def _pick_output(self):
        path = filedialog.asksaveasfilename(title="Lưu file kết quả", defaultextension=".csv", filetypes=[("CSV", "*.csv")])
        if path:
            self.output_var.set(path)

    def _pick_creds(self):
        path = filedialog.askopenfilename(title="Chọn credentials.json", filetypes=[("JSON", "*.json"), ("Tất cả", "*.*")])
        if path:
            self.creds_var.set(path)

    # --- Chạy ---
    def _start(self):
        input_path = self.input_var.get().strip()
        creds = self.creds_var.get().strip()
        if not input_path or not Path(input_path).exists():
            messagebox.showwarning(APP_NAME, "Hãy chọn file CSV đầu vào.")
            return
        if not creds or not Path(creds).exists():
            messagebox.showwarning(APP_NAME, "Hãy chọn file credentials.json (xem hướng dẫn trong README).")
            return

        save_config({
            "credentials": creds,
            "folder_id": self.folder_id_var.get().strip(),
            "folder_name": self.folder_name_var.get().strip() or DEFAULT_FOLDER_NAME,
        })
        self._clear_log()
        self.stop_event.clear()
        self.progress["value"] = 0
        self.run_btn["state"] = "disabled"
        self.stop_btn["state"] = "normal"
        self.open_btn["state"] = "disabled"
        self.status_var.set("Đang chạy... (lần đầu sẽ mở trình duyệt để đăng nhập Google)")

        kwargs = dict(
            input_path=input_path,
            output_path=self.output_var.get().strip() or None,
            folder_id=self.folder_id_var.get().strip() or None,
            folder_name=self.folder_name_var.get().strip() or DEFAULT_FOLDER_NAME,
            credentials_file=creds,
            token_file=str(TOKEN_FILE),
            cache_file=str(CACHE_FILE),
            log=lambda msg: self.messages.put(("log", msg)),
            progress=lambda i, n: self.messages.put(("progress", (i, n))),
            stop_event=self.stop_event,
        )
        self.worker = threading.Thread(target=self._run, kwargs=kwargs, daemon=True)
        self.worker.start()

    def _run(self, **kwargs):
        try:
            output, failed = process(**kwargs)
            self.messages.put(("done", (str(output), len(failed))))
        except Exception as e:
            self.messages.put(("error", str(e)))

    def _stop(self):
        self.stop_event.set()
        self.stop_btn["state"] = "disabled"
        self.status_var.set("Đang dừng...")

    def _poll(self):
        try:
            while True:
                kind, data = self.messages.get_nowait()
                if kind == "log":
                    self._append_log(data)
                elif kind == "progress":
                    i, n = data
                    self.progress["maximum"] = n
                    self.progress["value"] = i
                    self.status_var.set(f"Đang xử lý avatar {i}/{n}")
                elif kind == "done":
                    output, n_failed = data
                    self.last_output = output
                    self._finish()
                    self.progress["value"] = self.progress["maximum"]
                    self.open_btn["state"] = "normal"
                    msg = f"Xong! Đã ghi {output}"
                    if n_failed:
                        msg += f"\n{n_failed} avatar lỗi (để trống link). Bấm Chạy lại để thử lại."
                    self.status_var.set(msg.splitlines()[0])
                    messagebox.showinfo(APP_NAME, msg)
                elif kind == "error":
                    self._append_log(f"LỖI: {data}")
                    self._finish()
                    self.status_var.set("Có lỗi, xem log bên dưới")
                    messagebox.showerror(APP_NAME, data)
        except queue.Empty:
            pass
        self.after(100, self._poll)

    def _finish(self):
        self.run_btn["state"] = "normal"
        self.stop_btn["state"] = "disabled"

    # --- Khác ---
    def _append_log(self, msg):
        self.log_text["state"] = "normal"
        self.log_text.insert("end", msg + "\n")
        self.log_text.see("end")
        self.log_text["state"] = "disabled"

    def _clear_log(self):
        self.log_text["state"] = "normal"
        self.log_text.delete("1.0", "end")
        self.log_text["state"] = "disabled"

    def _open_output(self):
        if self.last_output and Path(self.last_output).exists():
            if hasattr(os, "startfile"):
                os.startfile(self.last_output)
            else:
                messagebox.showinfo(APP_NAME, self.last_output)

    def _logout(self):
        if TOKEN_FILE.exists():
            TOKEN_FILE.unlink()
        messagebox.showinfo(APP_NAME, "Đã đăng xuất. Lần chạy tới sẽ đăng nhập lại.")

    def _on_close(self):
        if self.worker and self.worker.is_alive():
            if not messagebox.askyesno(APP_NAME, "Đang chạy. Bạn có chắc muốn thoát?"):
                return
        self.destroy()


if __name__ == "__main__":
    App().mainloop()
