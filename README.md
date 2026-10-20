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

# FlowVideo — tạo video hàng loạt bằng Google Flow

Tool mở Chrome (Selenium) và tự thao tác trên [Google Flow](https://flow.google.com):
mỗi ảnh tham chiếu được dùng làm khung hình đầu (chế độ *Frames to Video*) kèm prompt, rồi tải video về máy.
Giao diện là một trang web chạy trên máy (`http://127.0.0.1:8765`).

- **Input:** nhiều ảnh (mỗi ảnh = 1 video); 1 prompt dùng chung, hoặc mỗi ảnh 1 prompt (có ô dán nhiều prompt, mỗi dòng 1 prompt, để điền theo thứ tự).
- **Output:** xem trước video, nút **Download**, nút **Re-create** (tạo lại với cùng ảnh và prompt; sửa prompt trước khi bấm để tạo lại với prompt mới).
  Mỗi lần tạo lại là một bản mới (v1, v2, ...), các bản cũ vẫn giữ để so sánh. Có nút **Tải tất cả (.zip)**.
- **Chạy nhiều tab cùng lúc:** 1 cửa sổ Chrome, N tab Flow. Tab nào rảnh thì nhận ảnh tiếp theo trong hàng chờ, tab nào xong thì tải video về.
  Phần chờ Google tạo video diễn ra song song nên nhanh hơn gần N lần. Nếu Flow báo đang tạo quá nhiều video cùng lúc,
  video đó tự quay về hàng chờ và thử lại sau 1 phút.
- Danh sách, ảnh và video lưu ở `%APPDATA%\FlowVideo`, nên tắt app mở lại vẫn còn.

## Cách dùng

1. Cài **Google Chrome**. Tải `FlowVideo.exe` ở tab **Actions** → **Build Windows exe** → Artifacts `FlowVideo-windows`
   (hoặc chạy bằng Python: `pip install -r flow_video/requirements.txt` rồi `python flow_video/app.py`).
2. Mở `FlowVideo.exe`: một cửa sổ đen (log) và trang web của tool sẽ mở. Đóng cửa sổ đen hoặc bấm **Thoát** để tắt.
3. Bấm **Đăng nhập Google**: một cửa sổ Chrome riêng của tool mở ra. Đăng nhập tài khoản dùng Flow, **xong thì đóng cửa sổ đó**.
   Chỉ cần làm 1 lần. (Đăng nhập trong Chrome thường vì Google hay chặn đăng nhập trong Chrome bị Selenium điều khiển.)
4. Chọn cách dùng project trong **Cài đặt**:
   - **Tự dán link project (mặc định):** tạo sẵn N project trong Flow, chỉnh model, tỉ lệ khung hình, số video mỗi prompt
     trong từng project, rồi dán link (mỗi dòng 1 link). Mỗi project = 1 tab, nên video không bao giờ bị gắn nhầm ảnh.
     Có thể đặt tên cho project bằng cách viết `A | link` (dòng không có tên sẽ được đặt P1, P2...).
   - **Tool tự tạo project (dự phòng):** tool tự bấm "New project" cho mỗi tab và nhớ để lần sau dùng lại.
     Project mới có thể dùng cài đặt Flow mặc định. Nút "Tạo lại project tự động" để tool tạo bộ project mới.
   - **Dùng chung 1 project (dự phòng):** mọi tab chạy trong 1 project. Nếu Flow hiện video của tab này sang tab khác
     thì có thể gắn nhầm video, nên chỉ dùng khi cần.

   Ô "Số video Flow tạo cho mỗi prompt" phải khớp với cài đặt trong Flow.
5. Chọn ảnh, nhập prompt, bấm **Tạo video**. Trong lúc tool chạy, đừng thao tác trên cửa sổ Chrome đó.

## Cấu hình video trên Flow

Mục **Cấu hình video trên Flow** (trong khung "Tạo video mới"): ảnh tham chiếu dùng làm *Khung hình* hay *Thành phần*,
tỉ lệ 9:16/16:9, model (gõ đúng tên như trong Flow, vd. `Veo 3.1 - Fast`), độ phân giải, thời lượng, số video mỗi lần tạo.
Trước mỗi lần tạo, tool mở bảng cài đặt cạnh ô prompt của Flow, chuyển sang **Video** và chọn đúng các mục đó
("Giữ nguyên" = không đụng tới). Cấu hình được lưu theo từng ảnh (Re-create dùng lại) và nhớ cho lần sau.

## Tạm dừng / Tiếp tục / Dừng / Xoá nhiều

- **Tạm dừng:** không gửi video mới; video đang tạo dở trên Flow vẫn được chờ và tải về. **Tiếp tục** để chạy tiếp hàng chờ.
- **Dừng:** huỷ mọi ảnh đang chờ (bấm Re-create để chạy lại ảnh nào cần). Video đang tạo dở vẫn được tải về vì lượt tạo đã bị trừ.
- Tick ô ở từng video hoặc **Chọn tất cả**, rồi **Xoá đã chọn**. Ảnh đang tạo video sẽ được bỏ qua.

## Gán ảnh vào project

Ở chế độ tự dán link project, mỗi ảnh có ô chọn project: **Tự động** (tab nào rảnh thì chạy) hoặc 1 project cụ thể.
Ảnh gán cho project A chỉ chạy ở tab của A; tab A xong thì lấy ảnh tiếp theo của A. Các nút gán nhanh:
- **Xen kẽ:** ảnh 1, 3, 5... vào project 1, ảnh 2, 4, 6... vào project 2 (nhiều project thì quay vòng).
- **Chia đều theo thứ tự:** chia thành các phần liền nhau, mỗi phần 1 project.
- **Tất cả vào:** gán mọi ảnh vào 1 project.

Chọn nhiều ảnh để gán: bấm vào ảnh (hoặc ô tick), giữ **Shift** để chọn cả một dãy, rồi **Gán ảnh đã chọn vào [project]**.
Với video đã tạo: tick các thẻ (cũng dùng được Shift) rồi **Chuyển đã chọn sang [project]**; ảnh đang chờ và các lần
Re-create sau sẽ chạy ở project mới.

Mỗi video có ô chọn project để Re-create ở project khác. Nếu xoá một project khỏi Cài đặt, các ảnh đang chờ của project đó
sẽ báo lỗi để bạn chọn project khác rồi Re-create.

## Bản quyền (key theo mã máy)

Xem `license_server/README.md` để dựng máy chủ trên Cloudflare Workers và điền `flow_video/license.json`.
Khi `server` trong `license.json` để trống, tool không khoá (chỉ dùng khi tự chạy thử).

## Khi Google đổi giao diện Flow

Tool tìm các nút trên trang Flow theo file `selectors.json`. Khi bị lỗi, tool tự lưu ảnh chụp màn hình + HTML
vào thư mục lỗi (**Cài đặt → Mở thư mục ảnh lỗi**). Sửa cách tìm nút ở **Cài đặt → Sửa selectors**
(file `%APPDATA%\FlowVideo\selectors.json`, không cần build lại), hoặc gửi ảnh + file HTML lỗi để chỉnh.
