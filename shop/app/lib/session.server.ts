import "./env.server.ts";
import { createCookieSessionStorage, redirect } from "react-router";
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { get, run, json } from "./db.server";
import type { CartItem } from "./models.server";

/**
 * Khoá ký cookie phiên. Chưa đặt SESSION_SECRET (hoặc quá ngắn) thì tự tạo một khoá ngẫu nhiên và lưu
 * cạnh cơ sở dữ liệu (data/.session-secret), không bao giờ dùng khoá mặc định ai cũng biết
 * (biết khoá là giả được cookie đăng nhập admin).
 */
function loadSecret() {
  const env = (process.env.SESSION_SECRET || "").trim();
  // bỏ qua giá trị mẫu trong .env.example (ai cũng biết)
  if (env.length >= 16 && !/^(thay-bang|change-?me|dev-secret)/i.test(env)) return env;
  const file = path.join(path.dirname(process.env.DATABASE_PATH || path.resolve("data/shop.db")), ".session-secret");
  try {
    const saved = fs.readFileSync(file, "utf8").trim();
    if (saved.length >= 32) return saved;
  } catch { /* chưa có thì tạo */ }
  const fresh = crypto.randomBytes(32).toString("hex");
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, fresh, { mode: 0o600 });
  if (env) console.warn("[shop] SESSION_SECRET quá ngắn (cần ≥ 16 ký tự) — đang dùng khoá tự tạo trong", file);
  return fresh;
}
const secret = loadSecret();

export const sessionStorage = createCookieSessionStorage({
  cookie: {
    name: "__shop",
    httpOnly: true,
    sameSite: "lax",
    path: "/",
    secure: process.env.NODE_ENV === "production",
    secrets: [secret],
    maxAge: 60 * 60 * 24 * 60,
  },
});

export async function getSession(request: Request) {
  return sessionStorage.getSession(request.headers.get("Cookie"));
}
export const commit = sessionStorage.commitSession;

/* ---------- Cart (lưu trong DB, cookie chỉ giữ id) ---------- */

export async function getCart(request: Request) {
  const session = await getSession(request);
  const id = session.get("cartId") as string | undefined;
  const row = id ? get<{ items: string; voucher: string | null }>("SELECT items, voucher FROM carts WHERE id = ?", id) : undefined;
  return { session, cartId: id, items: json<CartItem[]>(row?.items, []), voucher: row?.voucher ?? null };
}

export function saveCart(session: Awaited<ReturnType<typeof getSession>>, items: CartItem[], voucher: string | null) {
  let id = session.get("cartId") as string | undefined;
  if (!id) {
    id = crypto.randomUUID();
    session.set("cartId", id);
  }
  run(
    `INSERT INTO carts (id, items, voucher, updated_at) VALUES (?, ?, ?, datetime('now'))
     ON CONFLICT(id) DO UPDATE SET items = excluded.items, voucher = excluded.voucher, updated_at = excluded.updated_at`,
    id,
    JSON.stringify(items),
    voucher,
  );
}

/* ---------- Customer accounts (đăng nhập bằng SĐT) ---------- */

export function hashPassword(pw: string) {
  const salt = crypto.randomBytes(16).toString("hex");
  const hash = crypto.scryptSync(pw, salt, 64).toString("hex");
  return `${salt}:${hash}`;
}
export function verifyPassword(pw: string, stored: string) {
  const [salt, hash] = stored.split(":");
  if (!salt || !hash) return false;
  const test = crypto.scryptSync(pw, salt, 64);
  return crypto.timingSafeEqual(test, Buffer.from(hash, "hex"));
}

export type Customer = { id: number; phone: string; name: string; xu: number; created_at: string };

export async function getCustomer(request: Request) {
  const session = await getSession(request);
  const id = session.get("customerId") as number | undefined;
  if (!id) return null;
  return get<Customer>("SELECT id, phone, name, xu, created_at FROM customers WHERE id = ?", id) ?? null;
}

/* ---------- Admin ---------- */

export async function isAdmin(request: Request) {
  const session = await getSession(request);
  return session.get("admin") === true;
}
export async function requireAdmin(request: Request) {
  if (!(await isAdmin(request))) {
    const url = new URL(request.url);
    throw redirect(`/admin/login?next=${encodeURIComponent(url.pathname)}`);
  }
}
/** Mật khẩu admin yếu / còn là giá trị mẫu thì trên server thật không cho đăng nhập. */
export function adminPasswordProblem() {
  const pw = process.env.ADMIN_PASSWORD || "";
  if (!pw) return process.env.NODE_ENV === "production" ? "Chưa đặt ADMIN_PASSWORD trên server." : "";
  if (/^doi-mat-khau|^change-?me|^admin$|^password$|^123/i.test(pw)) return "ADMIN_PASSWORD đang là mật khẩu mẫu, hãy đổi trong file .env.";
  if (pw.length < 8) return "ADMIN_PASSWORD quá ngắn (cần ít nhất 8 ký tự).";
  return "";
}
export function checkAdminPassword(pw: string) {
  if (process.env.NODE_ENV === "production" && adminPasswordProblem()) return false;
  const expected = process.env.ADMIN_PASSWORD || (process.env.NODE_ENV === "production" ? "" : "admin");
  if (!expected) return false;
  const a = Buffer.from(pw);
  const b = Buffer.from(expected);
  return a.length === b.length && crypto.timingSafeEqual(a, b);
}
