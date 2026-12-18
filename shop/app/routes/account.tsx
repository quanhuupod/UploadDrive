import { Form, Link, redirect } from "react-router";
import { Coins, LogOut, Package } from "lucide-react";
import type { Route } from "./+types/account";
import { all, run } from "~/lib/db.server";
import { getBrand, type OrderRow } from "~/lib/models.server";
import { orderStatusLabel } from "~/lib/shared";
import { getCustomer } from "~/lib/session.server";
import { Breadcrumb } from "~/components/breadcrumb";
import { formatDate, vnd } from "~/lib/format";

export const meta: Route.MetaFunction = () => [{ title: "Tài khoản" }, { name: "robots", content: "noindex" }];

export async function loader({ request }: Route.LoaderArgs) {
  const customer = await getCustomer(request);
  if (!customer) throw redirect("/login?next=/account");
  return {
    customer,
    orders: all<OrderRow>("SELECT * FROM orders WHERE customer_id = ? ORDER BY id DESC LIMIT 50", customer.id),
    xuLog: all<{ delta: number; reason: string; created_at: string }>("SELECT delta, reason, created_at FROM xu_log WHERE customer_id = ? ORDER BY id DESC LIMIT 30", customer.id),
    xuValue: getBrand().xuValue,
  };
}

export async function action({ request }: Route.ActionArgs) {
  const customer = await getCustomer(request);
  if (!customer) throw redirect("/login");
  const form = await request.formData();
  run("UPDATE customers SET name = ? WHERE id = ?", String(form.get("name") || "").trim().slice(0, 80), customer.id);
  return { ok: true };
}

export default function Account({ loaderData }: Route.ComponentProps) {
  const { customer, orders, xuLog, xuValue } = loaderData;
  return (
    <div className="container-x">
      <Breadcrumb items={[{ label: "Tài khoản" }]} />
      <div className="grid gap-6 lg:grid-cols-[320px_1fr]">
        <aside className="grid h-fit gap-4">
          <div className="card p-5">
            <div className="text-sm text-black/50">Xin chào</div>
            <Form method="post" className="mt-1 flex gap-2">
              <input name="name" defaultValue={customer.name} placeholder="Tên của bạn" className="input" />
              <button className="btn-dark !px-3">Lưu</button>
            </Form>
            <div className="mt-2 text-sm text-black/60">{customer.phone}</div>
            <Form method="post" action="/logout" className="mt-4">
              <button className="btn-ghost !px-0 text-red-600"><LogOut className="size-4" /> Đăng xuất</button>
            </Form>
          </div>
          <div className="rounded-3xl bg-gradient-to-br from-amber-300 to-amber-500 p-5 text-ink">
            <div className="flex items-center gap-2 font-semibold"><Coins /> Xu của bạn</div>
            <div className="mt-1 font-display text-4xl font-extrabold">{customer.xu}</div>
            <div className="text-sm">≈ {vnd(customer.xu * xuValue)} khi thanh toán</div>
          </div>
          <div className="card p-5">
            <h3 className="mb-2 font-semibold">Lịch sử xu</h3>
            {!xuLog.length && <p className="text-sm text-black/50">Chưa có giao dịch xu.</p>}
            <ul className="grid gap-1.5 text-sm">
              {xuLog.map((x, i) => (
                <li key={i} className="flex justify-between gap-2">
                  <span className="text-black/60">{x.reason}<br /><span className="text-xs">{formatDate(x.created_at)}</span></span>
                  <b className={x.delta > 0 ? "text-mint-600" : "text-red-600"}>{x.delta > 0 ? "+" : ""}{x.delta}</b>
                </li>
              ))}
            </ul>
          </div>
        </aside>
        <section>
          <h1 className="section-title mb-4">Đơn hàng của bạn</h1>
          {!orders.length && <p className="text-black/50">Bạn chưa có đơn hàng nào. <Link to="/products" className="text-brand-600 underline">Mua sắm ngay</Link></p>}
          <div className="grid gap-3">
            {orders.map((o) => (
              <Link key={o.id} to={`/order/${o.code}`} className="flex items-center gap-4 rounded-2xl bg-white p-4 ring-1 ring-black/5 hover:ring-brand-300">
                <Package className="size-8 text-brand-500" />
                <div className="flex-1">
                  <div className="font-semibold">{o.code}</div>
                  <div className="text-xs text-black/50">{formatDate(o.created_at)} · {JSON.parse(o.items).length} sản phẩm</div>
                </div>
                <div className="text-right">
                  <div className="font-bold text-brand-600">{vnd(o.total)}</div>
                  <div className="text-xs">{orderStatusLabel[o.status]}</div>
                </div>
              </Link>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}
