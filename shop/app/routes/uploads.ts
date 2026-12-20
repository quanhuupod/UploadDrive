import { data } from "react-router";
import fs from "node:fs/promises";
import path from "node:path";
import type { Route } from "./+types/uploads";
import { UPLOAD_DIR } from "~/lib/upload.server";

const TYPES: Record<string, string> = { jpg: "image/jpeg", png: "image/png", webp: "image/webp", gif: "image/gif" };

export async function loader({ params }: Route.LoaderArgs) {
  const rel = params["*"] || "";
  // chỉ cho phép đúng dạng <thu-muc>/<hex>.<ext> mà saveImage tạo ra → không thể đọc file khác
  const m = /^([a-z0-9-]+)\/([a-f0-9]{16}|[a-f0-9]{32})\.(jpg|png|webp|gif)$/i.exec(rel);
  if (!m) throw data(null, { status: 404 });
  try {
    const buf = await fs.readFile(path.join(UPLOAD_DIR, m[1], `${m[2]}.${m[3]}`));
    return new Response(buf, {
      headers: { "Content-Type": TYPES[m[3].toLowerCase()], "Cache-Control": "public, max-age=31536000, immutable", "X-Content-Type-Options": "nosniff" },
    });
  } catch {
    throw data(null, { status: 404 });
  }
}
