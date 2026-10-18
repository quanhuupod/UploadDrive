"""Giao diện cho video_clone: chọn video mẫu + ảnh nhân vật, bấm Phân tích, copy prompt từng shot."""

import json
import os
import queue
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, scrolledtext, ttk

from PIL import Image, ImageTk

from video_clone import PROVIDERS, process

APP_NAME = "VideoClone"


def app_dir():
    """Thư mục lưu cấu hình (%APPDATA%\\VideoClone trên Windows)."""
    base = os.environ.get("APPDATA") or str(Path.home() / ".config")
    path = Path(base) / APP_NAME
    path.mkdir(parents=True, exist_ok=True)
    return path


CONFIG_FILE = app_dir() / "config.json"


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
        self.title("VideoClone - Phân tích video ra prompt ảnh + video")
        self.geometry("1100x760")
        self.minsize(900, 640)

        self.cfg = load_config()
        provider = self.cfg.get("provider", "gemini")
        self.video_var = tk.StringVar()
        self.out_var = tk.StringVar()
        self.provider_var = tk.StringVar(value=provider)
        self.model_var = tk.StringVar(value=self.cfg.get(f"model_{provider}", PROVIDERS[provider][0]))
        self.key_var = tk.StringVar(value=self.cfg.get(f"key_{provider}", ""))
        self.frames_var = tk.IntVar(value=self.cfg.get("frames", 3))
        self.threshold_var = tk.DoubleVar(value=self.cfg.get("threshold", 0.3))
        self.max_len_var = tk.DoubleVar(value=self.cfg.get("max_len", 8.0))
        self.max_shots_var = tk.IntVar(value=self.cfg.get("max_shots", 40))
        self.merge_var = tk.BooleanVar(value=self.cfg.get("merge", False))
        self.status_var = tk.StringVar(value="Sẵn sàng")
        self.refs = []

        self.messages = queue.Queue()
        self.stop_event = threading.Event()
        self.worker = None
        self.result = None
        self.thumb = None

        self._build()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.after(100, self._poll)

    # ---------- giao diện ----------
    def _build(self):
        pad = {"padx": 6, "pady": 3}
        form = ttk.Frame(self)
        form.pack(fill="x", padx=8, pady=6)
        form.columnconfigure(1, weight=1)

        ttk.Label(form, text="Video mẫu:").grid(row=0, column=0, sticky="w", **pad)
        ttk.Entry(form, textvariable=self.video_var).grid(row=0, column=1, sticky="ew", **pad)
        ttk.Button(form, text="Chọn...", command=self._pick_video).grid(row=0, column=2, **pad)

        ttk.Label(form, text="Ảnh nhân vật:").grid(row=1, column=0, sticky="w", **pad)
        self.refs_label = ttk.Label(form, text="(chưa chọn)", foreground="gray")
        self.refs_label.grid(row=1, column=1, sticky="w", **pad)
        ttk.Button(form, text="Chọn ảnh...", command=self._pick_refs).grid(row=1, column=2, **pad)

        ttk.Label(form, text="Thư mục đầu ra:").grid(row=2, column=0, sticky="w", **pad)
        ttk.Entry(form, textvariable=self.out_var).grid(row=2, column=1, sticky="ew", **pad)
        ttk.Button(form, text="Chọn...", command=self._pick_out).grid(row=2, column=2, **pad)

        ai = ttk.Frame(form)
        ai.grid(row=3, column=0, columnspan=3, sticky="ew")
        ai.columnconfigure(5, weight=1)
        ttk.Label(ai, text="AI phân tích:").grid(row=0, column=0, **pad)
        for col, (value, text) in enumerate([("gemini", "Gemini (xem cả video)"), ("claude", "Claude (xem keyframe)")], 1):
            ttk.Radiobutton(ai, text=text, value=value, variable=self.provider_var,
                            command=self._provider_changed).grid(row=0, column=col, **pad)
        ttk.Label(ai, text="Model:").grid(row=0, column=3, **pad)
        self.model_box = ttk.Combobox(ai, textvariable=self.model_var, width=24,
                                      values=PROVIDERS[self.provider_var.get()])
        self.model_box.grid(row=0, column=4, sticky="w", **pad)
        ttk.Label(ai, text="API key:").grid(row=1, column=0, sticky="w", **pad)
        ttk.Entry(ai, textvariable=self.key_var, show="•").grid(row=1, column=1, columnspan=5, sticky="ew", **pad)

        opts = ttk.Frame(form)
        opts.grid(row=4, column=0, columnspan=3, sticky="w")
        ttk.Label(opts, text="Keyframe/shot:").pack(side="left", **pad)
        ttk.Spinbox(opts, from_=1, to=6, width=4, textvariable=self.frames_var).pack(side="left")
        ttk.Label(opts, text="Độ nhạy cắt cảnh (nhỏ = nhạy):").pack(side="left", **pad)
        ttk.Spinbox(opts, from_=0.1, to=0.9, increment=0.05, width=5, textvariable=self.threshold_var).pack(side="left")
        ttk.Label(opts, text="Shot dài tối đa (s):").pack(side="left", **pad)
        ttk.Spinbox(opts, from_=3, to=10, increment=1, width=4, textvariable=self.max_len_var).pack(side="left")
        ttk.Label(opts, text="Số shot tối đa:").pack(side="left", **pad)
        ttk.Spinbox(opts, from_=1, to=200, width=5, textvariable=self.max_shots_var).pack(side="left")
        ttk.Checkbutton(opts, text="1 mạch: mỗi đoạn ≤10s chỉ 1 prompt ảnh + 1 prompt video",
                        variable=self.merge_var, command=self._merge_changed).pack(side="left", padx=10)

        ttk.Label(form, text="Yêu cầu thêm:").grid(row=5, column=0, sticky="nw", **pad)
        self.notes = tk.Text(form, height=2, wrap="word")
        self.notes.grid(row=5, column=1, columnspan=2, sticky="ew", **pad)
        self.notes.insert("1.0", self.cfg.get("notes", ""))

        buttons = ttk.Frame(self)
        buttons.pack(fill="x", padx=8)
        self.run_btn = ttk.Button(buttons, text="Phân tích", command=self._start)
        self.run_btn.pack(side="left", padx=4)
        self.stop_btn = ttk.Button(buttons, text="Dừng", command=self._stop, state="disabled")
        self.stop_btn.pack(side="left", padx=4)
        ttk.Button(buttons, text="Mở kết quả cũ...", command=self._open_result).pack(side="left", padx=4)
        self.open_btn = ttk.Button(buttons, text="Mở thư mục đầu ra", command=self._open_folder, state="disabled")
        self.open_btn.pack(side="left", padx=4)
        self.progress = ttk.Progressbar(buttons, mode="indeterminate", length=160)
        self.progress.pack(side="right", padx=4)
        ttk.Label(buttons, textvariable=self.status_var).pack(side="right", padx=8)

        body = ttk.PanedWindow(self, orient="horizontal")
        body.pack(fill="both", expand=True, padx=8, pady=6)

        left = ttk.Frame(body)
        self.shot_list = ttk.Treeview(left, columns=("time", "summary"), show="headings", selectmode="browse")
        self.shot_list.heading("time", text="Shot")
        self.shot_list.heading("summary", text="Nội dung")
        self.shot_list.column("time", width=110, stretch=False)
        self.shot_list.column("summary", width=220)
        self.shot_list.pack(fill="both", expand=True)
        self.shot_list.bind("<<TreeviewSelect>>", lambda e: self._show_shot())
        self.thumb_label = ttk.Label(left)
        self.thumb_label.pack(pady=4)
        ttk.Button(left, text="Copy nhân vật + style chung", command=self._copy_bible).pack(fill="x")
        body.add(left, weight=1)

        right = ttk.Frame(body)
        self.boxes = {}
        for key, title in [("image_prompt", "Bước 1 - Prompt tạo ảnh (GPT Image, đính kèm ảnh nhân vật)"),
                           ("video_prompt", "Bước 2 - Prompt video (Google Flow, ảnh bước 1 làm frame đầu)"),
                           ("notes_vi", "Ghi chú")]:
            head = ttk.Frame(right)
            head.pack(fill="x")
            ttk.Label(head, text=title, font=("", 10, "bold")).pack(side="left")
            if key != "notes_vi":
                ttk.Button(head, text="Copy", command=lambda k=key: self._copy(k)).pack(side="right")
            box = scrolledtext.ScrolledText(right, height=4 if key == "notes_vi" else 10, wrap="word")
            box.pack(fill="both", expand=key != "notes_vi", pady=(0, 6))
            self.boxes[key] = box
        ttk.Label(right, text="Log:").pack(anchor="w")
        self.log_box = scrolledtext.ScrolledText(right, height=6, state="disabled", wrap="word")
        self.log_box.pack(fill="x")
        body.add(right, weight=3)

    # ---------- chọn file ----------
    def _pick_video(self):
        path = filedialog.askopenfilename(title="Chọn video mẫu", filetypes=[
            ("Video", "*.mp4 *.mov *.mkv *.webm *.avi *.m4v"), ("Tất cả", "*.*")])
        if path:
            self.video_var.set(path)
            p = Path(path)
            self.out_var.set(str(p.with_name(p.stem + "_prompts")))

    def _pick_refs(self):
        paths = filedialog.askopenfilenames(title="Chọn ảnh nhân vật tham chiếu (chọn được nhiều ảnh)",
                                            filetypes=[("Ảnh", "*.png *.jpg *.jpeg *.webp")])
        if paths:
            self.refs = list(paths)
            self.refs_label.config(text=", ".join(Path(p).name for p in self.refs), foreground="")

    def _pick_out(self):
        path = filedialog.askdirectory(title="Chọn thư mục đầu ra")
        if path:
            self.out_var.set(path)

    def _merge_changed(self):
        # Flow tạo tối đa khoảng 10s/lần; chế độ thường để 8s cho an toàn
        self.max_len_var.set(10.0 if self.merge_var.get() else 8.0)

    def _provider_changed(self):
        self._remember_provider_fields(self.cfg.get("provider", "gemini"))
        provider = self.provider_var.get()
        self.cfg["provider"] = provider
        self.model_box.config(values=PROVIDERS[provider])
        self.model_var.set(self.cfg.get(f"model_{provider}", PROVIDERS[provider][0]))
        self.key_var.set(self.cfg.get(f"key_{provider}", ""))

    def _remember_provider_fields(self, provider):
        self.cfg[f"model_{provider}"] = self.model_var.get().strip()
        self.cfg[f"key_{provider}"] = self.key_var.get().strip()

    # ---------- chạy ----------
    def _start(self):
        video, out = self.video_var.get().strip(), self.out_var.get().strip()
        provider, key, model = self.provider_var.get(), self.key_var.get().strip(), self.model_var.get().strip()
        if not video or not Path(video).exists():
            return messagebox.showerror(APP_NAME, "Chưa chọn video mẫu.")
        if not self.refs:
            return messagebox.showerror(APP_NAME, "Chưa chọn ảnh nhân vật tham chiếu.")
        if not out:
            return messagebox.showerror(APP_NAME, "Chưa chọn thư mục đầu ra.")
        if not key and not (provider == "claude" and os.environ.get("ANTHROPIC_API_KEY")):
            return messagebox.showerror(APP_NAME, "Chưa nhập API key.")
        try:
            frames, threshold = int(self.frames_var.get()), float(self.threshold_var.get())
            max_len, max_shots = float(self.max_len_var.get()), int(self.max_shots_var.get())
        except (tk.TclError, ValueError):
            return messagebox.showerror(APP_NAME, "Tuỳ chọn số không hợp lệ.")
        notes = self.notes.get("1.0", "end").strip()
        merge = bool(self.merge_var.get())

        self.cfg["provider"] = provider
        self._remember_provider_fields(provider)
        self.cfg.update(frames=frames, threshold=threshold, max_len=max_len, max_shots=max_shots, notes=notes,
                        merge=merge)
        save_config(self.cfg)

        self.stop_event.clear()
        self.run_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        self.progress.start(12)
        self.status_var.set("Đang chạy...")

        def work():
            try:
                result = process(video, self.refs, out, provider, key, model, notes, frames, threshold,
                                 max_len=max_len, max_shots=max_shots,
                                 log=lambda m: self.messages.put(("log", m)), stop_event=self.stop_event,
                                 merge=merge)
                self.messages.put(("done", (result, out)))
            except Exception as e:
                self.messages.put(("error", str(e)))

        self.worker = threading.Thread(target=work, daemon=True)
        self.worker.start()

    def _stop(self):
        self.stop_event.set()
        self.status_var.set("Đang dừng sau bước hiện tại...")

    def _poll(self):
        try:
            while True:
                kind, payload = self.messages.get_nowait()
                if kind == "log":
                    self._log(payload)
                    continue
                self.progress.stop()
                self.run_btn.config(state="normal")
                self.stop_btn.config(state="disabled")
                if kind == "done":
                    result, out = payload
                    self._load_result(result, out)
                    self.status_var.set(f"Xong {len(result['shots'])} shot")
                else:
                    self._log("Lỗi: " + payload)
                    self.status_var.set("Lỗi")
                    messagebox.showerror(APP_NAME, payload)
        except queue.Empty:
            pass
        self.after(100, self._poll)

    def _log(self, text):
        self.log_box.config(state="normal")
        self.log_box.insert("end", text + "\n")
        self.log_box.see("end")
        self.log_box.config(state="disabled")

    # ---------- kết quả ----------
    def _open_result(self):
        path = filedialog.askopenfilename(title="Chọn prompts.json", filetypes=[("prompts.json", "*.json")])
        if not path:
            return
        try:
            result = json.loads(Path(path).read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            return messagebox.showerror(APP_NAME, f"Không đọc được file: {e}")
        self._load_result(result, str(Path(path).parent))

    def _load_result(self, result, out):
        self.result = result
        self.out_var.set(out)
        self.open_btn.config(state="normal")
        self.shot_list.delete(*self.shot_list.get_children())
        for i, s in enumerate(result["shots"]):
            self.shot_list.insert("", "end", iid=str(i), values=(
                f"#{s['index']}  {s['start']:.1f}-{s['end']:.1f}s", s.get("summary_vi", "")))
        if result["shots"]:
            self.shot_list.selection_set("0")

    def _current_shot(self):
        sel = self.shot_list.selection()
        return self.result["shots"][int(sel[0])] if self.result and sel else None

    def _show_shot(self):
        shot = self._current_shot()
        if not shot:
            return
        for key, box in self.boxes.items():
            box.delete("1.0", "end")
            text = shot.get(key, "")
            if key == "notes_vi" and shot.get("summary_vi"):
                text = shot["summary_vi"] + ("\n\n" + text if text else "")
            box.insert("1.0", text)
        frames = shot.get("frames") or []
        frame = Path(frames[0]) if frames else None
        if frame and not frame.is_absolute():
            frame = Path(self.out_var.get()) / frame
        try:
            img = Image.open(frame)
            img.thumbnail((320, 200))
            self.thumb = ImageTk.PhotoImage(img)
            self.thumb_label.config(image=self.thumb, text="")
        except (OSError, TypeError, AttributeError):
            self.thumb_label.config(image="", text="(không có keyframe)")

    def _copy(self, key):
        text = self.boxes[key].get("1.0", "end").strip()
        if text:
            self.clipboard_clear()
            self.clipboard_append(text)
            self.status_var.set("Đã copy")

    def _copy_bible(self):
        if not self.result:
            return
        text = (f"CHARACTER: {self.result.get('character_description', '')}\n\n"
                f"STYLE: {self.result.get('style_bible', '')}")
        self.clipboard_clear()
        self.clipboard_append(text)
        self.status_var.set("Đã copy nhân vật + style")

    def _open_folder(self):
        path = self.out_var.get()
        if not Path(path).exists():
            return
        if sys.platform == "win32":
            os.startfile(path)
        else:
            import subprocess
            subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", path])

    def _on_close(self):
        if self.worker and self.worker.is_alive():
            if not messagebox.askyesno(APP_NAME, "Đang chạy, thoát luôn?"):
                return
            self.stop_event.set()
        self.destroy()


if __name__ == "__main__":
    App().mainloop()
