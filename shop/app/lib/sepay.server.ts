// Tự xác nhận chuyển khoản qua webhook SePay: khách chuyển đúng nội dung = mã đơn → cộng tiền vào đơn.
import "./env.server.ts";
import crypto from "node:crypto";
import { get, run, tx } from "./db.server";

import type { SepayResult } from "./shared";
export type { SepayResult };

/** Key lưu trong admin (settings.sepay), không có thì dùng SEPAY_WEBHOOK_KEY trong .env. */
export function sepayKey(): { key: string; source: "admin" | "env" | "" } {
  const row = get<{ value: string }>("SELECT value FROM settings WHERE key = 'sepay'");
  let k = "";
  try { k = row ? String(JSON.parse(row.value)?.key || "") : ""; } catch { /* bỏ qua */ }
  if (k) return { key: k, source: "admin" };
  const env = (process.env.SEPAY_WEBHOOK_KEY || "").trim();
  return { key: env, source: env ? "env" : "" };
}
export function setSepayKey(key: string) {
  run("INSERT INTO settings (key, value) VALUES ('sepay', ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value", JSON.stringify({ key }));
}
export const newSepayKey = () => crypto.randomBytes(24).toString("hex");
export const testEventId = () => `test-${crypto.randomBytes(6).toString("hex")}`;

export function checkAuth(header: string, key: string) {
  const got = header.replace(/^Apikey\s+/i, "").trim();
  if (!/^Apikey\s/i.test(header) || !got) return false;
  const a = crypto.createHash("sha256").update(got).digest();
  const b = crypto.createHash("sha256").update(key).digest();
  return crypto.timingSafeEqual(a, b);
}

/** Mã đơn trong nội dung chuyển khoản (ngân hàng hay bỏ dấu cách / thêm chữ trước sau). */
export function findOrderCode(text: string) {
  const up = text.toUpperCase();
  const cands = [
    ...(up.replace(/[^A-Z0-9]/g, " ").match(/MQ[A-Z0-9]{7}/g) || []),
    ...(up.replace(/[^A-Z0-9]/g, "").match(/MQ[A-Z0-9]{7}/g) || []), // ngân hàng chèn dấu cách / gạch vào giữa mã
  ];
  return cands.find((c) => get("SELECT 1 FROM orders WHERE code = ?", c)) || cands[0] || "";
}

/** Xử lý 1 giao dịch SePay. Trả kết quả để ghi nhật ký. */
export function applyTransaction(body: any): { result: SepayResult; code?: string } {
  const eventId = `sepay:${body.id}`;
  if (get("SELECT 1 FROM payment_events WHERE id = ?", eventId)) return { result: "duplicate" };
  const amount = Math.max(0, Math.round(Number(body.transferAmount) || 0));
  const code = findOrderCode(`${body.code || ""} ${body.content || ""} ${body.description || ""}`);
  const log = (result: SepayResult) => {
    run("INSERT INTO payment_events (id, payload, order_code, amount, result) VALUES (?, ?, ?, ?, ?)", eventId, JSON.stringify(body).slice(0, 4000), code, amount, result);
    return { result, code };
  };
  if (body.transferType !== "in") return log("out");
  if (!code) return log("no-code");
  const order = get<{ id: number; total: number; payment: string; pay_now: number; paid_amount: number; payment_status: string }>(
    "SELECT id, total, payment, pay_now, paid_amount, payment_status FROM orders WHERE code = ?", code,
  );
  if (!order) return log("no-order");
  if (!amount) return log("zero");
  const paid = order.paid_amount + amount;
  // Đủ toàn bộ → paid; đơn trả trước đủ tiền cọc → partial (còn lại thu khi giao)
  const status = paid >= order.total ? "paid" : order.payment === "deposit" && paid >= order.pay_now ? "partial" : order.payment_status;
  let out: { result: SepayResult; code?: string } = { result: "short" };
  tx(() => {
    run(
      `UPDATE orders SET paid_amount = ?, payment_status = ?,
         paid_at = CASE WHEN ? IN ('paid', 'partial') AND paid_at IS NULL THEN datetime('now') ELSE paid_at END,
         status = CASE WHEN ? IN ('paid', 'partial') AND status = 'new' THEN 'confirmed' ELSE status END
       WHERE id = ?`,
      paid, status, status, status, order.id,
    );
    if (status === order.payment_status && status !== "paid")
      run("UPDATE orders SET note = note || ? WHERE id = ?", `\n[SePay] Nhận ${amount.toLocaleString("vi-VN")}đ (tổng đã nhận ${paid.toLocaleString("vi-VN")}đ), chưa đủ số cần chuyển.`, order.id);
    out = log(status === "paid" ? "paid" : status === "partial" && order.payment_status !== "partial" ? "partial" : "short");
  });
  return out;
}
