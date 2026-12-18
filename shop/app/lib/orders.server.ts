import crypto from "node:crypto";
import { get, run, tx } from "./db.server";
import { getBrand, type OrderItem, type PaymentMethod, type Pricing } from "./models.server";

export function newOrderCode() {
  const alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
  for (;;) {
    const bytes = crypto.randomBytes(7);
    const code = "MQ" + [...bytes].map((b) => alphabet[b % alphabet.length]).join("");
    if (!get("SELECT 1 FROM orders WHERE code = ?", code)) return code;
  }
}

export type CheckoutInput = {
  name: string;
  phone: string;
  email: string;
  address: string;
  province: string;
  ward: string;
  note: string;
  recipientType: string;
  birthDate: string;
  consentMedia: boolean;
  consentMarketing: boolean;
  payment: PaymentMethod;
  customerId: number | null;
};

export type PaymentOption = {
  value: PaymentMethod;
  available: boolean;
  /** lý do không chọn được */
  reason?: string;
  needsLogin?: boolean;
};

/**
 * Quy tắc thanh toán:
 *  - Chưa đăng nhập: chỉ chuyển khoản toàn bộ.
 *  - Đã đăng nhập: trả trước depositPercent% hoặc chuyển khoản toàn bộ.
 *  - COD (nếu bật trong admin): chỉ khách đã đăng nhập, đơn không vượt codMaxOrder và
 *    tổng COD các đơn chưa nhận không vượt codMaxOutstanding.
 */
export function paymentOptions(customerId: number | null, total: number): { options: PaymentOption[]; codOutstanding: number } {
  const cfg = getBrand().checkout;
  const loggedIn = !!customerId;
  const codOutstanding = customerId
    ? get<{ s: number }>(
        "SELECT COALESCE(SUM(total - paid_amount), 0) AS s FROM orders WHERE customer_id = ? AND payment IN ('cod', 'deposit') AND status NOT IN ('done', 'cancelled')",
        customerId,
      )!.s
    : 0;
  const options: PaymentOption[] = [{ value: "bank", available: true }];
  options.push(
    loggedIn
      ? { value: "deposit", available: true }
      : { value: "deposit", available: false, needsLogin: true, reason: "Đăng nhập để chọn trả trước" },
  );
  if (cfg.codEnabled) {
    let reason: string | undefined;
    if (!loggedIn) reason = "Đăng nhập để thanh toán khi nhận hàng";
    else if (total > cfg.codMaxOrder) reason = `Đơn trên ${cfg.codMaxOrder.toLocaleString("vi-VN")}đ chỉ nhận chuyển khoản trước.`;
    else if (codOutstanding + total > cfg.codMaxOutstanding)
      reason = `Bạn đang có đơn chưa nhận, còn ${codOutstanding.toLocaleString("vi-VN")}đ thu hộ. Tổng thu hộ tối đa ${cfg.codMaxOutstanding.toLocaleString("vi-VN")}đ, nên đơn này cần chuyển khoản trước. Nhận xong đơn trước là đặt COD lại được.`;
    options.push({ value: "cod", available: !reason, reason, needsLogin: !loggedIn });
  }
  return { options, codOutstanding };
}

export function createOrder(input: CheckoutInput, pricing: Pricing) {
  const code = newOrderCode();
  const items: OrderItem[] = pricing.lines.map((l) => ({
    productId: l.productId,
    slug: l.product.slug,
    name: l.product.name,
    image: l.product.images[0] || "",
    qty: l.qty,
    unitPrice: l.unitPrice,
    options: l.options,
    optionLabels: Object.fromEntries(l.product.personalization.map((f) => [f.key, f.label])),
    design: l.design,
  }));
  const prepaid = pricing.prepaid.applied ? pricing.prepaid.amount : 0;
  const discount = (pricing.combo?.amount || 0) + (pricing.voucher?.amount || 0) + prepaid + pricing.xuDiscount;
  const detail = [
    pricing.combo && { label: `Combo: ${pricing.combo.name}`, amount: pricing.combo.amount },
    pricing.voucher && { label: `Mã ${pricing.voucher.code}`, amount: pricing.voucher.amount },
    prepaid && { label: `Ưu đãi chuyển khoản trước ${pricing.prepaid.percent}%`, amount: prepaid },
    pricing.xuDiscount && { label: `Dùng ${pricing.xuUsed} xu`, amount: pricing.xuDiscount },
  ].filter(Boolean);
  const brand = getBrand();
  const goods = pricing.total - pricing.shipping - pricing.addonsTotal;
  const xuEarned = input.customerId ? Math.floor((goods * brand.xuEarnPercent) / 100 / brand.xuValue) : 0;
  const addons = pricing.addons.map((a) => ({ id: a.id, name: a.name, price: a.price, qty: a.qty, image: a.image }));

  tx(() => {
    run(
      `INSERT INTO orders (code, customer_id, name, phone, email, address, province, ward, note, recipient_type, birth_date,
        items, addons, subtotal, discount, discount_detail, voucher, xu_used, xu_earned, shipping, total,
        payment, pay_now, consent_media, consent_marketing)
       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
      code, input.customerId, input.name, input.phone, input.email, input.address, input.province, input.ward, input.note,
      input.recipientType, input.birthDate, JSON.stringify(items), JSON.stringify(addons), pricing.subtotal, discount,
      JSON.stringify(detail), pricing.voucher?.code ?? null, pricing.xuUsed, xuEarned, pricing.shipping, pricing.total,
      input.payment, pricing.payNow, input.consentMedia ? 1 : 0, input.consentMarketing ? 1 : 0,
    );
    if (pricing.voucher) run("UPDATE vouchers SET uses_left = uses_left - 1 WHERE code = ? AND uses_left > 0", pricing.voucher.code);
    for (const l of pricing.lines) {
      run("UPDATE products SET sold = sold + ? WHERE id = ?", l.qty, l.productId);
      if (l.product.flash) run("UPDATE flash_sales SET sold = sold + ? WHERE id = ?", l.qty, l.product.flash.id);
    }
    if (input.customerId && pricing.xuUsed) {
      run("UPDATE customers SET xu = xu - ? WHERE id = ? AND xu >= ?", pricing.xuUsed, input.customerId, pricing.xuUsed);
      run("INSERT INTO xu_log (customer_id, delta, reason) VALUES (?, ?, ?)", input.customerId, -pricing.xuUsed, `Dùng cho đơn ${code}`);
    }
    if (input.customerId) {
      run(
        `UPDATE customers SET email = CASE WHEN email = '' THEN ? ELSE email END,
           birth_date = CASE WHEN ? != '' THEN ? ELSE birth_date END,
           marketing_opt_in = CASE WHEN ? THEN 1 ELSE marketing_opt_in END WHERE id = ?`,
        input.email, input.birthDate, input.birthDate, input.consentMarketing ? 1 : 0, input.customerId,
      );
    }
  });
  return code;
}

/** Số tiền còn phải chuyển khoản ngay (QR) cho đơn */
export function amountDueNow(o: { payment: string; pay_now: number; paid_amount: number; total: number; payment_status: string; status: string }) {
  if (o.status === "cancelled" || o.payment === "cod" || o.payment_status === "paid") return 0;
  if (o.payment === "deposit" && o.payment_status === "partial") return 0;
  const target = o.payment === "deposit" ? o.pay_now : o.total;
  return Math.max(0, target - o.paid_amount);
}

/** Cloudflare Turnstile — chỉ bật khi có TURNSTILE_SITE_KEY và TURNSTILE_SECRET_KEY */
export const turnstileSiteKey = () => (process.env.TURNSTILE_SECRET_KEY && process.env.TURNSTILE_SITE_KEY) || "";
export async function verifyTurnstile(token: string, ip: string | null) {
  const secret = process.env.TURNSTILE_SECRET_KEY;
  if (!secret || !process.env.TURNSTILE_SITE_KEY) return true;
  if (!token) return false;
  const body = new URLSearchParams({ secret, response: token });
  if (ip) body.set("remoteip", ip);
  try {
    const r = await fetch("https://challenges.cloudflare.com/turnstile/v0/siteverify", { method: "POST", body, signal: AbortSignal.timeout(8000) });
    return ((await r.json()) as { success?: boolean }).success === true;
  } catch {
    return false;
  }
}

/** Cộng xu khi đơn hoàn thành (chỉ cộng một lần) */
export function creditXuIfDone(code: string) {
  const o = get<{ customer_id: number | null; xu_earned: number; status: string }>(
    "SELECT customer_id, xu_earned, status FROM orders WHERE code = ?",
    code,
  );
  if (!o?.customer_id || !o.xu_earned || o.status !== "done") return;
  const reason = `Hoàn xu đơn ${code}`;
  if (get("SELECT 1 FROM xu_log WHERE customer_id = ? AND reason = ?", o.customer_id, reason)) return;
  tx(() => {
    run("UPDATE customers SET xu = xu + ? WHERE id = ?", o.xu_earned, o.customer_id);
    run("INSERT INTO xu_log (customer_id, delta, reason) VALUES (?, ?, ?)", o.customer_id, o.xu_earned, reason);
  });
}

/** Trả lại xu nếu đơn bị huỷ */
export function refundXuIfCancelled(code: string) {
  const o = get<{ customer_id: number | null; xu_used: number; status: string }>(
    "SELECT customer_id, xu_used, status FROM orders WHERE code = ?",
    code,
  );
  if (!o?.customer_id || !o.xu_used || o.status !== "cancelled") return;
  const reason = `Trả xu đơn huỷ ${code}`;
  if (get("SELECT 1 FROM xu_log WHERE customer_id = ? AND reason = ?", o.customer_id, reason)) return;
  tx(() => {
    run("UPDATE customers SET xu = xu + ? WHERE id = ?", o.xu_used, o.customer_id);
    run("INSERT INTO xu_log (customer_id, delta, reason) VALUES (?, ?, ?)", o.customer_id, o.xu_used, reason);
  });
}

export function bankQrUrl(code: string, amount: number) {
  const { bank } = getBrand();
  const sp = new URLSearchParams({ acc: bank.account, bank: bank.code, amount: String(amount), des: code });
  return `https://qr.sepay.vn/img?${sp}`;
}
