# UploadDrive

Script Python: đọc file CSV reviews, tải ảnh avatar (`reviewer_avatar`) ở kích thước gốc, upload lên Google Drive (quyền "Bất kỳ ai có link đều xem được"), rồi xuất file CSV mới với link ảnh Drive.

Output gồm các cột: `gig_id, reviewer_avatar (link Drive), avatar_note, reviewer_review_count, reviewer_country, created_at`.
Dòng "no avatar" vẫn giữ lại, cột `reviewer_avatar` để trống.
Link có dạng `https://lh3.googleusercontent.com/d/<file_id>` (link ảnh trực tiếp, nhúng được vào `<img>`).

## 1. Cài đặt

```bash
pip install -r requirements.txt
```

## 2. Tạo OAuth client (làm 1 lần)

1. Vào https://console.cloud.google.com/ → tạo (hoặc chọn) một project.
2. **APIs & Services → Library** → bật **Google Drive API**.
3. **APIs & Services → OAuth consent screen**: chọn *External*, điền thông tin cơ bản, thêm email của bạn vào **Test users**.
4. **APIs & Services → Credentials → Create credentials → OAuth client ID** → loại **Desktop app**.
5. Tải file JSON về, đổi tên thành `credentials.json` và đặt cạnh `upload_avatars.py`.

## 3. Chạy

```bash
python upload_avatars.py reviews_20260926_100928.csv
```

- Lần đầu sẽ mở trình duyệt để đăng nhập Google; token được lưu vào `token.json`.
- Ảnh được lưu vào thư mục `reviewer_avatars` trên Drive (tự tạo). Muốn dùng thư mục có sẵn: `--folder-id <ID>` (ID là phần cuối URL thư mục).
- File output mặc định: `<tên file>_drive.csv`, đổi bằng `-o output.csv`.
- Avatar trùng URL chỉ upload 1 lần. Các avatar đã upload được nhớ trong `avatar_cache.json`, nên nếu bị lỗi giữa chừng, chỉ cần chạy lại là tiếp tục từ chỗ dở.
