import "./env.server.ts";
import { createCookieSessionStorage, redirect } from "react-router";
import crypto from "node:crypto";
import { get, run, json } from "./db.server";
import type { CartItem } from "./models.server";

const secret = process.env.SESSION_SECRET || "dev-secret-change-me";
if (process.env.NODE_ENV === "production" && !process.env.SESSION_SECRET) {
  console.warn("[shop] SESSION_SECRET chưa được đặt — hãy đặt trong biến môi trường!");
}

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
export function checkAdminPassword(pw: string) {
  const expected = process.env.ADMIN_PASSWORD || (process.env.NODE_ENV === "production" ? "" : "admin");
  if (!expected) return false;
  const a = Buffer.from(pw);
  const b = Buffer.from(expected);
  return a.length === b.length && crypto.timingSafeEqual(a, b);
}
