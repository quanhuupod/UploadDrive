// Mẫu in nhiều lớp (theo logic AI Photo Preview): khung in có kích thước thật (mm), các lớp xếp chồng
// đặt theo % khung in. Khách chỉ điền nội dung vào các ô admin đặt sẵn; ảnh khách bị cắt khít trong ô.
// File này dùng chung cho server và trình duyệt (không import gì của server).

export type TplShape = "rect" | "rounded" | "circle";
type Base = {
  id: string;
  name: string;
  /** vị trí, % theo khung in (kể cả lề tràn) */
  x: number; y: number; w: number; h: number;
  /** chỉ hiện khi khách chọn một trong các giá trị của tuỳ chọn o */
  show?: { o: string; v: string[] };
};
/** Ảnh cố định của mẫu: nền, khung viền, hoạ tiết… */
export type TplImage = Base & { type: "image"; url: string };
/** Ô ảnh khách tải lên: ảnh bị cắt theo hình ô, khách chỉ chỉnh phóng to/dời/xoay trong ô */
export type TplPhoto = Base & {
  type: "photo"; label: string; req: boolean; shape: TplShape; fit: "cover" | "contain";
  /** true = khách bấm "Vẽ bằng AI": AI vẽ lại ảnh theo kiểu vẽ đã chọn, ảnh vẽ xong được đặt vào ô */
  ai: boolean;
};
/** Ô chữ: khách chỉ nhập nội dung (và chọn font nếu mẫu cho phép); chữ tự co cho vừa ô */
export type TplText = Base & {
  type: "text"; label: string; def: string; max: number; req: boolean;
  font: string; color: string; stroke: string; sw: number; size: number;
  align: "left" | "center" | "right"; curve: number; pick: boolean; fonts: string[];
};
/** Ô sticker: khách chọn 1 sticker trong danh sách, sticker nằm giữa ô và vừa ô */
export type TplSticker = Base & { type: "sticker"; label: string; req: boolean; stickers: string[] };
export type TplLayer = TplImage | TplPhoto | TplText | TplSticker;
export type TplOption = { id: string; label: string; ui: "select" | "buttons"; values: { v: string; label: string; prompt?: string }[] };
/** Kiểu vẽ AI cho khách chọn (VD Chibi, Sơn dầu); trống = prompt mặc định của shop */
export type TplStyle = { name: string; prompt: string };
export type Template = {
  size: { w: number; h: number; bleed: number };
  shape: TplShape;
  /** màu nền, "" = trong suốt */
  bg: string;
  options: TplOption[];
  styles: TplStyle[];
  layers: TplLayer[];
};
/** Chỉnh ảnh trong ô: z = phóng (1 = phủ kín ô), x/y = dời theo bề rộng/cao ô, r = góc xoay (độ) */
export type PhotoT = { z: number; x: number; y: number; r: number };
/** Những gì khách đã điền */
export type DesignData = {
  t: Record<string, string>; // chữ
  f: Record<string, string>; // font khách chọn
  o: Record<string, string>; // tuỳ chọn
  u: Record<string, string>; // ảnh (URL đã tải lên)
  s: Record<string, string>; // sticker
  ut: Record<string, PhotoT>; // chỉnh ảnh
  a?: Record<string, string>; // ô ảnh AI: mã ảnh AI đã vẽ
  st?: number; // kiểu vẽ AI đang chọn
};
export const emptyData = (): DesignData => ({ t: {}, f: {}, o: {}, u: {}, s: {}, ut: {}, a: {}, st: 0 });
export const isToken = (v: unknown): v is string => typeof v === "string" && /^[a-f0-9]{32}$/.test(v);
/** Ảnh xem thử (có watermark) của ảnh AI — ai cũng xem được; ảnh gốc giữ riêng ở server. */
export const aiPreviewUrl = (token: string) => `/uploads/ai-preview/${token}.jpg`;
/** Ảnh đặt vào ô: ô AI dùng ảnh AI đã vẽ (art(token)), ô thường dùng ảnh khách tải lên. */
export function photoSrc(l: TplPhoto, d: DesignData, art: (token: string) => string = aiPreviewUrl) {
  if (!l.ai) return d.u[l.id] || "";
  const t = d.a?.[l.id];
  return d.u[l.id] && isToken(t) ? art(t) : "";
}
export const aiKey = (id: string) => `${id}_ai`;
export const STYLE_KEY = "_style";
export const T0 = (): PhotoT => ({ z: 1, x: 0, y: 0, r: 0 });

/* ---------------- Font (đều có đủ dấu tiếng Việt, tải từ Google Fonts) ---------------- */
export const FONTS: { family: string; name: string; weight: number; q: string }[] = [
  { family: "Be Vietnam Pro", name: "Be Vietnam Pro (đậm)", weight: 700, q: "Be+Vietnam+Pro:wght@700" },
  { family: "Baloo 2", name: "Baloo 2 (tròn, dễ thương)", weight: 700, q: "Baloo+2:wght@700" },
  { family: "Pacifico", name: "Pacifico (viết tay)", weight: 400, q: "Pacifico" },
  { family: "Dancing Script", name: "Dancing Script (bay bướm)", weight: 700, q: "Dancing+Script:wght@700" },
  { family: "Lobster", name: "Lobster (cổ điển)", weight: 400, q: "Lobster" },
  { family: "Charm", name: "Charm (thư pháp nhẹ)", weight: 700, q: "Charm:wght@700" },
  { family: "Patrick Hand", name: "Patrick Hand (bút dạ)", weight: 400, q: "Patrick+Hand" },
  { family: "Bungee", name: "Bungee (khối, nổi bật)", weight: 400, q: "Bungee" },
  { family: "Alex Brush", name: "Alex Brush (thư pháp)", weight: 400, q: "Alex+Brush" },
  { family: "Pattaya", name: "Pattaya (viết tay đậm)", weight: 400, q: "Pattaya" },
  { family: "Sriracha", name: "Sriracha (bút lông)", weight: 400, q: "Sriracha" },
  { family: "Itim", name: "Itim (viết tay tròn)", weight: 400, q: "Itim" },
  { family: "Mali", name: "Mali (đậm, ngộ nghĩnh)", weight: 700, q: "Mali:wght@700" },
  { family: "Prata", name: "Prata (có chân, sang trọng)", weight: 400, q: "Prata" },
  { family: "Comfortaa", name: "Comfortaa (tròn, hiện đại)", weight: 700, q: "Comfortaa:wght@700" },
  { family: "Nunito", name: "Nunito (đậm, dễ đọc)", weight: 800, q: "Nunito:wght@800" },
];
export const fontInfo = (family: string) => FONTS.find((f) => f.family === family) || FONTS[0];
export const fontShort = (family: string) => fontInfo(family).name.replace(/\s*\(.*\)\s*$/, "");
export const fontsHref = (families: string[]) => {
  const q = [...new Set(families)].map((f) => fontInfo(f).q);
  return q.length ? `https://fonts.googleapis.com/css2?${q.map((x) => `family=${x}`).join("&")}&display=swap` : "";
};
export const DEFAULT_STICKER_SET = ["💖", "🎂", "🌸", "⭐", "🎁", "🐱", "🐶", "🌈", "🎄", "🧧", "🎓", "☕", "🍀", "🦋", "👑", "😘"];

/* ---------------- Làm sạch ---------------- */
const SHAPES: TplShape[] = ["rect", "rounded", "circle"];
const num = (v: unknown, d: number, min: number, max: number, dp = 3) => {
  const n = typeof v === "number" ? v : parseFloat(String(v ?? ""));
  const k = 10 ** dp;
  return Math.round(Math.min(max, Math.max(min, Number.isFinite(n) ? n : d)) * k) / k;
};
const hex = (v: unknown, d: string) => (/^#[0-9a-f]{6}$/i.test(String(v ?? "")) ? String(v).toUpperCase() : d);
const sid = (v: unknown, d: string) => String(v ?? "").replace(/[^a-zA-Z0-9_-]/g, "").slice(0, 24) || d;
const str = (v: unknown, max: number) => String(v ?? "").replace(/[\u0000-\u001f<>]/g, " ").trim().slice(0, max);

export function sanitizeTemplate(raw: unknown): Template | null {
  let t: any = raw;
  if (typeof raw === "string") { try { t = raw ? JSON.parse(raw) : null; } catch { t = null; } }
  if (!t || typeof t !== "object") return null;
  const out: Template = {
    size: { w: num(t.size?.w, 80, 10, 1000, 2), h: num(t.size?.h, 80, 10, 1000, 2), bleed: num(t.size?.bleed, 2, 0, 10, 2) },
    shape: SHAPES.includes(t.shape) ? t.shape : "rect",
    bg: hex(t.bg, ""),
    options: [],
    styles: [],
    layers: [],
  };
  for (const st of (Array.isArray(t.styles) ? t.styles : []).slice(0, 12)) {
    const name = str(st?.name, 40), prompt = String(st?.prompt ?? "").replace(/[\u0000-\u001f]/g, " ").trim().slice(0, 1500);
    if (name && prompt) out.styles.push({ name, prompt });
  }
  for (const [i, o] of (Array.isArray(t.options) ? t.options : []).slice(0, 10).entries()) {
    const values: TplOption["values"] = [];
    const seen = new Set<string>();
    for (const [j, v] of (Array.isArray(o?.values) ? o.values : []).slice(0, 30).entries()) {
      const label = str(v?.label, 60);
      const vv = sid(v?.v, `v${j}`);
      if (!label || seen.has(vv)) continue;
      seen.add(vv);
      const prompt = String(v?.prompt ?? "").replace(/[\u0000-\u001f]/g, " ").trim().slice(0, 500);
      values.push(prompt ? { v: vv, label, prompt } : { v: vv, label });
    }
    const label = str(o?.label, 60);
    if (!label || !values.length) continue;
    out.options.push({ id: sid(o.id, `o${i}`), label, ui: o.ui === "buttons" ? "buttons" : "select", values });
  }
  const ids = new Set<string>();
  for (const [i, l] of (Array.isArray(t.layers) ? t.layers : []).slice(0, 30).entries()) {
    if (!l || !["image", "photo", "text", "sticker"].includes(l.type)) continue;
    let id = sid(l.id, `L${i}`);
    while (ids.has(id)) id = `${id}_${i}`.slice(0, 24);
    ids.add(id);
    const base = {
      id, name: str(l.name, 60),
      x: num(l.x, 0, -50, 150), y: num(l.y, 0, -50, 150), w: num(l.w, 100, 1, 200), h: num(l.h, 100, 1, 200),
      ...(l.show?.o && Array.isArray(l.show.v) && l.show.v.length
        ? { show: { o: sid(l.show.o, ""), v: l.show.v.map((v: unknown) => sid(v, "")).filter(Boolean) } }
        : {}),
    };
    if (l.type === "image") {
      const url = String(l.url || "");
      if (!/^\/uploads\/[a-z0-9-]+\/[a-f0-9]+\.(jpg|jpeg|png|webp|gif)$/i.test(url) && !/^https:\/\/[^\s"'<>]+$/.test(url)) continue;
      out.layers.push({ ...base, type: "image", url });
    } else if (l.type === "photo") {
      out.layers.push({
        ...base, type: "photo", label: str(l.label, 60) || "Ảnh của bạn", req: l.req !== false,
        shape: SHAPES.includes(l.shape) ? l.shape : "rect", fit: l.fit === "contain" ? "contain" : "cover", ai: !!l.ai,
      });
    } else if (l.type === "sticker") {
      const stickers = (Array.isArray(l.stickers) ? l.stickers : []).map((s: unknown) => str(s, 16)).filter(Boolean).slice(0, 40);
      out.layers.push({ ...base, type: "sticker", label: str(l.label, 60) || "Sticker", req: !!l.req, stickers: stickers.length ? stickers : DEFAULT_STICKER_SET });
    } else {
      const font = FONTS.some((f) => f.family === l.font) ? l.font : FONTS[0].family;
      const pick = !!l.pick;
      const extra = (Array.isArray(l.fonts) ? l.fonts : []).filter((k: unknown) => FONTS.some((f) => f.family === k));
      out.layers.push({
        ...base, type: "text", label: str(l.label, 60) || "Dòng chữ", def: str(l.def, 80), max: Math.round(num(l.max, 30, 1, 80, 0)),
        req: !!l.req, font, color: hex(l.color, "#2E3A59"), stroke: hex(l.stroke, "#FFFFFF"), sw: num(l.sw, 0, 0, 30, 1),
        size: num(l.size, 10, 1, 50, 2), align: ["left", "right"].includes(l.align) ? l.align : "center",
        curve: num(l.curve, 0, -300, 300, 1), pick, fonts: pick ? [...new Set([font, ...extra])].slice(0, 30) : [],
      });
    }
  }
  return out;
}

/** Ô khách cần điền (theo thứ tự lớp từ dưới lên). */
export const inputLayers = (t: Template) => t.layers.filter((l): l is TplPhoto | TplText | TplSticker => l.type !== "image");
export const visibleLayer = (l: TplLayer, o: Record<string, string>) => !l.show || l.show.v.includes(o[l.show.o] || "");
/** Giá trị mặc định của tuỳ chọn = lựa chọn đầu tiên. */
export const optionValue = (t: Template, o: Record<string, string>, id: string) => {
  const op = t.options.find((x) => x.id === id);
  return op?.values.some((v) => v.v === o[id]) ? o[id] : op?.values[0]?.v || "";
};
export const withDefaults = (t: Template, d: DesignData): DesignData => ({
  ...d, o: Object.fromEntries(t.options.map((op) => [op.id, optionValue(t, d.o, op.id)])),
});
export const fontOf = (l: TplText, d: DesignData) => (l.pick && l.fonts.includes(d.f[l.id]) ? d.f[l.id] : l.font);
export const fontKey = (id: string) => `${id}_font`;

/** Nhãn hiển thị cho từng khoá trong options của dòng giỏ / đơn hàng. */
export function templateLabels(t: Template | null): Record<string, string> {
  if (!t) return {};
  const m: Record<string, string> = {};
  for (const op of t.options) m[op.id] = op.label;
  if (t.styles.length > 1) m[STYLE_KEY] = "Kiểu vẽ AI";
  for (const l of inputLayers(t)) {
    m[l.id] = l.label;
    if (l.type === "photo" && l.ai) m[aiKey(l.id)] = `Ảnh AI (${l.label})`;
    if (l.type === "text" && l.pick) m[fontKey(l.id)] = `Kiểu chữ (${l.label})`;
  }
  return m;
}

/** Nhãn hiển thị của các khoá trong options (trường cá nhân hoá + ô của mẫu in). */
export function optionLabels(p: { personalization: { key: string; label: string }[]; template: Template | null }): Record<string, string> {
  return { ...Object.fromEntries(p.personalization.map((f) => [f.key, f.label])), ...templateLabels(p.template) };
}

/** Chuyển những gì khách điền thành options (khoá → giá trị dễ đọc) để lưu vào giỏ / đơn hàng. */
export function designToOptions(t: Template, raw: DesignData): Record<string, string> {
  const d = withDefaults(t, raw);
  const out: Record<string, string> = {};
  const st = t.styles[d.st || 0];
  if (t.styles.length > 1 && st && inputLayers(t).some((l) => l.type === "photo" && l.ai && visibleLayer(l, d.o))) out[STYLE_KEY] = st.name;
  for (const op of t.options) {
    const v = op.values.find((x) => x.v === d.o[op.id]);
    if (v) out[op.id] = v.label;
  }
  for (const l of inputLayers(t)) {
    if (!visibleLayer(l, d.o)) continue;
    if (l.type === "photo" && d.u[l.id]) {
      out[l.id] = d.u[l.id];
      if (l.ai && isToken(d.a?.[l.id])) out[aiKey(l.id)] = aiPreviewUrl(d.a![l.id]);
    }
    if (l.type === "sticker" && d.s[l.id]) out[l.id] = d.s[l.id];
    if (l.type === "text") {
      const v = (d.t[l.id] || "").trim() || l.def;
      if (v) out[l.id] = v;
      if (l.pick) out[fontKey(l.id)] = fontShort(fontOf(l, d));
    }
  }
  return out;
}

/** Kiểm tra dữ liệu khách gửi lên theo mẫu. Trả về lỗi theo id ô. */
export function validateDesign(t: Template, raw: unknown): { data: DesignData; errors: Record<string, string> } {
  const r = (raw && typeof raw === "object" ? raw : {}) as Partial<DesignData>;
  const pick = (v: unknown) => (v && typeof v === "object" ? (v as Record<string, unknown>) : {});
  const d: DesignData = emptyData();
  const errors: Record<string, string> = {};
  const st = Number(r.st);
  d.st = Number.isInteger(st) && st >= 0 && st < t.styles.length ? st : 0;
  for (const op of t.options) {
    const v = String(pick(r.o)[op.id] ?? "");
    if (op.values.some((x) => x.v === v)) d.o[op.id] = v;
  }
  const full = withDefaults(t, d);
  for (const l of inputLayers(t)) {
    const on = visibleLayer(l, full.o);
    if (l.type === "text") {
      const v = String(pick(r.t)[l.id] ?? "").replace(/[\u0000-\u001f]/g, "").trim();
      if (v.length > l.max) errors[l.id] = `Tối đa ${l.max} ký tự`;
      else if (v) d.t[l.id] = v;
      else if (on && l.req && !l.def) errors[l.id] = `Bạn nhập "${l.label}" giúp shop nhé`;
      const f = String(pick(r.f)[l.id] ?? "");
      if (l.pick && l.fonts.includes(f)) d.f[l.id] = f;
    } else if (l.type === "photo") {
      const v = String(pick(r.u)[l.id] ?? "");
      if (/^\/uploads\/customer\/[a-f0-9]+\.(jpg|jpeg|png|webp|gif)$/i.test(v)) {
        d.u[l.id] = v;
        const tt = pick(pick(r.ut)[l.id]);
        d.ut[l.id] = clampT({ z: Number(tt.z), x: Number(tt.x), y: Number(tt.y), r: Number(tt.r) });
        const tok = pick(r.a)[l.id];
        if (l.ai && isToken(tok)) d.a![l.id] = tok;
        else if (l.ai && on) errors[l.id] = `Bạn bấm "Vẽ bằng AI" để tạo ảnh xem thử cho "${l.label}" trước nhé`;
      } else if (on && l.req) errors[l.id] = `Bạn tải ảnh cho "${l.label}" giúp shop nhé`;
    } else {
      const v = String(pick(r.s)[l.id] ?? "");
      if (l.stickers.includes(v)) d.s[l.id] = v;
      else if (on && l.req) errors[l.id] = `Bạn chọn "${l.label}" giúp shop nhé`;
    }
  }
  return { data: d, errors };
}

/** Giới hạn chỉnh ảnh giống plugin: phóng 0.2–4 lần, dời tối đa 1.5 lần ô, góc −180..180. */
export function clampT(t: PhotoT): PhotoT {
  const ok = (v: number, d: number) => (Number.isFinite(v) ? v : d);
  const r = ((ok(t.r, 0) % 360) + 540) % 360 - 180;
  return {
    z: +Math.max(0.2, Math.min(4, ok(t.z, 1))).toFixed(4),
    x: +Math.max(-1.5, Math.min(1.5, ok(t.x, 0))).toFixed(4),
    y: +Math.max(-1.5, Math.min(1.5, ok(t.y, 0))).toFixed(4),
    r: +r.toFixed(2),
  };
}

/** Kích thước file in ở 300 dpi (cạnh dài tối đa 6000px). */
export function printSizePx(t: Template) {
  const W = t.size.w + 2 * t.size.bleed, H = t.size.h + 2 * t.size.bleed;
  let k = 300 / 25.4;
  if (Math.max(W, H) * k > 6000) k = 6000 / Math.max(W, H);
  return { W: Math.round(W * k), H: Math.round(H * k) };
}

/* ---------------- Mẫu dựng từ các trường cá nhân hoá cũ ---------------- */
type LegacyField = {
  key: string; label: string; type: string; required?: boolean; maxLength?: number; placeholder?: string;
  options?: string[]; noPreview?: boolean; textBox?: { x: number; y: number; w: number; h: number };
};
const VISUAL = ["text", "image", "sticker", "font", "color"];
/** Trường cũ có in lên sản phẩm (đã chuyển thành lớp của mẫu). */
export const isVisualField = (f: LegacyField) => VISUAL.includes(f.type) && !f.noPreview;

/** Sản phẩm cũ chưa có mẫu: dựng mẫu từ vùng in + các trường chữ/ảnh/sticker (giống apv_get_tpl). */
export function templateFromLegacy(fields: LegacyField[], area: { x: number; y: number; w: number; h: number }, printPx = 2400): Template | null {
  const vis = fields.filter((f) => isVisualField(f) && ["text", "image", "sticker"].includes(f.type));
  if (!vis.length) return null;
  const font = fields.find((f) => f.type === "font" && !f.noPreview);
  const color = fields.find((f) => f.type === "color" && !f.noPreview);
  const fonts = (font ? (font.options?.length ? font.options : ["Pacifico", "Dancing Script", "Lobster", "Baloo 2", "Patrick Hand", "Be Vietnam Pro"]) : [])
    .filter((k) => FONTS.some((x) => x.family === k));
  const wmm = Math.round((printPx / 300) * 25.4 * 10) / 10;
  const rel = (b: LegacyField["textBox"]) => b && {
    x: ((b.x - area.x) / area.w) * 100, y: ((b.y - area.y) / area.h) * 100, w: (b.w / area.w) * 100, h: (b.h / area.h) * 100,
  };
  const hasImg = vis.some((f) => f.type === "image");
  const texts = vis.filter((f) => f.type === "text");
  const layers: any[] = vis.map((f, i) => {
    const b = rel(f.textBox);
    if (f.type === "image") return { id: f.key, type: "photo", name: f.label, label: f.label, req: !!f.required, shape: "rect", fit: "cover", ai: false, ...(b || { x: 0, y: 0, w: 100, h: 100 }) };
    if (f.type === "sticker") return { id: f.key, type: "sticker", name: f.label, label: f.label, req: !!f.required, stickers: f.options || [], ...(b || { x: 70, y: 6, w: 22, h: 22 }) };
    const n = texts.indexOf(f);
    const cy = hasImg ? 84 - (texts.length - 1 - n) * 16 : 50 + (n - (texts.length - 1) / 2) * 22;
    return {
      id: f.key, type: "text", name: f.label, label: f.label, def: "", max: f.maxLength || 30, req: !!f.required,
      font: fonts[0] || "Pacifico", color: color?.options?.[0] || "#3A2C28", stroke: "#FFFFFF", sw: 8, size: 14, align: "center",
      curve: 0, pick: fonts.length > 1, fonts, ...(b || { x: 6, y: cy - 8, w: 88, h: 16 }), _i: i,
    };
  });
  return sanitizeTemplate({ size: { w: wmm, h: Math.round(wmm * (area.h / area.w) * 10) / 10, bleed: 0 }, shape: "rect", bg: "", options: [], styles: [], layers });
}

/** Prompt gửi AI = prompt của kiểu vẽ (hoặc mặc định) + phần thêm của các tuỳ chọn khách đã chọn. */
export function aiPrompt(t: Template, d: DesignData, fallback: string) {
  const full = withDefaults(t, d);
  const base = t.styles[d.st || 0]?.prompt || fallback;
  const extra = t.options.map((op) => op.values.find((v) => v.v === full.o[op.id])?.prompt || "").filter(Boolean);
  return [base, ...extra].join(" ").trim();
}
