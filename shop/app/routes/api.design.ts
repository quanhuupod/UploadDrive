import { data } from "react-router";
import type { Route } from "./+types/api.design";
import { get, run } from "~/lib/db.server";
import { parseStudioTools } from "~/lib/shared";
import { saveDataUrl, saveImage } from "~/lib/upload.server";

const MB = 1024 * 1024;
const MAX_ASSETS = 6;

/**
 * Lưu thiết kế từ Studio/Photobooth. public=1 thì hiện trong trang Cộng đồng (sau khi admin duyệt).
 * Studio gửi multipart: mockup (ảnh xem trước), print (file in nền trong suốt), asset (ảnh gốc khách tải lên), layers (JSON).
 * Photobooth cũ gửi image (data URL).
 */
export async function action({ request }: Route.ActionArgs) {
  const form = await request.formData();
  const productId = Number(form.get("productId")) || null;
  const name = String(form.get("name") || "").trim().slice(0, 60);
  const share = form.get("public") === "1";
  // Kiểm tra theo công cụ admin bật cho sản phẩm (chặn gửi thẳng API vượt giới hạn)
  let layerList: { type?: string }[] = [];
  try {
    const parsed = JSON.parse(String(form.get("layers") || "[]"));
    if (Array.isArray(parsed)) layerList = parsed.slice(0, 50);
  } catch { /* bỏ qua */ }
  const assetFiles = form.getAll("asset").filter((f): f is File => f instanceof File && f.size > 0);
  if (productId) {
    const row = get<{ studio: number; studio_tools: string }>("SELECT studio, studio_tools FROM products WHERE id = ?", productId);
    if (row) {
      const t = parseStudioTools(row.studio_tools);
      const count = (k: string) => layerList.filter((l) => l?.type === k).length;
      const bad =
        !row.studio ? "Sản phẩm này không cho tự thiết kế" :
        layerList.length > t.maxLayers ? `Tối đa ${t.maxLayers} lớp` :
        (!t.text && count("text")) ? "Sản phẩm này không cho thêm chữ" :
        (!t.sticker && count("emoji")) ? "Sản phẩm này không cho thêm sticker" :
        (!t.image && (count("image") || assetFiles.length)) ? "Sản phẩm này không cho thêm ảnh" :
        (count("image") > t.maxImages || assetFiles.length > t.maxImages) ? `Tối đa ${t.maxImages} ảnh` : "";
      if (bad) return data({ error: bad }, { status: 400 });
    }
  }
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
    const assets: string[] = [];
    for (const f of assetFiles.slice(0, MAX_ASSETS)) assets.push(await saveImage(f, "originals", 20 * MB));
    const layers = JSON.stringify(layerList).slice(0, 20000);

    // public = 0 (riêng tư), 2 (chờ duyệt), 1 (đã duyệt)
    run(
      "INSERT INTO designs (product_id, name, image, public, print_image, print_size, assets, layers) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
      productId, name, url, share ? 2 : 0, printUrl, printSize, JSON.stringify(assets), layers,
    );
    return { url };
  } catch (e) {
    return data({ error: (e as Error).message }, { status: 400 });
  }
}
