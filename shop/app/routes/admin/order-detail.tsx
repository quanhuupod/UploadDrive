import { data, Form } from "react-router";
import type { Route } from "./+types/order-detail";
import { run } from "~/lib/db.server";
import { getOrderByCode, type OrderItem, type OrderRow } from "~/lib/models.server";
import { orderStatusLabel } from "~/lib/shared";
import { requireAdmin } from "~/lib/session.server";
import { creditXuIfDone, refundXuIfCancelled } from "~/lib/orders.server";
import { OrderDetails } from "~/components/order-view";
import { Flash, PageHead, SaveBar } from "~/components/admin-ui";

export async function loader({ request, params }: Route.LoaderArgs) {
  await requireAdmin(request);
  const order = getOrderByCode(params.code);
  if (!order) throw data(null, { status: 404 });
  return { order, items: JSON.parse(order.items) as OrderItem[] };
}

export async function action({ request, params }: Route.ActionArgs) {
  await requireAdmin(request);
  const order = getOrderByCode(params.code);
  if (!order) throw data(null, { status: 404 });
  const form = await request.formData();
  const status = String(form.get("status")) as OrderRow["status"];
  const paid = form.get("payment_status") === "paid" ? "paid" : "pending";
  if (!(status in orderStatusLabel)) return { msg: "Trạng thái không hợp lệ" };
  run(
    "UPDATE orders SET status = ?, payment_status = ?, paid_at = CASE WHEN ? = 'paid' AND paid_at IS NULL THEN datetime('now') ELSE paid_at END, note = ? WHERE id = ?",
    status, paid, paid, String(form.get("note") || "").slice(0, 2000), order.id,
  );
  creditXuIfDone(order.code);
  refundXuIfCancelled(order.code);
  return { msg: "Đã cập nhật đơn hàng" };
}

export default function OrderDetail({ loaderData: { order, items }, actionData }: Route.ComponentProps) {
  return (
    <>
      <PageHead title={`Đơn ${order.code}`}>
        <a href={`https://zalo.me/${order.phone}`} target="_blank" rel="noreferrer" className="btn-outline">Nhắn Zalo khách</a>
        <button onClick={() => window.print()} className="btn-ghost ring-1 ring-black/10">In phiếu</button>
      </PageHead>
      <Flash msg={actionData?.msg} />
      <div className="grid gap-4 lg:grid-cols-[1fr_340px]">
        <OrderDetails order={order} items={items} />
        <Form method="post" className="card grid h-fit gap-3 p-4">
          <label><span className="label">Trạng thái</span>
            <select name="status" defaultValue={order.status} className="input">
              {Object.entries(orderStatusLabel).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
          </label>
          <label><span className="label">Thanh toán</span>
            <select name="payment_status" defaultValue={order.payment_status} className="input">
              <option value="pending">Chưa thanh toán</option>
              <option value="paid">Đã thanh toán</option>
            </select>
          </label>
          <label><span className="label">Ghi chú</span><textarea name="note" defaultValue={order.note} rows={4} className="input" /></label>
          <SaveBar />
          {order.customer_id && <p className="text-xs text-black/50">Khách có tài khoản: khi chuyển “Hoàn thành” sẽ cộng {order.xu_earned} xu; khi “Đã huỷ” sẽ hoàn lại {order.xu_used} xu đã dùng.</p>}
        </Form>
      </div>
    </>
  );
}
