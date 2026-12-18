import { data } from "react-router";
import crypto from "node:crypto";
import type { Route } from "./+types/api.sepay-webhook";
import { get, run, tx } from "~/lib/db.server";

/**
 * Webhook SePay: cấu hình trong my.sepay.vn → Webhooks
 *   URL: https://<domain>/api/sepay-webhook
 *   Kiểu chứng thực: API Key  →  header "Authorization: Apikey <SEPAY_WEBHOOK_KEY>"
 * SePay gửi JSON gồm id, transferType ("in"/"out"), transferAmount, content, code...
 */
export async function action({ request }: Route.ActionArgs) {
  const key = process.env.SEPAY_WEBHOOK_KEY;
  if (!key) return data({ success: false, message: "webhook disabled" }, { status: 503 });
  const auth = request.headers.get("authorization") || "";
  const expected = `Apikey ${key}`;
  if (auth.length !== expected.length || !crypto.timingSafeEqual(Buffer.from(auth), Buffer.from(expected))) {
    return data({ success: false }, { status: 401 });
  }
  const body = (await request.json().catch(() => null)) as any;
  if (!body?.id) return data({ success: false }, { status: 400 });
  const eventId = `sepay:${body.id}`;
  if (get("SELECT 1 FROM payment_events WHERE id = ?", eventId)) return { success: true, duplicate: true };
  run("INSERT INTO payment_events (id, payload) VALUES (?, ?)", eventId, JSON.stringify(body));
  if (body.transferType !== "in") return { success: true };

  const text = `${body.code || ""} ${body.content || ""} ${body.description || ""}`.toUpperCase();
  const m = text.match(/MQ[A-Z0-9]{7}/);
  if (!m) return { success: true, matched: false };
  const order = get<{ id: number; total: number; payment: string; pay_now: number; paid_amount: number; payment_status: string }>(
    "SELECT id, total, payment, pay_now, paid_amount, payment_status FROM orders WHERE code = ?",
    m[0],
  );
  if (!order) return { success: true, matched: false };
  const amount = Math.max(0, Math.round(Number(body.transferAmount) || 0));
  if (!amount) return { success: true, matched: true };
  const paid = order.paid_amount + amount;
  // Đủ toàn bộ → paid; đơn trả trước đủ tiền cọc → partial (còn lại thu khi giao)
  const status = paid >= order.total ? "paid" : order.payment === "deposit" && paid >= order.pay_now ? "partial" : order.payment_status;
  tx(() => {
    run(
      `UPDATE orders SET paid_amount = ?, payment_status = ?,
         paid_at = CASE WHEN ? IN ('paid', 'partial') AND paid_at IS NULL THEN datetime('now') ELSE paid_at END,
         status = CASE WHEN ? IN ('paid', 'partial') AND status = 'new' THEN 'confirmed' ELSE status END
       WHERE id = ?`,
      paid, status, status, status, order.id,
    );
    if (status === order.payment_status && status !== "paid")
      run("UPDATE orders SET note = note || ? WHERE id = ?", `\n[Hệ thống] Nhận ${amount.toLocaleString("vi-VN")}đ (tổng đã nhận ${paid.toLocaleString("vi-VN")}đ), chưa đủ số cần chuyển.`, order.id);
  });
  return { success: true, matched: true, paid: status === "paid", partial: status === "partial" };
}

export const loader = () => data({ ok: true, hint: "POST only" });
