# Dùng Codex quản lý shop qua MCP

Web có sẵn một MCP server tại `/mcp` (Streamable HTTP). Codex, hoặc bất kỳ agent nào hỗ trợ MCP, kết nối vào đó để
xem đơn, sửa sản phẩm, duyệt mẫu thiết kế... bằng câu lệnh tiếng Việt.

## 1. Bật MCP trên web

Tạo token ngẫu nhiên (≥ 24 ký tự) và đặt vào biến môi trường `MCP_TOKEN`, rồi khởi động lại web:

```bash
openssl rand -hex 24          # ví dụ: 3f9c...e1
# chạy thử ở máy
MCP_TOKEN=<token> npm run dev
# chạy thật
MCP_TOKEN=<token> SITE_URL=https://<tên-miền> ADMIN_PASSWORD=... SESSION_SECRET=... npm start
```

- Không đặt `MCP_TOKEN` thì `/mcp` tắt (trả 503). Sai token trả 401.
- `MCP_READONLY=1` thì chỉ còn các công cụ đọc.
- Token có quyền như admin: không đưa vào code, không gửi qua chat. Lộ thì đổi token và khởi động lại web.
- Chạy thật nên dùng HTTPS để token không bị lộ trên đường truyền.

## 2. Thêm vào Codex

```bash
# lưu token vào biến môi trường (thêm dòng này vào ~/.zshrc hoặc ~/.bashrc cho lần sau)
export MAMQUA_MCP_TOKEN=<token>

# chạy ở máy (npm run dev mặc định cổng 5173)
codex mcp add mamqua --url http://localhost:5173/mcp --bearer-token-env-var MAMQUA_MCP_TOKEN
# hoặc web thật
codex mcp add mamqua --url https://<tên-miền>/mcp --bearer-token-env-var MAMQUA_MCP_TOKEN

codex mcp list    # thấy mamqua  enabled  Bearer token là được
```

Lệnh trên ghi vào `~/.codex/config.toml`, có thể sửa tay:

```toml
[mcp_servers.mamqua]
url = "https://<tên-miền>/mcp"
bearer_token_env_var = "MAMQUA_MCP_TOKEN"
```

Muốn bỏ: `codex mcp remove mamqua`.

## Xem trong admin

Vào **Admin → MCP / Codex** (`/admin/mcp`):

- Trạng thái MCP (bật / tắt / chỉ đọc), địa chỉ kết nối, lệnh `codex mcp add` có sẵn để chép.
- Danh sách công cụ Codex được dùng, đánh dấu Chỉ xem / Sửa / Sửa-xoá.
- **Nhật ký**: mỗi lần Codex gọi công cụ (thời gian, công cụ, tham số, kết quả, lỗi), lọc theo công cụ, xoá nhật ký.
  Giữ 1000 lượt gần nhất. Trang này không hiện token.

## 3. Hỏi Codex

Mở `codex` rồi gõ, ví dụ:

- "Tổng quan shop hôm nay thế nào?"
- "Liệt kê các đơn đang chờ xác nhận"
- "Đơn MQ123ABC khách in tên gì, cho mình link file in"
- "Chuyển đơn MQ123ABC sang đang làm quà"
- "Tăng giá cốc đổi màu lên 179k"
- "Có mẫu thiết kế nào chờ duyệt lên Cộng đồng không?"

## Công cụ

| Công cụ | Việc làm | Ghi dữ liệu |
| --- | --- | --- |
| `shop_overview` | Số đơn theo trạng thái, doanh thu 1/7/30 ngày, việc chờ duyệt | |
| `list_products`, `get_product`, `list_categories` | Tìm và xem sản phẩm, danh mục | |
| `list_orders`, `get_order` | Lọc đơn; chi tiết đơn kèm tuỳ chọn khách nhập, ảnh xem trước, **file in**, ảnh gốc | |
| `list_designs`, `list_reviews` | Mẫu thiết kế và đánh giá (mặc định: chờ duyệt) | |
| `update_order_status` | Đổi trạng thái đơn / thanh toán / ghi chú. Hoàn thành thì cộng xu, huỷ thì trả xu (giống admin) | ✓ |
| `update_product` | Sửa tên, giá, mô tả, danh mục, đang bán, nổi bật, bật xem trước | ✓ |
| `create_product` | Tạo sản phẩm mới (mặc định đang ẩn, thêm ảnh và trường cá nhân hoá trong `/admin`) | ✓ |
| `moderate_design`, `moderate_review` | Công khai / ẩn / xoá mẫu thiết kế, đánh giá | ✓ (xoá không hoàn tác) |

Không có công cụ xoá đơn, xoá sản phẩm hay xem mật khẩu khách. Ảnh sản phẩm và trường cá nhân hoá vẫn sửa trong `/admin`.

## Thử nhanh bằng curl

```bash
curl -s -X POST http://localhost:5173/mcp \
  -H "Authorization: Bearer $MAMQUA_MCP_TOKEN" \
  -H "Content-Type: application/json" -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
```
