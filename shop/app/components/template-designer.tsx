import { useCallback, useEffect, useImperativeHandle, useRef, useState, type Ref } from "react";
import { ImagePlus, Loader2, Sparkles, Wand2, Minus, MoveDown, MoveLeft, MoveRight, MoveUp, Plus, RotateCcw, RotateCw, SlidersHorizontal, X, ZoomIn, ZoomOut } from "lucide-react";
import { cn } from "~/lib/format";
import {
  clampT, fontInfo, fontOf, fontShort, inputLayers, isToken, photoSrc, printSizePx, T0, visibleLayer, withDefaults,
  type DesignData, type PhotoT, type Template, type TplPhoto,
} from "~/lib/template";
import { boxOf, canvasBlob, composeMockup, drawTemplate, flatSize, loadFonts, loadImage, prepareAssets, type Area } from "~/lib/template-render";

export type DesignerHandle = {
  /** Dựng ảnh xem trước + file in 300 dpi, tải lên server, trả về URL ảnh xem trước để gắn vào giỏ. */
  upload: (productId: number) => Promise<string>;
  /** Ảnh xem trước hiện tại (data URL). */
  snapshot: (size?: number) => Promise<string>;
};

/** Dựng ảnh xem trước (ảnh sản phẩm + khung in đặt vào vùng in) lên canvas mới. */
async function renderPreview(tpl: Template, d: DesignData, image: string, area: Area, size: number, placeholders: boolean) {
  const full = withDefaults(tpl, d);
  const [assets, mock] = await Promise.all([prepareAssets(tpl, full), image ? loadImage(image) : null]);
  const { W, H, B } = flatSize(tpl, Math.max(900, size * 1.4));
  const flat = document.createElement("canvas");
  flat.width = W;
  flat.height = H;
  drawTemplate(flat.getContext("2d")!, tpl, full, assets, W, H, { placeholders });
  const out = document.createElement("canvas");
  const geo = composeMockup(out, flat, tpl, B, mock, mock ? area : null, size);
  return { out, geo, W, H };
}

/** Ảnh xem trước trực tiếp (canvas), cập nhật theo những gì khách điền. Chạm vào để mở "Chỉnh ảnh". */
export function TemplatePreview({ tpl, data, image, area, onTap, ref }: {
  tpl: Template; data: DesignData; image: string; area: Area; onTap?: () => void; ref?: Ref<DesignerHandle>;
}) {
  const cv = useRef<HTMLCanvasElement>(null);
  const [busy, setBusy] = useState(true);
  const seq = useRef(0);
  const sig = JSON.stringify(data);
  useEffect(() => {
    const n = ++seq.current;
    const t = setTimeout(async () => {
      const r = await renderPreview(tpl, data, image, area, 1000, true);
      const c = cv.current;
      if (n !== seq.current || !c) return;
      c.width = r.out.width;
      c.height = r.out.height;
      c.getContext("2d")!.drawImage(r.out, 0, 0);
      setBusy(false);
    }, 30);
    return () => clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [tpl, sig, image, area.x, area.y, area.w, area.h]);

  useImperativeHandle(ref, () => ({
    async snapshot(size = 640) {
      const r = await renderPreview(tpl, data, image, area, size, false);
      return r.out.toDataURL("image/jpeg", 0.88);
    },
    async upload(productId: number) {
      const full = withDefaults(tpl, data);
      const mock = await renderPreview(tpl, full, image, area, 1000, false);
      // File in: cả khung in kể cả lề tràn, 300 dpi, nền trong suốt nếu mẫu không có màu nền
      const { W, H } = printSizePx(tpl);
      const pc = document.createElement("canvas");
      pc.width = W;
      pc.height = H;
      drawTemplate(pc.getContext("2d")!, tpl, full, await prepareAssets(tpl, full), W, H, {});
      const fd = new FormData();
      fd.set("mockup", new File([await canvasBlob(mock.out)], "mockup.png", { type: "image/png" }));
      fd.set("print", new File([await canvasBlob(pc)], "print.png", { type: "image/png" }));
      fd.set("printSize", `${W}x${H}`);
      for (const u of Object.values(full.u)) fd.append("assetUrl", u);
      for (const t of Object.values(full.a || {})) if (isToken(t)) fd.append("aiToken", t);
      // lưu kèm mẫu lúc đặt để admin dựng lại file in bằng ảnh AI gốc
      fd.set("layers", JSON.stringify([{ kind: "template", tpl, data: full }]));
      fd.set("productId", String(productId));
      const res = await fetch("/api/design", { method: "POST", body: fd });
      const json = (await res.json().catch(() => ({}))) as { url?: string; error?: string };
      if (!res.ok || !json.url) throw new Error(json.error || "Không lưu được ảnh xem trước");
      return json.url;
    },
  }));

  const canEdit = inputLayers(tpl).some((l) => l.type === "photo" && photoSrc(l, data));
  return (
    <div className="relative">
      <canvas
        ref={cv}
        onClick={canEdit ? onTap : undefined}
        className={cn("block aspect-square w-full rounded-3xl bg-brand-50 object-contain", canEdit && "cursor-pointer")}
        aria-label="Ảnh xem trước trên sản phẩm"
      />
      {busy && <Loader2 className="absolute inset-0 m-auto size-6 animate-spin text-brand-500" />}
      <span className="pointer-events-none absolute left-3 top-3 rounded-full bg-white/90 px-2.5 py-1 text-[11px] font-semibold text-brand-600 shadow-sm">Bản xem trước của bạn</span>
      {canEdit && (
        <button type="button" onClick={onTap} className="absolute bottom-3 right-3 flex items-center gap-1.5 rounded-full bg-white/95 px-3 py-1.5 text-xs font-bold text-ink shadow ring-1 ring-black/5">
          <SlidersHorizontal className="size-3.5" /> Chỉnh ảnh
        </button>
      )}
    </div>
  );
}

/** Các ô khách điền, theo mẫu: tuỳ chọn → ảnh → chữ (kèm chọn kiểu chữ) → sticker. */
export type AiInfo = { left: number; limit: number; productId: number };

export function TemplateInputs({ tpl, data, setData, errors, onEdit, maxMb = 8, ai }: {
  tpl: Template; data: DesignData; setData: (fn: (d: DesignData) => DesignData) => void;
  errors?: Record<string, string>; onEdit: (id: string) => void; maxMb?: number; ai?: AiInfo | null;
}) {
  const [left, setLeft] = useState(ai?.left ?? -1);
  const full = withDefaults(tpl, data);
  const ls = inputLayers(tpl).filter((l) => visibleLayer(l, full.o));
  const pickFonts = [...new Set(ls.flatMap((l) => (l.type === "text" && l.pick ? l.fonts : [])))];
  useEffect(() => { loadFonts(pickFonts); }, [pickFonts.join()]);
  const err = (id: string) => errors?.[id] && <p className="mt-1 text-xs text-red-600">{errors[id]}</p>;
  const req = (on: boolean) => on && <span className="text-brand-500"> *</span>;
  return (
    <>
      {tpl.options.map((op) => (
        <div key={op.id}>
          <label className="label" htmlFor={`tpl-o-${op.id}`}>{op.label}</label>
          {op.ui === "buttons" ? (
            <div className="flex flex-wrap gap-2">
              {op.values.map((v) => (
                <button type="button" key={v.v} aria-pressed={full.o[op.id] === v.v} onClick={() => setData((d) => ({ ...d, o: { ...d.o, [op.id]: v.v } }))}
                  className={cn("rounded-full px-4 py-2 text-sm ring-1", full.o[op.id] === v.v ? "bg-brand-500 font-semibold text-ink ring-brand-500" : "bg-white ring-black/10")}>{v.label}</button>
              ))}
            </div>
          ) : (
            <select id={`tpl-o-${op.id}`} value={full.o[op.id]} onChange={(e) => setData((d) => ({ ...d, o: { ...d.o, [op.id]: e.target.value } }))} className="input">
              {op.values.map((v) => <option key={v.v} value={v.v}>{v.label}</option>)}
            </select>
          )}
        </div>
      ))}
      {ls.filter((l): l is TplPhoto => l.type === "photo").map((l) => (
        <div key={l.id} data-tpl-field={l.id}>
          <span className="label">{l.label}{req(l.req || l.ai)}</span>
          <PhotoPicker
            value={data.u[l.id] || ""} maxMb={maxMb} canEdit={!!photoSrc(l, data)}
            sub={l.ai ? `Ảnh rõ mặt, đủ sáng · tối đa ${maxMb}MB` : undefined}
            // ảnh mới → phải vẽ AI lại
            onChange={(url) => setData((d) => ({ ...d, u: { ...d.u, [l.id]: url }, ut: { ...d.ut, [l.id]: T0() }, a: { ...d.a, [l.id]: "" } }))}
            onEdit={() => onEdit(l.id)}
          />
          {l.ai && ai && (
            <AiDraw tpl={tpl} layer={l} data={data} setData={setData} productId={ai.productId} left={left} setLeft={setLeft} limit={ai.limit} />
          )}
          {err(l.id)}
        </div>
      ))}
      {ls.map((l) => l.type === "text" && (
        <div key={l.id} data-tpl-field={l.id}>
          <label className="label" htmlFor={`tpl-t-${l.id}`}>{l.label}{req(l.req && !l.def)}</label>
          <input
            id={`tpl-t-${l.id}`} value={data.t[l.id] || ""} maxLength={l.max} placeholder={l.def || "Nhập nội dung in lên sản phẩm"}
            onChange={(e) => { const v = e.target.value; setData((d) => ({ ...d, t: { ...d.t, [l.id]: v } })); }}
            className="input"
          />
          <p className="mt-1 flex justify-between gap-2 text-xs text-black/65">
            <span>{l.def ? `Để trống sẽ in: ${l.def}` : ""}</span>
            <span>{(data.t[l.id] || "").length}/{l.max}</span>
          </p>
          {l.pick && l.fonts.length > 1 && (
            <div className="mt-2">
              <span className="mb-1 block text-xs font-semibold text-black/75">Kiểu chữ</span>
              <div className="no-scrollbar flex gap-2 overflow-x-auto pb-1">
                {l.fonts.map((f) => {
                  const on = fontOf(l, full) === f;
                  return (
                    <button type="button" key={f} aria-pressed={on} title={fontShort(f)} onClick={() => setData((d) => ({ ...d, f: { ...d.f, [l.id]: f } }))}
                      className={cn("shrink-0 rounded-xl px-3 py-1.5 text-center ring-1", on ? "bg-brand-50 ring-2 ring-brand-500" : "bg-white ring-black/10")}>
                      <span className="block whitespace-nowrap text-lg leading-tight" style={{ fontFamily: `"${f}"`, fontWeight: fontInfo(f).weight }}>{(data.t[l.id] || l.def || "Abc").slice(0, 10)}</span>
                      <span className="block text-[10px] text-black/65">{fontShort(f)}</span>
                    </button>
                  );
                })}
              </div>
            </div>
          )}
          {err(l.id)}
        </div>
      ))}
      {ls.map((l) => l.type === "sticker" && (
        <div key={l.id} data-tpl-field={l.id}>
          <span className="label">{l.label}{req(l.req)}</span>
          <div className="flex flex-wrap gap-1.5">
            {l.stickers.map((s) => (
              <button type="button" key={s} aria-pressed={data.s[l.id] === s}
                onClick={() => setData((d) => ({ ...d, s: { ...d.s, [l.id]: d.s[l.id] === s ? "" : s } }))}
                className={cn("grid size-11 place-items-center rounded-xl text-2xl ring-1", data.s[l.id] === s ? "bg-brand-50 ring-2 ring-brand-500" : "bg-white ring-black/10")}>{s}</button>
            ))}
          </div>
          {err(l.id)}
        </div>
      ))}
    </>
  );
}

/** Kiểu vẽ + nút "Vẽ bằng AI" (giống plugin): AI vẽ lại ảnh khách, trả ảnh xem thử có in mờ tên shop. */
function AiDraw({ tpl, layer, data, setData, productId, left, setLeft, limit }: {
  tpl: Template; layer: TplPhoto; data: DesignData; setData: (fn: (d: DesignData) => DesignData) => void;
  productId: number; left: number; setLeft: (n: number) => void; limit: number;
}) {
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");
  const [secs, setSecs] = useState(0);
  useEffect(() => {
    if (!busy) return;
    setSecs(0);
    const t = setInterval(() => setSecs((x) => x + 1), 1000);
    return () => clearInterval(t);
  }, [busy]);
  const src = data.u[layer.id] || "";
  const done = isToken(data.a?.[layer.id]);
  const st = data.st || 0;
  const draw = async () => {
    if (!src) { setMsg("Bạn chọn ảnh trước nhé."); return; }
    setBusy(true);
    setMsg("");
    try {
      const res = await fetch("/api/ai-photo", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ productId, layer: layer.id, src, data: { o: data.o, st } }),
      });
      const j = (await res.json().catch(() => ({}))) as { token?: string; error?: string; left?: number };
      if (typeof j.left === "number") setLeft(j.left);
      if (!res.ok || !j.token) throw new Error(j.error || "Chưa vẽ được ảnh, bạn thử lại sau ít phút nhé.");
      setData((d) => ({ ...d, a: { ...d.a, [layer.id]: j.token! }, ut: { ...d.ut, [layer.id]: T0() } }));
    } catch (e) {
      setMsg((e as Error).message);
    } finally {
      setBusy(false);
    }
  };
  return (
    <div className="mt-2 grid gap-2 rounded-2xl bg-white p-3 ring-1 ring-sky-100">
      {tpl.styles.length > 1 && (
        <div>
          <span className="mb-1 block text-xs font-semibold text-black/75">Kiểu vẽ</span>
          <div className="flex flex-wrap gap-1.5">
            {tpl.styles.map((s, i) => (
              <button type="button" key={s.name + i} aria-pressed={st === i} onClick={() => setData((d) => ({ ...d, st: i }))}
                className={cn("rounded-full px-3 py-1.5 text-xs ring-1", st === i ? "bg-brand-500 font-semibold text-ink ring-brand-500" : "bg-white ring-black/10")}>{s.name}</button>
            ))}
          </div>
        </div>
      )}
      <button type="button" onClick={draw} disabled={busy || !src || left === 0} className="btn-primary w-full">
        {busy ? <Loader2 className="size-4 animate-spin" /> : done ? <Wand2 className="size-4" /> : <Sparkles className="size-4" />}
        {busy ? "Đang vẽ…" : done ? "Vẽ lại bằng AI" : "Vẽ bằng AI"}
      </button>
      {busy && <p className="text-center text-xs text-black/70" aria-live="polite">Đang vẽ ảnh của bạn, khoảng 30–60 giây… ({secs}s)</p>}
      {!busy && !src && <p className="text-xs text-black/65">Chọn ảnh ở trên rồi bấm "Vẽ bằng AI" — AI sẽ vẽ lại ảnh của bạn và đặt vào sản phẩm.</p>}
      {!busy && done && <p className="text-xs text-mint-600">Đã vẽ xong — xem bên ảnh sản phẩm. Ảnh xem trước có in mờ tên shop, bản in thật không có.</p>}
      {limit > 0 && left >= 0 && <p className="text-xs text-black/65">{left > 0 ? `Bạn còn ${left} lượt vẽ thử hôm nay.` : "Bạn đã dùng hết lượt vẽ thử hôm nay. Nhắn shop để được hỗ trợ thêm nhé!"}</p>}
      {msg && <p className="rounded-xl bg-red-50 px-3 py-2 text-sm font-semibold text-red-700" role="alert">{msg}</p>}
    </div>
  );
}

/** Ô chọn ảnh dạng thẻ: ảnh nhỏ + trạng thái + nút "Chọn ảnh / Đổi ảnh", kèm "Chỉnh ảnh" khi đã có ảnh. */
function PhotoPicker({ value, onChange, onEdit, maxMb, canEdit = true, sub }: { value: string; onChange: (url: string) => void; onEdit: () => void; maxMb: number; canEdit?: boolean; sub?: string }) {
  const ref = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const pick = async (file: File) => {
    setError("");
    if (file.size > maxMb * 1024 * 1024) { setError(`Ảnh tối đa ${maxMb}MB, bạn chọn ảnh nhỏ hơn nhé.`); return; }
    setBusy(true);
    try {
      const fd = new FormData();
      fd.set("file", file);
      fd.set("folder", "customer"); // admin đăng nhập cùng trình duyệt thì ảnh cũng vào thư mục ảnh khách
      const res = await fetch("/api/upload", { method: "POST", body: fd });
      const j = (await res.json().catch(() => ({}))) as { url?: string; error?: string };
      if (!res.ok || !j.url) throw new Error(j.error || "Chưa tải được ảnh, bạn thử lại nhé.");
      onChange(j.url);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };
  return (
    <div>
      <div className="flex items-center gap-3 rounded-2xl bg-white p-2.5 ring-1 ring-black/10">
        <button type="button" onClick={() => ref.current?.click()} className="grid size-14 shrink-0 place-items-center overflow-hidden rounded-xl bg-brand-50 text-brand-500" aria-label={value ? "Đổi ảnh" : "Chọn ảnh"}>
          {busy ? <Loader2 className="size-5 animate-spin" /> : value ? <img src={value} alt="" className="size-full object-cover" /> : <ImagePlus className="size-5" />}
        </button>
        <div className="min-w-0 flex-1">
          <b className="block text-sm">{busy ? "Đang tải ảnh…" : value ? "Đã chọn ảnh" : "Chưa chọn ảnh"}</b>
          <small className="block text-xs text-black/65">{sub || `Ảnh rõ nét, đủ sáng · tối đa ${maxMb}MB`}</small>
        </div>
        <button type="button" onClick={() => ref.current?.click()} className="btn-outline shrink-0 !px-3 !py-1.5 text-xs" disabled={busy}>{value ? "Đổi ảnh" : "Chọn ảnh"}</button>
        <input ref={ref} type="file" accept="image/jpeg,image/png,image/webp" className="hidden" onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ""; if (f) pick(f); }} />
      </div>
      {value && !busy && canEdit && (
        <button type="button" onClick={onEdit} className="mt-2 flex items-center gap-1.5 text-xs font-bold text-brand-600 underline">
          <SlidersHorizontal className="size-3.5" /> Chỉnh ảnh (phóng to, dời, xoay trong khung in)
        </button>
      )}
      {error && <p className="mt-1 text-xs text-red-600">{error}</p>}
    </div>
  );
}

/** Cửa sổ "Chỉnh ảnh": ảnh luôn bị cắt trong ô của nó; khách phóng to, dời, xoay bằng nút, kéo, chụm 2 ngón hoặc lăn chuột. */
export function PhotoEditor({ tpl, data, start, onSave, onClose }: {
  tpl: Template; data: DesignData; start: string; onSave: (ut: Record<string, PhotoT>) => void; onClose: () => void;
}) {
  const full = withDefaults(tpl, data);
  const slots = inputLayers(tpl).filter((l): l is TplPhoto => l.type === "photo" && !!photoSrc(l, data) && visibleLayer(l, full.o));
  const [active, setActive] = useState(slots.some((s) => s.id === start) ? start : slots[0]?.id);
  const [ut, setUt] = useState<Record<string, PhotoT>>(() => Object.fromEntries(slots.map((s) => [s.id, data.ut[s.id] || T0()])));
  const cv = useRef<HTMLCanvasElement>(null);
  const geo = useRef({ k: 1, fx0: 0, fy0: 0, W: 1, H: 1 });
  const L = slots.find((s) => s.id === active);

  useEffect(() => {
    let alive = true;
    (async () => {
      const r = await renderPreview(tpl, { ...full, ut }, "", { x: 0, y: 0, w: 1, h: 1 }, 900, false);
      const c = cv.current;
      if (!alive || !c) return;
      c.width = r.out.width;
      c.height = r.out.height;
      const g = c.getContext("2d")!;
      g.drawImage(r.out, 0, 0);
      geo.current = { ...r.geo, W: r.W, H: r.H };
      if (L) {
        const b = boxOf(L, r.W, r.H), { k, fx0, fy0 } = r.geo;
        const x = (b.x - fx0) / k, y = (b.y - fy0) / k, w = b.w / k, h = b.h / k;
        g.save();
        g.lineWidth = 2;
        g.setLineDash([7, 5]);
        g.strokeStyle = "rgba(255,255,255,.95)";
        g.strokeRect(x, y, w, h);
        g.lineDashOffset = 6;
        g.strokeStyle = "#2E579F";
        g.strokeRect(x, y, w, h);
        g.restore();
      }
    })();
    return () => { alive = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [JSON.stringify(ut), active]);

  const apply = useCallback((fn: (t: PhotoT) => PhotoT) => {
    if (!active) return;
    setUt((u) => ({ ...u, [active]: clampT(fn({ ...(u[active] || T0()) })) }));
  }, [active]);
  const act = (k: string) => apply((t) => {
    const step = 0.02;
    if (k === "zin") t.z *= 1.1;
    if (k === "zout") t.z /= 1.1;
    if (k === "rl") t.r = Math.round((t.r - 15) / 15) * 15;
    if (k === "rr") t.r = Math.round((t.r + 15) / 15) * 15;
    if (k === "l") t.x -= step;
    if (k === "r") t.x += step;
    if (k === "u") t.y -= step;
    if (k === "d") t.y += step;
    if (k === "reset") return T0();
    return t;
  });

  // Kéo / chụm 2 ngón trên ảnh
  const ptrs = useRef(new Map<number, { x: number; y: number }>());
  const gest = useRef<{ sx: number; sy: number; t: PhotoT; pinch?: number } | null>(null);
  const begin = () => {
    const ps = [...ptrs.current.values()];
    const t = (active && ut[active]) || T0();
    if (ps.length >= 2) gest.current = { sx: 0, sy: 0, t, pinch: Math.hypot(ps[0].x - ps[1].x, ps[0].y - ps[1].y) || 1 };
    else if (ps.length === 1) gest.current = { sx: ps[0].x, sy: ps[0].y, t };
    else gest.current = null;
  };
  const onDown = (e: React.PointerEvent<HTMLCanvasElement>) => {
    e.currentTarget.setPointerCapture(e.pointerId);
    ptrs.current.set(e.pointerId, { x: e.clientX, y: e.clientY });
    begin();
  };
  const onMove = (e: React.PointerEvent<HTMLCanvasElement>) => {
    if (!ptrs.current.has(e.pointerId) || !gest.current || !L) return;
    ptrs.current.set(e.pointerId, { x: e.clientX, y: e.clientY });
    const g = gest.current, ps = [...ptrs.current.values()];
    if (g.pinch && ps.length >= 2) {
      const d = Math.hypot(ps[0].x - ps[1].x, ps[0].y - ps[1].y);
      apply(() => ({ ...g.t, z: (g.t.z * d) / g.pinch! }));
      return;
    }
    const rect = cv.current!.getBoundingClientRect();
    const s = (cv.current!.width / rect.width) * geo.current.k; // px màn hình → px khung in
    const b = boxOf(L, geo.current.W, geo.current.H);
    apply(() => ({ ...g.t, x: g.t.x + ((e.clientX - g.sx) * s) / b.w, y: g.t.y + ((e.clientY - g.sy) * s) / b.h }));
  };
  const onUp = (e: React.PointerEvent) => { ptrs.current.delete(e.pointerId); begin(); };

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") { e.preventDefault(); onClose(); return; }
      if (e.target instanceof HTMLElement && /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)) return;
      const map: Record<string, string> = { ArrowLeft: "l", ArrowRight: "r", ArrowUp: "u", ArrowDown: "d", "+": "zin", "=": "zin", "-": "zout" };
      if (map[e.key]) { e.preventDefault(); act(map[e.key]); }
    };
    document.addEventListener("keydown", onKey);
    document.documentElement.style.overflow = "hidden";
    return () => { document.removeEventListener("keydown", onKey); document.documentElement.style.overflow = ""; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [active]);

  // Giữ nút để chạy liên tục
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);
  const hold = (k: string) => ({
    onPointerDown: (e: React.PointerEvent) => {
      e.preventDefault();
      act(k);
      if (k === "reset") return;
      const go = () => { act(k); timer.current = setTimeout(go, 70); };
      timer.current = setTimeout(go, 380);
    },
    onPointerUp: () => clearTimeout(timer.current),
    onPointerLeave: () => clearTimeout(timer.current),
    onPointerCancel: () => clearTimeout(timer.current),
    onClick: (e: React.MouseEvent) => { if (e.detail === 0) act(k); }, // bàn phím
  });
  const btns: [string, string, React.ComponentType<{ className?: string }>][] = [
    ["zout", "Thu nhỏ", ZoomOut], ["zin", "Phóng to", ZoomIn], ["rl", "Xoay trái", RotateCcw], ["rr", "Xoay phải", RotateCw],
    ["l", "Sang trái", MoveLeft], ["r", "Sang phải", MoveRight], ["u", "Lên trên", MoveUp], ["d", "Xuống dưới", MoveDown],
  ];

  return (
    <div className="fixed inset-0 z-50 grid place-items-center bg-black/50 p-3" role="dialog" aria-modal="true" aria-label="Chỉnh ảnh" onClick={(e) => e.target === e.currentTarget && onClose()}>
      <div className="flex max-h-full w-full max-w-lg flex-col overflow-hidden rounded-3xl bg-white shadow-2xl">
        <div className="flex items-center justify-between border-b border-line px-4 py-3">
          <strong className="font-display">Chỉnh ảnh</strong>
          <button type="button" onClick={onClose} aria-label="Đóng" className="grid size-8 place-items-center rounded-full hover:bg-black/5"><X className="size-5" /></button>
        </div>
        <div className="grid gap-3 overflow-y-auto p-4">
          {slots.length > 1 && (
            <div className="flex flex-wrap gap-2" role="group" aria-label="Chọn ảnh cần chỉnh">
              {slots.map((s) => (
                <button type="button" key={s.id} onClick={() => setActive(s.id)} aria-pressed={s.id === active}
                  className={cn("rounded-full px-3 py-1 text-xs font-semibold ring-1", s.id === active ? "bg-brand-500 text-ink ring-brand-500" : "bg-white ring-black/10")}>{s.label}</button>
              ))}
            </div>
          )}
          <div className="grid place-items-center rounded-2xl bg-[repeating-conic-gradient(#f1f3f8_0_25%,#fff_0_50%)] bg-[length:16px_16px] p-2">
            <canvas
              ref={cv}
              onPointerDown={onDown} onPointerMove={onMove} onPointerUp={onUp} onPointerCancel={onUp}
              onWheel={(e) => apply((t) => ({ ...t, z: t.z * Math.exp(-e.deltaY * 0.0015) }))}
              className="max-h-[52vh] max-w-full cursor-grab touch-none select-none active:cursor-grabbing"
              aria-label="Kéo ảnh để di chuyển"
            />
          </div>
          <div className="flex flex-wrap items-center justify-center gap-1.5">
            {btns.map(([k, label, I]) => (
              <button type="button" key={k} title={label} aria-label={label} {...hold(k)} className="grid size-10 place-items-center rounded-xl bg-black/[.04] text-ink hover:bg-brand-50 active:bg-brand-100">
                <I className="size-5" />
              </button>
            ))}
            <button type="button" {...hold("reset")} className="h-10 rounded-xl bg-black/[.04] px-3 text-sm font-semibold hover:bg-brand-50">Đặt lại</button>
          </div>
          <p className="text-center text-xs text-black/65">Kéo ảnh để di chuyển · chụm 2 ngón hoặc lăn chuột để phóng to, thu nhỏ. Phần ảnh ngoài khung nét đứt sẽ không được in.</p>
        </div>
        <div className="flex gap-2 border-t border-line p-3">
          <button type="button" onClick={onClose} className="btn-outline flex-1">Huỷ</button>
          <button type="button" onClick={() => onSave(ut)} className="btn-primary flex-1">Lưu</button>
        </div>
      </div>
    </div>
  );
}

/** Cửa sổ "Xem trước sản phẩm": ảnh lớn + nút thêm vào giỏ. */
export function PreviewModal({ src, onClose, onAdd, busy }: { src: string; onClose: () => void; onAdd: () => void; busy: boolean }) {
  const [zoom, setZoom] = useState(1);
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    document.addEventListener("keydown", onKey);
    document.documentElement.style.overflow = "hidden";
    return () => { document.removeEventListener("keydown", onKey); document.documentElement.style.overflow = ""; };
  }, [onClose]);
  return (
    <div className="fixed inset-0 z-50 grid place-items-center bg-black/60 p-3" role="dialog" aria-modal="true" aria-label="Xem trước sản phẩm" onClick={(e) => e.target === e.currentTarget && onClose()}>
      <div className="flex max-h-full w-full max-w-xl flex-col overflow-hidden rounded-3xl bg-white shadow-2xl">
        <div className="flex items-center justify-between border-b border-line px-4 py-3">
          <strong className="font-display">Xem trước sản phẩm</strong>
          <button type="button" onClick={onClose} aria-label="Đóng" className="grid size-8 place-items-center rounded-full hover:bg-black/5"><X className="size-5" /></button>
        </div>
        <div className="relative min-h-0 flex-1 bg-brand-50">
          <div className="h-full max-h-[70vh] overflow-auto">
            {src ? (
              <img src={src} alt="Ảnh xem trước sản phẩm" className="mx-auto block max-w-none" style={{ width: `${zoom * 100}%` }} />
            ) : (
              <div className="grid aspect-square place-items-center"><Loader2 className="size-7 animate-spin text-brand-500" /></div>
            )}
          </div>
          <div className="absolute bottom-2 right-2 grid overflow-hidden rounded-xl bg-white shadow ring-1 ring-black/5">
            <button type="button" onClick={() => setZoom((z) => Math.min(3, z + 0.5))} disabled={zoom >= 3} aria-label="Phóng to" className="grid size-8 place-items-center border-b border-black/5 disabled:opacity-30"><Plus className="size-4" /></button>
            <button type="button" onClick={() => setZoom((z) => Math.max(1, z - 0.5))} disabled={zoom <= 1} aria-label="Thu nhỏ" className="grid size-8 place-items-center disabled:opacity-30"><Minus className="size-4" /></button>
          </div>
        </div>
        <div className="grid gap-2 border-t border-line p-3">
          <p className="text-center text-xs text-black/65">Ảnh xem trước mang tính minh hoạ — màu in thực tế có thể chênh lệch nhẹ so với màn hình.</p>
          <button type="button" onClick={onAdd} disabled={busy} className="btn-primary w-full !py-3">{busy && <Loader2 className="size-4 animate-spin" />} Thêm vào giỏ hàng</button>
        </div>
      </div>
    </div>
  );
}
