// Vẽ mẫu nhiều lớp lên canvas — dùng chung cho trang sản phẩm (xem trước, file in) và trình tạo mẫu trong admin.
// Chỉ chạy trên trình duyệt.
import { aiPreviewUrl, fontInfo, fontOf, fontsHref, photoSrc, T0, visibleLayer, type DesignData, type PhotoT, type Template, type TplLayer, type TplPhoto, type TplShape, type TplText } from "./template";

const imgCache = new Map<string, Promise<HTMLImageElement | null>>();
export function loadImage(url: string): Promise<HTMLImageElement | null> {
  if (!url) return Promise.resolve(null);
  if (!imgCache.has(url)) {
    imgCache.set(url, new Promise((res) => {
      const im = new Image();
      if (/^https?:/.test(url)) im.crossOrigin = "anonymous";
      im.onload = () => res(im);
      im.onerror = () => { imgCache.delete(url); res(null); };
      im.src = url;
    }));
  }
  return imgCache.get(url)!;
}

/** Gắn CSS Google Fonts cho các font cần dùng rồi chờ tải xong (để canvas vẽ đúng font). */
export async function loadFonts(families: string[]) {
  const list = [...new Set(families)];
  if (!list.length || typeof document === "undefined") return;
  const href = fontsHref(list);
  if (!document.querySelector(`link[data-tplfonts="${href}"]`)) {
    const l = document.createElement("link");
    l.rel = "stylesheet";
    l.href = href;
    l.dataset.tplfonts = href;
    document.head.appendChild(l);
    await new Promise((r) => { l.onload = r; l.onerror = r; setTimeout(r, 4000); });
  }
  await Promise.all(list.map((f) => document.fonts.load(`${fontInfo(f).weight} 40px "${f}"`, "Aă Âê Ôơ Ưđ").catch(() => null)));
}

export function shapePath(ctx: CanvasRenderingContext2D, shape: TplShape, x: number, y: number, w: number, h: number) {
  ctx.beginPath();
  if (shape === "circle") ctx.ellipse(x + w / 2, y + h / 2, w / 2, h / 2, 0, 0, Math.PI * 2);
  else if (shape === "rounded") {
    const r = 0.12 * Math.min(w, h);
    ctx.moveTo(x + r, y);
    ctx.arcTo(x + w, y, x + w, y + h, r);
    ctx.arcTo(x + w, y + h, x, y + h, r);
    ctx.arcTo(x, y + h, x, y, r);
    ctx.arcTo(x, y, x + w, y, r);
    ctx.closePath();
  } else ctx.rect(x, y, w, h);
}

export const boxOf = (L: { x: number; y: number; w: number; h: number }, W: number, H: number) =>
  ({ x: (L.x * W) / 100, y: (L.y * H) / 100, w: (L.w * W) / 100, h: (L.h * H) / 100 });

/** Vị trí ảnh trong ô: phủ kín (hoặc vừa khít) ô × z, tâm lệch x, y theo rộng/cao ô, xoay r độ. */
export function photoT(L: TplPhoto, im: HTMLImageElement, t: PhotoT, W: number, H: number) {
  const b = boxOf(L, W, H), aw = im.naturalWidth || im.width, ah = im.naturalHeight || im.height;
  const s = (L.fit === "contain" ? Math.min(b.w / aw, b.h / ah) : Math.max(b.w / aw, b.h / ah)) * (t.z || 1);
  return { cx: b.x + b.w / 2 + (t.x || 0) * b.w, cy: b.y + b.h / 2 + (t.y || 0) * b.h, dw: aw * s, dh: ah * s, r: t.r || 0 };
}

function splitChars(t: string) {
  const s = t.normalize("NFC");
  if (typeof Intl !== "undefined" && "Segmenter" in Intl) return [...new Intl.Segmenter("vi", { granularity: "grapheme" }).segment(s)].map((x) => x.segment);
  return Array.from(s);
}

/** Chữ: cỡ theo % bề ngang khung in, tự co cho vừa ô; có viền, căn trái/giữa/phải, uốn cong theo cung tròn. */
function drawText(ctx: CanvasRenderingContext2D, L: TplText, text: string, family: string, W: number, H: number) {
  if (!text) return;
  const chars = splitChars(text);
  const b = boxOf(L, W, H);
  const wt = fontInfo(family).weight;
  const widths = (F: number) => { ctx.font = `${wt} ${F}px "${family}", sans-serif`; return chars.map((c) => ctx.measureText(c).width); };
  let F = Math.min((L.size * W) / 100, b.h);
  let cw = widths(F);
  let tw = cw.reduce((a, c) => a + c, 0);
  if (tw > b.w) { F *= b.w / tw; cw = widths(F); tw = cw.reduce((a, c) => a + c, 0); }
  const sw = (L.sw * F) / 100;
  const base = b.y + b.h / 2 + 0.35 * F;
  ctx.save();
  ctx.font = `${wt} ${F}px "${family}", sans-serif`;
  ctx.textAlign = "left";
  ctx.textBaseline = "alphabetic";
  ctx.lineJoin = "round";
  ctx.lineWidth = sw * 2;
  ctx.strokeStyle = L.stroke;
  ctx.fillStyle = L.color;
  const put = (ch: string, x: number, y: number, rot: number) => {
    ctx.save();
    ctx.translate(x, y);
    if (rot) ctx.rotate(rot);
    if (sw > 0) ctx.strokeText(ch, 0, 0);
    ctx.fillText(ch, 0, 0);
    ctx.restore();
  };
  if (Math.abs(L.curve) < 1) {
    let x = L.align === "left" ? b.x : L.align === "right" ? b.x + b.w - tw : b.x + (b.w - tw) / 2;
    chars.forEach((ch, i) => { put(ch, x, base, 0); x += cw[i]; });
  } else {
    const R = tw / ((Math.abs(L.curve) * Math.PI) / 180);
    const cx = b.x + b.w / 2, up = L.curve > 0, cy = up ? base + R : base - R;
    let s = -tw / 2;
    chars.forEach((ch, i) => {
      const phi = (s + cw[i] / 2) / R;
      const px = cx + R * Math.sin(phi);
      const py = up ? cy - R * Math.cos(phi) : cy + R * Math.cos(phi);
      const rot = up ? phi : -phi;
      put(ch, px - (cw[i] / 2) * Math.cos(rot), py - (cw[i] / 2) * Math.sin(rot), rot);
      s += cw[i];
    });
  }
  ctx.restore();
}

export type Assets = { images: Record<string, HTMLImageElement | null>; photos: Record<string, HTMLImageElement | null> };
/** placeholders: true = ô ảnh trống hiện chữ chờ; "all" = cả sticker/chữ mẫu (trình tạo mẫu của admin) */
export type DrawOpts = { placeholders?: boolean | "all" };

/** Vẽ cả khung in (kể cả lề tràn) lên ctx kích thước W×H. */
export function drawTemplate(ctx: CanvasRenderingContext2D, tpl: Template, d: DesignData, a: Assets, W: number, H: number, o: DrawOpts = {}) {
  ctx.clearRect(0, 0, W, H);
  if (tpl.bg) { ctx.fillStyle = tpl.bg; ctx.fillRect(0, 0, W, H); }
  for (const L of tpl.layers) {
    if (!visibleLayer(L, d.o)) continue;
    const b = boxOf(L, W, H);
    if (L.type === "image") {
      const im = a.images[L.url];
      if (im) ctx.drawImage(im, b.x, b.y, b.w, b.h);
    } else if (L.type === "photo") {
      const im = a.photos[L.id];
      ctx.save();
      shapePath(ctx, L.shape, b.x, b.y, b.w, b.h);
      ctx.clip();
      if (im) {
        const T = photoT(L, im, d.ut[L.id] || T0(), W, H);
        ctx.translate(T.cx, T.cy);
        if (T.r) ctx.rotate((T.r * Math.PI) / 180);
        ctx.drawImage(im, -T.dw / 2, -T.dh / 2, T.dw, T.dh);
      } else if (o.placeholders) {
        ctx.fillStyle = "rgba(255,139,167,.18)";
        ctx.fillRect(b.x, b.y, b.w, b.h);
        ctx.fillStyle = "#2E579F";
        ctx.font = `700 ${Math.max(10, Math.min(b.w, b.h) * 0.11)}px Nunito, system-ui, sans-serif`;
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(L.ai && d.u[L.id] ? "Bấm “Vẽ bằng AI”" : L.label || "Ảnh của bạn", b.x + b.w / 2, b.y + b.h / 2, b.w * 0.9);
      }
      ctx.restore();
    } else if (L.type === "sticker") {
      const s = d.s[L.id] || (o.placeholders === "all" ? L.stickers[0] : "");
      if (!s) continue;
      ctx.save();
      const F = Math.min(b.w, b.h) * 0.86;
      ctx.font = `${F}px "Apple Color Emoji","Segoe UI Emoji","Noto Color Emoji",sans-serif`;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      if (!d.s[L.id]) ctx.globalAlpha = 0.35;
      ctx.fillText(s, b.x + b.w / 2, b.y + b.h / 2 + F * 0.04);
      ctx.restore();
    } else {
      const v = (d.t[L.id] || "").trim() || L.def || (o.placeholders === "all" ? L.label : "");
      drawText(ctx, L, v, fontOf(L, d), W, H);
    }
  }
}

/** Tải hết ảnh lớp, ảnh khách và font cần dùng. */
export async function prepareAssets(tpl: Template, d: DesignData, art: (token: string) => string = aiPreviewUrl): Promise<Assets> {
  const fams = new Set<string>();
  for (const L of tpl.layers) if (L.type === "text") { fams.add(L.font); if (L.pick) L.fonts.forEach((f) => fams.add(f)); }
  const imgs = tpl.layers.filter((L): L is Extract<TplLayer, { type: "image" }> => L.type === "image");
  const photos = tpl.layers.filter((L): L is TplPhoto => L.type === "photo" && !!photoSrc(L, d, art));
  const [, a, b] = await Promise.all([
    loadFonts([...fams]),
    Promise.all(imgs.map((L) => loadImage(L.url))),
    Promise.all(photos.map((L) => loadImage(photoSrc(L, d, art)))),
  ]);
  return {
    images: Object.fromEntries(imgs.map((L, i) => [L.url, a[i]])),
    photos: Object.fromEntries(photos.map((L, i) => [L.id, b[i]])),
  };
}

/** Kích thước khung in khi vẽ với cạnh dài = long px. */
export function flatSize(tpl: Template, long: number) {
  const W0 = tpl.size.w + 2 * tpl.size.bleed, H0 = tpl.size.h + 2 * tpl.size.bleed;
  const k = long / Math.max(W0, H0);
  return { W: Math.round(W0 * k), H: Math.round(H0 * k), B: tpl.size.bleed * k };
}

/** Cắt (sx, sy, sw, sh) trong khung tw×th sao cho phủ kín vùng tỉ lệ ratio, giữ giữa. */
function coverCrop(tw: number, th: number, ratio: number) {
  if (tw / th > ratio) { const w = th * ratio; return [(tw - w) / 2, 0, w, th]; }
  const h = tw / ratio;
  return [0, (th - h) / 2, tw, h];
}

export type Area = { x: number; y: number; w: number; h: number };
/**
 * Ảnh xem trước: ảnh sản phẩm (vuông) + khung in (bỏ lề tràn, cắt theo đường cắt) đặt vào vùng in.
 * Không có ảnh sản phẩm thì chỉ vẽ khung in. Trả về hệ số để đổi toạ độ xem trước → toạ độ khung in.
 */
export function composeMockup(out: HTMLCanvasElement, flat: HTMLCanvasElement, tpl: Template, B: number, mock: HTMLImageElement | null, area: Area | null, size: number) {
  const g = out.getContext("2d")!;
  const tw = flat.width - 2 * B, th = flat.height - 2 * B;
  if (mock && area) {
    out.width = out.height = size;
    g.fillStyle = "#fff";
    g.fillRect(0, 0, size, size);
    const s = Math.max(size / mock.naturalWidth, size / mock.naturalHeight);
    g.drawImage(mock, (size - mock.naturalWidth * s) / 2, (size - mock.naturalHeight * s) / 2, mock.naturalWidth * s, mock.naturalHeight * s);
    const rx = area.x * size, ry = area.y * size, rw = area.w * size, rh = area.h * size;
    const c = coverCrop(tw, th, rw / rh);
    g.save();
    shapePath(g, tpl.shape, rx, ry, rw, rh);
    g.clip();
    g.drawImage(flat, B + c[0], B + c[1], c[2], c[3], rx, ry, rw, rh);
    g.restore();
    return { k: c[2] / rw, fx0: B + c[0] - rx * (c[2] / rw), fy0: B + c[1] - ry * (c[2] / rw) };
  }
  const k = Math.max(tw, th) / size;
  out.width = Math.round(tw / k);
  out.height = Math.round(th / k);
  g.fillStyle = "#fff";
  g.fillRect(0, 0, out.width, out.height);
  g.save();
  shapePath(g, tpl.shape, 0, 0, out.width, out.height);
  g.clip();
  g.drawImage(flat, B, B, tw, th, 0, 0, out.width, out.height);
  g.restore();
  return { k, fx0: B, fy0: B };
}

export const canvasBlob = (c: HTMLCanvasElement, type = "image/png", q?: number) =>
  new Promise<Blob>((res, rej) => c.toBlob((b) => (b ? res(b) : rej(new Error("Không tạo được ảnh"))), type, q));
