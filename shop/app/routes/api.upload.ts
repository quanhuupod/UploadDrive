import { data } from "react-router";
import type { Route } from "./+types/api.upload";
import { saveImage } from "~/lib/upload.server";
import { isAdmin } from "~/lib/session.server";
import { allow, tooLarge } from "~/lib/rate-limit.server";
import { clientIp } from "~/lib/ai.server";

export async function action({ request }: Route.ActionArgs) {
  if (request.method !== "POST") throw data(null, { status: 405 });
  const admin = await isAdmin(request);
  if (tooLarge(request, admin ? 45 * 1024 * 1024 : 9 * 1024 * 1024)) return data({ error: "Ảnh quá lớn" }, { status: 413 });
  const ip = clientIp(request);
  // tối đa 20 ảnh / phút và 120 ảnh / giờ mỗi IP (chống làm đầy ổ đĩa)
  if (!admin && (!allow(`up:m:${ip}`, 20, 60_000) || !allow(`up:h:${ip}`, 120, 3600_000)))
    return data({ error: "Tải lên quá nhiều, thử lại sau ít phút" }, { status: 429 });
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
