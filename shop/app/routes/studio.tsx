import { Link, useFetcher, useNavigate } from "react-router";
import { useEffect, useRef, useState } from "react";
import {
  AlertTriangle, ArrowUp, Download, ImagePlus, Loader2, RotateCw, Share2, ShoppingBag, Smile, Trash2, Type,
} from "lucide-react";
import type { Route } from "./+types/studio";
import { getProduct, listProducts } from "~/lib/models.server";
import { cn, productImage, vnd } from "~/lib/format";
import { DEFAULT_PRINT_AREA, DEFAULT_PRINT_PX } from "~/lib/shared";

export const meta: Route.MetaFunction = () => [{ title: "Studio thiết kế quà tặng" }];

export async function loader({ request }: Route.LoaderArgs) {
  const slug = new URL(request.url).searchParams.get("product");
  const products = listProducts({ perPage: 100 }).items.filter((p) => p.studio);
  const selected = (slug && getProduct(slug)) || products[0] || null;
  return { products, selected };
}

type Layer = {
  id: string;
  type: "text" | "image" | "emoji";
  x: number; // tâm, 0..1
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

const FONTS = ["Pacifico", "Dancing Script", "Lobster", "Baloo 2", "Patrick Hand", "Be Vietnam Pro"];
const COLORS = ["#3a2c28", "#ffffff", "#ef6a3f", "#e94e77", "#f6c445", "#2f8f6b", "#2563eb", "#7c3aed"];
const STICKERS = ["💖", "🎂", "🌸", "⭐", "🎁", "🐱", "🐶", "🌈", "🎄", "🧧", "🎓", "☕", "🍀", "🦋", "👑", "😘"];
const uid = () => Math.random().toString(36).slice(2, 9);

export default function Studio({ loaderData: { products, selected } }: Route.ComponentProps) {
  const navigate = useNavigate();
  const [layers, setLayers] = useState<Layer[]>([]);
  const [active, setActive] = useState<string | null>(null);
  const [bg, setBg] = useState<string>(selected ? productImage(selected.images) : "");
  const [share, setShare] = useState(false);
  const stage = useRef<HTMLDivElement>(null);
  const drag = useRef<{ id: string; dx: number; dy: number } | null>(null);
  const saveFetcher = useFetcher<{ url?: string; error?: string }>();
  const cartFetcher = useFetcher<{ added?: boolean; errors?: Record<string, string> }>();
  const [busy, setBusy] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);
  // Ảnh gốc khách tải lên (giữ nguyên chất lượng để in)
  const originals = useRef(new Map<string, { file: File; url: string }>());
  useEffect(() => () => originals.current.forEach((o) => URL.revokeObjectURL(o.url)), []);
  const area = selected?.printArea ?? DEFAULT_PRINT_AREA;
  const printPx = selected?.printPx ?? DEFAULT_PRINT_PX;
  const [outside, setOutside] = useState<string[]>([]);

  useEffect(() => setBg(selected ? productImage(selected.images) : ""), [selected?.id]);
  // phím Delete để xoá lớp đang chọn
  useEffect(() => {
    const on = (e: KeyboardEvent) => {
      if ((e.key === "Delete" || e.key === "Backspace") && active && !(e.target instanceof HTMLInputElement)) {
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

  const add = (l: Omit<Layer, "id" | "x" | "y" | "rotate">) => {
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
    if (bg) {
      const img = await load(bg).catch(() => null);
      if (img) {
        const s = Math.max(W / img.width, W / img.height);
        ctx.drawImage(img, (W - img.width * s) / 2, (W - img.height * s) / 2, img.width * s, img.height * s);
      }
    }
    await drawLayers(ctx, W, 0, 0, false);
    return c;
  }

  /** File in: chỉ phần trong vùng in, nền trong suốt, độ phân giải cao, dùng ảnh gốc. */
  async function renderPrint() {
    let PW = printPx;
    let PH = Math.round((PW * area.h) / area.w);
    if (PH > 6000) { PW = Math.round((PW * 6000) / PH); PH = 6000; }
    const c = document.createElement("canvas");
    c.width = PW;
    c.height = PH;
    await drawLayers(c.getContext("2d")!, PW / area.w, area.x, area.y, true);
    return { blob: await toBlob(c), size: `${PW}x${PH}` };
  }

  async function saveDesign(then: "cart" | "download") {
    setBusy(true);
    setActive(null);
    try {
      const mockup = await renderMockup();
      if (then === "download") {
        const a = document.createElement("a");
        a.href = mockup.toDataURL("image/png");
        a.download = "thiet-ke.png";
        a.click();
        return;
      }
      const print = await renderPrint();
      const fd = new FormData();
      fd.set("mockup", new File([await toBlob(mockup)], "mockup.png", { type: "image/png" }));
      fd.set("print", new File([print.blob], "print.png", { type: "image/png" }));
      fd.set("printSize", print.size);
      // ảnh gốc theo thứ tự lớp; layers ghi lại vị trí để shop dựng lại nếu cần
      const keys = layers.filter((l) => l.asset && originals.current.has(l.asset)).map((l) => l.asset!);
      for (const k of keys) fd.append("asset", originals.current.get(k)!.file);
      fd.set("layers", JSON.stringify(layers.map(({ src, asset, ...l }) => ({ ...l, asset: asset ? keys.indexOf(asset) : undefined }))));
      if (selected) fd.set("productId", String(selected.id));
      fd.set("public", share ? "1" : "0");
      saveFetcher.submit(fd, { method: "post", action: "/api/design", encType: "multipart/form-data" });
    } catch (e) {
      alert("Không tạo được file thiết kế: " + (e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  // Sau khi lưu ảnh thiết kế → thêm vào giỏ
  useEffect(() => {
    if (saveFetcher.data?.url && selected) {
      const fd = new FormData();
      fd.set("intent", "cart");
      fd.set("qty", "1");
      fd.set("design", saveFetcher.data.url);
      cartFetcher.submit(fd, { method: "post", action: `/p/${selected.slug}` });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [saveFetcher.data]);
  useEffect(() => {
    if (cartFetcher.data?.added) navigate("/cart");
  }, [cartFetcher.data, navigate]);

  const working = busy || saveFetcher.state !== "idle" || cartFetcher.state !== "idle";

  return (
    <div className="container-x select-none py-6">
      <h1 className="section-title">Studio thiết kế</h1>
      <p className="text-black/60">Chọn sản phẩm, thêm chữ, ảnh, sticker rồi kéo thả cho vừa ý. Bấm “Đặt in” để thêm thiết kế vào giỏ.</p>
      <div className="mt-4 grid grid-cols-[minmax(0,1fr)] gap-4 sm:mt-6 sm:gap-6 lg:grid-cols-[260px_minmax(0,1fr)_300px]">
        {/* Chọn sản phẩm */}
        <aside className="card order-1 h-fit p-3 lg:order-none lg:max-h-[70vh] lg:overflow-y-auto">
          <h2 className="mb-2 px-1 text-sm font-semibold">Sản phẩm</h2>
          <div className="no-scrollbar flex gap-2 overflow-x-auto lg:grid">
            {products.map((p) => (
              <Link key={p.id} to={`/studio?product=${p.slug}`} preventScrollReset className={cn("flex w-40 shrink-0 items-center gap-2 rounded-xl p-2 lg:w-auto", selected?.id === p.id ? "bg-brand-50 ring-2 ring-brand-400" : "hover:bg-black/5")}>
                <img src={productImage(p.images)} alt="" className="size-12 rounded-lg object-cover" />
                <div className="min-w-0 text-xs"><div className="font-medium break-words">{p.name}</div><div className="text-brand-600">{vnd(p.finalPrice)}</div></div>
              </Link>
            ))}
            {!products.length && <p className="p-2 text-sm text-black/50">Chưa có sản phẩm hỗ trợ Studio (bật “Studio” trong admin).</p>}
          </div>
        </aside>

        {/* Khung thiết kế */}
        <div className="order-3 lg:order-none">
          <div
            ref={stage}
            className="@container relative mx-auto aspect-square w-full max-w-[600px] touch-none select-none overflow-hidden rounded-3xl bg-white shadow-inner ring-1 ring-black/10"
            onPointerMove={onPointerMove}
            onPointerUp={() => (drag.current = null)}
            onPointerDown={() => setActive(null)}
          >
            {bg && <img src={bg} alt="" className="pointer-events-none absolute inset-0 size-full object-cover" draggable={false} />}
            {/* Vùng in: ngoài khung làm mờ */}
            <div
              aria-hidden
              className={cn("pointer-events-none absolute rounded-lg border-2 border-dashed shadow-[0_0_0_9999px_rgba(255,255,255,.45)]", outside.length ? "border-red-500" : "border-brand-500/80")}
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
                  WebkitTextStroke: l.stroke ? `${l.scale * 100 / 16}cqw #fff` : undefined,
                  paintOrder: "stroke fill",
                }}
              >
                {l.type === "image" ? <img src={l.src} alt="" draggable={false} style={{ width: `${l.scale * 100}cqw` }} /> : l.text}
              </div>
            ))}
            {!layers.length && (
              <div className="pointer-events-none absolute inset-x-0 bottom-6 text-center text-sm text-black/40">Bấm Thêm chữ, Thêm ảnh hoặc Sticker để bắt đầu</div>
            )}
          </div>
        </div>

        {/* Công cụ */}
        {/* Trên mobile: "contents" để nút công cụ nằm trên khung, phần chỉnh sửa nằm dưới */}
        <aside className="contents lg:grid lg:h-fit lg:gap-4">
          <div className="card sticky top-[calc(var(--header-h)+0.5rem)] z-10 order-2 grid grid-cols-3 gap-2 p-2 sm:p-3 lg:static lg:order-none">
            <button className="btn-ghost w-full flex-col !gap-1 !rounded-2xl !px-1 !py-3 text-xs ring-1 ring-black/10" onClick={() => add({ type: "text", text: "Tên của bạn", font: "Pacifico", color: "#3a2c28", scale: 0.09, stroke: true })}>
              <Type className="size-5" />Thêm chữ
            </button>
            <button className="btn-ghost w-full flex-col !gap-1 !rounded-2xl !px-1 !py-3 text-xs ring-1 ring-black/10" onClick={() => fileRef.current?.click()}>
              <ImagePlus className="size-5" />Thêm ảnh
            </button>
            <details
              className="relative"
              onToggle={(e) => {
                // Màn hình thấp: kéo khung lên để bảng sticker không bị thanh điều hướng dưới đáy che
                const d = e.currentTarget;
                if (!d.open) return;
                const bar = d.parentElement!.getBoundingClientRect();
                if (bar.bottom + 230 > window.innerHeight - 72) {
                  const headerH = parseFloat(getComputedStyle(document.documentElement).getPropertyValue("--header-h")) || 0;
                  window.scrollBy({ top: bar.top - headerH - 8, behavior: "smooth" });
                }
              }}
            >
              <summary className="btn-ghost w-full cursor-pointer list-none flex-col !gap-1 !rounded-2xl !px-1 !py-3 text-xs ring-1 ring-black/10"><Smile className="size-5" />Sticker</summary>
              <div className="absolute right-0 z-10 mt-2 grid max-h-[calc(100dvh-var(--header-h)-10rem)] w-56 grid-cols-4 gap-1 overflow-y-auto rounded-2xl bg-white p-2 shadow-xl ring-1 ring-black/10">
                {STICKERS.map((s) => <button key={s} className="rounded-lg p-1 text-2xl hover:bg-black/5" onClick={(e) => { add({ type: "emoji", text: s, scale: 0.12 }); e.currentTarget.closest("details")?.removeAttribute("open"); }}>{s}</button>)}
              </div>
            </details>
            <input
              ref={fileRef}
              type="file"
              accept="image/*"
              className="hidden"
              onChange={(e) => {
                const f = e.target.files?.[0];
                if (!f) return;
                // thu nhỏ ảnh trước khi đưa vào khung để file thiết kế không quá nặng
                const img = new Image();
                img.onload = () => {
                  const max = 1200;
                  const s = Math.min(1, max / Math.max(img.width, img.height));
                  const c = document.createElement("canvas");
                  c.width = img.width * s;
                  c.height = img.height * s;
                  c.getContext("2d")!.drawImage(img, 0, 0, c.width, c.height);
                  const asset = uid();
                  originals.current.set(asset, { file: f, url: img.src }); // giữ ảnh gốc cho file in
                  add({ type: "image", src: c.toDataURL("image/jpeg", 0.9), scale: 0.5, asset });
                };
                img.onerror = () => { URL.revokeObjectURL(img.src); alert("Không đọc được ảnh này, thử ảnh JPG hoặc PNG nhé."); };
                img.src = URL.createObjectURL(f);
                e.target.value = "";
              }}
            />
          </div>

          {cur ? (
            <div className="card order-4 grid gap-3 p-4 text-sm lg:order-none">
              {cur.type === "text" && (
                <>
                  <input value={cur.text} onChange={(e) => update({ text: e.target.value.slice(0, 40) })} className="input" />
                  <div className="grid grid-cols-3 gap-1">
                    {FONTS.map((f) => (
                      <button key={f} onClick={() => update({ font: f })} className={cn("rounded-lg py-1.5 text-base ring-1", cur.font === f ? "ring-2 ring-brand-500" : "ring-black/10")} style={{ fontFamily: `"${f}"` }}>Abc</button>
                    ))}
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {COLORS.map((c) => <button key={c} onClick={() => update({ color: c })} aria-label={c} className={cn("size-7 rounded-full ring-2 ring-offset-1", cur.color === c ? "ring-brand-500" : "ring-black/10")} style={{ background: c }} />)}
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
                <button className="btn-ghost flex-1 ring-1 ring-black/10" onClick={() => setLayers((ls) => [...ls.filter((l) => l.id !== cur.id), cur])}><ArrowUp className="size-4" /> Lên trên</button>
                <button className="btn-ghost flex-1 text-red-600 ring-1 ring-red-200" onClick={() => { setLayers((ls) => ls.filter((l) => l.id !== cur.id)); setActive(null); }}><Trash2 className="size-4" /> Xoá</button>
              </div>
            </div>
          ) : (
            <div className="card order-4 p-4 text-sm text-black/50 lg:order-none">Chọn một lớp trong khung để chỉnh sửa.</div>
          )}

          <div className="card order-5 grid gap-2 p-4 lg:order-none">
            {selected && <div className="flex justify-between gap-3 text-sm"><span className="min-w-0">{selected.name}</span><b className="text-brand-600">{vnd(selected.finalPrice)}</b></div>}
            <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={share} onChange={(e) => setShare(e.target.checked)} className="accent-brand-500" /><Share2 className="size-4" /> Chia sẻ lên trang Cộng đồng</label>
            {outside.length > 0 && (
              <p className="flex gap-2 rounded-xl bg-red-50 p-2.5 text-xs text-red-700">
                <AlertTriangle className="size-4 shrink-0" />
                Có {outside.length} lớp nằm ngoài vùng in (viền đỏ). Kéo vào trong khung nét đứt hoặc thu nhỏ lại để in được đầy đủ.
              </p>
            )}
            <button className="btn-primary !py-3" disabled={!selected || !layers.length || working || outside.length > 0} onClick={() => saveDesign("cart")}>
              {working ? <Loader2 className="size-4 animate-spin" /> : <ShoppingBag className="size-4" />} Đặt in thiết kế này
            </button>
            <button className="btn-ghost ring-1 ring-black/10" disabled={!layers.length || working} onClick={() => saveDesign("download")}><Download className="size-4" /> Tải ảnh xem trước</button>
            {(saveFetcher.data?.error || cartFetcher.data?.errors) && <p className="text-xs text-red-600">{saveFetcher.data?.error || "Không thêm được vào giỏ, thử lại nhé."}</p>}
          </div>
        </aside>
      </div>
    </div>
  );
}
