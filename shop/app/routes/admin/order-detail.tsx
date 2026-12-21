import { data, Form } from "react-router";
import type { Route } from "./+types/order-detail";
import { run } from "~/lib/db.server";
import { designFilesFor, getOrderByCode, type OrderItem, type OrderRow } from "~/lib/models.server";
import { DesignFilesLinks } from "~/components/design-files";
import { orderStatusLabel, paymentLabel, paymentStatusLabel } from "~/lib/shared";
import { requireAdmin } from "~/lib/session.server";
import { creditXuIfDone, refundXuIfCancelled } from "~/lib/orders.server";
import { OrderDetails, PaymentBadge } from "~/components/order-view";
import { Flash, PageHead, SaveBar } from "~/components/admin-ui";

export async function loader({ request, params }: Route.LoaderArgs) {
  await requireAdmin(request);
  const order = getOrderByCode(params.code);
  if (!order) throw data(null, { status: 404 });
  const items = JSON.parse(order.items) as OrderItem[];
  return { order, items, designFiles: designFilesFor(items.map((i) => i.design || "")) };
}

export async function action({ request, params }: Route.ActionArgs) {
  await requireAdmin(request);
  const order = getOrderByCode(params.code);
  if (!order) throw data(null, { status: 404 });
  const form = await request.formData();
  const status = String(form.get("status")) as OrderRow["status"];
  const ps = String(form.get("payment_status"));
  const paid = (ps in paymentStatusLabel ? ps : "pending") as OrderRow["payment_status"];
  const paidAmount = Math.max(0, Math.round(Number(form.get("paid_amount")) || 0));
  if (!(status in orderStatusLabel)) return { msg: "Trạng thái không hợp lệ" };
  run(
    `UPDATE orders SET status = ?, payment_status = ?, paid_amount = ?,
       paid_at = CASE WHEN ? IN ('paid', 'partial') AND paid_at IS NULL THEN datetime('now') ELSE paid_at END, note = ? WHERE id = ?`,
    status, paid, paidAmount, paid, String(form.get("note") || "").slice(0, 2000), order.id,
  );
  creditXuIfDone(order.code);
  refundXuIfCancelled(order.code);
  return { msg: "Đã cập nhật đơn hàng" };
}

export default function OrderDetail({ loaderData: { order, items, designFiles }, actionData }: Route.ComponentProps) {
  return (
    <>
      <PageHead title={`Đơn ${order.code}`}>
        <span className="self-center"><PaymentBadge order={order} size="lg" /></span>
        <a href={`https://zalo.me/${order.phone}`} target="_blank" rel="noreferrer" className="btn-outline">Nhắn Zalo khách</a>
        <button onClick={() => window.print()} className="btn-ghost ring-1 ring-black/10">In phiếu</button>
      </PageHead>
      <Flash msg={actionData?.msg} />
      <div className="grid gap-4 lg:grid-cols-[1fr_340px]">
        <div className="grid h-fit gap-4">
          <OrderDetails order={order} items={items} />
          {items.some((i) => i.design) && (
            <div className="card grid gap-3 p-4">
              <h2 className="font-semibold">File thiết kế Studio để in</h2>
              {items.filter((i) => i.design).map((it, i) => (
                <div key={i} className="flex gap-3">
                  <img src={it.design} alt="" className="size-20 rounded-xl object-cover ring-1 ring-black/5" />
                  <div className="grid content-start gap-1.5 text-sm">
                    <div className="font-semibold">{it.name} × {it.qty}</div>
                    <DesignFilesLinks files={designFiles[it.design!]} mockup={it.design!} />
                  </div>
                </div>
              ))}
              <p className="text-xs text-black/65">File in: nền trong suốt, chỉ gồm phần trong vùng in, dùng ảnh gốc khách tải lên.</p>
            </div>
          )}
        </div>
        <Form method="post" className="card grid h-fit gap-3 p-4">
          <label><span className="label">Trạng thái</span>
            <select name="status" defaultValue={order.status} className="input">
              {Object.entries(orderStatusLabel).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
          </label>
          <label><span className="label">Thanh toán</span>
            <select name="payment_status" defaultValue={order.payment_status} className="input">
              {Object.entries(paymentStatusLabel).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
          </label>
          <label><span className="label">Đã nhận (đồng)</span><input name="paid_amount" type="number" min={0} defaultValue={order.paid_amount} className="input" /></label>
          <div className="rounded-xl bg-black/[.03] px-3 py-2 text-xs text-black/75">
            Cách thanh toán: <b>{paymentLabel[order.payment] || order.payment}</b>
            {order.payment === "deposit" && <> · cần chuyển trước {order.pay_now.toLocaleString("vi-VN")}đ, thu khi giao {Math.max(0, order.total - order.paid_amount).toLocaleString("vi-VN")}đ</>}
            {(order.consent_media || order.consent_marketing) ? <><br />Khách đồng ý: {[order.consent_media && "dùng ảnh đơn để quảng cáo", order.consent_marketing && "nhận email ưu đãi"].filter(Boolean).join(", ")}</> : null}
            {order.birth_date && <><br />Sinh nhật khách: {order.birth_date.split("-").reverse().join("/")}</>}
          </div>
          <label><span className="label">Ghi chú</span><textarea name="note" defaultValue={order.note} rows={4} className="input" /></label>
          <SaveBar />
          {order.customer_id && <p className="text-xs text-black/65">Khách có tài khoản: khi chuyển “Hoàn thành” sẽ cộng {order.xu_earned} xu; khi “Đã huỷ” sẽ hoàn lại {order.xu_used} xu đã dùng.</p>}
        </Form>
      </div>
    </>
  );
}
