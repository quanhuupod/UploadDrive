# Máy chủ bản quyền FlowVideo (Cloudflare Workers + D1)

Cơ chế: tool hiện **mã máy** (vd. `FV-7K2Q-9XMD-4PLA-83HZ`) và gửi lên máy chủ. Máy lạ tự hiện trong trang quản trị
ở trạng thái *Chờ kích hoạt*; bạn bấm **Kích hoạt** là tool tự mở khoá sau vài giây. Key vĩnh viễn, gắn với máy.

Máy chủ trả về giấy phép có chữ ký số (Ed25519) kèm `selectors.json`; tool kiểm tra chữ ký bằng khoá công khai trong exe.
Tool hỏi lại máy chủ mỗi 3 giờ; mất mạng vẫn chạy được tối đa 3 ngày. Máy bị Khoá/Xoá sẽ bị khoá ở lần hỏi tiếp theo.

## Triển khai (làm 1 lần, trên máy có Node.js 18+ và Python)

```bat
cd license_server

:: 1. Đăng nhập Cloudflare (mở trình duyệt)
npx wrangler login

:: 2. Tạo cơ sở dữ liệu, chép "database_id" in ra vào wrangler.toml
npx wrangler d1 create flowvideo-license
npx wrangler d1 execute flowvideo-license --remote --file schema.sql

:: 3. Tạo cặp khoá ký (cần: pip install cryptography)
python gen_keys.py
::    -> signing_key.txt: SIGNING_KEY (bí mật, đừng gửi ai, cất bản sao ở nơi an toàn rồi xoá file)
::    -> public_key.txt: PUBLIC_KEY, dán vào flow_video/license.json

:: 4. Đặt bí mật cho Worker. Dùng "type"/"echo ... |" vì ô nhập của wrangler che ký tự
::    và dán vào đó trên cmd Windows thường bị rỗng.
type signing_key.txt | npx wrangler secret put SIGNING_KEY
echo mat-khau-cua-ban| npx wrangler secret put ADMIN_PASSWORD

:: 5. Đưa lên mạng -> in ra địa chỉ, vd. https://flowvideo-license.ten-ban.workers.dev
npx wrangler deploy
```

Sau đó sửa `flow_video/license.json`:

```json
{ "server": "https://flowvideo-license.ten-ban.workers.dev", "public_key": "<PUBLIC_KEY ở bước 3>" }
```

rồi build lại `FlowVideo.exe`. Exe đã build gắn với khoá công khai này: tạo lại khoá ở bước 3 thì phải build lại exe.

## Trang quản trị

Mở `https://<địa chỉ worker>/admin`, đăng nhập bằng mật khẩu `ADMIN_PASSWORD` (tên đăng nhập gõ gì cũng được).

- Danh sách máy: mã máy, trạng thái, ghi chú, vị trí (thành phố/vùng/quốc gia theo IP), tên máy, bản tool, lần cuối dùng.
- **Kích hoạt / Khoá / Xoá** từng máy; lọc theo trạng thái, tìm kiếm.
- **Thêm key mới:** dán mã máy khách gửi, kèm ghi chú → kích hoạt luôn.
- **Selectors:** dán nội dung `flow_video/selectors.json`, bấm Lưu. Máy đã kích hoạt nhận bản mới ở lần hỏi tiếp theo
  (hoặc khi mở lại tool). Flow đổi giao diện thì sửa ở đây, không cần build lại exe.

Mục **Kiểm tra khoá ký** cho biết SIGNING_KEY trên Cloudflare có dùng được không và có khớp với
`public_key` trong `license.json` không (Cloudflare không cho xem lại giá trị secret).

Mã máy đổi khi cài lại Windows hoặc thay bo mạch chủ: kích hoạt mã mới cho khách và xoá mã cũ.

## Chạy thử trên máy

Tạo file `.dev.vars` trong thư mục này với 2 dòng `SIGNING_KEY=...` và `ADMIN_PASSWORD=...`, rồi:

```bat
npx wrangler d1 execute flowvideo-license --local --file schema.sql
npx wrangler dev --local
```

và đặt `"server": "http://127.0.0.1:8787"` trong `flow_video/license.json`.
