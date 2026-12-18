import { data } from "react-router";
import type { Route } from "./+types/api.design";
import { run } from "~/lib/db.server";
import { saveDataUrl } from "~/lib/upload.server";

// Lưu ảnh thiết kế từ Studio/Photobooth. public=1 thì hiện trong trang Cộng đồng (sau khi admin duyệt).
export async function action({ request }: Route.ActionArgs) {
  const form = await request.formData();
  const image = String(form.get("image") || "");
  const productId = Number(form.get("productId")) || null;
  const name = String(form.get("name") || "").trim().slice(0, 60);
  const share = form.get("public") === "1";
  try {
    const url = await saveDataUrl(image, "designs");
    // public = 0 (riêng tư), 2 (chờ duyệt), 1 (đã duyệt)
    run("INSERT INTO designs (product_id, name, image, public) VALUES (?, ?, ?, ?)", productId, name, url, share ? 2 : 0);
    return { url };
  } catch (e) {
    return data({ error: (e as Error).message }, { status: 400 });
  }
}
