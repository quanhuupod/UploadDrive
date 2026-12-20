import { data } from "react-router";
import type { Route } from "./+types/api.ai-photo";
import { getBrand, getProduct } from "~/lib/models.server";
import { getCustomer } from "~/lib/session.server";
import { AiError, aiConfig, aiLeft, clientIp, effectiveTemplate, generateArt } from "~/lib/ai.server";
import { aiPreviewUrl, aiPrompt, emptyData, type DesignData } from "~/lib/template";

// Chống bấm dồn: mỗi IP chỉ 1 lượt vẽ cùng lúc
const busy = new Set<string>();

/** Khách bấm "Vẽ bằng AI": vẽ lại ảnh đã tải lên theo kiểu vẽ + tuỳ chọn, trả về ảnh xem thử có watermark. */
export async function action({ request }: Route.ActionArgs) {
  if (request.method !== "POST") throw data(null, { status: 405 });
  const body = (await request.json().catch(() => ({}))) as { productId?: number; layer?: string; src?: string; data?: Partial<DesignData> };
  const product = getProduct(Number(body.productId) || 0);
  const tpl = product?.studio ? effectiveTemplate(product.template) : null;
  const layer = tpl?.layers.find((l) => l.type === "photo" && l.ai && l.id === body.layer);
  if (!product || !tpl || !layer) return data({ error: "Sản phẩm này chưa hỗ trợ vẽ bằng AI." }, { status: 400 });
  const src = String(body.src || "");
  if (!/^\/uploads\/customer\/[a-f0-9]+\.(jpg|jpeg|png|webp)$/i.test(src)) return data({ error: src ? "Ảnh này chưa dùng được, bạn bấm “Đổi ảnh” và tải lại nhé." : "Bạn tải ảnh lên trước nhé." }, { status: 400 });
  const d: DesignData = { ...emptyData(), o: (body.data?.o as Record<string, string>) || {}, st: Number(body.data?.st) || 0 };
  if (!(d.st! >= 0 && d.st! < tpl.styles.length)) d.st = 0;
  const cfg = aiConfig();
  const ip = clientIp(request);
  const customer = await getCustomer(request);
  if (busy.has(ip)) return data({ error: "Ảnh trước đang vẽ, bạn đợi chút nhé." }, { status: 429 });
  busy.add(ip);
  try {
    const { token, cached } = await generateArt({
      productId: product.id, layerId: layer.id, src,
      style: tpl.styles[d.st!]?.name || "Mặc định",
      prompt: aiPrompt(tpl, d, cfg.prompt),
      ip, customerId: customer?.id ?? null,
      watermark: cfg.watermark ?? getBrand().name,
    });
    return { token, art: aiPreviewUrl(token), cached, left: aiLeft(ip, customer?.id ?? null) };
  } catch (e) {
    if (e instanceof AiError) return data({ error: e.message, left: aiLeft(ip, customer?.id ?? null) }, { status: 400 });
    console.error("[AI vẽ ảnh]", e);
    return data({ error: "Chưa vẽ được ảnh, bạn thử lại sau ít phút nhé." }, { status: 500 });
  } finally {
    busy.delete(ip);
  }
}
