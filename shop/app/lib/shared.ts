// Hằng số & hàm dùng được cả ở server lẫn trình duyệt
import type { OrderRow, Product } from "./models.server";

export const orderStatusLabel: Record<OrderRow["status"], string> = {
  new: "Chờ xác nhận",
  confirmed: "Đã xác nhận",
  making: "Đang làm quà",
  shipping: "Đang giao",
  done: "Hoàn thành",
  cancelled: "Đã huỷ",
};

/** Phụ thu theo các trường cá nhân hoá khách đã điền */
export function extraPriceOf(p: Pick<Product, "personalization">, options: Record<string, string>) {
  let extra = 0;
  for (const f of p.personalization) if (f.extraPrice && options[f.key]) extra += f.extraPrice;
  return extra;
}

export const paymentLabel: Record<OrderRow["payment"], string> = {
  bank: "Chuyển khoản toàn bộ",
  deposit: "Trả trước một phần (chuyển khoản)",
  cod: "Thanh toán khi nhận hàng (COD)",
};

export const paymentStatusLabel: Record<OrderRow["payment_status"], string> = {
  pending: "Chưa thanh toán",
  partial: "Đã nhận tiền cọc",
  paid: "Đã thanh toán đủ",
  refunded: "Đã hoàn tiền",
};

export const RECIPIENT_TYPES = [
  "Người yêu", "Vợ / chồng", "Bạn thân", "Bố mẹ", "Anh chị em", "Con cái",
  "Đồng nghiệp / sếp", "Thầy cô", "Khách hàng / đối tác", "Tặng chính mình", "Khác",
];

const NORTH = ["Hà Nội", "Hải Phòng", "Bắc Ninh", "Cao Bằng", "Điện Biên", "Hưng Yên", "Lai Châu", "Lạng Sơn", "Lào Cai", "Ninh Bình", "Phú Thọ", "Quảng Ninh", "Sơn La", "Thái Nguyên", "Tuyên Quang"];
const CENTRAL = ["Thanh Hóa", "Nghệ An", "Hà Tĩnh", "Quảng Trị", "Huế", "Đà Nẵng", "Quảng Ngãi", "Gia Lai", "Khánh Hòa", "Đắk Lắk", "Lâm Đồng"];
export const regionOf = (province: string) => (NORTH.includes(province) ? "N" : CENTRAL.includes(province) ? "C" : "S");

/** Dự kiến ngày giao: số ngày làm quà + thời gian vận chuyển theo vùng */
export function deliveryEstimate(province: string, shopProvince: string, productionDays: number, from = new Date()) {
  const [a, b] = province === shopProvince ? [1, 2] : regionOf(province) === regionOf(shopProvince) ? [2, 3] : [3, 5];
  const add = (n: number) => {
    const d = new Date(from);
    d.setDate(d.getDate() + productionDays + n);
    return d;
  };
  const fmt = (d: Date) => d.toLocaleDateString("vi-VN", { weekday: "short", day: "2-digit", month: "2-digit" });
  return { from: fmt(add(a)), to: fmt(add(b)) };
}

/** So khớp không dấu cho ô tìm kiếm */
export const foldVi = (s: string) =>
  s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/đ/g, "d").replace(/Đ/g, "D").toLowerCase();
