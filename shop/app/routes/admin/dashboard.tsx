import { Link } from "react-router";
import type { Route } from "./+types/dashboard";
import { all, get } from "~/lib/db.server";
import type { OrderRow } from "~/lib/models.server";
import { orderStatusLabel } from "~/lib/shared";
import { requireAdmin } from "~/lib/session.server";
import { formatDate, vnd } from "~/lib/format";
import { PageHead } from "~/components/admin-ui";

export async function loader({ request }: Route.LoaderArgs) {
  await requireAdmin(request);
  const rev = (days: number) =>
    get<{ n: number; s: number }>(
      `SELECT COUNT(*) AS n, COALESCE(SUM(total), 0) AS s FROM orders WHERE status != 'cancelled' AND created_at >= datetime('now', ?)`,
      `-${days} days`,
    )!;
  const daily = all<{ d: string; s: number; n: number }>(
    `SELECT date(created_at) AS d, SUM(total) AS s, COUNT(*) AS n FROM orders WHERE status != 'cancelled' AND created_at >= datetime('now', '-14 days') GROUP BY d ORDER BY d`,
  );
  return {
    today: rev(1), week: rev(7), month: rev(30),
    byStatus: all<{ status: OrderRow["status"]; n: number }>("SELECT status, COUNT(*) AS n FROM orders GROUP BY status"),
    unpaidBank: get<{ n: number }>("SELECT COUNT(*) AS n FROM orders WHERE payment IN ('bank', 'deposit') AND payment_status = 'pending' AND status != 'cancelled'")!.n,
    top: all<{ name: string; slug: string; sold: number }>("SELECT name, slug, sold FROM products ORDER BY sold DESC LIMIT 8"),
    recent: all<OrderRow>("SELECT * FROM orders ORDER BY id DESC LIMIT 10"),
    daily,
    counts: get<{ p: number; c: number }>("SELECT (SELECT COUNT(*) FROM products) AS p, (SELECT COUNT(*) FROM customers) AS c")!,
  };
}

export default function Dashboard({ loaderData: d }: Route.ComponentProps) {
  const max = Math.max(1, ...d.daily.map((x) => x.s));
  return (
    <>
      <PageHead title="Tổng quan" />
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { l: "Hôm nay", v: d.today }, { l: "7 ngày", v: d.week }, { l: "30 ngày", v: d.month },
        ].map(({ l, v }) => (
          <div key={l} className="card p-4">
            <div className="text-sm text-black/50">Doanh thu {l}</div>
            <div className="mt-1 text-2xl font-bold">{vnd(v.s)}</div>
            <div className="text-xs text-black/50">{v.n} đơn</div>
          </div>
        ))}
        <div className="card p-4">
          <div className="text-sm text-black/50">Kho dữ liệu</div>
          <div className="mt-1 text-2xl font-bold">{d.counts.p} SP</div>
          <div className="text-xs text-black/50">{d.counts.c} khách có tài khoản · {d.unpaidBank} đơn CK chưa nhận tiền</div>
        </div>
      </div>
      <div className="mt-4 grid gap-4 lg:grid-cols-[2fr_1fr]">
        <div className="card p-4">
          <h2 className="mb-3 font-semibold">Doanh thu 14 ngày</h2>
          {!d.daily.length && <p className="text-sm text-black/50">Chưa có đơn.</p>}
          <div className="flex h-40 items-end gap-1.5">
            {d.daily.map((x) => (
              <div key={x.d} className="group flex flex-1 flex-col items-center gap-1" title={`${x.d}: ${vnd(x.s)} (${x.n} đơn)`}>
                <div className="w-full rounded-t-md bg-brand-400 group-hover:bg-brand-600" style={{ height: `${(x.s / max) * 100}%`, minHeight: 2 }} />
                <span className="text-[10px] text-black/40">{x.d.slice(8)}</span>
              </div>
            ))}
          </div>
        </div>
        <div className="card p-4">
          <h2 className="mb-3 font-semibold">Trạng thái đơn</h2>
          <ul className="grid gap-1.5 text-sm">
            {d.byStatus.map((s) => (
              <li key={s.status} className="flex justify-between"><Link to={`/admin/orders?status=${s.status}`} className="hover:text-brand-600">{orderStatusLabel[s.status]}</Link><b>{s.n}</b></li>
            ))}
            {!d.byStatus.length && <li className="text-black/40">Chưa có đơn.</li>}
          </ul>
        </div>
      </div>
      <div className="mt-4 grid gap-4 lg:grid-cols-[2fr_1fr]">
        <div className="card overflow-x-auto p-4">
          <h2 className="mb-3 font-semibold">Đơn mới nhất</h2>
          <table className="admin-table">
            <thead><tr><th>Mã</th><th>Khách</th><th>Tổng</th><th>Trạng thái</th><th>Ngày</th></tr></thead>
            <tbody>
              {d.recent.map((o) => (
                <tr key={o.id}>
                  <td><Link to={`/admin/orders/${o.code}`} className="font-semibold text-brand-600">{o.code}</Link></td>
                  <td>{o.name}<div className="text-xs text-black/50">{o.phone}</div></td>
                  <td>{vnd(o.total)}</td>
                  <td>{orderStatusLabel[o.status]}{o.payment !== "cod" && <div className="text-xs">{o.payment_status === "paid" ? "✅ Đã CK" : o.payment_status === "partial" ? "🟡 Đã cọc" : "⏳ Chờ CK"}</div>}</td>
                  <td>{formatDate(o.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="card p-4">
          <h2 className="mb-3 font-semibold">Bán chạy</h2>
          <ol className="grid gap-1.5 text-sm">
            {d.top.map((p, i) => <li key={p.slug} className="flex gap-2"><span className="text-black/40">{i + 1}.</span><a href={`/p/${p.slug}`} className="line-clamp-1 flex-1">{p.name}</a><b>{p.sold}</b></li>)}
          </ol>
        </div>
      </div>
    </>
  );
}
