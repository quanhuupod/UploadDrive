import { Form } from "react-router";
import { Tag } from "lucide-react";
import type { Pricing } from "~/lib/models.server";
import { vnd } from "~/lib/format";

export function Summary({
  pricing, voucher, error, children, voucherForm = true,
}: {
  pricing: Pricing;
  voucher: string | null;
  error?: string | null;
  children?: React.ReactNode;
  voucherForm?: boolean;
}) {
  return (
    <aside className="card h-fit p-5 lg:sticky lg:top-32">
      <h2 className="text-lg font-bold">Tóm tắt đơn hàng</h2>
      {voucherForm && (
        <Form method="post" action="/cart" className="mt-4 flex gap-2" preventScrollReset>
          <div className="relative flex-1">
            <Tag className="absolute left-3 top-1/2 size-4 -translate-y-1/2 text-black/60" />
            <input name="code" defaultValue={voucher || ""} placeholder="Nhập mã giảm giá" className="input !pl-9 uppercase placeholder:normal-case" />
          </div>
          <button name="intent" value="voucher" className="btn-dark">Áp dụng</button>
        </Form>
      )}
      {error && <p className="mt-2 text-xs text-red-600">{error}</p>}
      <dl className="mt-4 grid gap-2 text-sm">
        <Row label={`Tạm tính (${pricing.qty} sản phẩm)`} value={vnd(pricing.subtotal)} />
        {pricing.combo && <Row label={`Combo: ${pricing.combo.name}`} value={`-${vnd(pricing.combo.amount)}`} green />}
        {pricing.voucher && <Row label={`Mã ${pricing.voucher.code}`} value={`-${vnd(pricing.voucher.amount)}`} green />}
        {pricing.xuDiscount > 0 && <Row label={`Dùng ${pricing.xuUsed} xu`} value={`-${vnd(pricing.xuDiscount)}`} green />}
        <Row label="Phí giao hàng (dự kiến)" value={pricing.shipping ? vnd(pricing.shipping) : "Miễn phí"} />
        <div className="mt-2 flex items-baseline justify-between border-t border-black/5 pt-3">
          <dt className="font-semibold">Tổng cộng</dt>
          <dd className="font-display text-2xl font-black text-brand-600">{vnd(pricing.total)}</dd>
        </div>
      </dl>
      {children}
    </aside>
  );
}

function Row({ label, value, green }: { label: string; value: string; green?: boolean }) {
  return (
    <div className="flex justify-between gap-3">
      <dt className="text-black/75">{label}</dt>
      <dd className={green ? "font-semibold text-mint-600" : "font-semibold"}>{value}</dd>
    </div>
  );
}
