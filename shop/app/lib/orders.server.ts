import crypto from "node:crypto";
import { get, run, tx } from "./db.server";
import { getBrand, type OrderItem, type Pricing } from "./models.server";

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
  note: string;
  payment: "cod" | "bank";
  customerId: number | null;
};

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
  const discount = (pricing.combo?.amount || 0) + (pricing.voucher?.amount || 0) + pricing.xuDiscount;
  const detail = [
    pricing.combo && { label: `Combo: ${pricing.combo.name}`, amount: pricing.combo.amount },
    pricing.voucher && { label: `Mã ${pricing.voucher.code}`, amount: pricing.voucher.amount },
    pricing.xuDiscount && { label: `Dùng ${pricing.xuUsed} xu`, amount: pricing.xuDiscount },
  ].filter(Boolean);
  const brand = getBrand();
  const xuEarned = input.customerId ? Math.floor(((pricing.total - pricing.shipping) * brand.xuEarnPercent) / 100 / brand.xuValue) : 0;

  tx(() => {
    run(
      `INSERT INTO orders (code, customer_id, name, phone, email, address, province, note, items, subtotal, discount,
        discount_detail, voucher, xu_used, xu_earned, shipping, total, payment)
       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
      code, input.customerId, input.name, input.phone, input.email, input.address, input.province, input.note,
      JSON.stringify(items), pricing.subtotal, discount, JSON.stringify(detail), pricing.voucher?.code ?? null,
      pricing.xuUsed, xuEarned, pricing.shipping, pricing.total, input.payment,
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
  });
  return code;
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
