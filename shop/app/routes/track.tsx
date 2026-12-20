import { data, Form, redirect } from "react-router";
import { PackageSearch } from "lucide-react";
import type { Route } from "./+types/track";
import { all } from "~/lib/db.server";
import { commit, getSession } from "~/lib/session.server";
import { Breadcrumb } from "~/components/breadcrumb";

export const meta: Route.MetaFunction = () => [{ title: "Tra cứu đơn hàng" }];

export async function action({ request }: Route.ActionArgs) {
  const form = await request.formData();
  const code = String(form.get("code") || "").trim().toUpperCase();
  const phone = String(form.get("phone") || "").replace(/[\s.-]/g, "");
  if (!phone || !code) return { error: "Vui lòng nhập mã đơn và số điện thoại đặt hàng" };
  // Cần cả mã đơn + SĐT để người khác không dò được đơn chỉ bằng số điện thoại
  const rows = all<{ code: string }>("SELECT code FROM orders WHERE code = ? AND phone = ?", code, phone);
  if (!rows.length) return { error: "Không tìm thấy đơn hàng khớp thông tin" };
  const session = await getSession(request);
  const known = (session.get("orders") as string[] | undefined) || [];
  session.set("orders", [...new Set([...rows.map((r) => r.code), ...known])].slice(0, 30));
  const headers = { "Set-Cookie": await commit(session) };
  if (rows.length === 1) throw redirect(`/order/${rows[0].code}`, { headers });
  return data({ codes: rows.map((r) => r.code) }, { headers });
}

export default function Track({ actionData }: Route.ComponentProps) {
  const a = actionData as { error?: string; codes?: string[] } | undefined;
  return (
    <div className="container-x max-w-lg">
      <Breadcrumb items={[{ label: "Tra cứu đơn hàng" }]} />
      <div className="card p-6">
        <PackageSearch className="size-10 text-brand-500" />
        <h1 className="mt-2 text-2xl font-bold">Tra cứu đơn hàng</h1>
        <p className="text-sm text-black/75">Nhập mã đơn và số điện thoại đã dùng khi đặt hàng. Đã có tài khoản? Xem mọi đơn trong trang Tài khoản.</p>
        <Form method="post" className="mt-4 grid gap-3">
          <input name="phone" placeholder="Số điện thoại *" className="input" inputMode="tel" required />
          <input name="code" placeholder="Mã đơn (VD: MQABC1234) *" className="input uppercase" required />
          <button className="btn-primary">Tra cứu</button>
        </Form>
        {a?.error && <p className="mt-3 text-sm text-red-600">{a.error}</p>}
        {a?.codes && (
          <div className="mt-4 grid gap-2">
            {a.codes.map((c) => <a key={c} href={`/order/${c}`} className="rounded-xl bg-brand-50 px-4 py-2 font-semibold text-brand-600">{c}</a>)}
          </div>
        )}
      </div>
    </div>
  );
}
