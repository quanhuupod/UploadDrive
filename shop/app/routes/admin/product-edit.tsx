import { data, Form, redirect } from "react-router";
import { useRef, useState } from "react";
import { ImagePlus, Move, Plus, Trash2 } from "lucide-react";
import type { Route } from "./+types/product-edit";
import { all, get, run, tx } from "~/lib/db.server";
import { getProduct, listCategories, listCollections, listOccasions, type PersonalizationField } from "~/lib/models.server";
import { requireAdmin } from "~/lib/session.server";
import { ErrorMsg, Flash, ImagesField, PageHead, SaveBar } from "~/components/admin-ui";
import { productImage, slugify } from "~/lib/format";
import { clampPrintPx, clampTextBox, DEFAULT_PRINT_PX, DEFAULT_STICKERS, parsePrintArea, splitStickers, type PrintArea } from "~/lib/shared";

export async function loader({ request, params }: Route.LoaderArgs) {
  await requireAdmin(request);
  const isNew = params.id === "new";
  const product = isNew ? null : getProduct(Number(params.id), true);
  if (!isNew && !product) throw data(null, { status: 404 });
  return {
    product,
    categories: listCategories(),
    collections: listCollections(),
    occasions: listOccasions(),
    inCollections: product ? all<{ collection_id: number }>("SELECT collection_id FROM collection_products WHERE product_id = ?", product.id).map((r) => r.collection_id) : [],
    saved: new URL(request.url).searchParams.get("saved") === "1",
  };
}

const FIELD_TYPES: PersonalizationField["type"][] = ["text", "textarea", "select", "font", "color", "image", "sticker"];

export async function action({ request, params }: Route.ActionArgs) {
  await requireAdmin(request);
  const f = await request.formData();
  const s = (k: string) => String(f.get(k) || "").trim();
  const name = s("name");
  if (!name) return { error: "Nhập tên sản phẩm" };
  const slug = slugify(s("slug") || name);
  const price = Math.max(0, Math.round(Number(s("price")) || 0));
  if (!price) return { error: "Nhập giá bán" };
  let personalization: PersonalizationField[] = [];
  try {
    personalization = (JSON.parse(s("personalization") || "[]") as PersonalizationField[])
      .filter((x) => x.label && FIELD_TYPES.includes(x.type))
      .map((x) => ({ ...x, key: slugify(x.key || x.label).replace(/-/g, "_") || "field" }));
  } catch {
    return { error: "Trường cá nhân hoá không hợp lệ" };
  }
  const area = parsePrintArea({ x: Number(s("print_x")) / 100, y: Number(s("print_y")) / 100, w: Number(s("print_w")) / 100, h: Number(s("print_h")) / 100 });
  personalization = personalization.map(({ textBox, ...x }) => {
    const b = x.type === "text" || x.type === "image" || x.type === "sticker" ? clampTextBox(textBox, area) : undefined;
    return b ? { ...x, textBox: b } : x;
  });
  const id = params.id === "new" ? null : Number(params.id);
  const clash = get<{ id: number }>("SELECT id FROM products WHERE slug = ?", slug);
  if (clash && clash.id !== id) return { error: `Đường dẫn "${slug}" đã được dùng` };
  const tags = s("tags").split(",").map((t) => slugify(t)).filter(Boolean);
  const values = [
    name, slug, s("short"), s("description"), price, Math.round(Number(s("compare_price")) || 0), s("images") || "[]",
    Number(s("category_id")) || null, JSON.stringify(tags), JSON.stringify(f.getAll("occasions").map(String)),
    JSON.stringify(personalization), f.get("studio") ? 1 : 0, f.get("active") ? 1 : 0, f.get("featured") ? 1 : 0,
    JSON.stringify(parsePrintArea({
      x: Number(s("print_x")) / 100, y: Number(s("print_y")) / 100, w: Number(s("print_w")) / 100, h: Number(s("print_h")) / 100,
    })),
    clampPrintPx(s("print_px")),
  ];
  const collections = f.getAll("collections").map(Number);
  const newId = tx(() => {
    let pid = id;
    if (pid) {
      run(`UPDATE products SET name=?, slug=?, short=?, description=?, price=?, compare_price=?, images=?, category_id=?, tags=?, occasions=?, personalization=?, studio=?, active=?, featured=?, print_area=?, print_px=? WHERE id=?`, ...values, pid);
    } else {
      pid = Number(run(`INSERT INTO products (name, slug, short, description, price, compare_price, images, category_id, tags, occasions, personalization, studio, active, featured, print_area, print_px) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)`, ...values).lastInsertRowid);
    }
    run("DELETE FROM collection_products WHERE product_id = ?", pid);
    for (const c of collections) run("INSERT INTO collection_products (collection_id, product_id) VALUES (?, ?)", c, pid);
    return pid;
  });
  throw redirect(`/admin/products/${newId}?saved=1`);
}

export default function ProductEdit({ loaderData: d, actionData }: Route.ComponentProps) {
  const p = d.product;
  const [area, setArea] = useState<PrintArea>(parsePrintArea(p?.printArea));
  const image = productImage(p?.images || []);
  return (
    <>
      <PageHead title={p ? `Sửa: ${p.name}` : "Thêm sản phẩm"}>
        {p && <a href={`/p/${p.slug}`} target="_blank" rel="noreferrer" className="btn-ghost ring-1 ring-black/10">Xem trên shop</a>}
      </PageHead>
      <Flash msg={d.saved ? "Đã lưu sản phẩm" : null} />
      <ErrorMsg msg={actionData?.error} />
      <Form method="post" key={p?.id ?? "new"} className="grid gap-4 lg:grid-cols-[1fr_320px]">
        <div className="grid gap-4">
          <div className="card grid gap-3 p-4">
            <label><span className="label">Tên sản phẩm *</span><input name="name" defaultValue={p?.name} className="input" required /></label>
            <label><span className="label">Đường dẫn (để trống sẽ tự tạo)</span><input name="slug" defaultValue={p?.slug} className="input" /></label>
            <label><span className="label">Mô tả ngắn</span><textarea name="short" defaultValue={p?.short} rows={2} className="input" /></label>
            <label><span className="label">Mô tả chi tiết (HTML: &lt;p&gt;, &lt;ul&gt;, &lt;img&gt;...)</span><textarea name="description" defaultValue={p?.description} rows={8} className="input font-mono text-xs" /></label>
          </div>
          <div className="card p-4">
            <span className="label">Ảnh sản phẩm (ảnh đầu tiên là ảnh chính)</span>
            <ImagesField name="images" defaultValue={p?.images} />
          </div>
          <PersonalizationEditor initial={p?.personalization || []} image={image} area={area} />
        </div>
        <div className="grid h-fit gap-4">
          <div className="card grid gap-3 p-4">
            <label><span className="label">Giá bán *</span><input name="price" type="number" min={0} defaultValue={p?.price} className="input" required /></label>
            <label><span className="label">Giá gốc (gạch ngang)</span><input name="compare_price" type="number" min={0} defaultValue={p?.comparePrice || ""} className="input" /></label>
            <label className="flex items-center gap-2 text-sm"><input type="checkbox" name="active" defaultChecked={p ? p.active : true} className="accent-brand-500" /> Đang bán</label>
            <label className="flex items-center gap-2 text-sm"><input type="checkbox" name="featured" defaultChecked={p?.featured} className="accent-brand-500" /> Nổi bật</label>
            <label className="flex items-center gap-2 text-sm"><input type="checkbox" name="studio" defaultChecked={p?.studio} className="accent-brand-500" /> Xem trước trực tiếp + tạo file in</label>
          </div>
          <PrintAreaEditor image={image} a={area} setA={setArea} initialPx={p?.printPx} />
          <div className="card grid gap-3 p-4">
            <label><span className="label">Danh mục</span>
              <select name="category_id" defaultValue={p?.categoryId ?? ""} className="input">
                <option value="">— Không —</option>
                {d.categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
              </select>
            </label>
            <label><span className="label">Tag (cách nhau dấu phẩy)</span><input name="tags" defaultValue={p?.tags.join(", ")} placeholder="nguoi-yeu, ban-be, photobooth" className="input" /></label>
            <p className="text-xs text-black/50">Tag người nhận dùng cho trang Gợi ý quà: nguoi-yeu, ban-be, bo-me, dong-nghiep, thay-co, be-yeu.</p>
            <fieldset><span className="label">Dịp tặng</span>
              <div className="grid grid-cols-2 gap-1 text-sm">
                {d.occasions.map((o) => <label key={o.id} className="flex items-center gap-1.5"><input type="checkbox" name="occasions" value={o.slug} defaultChecked={p?.occasions.includes(o.slug)} className="accent-brand-500" />{o.name}</label>)}
              </div>
            </fieldset>
            <fieldset><span className="label">Bộ sưu tập</span>
              <div className="grid gap-1 text-sm">
                {d.collections.map((c) => <label key={c.id} className="flex items-center gap-1.5"><input type="checkbox" name="collections" value={c.id} defaultChecked={d.inCollections.includes(c.id)} className="accent-brand-500" />{c.name}</label>)}
              </div>
            </fieldset>
          </div>
          <SaveBar label="Lưu sản phẩm" />
        </div>
      </Form>
    </>
  );
}

const TYPE_LABEL: Record<PersonalizationField["type"], string> = {
  text: "Chữ 1 dòng", textarea: "Đoạn văn", select: "Lựa chọn", font: "Chọn font", color: "Chọn màu", image: "Tải ảnh", sticker: "Chọn sticker",
};

function PersonalizationEditor({ initial, image, area }: { initial: PersonalizationField[]; image: string; area: PrintArea }) {
  const [fields, setFields] = useState<PersonalizationField[]>(initial);
  const [boxOpen, setBoxOpen] = useState<number | null>(null);
  const fontField = fields.find((f) => f.type === "font");
  const set = (i: number, patch: Partial<PersonalizationField>) => setFields((fs) => fs.map((f, k) => (k === i ? { ...f, ...patch } : f)));
  return (
    <div className="card p-4">
      <input type="hidden" name="personalization" value={JSON.stringify(fields)} />
      <div className="mb-3 flex items-center justify-between">
        <div><span className="font-semibold">Trường cá nhân hoá</span><p className="text-xs text-black/50">Khách điền khi đặt: tên in, lời nhắn, font, màu, ảnh...</p></div>
        <button type="button" onClick={() => setFields([...fields, { key: "", label: "", type: "text", required: false }])} className="btn-outline !py-1.5"><Plus className="size-4" /> Thêm trường</button>
      </div>
      <div className="grid gap-2">
        {fields.map((f, i) => (
          <div key={i} className="grid gap-2 rounded-xl bg-black/[.03] p-3 sm:grid-cols-[1fr_140px_90px_90px_auto]">
            <input value={f.label} onChange={(e) => set(i, { label: e.target.value })} placeholder="Nhãn, VD: Tên in lên móc khoá" className="input !py-1.5" />
            <select value={f.type} onChange={(e) => set(i, { type: e.target.value as any })} className="input !py-1.5">
              {FIELD_TYPES.map((t) => <option key={t} value={t}>{TYPE_LABEL[t]}</option>)}
            </select>
            <input type="number" value={f.maxLength || ""} onChange={(e) => set(i, { maxLength: Number(e.target.value) || undefined })} placeholder="Tối đa" className="input !py-1.5" title="Số ký tự tối đa" />
            <input type="number" value={f.extraPrice || ""} onChange={(e) => set(i, { extraPrice: Number(e.target.value) || undefined })} placeholder="+Giá" className="input !py-1.5" title="Phụ thu" />
            <div className="flex items-center gap-2">
              <label className="flex items-center gap-1 text-xs"><input type="checkbox" checked={!!f.required} onChange={(e) => set(i, { required: e.target.checked })} className="accent-brand-500" />Bắt buộc</label>
              <button type="button" onClick={() => setFields(fields.filter((_, k) => k !== i))} className="text-red-600" aria-label="Xoá"><Trash2 className="size-4" /></button>
            </div>
            {(f.type === "select" || f.type === "font" || f.type === "color") && (
              <input
                value={(f.options || []).join(", ")}
                onChange={(e) => set(i, { options: e.target.value.split(",").map((x) => x.trim()).filter(Boolean) })}
                placeholder={f.type === "color" ? "#ff0000, #000000 (để trống = màu mặc định)" : f.type === "font" ? "Pacifico, Lobster (để trống = font mặc định)" : "Lựa chọn 1, Lựa chọn 2"}
                className="input !py-1.5 sm:col-span-5"
              />
            )}
            {f.type === "sticker" && (
              <input
                value={(f.options || []).join(" ")}
                onChange={(e) => set(i, { options: splitStickers(e.target.value) })}
                placeholder={`${DEFAULT_STICKERS.join(" ")} (để trống = bộ mặc định)`}
                className="input !py-1.5 text-base sm:col-span-5"
              />
            )}
            {(f.type === "text" || f.type === "image" || f.type === "sticker") && (
              <label className="flex items-center gap-1.5 text-xs sm:col-span-5">
                <input type="checkbox" checked={!f.noPreview} onChange={(e) => set(i, { noPreview: !e.target.checked })} className="accent-brand-500" />
                Hiện lên ảnh xem trước của sản phẩm (in lên sản phẩm)
              </label>
            )}
            {(f.type === "text" || f.type === "image" || f.type === "sticker") && !f.noPreview && (
              <div className="grid gap-2 sm:col-span-5">
                <div className="flex flex-wrap items-center gap-2 text-xs">
                  <button type="button" onClick={() => setBoxOpen(boxOpen === i ? null : i)} className="btn-outline !px-3 !py-1 text-xs">
                    <Move className="size-3.5" /> {boxOpen === i ? "Xong" : f.type === "image" ? "Vị trí ảnh trên sản phẩm" : f.type === "sticker" ? "Vị trí sticker trên sản phẩm" : "Vị trí chữ trên sản phẩm"}
                  </button>
                  <span className="text-black/50">{f.textBox ? `Đã đặt khung riêng (${Math.round(f.textBox.w * 100)}% × ${Math.round(f.textBox.h * 100)}%)` : "Đang dùng vị trí mặc định"}</span>
                  {f.textBox && <button type="button" onClick={() => set(i, { textBox: undefined })} className="text-red-600 underline">Về mặc định</button>}
                </div>
                {boxOpen === i && (
                  <TextBoxEditor kind={f.type === "image" ? "image" : f.type === "sticker" ? "sticker" : "text"} image={image} area={area} value={f.textBox} onChange={(b) => set(i, { textBox: b })}
                    sample={f.placeholder?.replace(/^VD:\s*/i, "") || f.label || "Minh Anh"} font={fontField?.options?.[0] || "Pacifico"} />
                )}
              </div>
            )}
            {(f.type === "text" || f.type === "textarea") && (
              <input value={f.placeholder || ""} onChange={(e) => set(i, { placeholder: e.target.value })} placeholder="Gợi ý hiển thị trong ô nhập" className="input !py-1.5 sm:col-span-5" />
            )}
          </div>
        ))}
        {!fields.length && <p className="text-sm text-black/40">Chưa có trường nào — sản phẩm bán như hàng thường.</p>}
      </div>
    </div>
  );
}

/** Vùng in trong Studio: kéo chuột trên ảnh để vẽ khung, hoặc nhập số %. */
function PrintAreaEditor({ image, a, setA, initialPx }: { image: string; a: PrintArea; setA: React.Dispatch<React.SetStateAction<PrintArea>>; initialPx?: number }) {
  const box = useRef<HTMLDivElement>(null);
  const start = useRef<{ x: number; y: number } | null>(null);
  const pct = (v: number) => Math.round(v * 1000) / 10;
  const at = (e: React.PointerEvent) => {
    const r = box.current!.getBoundingClientRect();
    return { x: Math.min(1, Math.max(0, (e.clientX - r.left) / r.width)), y: Math.min(1, Math.max(0, (e.clientY - r.top) / r.height)) };
  };
  const set = (k: keyof PrintArea, v: string) => setA((o) => parsePrintArea({ ...o, [k]: (Number(v) || 0) / 100 }));
  return (
    <div className="card grid gap-3 p-4">
      <div>
        <span className="label !mb-0">Vùng in trong Studio</span>
        <p className="text-xs text-black/50">Kéo chuột trên ảnh để vẽ khung phần in được (VD: thân cốc, không gồm quai). Khách chỉ đặt được chữ/ảnh trong khung này; file in xuất đúng phần trong khung.</p>
      </div>
      <div
        ref={box}
        className="relative aspect-square w-full touch-none overflow-hidden rounded-xl bg-black/5 select-none"
        onPointerDown={(e) => { (e.target as HTMLElement).setPointerCapture(e.pointerId); start.current = at(e); }}
        onPointerMove={(e) => {
          if (!start.current) return;
          const p = at(e), s = start.current;
          setA(parsePrintArea({ x: Math.min(s.x, p.x), y: Math.min(s.y, p.y), w: Math.abs(p.x - s.x), h: Math.abs(p.y - s.y) }));
        }}
        onPointerUp={() => (start.current = null)}
      >
        <img src={image} alt="" className="pointer-events-none size-full object-cover" draggable={false} />
        <div
          className="pointer-events-none absolute rounded-md border-2 border-dashed border-brand-500 shadow-[0_0_0_9999px_rgba(255,255,255,.55)]"
          style={{ left: `${a.x * 100}%`, top: `${a.y * 100}%`, width: `${a.w * 100}%`, height: `${a.h * 100}%` }}
        />
      </div>
      <div className="grid grid-cols-4 gap-2 text-xs">
        {([["x", "Trái %"], ["y", "Trên %"], ["w", "Rộng %"], ["h", "Cao %"]] as const).map(([k, l]) => (
          <label key={k}><span className="mb-0.5 block text-black/60">{l}</span>
            <input name={`print_${k}`} type="number" step="0.1" min={0} max={100} value={pct(a[k])} onChange={(e) => set(k, e.target.value)} className="input !px-2 !py-1.5" />
          </label>
        ))}
      </div>
      <label><span className="label">Bề ngang file in (px)</span>
        <input name="print_px" type="number" min={600} max={4000} step={100} defaultValue={clampPrintPx(initialPx ?? DEFAULT_PRINT_PX)} className="input" />
        <span className="mt-1 block text-xs text-black/50">Chiều cao tự tính theo tỉ lệ khung. VD 2400px ≈ 20cm ở 300 dpi.</span>
      </label>
    </div>
  );
}


/** Khung đặt chữ / ảnh: kéo chuột trên ảnh để vẽ khung (chỉ trong vùng in).
 *  Chữ khách nhập nằm giữa khung, tự co cho vừa; ảnh khách tải lên phủ kín khung. */
function TextBoxEditor({ kind = "text", image, area, value, onChange, sample, font }: {
  kind?: "text" | "image" | "sticker"; image: string; area: PrintArea; value?: PrintArea; onChange: (b: PrintArea) => void; sample: string; font: string;
}) {
  const box = useRef<HTMLDivElement>(null);
  const start = useRef<{ x: number; y: number } | null>(null);
  const [draft, setDraft] = useState<PrintArea | null>(null);
  const b = draft || value || (kind === "image" ? area : kind === "sticker" ? defaultStickerBox(area) : defaultTextBox(area));
  const clampPt = (e: React.PointerEvent) => {
    const r = box.current!.getBoundingClientRect();
    const x = (e.clientX - r.left) / r.width, y = (e.clientY - r.top) / r.height;
    return { x: Math.min(area.x + area.w, Math.max(area.x, x)), y: Math.min(area.y + area.h, Math.max(area.y, y)) };
  };
  return (
    <div className="grid gap-2 rounded-xl bg-white p-3 ring-1 ring-line sm:grid-cols-[minmax(0,260px)_1fr]">
      <div
        ref={box}
        className="@container relative aspect-square w-full cursor-crosshair touch-none select-none overflow-hidden rounded-lg bg-black/5"
        onPointerDown={(e) => { (e.target as HTMLElement).setPointerCapture(e.pointerId); start.current = clampPt(e); }}
        onPointerMove={(e) => {
          if (!start.current) return;
          const p = clampPt(e), s0 = start.current;
          setDraft({ x: Math.min(s0.x, p.x), y: Math.min(s0.y, p.y), w: Math.abs(p.x - s0.x), h: Math.abs(p.y - s0.y) });
        }}
        onPointerUp={() => {
          start.current = null;
          if (draft && draft.w > 0.03 && draft.h > 0.02) onChange(draft);
          setDraft(null);
        }}
      >
        <img src={image} alt="" className="pointer-events-none size-full object-cover" draggable={false} />
        <div className="pointer-events-none absolute border border-dashed border-black/30" style={{ left: `${area.x * 100}%`, top: `${area.y * 100}%`, width: `${area.w * 100}%`, height: `${area.h * 100}%` }} />
        <div
          className="pointer-events-none absolute grid place-items-center overflow-hidden rounded border-2 border-brand-500 bg-brand-500/10"
          style={{ left: `${b.x * 100}%`, top: `${b.y * 100}%`, width: `${b.w * 100}%`, height: `${b.h * 100}%` }}
        >
          {kind === "sticker" ? (
            <span className="leading-none" style={{ fontSize: `${Math.min(b.w, b.h) * 80}cqw` }}>🎂</span>
          ) : kind === "image" ? (
            <span className="flex flex-col items-center gap-0.5 text-[10px] font-semibold text-brand-600"><ImagePlus className="size-5" />Ảnh của khách</span>
          ) : (
            <span className="whitespace-nowrap leading-none text-ink" style={{ fontFamily: `"${font}"`, fontSize: `${Math.min(b.h * 70, (b.w * 160) / Math.max(4, sample.length))}cqw` }}>{sample}</span>
          )}
        </div>
      </div>
      <div className="text-xs text-black/60">
        <p className="font-semibold text-ink">Kéo chuột trên ảnh để vẽ khung đặt {kind === "image" ? "ảnh" : kind === "sticker" ? "sticker" : "chữ"}.</p>
        <p className="mt-1">{kind === "sticker"
          ? "Sticker khách chọn luôn nằm giữa khung hồng, cỡ vừa khung; khách không kéo được."
          : kind === "image"
          ? "Ảnh khách tải lên luôn phủ kín khung hồng (tự cắt phần thừa, giữ phần giữa ảnh); khách không kéo được ảnh. Chưa vẽ khung = ảnh phủ kín cả vùng in."
          : "Chữ khách nhập luôn nằm giữa khung hồng và tự co cho vừa khung; khách không kéo được chữ."} Khung chỉ vẽ được trong vùng in (nét đứt xám).</p>
        <p className="mt-1 text-black/45">Bấm "Lưu sản phẩm" để lưu.</p>
      </div>
    </div>
  );
}

/** Giống vị trí mặc định của sticker ở trang sản phẩm: góc trên bên phải vùng in. */
function defaultStickerBox(a: PrintArea): PrintArea {
  const s = Math.min(a.w, a.h) * 0.22;
  return { x: a.x + a.w * 0.82 - s / 2, y: a.y + a.h * 0.18 - s / 2, w: s, h: s };
}

/** Giống vị trí mặc định ở trang sản phẩm khi chỉ có chữ: giữa vùng in. */
function defaultTextBox(a: PrintArea): PrintArea {
  return { x: a.x + a.w * 0.08, y: a.y + a.h * 0.38, w: a.w * 0.84, h: a.h * 0.24 };
}
