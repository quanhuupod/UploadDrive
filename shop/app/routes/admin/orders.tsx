import { PaymentBadge } from "~/components/order-view";
import { Form, Link, useSearchParams } from "react-router";
import type { Route } from "./+types/orders";
import { all, get } from "~/lib/db.server";
import type { OrderRow } from "~/lib/models.server";
import { orderStatusLabel } from "~/lib/shared";
import { requireAdmin } from "~/lib/session.server";
import { Pagination } from "~/components/pagination";
import { PageHead } from "~/components/admin-ui";
import { cn, formatDate, vnd } from "~/lib/format";

export async function loader({ request }: Route.LoaderArgs) {
  await requireAdmin(request);
  const sp = new URL(request.url).searchParams;
  const where: string[] = [];
  const params: any[] = [];
  const status = sp.get("status");
  if (status && status in orderStatusLabel) { where.push("status = ?"); params.push(status); }
  if (sp.get("unpaid") === "1") where.push("payment IN ('bank', 'deposit') AND payment_status = 'pending' AND status != 'cancelled'");
  const q = sp.get("q")?.trim();
  if (q) { where.push("(code LIKE ? OR phone LIKE ? OR name LIKE ?)"); params.push(`%${q.toUpperCase()}%`, `%${q}%`, `%${q}%`); }
  const w = where.length ? `WHERE ${where.join(" AND ")}` : "";
  const total = get<{ n: number }>(`SELECT COUNT(*) AS n FROM orders ${w}`, ...params)!.n;
  const per = 30;
  const pages = Math.max(1, Math.ceil(total / per));
  const page = Math.min(pages, Math.max(1, Number(sp.get("page")) || 1));
  return { orders: all<OrderRow>(`SELECT * FROM orders ${w} ORDER BY id DESC LIMIT ? OFFSET ?`, ...params, per, (page - 1) * per), page, pages, total };
}

export default function Orders({ loaderData: d }: Route.ComponentProps) {
  const [sp] = useSearchParams();
  return (
    <>
      <PageHead title={`Đơn hàng (${d.total})`} />
      <div className="mb-4 flex flex-wrap gap-2">
        <Link to="/admin/orders" className={cn("rounded-full px-3 py-1 text-sm", !sp.get("status") && !sp.get("unpaid") ? "bg-ink text-white" : "bg-white")}>Tất cả</Link>
        {Object.entries(orderStatusLabel).map(([k, v]) => (
          <Link key={k} to={`/admin/orders?status=${k}`} className={cn("rounded-full px-3 py-1 text-sm", sp.get("status") === k ? "bg-ink text-white" : "bg-white")}>{v}</Link>
        ))}
        <Link to="/admin/orders?unpaid=1" className={cn("rounded-full px-3 py-1 text-sm", sp.get("unpaid") ? "bg-ink text-white" : "bg-white")}>Chờ chuyển khoản</Link>
        <Form className="ml-auto"><input name="q" defaultValue={sp.get("q") || ""} placeholder="Mã đơn, SĐT, tên..." className="input !py-1.5" /></Form>
      </div>
      <div className="card overflow-x-auto">
        <table className="admin-table">
          <thead><tr><th>Mã</th><th>Khách</th><th>Sản phẩm</th><th>Tổng</th><th>Thanh toán</th><th>Trạng thái</th><th>Ngày</th></tr></thead>
          <tbody>
            {d.orders.map((o) => {
              const items = JSON.parse(o.items) as { name: string; qty: number }[];
              return (
                <tr key={o.id}>
                  <td><Link to={`/admin/orders/${o.code}`} className="font-semibold text-brand-600">{o.code}</Link></td>
                  <td>{o.name}<div className="text-xs text-black/65">{o.phone} · {o.province}</div></td>
                  <td className="max-w-xs text-xs">{items.map((i) => `${i.qty}× ${i.name}`).join(", ")}</td>
                  <td className="font-semibold">{vnd(o.total)}</td>
                  <td><PaymentBadge order={o} /><div className="mt-0.5 text-[11px] text-black/60">{o.payment === "cod" ? "Thu khi giao" : o.payment === "deposit" ? "Trả cọc" : "Chuyển khoản"}</div></td>
                  <td>{orderStatusLabel[o.status]}</td>
                  <td className="text-xs">{formatDate(o.created_at)}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
        {!d.orders.length && <p className="p-6 text-center text-black/65">Không có đơn nào.</p>}
      </div>
      <Pagination page={d.page} pages={d.pages} />
    </>
  );
}
