import { Form } from "react-router";
import type { Route } from "./+types/flash-sales";
import { all, run } from "~/lib/db.server";
import { requireAdmin } from "~/lib/session.server";
import { DeleteButton, ErrorMsg, PageHead, SaveBar, toDatetimeLocal } from "~/components/admin-ui";
import { formatDate, vnd } from "~/lib/format";

export async function loader({ request }: Route.LoaderArgs) {
  await requireAdmin(request);
  return {
    sales: all(`SELECT f.*, p.name, p.price FROM flash_sales f JOIN products p ON p.id = f.product_id ORDER BY f.ends_at DESC LIMIT 200`),
    products: all<{ id: number; name: string; price: number }>("SELECT id, name, price FROM products WHERE active = 1 ORDER BY name"),
  };
}

export async function action({ request }: Route.ActionArgs) {
  await requireAdmin(request);
  const f = await request.formData();
  if (f.get("intent") === "delete") { run("DELETE FROM flash_sales WHERE id = ?", Number(f.get("id"))); return null; }
  const ids = f.getAll("product_id").map(Number).filter(Boolean);
  const percent = Number(f.get("percent")) || 0;
  const fixed = Number(f.get("sale_price")) || 0;
  const starts = new Date(String(f.get("starts_at"))).toISOString();
  const ends = new Date(String(f.get("ends_at"))).toISOString();
  if (!ids.length) return { error: "Chọn ít nhất 1 sản phẩm" };
  if (ends <= starts) return { error: "Thời gian kết thúc phải sau thời gian bắt đầu" };
  if (!percent && !fixed) return { error: "Nhập % giảm hoặc giá sale" };
  for (const id of ids) {
    const p = all<{ price: number }>("SELECT price FROM products WHERE id = ?", id)[0];
    if (!p) continue;
    const price = fixed || Math.round((p.price * (100 - percent)) / 100 / 1000) * 1000;
    run("INSERT INTO flash_sales (product_id, sale_price, starts_at, ends_at, limit_qty) VALUES (?,?,?,?,?)", id, price, starts, ends, Number(f.get("limit_qty")) || 0);
  }
  return { ok: true };
}

export default function FlashSales({ loaderData: { sales, products }, actionData }: Route.ComponentProps) {
  const now = new Date();
  const later = new Date(now.getTime() + 24 * 3600e3);
  return (
    <>
      <PageHead title="Flash sale" />
      <ErrorMsg msg={(actionData as any)?.error} />
      <Form method="post" className="card mb-6 grid gap-3 p-4 md:grid-cols-2">
        <label className="md:row-span-3"><span className="label">Sản phẩm (giữ Ctrl/Cmd để chọn nhiều)</span>
          <select name="product_id" multiple className="input h-48">
            {products.map((p) => <option key={p.id} value={p.id}>{p.name} — {vnd(p.price)}</option>)}
          </select>
        </label>
        <div className="grid grid-cols-2 gap-2">
          <label><span className="label">Giảm %</span><input name="percent" type="number" min={1} max={90} placeholder="20" className="input" /></label>
          <label><span className="label">hoặc giá sale cố định</span><input name="sale_price" type="number" className="input" /></label>
        </div>
        <div className="grid grid-cols-2 gap-2">
          <label><span className="label">Bắt đầu</span><input name="starts_at" type="datetime-local" defaultValue={toDatetimeLocal(now.toISOString())} className="input" /></label>
          <label><span className="label">Kết thúc</span><input name="ends_at" type="datetime-local" defaultValue={toDatetimeLocal(later.toISOString())} className="input" /></label>
        </div>
        <div className="flex items-end gap-2">
          <label className="flex-1"><span className="label">Giới hạn số lượng (0 = không giới hạn)</span><input name="limit_qty" type="number" defaultValue={0} className="input" /></label>
          <SaveBar label="Tạo flash sale" />
        </div>
      </Form>
      <div className="card overflow-x-auto">
        <table className="admin-table">
          <thead><tr><th>Sản phẩm</th><th>Giá sale</th><th>Thời gian</th><th>Đã bán</th><th>Trạng thái</th><th></th></tr></thead>
          <tbody>
            {sales.map((s: any) => {
              const st = new Date(s.starts_at) > now ? "Sắp diễn ra" : new Date(s.ends_at) < now ? "Đã kết thúc" : "Đang chạy";
              return (
                <tr key={s.id}>
                  <td>{s.name}</td>
                  <td><b>{vnd(s.sale_price)}</b> <span className="text-xs text-black/40 line-through">{vnd(s.price)}</span></td>
                  <td className="text-xs">{formatDate(s.starts_at)} {new Date(s.starts_at).toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit" })} → {formatDate(s.ends_at)} {new Date(s.ends_at).toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit" })}</td>
                  <td>{s.sold}{s.limit_qty ? `/${s.limit_qty}` : ""}</td>
                  <td>{st}</td>
                  <td><DeleteButton id={s.id} /></td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </>
  );
}
