import type { OrderItem, OrderRow } from "~/lib/models.server";
import { paymentLabel, paymentStatusLabel } from "~/lib/shared";
import { cn, formatDate, productImage, vnd } from "~/lib/format";

const steps: OrderRow["status"][] = ["new", "confirmed", "making", "shipping", "done"];
const labels: Record<OrderRow["status"], string> = {
  new: "Chờ xác nhận", confirmed: "Đã xác nhận", making: "Đang làm quà", shipping: "Đang giao", done: "Hoàn thành", cancelled: "Đã huỷ",
};

export function OrderStatus({ status }: { status: OrderRow["status"] }) {
  if (status === "cancelled") return <div className="rounded-2xl bg-red-50 p-4 text-center font-semibold text-red-600">Đơn hàng đã bị huỷ</div>;
  const idx = steps.indexOf(status);
  return (
    <ol className="grid grid-cols-5 gap-1">
      {steps.map((s, i) => (
        <li key={s} className="text-center">
          <div className={cn("mx-auto h-1.5 rounded-full", i <= idx ? "bg-brand-500" : "bg-black/10")} />
          <div className={cn("mt-2 text-[11px] sm:text-xs", i <= idx ? "font-semibold text-brand-600" : "text-black/60")}>{labels[s]}</div>
        </li>
      ))}
    </ol>
  );
}

export function OrderDetails({ order, items }: { order: OrderRow; items: OrderItem[] }) {
  const detail = JSON.parse(order.discount_detail || "[]") as { label: string; amount: number }[];
  const addons = JSON.parse(order.addons || "[]") as { id: string; name: string; price: number; qty: number }[];
  return (
    <div className="grid gap-4">
      <div className="grid gap-2">
        {items.map((it, i) => (
          <div key={i} className="flex gap-3 rounded-2xl bg-white p-3 ring-1 ring-black/5">
            <img src={it.design || productImage(it.image ? [it.image] : [])} alt="" className="size-16 rounded-xl object-cover" />
            <div className="min-w-0 flex-1 text-sm">
              <div className="font-semibold">{it.name}</div>
              <div className="text-xs text-black/75">
                {Object.entries(it.options).map(([k, v]) => (
                  <span key={k} className="mr-2">
                    {it.optionLabels[k] || k}: {v.startsWith("/uploads/") ? <a className="underline" href={v} target="_blank" rel="noreferrer">ảnh</a> : <b>{v}</b>}
                  </span>
                ))}
                {it.design && <a className="underline" href={it.design} target="_blank" rel="noreferrer">Thiết kế Studio</a>}
              </div>
              <div className="text-xs text-black/65">{vnd(it.unitPrice)} × {it.qty}</div>
            </div>
            <div className="text-sm font-semibold">{vnd(it.unitPrice * it.qty)}</div>
          </div>
        ))}
      </div>
      <dl className="grid gap-1.5 rounded-2xl bg-white p-4 text-sm ring-1 ring-black/5">
        <div className="flex justify-between"><dt className="text-black/75">Tạm tính</dt><dd>{vnd(order.subtotal)}</dd></div>
        {detail.map((d) => <div key={d.label} className="flex justify-between text-mint-600"><dt>{d.label}</dt><dd>-{vnd(d.amount)}</dd></div>)}
        {addons.map((a) => <div key={a.id} className="flex justify-between"><dt className="text-black/75">{a.name} (mua kèm)</dt><dd>{vnd(a.price * a.qty)}</dd></div>)}
        <div className="flex justify-between"><dt className="text-black/75">Giao hàng</dt><dd>{order.shipping ? vnd(order.shipping) : "Miễn phí"}</dd></div>
        <div className="flex justify-between border-t border-black/5 pt-2 text-base font-bold"><dt>Tổng</dt><dd className="text-brand-600">{vnd(order.total)}</dd></div>
        {order.payment === "deposit" && (
          <>
            <div className="flex justify-between"><dt className="text-black/75">Chuyển trước</dt><dd>{vnd(order.pay_now)}</dd></div>
            <div className="flex justify-between"><dt className="text-black/75">Trả khi nhận hàng</dt><dd>{vnd(Math.max(0, order.total - Math.max(order.paid_amount, order.pay_now)))}</dd></div>
          </>
        )}
        {order.paid_amount > 0 && <div className="flex justify-between text-mint-600"><dt>Đã nhận</dt><dd>{vnd(order.paid_amount)}</dd></div>}
      </dl>
      <div className="rounded-2xl bg-white p-4 text-sm ring-1 ring-black/5">
        <div className="font-semibold">{order.name} · {order.phone}</div>
        <div className="text-black/75">{[order.address, order.ward, order.province].filter(Boolean).join(", ")}</div>
        {order.email && <div className="text-black/75">{order.email}</div>}
        {order.recipient_type && <div className="mt-1 text-black/75">Quà tặng: {order.recipient_type}</div>}
        {order.note && <div className="mt-1 text-black/75">Ghi chú: {order.note}</div>}
        <div className="mt-1 text-xs text-black/60">Đặt ngày {formatDate(order.created_at)} · {paymentLabel[order.payment] || order.payment} · {paymentStatusLabel[order.payment_status] || order.payment_status}</div>
      </div>
    </div>
  );
}
