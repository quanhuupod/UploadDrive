import { useEffect, useRef, useState } from "react";
import { ArrowDown, ArrowUp, ImagePlus, Loader2, Plus, Trash2 } from "lucide-react";
import { cn } from "~/lib/format";
import {
  DEFAULT_STICKER_SET, emptyData, FONTS, fontInfo, sanitizeTemplate, withDefaults,
  type Template, type TplLayer, type TplOption, type TplShape,
} from "~/lib/template";
import { composeMockup, drawTemplate, flatSize, loadFonts, loadImage, prepareAssets, type Area } from "~/lib/template-render";

const uid = (p: string) => p + Math.random().toString(36).slice(2, 7);
const r2 = (v: number) => Math.round(v * 100) / 100;
const TYPE_NAME: Record<TplLayer["type"], string> = { photo: "Ô ảnh khách", text: "Chữ", image: "Ảnh / khung cố định", sticker: "Sticker" };
const SHAPE_NAME: Record<TplShape, string> = { rect: "Chữ nhật", rounded: "Bo góc", circle: "Tròn / bầu dục" };

export function emptyTemplate(area: Area): Template {
  const w = 80;
  return {
    size: { w, h: r2((w * area.h) / area.w), bleed: 2 }, shape: "rect", bg: "#FFFFFF", options: [], styles: [],
    layers: [{ id: "photo", type: "photo", name: "Ảnh của khách", label: "Ảnh của bạn", req: true, shape: "rect", fit: "cover", ai: false, x: 0, y: 0, w: 100, h: 100 }],
  };
}

/**
 * Trình tạo mẫu in nhiều lớp (giống trình tạo mẫu của AI Photo Preview): khung in có kích thước thật,
 * các lớp xếp chồng (lớp trên cùng nằm trên), kéo để dời, kéo ô vuông góc phải dưới để đổi cỡ. Lưu JSON vào ô ẩn "template".
 */
export function TemplateBuilder({ tpl, setTpl, image, area, aiOn }: {
  tpl: Template; setTpl: React.Dispatch<React.SetStateAction<Template>>; image: string; area: Area; aiOn: boolean;
}) {
  const [sel, setSel] = useState<string | null>(tpl.layers.at(-1)?.id ?? null);
  const [testPhoto, setTestPhoto] = useState("");
  const [testO, setTestO] = useState<Record<string, string>>({});
  const cv = useRef<HTMLCanvasElement>(null);
  const mk = useRef<HTMLCanvasElement>(null);
  const stage = useRef<HTMLDivElement>(null);
  const L = tpl.layers.find((l) => l.id === sel) || null;
  const W0 = tpl.size.w + 2 * tpl.size.bleed, H0 = tpl.size.h + 2 * tpl.size.bleed;
  const bx = (tpl.size.bleed / W0) * 100, by = (tpl.size.bleed / H0) * 100;

  const set = (fn: (t: Template) => Template) => setTpl((t) => fn(structuredClone(t)));
  const setL = (patch: Partial<TplLayer>) => set((t) => ({ ...t, layers: t.layers.map((l) => (l.id === sel ? ({ ...l, ...patch } as TplLayer) : l)) }));

  // Vẽ lại khung in + ảnh xem trước trên sản phẩm
  useEffect(() => {
    let alive = true;
    const t = setTimeout(async () => {
      const raw = sanitizeTemplate(tpl);
      if (!raw || !cv.current) return;
      // ảnh thử hiện cả trong ô AI (bản thật là ảnh AI vẽ lại)
      const clean = { ...raw, layers: raw.layers.map((l) => (l.type === "photo" ? { ...l, ai: false } : l)) };
      const d = withDefaults(clean, { ...emptyData(), o: testO, u: testPhoto ? Object.fromEntries(clean.layers.filter((l) => l.type === "photo").map((l) => [l.id, testPhoto])) : {} });
      const assets = await prepareAssets(clean, d);
      const { W, H, B } = flatSize(clean, 900);
      const c = cv.current;
      if (!alive || !c) return;
      c.width = W;
      c.height = H;
      const g = c.getContext("2d")!;
      g.fillStyle = "#fff";
      g.fillRect(0, 0, W, H);
      drawTemplate(g, clean, d, assets, W, H, { placeholders: "all" });
      if (mk.current) {
        const mock = image ? await loadImage(image) : null;
        if (alive && mk.current) composeMockup(mk.current, c, clean, B, mock, mock ? area : null, 520);
      }
    }, 60);
    return () => { alive = false; clearTimeout(t); };
  }, [tpl, testPhoto, testO, image, area.x, area.y, area.w, area.h]);
  useEffect(() => { loadFonts(FONTS.map((f) => f.family)); }, []);

  // Kéo lớp để dời, kéo góc để đổi cỡ (đơn vị %)
  const drag = useRef<{ id: string; mode: "move" | "size"; sx: number; sy: number; l: TplLayer } | null>(null);
  const down = (e: React.PointerEvent, id: string, mode: "move" | "size") => {
    e.stopPropagation();
    e.preventDefault();
    (e.target as HTMLElement).setPointerCapture(e.pointerId);
    setSel(id);
    drag.current = { id, mode, sx: e.clientX, sy: e.clientY, l: { ...tpl.layers.find((l) => l.id === id)! } };
  };
  const move = (e: React.PointerEvent) => {
    const d = drag.current;
    if (!d || !stage.current) return;
    const r = stage.current.getBoundingClientRect();
    const dx = ((e.clientX - d.sx) / r.width) * 100, dy = ((e.clientY - d.sy) / r.height) * 100;
    set((t) => ({
      ...t,
      layers: t.layers.map((l) => l.id !== d.id ? l : d.mode === "move"
        ? { ...l, x: r2(Math.min(150, Math.max(-50, d.l.x + dx))), y: r2(Math.min(150, Math.max(-50, d.l.y + dy))) }
        : { ...l, w: r2(Math.min(200, Math.max(2, d.l.w + dx))), h: r2(Math.min(200, Math.max(2, d.l.h + dy))) }),
    }));
  };

  const add = (type: TplLayer["type"]) => {
    const id = uid(type[0]);
    const base = { id, name: TYPE_NAME[type] };
    const l: TplLayer =
      type === "photo" ? { ...base, type, label: "Ảnh của bạn", req: true, shape: "rect", fit: "cover", ai: false, x: 10, y: 10, w: 80, h: 60 }
      : type === "text" ? { ...base, type, label: "Tên / lời chúc", def: "", max: 30, req: false, font: "Pacifico", color: "#2E3A59", stroke: "#FFFFFF", sw: 8, size: 12, align: "center", curve: 0, pick: false, fonts: [], x: 8, y: 76, w: 84, h: 16 }
      : type === "sticker" ? { ...base, type, label: "Chọn sticker", req: false, stickers: DEFAULT_STICKER_SET, x: 72, y: 6, w: 22, h: 22 }
      : { ...base, type, url: "", x: 0, y: 0, w: 100, h: 100 };
    set((t) => ({ ...t, layers: [...t.layers, l] }));
    setSel(id);
  };
  const reorder = (id: string, dir: 1 | -1) => set((t) => {
    const i = t.layers.findIndex((l) => l.id === id), j = i + dir;
    if (j < 0 || j >= t.layers.length) return t;
    [t.layers[i], t.layers[j]] = [t.layers[j], t.layers[i]];
    return t;
  });
  const remove = (id: string) => { set((t) => ({ ...t, layers: t.layers.filter((l) => l.id !== id) })); setSel(null); };

  const areaRatio = area.w / area.h, tplRatio = tpl.size.w / tpl.size.h;
  const mismatch = Math.abs(areaRatio / tplRatio - 1) > 0.03;

  return (
    <div className="card grid gap-4 p-4">
      <div>
        <span className="font-semibold">Mẫu cá nhân hoá</span>
        <p className="text-xs text-black/65">
          Khung in có kích thước thật (mm) gồm nhiều lớp xếp chồng: ô ảnh khách tải lên (ảnh luôn bị cắt gọn trong ô), ô chữ (chữ tự co cho vừa ô),
          sticker, và ảnh/khung cố định. Khách chỉ điền nội dung, không kéo được lớp. File in xuất đúng khung này ở 300 dpi.
        </p>
      </div>

      {/* Thanh kích thước */}
      <div className="grid grid-cols-2 gap-2 text-xs sm:grid-cols-6">
        {(["w", "h", "bleed"] as const).map((k) => (
          <label key={k}><span className="mb-0.5 block text-black/75">{k === "w" ? "Rộng (mm)" : k === "h" ? "Cao (mm)" : "Lề tràn (mm)"}</span>
            <input type="number" step="0.1" min={k === "bleed" ? 0 : 10} value={tpl.size[k]} className="input !px-2 !py-1.5"
              onChange={(e) => set((t) => ({ ...t, size: { ...t.size, [k]: Number(e.target.value) || 0 } }))} />
          </label>
        ))}
        <label><span className="mb-0.5 block text-black/75">Đường cắt</span>
          <select value={tpl.shape} onChange={(e) => set((t) => ({ ...t, shape: e.target.value as TplShape }))} className="input !px-2 !py-1.5">
            {(Object.keys(SHAPE_NAME) as TplShape[]).map((s) => <option key={s} value={s}>{SHAPE_NAME[s]}</option>)}
          </select>
        </label>
        <label><span className="mb-0.5 block text-black/75">Màu nền</span>
          <input type="color" value={tpl.bg || "#FFFFFF"} onChange={(e) => set((t) => ({ ...t, bg: e.target.value.toUpperCase() }))} className="h-[34px] w-full cursor-pointer rounded-xl border border-line bg-white px-1" />
        </label>
        <label className="flex items-end gap-1.5 pb-2"><input type="checkbox" checked={!tpl.bg} onChange={(e) => set((t) => ({ ...t, bg: e.target.checked ? "" : "#FFFFFF" }))} className="accent-brand-500" /> Nền trong suốt</label>
      </div>
      {mismatch && (
        <p className="flex flex-wrap items-center gap-2 rounded-xl bg-amber-50 px-3 py-2 text-xs text-amber-800">
          Tỉ lệ khung in ({r2(tplRatio)}) khác tỉ lệ vùng in trên ảnh sản phẩm ({r2(areaRatio)}) — ảnh xem trước sẽ bị cắt bớt.
          <button type="button" className="font-bold underline" onClick={() => set((t) => ({ ...t, size: { ...t.size, h: r2(t.size.w / areaRatio) } }))}>Khớp chiều cao theo vùng in</button>
        </p>
      )}

      <div className="grid gap-4 lg:grid-cols-[minmax(0,1fr)_300px]">
        {/* Khung in */}
        <div className="grid content-start gap-2">
          <div className="rounded-2xl bg-[repeating-conic-gradient(#eef0f5_0_25%,#fff_0_50%)] bg-[length:16px_16px] p-3">
            <div ref={stage} className="relative mx-auto touch-none select-none" style={{ aspectRatio: `${W0} / ${H0}`, width: `min(100%, ${Math.round((520 * W0) / H0)}px)` }}
              onPointerMove={move} onPointerUp={() => (drag.current = null)} onPointerDown={() => setSel(null)}>
              <canvas ref={cv} className="absolute inset-0 size-full" />
              {/* lề tràn + đường cắt */}
              <div className="pointer-events-none absolute border-2 border-dashed border-red-500/70" style={{ left: `${bx}%`, top: `${by}%`, right: `${bx}%`, bottom: `${by}%`, borderRadius: tpl.shape === "circle" ? "50%" : tpl.shape === "rounded" ? "8%" : 0 }} />
              {tpl.layers.map((l) => (
                <div key={l.id} onPointerDown={(e) => down(e, l.id, "move")}
                  className={cn("absolute cursor-move", l.id === sel ? "z-10 outline outline-2 outline-brand-600" : "outline outline-1 outline-dashed outline-black/25 hover:outline-brand-400")}
                  style={{ left: `${l.x}%`, top: `${l.y}%`, width: `${l.w}%`, height: `${l.h}%` }}>
                  {l.id === sel && (
                    <>
                      <span className="pointer-events-none absolute -top-5 left-0 whitespace-nowrap rounded bg-brand-600 px-1.5 py-0.5 text-[10px] font-bold text-white">{l.name || TYPE_NAME[l.type]}</span>
                      <span onPointerDown={(e) => down(e, l.id, "size")} className="absolute -bottom-1.5 -right-1.5 size-3.5 cursor-nwse-resize rounded-sm border-2 border-white bg-brand-600 shadow" />
                    </>
                  )}
                </div>
              ))}
            </div>
          </div>
          <p className="text-xs text-black/65"><span className="inline-block w-5 border-t-2 border-dashed border-red-500/70 align-middle" /> đường cắt (phần ngoài là lề tràn, bị cắt bỏ) · kéo lớp để dời, kéo ô vuông góc phải dưới để đổi cỡ.</p>
          <div className="flex flex-wrap items-center gap-3 text-xs">
            <label className="flex items-center gap-2">Ảnh thử cho ô ảnh khách:
              <input type="file" accept="image/*" className="text-xs" onChange={(e) => { const f = e.target.files?.[0]; setTestPhoto(f ? URL.createObjectURL(f) : ""); }} />
            </label>
            {tpl.options.map((o) => (
              <label key={o.id} className="flex items-center gap-1">{o.label}
                <select className="input !w-auto !px-2 !py-1 text-xs" value={testO[o.id] || ""} onChange={(e) => setTestO((x) => ({ ...x, [o.id]: e.target.value }))}>
                  {o.values.map((v) => <option key={v.v} value={v.v}>{v.label}</option>)}
                </select>
              </label>
            ))}
          </div>
          {image && (
            <div>
              <span className="mb-1 block text-xs font-semibold text-black/75">Xem trên ảnh sản phẩm (đặt vào vùng in bên dưới)</span>
              <canvas ref={mk} className="w-full max-w-[260px] rounded-xl ring-1 ring-line" />
            </div>
          )}
        </div>

        {/* Các lớp + thuộc tính */}
        <div className="grid content-start gap-3">
          <div className="flex flex-wrap gap-1.5">
            {(["photo", "text", "sticker", "image"] as const).map((t) => (
              <button type="button" key={t} onClick={() => add(t)} className="btn-outline !px-2.5 !py-1 text-xs"><Plus className="size-3.5" />{TYPE_NAME[t]}</button>
            ))}
          </div>
          <div>
            <span className="text-xs font-semibold text-black/75">Các lớp <span className="font-normal">(trên cùng = nằm trên)</span></span>
            <ul className="mt-1 grid gap-1">
              {tpl.layers.slice().reverse().map((l) => (
                <li key={l.id} className={cn("flex items-center gap-1 rounded-lg px-2 py-1 text-sm", l.id === sel ? "bg-brand-50 ring-1 ring-brand-300" : "bg-black/[.03]")}>
                  <button type="button" onClick={() => setSel(l.id)} className="min-w-0 flex-1 truncate text-left">
                    {l.name || TYPE_NAME[l.type]} <span className="text-[10px] text-black/60">· {TYPE_NAME[l.type]}</span>
                  </button>
                  <button type="button" onClick={() => reorder(l.id, 1)} aria-label="Lên trên" className="p-0.5 text-black/65 hover:text-ink"><ArrowUp className="size-3.5" /></button>
                  <button type="button" onClick={() => reorder(l.id, -1)} aria-label="Xuống dưới" className="p-0.5 text-black/65 hover:text-ink"><ArrowDown className="size-3.5" /></button>
                  <button type="button" onClick={() => remove(l.id)} aria-label="Xoá lớp" className="p-0.5 text-red-600"><Trash2 className="size-3.5" /></button>
                </li>
              ))}
              {!tpl.layers.length && <li className="text-xs text-black/60">Chưa có lớp nào.</li>}
            </ul>
          </div>
          {L ? <LayerProps L={L} tpl={tpl} setL={setL} aiOn={aiOn} /> : <p className="text-xs text-black/65">Chọn một lớp để chỉnh.</p>}
        </div>
      </div>

      <OptionsEditor options={tpl.options} onChange={(options) => set((t) => ({ ...t, options }))} />
    </div>
  );
}

function F({ label, children, className }: { label: string; children: React.ReactNode; className?: string }) {
  return <label className={cn("grid gap-0.5 text-xs", className)}><span className="text-black/75">{label}</span>{children}</label>;
}
const inp = "input !px-2 !py-1.5 text-xs";

function LayerProps({ L, tpl, setL, aiOn }: { L: TplLayer; tpl: Template; setL: (p: Partial<TplLayer>) => void; aiOn: boolean }) {
  const n = (k: string, v: string) => setL({ [k]: Number(v) || 0 } as Partial<TplLayer>);
  const [up, setUp] = useState(false);
  const [err, setErr] = useState("");
  const showOpt = tpl.options.find((o) => o.id === L.show?.o);
  return (
    <div className="grid gap-2 rounded-xl bg-black/[.03] p-3">
      <F label="Tên lớp (chỉ admin thấy)"><input value={L.name} onChange={(e) => setL({ name: e.target.value })} className={inp} /></F>
      <div className="grid grid-cols-4 gap-1.5">
        {(["x", "y", "w", "h"] as const).map((k) => (
          <F key={k} label={{ x: "Trái %", y: "Trên %", w: "Rộng %", h: "Cao %" }[k]}><input type="number" step="0.1" value={L[k]} onChange={(e) => n(k, e.target.value)} className={inp} /></F>
        ))}
      </div>
      {L.type === "image" && (
        <div className="grid gap-1.5">
          <div className="flex items-center gap-2">
            {L.url ? <img src={L.url} alt="" className="size-12 rounded-lg object-contain ring-1 ring-line" /> : <span className="grid size-12 place-items-center rounded-lg bg-white text-black/50 ring-1 ring-line"><ImagePlus className="size-5" /></span>}
            <label className="btn-outline cursor-pointer !px-3 !py-1 text-xs">
              {up ? <Loader2 className="size-3.5 animate-spin" /> : null} {L.url ? "Đổi ảnh" : "Tải ảnh lên"}
              <input type="file" accept="image/png,image/jpeg,image/webp" className="hidden" onChange={async (e) => {
                const file = e.target.files?.[0];
                if (!file) return;
                setUp(true); setErr("");
                const fd = new FormData();
                fd.set("file", file);
                fd.set("folder", "templates");
                const res = await fetch("/api/upload", { method: "POST", body: fd });
                const j = (await res.json().catch(() => ({}))) as { url?: string; error?: string };
                setUp(false);
                if (j.url) setL({ url: j.url }); else setErr(j.error || "Không tải được ảnh");
              }} />
            </label>
          </div>
          <p className="text-[11px] text-black/65">Ảnh nền, khung viền, hoạ tiết… Dùng PNG trong suốt để đặt khung đè lên ảnh khách.</p>
          {err && <p className="text-xs text-red-600">{err}</p>}
        </div>
      )}
      {L.type === "photo" && (
        <>
          <F label="Nhãn ô tải ảnh cho khách"><input value={L.label} onChange={(e) => setL({ label: e.target.value })} className={inp} /></F>
          <div className="grid grid-cols-2 gap-1.5">
            <F label="Hình ô"><select value={L.shape} onChange={(e) => setL({ shape: e.target.value as TplShape })} className={inp}>{(Object.keys(SHAPE_NAME) as TplShape[]).map((s) => <option key={s} value={s}>{SHAPE_NAME[s]}</option>)}</select></F>
            <F label="Ảnh trong ô"><select value={L.fit} onChange={(e) => setL({ fit: e.target.value as "cover" | "contain" })} className={inp}><option value="cover">Phủ kín ô</option><option value="contain">Vừa khít (không cắt)</option></select></F>
          </div>
          <label className="flex items-center gap-1.5 text-xs"><input type="checkbox" checked={L.req} onChange={(e) => setL({ req: e.target.checked })} className="accent-brand-500" /> Bắt buộc tải ảnh</label>
          <label className="flex items-start gap-1.5 rounded-lg bg-sky-50 p-2 text-xs ring-1 ring-sky-100">
            <input type="checkbox" checked={L.ai} onChange={(e) => setL({ ai: e.target.checked })} className="mt-0.5 accent-brand-500" />
            <span><b>AI vẽ lại ảnh này</b> — khách bấm "Vẽ bằng AI", AI vẽ lại theo kiểu vẽ đã chọn, ảnh vẽ xong đặt vào ô. Khách phải tạo ảnh xem thử trước khi thêm vào giỏ.
              {!aiOn && <span className="mt-1 block text-amber-700">Shop chưa bật AI (vào mục “AI vẽ ảnh” trong admin) — ô này tạm dùng như ô ảnh thường.</span>}</span>
          </label>
        </>
      )}
      {L.type === "text" && (
        <>
          <F label="Nhãn ô nhập cho khách"><input value={L.label} onChange={(e) => setL({ label: e.target.value })} className={inp} /></F>
          <div className="grid grid-cols-[1fr_70px] gap-1.5">
            <F label="Chữ mặc định (khách để trống sẽ in)"><input value={L.def} onChange={(e) => setL({ def: e.target.value })} className={inp} /></F>
            <F label="Tối đa"><input type="number" min={1} max={80} value={L.max} onChange={(e) => n("max", e.target.value)} className={inp} /></F>
          </div>
          <F label="Font">
            <select value={L.font} onChange={(e) => setL({ font: e.target.value, fonts: L.pick ? [...new Set([e.target.value, ...L.fonts])] : [] })} className={inp} style={{ fontFamily: `"${L.font}"`, fontWeight: fontInfo(L.font).weight }}>
              {FONTS.map((f) => <option key={f.family} value={f.family}>{f.name}</option>)}
            </select>
          </F>
          <div className="grid grid-cols-4 gap-1.5">
            <F label="Màu chữ"><input type="color" value={L.color} onChange={(e) => setL({ color: e.target.value.toUpperCase() })} className="h-[30px] w-full rounded-lg border border-line" /></F>
            <F label="Màu viền"><input type="color" value={L.stroke} onChange={(e) => setL({ stroke: e.target.value.toUpperCase() })} className="h-[30px] w-full rounded-lg border border-line" /></F>
            <F label="Viền %"><input type="number" min={0} max={30} step="0.5" value={L.sw} onChange={(e) => n("sw", e.target.value)} className={inp} /></F>
            <F label="Cỡ %"><input type="number" min={1} max={50} step="0.5" value={L.size} onChange={(e) => n("size", e.target.value)} className={inp} /></F>
          </div>
          <div className="grid grid-cols-2 gap-1.5">
            <F label="Căn"><select value={L.align} onChange={(e) => setL({ align: e.target.value as "left" })} className={inp}><option value="left">Trái</option><option value="center">Giữa</option><option value="right">Phải</option></select></F>
            <F label="Uốn cong (độ, âm = cong xuống)"><input type="number" min={-300} max={300} step="5" value={L.curve} onChange={(e) => n("curve", e.target.value)} className={inp} /></F>
          </div>
          <p className="text-[11px] text-black/65">Cỡ chữ tính theo % bề ngang khung in; chữ dài tự co cho vừa ô.</p>
          <label className="flex items-center gap-1.5 text-xs"><input type="checkbox" checked={L.req} onChange={(e) => setL({ req: e.target.checked })} className="accent-brand-500" /> Bắt buộc nhập (khi không có chữ mặc định)</label>
          <label className="flex items-center gap-1.5 text-xs"><input type="checkbox" checked={L.pick} onChange={(e) => setL({ pick: e.target.checked, fonts: e.target.checked ? [L.font] : [] })} className="accent-brand-500" /> Cho khách chọn kiểu chữ</label>
          {L.pick && (
            <div className="grid max-h-48 grid-cols-1 gap-0.5 overflow-y-auto rounded-lg bg-white p-2 ring-1 ring-line">
              {FONTS.map((f) => (
                <label key={f.family} className="flex items-center gap-2 text-sm">
                  <input type="checkbox" disabled={f.family === L.font} checked={L.fonts.includes(f.family)} className="accent-brand-500"
                    onChange={(e) => setL({ fonts: e.target.checked ? [...L.fonts, f.family] : L.fonts.filter((x) => x !== f.family) })} />
                  <span style={{ fontFamily: `"${f.family}"`, fontWeight: f.weight }}>{f.name}</span>
                </label>
              ))}
            </div>
          )}
        </>
      )}
      {L.type === "sticker" && (
        <>
          <F label="Nhãn cho khách"><input value={L.label} onChange={(e) => setL({ label: e.target.value })} className={inp} /></F>
          <F label="Danh sách sticker (cách nhau dấu cách)">
            <input value={L.stickers.join(" ")} onChange={(e) => setL({ stickers: e.target.value.split(/[\s,]+/).filter(Boolean) })} className={cn(inp, "text-base")} />
          </F>
          <label className="flex items-center gap-1.5 text-xs"><input type="checkbox" checked={L.req} onChange={(e) => setL({ req: e.target.checked })} className="accent-brand-500" /> Bắt buộc chọn</label>
        </>
      )}
      {tpl.options.length > 0 && (
        <div className="grid gap-1 border-t border-line pt-2">
          <F label="Chỉ hiện khi khách chọn">
            <select value={L.show?.o || ""} onChange={(e) => setL({ show: e.target.value ? { o: e.target.value, v: [] } : undefined })} className={inp}>
              <option value="">— luôn hiện —</option>
              {tpl.options.map((o) => <option key={o.id} value={o.id}>{o.label}</option>)}
            </select>
          </F>
          {showOpt && (
            <div className="flex flex-wrap gap-x-3 gap-y-1 text-xs">
              {showOpt.values.map((v) => (
                <label key={v.v} className="flex items-center gap-1">
                  <input type="checkbox" checked={L.show!.v.includes(v.v)} className="accent-brand-500"
                    onChange={(e) => setL({ show: { o: showOpt.id, v: e.target.checked ? [...L.show!.v, v.v] : L.show!.v.filter((x) => x !== v.v) } })} />{v.label}
                </label>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

const slug = (s: string) => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/đ/gi, "d").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 24) || "v";

/** Tuỳ chọn cho khách (VD: Số người, Màu nền) — lớp có thể chỉ hiện với một số lựa chọn. */
function OptionsEditor({ options, onChange }: { options: TplOption[]; onChange: (o: TplOption[]) => void }) {
  const fmt = (o: TplOption) => o.values.map((v) => v.label + (v.prompt ? ` | ${v.prompt}` : "")).join("\n");
  const [text, setText] = useState<Record<string, string>>(() => Object.fromEntries(options.map((o) => [o.id, fmt(o)])));
  const parse = (raw: string) => {
    const seen = new Set<string>();
    return raw.split("\n").map((x) => x.trim()).filter(Boolean).map((line) => {
      const [label, ...rest] = line.split("|");
      const name = label.trim() || "Lựa chọn";
      let v = slug(name), k = 2;
      while (seen.has(v)) v = `${slug(name)}-${k++}`;
      seen.add(v);
      const prompt = rest.join("|").trim();
      return prompt ? { v, label: name, prompt } : { v, label: name };
    }).slice(0, 30);
  };
  const upd = (i: number, patch: Partial<TplOption>) => onChange(options.map((o, k) => (k === i ? { ...o, ...patch } : o)));
  return (
    <div className="grid gap-2 border-t border-line pt-3">
      <div className="flex items-center justify-between gap-2">
        <div>
          <span className="text-sm font-semibold">Tuỳ chọn cho khách</span>
          <p className="text-xs text-black/65">VD "Số người" — mỗi dòng một lựa chọn, dạng <code>Nhãn | phần thêm vào prompt AI</code> (phần prompt có thể bỏ trống). Lớp có thể chỉ hiện khi khách chọn một số lựa chọn.</p>
        </div>
        <button type="button" className="btn-outline shrink-0 !px-3 !py-1 text-xs" onClick={() => {
          const id = uid("o");
          setText((t) => ({ ...t, [id]: "Lựa chọn 1\nLựa chọn 2" }));
          onChange([...options, { id, label: "Tuỳ chọn", ui: "buttons", values: parse("Lựa chọn 1\nLựa chọn 2") }]);
        }}><Plus className="size-3.5" /> Thêm tuỳ chọn</button>
      </div>
      {options.map((o, i) => (
        <div key={o.id} className="grid gap-2 rounded-xl bg-black/[.03] p-3 sm:grid-cols-[1fr_130px_1.4fr_auto]">
          <F label="Tên tuỳ chọn"><input value={o.label} onChange={(e) => upd(i, { label: e.target.value })} className={inp} /></F>
          <F label="Kiểu"><select value={o.ui} onChange={(e) => upd(i, { ui: e.target.value as "select" })} className={inp}><option value="buttons">Nút bấm</option><option value="select">Danh sách</option></select></F>
          <F label="Các lựa chọn (mỗi dòng: Nhãn | prompt thêm)">
            <textarea rows={3} value={text[o.id] ?? fmt(o)} className={inp}
              onChange={(e) => { const raw = e.target.value; setText((t) => ({ ...t, [o.id]: raw })); const values = parse(raw); if (values.length) upd(i, { values }); }} />
          </F>
          <button type="button" onClick={() => onChange(options.filter((_, k) => k !== i))} aria-label="Xoá tuỳ chọn" className="self-start p-1 text-red-600"><Trash2 className="size-4" /></button>
        </div>
      ))}
    </div>
  );
}
