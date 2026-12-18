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
  checkout: {
    /** % khách đã đăng nhập được chọn trả trước (phần còn lại thu khi nhận hàng) */
    depositPercent: 50,
    /** Cho phép thanh toán khi nhận hàng (chỉ khách đã đăng nhập) */
    codEnabled: false,
    /** Đơn trên mức này chỉ nhận chuyển khoản */
    codMaxOrder: 2000000,
    /** Tổng tiền COD của các đơn chưa nhận tối đa */
    codMaxOutstanding: 3000000,
    /** Ưu đãi khi chuyển khoản toàn bộ — không dùng chung với mã giảm giá */
    prepaidOffer: { enabled: true, percent: 5, maxAmount: 50000, minOrder: 200000 },
    /** Số xu tối thiểu mới được dùng */
    xuMinUse: 100,
    /** Số ngày làm quà trước khi giao */
    productionDays: 2,
    /** Món mua kèm ở trang thanh toán */
    addons: [
      { id: "goi-qua", name: "Gói quà giấy kraft & nơ", price: 15000, image: "/placeholder/box.svg" },
      { id: "thiep", name: "Thiệp viết tay lời chúc", price: 10000, image: "/placeholder/card.svg" },
      { id: "tui-giay", name: "Túi giấy xinh", price: 8000, image: "/placeholder/product.svg" },
    ] as Addon[],
  },
};

export type Addon = { id: string; name: string; price: number; image: string };

export type Brand = typeof brandDefaults;
