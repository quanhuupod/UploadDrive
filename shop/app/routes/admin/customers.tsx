import { Form, useSearchParams } from "react-router";
import type { Route } from "./+types/customers";
import { all, get, run, tx } from "~/lib/db.server";
import { requireAdmin } from "~/lib/session.server";
import { PageHead } from "~/components/admin-ui";
import { formatDate, vnd } from "~/lib/format";

export async function loader({ request }: Route.LoaderArgs) {
  await requireAdmin(request);
  const q = new URL(request.url).searchParams.get("q")?.trim();
  return {
    customers: all(
      `SELECT c.id, c.phone, c.name, c.xu, c.created_at,
        (SELECT COUNT(*) FROM orders o WHERE o.customer_id = c.id) AS orders,
        (SELECT COALESCE(SUM(total),0) FROM orders o WHERE o.customer_id = c.id AND o.status != 'cancelled') AS spent
       FROM customers c ${q ? "WHERE c.phone LIKE ? OR c.name LIKE ?" : ""} ORDER BY c.id DESC LIMIT 200`,
      ...(q ? [`%${q}%`, `%${q}%`] : []),
    ),
  };
}

export async function action({ request }: Route.ActionArgs) {
  await requireAdmin(request);
  const f = await request.formData();
  const id = Number(f.get("id"));
  const delta = Math.round(Number(f.get("delta")) || 0);
  if (!delta || !get("SELECT 1 FROM customers WHERE id = ?", id)) return null;
  tx(() => {
    run("UPDATE customers SET xu = MAX(0, xu + ?) WHERE id = ?", delta, id);
    run("INSERT INTO xu_log (customer_id, delta, reason) VALUES (?,?,?)", id, delta, String(f.get("reason") || "Điều chỉnh bởi shop").slice(0, 120));
  });
  return null;
}

export default function Customers({ loaderData: { customers } }: Route.ComponentProps) {
  const [sp] = useSearchParams();
  return (
    <>
      <PageHead title="Khách hàng & xu">
        <Form><input name="q" defaultValue={sp.get("q") || ""} placeholder="SĐT hoặc tên" className="input !py-1.5" /></Form>
      </PageHead>
      <div className="card overflow-x-auto">
        <table className="admin-table">
          <thead><tr><th>Khách</th><th>Đơn</th><th>Đã chi</th><th>Xu</th><th>Tham gia</th><th>Cộng / trừ xu</th></tr></thead>
          <tbody>
            {customers.map((c: any) => (
              <tr key={c.id}>
                <td>{c.name || "—"}<div className="text-xs text-black/65">{c.phone}</div></td>
                <td>{c.orders}</td>
                <td>{vnd(c.spent)}</td>
                <td className="font-bold">{c.xu}</td>
                <td>{formatDate(c.created_at)}</td>
                <td>
                  <Form method="post" className="flex gap-1">
                    <input type="hidden" name="id" value={c.id} />
                    <input name="delta" type="number" placeholder="±xu" className="input !w-20 !py-1" />
                    <input name="reason" placeholder="Lý do" className="input !w-32 !py-1" />
                    <button className="btn-dark !px-3 !py-1 text-xs">OK</button>
                  </Form>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
