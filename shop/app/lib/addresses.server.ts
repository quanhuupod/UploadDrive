import { all, get, run, tx } from "./db.server";
import { PROVINCES } from "./provinces";
import { isValidWard } from "./wards.server";

export type Address = { id: number; customer_id: number; name: string; phone: string; province: string; ward: string; address: string; is_default: number };

export const PHONE_RE = /^(0|\+84)(3|5|7|8|9)\d{8}$/;

export const listAddresses = (customerId: number) =>
  all<Address>("SELECT * FROM addresses WHERE customer_id = ? ORDER BY is_default DESC, id DESC", customerId);

export function readAddress(form: FormData, prefix = "") {
  const s = (k: string, max: number) => String(form.get(prefix + k) || "").trim().slice(0, max);
  return {
    name: s("name", 80),
    phone: s("phone", 15).replace(/[\s.-]/g, ""),
    province: s("province", 60),
    ward: s("ward", 80),
    address: s("address", 300),
  };
}

export function validateAddress(a: ReturnType<typeof readAddress>) {
  const errors: Record<string, string> = {};
  if (a.name.length < 2) errors.name = "Vui lòng nhập họ tên";
  if (!PHONE_RE.test(a.phone)) errors.phone = "Số điện thoại không hợp lệ";
  if (!PROVINCES.includes(a.province)) errors.province = "Chọn tỉnh / thành phố";
  else if (!isValidWard(a.province, a.ward)) errors.ward = "Chọn phường / xã";
  if (a.address.length < 3) errors.address = "Nhập số nhà, tên đường";
  return errors;
}

export function saveAddress(customerId: number, a: ReturnType<typeof readAddress>, opts: { id?: number; makeDefault?: boolean } = {}) {
  return tx(() => {
    const count = get<{ n: number }>("SELECT COUNT(*) AS n FROM addresses WHERE customer_id = ?", customerId)!.n;
    const makeDefault = opts.makeDefault || count === 0;
    if (makeDefault) run("UPDATE addresses SET is_default = 0 WHERE customer_id = ?", customerId);
    if (opts.id) {
      run(
        "UPDATE addresses SET name = ?, phone = ?, province = ?, ward = ?, address = ?, is_default = CASE WHEN ? THEN 1 ELSE is_default END WHERE id = ? AND customer_id = ?",
        a.name, a.phone, a.province, a.ward, a.address, makeDefault ? 1 : 0, opts.id, customerId,
      );
      return opts.id;
    }
    // không lưu trùng địa chỉ y hệt
    const dup = get<{ id: number }>(
      "SELECT id FROM addresses WHERE customer_id = ? AND name = ? AND phone = ? AND province = ? AND ward = ? AND address = ?",
      customerId, a.name, a.phone, a.province, a.ward, a.address,
    );
    if (dup) return dup.id;
    if (count >= 20) return null;
    return Number(
      run("INSERT INTO addresses (customer_id, name, phone, province, ward, address, is_default) VALUES (?, ?, ?, ?, ?, ?, ?)",
        customerId, a.name, a.phone, a.province, a.ward, a.address, makeDefault ? 1 : 0).lastInsertRowid,
    );
  });
}

export function deleteAddress(customerId: number, id: number) {
  tx(() => {
    const wasDefault = get<{ is_default: number }>("SELECT is_default FROM addresses WHERE id = ? AND customer_id = ?", id, customerId)?.is_default;
    run("DELETE FROM addresses WHERE id = ? AND customer_id = ?", id, customerId);
    if (wasDefault) run("UPDATE addresses SET is_default = 1 WHERE id = (SELECT id FROM addresses WHERE customer_id = ? ORDER BY id DESC LIMIT 1)", customerId);
  });
}

export function setDefaultAddress(customerId: number, id: number) {
  tx(() => {
    if (!get("SELECT 1 FROM addresses WHERE id = ? AND customer_id = ?", id, customerId)) return;
    run("UPDATE addresses SET is_default = 0 WHERE customer_id = ?", customerId);
    run("UPDATE addresses SET is_default = 1 WHERE id = ? AND customer_id = ?", id, customerId);
  });
}
