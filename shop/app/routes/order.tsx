import { data, Link, useRevalidator } from "react-router";
import { useEffect } from "react";
import { CheckCircle2, Copy, Loader2 } from "lucide-react";
import type { Route } from "./+types/order";
import { getBrand, getOrderByCode, type OrderItem } from "~/lib/models.server";
import { getCustomer, getSession } from "~/lib/session.server";
import { amountDueNow, bankQrUrl } from "~/lib/orders.server";
import { OrderDetails, OrderStatus } from "~/components/order-view";
import { track } from "~/components/analytics";
import { vnd } from "~/lib/format";

export const meta: Route.MetaFunction = ({ params }) => [{ title: `Đơn hàng ${params.code}` }, { name: "robots", content: "noindex" }];

export async function loader({ request, params }: Route.LoaderArgs) {
  const order = getOrderByCode(params.code);
  if (!order) throw data(null, { status: 404 });
  // Chỉ người đặt (cùng trình duyệt), chủ tài khoản hoặc người đã tra cứu đúng SĐT mới xem được
  const session = await getSession(request);
  const customer = await getCustomer(request);
  const allowed =
    ((session.get("orders") as string[] | undefined) || []).includes(order.code) ||
    (customer && customer.id === order.customer_id);
  if (!allowed) throw data(null, { status: 404 });
  const brand = getBrand();
  const due = amountDueNow(order);
  return {
    due,
    order,
    items: JSON.parse(order.items) as OrderItem[],
    isNew: new URL(request.url).searchParams.get("new") === "1",
    qr: due > 0 ? bankQrUrl(order.code, due) : null,
    bank: brand.bank,
  };
}

export default function OrderPage({ loaderData }: Route.ComponentProps) {
  const { order, items, isNew, qr, bank, due } = loaderData;
  const revalidator = useRevalidator();
  useEffect(() => {
    if (isNew) track("Purchase", { value: order.total, currency: "VND", content_ids: items.map((i) => i.productId) });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  // Đợi webhook SePay báo đã nhận tiền
  useEffect(() => {
    if (!qr) return;
    const t = setInterval(async () => {
      const r = await fetch(`/api/order-status/${order.code}`).then((r) => r.json()).catch(() => null);
      if (r?.paid || r?.partial) revalidator.revalidate();
    }, 5000);
    return () => clearInterval(t);
  }, [qr, order.code, revalidator]);
  return (
    <div className="container-x max-w-3xl py-8">
      <div className="text-center">
        <CheckCircle2 className="mx-auto size-14 text-mint-600" />
        <h1 className="mt-3 font-display text-3xl font-extrabold">{isNew ? "Đặt hàng thành công!" : "Chi tiết đơn hàng"}</h1>
        <p className="mt-1 text-black/75">Mã đơn: <b className="text-ink">{order.code}</b> — shop sẽ liên hệ qua Zalo/điện thoại để gửi mẫu duyệt.</p>
      </div>
      <div className="my-6"><OrderStatus status={order.status} /></div>
      {qr && (
        <div className="card mb-6 grid items-center gap-5 p-5 sm:grid-cols-[220px_1fr]">
          <img src={qr} alt="Mã QR chuyển khoản" className="mx-auto w-56 rounded-2xl ring-1 ring-black/10" />
          <div className="grid gap-2 text-sm">
            <h2 className="text-lg font-bold">{order.payment === "deposit" ? "Quét mã để chuyển tiền cọc" : "Quét mã để thanh toán"}</h2>
            <Info label="Ngân hàng" value={bank.code} />
            <Info label="Số tài khoản" value={bank.account} copy />
            <Info label="Chủ tài khoản" value={bank.holder} />
            <Info label="Số tiền" value={vnd(due)} copy={String(due)} />
            <Info label="Nội dung" value={order.code} copy />
            {order.payment === "deposit" && <p className="text-black/75">Phần còn lại <b className="text-ink">{vnd(order.total - order.pay_now)}</b> bạn trả cho shipper khi nhận quà.</p>}
            <p className="flex items-center gap-2 rounded-xl bg-amber-50 px-3 py-2 text-amber-700"><Loader2 className="size-4 animate-spin" /> Đang chờ thanh toán — trang tự cập nhật khi nhận được tiền.</p>
          </div>
        </div>
      )}
      {order.payment_status === "paid" && (
        <div className="mb-6 rounded-2xl bg-mint-100 p-4 text-center font-semibold text-mint-600">Đã nhận đủ thanh toán. Cảm ơn bạn!</div>
      )}
      {order.payment_status === "partial" && (
        <div className="mb-6 rounded-2xl bg-mint-100 p-4 text-center text-mint-600">
          <b>Đã nhận tiền cọc {vnd(order.paid_amount)}.</b> Phần còn lại {vnd(Math.max(0, order.total - order.paid_amount))} bạn trả khi nhận hàng.
        </div>
      )}
      <OrderDetails order={order} items={items} />
      <div className="mt-6 flex justify-center gap-2">
        <Link to="/products" className="btn-outline">Tiếp tục mua sắm</Link>
        <Link to="/track" className="btn-ghost">Tra cứu đơn khác</Link>
      </div>
    </div>
  );
}

function Info({ label, value, copy }: { label: string; value: string; copy?: boolean | string }) {
  return (
    <div className="flex items-center justify-between gap-2 rounded-xl bg-black/[.03] px-3 py-2">
      <span className="text-black/65">{label}</span>
      <span className="flex items-center gap-2 font-semibold">
        {value}
        {copy && (
          <button type="button" onClick={() => navigator.clipboard?.writeText(typeof copy === "string" ? copy : value)} aria-label="Sao chép" className="text-brand-500">
            <Copy className="size-4" />
          </button>
        )}
      </span>
    </div>
  );
}
