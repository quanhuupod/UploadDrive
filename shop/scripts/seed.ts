// Tạo dữ liệu mẫu để chạy thử. Chạy: npm run seed  (thêm --reset để xoá dữ liệu cũ)
// Ảnh mẫu là ảnh placeholder — thay bằng ảnh thật trong /admin.
import fs from "node:fs";
import path from "node:path";

const dbPath = process.env.DATABASE_PATH || path.resolve("data/shop.db");
if (process.argv.includes("--reset")) {
  for (const f of [dbPath, `${dbPath}-wal`, `${dbPath}-shm`]) fs.rmSync(f, { force: true });
  console.log("Đã xoá dữ liệu cũ");
}

const { get, run, tx } = await import("../app/lib/db.server.ts");

if (get("SELECT 1 FROM products LIMIT 1")) {
  console.log("Database đã có dữ liệu — bỏ qua. Dùng `npm run seed -- --reset` để tạo lại.");
  process.exit(0);
}

const ph = (n: string) => `/placeholder/${n}.svg`;
const J = JSON.stringify;

tx(() => {
  const categories = [
    ["moc-khoa", "Móc khoá in tên", "keychain", "Móc khoá mica, gỗ, da in tên và hình theo yêu cầu."],
    ["coc-in-anh", "Cốc in ảnh", "mug", "Cốc sứ, cốc đổi màu in ảnh và lời nhắn."],
    ["khung-anh", "Khung ảnh", "frame", "Khung ảnh gỗ, mica, khung đèn LED khắc chữ."],
    ["hop-qua", "Hộp quà kỷ niệm", "box", "Hộp quà set sẵn kèm thiệp và đồ cá nhân hoá."],
    ["thiep-lich", "Thiệp & lịch", "card", "Thiệp chúc mừng, lịch để bàn in ảnh."],
    ["gau-bong", "Gấu bông thêu tên", "bear", "Gấu bông mềm mại thêu tên người nhận."],
    ["binh-giu-nhiet", "Bình giữ nhiệt", "bottle", "Bình giữ nhiệt khắc laser tên và logo."],
    ["sticker-huy-hieu", "Sticker & huy hiệu", "sticker", "Sticker, huy hiệu, stand mica in hình."],
  ] as const;
  const catId: Record<string, number> = {};
  categories.forEach(([slug, name, img, desc], i) => {
    catId[slug] = Number(run("INSERT INTO categories (slug, name, image, description, sort) VALUES (?,?,?,?,?)", slug, name, ph(img), desc, i).lastInsertRowid);
  });

  const occasions = [
    ["sinh-nhat", "Sinh nhật", "occ-birthday"], ["valentine", "Valentine", "occ-valentine"], ["ky-niem", "Kỷ niệm yêu", "occ-anniversary"],
    ["8-3", "Quốc tế Phụ nữ 8/3", "occ-women"], ["20-10", "Phụ nữ Việt Nam 20/10", "occ-women"], ["20-11", "Nhà giáo 20/11", "occ-teacher"],
    ["giang-sinh", "Giáng sinh", "occ-xmas"], ["tet", "Tết", "occ-tet"], ["tot-nghiep", "Tốt nghiệp", "occ-grad"],
  ];
  occasions.forEach(([slug, name, img], i) =>
    run("INSERT INTO occasions (slug, name, image, description, sort) VALUES (?,?,?,?,?)", slug, name, ph(img), `Gợi ý quà ${name.toLowerCase()} in tên, ý nghĩa và độc đáo.`, i),
  );

  const collections = [
    ["cap-doi", "Quà cho cặp đôi", "Đồ đôi in tên, ảnh kỷ niệm cho hai người."],
    ["duoi-100k", "Quà xinh dưới 100k", "Nhỏ xinh, vừa túi tiền, vẫn đầy tâm ý."],
    ["doanh-nghiep", "Quà tặng doanh nghiệp", "In logo số lượng lớn cho sự kiện, khách hàng, nhân viên."],
  ];
  const colId: Record<string, number> = {};
  collections.forEach(([slug, name, desc], i) => {
    colId[slug] = Number(run("INSERT INTO collections (slug, name, image, description, sort) VALUES (?,?,?,?,?)", slug, name, ph("box"), desc, i).lastInsertRowid);
  });

  const nameField = (label = "Tên in", max = 20) => ({ key: "ten", label, type: "text", required: true, maxLength: max, placeholder: "VD: Minh Anh" });
  const fontField = { key: "font", label: "Kiểu chữ", type: "font" };
  const colorField = { key: "mau", label: "Màu chữ", type: "color" };
  const msgField = { key: "loi_nhan", label: "Lời nhắn", type: "textarea", maxLength: 150, placeholder: "Lời chúc gửi kèm (không bắt buộc)" };
  const photoField = { key: "anh", label: "Ảnh của bạn", type: "image", required: true };
  const giftWrap = { key: "goi_qua", label: "Gói quà", type: "select", options: ["Không gói", "Hộp kraft + nơ", "Hộp cứng cao cấp"] };

  type P = [string, string, string, number, number, string, any[], string[], string[], boolean, string[]?];
  const products: P[] = [
    ["Móc khoá mica in tên theo yêu cầu", "moc-khoa", "keychain", 45000, 59000, "Mica trong 3mm, in UV sắc nét hai mặt.", [nameField(), fontField, colorField], ["sinh-nhat", "tot-nghiep"], ["ban-be", "nguoi-yeu", "be-yeu"], true, ["duoi-100k"]],
    ["Móc khoá gỗ khắc tên cặp đôi", "moc-khoa", "keychain", 79000, 99000, "Gỗ sồi khắc laser, bộ 2 chiếc ghép hình trái tim.", [nameField("Tên 2 bạn", 30), { key: "ngay", label: "Ngày kỷ niệm", type: "text", maxLength: 12, placeholder: "14.02.2025" }], ["valentine", "ky-niem"], ["nguoi-yeu"], false, ["cap-doi", "duoi-100k"]],
    ["Móc khoá da thêu chữ cái", "moc-khoa", "keychain", 89000, 0, "Da PU cao cấp, thêu 1–3 chữ cái đầu.", [{ ...nameField("Chữ cái thêu", 3), placeholder: "VD: MA" }, { key: "mau_da", label: "Màu da", type: "select", options: ["Nâu bò", "Đen", "Hồng pastel", "Xanh rêu"] }], ["sinh-nhat", "20-10"], ["ban-be", "dong-nghiep"], false, ["duoi-100k"]],
    ["Móc khoá nametag chibi vẽ theo ảnh", "moc-khoa", "keychain", 99000, 129000, "Hoạ sĩ vẽ chibi từ ảnh bạn gửi, in mica 2 mặt.", [photoField, nameField()], ["sinh-nhat", "valentine"], ["nguoi-yeu", "ban-be"], true],
    ["Cốc sứ in ảnh và tên", "coc-in-anh", "mug", 129000, 159000, "Cốc sứ trắng 330ml, in nhiệt bền màu, dùng được lò vi sóng.", [photoField, nameField(), msgField], ["sinh-nhat", "20-11", "tet"], ["bo-me", "thay-co", "dong-nghiep"], true],
    ["Cốc đổi màu khi rót nước nóng", "coc-in-anh", "mug", 169000, 199000, "Rót nước nóng là hình ảnh hiện ra — bất ngờ thú vị.", [photoField, msgField], ["valentine", "ky-niem", "sinh-nhat"], ["nguoi-yeu"], true, ["cap-doi"]],
    ["Cốc đôi in tên cặp đôi", "coc-in-anh", "mug", 239000, 289000, "Bộ 2 cốc ghép thành hình trái tim.", [nameField("Tên 2 bạn", 30), fontField], ["valentine", "ky-niem"], ["nguoi-yeu"], true, ["cap-doi"]],
    ["Khung ảnh gỗ khắc lời nhắn", "khung-anh", "frame", 189000, 229000, "Khung gỗ thông 15x21cm, khắc laser lời nhắn dưới ảnh.", [photoField, msgField], ["20-11", "tot-nghiep", "sinh-nhat"], ["bo-me", "thay-co"], true],
    ["Đèn LED khung ảnh mica", "khung-anh", "frame", 259000, 319000, "Mica khắc ảnh phát sáng, đế gỗ có đèn LED 3 chế độ.", [photoField, nameField()], ["ky-niem", "giang-sinh", "valentine"], ["nguoi-yeu", "be-yeu"], true, ["cap-doi"]],
    ["Khung ảnh polaroid treo tường (set 9)", "khung-anh", "frame", 149000, 0, "9 ảnh polaroid in từ ảnh của bạn, kèm dây và kẹp gỗ.", [photoField], ["ky-niem", "tot-nghiep"], ["ban-be", "nguoi-yeu"], false],
    ["Hộp quà kỷ niệm 'Hành trình của chúng mình'", "hop-qua", "box", 399000, 499000, "Gồm khung ảnh, thiệp viết tay, nến thơm và hoa khô.", [photoField, nameField("Tên 2 bạn", 30), msgField, giftWrap], ["ky-niem", "valentine"], ["nguoi-yeu"], false, ["cap-doi"]],
    ["Hộp quà sinh nhật bất ngờ", "hop-qua", "box", 329000, 389000, "Hộp mở ra có bóng bay, ảnh treo và lời chúc riêng.", [photoField, nameField(), msgField], ["sinh-nhat"], ["ban-be", "nguoi-yeu", "be-yeu"], false],
    ["Set quà Tết in logo doanh nghiệp", "hop-qua", "box", 459000, 0, "Bình giữ nhiệt, sổ, bút khắc logo — đặt từ 20 set.", [{ key: "logo", label: "Logo công ty", type: "image", required: true }, { key: "cong_ty", label: "Tên công ty", type: "text", maxLength: 50 }], ["tet"], ["dong-nghiep"], false, ["doanh-nghiep"]],
    ["Thiệp nổi 3D in tên", "thiep-lich", "card", 39000, 49000, "Thiệp pop-up 3D, in tên và lời chúc bên trong.", [nameField(), msgField], ["sinh-nhat", "20-11", "8-3", "20-10"], ["thay-co", "bo-me", "ban-be"], false, ["duoi-100k"]],
    ["Lịch để bàn in ảnh gia đình", "thiep-lich", "card", 159000, 189000, "Lịch 13 tờ, mỗi tháng một tấm ảnh bạn chọn.", [photoField, { key: "nam", label: "Năm lịch", type: "select", options: ["2026", "2027"] }], ["tet"], ["bo-me", "dong-nghiep"], false],
    ["Dải ảnh photobooth in giấy ảnh", "thiep-lich", "strip", 49000, 0, "Dải 4 ảnh chụp từ Photobooth online, in giấy ảnh bóng.", [], ["ky-niem", "sinh-nhat"], ["ban-be", "nguoi-yeu"], false, ["duoi-100k"]],
    ["Gấu bông thêu tên 30cm", "gau-bong", "bear", 199000, 249000, "Gấu lông mịn, thêu tên lên áo hoặc chân gấu.", [nameField("Tên thêu", 12), { key: "mau_ao", label: "Màu áo", type: "select", options: ["Hồng", "Xanh", "Vàng", "Trắng"] }], ["sinh-nhat", "giang-sinh", "valentine"], ["be-yeu", "nguoi-yeu"], false],
    ["Thỏ bông ôm tim thêu chữ", "gau-bong", "bear", 229000, 0, "Thỏ bông 35cm ôm trái tim thêu lời nhắn ngắn.", [{ ...nameField("Chữ thêu trên tim", 16) }], ["valentine", "8-3", "20-10"], ["nguoi-yeu"], false],
    ["Bình giữ nhiệt khắc tên 500ml", "binh-giu-nhiet", "bottle", 219000, 269000, "Inox 304, giữ nóng 12h, khắc laser không phai.", [nameField(), fontField], ["20-11", "tot-nghiep", "tet"], ["thay-co", "dong-nghiep", "bo-me"], true, ["doanh-nghiep"]],
    ["Ly giữ nhiệt có ống hút in hình", "binh-giu-nhiet", "bottle", 189000, 0, "Ly 600ml kèm ống hút, in UV hình và tên.", [photoField, nameField()], ["sinh-nhat"], ["ban-be"], true],
    ["Bộ sticker in ảnh thú cưng", "sticker-huy-hieu", "sticker", 35000, 0, "Tấm A6 gồm 12 sticker cắt bế từ ảnh boss nhà bạn.", [photoField], ["sinh-nhat"], ["ban-be", "be-yeu"], false, ["duoi-100k"]],
    ["Huy hiệu cài áo in hình (set 3)", "sticker-huy-hieu", "sticker", 45000, 55000, "Huy hiệu 58mm, in hình bất kỳ.", [photoField], ["tot-nghiep"], ["ban-be"], false, ["duoi-100k"]],
    ["Stand mica 3 lớp nhân vật", "sticker-huy-hieu", "sticker", 129000, 159000, "Mica 3 lớp tạo chiều sâu, đế gỗ khắc tên.", [photoField, nameField()], ["sinh-nhat", "tot-nghiep"], ["ban-be", "be-yeu"], true],
    ["Popsocket in ảnh cá nhân", "sticker-huy-hieu", "sticker", 49000, 69000, "Giá đỡ điện thoại in ảnh, dán chắc, gập gọn.", [photoField], ["sinh-nhat"], ["ban-be"], false, ["duoi-100k"]],
  ];
  const pid: number[] = [];
  products.forEach(([name, cat, img, price, compare, short, fields, occ, tags, studio, cols], i) => {
    const slug = name.normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/đ/gi, "d").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
    const t = [...tags, ...(img === "strip" ? ["photobooth"] : [])];
    const desc = `<p>${short}</p><h3>Quy trình</h3><ol><li>Chọn mẫu và điền thông tin cá nhân hoá.</li><li>Shop gửi bản thiết kế qua Zalo để bạn duyệt.</li><li>Sản xuất trong 24–48h và giao toàn quốc.</li></ol><p>Đổi mới miễn phí nếu sản phẩm lỗi do shop.</p>`;
    const id = Number(
      run(
        `INSERT INTO products (slug, name, short, description, price, compare_price, images, category_id, tags, occasions, personalization, studio, featured, sold, created_at)
         VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?, datetime('now', ?))`,
        slug, name, short, desc, price, compare, J([ph(img), ph("product")]), catId[cat], J(t), J(occ), J(fields),
        studio ? 1 : 0, i % 5 === 0 ? 1 : 0, Math.floor(((i * 37) % 23) * 17 + 5), `-${i} days`,
      ).lastInsertRowid,
    );
    pid.push(id);
    // Vùng in mẫu theo loại sản phẩm (admin chỉnh lại theo ảnh thật)
    const area = ({ mug: { x: 0.2, y: 0.3, w: 0.44, h: 0.42 }, keychain: { x: 0.22, y: 0.22, w: 0.56, h: 0.56 }, frame: { x: 0.18, y: 0.18, w: 0.64, h: 0.64 } } as Record<string, object>)[img];
    if (studio && area) run("UPDATE products SET print_area = ? WHERE id = ?", J(area), id);
    // Công cụ thiết kế khác nhau theo loại: cốc đủ cả, móc khoá chỉ khắc chữ, khung ảnh chỉ ảnh + chữ
    const tools = ({
      keychain: { text: true, image: false, sticker: false, fonts: ["Pacifico", "Dancing Script", "Be Vietnam Pro"], maxLayers: 2 },
      frame: { text: true, image: true, sticker: false, maxImages: 1, maxLayers: 4 },
    } as Record<string, object>)[img];
    // móc khoá có ô "ảnh của bạn" (vẽ chibi theo ảnh) thì vẫn cho tải ảnh
    if (img === "keychain" && fields.includes(photoField)) Object.assign(tools as object, { image: true, maxImages: 1, maxLayers: 3 });
    if (studio && tools) run("UPDATE products SET studio_tools = ? WHERE id = ?", J(tools), id);
    for (const c of cols || []) run("INSERT INTO collection_products (collection_id, product_id, sort) VALUES (?,?,?)", colId[c], id, i);
  });

  // Flash sale 3 ngày cho 4 sản phẩm
  const now = Date.now();
  for (const i of [0, 4, 8, 16]) {
    const p = get<{ price: number }>("SELECT price FROM products WHERE id = ?", pid[i])!;
    run("INSERT INTO flash_sales (product_id, sale_price, starts_at, ends_at, limit_qty) VALUES (?,?,?,?,?)",
      pid[i], Math.round((p.price * 0.75) / 1000) * 1000, new Date(now - 3600e3).toISOString(), new Date(now + 3 * 86400e3).toISOString(), 50);
  }

  run("INSERT INTO combos (slug, name, description, image, rule) VALUES (?,?,?,?,?)", "mua-3-giam-10", "Mua 3 giảm 10%", "Mua từ 3 sản phẩm bất kỳ được giảm 10% tổng giá trị.", ph("box"), J({ type: "qty", minQty: 3, percent: 10 }));
  run("INSERT INTO combos (slug, name, description, image, rule) VALUES (?,?,?,?,?)", "moc-khoa-x2", "Móc khoá x2 giảm 15%", "Mua 2 móc khoá trở lên giảm 15% phần móc khoá.", ph("keychain"), J({ type: "qty", minQty: 2, percent: 15, categoryIds: [catId["moc-khoa"]] }));
  run("INSERT INTO combos (slug, name, description, image, rule) VALUES (?,?,?,?,?)", "set-cap-doi", "Set cặp đôi", "Cốc đôi + đèn LED khung ảnh chỉ 429k.", ph("mug"), J({ type: "bundle", productIds: [pid[6], pid[8]], price: 429000 }));

  run("INSERT INTO vouchers (code, type, value, min_order, max_discount) VALUES ('CHAOBAN', 'percent', 10, 150000, 50000)");
  run("INSERT INTO vouchers (code, type, value, min_order) VALUES ('FREESHIP', 'fixed', 30000, 200000)");

  const reviews = [
    [0, "Thu Trang", 5, "Móc khoá xinh lắm, chữ in rõ, shop gửi mẫu duyệt rất nhanh."],
    [4, "Hoàng Nam", 5, "Mua tặng mẹ, mẹ thích lắm. Đóng gói cẩn thận."],
    [8, "Linh Chi", 4, "Đèn đẹp, ảnh khắc nét. Giao hơi lâu một chút nhưng ổn."],
    [10, "Quốc Bảo", 5, "Người yêu khóc luôn khi mở hộp 🥹 cảm ơn shop!"],
    [16, "Mai Phương", 5, "Gấu mềm, thêu tên đẹp, bé nhà mình ôm ngủ suốt."],
    [18, "Thầy Hùng", 5, "Học sinh tặng bình khắc tên, dùng rất thích."],
  ] as const;
  for (const [i, name, rating, content] of reviews) {
    run("INSERT INTO reviews (product_id, name, rating, content, approved) VALUES (?,?,?,?,1)", pid[i], name, rating, content);
    run("UPDATE products SET rating = (SELECT AVG(rating) FROM reviews WHERE product_id = ? AND approved = 1), rating_count = (SELECT COUNT(*) FROM reviews WHERE product_id = ? AND approved = 1) WHERE id = ?", pid[i], pid[i], pid[i]);
  }

  const posts = [
    ["10-y-tuong-qua-sinh-nhat-cho-nguoi-yeu", "10 ý tưởng quà sinh nhật cho người yêu không bị nhàm", "Từ cốc đổi màu đến hộp quà bất ngờ — chọn món quà nói thay lời yêu thương."],
    ["chon-qua-20-11-y-nghia", "Chọn quà 20/11 ý nghĩa mà không quá cầu kỳ", "Gợi ý quà tặng thầy cô vừa tinh tế vừa hữu ích."],
    ["cach-chon-anh-in-dep", "Mẹo chọn ảnh để in lên quà thật đẹp", "Độ phân giải, ánh sáng và bố cục — 5 lưu ý trước khi gửi ảnh cho shop."],
  ];
  posts.forEach(([slug, title, excerpt], i) =>
    run("INSERT INTO posts (slug, title, excerpt, cover, html, created_at) VALUES (?,?,?,?,?, datetime('now', ?))", slug, title, excerpt, ph(["box", "frame", "mug"][i]),
      `<p>${excerpt}</p><h2>Gợi ý nhanh</h2><ul><li>Chọn món quà gắn với kỷ niệm chung.</li><li>Cá nhân hoá bằng tên, ngày đặc biệt hoặc ảnh.</li><li>Đừng quên một lời nhắn viết tay.</li></ul><p>Xem thêm các mẫu trong <a href="/products">cửa hàng</a>.</p>`, `-${i * 3} days`),
  );

  const faqs = [
    ["Bao lâu thì nhận được hàng?", "Shop làm trong 24–48h sau khi bạn duyệt mẫu. Thời gian giao 1–2 ngày nội thành, 2–4 ngày các tỉnh."],
    ["Tôi có được xem mẫu trước khi in không?", "Có. Sau khi đặt, shop gửi bản thiết kế qua Zalo để bạn duyệt hoặc chỉnh sửa miễn phí."],
    ["Shop có nhận đơn số lượng lớn / in logo không?", "Có, đơn từ 20 sản phẩm được báo giá riêng. Liên hệ hotline hoặc Zalo."],
    ["Xu là gì và dùng thế nào?", "Thành viên được hoàn xu khi đơn hoàn thành. Ở bước thanh toán, bật “Dùng xu” để giảm giá (tối đa 50% giá trị hàng)."],
    ["Thanh toán chuyển khoản có an toàn không?", "Bạn quét mã QR với nội dung là mã đơn. Hệ thống tự xác nhận khi nhận được tiền."],
  ];
  faqs.forEach(([q, a], i) => run("INSERT INTO faqs (q, a, sort) VALUES (?,?,?)", q, a, i));

  const pages: [string, string, string][] = [
    ["about", "Về chúng mình", "<p>Chúng mình bắt đầu từ một chiếc bàn nhỏ và niềm tin rằng món quà ý nghĩa nhất là món quà mang dấu ấn riêng.</p><p>Mỗi sản phẩm đều được thiết kế, duyệt mẫu và làm thủ công cẩn thận trước khi đến tay bạn.</p>"],
    ["policy-doi-tra", "Chính sách đổi trả", "<p>Sản phẩm cá nhân hoá được làm riêng nên không hỗ trợ đổi trả vì lý do thay đổi ý định.</p><p>Shop <b>đổi mới miễn phí</b> trong 7 ngày nếu sản phẩm lỗi, sai thông tin hoặc hư hỏng khi vận chuyển. Vui lòng quay video khi mở hàng.</p>"],
    ["policy-van-chuyen", "Chính sách vận chuyển", "<p>Giao toàn quốc qua đơn vị vận chuyển uy tín. Phí giao hàng hiển thị ở bước thanh toán; miễn phí cho đơn đạt mức quy định.</p>"],
    ["policy-thanh-toan", "Hình thức thanh toán", "<ul><li>Thanh toán khi nhận hàng (COD).</li><li>Chuyển khoản ngân hàng qua mã QR — xác nhận tự động.</li></ul>"],
    ["policy-bao-mat", "Chính sách bảo mật", "<p>Shop chỉ dùng thông tin bạn cung cấp (tên, số điện thoại, địa chỉ, ảnh) để làm và giao đơn hàng. Ảnh của bạn không được dùng cho mục đích khác nếu chưa được đồng ý.</p><p>Cookie dùng để lưu giỏ hàng; cookie đo lường quảng cáo chỉ bật khi bạn đồng ý.</p>"],
    ["policy-dieu-khoan", "Điều khoản sử dụng", "<p>Khi đặt hàng, bạn xác nhận có quyền sử dụng hình ảnh/nội dung gửi cho shop in ấn.</p>"],
  ];
  for (const [slug, title, html] of pages) run("INSERT INTO pages (slug, title, html) VALUES (?,?,?)", slug, title, html);

  run("INSERT INTO stores (name, address, phone, hours, map_url) VALUES (?,?,?,?,?)", "Cửa hàng chính", "Số 1 Phố Mẫu, Hà Nội", "0900000000", "8:00 – 21:00 hằng ngày", "https://maps.google.com");
});

console.log("✔ Đã tạo dữ liệu mẫu tại", dbPath);
