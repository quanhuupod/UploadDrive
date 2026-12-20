import { Form } from "react-router";
import type { Route } from "./+types/vouchers";
import { all, run } from "~/lib/db.server";
import type { Voucher } from "~/lib/models.server";
import { requireAdmin } from "~/lib/session.server";
import { DeleteButton, ErrorMsg, PageHead, SaveBar } from "~/components/admin-ui";
import { formatDate, vnd } from "~/lib/format";

export async function loader({ request }: Route.LoaderArgs) {
  await requireAdmin(request);
  return { vouchers: all<Voucher>("SELECT * FROM vouchers ORDER BY code") };
}

export async function action({ request }: Route.ActionArgs) {
  await requireAdmin(request);
  const f = await request.formData();
  const code = String(f.get("code") || f.get("id") || "").trim().toUpperCase().replace(/[^A-Z0-9_-]/g, "");
  if (f.get("intent") === "delete") { run("DELETE FROM vouchers WHERE code = ?", code); return null; }
  if (f.get("intent") === "toggle") { run("UPDATE vouchers SET active = 1 - active WHERE code = ?", code); return null; }
  if (!code) return { error: "Nhập mã" };
  const type = f.get("type") === "fixed" ? "fixed" : "percent";
  const value = Number(f.get("value")) || 0;
  if (!value || (type === "percent" && value > 100)) return { error: "Giá trị giảm không hợp lệ" };
  const exp = String(f.get("expires_at") || "");
  run(
    `INSERT INTO vouchers (code, type, value, min_order, max_discount, uses_left, expires_at, active) VALUES (?,?,?,?,?,?,?,1)
     ON CONFLICT(code) DO UPDATE SET type=excluded.type, value=excluded.value, min_order=excluded.min_order, max_discount=excluded.max_discount, uses_left=excluded.uses_left, expires_at=excluded.expires_at`,
    code, type, value, Number(f.get("min_order")) || 0, Number(f.get("max_discount")) || 0,
    f.get("uses_left") === "" ? -1 : Number(f.get("uses_left")), exp ? new Date(exp + "T23:59:59").toISOString() : null,
  );
  return { ok: true };
}

export default function Vouchers({ loaderData: { vouchers }, actionData }: Route.ComponentProps) {
  return (
    <>
      <PageHead title="Mã giảm giá" />
      <ErrorMsg msg={(actionData as any)?.error} />
      <Form method="post" className="card mb-6 grid gap-3 p-4 sm:grid-cols-4">
        <input name="code" placeholder="Mã (VD: CHAOBAN)" className="input uppercase placeholder:normal-case" required />
        <select name="type" className="input"><option value="percent">Giảm %</option><option value="fixed">Giảm số tiền</option></select>
        <input name="value" type="number" placeholder="Giá trị" className="input" required />
        <input name="min_order" type="number" placeholder="Đơn tối thiểu" className="input" />
        <input name="max_discount" type="number" placeholder="Giảm tối đa (cho %)" className="input" />
        <input name="uses_left" type="number" placeholder="Số lượt (trống = vô hạn)" className="input" />
        <input name="expires_at" type="date" className="input" title="Hết hạn" />
        <SaveBar label="Tạo / cập nhật mã" />
      </Form>
      <div className="card overflow-x-auto">
        <table className="admin-table">
          <thead><tr><th>Mã</th><th>Giảm</th><th>Điều kiện</th><th>Lượt còn</th><th>Hết hạn</th><th>Trạng thái</th><th></th></tr></thead>
          <tbody>
            {vouchers.map((v) => (
              <tr key={v.code}>
                <td className="font-mono font-bold">{v.code}</td>
                <td>{v.type === "percent" ? `${v.value}%` : vnd(v.value)}{v.max_discount ? <div className="text-xs text-black/50">tối đa {vnd(v.max_discount)}</div> : null}</td>
                <td>{v.min_order ? `Đơn từ ${vnd(v.min_order)}` : "—"}</td>
                <td>{v.uses_left < 0 ? "∞" : v.uses_left}</td>
                <td>{v.expires_at ? formatDate(v.expires_at) : "—"}</td>
                <td><Form method="post"><input type="hidden" name="id" value={v.code} /><button name="intent" value="toggle" className={`rounded-full px-2.5 py-0.5 text-xs ${v.active ? "bg-mint-100 text-mint-600" : "bg-black/5"}`}>{v.active ? "Bật" : "Tắt"}</button></Form></td>
                <td><DeleteButton id={v.code} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
