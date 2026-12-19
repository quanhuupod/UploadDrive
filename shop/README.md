# Mầm Quà — shop quà tặng cá nhân hoá

Shop bán quà in tên, khắc chữ, in ảnh. Viết bằng **React Router v7** (SSR), **Vite**, **Tailwind CSS v4** và **SQLite**
(có sẵn trong Node 22, không cần cài thêm database).

> Tên shop, màu sắc và nội dung mẫu chỉ là tạm. Đổi tên, hotline, tài khoản ngân hàng... trong **/admin/settings**.
> Màu chủ đạo nằm trong `app/app.css` (`--color-brand-*`). Ảnh mẫu là placeholder: thay bằng ảnh thật trong admin.

## Chạy thử trên máy

Cần Node.js 22.13 trở lên.

```bash
cd shop
npm install
npm run seed      # tạo dữ liệu mẫu (thêm `-- --reset` để tạo lại từ đầu)
npm run dev       # mở http://localhost:5173
```

Trang quản trị: http://localhost:5173/admin. Ở chế độ dev, mật khẩu mặc định là `admin`.

## Tính năng

**Cửa hàng**
- Trang chủ dựng theo khối: banner trượt, danh mục, flash sale đếm ngược, bán chạy, quà theo dịp, combo, đánh giá,
  blog, Studio. Sắp xếp các khối trong admin.
- Danh mục, bộ sưu tập, quà theo dịp (`/qua-tang/...`), tìm kiếm, lọc giá, lọc hàng giảm giá, sắp xếp, phân trang.
- Trang sản phẩm có ô cá nhân hoá do admin tự định nghĩa: chữ, đoạn văn, lựa chọn, font, màu, tải ảnh, phụ thu.
  Tên in hiện xem trước ngay trên ảnh sản phẩm.
- Giỏ hàng lưu ở server, combo tự áp dụng (mua nhiều giảm %, hoặc trọn bộ giá cố định), mã giảm giá,
  miễn phí giao hàng theo ngưỡng.
- **Trang thanh toán**:
  - Khách chưa đăng nhập chỉ **chuyển khoản toàn bộ**. Khách đã đăng nhập chọn **trả trước 50%** (phần còn lại trả
    khi nhận hàng) hoặc chuyển khoản toàn bộ. COD tắt mặc định, bật được trong admin (chỉ khách đã đăng nhập,
    có hạn mức đơn và tổng thu hộ).
  - Chọn **tỉnh → phường/xã** (34 tỉnh, 3.321 phường/xã theo đơn vị hành chính 2 cấp), tìm không dấu.
  - Sổ địa chỉ, email bắt buộc, "tặng cho ai", ngày sinh, ghi chú, dự kiến ngày nhận.
  - Món mua kèm, chọn mã giảm giá từ danh sách, chọn số xu muốn dùng (có mức tối thiểu).
  - **Ưu đãi chuyển khoản toàn bộ** (mặc định giảm 5%, tối đa 50.000đ), không dùng chung với mã giảm giá: khách chọn 1,
    có nhãn "Lợi hơn". Có popup nhắc ưu đãi khi khách chọn trả trước.
  - Hộp "Xem lại" trước khi xác nhận, đồng ý điều khoản (bắt buộc), đồng ý dùng ảnh và nhận email (tuỳ chọn),
    captcha Cloudflare Turnstile (khi đặt key).
  - Trên mobile có thanh mục "Địa chỉ · Thanh toán · Đơn hàng" và thanh đặt hàng cố định ở dưới.
- Thanh toán qua **QR SePay**: mã QR đúng số tiền cần chuyển ngay (toàn bộ hoặc tiền cọc). Webhook cộng dồn số tiền nhận:
  đủ cọc thì đơn thành "Đã nhận tiền cọc", đủ tổng thì "Đã thanh toán đủ".
- Tra cứu đơn bằng mã đơn và số điện thoại.
- Tài khoản bằng số điện thoại: tích **xu** khi đơn hoàn thành, dùng xu giảm tối đa 50% đơn sau.
- **Xem trước trực tiếp trên trang sản phẩm** (sản phẩm bật "Xem trước trực tiếp + tạo file in"): trang chỉ hiện ảnh
  sản phẩm; khách nhập chữ, chọn font/màu, tải ảnh hoặc chọn sticker ở các ô cá nhân hoá là ảnh xem trước hiện ngay
  (kéo để chỉnh vị trí, chỉnh cỡ). Đặt hàng thì tự lưu ảnh xem trước + file in. Trang `/studio` liệt kê các sản phẩm này.
- **Photobooth online**: chụp 4 tấm bằng camera, chọn khung, in thành dải ảnh.
- **Gợi ý quà** (quiz 3 câu), yêu thích, đã xem gần đây, blog, FAQ, chính sách, hệ thống cửa hàng.
- Nút chat Zalo, Messenger, gọi điện. Banner đồng ý cookie: GA và Meta Pixel chỉ tải khi khách đồng ý.
- SEO: thẻ meta và OG, JSON-LD (Product, FAQ, Blog), `sitemap.xml`, `robots.txt`, manifest PWA.
- Giao diện mobile có thanh điều hướng dưới và nút mua cố định.

**Quản trị (`/admin`)**
- Tổng quan doanh thu, đơn hàng (lọc, tìm, đổi trạng thái, xác nhận thanh toán).
- Sản phẩm: nhiều ảnh, kéo đổi thứ tự, trình tạo trường cá nhân hoá, bật Studio.
- Thứ khách được thêm lên sản phẩm do admin quyết định qua **trường cá nhân hoá**: Tải ảnh, Chữ 1 dòng, Chọn font,
  Chọn màu, Chọn sticker (bộ sticker riêng tuỳ sản phẩm). Bỏ tick "Hiện lên ảnh xem trước" với ô chỉ là ghi chú cho shop.
- Studio cho từng sản phẩm: vẽ **vùng in** trên ảnh sản phẩm (kéo chuột hoặc nhập %) và chọn bề ngang file in (px).
  Khách chỉ đặt in được khi mọi lớp nằm trong vùng in. Mỗi thiết kế lưu 3 thứ: ảnh xem trước, **file in PNG nền trong suốt**
  (chỉ phần trong vùng in, dựng từ ảnh gốc), và **ảnh gốc** khách tải lên. Tải ở chi tiết đơn hoặc trang Thiết kế
  (thư mục `uploads/print/` và `uploads/originals/`).
- Danh mục, bộ sưu tập, dịp tặng, flash sale, combo, mã giảm giá.
- Duyệt đánh giá và thiết kế của khách; cộng hoặc trừ xu cho khách.
- Blog, trang chính sách, FAQ, cửa hàng, thông tin shop, bố cục trang chủ.

## Biến môi trường

Chép `.env.example` thành `.env` (web tự đọc khi khởi động), hoặc đặt trực tiếp trên server. Biến đặt sẵn trong môi trường được ưu tiên hơn `.env`:

| Biến | Ý nghĩa |
| --- | --- |
| `ADMIN_PASSWORD` | Mật khẩu vào `/admin` (**bắt buộc** khi chạy thật) |
| `SESSION_SECRET` | Chuỗi bí mật dài, ngẫu nhiên, dùng để ký cookie |
| `SEPAY_WEBHOOK_KEY` | API key webhook SePay |
| `TURNSTILE_SITE_KEY`, `TURNSTILE_SECRET_KEY` | Captcha Cloudflare Turnstile ở trang thanh toán (bỏ trống thì tắt) |
| `DATABASE_PATH` | File SQLite (mặc định `./data/shop.db`) |
| `UPLOAD_DIR` | Thư mục lưu ảnh tải lên (mặc định `./uploads`) |
| `PORT` | Cổng chạy server (mặc định 3000) |
| `MCP_TOKEN` | Bật MCP cho Codex tại `/mcp` (chuỗi ngẫu nhiên ≥ 24 ký tự, bỏ trống thì tắt). Xem [docs/MCP-CODEX.md](docs/MCP-CODEX.md) |
| `MCP_READONLY` | `1` = MCP chỉ cho đọc (không sửa đơn, sản phẩm) |
| `SITE_URL` | Tên miền thật, VD `https://mamqua.vn` (để link ảnh, file in trả về qua MCP đúng tên miền) |

## Kết nối SePay (tự xác nhận chuyển khoản)

1. Trong `/admin/settings`, nhập ngân hàng, số tài khoản và tên chủ tài khoản. Mã QR được tạo qua `qr.sepay.vn`.
2. Trên my.sepay.vn, vào **Tích hợp Webhooks**, rồi thêm webhook:
   - URL: `https://<tên-miền>/api/sepay-webhook`
   - Kiểu chứng thực: **API Key**, với giá trị trùng `SEPAY_WEBHOOK_KEY`
3. Khách chuyển khoản với nội dung là mã đơn (`MQxxxxxxx`). Khi SePay gọi webhook, số tiền được cộng vào đơn:
   đơn trả trước đủ tiền cọc chuyển sang "Đã nhận tiền cọc", đủ tổng tiền thì "Đã thanh toán đủ".
   Trang đơn hàng của khách tự cập nhật.

Các mức của trang thanh toán (% trả trước, ưu đãi CK, COD, xu tối thiểu, món mua kèm, số ngày làm quà) sửa ở
`/admin/settings`, mục **Trang thanh toán**.

Dữ liệu phường/xã (`app/data/wards.json`) lấy từ gói npm `vietnam-address-database` (giấy phép MIT).

## Chạy thật (production)

```bash
npm ci && npm run build
ADMIN_PASSWORD=... SESSION_SECRET=... SEPAY_WEBHOOK_KEY=... npm start
```

Hoặc dùng Docker. Dữ liệu và ảnh nằm trong volume `/data`:

```bash
docker build -t mamqua .
docker run -d -p 3000:3000 -v mamqua-data:/data \
  -e ADMIN_PASSWORD=... -e SESSION_SECRET=... -e SEPAY_WEBHOOK_KEY=... mamqua
```

Nên đặt Cloudflare hoặc Nginx phía trước để có HTTPS. Nhớ **sao lưu** thư mục `data/` và `uploads/`.

## Cấu trúc

```
app/
  config/brand.ts        giá trị mặc định của shop
  lib/db.server.ts       SQLite + tạo bảng
  lib/models.server.ts   truy vấn sản phẩm, giá, combo, voucher...
  lib/orders.server.ts   tạo đơn, cộng/hoàn xu, QR thanh toán
  routes/                các trang cửa hàng, API, admin/
  components/            giao diện dùng chung
scripts/seed.ts          dữ liệu mẫu
```
