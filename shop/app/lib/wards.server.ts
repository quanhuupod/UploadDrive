import wards from "~/data/wards.json";
import { PROVINCES } from "./provinces";

// Danh sách phường/xã theo 34 tỉnh, thành (đơn vị hành chính 2 cấp từ 01/07/2025).
// Nguồn: gói npm "vietnam-address-database" (MIT), đã rút gọn chỉ còn tên.
const data = wards as Record<string, string[]>;

export const wardsOf = (province: string) => (PROVINCES.includes(province) ? data[province] || [] : []);
export const isValidWard = (province: string, ward: string) => wardsOf(province).includes(ward);
