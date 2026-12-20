import { useEffect, useImperativeHandle, useRef, useState, type Ref } from "react";
import { AlertTriangle, Move, RotateCcw } from "lucide-react";
import { cn } from "~/lib/format";
import { DEFAULT_PRINT_AREA, DEFAULT_PRINT_PX, type PrintArea } from "~/lib/shared";

/** Một thứ khách nhập ở ô cá nhân hoá, hiện lên ảnh sản phẩm. */
export type PreviewItem = {
  key: string;
  type: "text" | "image" | "emoji";
  text?: string;
  src?: string; // ảnh khách đã tải lên (/uploads/customer/...), dùng luôn để dựng file in
  font?: string;
  color?: string;
  /** khung đặt do admin chọn (tỉ lệ theo ảnh). Chữ nằm giữa khung, tự co cho vừa; ảnh phủ kín khung. Có khung = khách không kéo được. */
  box?: PrintArea;
};
export type PreviewState = { count: number; outside: number };
export type PreviewHandle = {
  /** Dựng ảnh xem trước + file in, tải lên server, trả về URL ảnh xem trước để gắn vào giỏ. */
  upload: (productId: number) => Promise<string>;
  /** Ảnh nhỏ của bản xem trước hiện tại (data URL) — dùng cho khung xem trước thu nhỏ trên mobile. */
  snapshot: (size?: number) => Promise<string>;
};

type Pos = { x: number; y: number; scale: number; rotate: number; base?: string; fontBase?: string };
type Layer = PreviewItem & Pos;

/** Vị trí mặc định trong vùng in: ảnh phủ vùng in, chữ ở dưới (hoặc giữa nếu không có ảnh), sticker ở góc. */
function defaultPos(it: PreviewItem, items: PreviewItem[], a: PrintArea): Pos {
  const hasImage = items.some((i) => i.type === "image");
  const cx = a.x + a.w / 2;
  if (it.type === "image" && it.box) return { x: it.box.x + it.box.w / 2, y: it.box.y + it.box.h / 2, scale: it.box.w, rotate: 0, base: it.src };
  if (it.type === "image") return { x: cx, y: a.y + a.h / 2, scale: a.w * 0.96, rotate: 0, base: it.src };
  if (it.type === "emoji" && it.box) return { x: it.box.x + it.box.w / 2, y: it.box.y + it.box.h / 2, scale: Math.min(it.box.w, it.box.h) * 0.85, rotate: 0 };
  if (it.type === "emoji") {
    const n = items.filter((i) => i.type === "emoji").findIndex((i) => i.key === it.key);
    return { x: a.x + a.w * (0.82 - n * 0.2), y: a.y + a.h * 0.18, scale: Math.min(a.w, a.h) * 0.22, rotate: 0 };
  }
  if (it.box) return { x: it.box.x + it.box.w / 2, y: it.box.y + it.box.h / 2, scale: it.box.h * 0.8, rotate: 0, base: it.text };
  const texts = items.filter((i) => i.type === "text");
  const i = texts.findIndex((t) => t.key === it.key);
  const n = texts.length;
  const y = hasImage ? a.y + a.h * (0.84 - (n - 1 - i) * 0.16) : a.y + a.h * (0.5 + (i - (n - 1) / 2) * 0.22);
  return { x: cx, y, scale: Math.min(a.w, a.h) * 0.2, rotate: 0, base: it.text };
}

/**
 * Ảnh xem trước trực tiếp: lấy những gì khách nhập (ảnh, chữ, font, màu, sticker) đặt lên vùng in của sản phẩm.
 * Mọi lớp đứng yên ở vị trí đặt sẵn trong vùng in (khách không kéo được): chữ nằm giữa khung và tự co cho vừa,
 * ảnh phủ kín khung (mặc định = cả vùng in), sticker ở góc. Lúc đặt hàng dựng ảnh xem trước + file in độ phân giải cao.
 */
export function LivePreview({
  image, printArea, printPx, items, visible = true, onState, ref,
}: {
  image: string;
  printArea?: PrintArea;
  printPx?: number;
  items: PreviewItem[];
  visible?: boolean;
  onState?: (s: PreviewState) => void;
  ref?: Ref<PreviewHandle>;
}) {
  const area = printArea ?? DEFAULT_PRINT_AREA;
  const px = printPx ?? DEFAULT_PRINT_PX;
  const [pos, setPos] = useState<Record<string, Pos>>({});
  const [active, setActive] = useState<string | null>(null);
  const [outside, setOutside] = useState<string[]>([]);
  const stage = useRef<HTMLDivElement>(null);
  const drag = useRef<{ key: string; dx: number; dy: number } | null>(null);

  // Ô mới có giá trị → đặt vị trí mặc định; chữ đổi nội dung → trả cỡ chữ về mặc định để tự co lại cho vừa
  const sig = items.map((i) => `${i.key}:${i.type}:${i.type === "text" ? `${i.text}~${i.font}` : i.src || i.text}`).join("|");
  useEffect(() => {
    setPos((old) => {
      const next: Record<string, Pos> = {};
      for (const it of items) {
        const d = defaultPos(it, items, area);
        const o = old[it.key];
        if (!o) next[it.key] = it.type === "text" ? { ...d, fontBase: it.font } : d;
        else if (it.type === "text") next[it.key] = o.base !== it.text || o.fontBase !== it.font ? { ...d, fontBase: it.font } : { ...o, x: d.x, y: d.y };
        else if (it.type === "image" && o.base !== it.src) next[it.key] = d;
        else next[it.key] = o;
      }
      return next;
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sig, area.x, area.y, area.w, area.h]);

  const layers: Layer[] = items.filter((it) => pos[it.key]).map((it) => ({ ...it, ...pos[it.key] }));
  const cur = layers.find((l) => l.key === active);
  const setP = (key: string, patch: Partial<Pos>) => setPos((p) => (p[key] ? { ...p, [key]: { ...p[key], ...patch } } : p));

  useEffect(() => onState?.({ count: layers.length, outside: outside.length }), [layers.length, outside.length, onState]);

  // Lớp to hơn vùng in → tự thu nhỏ; lớp lòi ra ngoài → đánh dấu đỏ để khách kéo vào
  const layout = layers.map((l) => `${l.key}${l.x}${l.y}${l.scale}${l.rotate}${l.font}${l.text}${l.src}`).join("|");
  useEffect(() => {
    let cancelled = false;
    (document.fonts?.ready ?? Promise.resolve()).then(() => {
      const box = stage.current;
      if (cancelled || !box || !box.clientWidth) return;
      const W = box.clientWidth;
      const maxW = area.w * W * 0.96, maxH = area.h * W * 0.96;
      const fix: Record<string, number> = {};
      for (const l of layers) {
        if (l.type === "image" && l.box) continue; // ảnh trong khung: đã cắt gọn theo khung
        const el = box.querySelector<HTMLElement>(`[data-layer="${l.key}"]`);
        if (!el || !el.offsetWidth) continue;
        // chữ đứng yên ở vị trí đặt sẵn → chỉ được cao tối đa phần vùng in quanh tâm của nó
        const mh = l.box ? l.box.h * W : l.type !== "text" ? maxH : Math.min(maxH, 2 * Math.min(l.y - area.y, area.y + area.h - l.y) * W * 0.96);
        const mw = l.box ? l.box.w * W * 0.98 : maxW;
        const k = Math.min(mw / el.offsetWidth, mh / el.offsetHeight);
        if (k < 0.99) fix[l.key] = Math.max(0.02, l.scale * k);
      }
      if (Object.keys(fix).length) {
        setPos((p) => Object.fromEntries(Object.entries(p).map(([k, v]) => [k, fix[k] ? { ...v, scale: fix[k] } : v])));
        return;
      }
      const b = box.getBoundingClientRect();
      const ax = b.left + area.x * W, ay = b.top + area.y * W, ax2 = ax + area.w * W, ay2 = ay + area.h * W;
      const out = layers.filter((l) => {
        const r = box.querySelector<HTMLElement>(`[data-layer="${l.key}"]`)?.getBoundingClientRect();
        return r && r.width && (r.left < ax - 1 || r.top < ay - 1 || r.right > ax2 + 1 || r.bottom > ay2 + 1);
      }).map((l) => l.key);
      setOutside((o) => (o.join() === out.join() ? o : out));
    });
    return () => { cancelled = true; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [layout, visible, area.x, area.y, area.w, area.h]);

  // Vùng in cố định: mọi lớp (chữ, ảnh, sticker) đứng yên ở vị trí đặt sẵn, khách không kéo được
  const movable = (_l: Layer) => false;
  const anyMovable = layers.some(movable);
  const onPointerDown = (e: React.PointerEvent, key: string) => {
    if (!movable(layers.find((x) => x.key === key)!)) return;
    e.stopPropagation();
    e.preventDefault();
    window.getSelection()?.removeAllRanges();
    const rect = stage.current!.getBoundingClientRect();
    const l = layers.find((x) => x.key === key)!;
    drag.current = { key, dx: (e.clientX - rect.left) / rect.width - l.x, dy: (e.clientY - rect.top) / rect.height - l.y };
    setActive(key);
    (e.target as HTMLElement).setPointerCapture(e.pointerId);
  };
  const onPointerMove = (e: React.PointerEvent) => {
    if (!drag.current) return;
    const rect = stage.current!.getBoundingClientRect();
    const { key, dx, dy } = drag.current;
    setP(key, {
      x: Math.min(1, Math.max(0, (e.clientX - rect.left) / rect.width - dx)),
      y: Math.min(1, Math.max(0, (e.clientY - rect.top) / rect.height - dy)),
    });
  };
  const reset = () => { setPos(Object.fromEntries(items.map((it) => [it.key, defaultPos(it, items, area)]))); setActive(null); };

  /* ---------- xuất file ---------- */
  const load = (src: string) =>
    new Promise<HTMLImageElement>((res, rej) => {
      const img = new Image();
      img.crossOrigin = "anonymous";
      img.onload = () => res(img);
      img.onerror = rej;
      img.src = src;
    });
  const toBlob = (c: HTMLCanvasElement) => new Promise<Blob>((res, rej) => c.toBlob((b) => (b ? res(b) : rej(new Error("Không tạo được ảnh"))), "image/png"));

  /** Vẽ các lớp lên canvas. k = số px cho 1 đơn vị khung (khung rộng 1), (ox, oy) = góc trên trái phần cần vẽ. */
  async function drawLayers(ctx: CanvasRenderingContext2D, k: number, ox: number, oy: number) {
    await Promise.all(layers.filter((l) => l.type === "text").map((l) => document.fonts.load(`40px "${l.font}"`)));
    for (const l of layers) {
      ctx.save();
      ctx.translate((l.x - ox) * k, (l.y - oy) * k);
      ctx.rotate((l.rotate * Math.PI) / 180);
      if (l.type === "image" && l.src && l.box) {
        // phủ kín khung, cắt phần thừa ở giữa (giống object-cover)
        const img = await load(l.src);
        const bw = l.box.w * k, bh = l.box.h * k;
        const s = Math.max(bw / img.width, bh / img.height);
        const sw = bw / s, sh = bh / s;
        ctx.drawImage(img, (img.width - sw) / 2, (img.height - sh) / 2, sw, sh, -bw / 2, -bh / 2, bw, bh);
      } else if (l.type === "image" && l.src) {
        const img = await load(l.src);
        const w = l.scale * k;
        const h = (img.height / img.width) * w;
        ctx.drawImage(img, -w / 2, -h / 2, w, h);
      } else {
        const size = l.scale * k;
        ctx.font = l.type === "emoji" ? `${size}px serif` : `${size}px "${l.font}"`;
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        if (l.type === "text") {
          ctx.lineWidth = size / 8;
          ctx.strokeStyle = "#fff";
          ctx.lineJoin = "round";
          ctx.strokeText(l.text || "", 0, 0);
        }
        ctx.fillStyle = l.color || "#000";
        ctx.fillText(l.text || "", 0, 0);
      }
      ctx.restore();
    }
  }

  async function renderMockup() {
    const W = 1000;
    const c = document.createElement("canvas");
    c.width = c.height = W;
    const ctx = c.getContext("2d")!;
    ctx.fillStyle = "#fff";
    ctx.fillRect(0, 0, W, W);
    const img = image ? await load(image).catch(() => null) : null;
    if (img) {
      const s = Math.max(W / img.width, W / img.height);
      ctx.drawImage(img, (W - img.width * s) / 2, (W - img.height * s) / 2, img.width * s, img.height * s);
    }
    await drawLayers(ctx, W, 0, 0);
    return c;
  }

  /** File in: chỉ phần trong vùng in, nền trong suốt, độ phân giải cao (ảnh khách dùng bản gốc đã tải lên). */
  async function renderPrint() {
    let PW = px;
    let PH = Math.round((PW * area.h) / area.w);
    if (PH > 6000) { PW = Math.round((PW * 6000) / PH); PH = 6000; }
    const c = document.createElement("canvas");
    c.width = PW;
    c.height = PH;
    await drawLayers(c.getContext("2d")!, PW / area.w, area.x, area.y);
    return { blob: await toBlob(c), size: `${PW}x${PH}` };
  }

  useImperativeHandle(ref, () => ({
    async snapshot(size = 320) {
      const big = await renderMockup();
      const c = document.createElement("canvas");
      c.width = c.height = size;
      c.getContext("2d")!.drawImage(big, 0, 0, size, size);
      return c.toDataURL("image/jpeg", 0.85);
    },
    async upload(productId: number) {
      setActive(null);
      const mockup = await renderMockup();
      const print = await renderPrint();
      const fd = new FormData();
      fd.set("mockup", new File([await toBlob(mockup)], "mockup.png", { type: "image/png" }));
      fd.set("print", new File([print.blob], "print.png", { type: "image/png" }));
      fd.set("printSize", print.size);
      for (const l of layers) if (l.type === "image" && l.src) fd.append("assetUrl", l.src);
      fd.set("layers", JSON.stringify(layers.map(({ base, fontBase, box, ...l }) => l)));
      fd.set("productId", String(productId));
      const res = await fetch("/api/design", { method: "POST", body: fd });
      const json = (await res.json().catch(() => ({}))) as { url?: string; error?: string };
      if (!res.ok || !json.url) throw new Error(json.error || "Không lưu được ảnh xem trước");
      return json.url;
    },
  }));

  return (
    <div className="grid select-none gap-2">
      <div
        ref={stage}
        className={cn("@container relative aspect-square w-full overflow-hidden rounded-3xl bg-brand-50", anyMovable && "touch-none")}
        onPointerMove={onPointerMove}
        onPointerUp={() => (drag.current = null)}
        onPointerDown={() => setActive(null)}
      >
        {image && <img src={image} alt="" className="pointer-events-none absolute inset-0 size-full object-cover" draggable={false} />}
        {/* Vùng in chỉ hiện khi đang chỉnh hoặc có lớp lòi ra ngoài */}
        <div
          aria-hidden
          className={cn(
            "pointer-events-none absolute rounded-lg border-2 border-dashed transition-opacity",
            outside.length ? "border-red-500 opacity-100" : active ? "border-brand-500/70 opacity-100" : "opacity-0",
          )}
          style={{ left: `${area.x * 100}%`, top: `${area.y * 100}%`, width: `${area.w * 100}%`, height: `${area.h * 100}%` }}
        />
        {layers.map((l) => (
          <div
            key={l.key}
            data-layer={l.key}
            onPointerDown={(e) => onPointerDown(e, l.key)}
            className={cn(
              "absolute whitespace-pre leading-none",
              movable(l) ? "cursor-move" : "pointer-events-none",
              active === l.key && "outline outline-2 outline-offset-2 outline-brand-500",
              outside.includes(l.key) && "outline outline-2 outline-offset-2 outline-red-500",
            )}
            style={{
              left: `${l.x * 100}%`,
              top: `${l.y * 100}%`,
              transform: `translate(-50%,-50%) rotate(${l.rotate}deg)`,
              fontFamily: l.type === "text" ? `"${l.font}"` : undefined,
              fontSize: l.type !== "image" ? `${l.scale * 100}cqw` : undefined,
              color: l.color,
              WebkitTextStroke: l.type === "text" ? `${(l.scale * 100) / 16}cqw #fff` : undefined,
              paintOrder: "stroke fill",
            }}
          >
            {l.type === "image" && l.box ? (
              <img src={l.src} alt="" draggable={false} className="block object-cover" style={{ width: `${l.box.w * 100}cqw`, height: `${l.box.h * 100}cqw` }} />
            ) : l.type === "image" ? (
              <img src={l.src} alt="" draggable={false} className="block" style={{ width: `${l.scale * 100}cqw` }} />
            ) : l.text}
          </div>
        ))}
        <span className="pointer-events-none absolute left-3 top-3 rounded-full bg-white/85 px-2.5 py-1 text-[11px] font-semibold text-brand-600 shadow-sm">Xem trước của bạn</span>
      </div>

      {anyMovable ? (
      <div className="flex min-h-9 flex-wrap items-center gap-x-3 gap-y-1 text-xs text-black/55">
        {cur ? (
          <label className="flex flex-1 items-center gap-2">
            Cỡ
            <input
              type="range"
              min={0.03}
              max={cur.type === "image" ? 1 : 0.6}
              step={0.005}
              value={cur.scale}
              onChange={(e) => setP(cur.key, { scale: Number(e.target.value) })}
              className="flex-1 accent-brand-500"
              aria-label="Cỡ"
            />
          </label>
        ) : (
          <span className="flex flex-1 items-center gap-1"><Move className="size-3.5" /> Chạm vào ảnh hoặc sticker để kéo, chỉnh cỡ</span>
        )}
        <button type="button" onClick={reset} className="flex items-center gap-1 underline hover:text-brand-600"><RotateCcw className="size-3.5" /> Đặt lại</button>
      </div>
      ) : (
        <p className="min-h-9 py-2 text-xs text-black/50">Chữ, ảnh và sticker được đặt sẵn đúng vị trí in — bạn chỉ cần điền nội dung, tải ảnh.</p>
      )}
      {outside.length > 0 && (
        <p className="flex gap-2 rounded-xl bg-red-50 p-2.5 text-xs text-red-700">
          <AlertTriangle className="size-4 shrink-0" />
          Có phần nằm ngoài vùng in (viền đỏ). Hãy rút ngắn nội dung hoặc bỏ bớt sticker để in được đầy đủ.
        </p>
      )}
    </div>
  );
}
