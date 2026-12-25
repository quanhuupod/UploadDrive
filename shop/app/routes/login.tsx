import { Form, Link, redirect } from "react-router";
import { useState } from "react";
import type { Route } from "./+types/login";
import { get, run } from "~/lib/db.server";
import { commit, getCustomer, getSession, hashPassword, verifyPassword } from "~/lib/session.server";
import { clientIp } from "~/lib/ai.server";

export const meta: Route.MetaFunction = () => [{ title: "Đăng nhập" }, { name: "robots", content: "noindex" }];

const safeNext = (n: string | null) => (n && /^\/(?![/\\])/.test(n) && !/[\\\s]/.test(n) ? n : "/account");

export async function loader({ request }: Route.LoaderArgs) {
  if (await getCustomer(request)) throw redirect(safeNext(new URL(request.url).searchParams.get("next")));
  return null;
}

// Giới hạn đăng nhập sai đơn giản theo SĐT (trong bộ nhớ)
const fails = new Map<string, { n: number; until: number }>();
const ipHits = new Map<string, number[]>();

export async function action({ request }: Route.ActionArgs) {
  const form = await request.formData();
  const mode = form.get("mode");
  const phone = String(form.get("phone") || "").replace(/[\s.-]/g, "");
  const password = String(form.get("password") || "");
  const name = String(form.get("name") || "").trim().slice(0, 80);
  const next = safeNext(String(form.get("next") || ""));
  if (!/^0\d{9}$/.test(phone)) return { error: "Số điện thoại không hợp lệ" };
  if (password.length < 6) return { error: "Mật khẩu tối thiểu 6 ký tự" };
  const f = fails.get(phone);
  if (f && f.until > Date.now()) return { error: "Bạn nhập sai quá nhiều lần, thử lại sau 10 phút" };
  // giới hạn theo IP: tối đa 20 lần thử / 10 phút (chống dò nhiều SĐT, tạo tài khoản hàng loạt)
  const ip = clientIp(request);
  const now = Date.now();
  const hits = (ipHits.get(ip) || []).filter((t) => now - t < 10 * 60_000);
  if (hits.length >= 20) return { error: "Bạn thử quá nhiều lần, đợi 10 phút nhé" };
  ipHits.set(ip, [...hits, now]);
  if (ipHits.size > 5000) ipHits.clear();

  let id: number;
  if (mode === "register") {
    if (get("SELECT 1 FROM customers WHERE phone = ?", phone)) return { error: "Số điện thoại đã có tài khoản, hãy đăng nhập" };
    id = Number(run("INSERT INTO customers (phone, name, password_hash) VALUES (?, ?, ?)", phone, name, hashPassword(password)).lastInsertRowid);
    // Không tự gắn các đơn cũ cùng SĐT: chưa xác minh SĐT (OTP) thì ai cũng đăng ký bằng SĐT người khác để xem đơn của họ được.
    // Khách xem đơn cũ qua trang Tra cứu đơn (cần mã đơn + SĐT).
  } else {
    const c = get<{ id: number; password_hash: string }>("SELECT id, password_hash FROM customers WHERE phone = ?", phone);
    if (!c || !verifyPassword(password, c.password_hash)) {
      const cur = fails.get(phone) || { n: 0, until: 0 };
      cur.n += 1;
      if (cur.n >= 5) { cur.until = Date.now() + 10 * 60_000; cur.n = 0; }
      fails.set(phone, cur);
      return { error: "Sai số điện thoại hoặc mật khẩu" };
    }
    fails.delete(phone);
    id = c.id;
  }
  const session = await getSession(request);
  session.set("customerId", id);
  throw redirect(next, { headers: { "Set-Cookie": await commit(session) } });
}

export default function Login({ actionData }: Route.ComponentProps) {
  const [mode, setMode] = useState<"login" | "register">("login");
  const next = typeof window !== "undefined" ? new URLSearchParams(window.location.search).get("next") || "" : "";
  return (
    <div className="container-x max-w-md py-10">
      <div className="card p-6">
        <div className="mb-5 grid grid-cols-2 rounded-full bg-black/5 p-1 text-sm font-semibold">
          {(["login", "register"] as const).map((m) => (
            <button key={m} onClick={() => setMode(m)} className={`rounded-full py-2 ${mode === m ? "bg-white shadow" : "text-black/65"}`}>
              {m === "login" ? "Đăng nhập" : "Đăng ký"}
            </button>
          ))}
        </div>
        <Form method="post" className="grid gap-3">
          <input type="hidden" name="mode" value={mode} />
          <input type="hidden" name="next" value={next} />
          {mode === "register" && <input name="name" placeholder="Họ tên" className="input" autoComplete="name" />}
          <input name="phone" placeholder="Số điện thoại" className="input" inputMode="tel" autoComplete="tel" required />
          <input name="password" type="password" placeholder="Mật khẩu (tối thiểu 6 ký tự)" className="input" autoComplete={mode === "login" ? "current-password" : "new-password"} required />
          <button className="btn-primary !py-3">{mode === "login" ? "Đăng nhập" : "Tạo tài khoản"}</button>
          {actionData?.error && <p className="text-sm text-red-600">{actionData.error}</p>}
        </Form>
        <p className="mt-4 text-center text-xs text-black/65">Thành viên được hoàn xu cho mỗi đơn hoàn thành và dùng xu để giảm giá đơn sau. <Link to="/faq" className="underline">Tìm hiểu</Link></p>
      </div>
    </div>
  );
}
