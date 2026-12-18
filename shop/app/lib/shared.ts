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
