# UploadDrive

Script Python: đọc file CSV reviews, tải ảnh avatar (`reviewer_avatar`) ở kích thước gốc, upload lên Google Drive (quyền "Bất kỳ ai có link đều xem được"), rồi xuất file CSV mới với link ảnh Drive.

Output gồm các cột: `gig_id, reviewer, reviewer_avatar (link Drive), avatar_note, reviewer_review_count, reviewer_country, created_at`.
Dòng "no avatar" vẫn giữ lại, cột `reviewer_avatar` để trống.
Link có dạng `https://lh3.googleusercontent.com/d/<file_id>` (link ảnh trực tiếp, nhúng được vào `<img>`).

## Dùng bản .exe (Windows, có giao diện)

1. Vào tab **Actions** của repo trên GitHub → chọn lần chạy mới nhất của **Build Windows exe** → phần **Artifacts** tải `UploadDrive-windows` (file zip chứa `UploadDrive.exe`).
2. Tạo `credentials.json` theo mục 2 bên dưới (làm 1 lần). Nếu đặt file này cạnh `UploadDrive.exe` thì app tự nhận.
3. Mở `UploadDrive.exe` → chọn file CSV đầu vào (file đầu ra tự điền) → bấm **Chạy**. Lần đầu sẽ mở trình duyệt để đăng nhập Google.
   - Windows SmartScreen có thể cảnh báo vì exe không có chữ ký số: bấm **More info → Run anyway**.
   - Token đăng nhập, cache và cấu hình được lưu ở `%APPDATA%\UploadDrive`. Nút **Đăng xuất Google** để đổi tài khoản.

## Dùng bằng Python (dòng lệnh)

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

Hoặc mở giao diện: `python gui.py`.

- Lần đầu sẽ mở trình duyệt để đăng nhập Google; token được lưu vào `token.json`.
- Ảnh được lưu vào thư mục `reviewer_avatars` trên Drive (tự tạo). Muốn dùng thư mục có sẵn: `--folder-id <ID>` (ID là phần cuối URL thư mục).
- File output mặc định: `<tên file>_drive.csv`, đổi bằng `-o output.csv`.
- Avatar trùng URL chỉ upload 1 lần. Các avatar đã upload được nhớ trong `avatar_cache.json`, nên nếu bị lỗi giữa chừng, chỉ cần chạy lại là tiếp tục từ chỗ dở.

---

# VideoClone: phân tích video ra prompt để clone

Tool có giao diện (`video_clone_gui.py`, bản exe là `VideoClone.exe` trong artifact **VideoClone-windows** của GitHub Actions). Bạn đưa vào **video mẫu** và **ảnh nhân vật tham chiếu**. Tool cắt video thành từng shot, rồi viết cho mỗi shot:

1. **Prompt tạo ảnh** cho GPT Image (ChatGPT): đính kèm ảnh nhân vật, dán prompt. Ảnh tạo ra sẽ là frame đầu của shot.
2. **Prompt tạo video** cho Google Flow (Gemini Omni Flash, image-to-video): upload ảnh ở bước 1 làm frame đầu, dán prompt.

## Cách dùng

1. Lấy API key của AI dùng để phân tích:
   - **Gemini** (gửi cả video lên, thấy được chuyển động camera): https://aistudio.google.com/apikey
   - **Claude** (chỉ gửi keyframe): https://console.anthropic.com/settings/keys
2. Mở `VideoClone.exe` (hoặc chạy `python video_clone_gui.py`) → chọn video, ảnh nhân vật (chọn được nhiều ảnh), chọn AI, dán API key → bấm **Phân tích**.
3. Bấm vào từng shot ở cột trái để xem prompt, bấm **Copy**. Kết quả được lưu trong thư mục đầu ra: `prompts.md` để đọc, `prompts.json` để mở lại bằng nút **Mở kết quả cũ...**, và thư mục `keyframes/` chứa frame gốc của từng shot để so sánh.

Ô **Yêu cầu thêm** dùng để đổi những gì bạn muốn khác bản gốc, ví dụ "đổi bối cảnh sang Hà Nội, lời thoại tiếng Việt". Mỗi shot dài tối đa 8 giây (chỉnh được), vì Flow chỉ tạo được vài giây mỗi lần.

Tick **1 mạch** nếu muốn mỗi đoạn tối đa 10 giây chỉ có 1 prompt ảnh (frame đầu) + 1 prompt video. Các chuyển cảnh trong đoạn được mô tả theo mốc thời gian trong prompt video (dòng lệnh: thêm `--merge`).

Dùng dòng lệnh:

```bash
python video_clone.py video.mp4 --ref nhanvat.png --provider gemini --api-key KEY
```

Không cần cài ffmpeg riêng, tool dùng bản ffmpeg đi kèm `imageio-ffmpeg`. API key được lưu ở `%APPDATA%\VideoClone\config.json`.
