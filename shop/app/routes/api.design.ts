import { data } from "react-router";
import type { Route } from "./+types/api.design";
import { get, run } from "~/lib/db.server";
import { saveDataUrl, saveImage } from "~/lib/upload.server";
import { allow, tooLarge } from "~/lib/rate-limit.server";
import { clientIp } from "~/lib/ai.server";
import { isAdmin } from "~/lib/session.server";

const MB = 1024 * 1024;
const MAX_ASSETS = 6;

/**
 * Lưu thiết kế từ Studio/Photobooth. public=1 thì hiện trong trang Cộng đồng (sau khi admin duyệt).
 * Studio gửi multipart: mockup (ảnh xem trước), print (file in nền trong suốt), asset (ảnh gốc khách tải lên), layers (JSON).
 * Photobooth cũ gửi image (data URL).
 */
export async function action({ request }: Route.ActionArgs) {
  if (request.method !== "POST") throw data(null, { status: 405 });
  if (tooLarge(request, 160 * MB)) return data({ error: "Thiết kế quá lớn" }, { status: 413 });
  const admin = await isAdmin(request);
  if (!admin && !allow(`design:${clientIp(request)}`, 30, 10 * 60_000)) return data({ error: "Bạn lưu thiết kế quá nhiều lần, đợi vài phút nhé" }, { status: 429 });
  const form = await request.formData();
  const productId = Number(form.get("productId")) || null;
  const name = String(form.get("name") || "").trim().slice(0, 60);
  const share = form.get("public") === "1";
  let layerList: unknown[] = [];
  try {
    const parsed = JSON.parse(String(form.get("layers") || "[]"));
    if (Array.isArray(parsed)) layerList = parsed.slice(0, 50);
  } catch { /* bỏ qua */ }
  const assetFiles = form.getAll("asset").filter((f): f is File => f instanceof File && f.size > 0);
  // ảnh khách đã tải lên qua /api/upload (bản gốc), chỉ nhận đường dẫn trong uploads/customer
  const assetUrls = form.getAll("assetUrl").map(String).filter((u) => /^\/uploads\/customer\/[a-f0-9]+\.(jpg|png|webp|gif)$/.test(u)).slice(0, MAX_ASSETS);
  try {
    const mockup = form.get("mockup");
    const legacy = String(form.get("image") || "");
    const url = mockup instanceof File ? await saveImage(mockup, "designs") : await saveDataUrl(legacy, "designs");

    let printUrl = "";
    let printSize = "";
    const print = form.get("print");
    if (print instanceof File && print.size) {
      printUrl = await saveImage(print, "print", 30 * MB);
      printSize = String(form.get("printSize") || "").replace(/[^0-9x]/g, "").slice(0, 12);
    }
    const assets: string[] = [...assetUrls];
    for (const f of assetFiles.slice(0, MAX_ASSETS)) assets.push(await saveImage(f, "originals", 20 * MB));
    const layersJson = JSON.stringify(layerList);
    const layers = layersJson.length <= 80000 ? layersJson : "[]";
    // ảnh AI khách đã vẽ (chỉ nhận mã có thật trong ai_jobs) — file in tạm dùng ảnh xem thử, admin dựng lại bằng ảnh gốc
    const aiTokens = [...new Set(form.getAll("aiToken").map(String))].filter((t) => /^[a-f0-9]{32}$/.test(t) && get("SELECT 1 FROM ai_jobs WHERE token = ?", t)).slice(0, 6);

    // public = 0 (riêng tư), 2 (chờ duyệt), 1 (đã duyệt)
    run(
      "INSERT INTO designs (product_id, name, image, public, print_image, print_size, assets, layers, ai_tokens) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
      productId, name, url, share ? 2 : 0, printUrl, printSize, JSON.stringify(assets), layers, JSON.stringify(aiTokens),
    );
    return { url };
  } catch (e) {
    return data({ error: (e as Error).message }, { status: 400 });
  }
}
