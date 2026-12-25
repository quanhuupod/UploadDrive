import { Form, redirect } from "react-router";
import type { Route } from "./+types/login";
import { adminPasswordProblem, checkAdminPassword, commit, getSession } from "~/lib/session.server";
import { clientIp } from "~/lib/ai.server";

export const meta: Route.MetaFunction = () => [{ title: "Đăng nhập quản trị" }, { name: "robots", content: "noindex" }];

// Chống dò mật khẩu: mỗi IP sai 5 lần khoá 15 phút; tổng cộng sai 30 lần / 15 phút thì khoá chung 15 phút
const byIp = new Map<string, { n: number; until: number; first: number }>();
let total = { n: 0, first: 0, until: 0 };
const WINDOW = 15 * 60_000;

export const loader = () => ({ problem: adminPasswordProblem(), prod: process.env.NODE_ENV === "production" });

export async function action({ request }: Route.ActionArgs) {
  const now = Date.now();
  const ip = clientIp(request);
  const mine = byIp.get(ip);
  if ((mine && mine.until > now) || total.until > now) return { error: "Tạm khoá 15 phút do nhập sai nhiều lần" };
  const form = await request.formData();
  if (!checkAdminPassword(String(form.get("password") || ""))) {
    const m = mine && now - mine.first < WINDOW ? mine : { n: 0, until: 0, first: now };
    if (++m.n >= 5) m.until = now + WINDOW;
    byIp.set(ip, m);
    if (now - total.first > WINDOW) total = { n: 0, first: now, until: 0 };
    if (++total.n >= 30) total.until = now + WINDOW;
    if (byIp.size > 5000) byIp.clear();
    await new Promise((r) => setTimeout(r, 400)); // làm chậm dò mật khẩu
    return { error: "Sai mật khẩu" };
  }
  byIp.delete(ip);
  const session = await getSession(request);
  session.set("admin", true);
  session.set("adminAt", Date.now());
  const next = String(new URL(request.url).searchParams.get("next") || "/admin");
  throw redirect(next.startsWith("/admin") ? next : "/admin", { headers: { "Set-Cookie": await commit(session) } });
}

export default function AdminLogin({ actionData, loaderData }: Route.ComponentProps) {
  return (
    <div className="grid min-h-dvh place-items-center bg-white p-4">
      <Form method="post" className="card grid w-full max-w-sm gap-3 p-6">
        <h1 className="text-xl font-bold">Quản trị cửa hàng</h1>
        <input name="password" type="password" placeholder="Mật khẩu quản trị" className="input" autoFocus required />
        <button className="btn-primary">Đăng nhập</button>
        {actionData?.error && <p className="text-sm text-red-600">{actionData.error}</p>}
        {loaderData?.problem && (
          <p className="rounded-xl bg-amber-50 px-3 py-2 text-xs text-amber-800">
            {loaderData.problem} {loaderData.prod ? "Trang quản trị tạm khoá cho tới khi đổi." : "Trên server thật sẽ không đăng nhập được."} Đặt <code>ADMIN_PASSWORD</code> dài, khó đoán rồi khởi động lại web.
          </p>
        )}
        {import.meta.env.DEV && <p className="text-xs text-black/60">Chế độ dev: mật khẩu mặc định là “admin” nếu chưa đặt ADMIN_PASSWORD.</p>}
      </Form>
    </div>
  );
}
