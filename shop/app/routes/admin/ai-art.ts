import { data } from "react-router";
import type { Route } from "./+types/ai-art";
import { requireAdmin } from "~/lib/session.server";
import { privateArt } from "~/lib/ai.server";

const TYPES: Record<string, string> = { jpg: "image/jpeg", png: "image/png", webp: "image/webp" };

/** Ảnh AI gốc (không watermark) — chỉ admin tải được, dùng để in. */
export async function loader({ request, params }: Route.LoaderArgs) {
  await requireAdmin(request);
  const art = await privateArt(params.token || "");
  if (!art) throw data(null, { status: 404 });
  const dl = new URL(request.url).searchParams.has("download");
  return new Response(new Uint8Array(art.buf), {
    headers: {
      "Content-Type": TYPES[art.ext] || "application/octet-stream",
      "Cache-Control": "private, max-age=3600",
      "X-Content-Type-Options": "nosniff",
      ...(dl ? { "Content-Disposition": `attachment; filename="anh-ai-${params.token!.slice(0, 8)}.${art.ext}"` } : {}),
    },
  });
}
