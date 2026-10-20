"""Lưu danh sách job (ảnh + prompt) và các lần tạo video (version) vào jobs.json."""

import copy
import json
import threading
import time
import uuid
from pathlib import Path


def _id():
    return uuid.uuid4().hex[:10]


class Store:
    def __init__(self, root: Path):
        self.root = root
        self.images_dir = root / "images"
        self.videos_dir = root / "videos"
        self.images_dir.mkdir(parents=True, exist_ok=True)
        self.videos_dir.mkdir(parents=True, exist_ok=True)
        self.file = root / "jobs.json"
        self.lock = threading.RLock()
        try:
            self.jobs = json.loads(self.file.read_text(encoding="utf-8"))
        except OSError:
            self.jobs = []
        except ValueError:
            # File hỏng: giữ lại bản hỏng thay vì ghi đè mất lịch sử.
            self.file.replace(self.file.with_name(f"jobs.broken-{int(time.time())}.json"))
            self.jobs = []

    def save(self):
        with self.lock:
            tmp = self.file.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.jobs, indent=2, ensure_ascii=False), encoding="utf-8")
            tmp.replace(self.file)

    def snapshot(self):
        with self.lock:
            return copy.deepcopy(self.jobs)

    def get(self, job_id):
        with self.lock:
            return next((j for j in self.jobs if j["id"] == job_id), None)

    def get_version(self, job_id, ver_id):
        job = self.get(job_id)
        if not job:
            return None, None
        return job, next((v for v in job["versions"] if v["id"] == ver_id), None)

    def add_job(self, image_name, image_bytes, prompt, project="", flow=None):
        job_id = _id()
        ext = Path(image_name).suffix.lower() or ".png"
        image_file = f"{job_id}{ext}"
        (self.images_dir / image_file).write_bytes(image_bytes)
        job = {
            "id": job_id,
            "image_name": image_name,
            "image_file": image_file,
            "prompt": prompt,
            "project": project,  # "" = tab nào rảnh cũng chạy
            "flow": flow or {},  # cấu hình video trên Flow (tỉ lệ, model, thời lượng...), rỗng = giữ nguyên
            "created": time.time(),
            "versions": [],
        }
        with self.lock:
            self.jobs.insert(0, job)
            self.save()
        return job

    def add_version(self, job_id, prompt=None, project=None, flow=None):
        with self.lock:
            job = self.get(job_id)
            if not job:
                return None
            if prompt is not None:
                job["prompt"] = prompt
            if project is not None:
                job["project"] = project
            if flow is not None:
                job["flow"] = flow
            ver = {
                "id": _id(),
                "n": len(job["versions"]) + 1,
                "prompt": job["prompt"],
                "status": "queued",
                "step": "",
                "error": "",
                "videos": [],
                "created": time.time(),
            }
            job["versions"].append(ver)
            self.save()
            return ver

    def set_project(self, job_id, project):
        with self.lock:
            job = self.get(job_id)
            if job:
                job["project"] = project
                self.save()

    def update_version(self, job_id, ver_id, **fields):
        with self.lock:
            _, ver = self.get_version(job_id, ver_id)
            if ver:
                ver.update(fields)
                if set(fields) != {"step"}:  # dòng trạng thái đổi liên tục, không cần ghi file
                    self.save()

    def delete_job(self, job_id):
        with self.lock:
            job = self.get(job_id)
            if not job:
                return
            self.jobs.remove(job)
            self.save()
        (self.images_dir / job["image_file"]).unlink(missing_ok=True)
        for ver in job["versions"]:
            for name in ver["videos"]:
                (self.videos_dir / name).unlink(missing_ok=True)

    def queued_versions(self):
        """Các lần tạo đang chờ, chờ lâu nhất trước."""
        with self.lock:
            items = [(job, ver) for job in self.jobs for ver in job["versions"] if ver["status"] == "queued"]
            items.sort(key=lambda item: item[1]["created"])
            return copy.deepcopy(items)

    def cancel_queued(self):
        """Huỷ mọi lần tạo đang chờ. Trả về số lần đã huỷ."""
        n = 0
        with self.lock:
            for job in self.jobs:
                for ver in job["versions"]:
                    if ver["status"] == "queued":
                        ver.update(status="cancelled", step="", stopped=True)  # stopped: nút Tiếp tục chạy lại được
                        n += 1
            self.save()
        return n

    def resume_stopped(self):
        """Đưa các lần tạo bị huỷ bởi nút Dừng về hàng chờ (giữ thứ tự cũ). Trả về số lần."""
        n = 0
        with self.lock:
            for job in self.jobs:
                for ver in job["versions"]:
                    if ver["status"] == "cancelled" and ver.get("stopped"):
                        ver.update(status="queued", step="", stopped=False)
                        n += 1
            self.save()
        return n

    def has_queued(self):
        with self.lock:
            return any(ver["status"] == "queued" for job in self.jobs for ver in job["versions"])

    def recover_after_restart(self):
        """Lần chạy trước bị tắt giữa chừng: job đang chạy -> lỗi (job đang chờ vẫn chờ)."""
        with self.lock:
            for job in self.jobs:
                for ver in job["versions"]:
                    if ver["status"] == "running":
                        ver.update(status="error", step="", error="App bị tắt khi đang tạo video")
            self.save()

