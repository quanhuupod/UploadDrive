import { Form, redirect } from "react-router";
import type { Route } from "./+types/login";
import { checkAdminPassword, commit, getSession } from "~/lib/session.server";

export const meta: Route.MetaFunction = () => [{ title: "Đăng nhập quản trị" }, { name: "robots", content: "noindex" }];

let fails = 0;
let lockedUntil = 0;

export async function action({ request }: Route.ActionArgs) {
  if (Date.now() < lockedUntil) return { error: "Tạm khoá 5 phút do nhập sai nhiều lần" };
  const form = await request.formData();
  if (!checkAdminPassword(String(form.get("password") || ""))) {
    if (++fails >= 5) { lockedUntil = Date.now() + 5 * 60_000; fails = 0; }
    return { error: "Sai mật khẩu" };
  }
  fails = 0;
  const session = await getSession(request);
  session.set("admin", true);
  const next = String(new URL(request.url).searchParams.get("next") || "/admin");
  throw redirect(next.startsWith("/admin") ? next : "/admin", { headers: { "Set-Cookie": await commit(session) } });
}

export default function AdminLogin({ actionData }: Route.ComponentProps) {
  return (
    <div className="grid min-h-dvh place-items-center bg-cream p-4">
      <Form method="post" className="card grid w-full max-w-sm gap-3 p-6">
        <h1 className="text-xl font-bold">Quản trị cửa hàng</h1>
        <input name="password" type="password" placeholder="Mật khẩu quản trị" className="input" autoFocus required />
        <button className="btn-primary">Đăng nhập</button>
        {actionData?.error && <p className="text-sm text-red-600">{actionData.error}</p>}
        {import.meta.env.DEV && <p className="text-xs text-black/40">Chế độ dev: mật khẩu mặc định là “admin” nếu chưa đặt ADMIN_PASSWORD.</p>}
      </Form>
    </div>
  );
}
