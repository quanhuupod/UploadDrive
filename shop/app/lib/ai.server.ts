// AI vẽ lại ảnh khách (theo plugin AI Photo Preview): khách tải ảnh → AI vẽ lại theo prompt của kiểu vẽ →
// khách nhận ảnh xem thử có watermark; ảnh gốc AI vẽ giữ riêng ở server, chỉ admin tải được để in.
import "./env.server.ts";
import crypto from "node:crypto";
import fs from "node:fs/promises";
import path from "node:path";
import type SharpNs from "sharp";
import { all, get, run } from "./db.server";
import { UPLOAD_DIR } from "./upload.server";
import type { Template } from "./template";

export type AiProvider = "openai" | "gemini" | "custom" | "mock";
const PROVIDERS: AiProvider[] = ["openai", "gemini", "custom", "mock"];

export const DEFAULT_PROMPT =
  "Redraw this photo as a cute chibi cartoon illustration. Keep the faces recognizable, same people, same poses. Clean white background, vibrant colors, suitable for printing on a mug.";

/** Cấu hình lưu trong admin (bảng settings, khoá "ai"). Trường để trống thì lấy từ .env. */
export type AiSettings = {
  provider: AiProvider | "off" | "";
  apiKey: string;
  model: string;
  endpoint: string;
  limit: number | null;
  /** "" = theo .env / tên shop */
  watermark: string;
  watermarkOff: boolean;
  prompt: string;
};
export const AI_SETTINGS_KEY = "ai";
export function aiSettings(): AiSettings {
  const row = get<{ value: string }>("SELECT value FROM settings WHERE key = ?", AI_SETTINGS_KEY);
  let v: Partial<AiSettings> = {};
  try { v = row ? JSON.parse(row.value) : {}; } catch { /* hỏng thì coi như chưa lưu */ }
  return {
    provider: (v.provider as AiSettings["provider"]) || "",
    apiKey: v.apiKey || "",
    model: v.model || "",
    endpoint: v.endpoint || "",
    limit: typeof v.limit === "number" ? v.limit : null,
    watermark: v.watermark || "",
    watermarkOff: !!v.watermarkOff,
    prompt: v.prompt || "",
  };
}
export const defaultModel = (p: string) => (p === "gemini" ? "gemini-2.5-flash-image" : "gpt-image-1");

/** Cấu hình dùng thật (chỉ trên server; API key không bao giờ gửi xuống trình duyệt). */
export function aiConfig() {
  const s = aiSettings();
  const env = process.env;
  const provider = (s.provider === "off" ? "" : s.provider || String(env.AI_PROVIDER || "").trim().toLowerCase()) as AiProvider;
  const key = s.apiKey || env.AI_API_KEY || "";
  const endpoint = s.endpoint || env.AI_ENDPOINT || "";
  const on = PROVIDERS.includes(provider) && (provider === "mock" || provider === "custom" ? true : !!key) && (provider !== "custom" || /^https?:\/\//.test(endpoint));
  const limit = s.limit ?? Math.max(0, Math.round(Number(env.AI_DAILY_LIMIT ?? 3)));
  return {
    enabled: on,
    provider,
    key,
    endpoint,
    keySource: (s.apiKey ? "admin" : env.AI_API_KEY ? "env" : "") as "admin" | "env" | "",
    model: s.model || env.AI_MODEL || defaultModel(provider),
    limit: Number.isFinite(limit) ? Math.max(0, limit) : 3,
    /** undefined = dùng tên shop; "" = không đóng watermark */
    watermark: s.watermarkOff ? "" : s.watermark || env.AI_WATERMARK,
    prompt: s.prompt || env.AI_DEFAULT_PROMPT || DEFAULT_PROMPT,
  };
}

/** Ghi lại lỗi nhà cung cấp trả về để admin xem (khách chỉ thấy thông báo chung). */
function noteError(e: unknown) {
  const msg = String((e as Error)?.message || e).replace(/(sk-|AIza)[\w-]{6,}/g, "$1…").slice(0, 600);
  console.error("[AI vẽ ảnh]", msg);
  run(
    "INSERT INTO settings (key, value) VALUES ('ai_last_error', ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
    JSON.stringify({ msg, at: new Date().toISOString() }),
  );
}
export function lastAiError(): { msg: string; at: string } | null {
  const row = get<{ value: string }>("SELECT value FROM settings WHERE key = 'ai_last_error'");
  try { return row ? JSON.parse(row.value) : null; } catch { return null; }
}
export function clearAiError() {
  run("DELETE FROM settings WHERE key = 'ai_last_error'");
}

/** Vẽ thử 1 ảnh mẫu từ admin, trả lỗi thật của nhà cung cấp (tốn 1 lượt gọi AI). */
export async function testDraw(upload?: File | null): Promise<{ ok: true; preview: string; ms: number } | { ok: false; msg: string }> {
  const c = aiConfig();
  if (!c.enabled) return { ok: false, msg: "Chưa đủ cấu hình (chọn nhà cung cấp và nhập API key), bấm Lưu trước." };
  const sharp = await loadSharp().catch(() => null);
  if (!sharp) return { ok: false, msg: "Máy chủ chưa cài thư viện sharp: chạy `npm install` trong thư mục shop rồi chạy lại web." };
  let input: Buffer;
  try {
    input = upload && upload.size
      ? await sharp(Buffer.from(await upload.arrayBuffer())).rotate().resize(1024, 1024, { fit: "inside", withoutEnlargement: true }).flatten({ background: "#ffffff" }).jpeg({ quality: 90 }).toBuffer()
      : await sharp({ create: { width: 768, height: 768, channels: 3, background: "#bfe3ff" } })
          .composite([{ input: Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" width="768" height="768"><circle cx="384" cy="330" r="150" fill="#ffd9b3"/><circle cx="330" cy="310" r="16" fill="#333"/><circle cx="438" cy="310" r="16" fill="#333"/><path d="M320 400 q64 50 128 0" stroke="#333" stroke-width="12" fill="none"/><rect x="214" y="490" width="340" height="278" rx="120" fill="#ff8ba7"/></svg>`) }])
          .jpeg({ quality: 90 }).toBuffer();
  } catch {
    return { ok: false, msg: "Không đọc được ảnh thử, chọn ảnh JPG/PNG khác." };
  }
  const t0 = Date.now();
  try {
    const out = await callProvider(c, input, c.prompt);
    const prev = await makePreview(out, "");
    clearAiError();
    return { ok: true, preview: `data:image/jpeg;base64,${prev.toString("base64")}`, ms: Date.now() - t0 };
  } catch (e) {
    noteError(e);
    return { ok: false, msg: lastAiError()?.msg || "Lỗi không rõ" };
  }
}

/** Kiểm tra key/địa chỉ mà không vẽ ảnh (không tốn tiền). */
export async function testConnection(): Promise<{ ok: boolean; msg: string }> {
  const c = aiConfig();
  if (!c.enabled) return { ok: false, msg: "Chưa đủ cấu hình (chọn nhà cung cấp và nhập API key)." };
  const signal = AbortSignal.timeout(15_000);
  try {
    if (c.provider === "mock") return { ok: true, msg: "Chế độ thử: không gọi AI, ảnh chỉ được làm mờ màu để thử luồng đặt hàng." };
    if (c.provider === "openai") {
      const r = await fetch(`https://api.openai.com/v1/models/${encodeURIComponent(c.model)}`, { headers: { Authorization: `Bearer ${c.key}` }, signal });
      if (r.ok) return { ok: true, msg: `OpenAI nhận key, model ${c.model} dùng được.` };
      const j = (await r.json().catch(() => ({}))) as any;
      return { ok: false, msg: `OpenAI báo lỗi (HTTP ${r.status}): ${j?.error?.message || "không rõ"}` };
    }
    if (c.provider === "gemini") {
      const r = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(c.model)}`, { headers: { "x-goog-api-key": c.key }, signal });
      if (r.ok) return { ok: true, msg: `Gemini nhận key, model ${c.model} dùng được.` };
      const j = (await r.json().catch(() => ({}))) as any;
      return { ok: false, msg: `Gemini báo lỗi (HTTP ${r.status}): ${j?.error?.message || "không rõ"}` };
    }
    const r = await fetch(c.endpoint, { method: "OPTIONS", signal });
    return { ok: r.status < 500, msg: `Backend trả HTTP ${r.status}.` };
  } catch (e) {
    return { ok: false, msg: `Server không kết nối được tới nhà cung cấp AI (${(e as Error).message}). Kiểm tra mạng / tường lửa của server.` };
  }
}

/** Mẫu dùng thật: AI chưa cấu hình thì ô "AI vẽ lại" thành ô ảnh thường. */
export function effectiveTemplate(t: Template | null): Template | null {
  if (!t || aiConfig().enabled || !t.layers.some((l) => l.type === "photo" && l.ai)) return t;
  return { ...t, layers: t.layers.map((l) => (l.type === "photo" ? { ...l, ai: false } : l)) };
}

/** Nạp sharp khi cần: máy chưa cài (chưa chạy npm install) thì web vẫn chạy, chỉ AI báo lỗi. */
let sharpMod: typeof SharpNs | null = null;
async function loadSharp() {
  if (sharpMod) return sharpMod;
  try {
    sharpMod = (await import("sharp")).default;
    return sharpMod;
  } catch (e) {
    console.error("[AI vẽ ảnh] Chưa cài thư viện sharp — chạy `npm install` trong thư mục shop.", (e as Error).message);
    throw new AiError("Shop đang bảo trì tính năng vẽ AI, bạn thử lại sau nhé.");
  }
}

/* ---------------- Lượt dùng ---------------- */
const today = () => new Date(Date.now() + 7 * 3600_000).toISOString().slice(0, 10); // ngày theo giờ Việt Nam
export const clientIp = (request: Request) =>
  (request.headers.get("cf-connecting-ip") || request.headers.get("x-forwarded-for")?.split(",")[0] || "local").trim().slice(0, 64);

/** Số lượt còn lại hôm nay (-1 = không giới hạn). Tính theo IP và theo tài khoản (nếu đã đăng nhập). */
export function aiLeft(ip: string, customerId: number | null) {
  const { limit } = aiConfig();
  if (!limit) return -1;
  const used = get<{ n: number }>(
    "SELECT COUNT(*) AS n FROM ai_jobs WHERE day = ? AND cached = 0 AND (ip = ? OR (customer_id IS NOT NULL AND customer_id = ?))",
    today(), ip, customerId ?? -1,
  )?.n ?? 0;
  return Math.max(0, limit - used);
}

/* ---------------- Lưu ảnh ---------------- */
export const AI_DIR = path.resolve(process.env.AI_DIR || "data/ai-art");
const PREVIEW_DIR = path.join(UPLOAD_DIR, "ai-preview");

export async function privateArt(token: string) {
  if (!/^[a-f0-9]{32}$/.test(token)) return null;
  const row = get<{ ext: string }>("SELECT ext FROM ai_jobs WHERE token = ?", token);
  if (!row) return null;
  try {
    return { buf: await fs.readFile(path.join(AI_DIR, `${token}.${row.ext}`)), ext: row.ext };
  } catch {
    return null;
  }
}

/** Kiểm tra mã ảnh AI có đúng của sản phẩm / ô / ảnh gốc này không. */
export function validArt(token: string, productId: number, layerId: string, src: string) {
  return !!get("SELECT 1 FROM ai_jobs WHERE token = ? AND product_id = ? AND layer_id = ? AND src = ?", token, productId, layerId, src);
}
export const artStyles = (tokens: string[]) =>
  tokens.length ? all<{ token: string; style: string }>(`SELECT token, style FROM ai_jobs WHERE token IN (${tokens.map(() => "?").join(",")})`, ...tokens) : [];

/* ---------------- Vẽ ---------------- */
export class AiError extends Error {}

type Job = { productId: number; layerId: string; src: string; style: string; prompt: string; ip: string; customerId: number | null; watermark: string };

/** Vẽ ảnh (hoặc trả lại ảnh đã vẽ với cùng ảnh + prompt, không tính lượt). */
export async function generateArt(job: Job): Promise<{ token: string; cached: boolean }> {
  const cfg = aiConfig();
  if (!cfg.enabled) throw new AiError("Shop chưa bật AI vẽ ảnh.");
  const sharp = await loadSharp();
  const same = get<{ token: string }>(
    "SELECT token FROM ai_jobs WHERE product_id = ? AND layer_id = ? AND src = ? AND prompt = ? ORDER BY created_at DESC LIMIT 1",
    job.productId, job.layerId, job.src, job.prompt,
  );
  if (same && (await privateArt(same.token))) return { token: same.token, cached: true };
  if (aiLeft(job.ip, job.customerId) === 0) throw new AiError("Bạn đã dùng hết lượt vẽ thử hôm nay. Nhắn shop để được hỗ trợ thêm nhé!");

  const m = /^\/uploads\/customer\/([a-f0-9]+\.(jpg|jpeg|png|webp))$/i.exec(job.src);
  if (!m) throw new AiError("Ảnh không hợp lệ, bạn tải lại ảnh nhé.");
  let raw: Buffer;
  try { raw = await fs.readFile(path.join(UPLOAD_DIR, "customer", m[1])); } catch { throw new AiError("Không tìm thấy ảnh, bạn tải lại ảnh nhé."); }
  // Xoay đúng chiều ảnh điện thoại, thu nhỏ tối đa 1536px, xuất JPEG (giống apv_prepare_input)
  const input = await sharp(raw).rotate().resize(1536, 1536, { fit: "inside", withoutEnlargement: true }).flatten({ background: "#ffffff" }).jpeg({ quality: 90 }).toBuffer()
    .catch(() => { throw new AiError("Không đọc được ảnh này, bạn thử ảnh khác nhé."); });

  let out: Buffer;
  try {
    out = await callProvider(cfg, input, job.prompt);
    await sharp(out).metadata();
  } catch (e) {
    noteError(e);
    throw new AiError("Chưa vẽ được ảnh, bạn thử lại sau ít phút nhé.");
  }
  const meta = await sharp(out).metadata();
  const ext = meta.format === "jpeg" ? "jpg" : meta.format === "webp" ? "webp" : "png";
  const token = crypto.randomBytes(16).toString("hex");
  await fs.mkdir(AI_DIR, { recursive: true });
  await fs.mkdir(PREVIEW_DIR, { recursive: true });
  await fs.writeFile(path.join(AI_DIR, `${token}.${ext}`), out);
  await fs.writeFile(path.join(PREVIEW_DIR, `${token}.jpg`), await makePreview(out, job.watermark));
  run(
    "INSERT INTO ai_jobs (token, product_id, layer_id, src, style, prompt, ext, ip, customer_id, day, cached) VALUES (?,?,?,?,?,?,?,?,?,?,0)",
    token, job.productId, job.layerId, job.src, job.style, job.prompt, ext, job.ip, job.customerId, today(),
  );
  return { token, cached: false };
}

async function callProvider(cfg: ReturnType<typeof aiConfig>, input: Buffer, prompt: string): Promise<Buffer> {
  const sharp = await loadSharp();
  const key = cfg.key;
  const timeout = AbortSignal.timeout(170_000);
  if (cfg.provider === "mock") {
    // Chế độ thử: không gọi AI, chỉ làm ảnh "giống tranh vẽ" để thử luồng đặt hàng
    return sharp(input).median(7).modulate({ saturation: 1.7, brightness: 1.05 }).png().toBuffer();
  }
  if (cfg.provider === "openai") {
    const fd = new FormData();
    fd.set("model", cfg.model);
    fd.set("prompt", prompt);
    fd.set("image", new Blob([new Uint8Array(input)], { type: "image/jpeg" }), "input.jpg");
    const res = await fetch("https://api.openai.com/v1/images/edits", { method: "POST", headers: { Authorization: `Bearer ${key}` }, body: fd, signal: timeout });
    const j = (await res.json().catch(() => ({}))) as any;
    if (j?.data?.[0]?.b64_json) return Buffer.from(j.data[0].b64_json, "base64");
    if (j?.data?.[0]?.url) return download(j.data[0].url);
    throw new Error(`OpenAI: ${j?.error?.message || `HTTP ${res.status}`}`);
  }
  if (cfg.provider === "gemini") {
    const res = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(cfg.model)}:generateContent`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "x-goog-api-key": key },
      body: JSON.stringify({
        contents: [{ parts: [{ text: prompt }, { inline_data: { mime_type: "image/jpeg", data: input.toString("base64") } }] }],
        generationConfig: { responseModalities: ["TEXT", "IMAGE"] },
      }),
      signal: timeout,
    });
    const j = (await res.json().catch(() => ({}))) as any;
    for (const part of j?.candidates?.[0]?.content?.parts || []) {
      const inline = part.inlineData || part.inline_data;
      if (inline?.data) return Buffer.from(inline.data, "base64");
    }
    throw new Error(`Gemini: ${j?.error?.message || `không có ảnh trong kết quả (HTTP ${res.status})`}`);
  }
  // Backend riêng: nhận { prompt, image_base64, mime_type }, trả { image_base64 } hoặc { image_url }
  const res = await fetch(cfg.endpoint, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...(key ? { Authorization: `Bearer ${key}` } : {}) },
    body: JSON.stringify({ prompt, image_base64: input.toString("base64"), mime_type: "image/jpeg" }),
    signal: timeout,
  });
  const j = (await res.json().catch(() => ({}))) as any;
  if (j?.image_base64) return Buffer.from(String(j.image_base64).replace(/^data:image\/\w+;base64,/, ""), "base64");
  if (j?.image_url) return download(j.image_url);
  throw new Error(`Backend: HTTP ${res.status}`);
}

async function download(url: string) {
  if (!/^https:\/\//.test(url)) throw new Error("URL ảnh kết quả không hợp lệ");
  const res = await fetch(url, { signal: AbortSignal.timeout(60_000) });
  if (!res.ok) throw new Error(`Không tải được ảnh kết quả (HTTP ${res.status})`);
  return Buffer.from(await res.arrayBuffer());
}

/* ---------------- Ảnh xem thử có watermark ---------------- */
// Font điểm 5×7 tự vẽ (không phụ thuộc font cài trên máy chủ)
const GLYPHS: Record<string, string> = {
  A: "01110100011000111111100011000110001", B: "11110100011000111110100011000111110", C: "01110100011000010000100001000101110",
  D: "11110100011000110001100011000111110", E: "11111100001000011110100001000011111", F: "11111100001000011110100001000010000",
  G: "01110100011000010111100011000101111", H: "10001100011000111111100011000110001", I: "01110001000010000100001000010001110",
  J: "00111000100001000010000101001001100", K: "10001100101010011000101001001010001", L: "10000100001000010000100001000011111",
  M: "10001110111010110101100011000110001", N: "10001110011010110011100011000110001", O: "01110100011000110001100011000101110",
  P: "11110100011000111110100001000010000", Q: "01110100011000110001101011001001101", R: "11110100011000111110101001001010001",
  S: "01111100001000001110000010000111110", T: "11111001000010000100001000010000100", U: "10001100011000110001100011000101110",
  V: "10001100011000110001100010101000100", W: "10001100011000110101101011010101010", X: "10001100010101000100010101000110001",
  Y: "10001100010101000100001000010000100", Z: "11111000010001000100010001000011111", "0": "01110100011001110101110011000101110",
  "1": "00100011000010000100001000010001110", "2": "01110100010000100010001000100011111", "3": "11111000100010000010000011000101110",
  "4": "00010001100101010010111110001000010", "5": "11111100001111000001000011000101110", "6": "00110010001000011110100011000101110",
  "7": "11111000010001000100010000100001000", "8": "01110100011000101110100011000101110", "9": "01110100011000101111000010001001100",
  ".": "00000000000000000000000000110001100", "-": "00000000000000011111000000000000000", "&": "01100100101010001000101011001001101",
  " ": "00000000000000000000000000000000000",
};
const fold = (s: string) => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/đ/gi, "D").toUpperCase();

function textPath(text: string, px: number) {
  let d = "";
  [...fold(text)].forEach((ch, i) => {
    const g = GLYPHS[ch] ?? GLYPHS[" "];
    for (let k = 0; k < 35; k++) if (g[k] === "1") d += `M${(i * 6 + (k % 5)) * px} ${Math.floor(k / 5) * px}h${px}v${px}h-${px}z`;
  });
  return { d, w: fold(text).length * 6 * px, h: 7 * px };
}

/** Ảnh xem thử: tối đa 900px, nền trắng, phủ chữ watermark lặp lại (giống apv_make_preview). */
export async function makePreview(bytes: Buffer, watermark: string) {
  const sharp = await loadSharp();
  const base = sharp(bytes).flatten({ background: "#ffffff" }).resize(900, 900, { fit: "inside", withoutEnlargement: true });
  const buf = await base.png().toBuffer();
  const { width = 900, height = 900 } = await sharp(buf).metadata();
  const text = watermark.trim();
  if (!text) return sharp(buf).jpeg({ quality: 82 }).toBuffer();
  const px = Math.max(2, Math.round(width / 260));
  const t = textPath(text, px);
  let tiles = "";
  for (let y = -height * 0.5, row = 0; y < height * 1.5; y += t.h * 5, row++) {
    for (let x = -width * 0.5 - (row % 2 ? t.w * 0.8 : 0); x < width * 1.5; x += t.w * 1.6) {
      tiles += `<path transform="translate(${x + px} ${y + px})" d="${t.d}" fill="#000" fill-opacity=".22"/><path transform="translate(${x} ${y})" d="${t.d}" fill="#fff" fill-opacity=".55"/>`;
    }
  }
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}"><g transform="rotate(-18 ${width / 2} ${height / 2})">${tiles}</g></svg>`;
  return sharp(buf).composite([{ input: Buffer.from(svg) }]).jpeg({ quality: 82 }).toBuffer();
}
