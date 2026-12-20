import { data, Form, Link, redirect } from "react-router";
import { useRef, useState } from "react";
import { Plus, Trash2 } from "lucide-react";
import type { Route } from "./+types/product-edit";
import { all, get, run, tx } from "~/lib/db.server";
import { getProduct, listCategories, listCollections, listOccasions, type PersonalizationField } from "~/lib/models.server";
import { requireAdmin } from "~/lib/session.server";
import { ErrorMsg, Flash, ImagesField, PageHead, SaveBar } from "~/components/admin-ui";
import { productImage, slugify } from "~/lib/format";
import { clampPrintPx, DEFAULT_STICKERS, parsePrintArea, splitStickers, type PrintArea } from "~/lib/shared";
import { isVisualField, sanitizeTemplate, type Template } from "~/lib/template";
import { aiConfig } from "~/lib/ai.server";
import { cn } from "~/lib/format";
import { emptyTemplate, TemplateBuilder } from "~/components/template-builder";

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
    ai: (({ enabled, provider, limit, prompt }) => ({ enabled, provider, limit, prompt }))(aiConfig()),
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
  // Bật mẫu in: chữ / ảnh / sticker in lên sản phẩm nằm trong mẫu; trường cá nhân hoá chỉ còn thông tin thêm cho shop
  const studio = !!f.get("studio");
  const hasTpl = f.has("template");
  const template = hasTpl ? sanitizeTemplate(s("template")) : null;
  if (studio && hasTpl) {
    if (!template?.layers.length) return { error: "Mẫu in chưa có lớp nào" };
    personalization = personalization.filter((x) => !isVisualField(x));
  }
  const id = params.id === "new" ? null : Number(params.id);
  const clash = get<{ id: number }>("SELECT id FROM products WHERE slug = ?", slug);
  if (clash && clash.id !== id) return { error: `Đường dẫn "${slug}" đã được dùng` };
  const tags = s("tags").split(",").map((t) => slugify(t)).filter(Boolean);
  const values = [
    name, slug, s("short"), s("description"), price, Math.round(Number(s("compare_price")) || 0), s("images") || "[]",
    Number(s("category_id")) || null, JSON.stringify(tags), JSON.stringify(f.getAll("occasions").map(String)),
    JSON.stringify(personalization), studio ? 1 : 0, f.get("active") ? 1 : 0, f.get("featured") ? 1 : 0,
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
    if (hasTpl) run("UPDATE products SET template = ? WHERE id = ?", template?.layers.length ? JSON.stringify(template) : "", pid);
    run("DELETE FROM collection_products WHERE product_id = ?", pid);
    for (const c of collections) run("INSERT INTO collection_products (collection_id, product_id) VALUES (?, ?)", c, pid);
    return pid;
  });
  throw redirect(`/admin/products/${newId}?saved=1`);
}

type Tab = "general" | "custom" | "info";

/** Trang thêm / sửa sản phẩm, bố cục theo plugin AI Photo Preview (WooCommerce):
 *  cột chính = tên, mô tả, hộp "Dữ liệu sản phẩm" (tab Chung / Cá nhân hoá & AI / Thông tin thêm) và khối "Mẫu cá nhân hoá";
 *  cột bên = Đăng, Danh mục, Thẻ & dịp, Ảnh sản phẩm. */
export default function ProductEdit({ loaderData: d, actionData }: Route.ComponentProps) {
  const p = d.product;
  const [area, setArea] = useState<PrintArea>(parsePrintArea(p?.printArea));
  const [studio, setStudio] = useState(p ? p.studio : false);
  const [tpl, setTpl] = useState<Template>(() => p?.template || emptyTemplate(parsePrintArea(p?.printArea)));
  const [tab, setTab] = useState<Tab>(p?.studio ? "custom" : "general");
  const image = productImage(p?.images || []);
  const tabs: [Tab, string][] = [["general", "Chung"], ["custom", "Cá nhân hoá & AI"], ["info", "Thông tin thêm"]];
  return (
    <>
      <PageHead title={p ? `Sửa sản phẩm: ${p.name}` : "Thêm sản phẩm mới"}>
        {p && <a href={`/p/${p.slug}`} target="_blank" rel="noreferrer" className="btn-ghost ring-1 ring-black/10">Xem trên shop</a>}
      </PageHead>
      <Flash msg={d.saved ? "Đã lưu sản phẩm" : null} />
      <ErrorMsg msg={actionData?.error} />
      <Form method="post" key={p?.id ?? "new"} className="grid gap-4 lg:grid-cols-[minmax(0,1fr)_300px]">
        {studio && <input type="hidden" name="template" value={JSON.stringify(sanitizeTemplate(tpl))} />}
        <div className="grid min-w-0 content-start gap-4">
          {/* Tên & mô tả */}
          <div className="card grid gap-3 p-4">
            <input name="name" defaultValue={p?.name} placeholder="Tên sản phẩm *" aria-label="Tên sản phẩm" className="input !py-3 font-display !text-lg font-bold" required />
            <label><span className="label">Đường dẫn <span className="font-normal text-black/65">(để trống sẽ tự tạo)</span></span>
              <div className="flex items-center rounded-xl border border-line bg-black/[.02] pl-3 text-sm text-black/65">/p/<input name="slug" defaultValue={p?.slug} className="w-full bg-transparent px-1 py-2.5 text-ink outline-none" /></div>
            </label>
            <label><span className="label">Mô tả chi tiết <span className="font-normal text-black/65">(HTML: &lt;p&gt;, &lt;ul&gt;, &lt;img&gt;…)</span></span><textarea name="description" defaultValue={p?.description} rows={8} className="input font-mono text-xs" /></label>
          </div>

          {/* Dữ liệu sản phẩm */}
          <div className="card overflow-hidden">
            <div className="flex flex-wrap items-center gap-x-3 gap-y-1 border-b border-line px-4 py-3">
              <span className="font-semibold">Dữ liệu sản phẩm</span>
              <span className="text-xs text-black/65">— Sản phẩm đơn giản</span>
            </div>
            <div className="grid sm:grid-cols-[170px_minmax(0,1fr)]">
              <nav className="flex gap-1 overflow-x-auto border-b border-line bg-black/[.02] p-2 sm:flex-col sm:border-b-0 sm:border-r" aria-label="Dữ liệu sản phẩm">
                {tabs.map(([k, l]) => (
                  <button type="button" key={k} onClick={() => setTab(k)} aria-pressed={tab === k}
                    className={cn("shrink-0 rounded-lg px-3 py-2 text-left text-sm", tab === k ? "bg-white font-semibold text-brand-600 shadow-sm ring-1 ring-line" : "text-black/75 hover:bg-white/70")}>{l}</button>
                ))}
              </nav>
              <div className="min-w-0 p-4">
                <div className={cn("grid gap-3", tab !== "general" && "hidden")}>
                  <Row label="Giá bán thường (đ) *"><input name="price" type="number" min={0} defaultValue={p?.price} className="input" required /></Row>
                  <Row label="Giá gốc gạch ngang (đ)"><input name="compare_price" type="number" min={0} defaultValue={p?.comparePrice || ""} className="input" /></Row>
                  <Row label="Mô tả ngắn"><textarea name="short" defaultValue={p?.short} rows={2} className="input" /></Row>
                </div>
                <div className={cn("grid gap-4", tab !== "custom" && "hidden")}>
                  <Row label="Bật cá nhân hoá">
                    <label className="flex items-start gap-2 text-sm">
                      <input type="checkbox" name="studio" checked={studio} onChange={(e) => setStudio(e.target.checked)} className="mt-1 accent-brand-500" />
                      <span>Khách tải ảnh, nhập chữ theo mẫu in và xem trước ngay trên ảnh sản phẩm. Ô ảnh bật "AI vẽ lại" bắt khách tạo ảnh xem thử trước khi thêm vào giỏ.</span>
                    </label>
                  </Row>
                  {studio && (
                    <>
                      <Row label="AI vẽ ảnh">
                        {d.ai.enabled ? (
                          <p className="rounded-xl bg-mint-100 px-3 py-2 text-xs text-mint-600">Đang bật · {d.ai.provider === "mock" ? "chế độ thử (không gọi AI)" : d.ai.provider} · {d.ai.limit ? `${d.ai.limit} lượt vẽ thử / khách / ngày` : "không giới hạn lượt"} · <Link to="/admin/ai" className="underline">Cấu hình AI</Link></p>
                        ) : (
                          <p className="rounded-xl bg-amber-50 px-3 py-2 text-xs text-amber-800">Chưa bật. Vào <Link to="/admin/ai" className="font-semibold underline">Cấu hình AI vẽ ảnh</Link> để chọn nhà cung cấp và nhập API key.</p>
                        )}
                      </Row>
                      <Row label="Kiểu vẽ & prompt">
                        <StylesField tpl={tpl} setTpl={setTpl} defaultPrompt={d.ai.prompt} />
                      </Row>
                      <Row label="Mockup xem trước">
                        <PrintAreaEditor image={image} a={area} setA={setArea} />
                      </Row>
                    </>
                  )}
                </div>
                <div className={cn(tab !== "info" && "hidden")}>
                  <PersonalizationEditor key={studio ? "info" : "all"} infoOnly={studio} initial={(p?.personalization || []).filter((x) => !studio || !isVisualField(x))} />
                </div>
              </div>
            </div>
          </div>
          {!studio && (["x", "y", "w", "h"] as const).map((k) => <input key={k} type="hidden" name={`print_${k}`} value={Math.round(area[k] * 1000) / 10} />)}
          <input type="hidden" name="print_px" value={clampPrintPx(p?.printPx)} />

          {/* Mẫu cá nhân hoá */}
          {studio && <TemplateBuilder tpl={tpl} setTpl={setTpl} image={image} area={area} aiOn={d.ai.enabled} />}
        </div>

        {/* Cột bên */}
        <div className="grid h-fit gap-4 lg:sticky lg:top-4">
          <div className="card overflow-hidden">
            <div className="border-b border-line px-4 py-3 font-semibold">Đăng</div>
            <div className="grid gap-2 p-4 text-sm">
              <label className="flex items-center gap-2"><input type="checkbox" name="active" defaultChecked={p ? p.active : true} className="accent-brand-500" /> Đang bán (hiện trên shop)</label>
              <label className="flex items-center gap-2"><input type="checkbox" name="featured" defaultChecked={p?.featured} className="accent-brand-500" /> Sản phẩm nổi bật</label>
              {p && <p className="text-xs text-black/65">Đã bán {p.sold} · {p.ratingCount} đánh giá</p>}
            </div>
            <div className="flex items-center justify-between gap-2 border-t border-line bg-black/[.02] px-4 py-3">
              {p ? <a href={`/p/${p.slug}`} target="_blank" rel="noreferrer" className="text-xs text-brand-600 underline">Xem trước</a> : <span />}
              <button className="btn-primary !py-2">{p ? "Cập nhật" : "Đăng sản phẩm"}</button>
            </div>
          </div>
          <SideBox title="Danh mục sản phẩm">
            <select name="category_id" defaultValue={p?.categoryId ?? ""} className="input">
              <option value="">— Không —</option>
              {d.categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
            <span className="mt-2 block text-xs font-semibold text-black/75">Bộ sưu tập</span>
            <div className="mt-1 grid max-h-40 gap-1 overflow-y-auto text-sm">
              {d.collections.map((c) => <label key={c.id} className="flex items-center gap-1.5"><input type="checkbox" name="collections" value={c.id} defaultChecked={d.inCollections.includes(c.id)} className="accent-brand-500" />{c.name}</label>)}
            </div>
          </SideBox>
          <SideBox title="Thẻ & dịp tặng">
            <input name="tags" defaultValue={p?.tags.join(", ")} placeholder="nguoi-yeu, ban-be" className="input" aria-label="Tag" />
            <p className="mt-1 text-xs text-black/65">Cách nhau dấu phẩy. Tag người nhận cho trang Gợi ý quà: nguoi-yeu, ban-be, bo-me, dong-nghiep, thay-co, be-yeu.</p>
            <div className="mt-2 grid grid-cols-2 gap-1 text-sm">
              {d.occasions.map((o) => <label key={o.id} className="flex items-center gap-1.5"><input type="checkbox" name="occasions" value={o.slug} defaultChecked={p?.occasions.includes(o.slug)} className="accent-brand-500" />{o.name}</label>)}
            </div>
          </SideBox>
          <SideBox title="Ảnh sản phẩm">
            <p className="mb-2 text-xs text-black/65">Ảnh đầu tiên là ảnh chính, cũng là mockup để ghép bản xem trước.</p>
            <ImagesField name="images" defaultValue={p?.images} />
          </SideBox>
          <SaveBar label={p ? "Cập nhật sản phẩm" : "Đăng sản phẩm"} />
        </div>
      </Form>
    </>
  );
}

function Row({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="grid gap-1 sm:grid-cols-[150px_minmax(0,1fr)] sm:gap-3">
      <span className="pt-2 text-sm font-semibold text-ink">{label}</span>
      <div className="min-w-0">{children}</div>
    </div>
  );
}

function SideBox({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="card overflow-hidden">
      <div className="border-b border-line px-4 py-3 font-semibold">{title}</div>
      <div className="p-4">{children}</div>
    </div>
  );
}

/** "Kiểu vẽ & prompt": mỗi dòng một kiểu "Tên kiểu | prompt"; để trống dùng prompt mặc định của shop. */
function StylesField({ tpl, setTpl, defaultPrompt }: { tpl: Template; setTpl: React.Dispatch<React.SetStateAction<Template>>; defaultPrompt: string }) {
  const [text, setText] = useState(() => tpl.styles.map((s) => `${s.name} | ${s.prompt}`).join("\n"));
  return (
    <div>
      <textarea rows={5} value={text} className="input font-mono text-xs"
        placeholder={"Chibi | Redraw this photo as a cute chibi cartoon...\nSơn dầu | Repaint this photo as a classic oil painting..."}
        onChange={(e) => {
          const raw = e.target.value;
          setText(raw);
          const styles = raw.split("\n").map((l) => l.split("|")).filter((x) => x.length >= 2 && x[0].trim() && x.slice(1).join("|").trim())
            .map((x) => ({ name: x[0].trim(), prompt: x.slice(1).join("|").trim() }));
          setTpl((t) => ({ ...t, styles }));
        }} />
      <p className="mt-1 text-xs text-black/65">Mỗi dòng một kiểu: <code>Tên kiểu | prompt</code>. Có từ 2 kiểu trở lên thì khách được chọn. Để trống sẽ dùng prompt mặc định:</p>
      <p className="mt-1 rounded-lg bg-black/[.03] p-2 text-[11px] text-black/70">{defaultPrompt}</p>
    </div>
  );
}

const TYPE_LABEL: Record<PersonalizationField["type"], string> = {
  text: "Chữ 1 dòng", textarea: "Đoạn văn", select: "Lựa chọn", font: "Chọn font", color: "Chọn màu", image: "Tải ảnh", sticker: "Chọn sticker",
};

function PersonalizationEditor({ initial, infoOnly }: { initial: PersonalizationField[]; infoOnly: boolean }) {
  const [fields, setFields] = useState<PersonalizationField[]>(initial);
  const types = infoOnly ? (["text", "textarea", "select", "image"] as const) : FIELD_TYPES;
  const set = (i: number, patch: Partial<PersonalizationField>) => setFields((fs) => fs.map((f, k) => (k === i ? { ...f, ...patch } : f)));
  return (
    <div className="card p-4">
      <input type="hidden" name="personalization" value={JSON.stringify(infoOnly ? fields.map((f) => (["text", "image"].includes(f.type) ? { ...f, noPreview: true } : f)) : fields)} />
      <div className="mb-3 flex items-center justify-between">
        <div>
          <span className="font-semibold">{infoOnly ? "Thông tin thêm (không in lên sản phẩm)" : "Trường cá nhân hoá"}</span>
          <p className="text-xs text-black/65">{infoOnly ? "VD: lời nhắn cho shop, ngày giao mong muốn… Chữ, ảnh, sticker in lên sản phẩm đặt trong Mẫu in ở trên." : "Khách điền khi đặt: tên in, lời nhắn, font, màu, ảnh..."}</p>
        </div>
        <button type="button" onClick={() => setFields([...fields, { key: "", label: "", type: "text", required: false }])} className="btn-outline !py-1.5"><Plus className="size-4" /> Thêm trường</button>
      </div>
      <div className="grid gap-2">
        {fields.map((f, i) => (
          <div key={i} className="grid gap-2 rounded-xl bg-black/[.03] p-3 sm:grid-cols-[1fr_140px_90px_90px_auto]">
            <input value={f.label} onChange={(e) => set(i, { label: e.target.value })} placeholder="Nhãn, VD: Tên in lên móc khoá" className="input !py-1.5" />
            <select value={f.type} onChange={(e) => set(i, { type: e.target.value as any })} className="input !py-1.5">
              {types.map((t) => <option key={t} value={t}>{infoOnly && t === "image" ? "Ảnh tham khảo" : TYPE_LABEL[t]}</option>)}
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
            {(f.type === "text" || f.type === "textarea") && (
              <input value={f.placeholder || ""} onChange={(e) => set(i, { placeholder: e.target.value })} placeholder="Gợi ý hiển thị trong ô nhập" className="input !py-1.5 sm:col-span-5" />
            )}
          </div>
        ))}
        {!fields.length && <p className="text-sm text-black/60">Chưa có trường nào — sản phẩm bán như hàng thường.</p>}
      </div>
    </div>
  );
}

/** Vùng in trong Studio: kéo chuột trên ảnh để vẽ khung, hoặc nhập số %. */
function PrintAreaEditor({ image, a, setA }: { image: string; a: PrintArea; setA: React.Dispatch<React.SetStateAction<PrintArea>> }) {
  const box = useRef<HTMLDivElement>(null);
  const start = useRef<{ x: number; y: number } | null>(null);
  const pct = (v: number) => Math.round(v * 1000) / 10;
  const at = (e: React.PointerEvent) => {
    const r = box.current!.getBoundingClientRect();
    return { x: Math.min(1, Math.max(0, (e.clientX - r.left) / r.width)), y: Math.min(1, Math.max(0, (e.clientY - r.top) / r.height)) };
  };
  const set = (k: keyof PrintArea, v: string) => setA((o) => parsePrintArea({ ...o, [k]: (Number(v) || 0) / 100 }));
  return (
    <div className="grid max-w-md gap-3">
      <div>
        <p className="text-xs text-black/65">Kéo chuột trên ảnh chính để vẽ chỗ đặt mẫu in (VD: thân cốc, không gồm quai). Bản xem trước cho khách = ảnh này + mẫu in ghép vào khung. Nên vẽ đúng tỉ lệ khung in.</p>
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
          <label key={k}><span className="mb-0.5 block text-black/75">{l}</span>
            <input name={`print_${k}`} type="number" step="0.1" min={0} max={100} value={pct(a[k])} onChange={(e) => set(k, e.target.value)} className="input !px-2 !py-1.5" />
          </label>
        ))}
      </div>
    </div>
  );
}
