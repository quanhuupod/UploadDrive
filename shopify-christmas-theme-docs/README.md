# Jolly POD – Theme Shopify Giáng Sinh cho shop POD (thị trường Mỹ)

Theme Online Store 2.0 viết từ đầu, không dùng thư viện ngoài, dành cho shop bán áo thun, ornament, chăn, gối, mug… in theo yêu cầu (POD). Toàn bộ chữ hiển thị cho khách bằng tiếng Anh (Mỹ), giá theo định dạng tiền của shop.

Code theme nằm trong thư mục [`../shopify-christmas-theme`](../shopify-christmas-theme).

| Trang chủ (desktop) | Trang chủ (mobile) |
|---|---|
| ![](home-desktop.png) | ![](home-mobile.png) |

| Trang sản phẩm | Giỏ hàng trượt |
|---|---|
| ![](product-desktop.png) | ![](cart-drawer.png) |

> Ảnh trên dùng hình minh hoạ tạm (emoji). Khi gắn ảnh sản phẩm thật, giao diện sẽ hiển thị ảnh của bạn.

## Cài đặt

1. Nén **nội dung bên trong** thư mục `shopify-christmas-theme` (các thư mục `assets, config, layout, locales, sections, snippets, templates` phải nằm ở gốc file zip):
   ```bash
   cd shopify-christmas-theme && zip -r ../jolly-pod-theme.zip assets config layout locales sections snippets templates
   ```
2. Shopify Admin → **Online Store → Themes → Add theme → Upload zip file**.
3. Bấm **Customize** để sửa nội dung, rồi **Publish**.

Hoặc dùng Shopify CLI: `shopify theme push --path shopify-christmas-theme --unpublished`.

## Những phần giúp tăng chuyển đổi

**Trang chủ**
- Thanh thông báo chạy chữ (free ship, hạn chót Giáng sinh) và dải sọc kẹo gậy.
- Hero màu xanh thông, nút CTA đỏ, đồng hồ đếm ngược tới Giáng sinh, sticker giảm giá, chip "Add any name for FREE".
- Thanh badge tin cậy: Free US Shipping, Printed in the USA, 30-day guarantee, Secure checkout.
- Khối **"Order by Dec 14 for Christmas Delivery"** có đồng hồ đếm ngược tới hạn ship.
- Mua theo danh mục (áo, ornament, chăn, gối, mug, tất) và theo người nhận (Mom, Dad, Grandparents, Kids, Couples, Pet lovers).
- Lưới sản phẩm bán chạy, khối "Make It Personal", 4 bước "How it works", đánh giá khách hàng, FAQ (có schema FAQ cho SEO), form email "Get 10% OFF".
- Tuyết rơi nhẹ (tắt được, tự tắt khi người dùng bật chế độ giảm chuyển động).

**Thẻ sản phẩm**: hover đổi ảnh thứ 2, nhãn `Save X%`, `Bestseller`, `New`, `Personalize it` (theo tag), sao đánh giá, nút Add to Cart nhanh (sản phẩm 1 biến thể) hoặc "Personalize Now".

**Trang sản phẩm**
- Chọn biến thể bằng nút (màu, size), tự làm mờ tổ hợp hết hàng, đổi ảnh theo biến thể, link **Size guide** (popup từ một Page).
- **Ô cá nhân hoá** (tên in lên sản phẩm) lưu vào đơn hàng dưới dạng line item property, có đếm ký tự, bắt buộc nhập. Có thể thêm nhiều ô (ví dụ: Name, Year, Gift message).
- **Ước tính ngày giao** (ngày sản xuất + ngày ship, bỏ qua T7/CN) và báo "Arrives before Christmas!" hoặc cảnh báo nên chọn Express.
- Dòng khuyến mãi, gợi ý mua 2+ món, nút Shop Pay/PayPal (tự ẩn với sản phẩm cá nhân hoá để khách không bỏ qua ô nhập tên), danh sách tin cậy, icon thanh toán.
- Thanh **Add to Cart dính đáy màn hình** trên mobile.
- Hỗ trợ app block (Judge.me, Loox… thêm vào bằng "Add block → Apps"), dữ liệu có cấu trúc Product cho Google.

**Giỏ hàng**
- Giỏ trượt AJAX, **thanh tiến trình free ship** ("You're $9.10 away from FREE US Shipping!"), tăng giảm số lượng, upsell "Complete the gift", nút Secure Checkout, icon thanh toán.
- Trang giỏ hàng có ô **gift note**.

**Trang bộ sưu tập**: bộ lọc (Search & Discovery), sắp xếp, chip bỏ lọc, phân trang.

Ngoài ra có đủ các trang: tìm kiếm, 404, blog, bài viết, liên hệ (`page.contact`), tài khoản khách hàng, gift card, trang mật khẩu.

## Thiết lập cần làm sau khi cài

1. **Theme settings → Christmas**: kiểm tra ngày Giáng sinh, **hạn ship** (`xmas_cutoff`, giờ miền Đông nước Mỹ) và số ngày sản xuất/giao hàng sao cho khớp với nhà in POD của bạn (Printify, Printful, Gearment…).
2. **Theme settings → Cart**: chọn kiểu free ship theo **số tiền** (mặc định $49) hoặc theo **số món** (ví dụ 2+ món), cho khớp với phí ship/discount thật của shop; chọn collection upsell (nên dùng món rẻ như ornament hoặc mug).
3. **Tag sản phẩm**:
   - `personalized`: hiện ô nhập tên, nhãn "Personalize it" và ẩn nút mua nhanh.
   - `bestseller`, `new`: hiện nhãn tương ứng.
4. **Header**: tải logo lên, chọn menu `main-menu`. **Footer**: tạo menu `footer` (Shipping, Returns, FAQ, Contact, Track order).
5. **Trang chủ**: gắn collection thật cho từng ô danh mục và khối sản phẩm, thay ảnh hero.
6. Đánh giá sao trên thẻ sản phẩm đọc từ metafield `reviews.rating` và `reviews.rating_count` (Judge.me, Loox… tự ghi các metafield này).
7. **Dùng số liệu thật**: các câu như "Loved by 10,000+ happy families", "4.9/5" và đánh giá mẫu chỉ là nội dung minh hoạ. Hãy sửa thành số liệu và review thật của shop để không vi phạm quy định quảng cáo của FTC (Mỹ).

## Cấu trúc

```
layout/      theme.liquid, password.liquid
sections/    header, announcement-bar, hero, trust-bar, shipping-countdown, collection-tiles,
             featured-collection, image-with-text, how-it-works, testimonials, faq, newsletter,
             rich-text, contact-form, main-product, product-recommendations, main-collection,
             main-cart, cart-drawer, main-search, main-page, main-blog, main-article, …
snippets/    product-card, price, stars, icon, free-shipping-bar, payment-icons, …
templates/   index, product, collection, cart, page, page.contact, search, blog, article,
             list-collections, 404, password, gift_card, customers/*
assets/      theme.css, theme.js (JavaScript thuần, khoảng 20KB)
```

Đã chạy Shopify Theme Check: không có lỗi. Chỉ còn cảnh báo về Google Fonts tải từ ngoài CDN Shopify, cảnh báo này có thể bỏ qua.
