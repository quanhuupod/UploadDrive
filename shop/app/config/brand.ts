// Giá trị mặc định của shop. Phần lớn có thể sửa trong /admin/settings
// (giá trị trong admin sẽ ghi đè giá trị ở đây).
export const brandDefaults = {
  name: "Mầm Quà",
  tagline: "Quà tặng in tên, khắc chữ theo ý bạn",
  description:
    "Mầm Quà nhận làm quà tặng cá nhân hoá: móc khoá in tên, cốc in ảnh, khung ảnh, hộp quà kỷ niệm. Giao toàn quốc, thanh toán COD hoặc chuyển khoản.",
  domain: "mamqua.vn",
  phone: "0900000000",
  email: "hello@mamqua.vn",
  address: "Hà Nội, Việt Nam",
  zalo: "0900000000",
  messenger: "",
  facebook: "",
  instagram: "",
  tiktok: "",
  youtube: "",
  // Thông tin tài khoản nhận chuyển khoản (dùng tạo QR qua SePay/VietQR)
  bank: { code: "MBBank", account: "0000000000", holder: "NGUYEN VAN A" },
  freeShipFrom: 300000,
  shippingFee: 30000,
  // 1 xu = bao nhiêu đồng khi dùng; % giá trị đơn được hoàn xu
  xuValue: 100,
  xuEarnPercent: 2,
  analytics: { gaId: "", metaPixelId: "", plausibleDomain: "" },
  announcement: "Miễn phí giao hàng cho đơn từ 300.000đ · Làm xong trong 24–48h",
};

export type Brand = typeof brandDefaults;
