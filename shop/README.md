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
- Thanh toán COD hoặc **chuyển khoản qua QR SePay**. Đơn tự chuyển sang "đã thanh toán" khi webhook SePay báo có tiền.
- Tra cứu đơn bằng mã đơn và số điện thoại.
- Tài khoản bằng số điện thoại: tích **xu** khi đơn hoàn thành, dùng xu giảm tối đa 50% đơn sau.
- **Studio**: kéo thả chữ, ảnh, sticker lên sản phẩm, rồi đặt in ngay. Mẫu được chia sẻ hiện ở trang Cộng đồng
  (sau khi duyệt), khách thả tim được.
- **Photobooth online**: chụp 4 tấm bằng camera, chọn khung, in thành dải ảnh.
- **Gợi ý quà** (quiz 3 câu), yêu thích, đã xem gần đây, blog, FAQ, chính sách, hệ thống cửa hàng.
- Nút chat Zalo, Messenger, gọi điện. Banner đồng ý cookie: GA và Meta Pixel chỉ tải khi khách đồng ý.
- SEO: thẻ meta và OG, JSON-LD (Product, FAQ, Blog), `sitemap.xml`, `robots.txt`, manifest PWA.
- Giao diện mobile có thanh điều hướng dưới và nút mua cố định.

**Quản trị (`/admin`)**
- Tổng quan doanh thu, đơn hàng (lọc, tìm, đổi trạng thái, xác nhận thanh toán).
- Sản phẩm: nhiều ảnh, kéo đổi thứ tự, trình tạo trường cá nhân hoá, bật Studio.
- Danh mục, bộ sưu tập, dịp tặng, flash sale, combo, mã giảm giá.
- Duyệt đánh giá và thiết kế của khách; cộng hoặc trừ xu cho khách.
- Blog, trang chính sách, FAQ, cửa hàng, thông tin shop, bố cục trang chủ.

## Biến môi trường

Chép `.env.example` thành `.env`, hoặc đặt trực tiếp trên server:

| Biến | Ý nghĩa |
| --- | --- |
| `ADMIN_PASSWORD` | Mật khẩu vào `/admin` (**bắt buộc** khi chạy thật) |
| `SESSION_SECRET` | Chuỗi bí mật dài, ngẫu nhiên, dùng để ký cookie |
| `SEPAY_WEBHOOK_KEY` | API key webhook SePay |
| `DATABASE_PATH` | File SQLite (mặc định `./data/shop.db`) |
| `UPLOAD_DIR` | Thư mục lưu ảnh tải lên (mặc định `./uploads`) |
| `PORT` | Cổng chạy server (mặc định 3000) |

## Kết nối SePay (tự xác nhận chuyển khoản)

1. Trong `/admin/settings`, nhập ngân hàng, số tài khoản và tên chủ tài khoản. Mã QR được tạo qua `qr.sepay.vn`.
2. Trên my.sepay.vn, vào **Tích hợp Webhooks**, rồi thêm webhook:
   - URL: `https://<tên-miền>/api/sepay-webhook`
   - Kiểu chứng thực: **API Key**, với giá trị trùng `SEPAY_WEBHOOK_KEY`
3. Khách chuyển khoản với nội dung là mã đơn (`MQxxxxxxx`). Khi SePay gọi webhook, đơn tự chuyển sang
   "Đã thanh toán", và trang đơn hàng của khách tự cập nhật.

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
