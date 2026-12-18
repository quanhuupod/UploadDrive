import { data } from "react-router";
import type { Route } from "./+types/api.upload";
import { saveImage } from "~/lib/upload.server";
import { isAdmin } from "~/lib/session.server";

// Giới hạn tần suất upload theo IP (trong bộ nhớ)
const hits = new Map<string, number[]>();

export async function action({ request }: Route.ActionArgs) {
  if (request.method !== "POST") throw data(null, { status: 405 });
  const admin = await isAdmin(request);
  const ip = request.headers.get("cf-connecting-ip") || request.headers.get("x-forwarded-for") || "local";
  const now = Date.now();
  const list = (hits.get(ip) || []).filter((t) => now - t < 60_000);
  if (!admin && list.length >= 20) return data({ error: "Tải lên quá nhiều, thử lại sau 1 phút" }, { status: 429 });
  hits.set(ip, [...list, now]);
  const form = await request.formData();
  const file = form.get("file");
  if (!(file instanceof File) || !file.size) return data({ error: "Chưa chọn ảnh" }, { status: 400 });
  try {
    const folder = admin ? String(form.get("folder") || "products") : "customer";
    return { url: await saveImage(file, folder) };
  } catch (e) {
    return data({ error: (e as Error).message }, { status: 400 });
  }
}
