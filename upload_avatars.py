"""Tải avatar reviewer, upload lên Google Drive và xuất file CSV chứa link Drive.

Cách chạy:
    python upload_avatars.py reviews.csv
    python upload_avatars.py reviews.csv -o output.csv --folder-id <ID thư mục Drive>
"""

import argparse
import csv
import json
import mimetypes
import re
import sys
import time
from pathlib import Path

import requests
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaInMemoryUpload

SCOPES = ["https://www.googleapis.com/auth/drive.file"]
OUTPUT_COLUMNS = [
    "gig_id",
    "reviewer",
    "reviewer_avatar",
    "avatar_note",
    "reviewer_review_count",
    "reviewer_country",
    "created_at",
]
DEFAULT_FOLDER_NAME = "reviewer_avatars"
HTTP_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    # Cloudinary f_auto trả về webp/avif tùy Accept; ưu tiên jpeg/png cho dễ dùng.
    "Accept": "image/jpeg,image/png,image/*;q=0.8,*/*;q=0.5",
}


def get_drive_service(credentials_file, token_file):
    creds = None
    if Path(token_file).exists():
        creds = Credentials.from_authorized_user_file(token_file, SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not Path(credentials_file).exists():
                raise FileNotFoundError(f"Không tìm thấy file credentials: {credentials_file}")
            flow = InstalledAppFlow.from_client_secrets_file(credentials_file, SCOPES)
            creds = flow.run_local_server(port=0)
        Path(token_file).write_text(creds.to_json(), encoding="utf-8")
    return build("drive", "v3", credentials=creds)


def get_or_create_folder(service, name):
    query = (
        f"name = '{name}' and mimeType = 'application/vnd.google-apps.folder' "
        "and trashed = false"
    )
    found = service.files().list(q=query, fields="files(id)", pageSize=1).execute()
    if found["files"]:
        return found["files"][0]["id"]
    folder = service.files().create(
        body={"name": name, "mimeType": "application/vnd.google-apps.folder"},
        fields="id",
    ).execute()
    return folder["id"]


def full_size_url(url):
    """Bỏ transformation t_profile_small (và các t_... khác) để lấy ảnh gốc."""
    return re.sub(r"(/image/upload/[^/]*?),?t_[^/,]+", r"\1", url)


def download(url, retries=3):
    last_error = None
    for attempt in range(retries):
        try:
            resp = requests.get(url, headers=HTTP_HEADERS, timeout=30)
            resp.raise_for_status()
            content_type = resp.headers.get("Content-Type", "").split(";")[0].strip()
            if not content_type.startswith("image/"):
                raise ValueError(f"không phải ảnh (Content-Type: {content_type or 'trống'})")
            return resp.content, content_type
        except (requests.RequestException, ValueError) as e:
            last_error = e
            time.sleep(2 ** attempt)
    raise RuntimeError(f"tải thất bại {url}: {last_error}")


def download_avatar(url, log=print):
    big = full_size_url(url)
    if big != url:
        try:
            return download(big)
        except RuntimeError as e:
            log(f"  ! Không lấy được ảnh gốc, dùng ảnh nhỏ: {e}")
    return download(url)


def upload(service, folder_id, name, data, mime_type):
    media = MediaInMemoryUpload(data, mimetype=mime_type, resumable=False)
    file = service.files().create(
        body={"name": name, "parents": [folder_id]},
        media_body=media,
        fields="id",
    ).execute()
    service.permissions().create(
        fileId=file["id"],
        body={"type": "anyone", "role": "reader"},
    ).execute()
    return file["id"]


def safe_name(text):
    return re.sub(r"[^\w.-]+", "_", text).strip("_") or "avatar"


def load_cache(path):
    if Path(path).exists():
        return json.loads(Path(path).read_text(encoding="utf-8"))
    return {}


def save_cache(path, cache):
    Path(path).write_text(json.dumps(cache, indent=2, ensure_ascii=False), encoding="utf-8")


def process(input_path, output_path=None, folder_id=None, folder_name=DEFAULT_FOLDER_NAME,
            credentials_file="credentials.json", token_file="token.json", cache_file="avatar_cache.json",
            log=print, progress=None, stop_event=None):
    """Chạy toàn bộ quy trình. Trả về (đường dẫn output, danh sách lỗi)."""
    input_path = Path(input_path)
    output_path = Path(output_path or input_path.with_name(f"{input_path.stem}_drive.csv"))

    with input_path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    missing = [c for c in OUTPUT_COLUMNS if rows and c not in rows[0]]
    if missing:
        raise ValueError(f"File CSV thiếu cột: {', '.join(missing)}")

    log("Đang đăng nhập Google Drive...")
    service = get_drive_service(credentials_file, token_file)
    folder_id = folder_id or get_or_create_folder(service, folder_name)
    log(f"Thư mục Drive: https://drive.google.com/drive/folders/{folder_id}")

    cache = load_cache(cache_file)
    urls = list(dict.fromkeys(r["reviewer_avatar"].strip() for r in rows if r.get("reviewer_avatar", "").strip()))
    reviewer_by_url = {r["reviewer_avatar"].strip(): r.get("reviewer", "") for r in rows}
    log(f"{len(rows)} dòng, {len(urls)} avatar cần xử lý ({sum(u in cache for u in urls)} đã có trong cache)")

    failed = []
    for i, url in enumerate(urls, 1):
        if stop_event is not None and stop_event.is_set():
            log("Đã dừng theo yêu cầu. Các avatar còn lại để trống link.")
            break
        if progress:
            progress(i, len(urls))
        if url in cache:
            continue
        reviewer = reviewer_by_url.get(url, "")
        log(f"[{i}/{len(urls)}] {reviewer}")
        try:
            data, mime_type = download_avatar(url, log)
            ext = mimetypes.guess_extension(mime_type) or ".jpg"
            file_id = upload(service, folder_id, safe_name(reviewer) + ext, data, mime_type)
            cache[url] = f"https://lh3.googleusercontent.com/d/{file_id}"
            save_cache(cache_file, cache)
        except Exception as e:
            log(f"  ! Lỗi: {e}")
            failed.append((reviewer, url, str(e)))

    with output_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=OUTPUT_COLUMNS)
        writer.writeheader()
        for r in rows:
            out = {col: r.get(col, "") for col in OUTPUT_COLUMNS}
            out["reviewer_avatar"] = cache.get(r.get("reviewer_avatar", "").strip(), "")
            writer.writerow(out)

    log(f"\nĐã ghi {len(rows)} dòng vào {output_path}")
    if failed:
        log(f"{len(failed)} avatar lỗi (để trống link). Chạy lại để thử lại:")
        for reviewer, url, err in failed:
            log(f"  - {reviewer}: {err}")
    return output_path, failed


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("input", help="File CSV reviews đầu vào")
    parser.add_argument("-o", "--output", help="File CSV đầu ra (mặc định: <input>_drive.csv)")
    parser.add_argument("--folder-id", help="ID thư mục Drive để lưu ảnh")
    parser.add_argument("--folder-name", default=DEFAULT_FOLDER_NAME,
                        help=f"Tên thư mục tạo trên Drive nếu không có --folder-id (mặc định: {DEFAULT_FOLDER_NAME})")
    parser.add_argument("--credentials", default="credentials.json", help="File OAuth client")
    parser.add_argument("--token", default="token.json", help="File lưu token đăng nhập")
    parser.add_argument("--cache", default="avatar_cache.json",
                        help="File nhớ các avatar đã upload (chạy lại sẽ không upload trùng)")
    args = parser.parse_args()
    if not Path(args.credentials).exists():
        sys.exit(f"Không tìm thấy {args.credentials}. Xem README.md để tạo OAuth client.")
    process(args.input, args.output, args.folder_id, args.folder_name,
            args.credentials, args.token, args.cache)


if __name__ == "__main__":
    main()
