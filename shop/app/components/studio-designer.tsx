import { useEffect, useImperativeHandle, useRef, useState, type Ref } from "react";
import { AlertTriangle, ArrowUp, Download, ImagePlus, RotateCw, Share2, Smile, Trash2, Type } from "lucide-react";
import { cn } from "~/lib/format";
import { DEFAULT_PRINT_AREA, DEFAULT_PRINT_PX, DEFAULT_STUDIO_TOOLS, fontsOf, stickersOf, type PrintArea, type StudioTools } from "~/lib/shared";

type Layer = {
  id: string;
  type: "text" | "image" | "emoji";
  x: number; // tâm, 0..1 theo khung vuông
  y: number;
  scale: number; // cỡ chữ / chiều rộng ảnh so với khung
  rotate: number;
  text?: string;
  font?: string;
  color?: string;
  stroke?: boolean;
  src?: string; // ảnh đã thu nhỏ để hiển thị
  asset?: string; // khoá tới ảnh gốc (File) để dựng file in và gửi cho shop
};

export type DesignerState = { layers: number; outside: number };
export type DesignerHandle = {
  /** Dựng ảnh xem trước + file in, tải lên server, trả về URL ảnh xem trước để gắn vào giỏ. */
  upload: (productId: number) => Promise<string>;
};

const COLORS = ["#3a2c28", "#ffffff", "#ef6a3f", "#e94e77", "#f6c445", "#2f8f6b", "#2563eb", "#7c3aed"];
const uid = () => Math.random().toString(36).slice(2, 9);

/** Khung tự thiết kế trên trang sản phẩm: chữ, ảnh, sticker trong vùng in của sản phẩm. */
export function StudioDesigner({
  image, printArea, printPx, tools: toolsProp, onState, ref,
}: {
  image: string;
  printArea?: PrintArea;
  printPx?: number;
  /** công cụ admin bật cho sản phẩm này */
  tools?: StudioTools;
  onState?: (s: DesignerState) => void;
  ref?: Ref<DesignerHandle>;
}) {
  const area = printArea ?? DEFAULT_PRINT_AREA;
  const px = printPx ?? DEFAULT_PRINT_PX;
  const tools = toolsProp ?? DEFAULT_STUDIO_TOOLS;
  const FONTS = fontsOf(tools);
  const STICKERS = stickersOf(tools);
  const [layers, setLayers] = useState<Layer[]>([]);
  const [active, setActive] = useState<string | null>(null);
  const [outside, setOutside] = useState<string[]>([]);
  const [share, setShare] = useState(false);
  const stage = useRef<HTMLDivElement>(null);
  const drag = useRef<{ id: string; dx: number; dy: number } | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);
  // Ảnh gốc khách tải lên (giữ nguyên chất lượng để in)
  const originals = useRef(new Map<string, { file: File; url: string }>());
  useEffect(() => () => originals.current.forEach((o) => URL.revokeObjectURL(o.url)), []);

  useEffect(() => onState?.({ layers: layers.length, outside: outside.length }), [layers.length, outside.length, onState]);

  // phím Delete để xoá lớp đang chọn
  useEffect(() => {
    const on = (e: KeyboardEvent) => {
      if ((e.key === "Delete" || e.key === "Backspace") && active && !(e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement)) {
        setLayers((ls) => ls.filter((l) => l.id !== active));
        setActive(null);
      }
    };
    window.addEventListener("keydown", on);
    return () => window.removeEventListener("keydown", on);
  }, [active]);

  const cur = layers.find((l) => l.id === active);
  const update = (patch: Partial<Layer>) => setLayers((ls) => ls.map((l) => (l.id === active ? { ...l, ...patch } : l)));

  // Lớp to hơn vùng in → tự thu nhỏ cho vừa; lớp lòi ra ngoài vùng in → đánh dấu để khách kéo vào
  useEffect(() => {
    let cancelled = false;
    (document.fonts?.ready ?? Promise.resolve()).then(() => {
      const box = stage.current;
      if (cancelled || !box) return;
      const W = box.clientWidth;
      const maxW = area.w * W * 0.96, maxH = area.h * W * 0.96;
      const fix: Record<string, number> = {};
      for (const l of layers) {
        const el = box.querySelector<HTMLElement>(`[data-layer="${l.id}"]`);
        if (!el || !el.offsetWidth) continue;
        const k = Math.min(maxW / el.offsetWidth, maxH / el.offsetHeight);
        if (k < 0.99) fix[l.id] = Math.max(0.02, l.scale * k);
      }
      if (Object.keys(fix).length) { setLayers((ls) => ls.map((l) => (fix[l.id] ? { ...l, scale: fix[l.id] } : l))); return; }
      const b = box.getBoundingClientRect();
      const ax = b.left + area.x * W, ay = b.top + area.y * W, ax2 = ax + area.w * W, ay2 = ay + area.h * W;
      const out = layers.filter((l) => {
        const r = box.querySelector<HTMLElement>(`[data-layer="${l.id}"]`)?.getBoundingClientRect();
        return r && (r.left < ax - 1 || r.top < ay - 1 || r.right > ax2 + 1 || r.bottom > ay2 + 1);
      }).map((l) => l.id);
      setOutside((o) => (o.join() === out.join() ? o : out));
    });
    return () => { cancelled = true; };
  }, [layers, area.x, area.y, area.w, area.h]);

  const imageCount = layers.filter((l) => l.type === "image").length;
  const full = layers.length >= tools.maxLayers;
  const imagesFull = imageCount >= tools.maxImages;
  const add = (l: Omit<Layer, "id" | "x" | "y" | "rotate">) => {
    if (full || (l.type === "image" && imagesFull)) return;
    const id = uid();
    setLayers((ls) => [...ls, { id, x: area.x + area.w / 2, y: area.y + area.h / 2, rotate: 0, ...l }]);
    setActive(id);
  };

  const onPointerDown = (e: React.PointerEvent, id: string) => {
    e.stopPropagation();
    e.preventDefault(); // không bôi đen chữ trên trang khi kéo
    window.getSelection()?.removeAllRanges();
    const rect = stage.current!.getBoundingClientRect();
    const l = layers.find((x) => x.id === id)!;
    drag.current = { id, dx: (e.clientX - rect.left) / rect.width - l.x, dy: (e.clientY - rect.top) / rect.height - l.y };
    setActive(id);
    (e.target as HTMLElement).setPointerCapture(e.pointerId);
  };
  const onPointerMove = (e: React.PointerEvent) => {
    if (!drag.current) return;
    const rect = stage.current!.getBoundingClientRect();
    const { id, dx, dy } = drag.current;
    const x = Math.min(1, Math.max(0, (e.clientX - rect.left) / rect.width - dx));
    const y = Math.min(1, Math.max(0, (e.clientY - rect.top) / rect.height - dy));
    setLayers((ls) => ls.map((l) => (l.id === id ? { ...l, x, y } : l)));
  };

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
  async function drawLayers(ctx: CanvasRenderingContext2D, k: number, ox: number, oy: number, hiRes: boolean) {
    await Promise.all(layers.filter((l) => l.type === "text").map((l) => document.fonts.load(`40px "${l.font}"`)));
    for (const l of layers) {
      ctx.save();
      ctx.translate((l.x - ox) * k, (l.y - oy) * k);
      ctx.rotate((l.rotate * Math.PI) / 180);
      if (l.type === "image" && l.src) {
        const orig = hiRes && l.asset ? originals.current.get(l.asset)?.url : undefined;
        const img = await load(orig || l.src);
        const w = l.scale * k;
        const h = (img.height / img.width) * w;
        ctx.drawImage(img, -w / 2, -h / 2, w, h);
      } else {
        const size = l.scale * k;
        ctx.font = l.type === "emoji" ? `${size}px serif` : `${size}px "${l.font}"`;
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        if (l.stroke && l.type === "text") {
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

  /** Ảnh xem trước: thiết kế đặt trên ảnh sản phẩm, 1000×1000. */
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
    await drawLayers(ctx, W, 0, 0, false);
    return c;
  }

  /** File in: chỉ phần trong vùng in, nền trong suốt, độ phân giải cao, dùng ảnh gốc. */
  async function renderPrint() {
    let PW = px;
    let PH = Math.round((PW * area.h) / area.w);
    if (PH > 6000) { PW = Math.round((PW * 6000) / PH); PH = 6000; }
    const c = document.createElement("canvas");
    c.width = PW;
    c.height = PH;
    await drawLayers(c.getContext("2d")!, PW / area.w, area.x, area.y, true);
    return { blob: await toBlob(c), size: `${PW}x${PH}` };
  }

  useImperativeHandle(ref, () => ({
    async upload(productId: number) {
      setActive(null);
      const mockup = await renderMockup();
      const print = await renderPrint();
      const fd = new FormData();
      fd.set("mockup", new File([await toBlob(mockup)], "mockup.png", { type: "image/png" }));
      fd.set("print", new File([print.blob], "print.png", { type: "image/png" }));
      fd.set("printSize", print.size);
      // ảnh gốc theo thứ tự lớp; layers ghi lại vị trí để shop dựng lại nếu cần
      const keys = layers.filter((l) => l.asset && originals.current.has(l.asset)).map((l) => l.asset!);
      for (const k of keys) fd.append("asset", originals.current.get(k)!.file);
      fd.set("layers", JSON.stringify(layers.map(({ src, asset, ...l }) => ({ ...l, asset: asset ? keys.indexOf(asset) : undefined }))));
      fd.set("productId", String(productId));
      fd.set("public", share ? "1" : "0");
      const res = await fetch("/api/design", { method: "POST", body: fd });
      const json = (await res.json().catch(() => ({}))) as { url?: string; error?: string };
      if (!res.ok || !json.url) throw new Error(json.error || "Không lưu được thiết kế");
      return json.url;
    },
  }));

  async function download() {
    setActive(null);
    const c = await renderMockup();
    const a = document.createElement("a");
    a.href = c.toDataURL("image/png");
    a.download = "thiet-ke.png";
    a.click();
  }

  const toolCount = [tools.text, tools.image, tools.sticker].filter(Boolean).length;
  const hint = [tools.text && "chữ", tools.image && "ảnh", tools.sticker && "sticker"].filter(Boolean).join(", ").replace(/, ([^,]*)$/, " hoặc $1").replace(/^./, (c) => "Thêm " + c);
  const tool = "btn-ghost w-full flex-col !gap-1 !rounded-2xl !px-1 !py-3 text-xs ring-1 ring-black/10";
  return (
    <div className="grid select-none gap-3">
      <div
        ref={stage}
        className="@container relative aspect-square w-full touch-none overflow-hidden rounded-3xl bg-white ring-1 ring-black/10"
        onPointerMove={onPointerMove}
        onPointerUp={() => (drag.current = null)}
        onPointerDown={() => setActive(null)}
      >
        {image && <img src={image} alt="" className="pointer-events-none absolute inset-0 size-full object-cover" draggable={false} />}
        {/* Vùng in: ngoài khung làm mờ */}
        <div
          aria-hidden
          className={cn("pointer-events-none absolute rounded-lg border-2 border-dashed shadow-[0_0_0_9999px_rgba(255,255,255,.5)]", outside.length ? "border-red-500" : "border-brand-500/80")}
          style={{ left: `${area.x * 100}%`, top: `${area.y * 100}%`, width: `${area.w * 100}%`, height: `${area.h * 100}%` }}
        >
          <span className={cn("absolute -top-px left-2 -translate-y-full rounded-t-md px-1.5 py-0.5 text-[10px] font-bold text-white", outside.length ? "bg-red-500" : "bg-brand-500/90")}>Vùng in</span>
        </div>
        {layers.map((l) => (
          <div
            key={l.id}
            data-layer={l.id}
            onPointerDown={(e) => onPointerDown(e, l.id)}
            className={cn("absolute cursor-move whitespace-nowrap", active === l.id && "outline-2 outline-offset-4 outline-dashed outline-brand-500", outside.includes(l.id) && "outline-2 outline-offset-4 outline-red-500")}
            style={{
              left: `${l.x * 100}%`,
              top: `${l.y * 100}%`,
              transform: `translate(-50%, -50%) rotate(${l.rotate}deg)`,
              fontFamily: l.type === "text" ? `"${l.font}"` : undefined,
              fontSize: l.type !== "image" ? `${l.scale * 100}cqw` : undefined,
              color: l.color,
              lineHeight: 1,
              WebkitTextStroke: l.stroke ? `${(l.scale * 100) / 16}cqw #fff` : undefined,
              paintOrder: "stroke fill",
            }}
          >
            {l.type === "image" ? <img src={l.src} alt="" draggable={false} style={{ width: `${l.scale * 100}cqw` }} /> : l.text}
          </div>
        ))}
        {!layers.length && (
          <div className="pointer-events-none absolute inset-x-0 bottom-4 px-4 text-center text-sm text-black/50">{hint} rồi kéo vào trong khung nét đứt</div>
        )}
      </div>

      <div className={cn("grid gap-2", toolCount === 1 ? "grid-cols-1" : toolCount === 2 ? "grid-cols-2" : "grid-cols-3")}>
        {tools.text && (
          <button type="button" className={tool} disabled={full} onClick={() => add({ type: "text", text: "Tên của bạn", font: FONTS[0], color: "#3a2c28", scale: 0.09, stroke: true })}>
            <Type className="size-5" />Thêm chữ
          </button>
        )}
        {tools.image && (
          <button type="button" className={tool} disabled={full || imagesFull} onClick={() => fileRef.current?.click()}>
            <ImagePlus className="size-5" />Thêm ảnh{tools.maxImages > 1 && <span className="text-[10px] text-black/45">{imageCount}/{tools.maxImages}</span>}
          </button>
        )}
        {/* Bảng sticker mở lên trên (đè lên khung) để không bị thanh mua hàng ở đáy màn hình che */}
        {tools.sticker && (
        <details className={cn("relative", full && "pointer-events-none opacity-50")}>
          <summary className={cn(tool, "cursor-pointer list-none")}><Smile className="size-5" />Sticker</summary>
          <div className="absolute right-0 bottom-full z-20 mb-2 grid w-56 grid-cols-4 gap-1 rounded-2xl bg-white p-2 shadow-xl ring-1 ring-black/10">
            {STICKERS.map((s) => (
              <button type="button" key={s} className="rounded-lg p-1 text-2xl hover:bg-black/5" onClick={(e) => { add({ type: "emoji", text: s, scale: 0.12 }); e.currentTarget.closest("details")?.removeAttribute("open"); }}>{s}</button>
            ))}
          </div>
        </details>
        )}
        <input
          ref={fileRef}
          type="file"
          accept="image/*"
          className="hidden"
          onChange={(e) => {
            const f = e.target.files?.[0];
            if (!f) return;
            // thu nhỏ ảnh để hiển thị mượt; ảnh gốc giữ lại cho file in
            const img = new Image();
            img.onload = () => {
              const max = 1200;
              const s = Math.min(1, max / Math.max(img.width, img.height));
              const c = document.createElement("canvas");
              c.width = img.width * s;
              c.height = img.height * s;
              c.getContext("2d")!.drawImage(img, 0, 0, c.width, c.height);
              const asset = uid();
              originals.current.set(asset, { file: f, url: img.src });
              add({ type: "image", src: c.toDataURL("image/jpeg", 0.9), scale: 0.5, asset });
            };
            img.onerror = () => { URL.revokeObjectURL(img.src); alert("Không đọc được ảnh này, thử ảnh JPG hoặc PNG nhé."); };
            img.src = URL.createObjectURL(f);
            e.target.value = "";
          }}
        />
      </div>

      {cur && (
        <div className="grid gap-3 rounded-2xl bg-white p-4 text-sm ring-1 ring-black/5">
          {cur.type === "text" && (
            <>
              <input value={cur.text} onChange={(e) => update({ text: e.target.value.slice(0, 40) })} aria-label="Nội dung chữ" className="input" />
              <div className="grid grid-cols-3 gap-1">
                {FONTS.map((f) => (
                  <button type="button" key={f} onClick={() => update({ font: f })} className={cn("rounded-lg py-1.5 text-base ring-1", cur.font === f ? "ring-2 ring-brand-500" : "ring-black/10")} style={{ fontFamily: `"${f}"` }}>Abc</button>
                ))}
              </div>
              <div className="flex flex-wrap gap-1.5">
                {COLORS.map((c) => <button type="button" key={c} onClick={() => update({ color: c })} aria-label={c} className={cn("size-7 rounded-full ring-2 ring-offset-1", cur.color === c ? "ring-brand-500" : "ring-black/10")} style={{ background: c }} />)}
              </div>
              <label className="flex items-center gap-2"><input type="checkbox" checked={!!cur.stroke} onChange={(e) => update({ stroke: e.target.checked })} className="accent-brand-500" /> Viền trắng</label>
            </>
          )}
          <label className="grid gap-1">Kích thước
            <input type="range" min={0.03} max={cur.type === "image" ? 1 : 0.3} step={0.005} value={cur.scale} onChange={(e) => update({ scale: Number(e.target.value) })} className="accent-brand-500" />
          </label>
          <label className="grid gap-1"><span className="flex items-center gap-1"><RotateCw className="size-3.5" /> Xoay ({cur.rotate}°)</span>
            <input type="range" min={-180} max={180} value={cur.rotate} onChange={(e) => update({ rotate: Number(e.target.value) })} className="accent-brand-500" />
          </label>
          <div className="flex gap-2">
            <button type="button" className="btn-ghost flex-1 ring-1 ring-black/10" onClick={() => setLayers((ls) => [...ls.filter((l) => l.id !== cur.id), cur])}><ArrowUp className="size-4" /> Lên trên</button>
            <button type="button" className="btn-ghost flex-1 text-red-600 ring-1 ring-red-200" onClick={() => { setLayers((ls) => ls.filter((l) => l.id !== cur.id)); setActive(null); }}><Trash2 className="size-4" /> Xoá</button>
          </div>
        </div>
      )}

      {outside.length > 0 && (
        <p className="flex gap-2 rounded-xl bg-red-50 p-2.5 text-xs text-red-700">
          <AlertTriangle className="size-4 shrink-0" />
          Có {outside.length} lớp nằm ngoài vùng in (viền đỏ). Kéo vào trong khung nét đứt hoặc thu nhỏ lại để in được đầy đủ.
        </p>
      )}
      {(full || (tools.image && imagesFull && !tools.text && !tools.sticker)) && (
        <p className="rounded-xl bg-amber-50 p-2.5 text-xs text-amber-800">
          {full ? `Sản phẩm này cho tối đa ${tools.maxLayers} lớp. Xoá bớt lớp nếu muốn thêm.` : `Sản phẩm này cho tối đa ${tools.maxImages} ảnh.`}
        </p>
      )}
      {layers.length > 0 && (
        <div className="flex flex-wrap items-center justify-between gap-2 text-sm">
          <label className="flex items-center gap-2"><input type="checkbox" checked={share} onChange={(e) => setShare(e.target.checked)} className="accent-brand-500" /><Share2 className="size-4" /> Chia sẻ lên trang Cộng đồng</label>
          <button type="button" onClick={download} className="flex items-center gap-1 text-black/60 underline hover:text-brand-600"><Download className="size-4" /> Tải ảnh xem trước</button>
        </div>
      )}
    </div>
  );
}
