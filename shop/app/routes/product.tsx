import { data, Form, Link, redirect, useFetcher, useNavigation, useSearchParams, useSubmit } from "react-router";
import { useEffect, useMemo, useRef, useState } from "react";
import { Check, Image as ImageIcon, ImagePlus, Loader2, Minus, Palette, Plus, ShieldCheck, ShoppingBag, Truck, Zap } from "lucide-react";
import crypto from "node:crypto";
import type { Route } from "./+types/product";
import {
  getBrand, getProduct, listReviews, refreshProductRating, relatedProducts,
  type PersonalizationField, type CartItem,
} from "~/lib/models.server";
import { run } from "~/lib/db.server";
import { extraPriceOf } from "~/lib/shared";
import { commit, getCart, saveCart } from "~/lib/session.server";
import { Breadcrumb } from "~/components/breadcrumb";
import { Countdown } from "~/components/countdown";
import { ProductRow } from "~/components/product-card";
import { Stars } from "~/components/stars";
import { RecentlyViewed } from "~/components/recently-viewed";
import { useLocalList, RECENT_KEY, WISHLIST_KEY } from "~/components/local-list";
import { track } from "~/components/analytics";
import { StudioDesigner, type DesignerHandle, type DesignerState } from "~/components/studio-designer";
import { cn, discountPercent, formatDate, jsonLd, productImage, vnd } from "~/lib/format";
import { sanitizeHtml } from "~/lib/sanitize.server";

export const meta: Route.MetaFunction = ({ data }) => {
  if (!data) return [{ title: "Không tìm thấy sản phẩm" }];
  const p = data.product;
  const desc = p.short || `${p.name} — giá ${p.finalPrice.toLocaleString("vi-VN")}đ`;
  return [
    { title: `${p.name} | ${data.brandName}` },
    { name: "description", content: desc },
    { property: "og:title", content: p.name },
    { property: "og:description", content: desc },
    { property: "og:type", content: "product" },
    ...(p.images[0] ? [{ property: "og:image", content: p.images[0] }] : []),
  ];
};

export async function loader({ params }: Route.LoaderArgs) {
  const product = getProduct(params.slug);
  if (!product) throw data(null, { status: 404 });
  return {
    product: { ...product, description: sanitizeHtml(product.description) },
    related: relatedProducts(product),
    reviews: listReviews({ productId: product.id, limit: 30 }),
    brandName: getBrand().name,
    freeShipFrom: getBrand().freeShipFrom,
  };
}

const FONT_OPTIONS = ["Pacifico", "Dancing Script", "Lobster", "Baloo 2", "Patrick Hand", "Be Vietnam Pro"];

/** Kiểm tra và làm sạch các trường cá nhân hoá khách gửi lên */
function validateOptions(fields: PersonalizationField[], form: FormData, skipRequired = false) {
  const options: Record<string, string> = {};
  const errors: Record<string, string> = {};
  for (const f of fields) {
    const raw = String(form.get(`opt_${f.key}`) ?? "").trim();
    if (!raw) {
      if (f.required && !skipRequired) errors[f.key] = `Vui lòng nhập ${f.label.toLowerCase()}`;
      continue;
    }
    if (f.type === "select" && f.options && !f.options.includes(raw)) errors[f.key] = "Lựa chọn không hợp lệ";
    else if (f.type === "font" && !(f.options?.length ? f.options : FONT_OPTIONS).includes(raw)) errors[f.key] = "Font không hợp lệ";
    else if (f.type === "image" && !/^\/uploads\/[a-z0-9-]+\/[a-f0-9]+\.(jpg|png|webp|gif)$/.test(raw)) errors[f.key] = "Ảnh không hợp lệ";
    else if (f.type === "color" && !/^#[0-9a-f]{6}$/i.test(raw)) errors[f.key] = "Màu không hợp lệ";
    else if (raw.length > (f.maxLength || (f.type === "textarea" ? 500 : 60))) errors[f.key] = `Tối đa ${f.maxLength || 60} ký tự`;
    else options[f.key] = raw;
  }
  return { options, errors };
}

export async function action({ request, params }: Route.ActionArgs) {
  const product = getProduct(params.slug);
  if (!product) throw data(null, { status: 404 });
  const form = await request.formData();
  const intent = form.get("intent");

  if (intent === "review") {
    const name = String(form.get("name") || "").trim().slice(0, 60);
    const content = String(form.get("content") || "").trim().slice(0, 1000);
    const rating = Math.min(5, Math.max(1, Number(form.get("rating")) || 5));
    if (!name || !content) return { reviewError: "Vui lòng nhập tên và nội dung đánh giá" };
    run("INSERT INTO reviews (product_id, name, rating, content) VALUES (?, ?, ?, ?)", product.id, name, rating, content);
    refreshProductRating(product.id);
    return { reviewOk: true };
  }

  const design = String(form.get("design") || "");
  const hasDesign = /^\/uploads\/designs\/[a-f0-9]+\.(png|jpg|webp)$/.test(design);
  // Có thiết kế từ Studio thì không bắt buộc điền các trường cá nhân hoá
  const { options, errors } = validateOptions(product.personalization, form, hasDesign);
  if (Object.keys(errors).length) return { errors };
  const qty = Math.min(99, Math.max(1, Number(form.get("qty")) || 1));
  const cart = await getCart(request);
  const item: CartItem = { key: crypto.randomBytes(6).toString("hex"), productId: product.id, qty, options };
  if (hasDesign) item.design = design;
  // gộp với dòng giống hệt (cùng sản phẩm, cùng tuỳ chọn)
  const same = cart.items.find((i) => i.productId === item.productId && JSON.stringify(i.options) === JSON.stringify(options) && i.design === item.design);
  const items = same ? cart.items.map((i) => (i === same ? { ...i, qty: Math.min(99, i.qty + qty) } : i)) : [...cart.items, item];
  saveCart(cart.session, items, cart.voucher);
  const headers = { "Set-Cookie": await commit(cart.session) };
  if (intent === "buy") throw redirect("/checkout", { headers });
  return data({ added: true, at: Date.now() }, { headers });
}

export default function ProductPage({ loaderData, actionData }: Route.ComponentProps) {
  const { product: p, related, reviews, freeShipFrom } = loaderData;
  const nav = useNavigation();
  const busy = nav.state !== "idle" && nav.formData?.get("intent") !== "review";
  const [img, setImg] = useState(0);
  const [qty, setQty] = useState(1);
  const [opts, setOpts] = useState<Record<string, string>>({});
  const recent = useLocalList(RECENT_KEY, 20);
  const wish = useLocalList(WISHLIST_KEY);
  const errors = (actionData as any)?.errors as Record<string, string> | undefined;
  const added = (actionData as any)?.added;
  // Tự thiết kế ngay trên trang sản phẩm (sản phẩm bật Studio)
  const [sp] = useSearchParams();
  const [designing, setDesigning] = useState(p.studio && sp.get("thiet-ke") === "1");
  const [dState, setDState] = useState<DesignerState>({ layers: 0, outside: 0 });
  const [uploading, setUploading] = useState(false);
  const [designErr, setDesignErr] = useState("");
  const designer = useRef<DesignerHandle>(null);
  const designBox = useRef<HTMLDivElement>(null);
  const submit = useSubmit();
  const hasDesign = designing && dState.layers > 0;
  const onSubmit = async (e: React.FormEvent<HTMLFormElement>) => {
    if (!hasDesign) return; // không thiết kế → gửi form như bình thường
    e.preventDefault();
    setDesignErr("");
    if (dState.outside > 0) {
      setDesignErr("Thiết kế có phần nằm ngoài vùng in. Kéo vào trong khung nét đứt rồi đặt lại nhé.");
      designBox.current?.scrollIntoView({ behavior: "smooth", block: "center" });
      return;
    }
    const submitter = (e.nativeEvent as SubmitEvent).submitter as HTMLButtonElement | null;
    const fd = new FormData(e.currentTarget);
    fd.set("intent", submitter?.value || "cart");
    setUploading(true);
    try {
      fd.set("design", await designer.current!.upload(p.id));
      submit(fd, { method: "post", preventScrollReset: true });
    } catch (err) {
      setDesignErr((err as Error).message);
    } finally {
      setUploading(false);
    }
  };
  const working = busy || uploading;

  useEffect(() => {
    recent.pushFront(p.id);
    setImg(0);
    setOpts({});
    setDesigning(p.studio && new URLSearchParams(window.location.search).get("thiet-ke") === "1");
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [p.id]);
  useEffect(() => {
    if (added) track("AddToCart", { content_ids: [p.id], value: p.finalPrice * qty, currency: "VND" });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [(actionData as any)?.at]);

  const extra = useMemo(() => extraPriceOf(p, opts), [p, opts]);
  const unit = p.finalPrice + extra;
  const compare = p.flash ? p.price : p.comparePrice;
  const off = discountPercent(p.finalPrice, compare);
  const textField = p.personalization.find((f) => f.type === "text");
  const fontField = p.personalization.find((f) => f.type === "font");
  const colorField = p.personalization.find((f) => f.type === "color");
  const images = p.images.length ? p.images : [productImage([])];

  return (
    <div className="container-x">
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{
          __html: jsonLd({
            "@context": "https://schema.org",
            "@type": "Product",
            name: p.name,
            image: p.images,
            description: p.short,
            offers: { "@type": "Offer", priceCurrency: "VND", price: p.finalPrice, availability: "https://schema.org/InStock" },
            ...(p.ratingCount ? { aggregateRating: { "@type": "AggregateRating", ratingValue: p.rating, reviewCount: p.ratingCount } } : {}),
          }),
        }}
      />
      <Breadcrumb items={[...(p.categorySlug ? [{ label: p.categoryName!, to: `/c/${p.categorySlug}` }] : []), { label: p.name }]} />
      <div className="grid gap-8 lg:grid-cols-2">
        {/* Gallery */}
        <div ref={designBox} className={cn(!designing && "lg:sticky lg:top-[calc(var(--header-h)+1rem)] lg:self-start")}>
          {p.studio && (
            <div role="tablist" aria-label="Chế độ xem" className="mb-3 grid grid-cols-2 gap-1 rounded-full bg-black/5 p-1 text-sm font-semibold">
              <button type="button" role="tab" aria-selected={!designing} onClick={() => setDesigning(false)} className={cn("flex items-center justify-center gap-1.5 rounded-full py-2", !designing ? "bg-white shadow-sm" : "text-black/50")}>
                <ImageIcon className="size-4" /> Ảnh sản phẩm
              </button>
              <button type="button" role="tab" aria-selected={designing} onClick={() => setDesigning(true)} className={cn("flex items-center justify-center gap-1.5 rounded-full py-2", designing ? "bg-white text-brand-600 shadow-sm" : "text-black/50")}>
                <Palette className="size-4" /> Tự thiết kế
              </button>
            </div>
          )}
          {designing ? (
            <StudioDesigner ref={designer} image={productImage(p.images)} printArea={p.printArea} printPx={p.printPx} tools={p.studioTools} onState={setDState} />
          ) : (
          <>
          <div className="relative aspect-square overflow-hidden rounded-3xl bg-brand-50">
            <img src={images[img]} alt={p.name} className="size-full object-cover" />
            {textField && opts[textField.key] && (
              <div className="pointer-events-none absolute inset-x-0 bottom-[12%] text-center">
                <span
                  className="inline-block rounded-xl bg-white/70 px-4 py-1 text-3xl backdrop-blur sm:text-5xl"
                  style={{ fontFamily: fontField && opts[fontField.key] ? `"${opts[fontField.key]}"` : '"Pacifico"', color: colorField && opts[colorField.key] ? opts[colorField.key] : "#3a2c28" }}
                >
                  {opts[textField.key]}
                </span>
                <div className="mt-1 text-[11px] text-black/50">Xem trước minh hoạ</div>
              </div>
            )}
            {off > 0 && <span className="chip absolute left-3 top-3 !bg-brand-500 !text-white">-{off}%</span>}
          </div>
          {images.length > 1 && (
            <div className="no-scrollbar mt-3 flex gap-2 overflow-x-auto">
              {images.map((src, i) => (
                <button key={src + i} onClick={() => setImg(i)} className={cn("size-16 shrink-0 overflow-hidden rounded-xl ring-2 sm:size-20", i === img ? "ring-brand-500" : "ring-transparent")}>
                  <img src={src} alt="" className="size-full object-cover" />
                </button>
              ))}
            </div>
          )}
          </>
          )}
        </div>

        {/* Info */}
        <div>
          <h1 className="font-display text-2xl font-extrabold leading-tight sm:text-3xl">{p.name}</h1>
          <div className="mt-2 flex flex-wrap items-center gap-3 text-sm text-black/50">
            {p.ratingCount > 0 && <a href="#reviews" className="flex items-center gap-1"><Stars value={p.rating} /> {p.rating} ({p.ratingCount} đánh giá)</a>}
            {p.sold > 0 && <span>Đã bán {p.sold}</span>}
          </div>
          {p.flash && (
            <div className="mt-4 flex flex-wrap items-center gap-2 rounded-2xl bg-ink px-4 py-2.5 text-white">
              <Zap className="size-4 fill-yellow-300 text-yellow-300" /> <span className="font-bold">Flash sale</span>
              <span className="ml-auto text-sm opacity-70">Kết thúc sau</span> <Countdown to={p.flash.endsAt} className="text-sm" />
            </div>
          )}
          <div className="mt-4 flex items-baseline gap-3 rounded-2xl bg-brand-50 px-4 py-3">
            <span className="text-3xl font-extrabold text-brand-600">{vnd(unit)}</span>
            {compare > p.finalPrice && <span className="text-black/40 line-through">{vnd(compare + extra)}</span>}
            {extra > 0 && <span className="text-xs text-black/50">(gồm {vnd(extra)} tuỳ chọn)</span>}
          </div>
          {p.short && <p className="mt-4 text-black/70">{p.short}</p>}

          <Form method="post" onSubmit={onSubmit} className="mt-6 grid gap-4">
            {hasDesign && p.personalization.length > 0 && (
              <p className="rounded-xl bg-mint-100 px-3 py-2 text-sm text-mint-600">Bạn đã có thiết kế riêng nên các ô bên dưới không bắt buộc, điền thêm nếu muốn shop lưu ý.</p>
            )}
            {p.personalization.map((f) => (
              <FieldInput key={f.key} f={hasDesign ? { ...f, required: false } : f} value={opts[f.key] || ""} error={errors?.[f.key]} onChange={(v) => setOpts((o) => ({ ...o, [f.key]: v }))} />
            ))}
            <div className="flex items-center gap-3">
              <span className="label !mb-0">Số lượng</span>
              <div className="flex items-center rounded-full bg-white ring-1 ring-black/10">
                <button type="button" className="p-2.5" onClick={() => setQty(Math.max(1, qty - 1))} aria-label="Giảm"><Minus className="size-4" /></button>
                <input name="qty" value={qty} onChange={(e) => setQty(Math.max(1, Math.min(99, Number(e.target.value) || 1)))} className="w-10 bg-transparent text-center font-semibold outline-none" inputMode="numeric" />
                <button type="button" className="p-2.5" onClick={() => setQty(Math.min(99, qty + 1))} aria-label="Tăng"><Plus className="size-4" /></button>
              </div>
            </div>
            <div className="fixed inset-x-0 bottom-16 z-20 flex gap-2 border-t border-black/5 bg-white p-3 sm:static sm:border-0 sm:bg-transparent sm:p-0">
              <button name="intent" value="cart" className="btn-outline flex-1 whitespace-nowrap !px-3 !py-3" disabled={working}>
                {working ? <Loader2 className="size-4 animate-spin" /> : <ShoppingBag className="size-4" />} Thêm vào giỏ
              </button>
              <button name="intent" value="buy" className="btn-primary flex-1 whitespace-nowrap !px-3 !py-3" disabled={working}>Mua ngay</button>
              <button type="button" onClick={() => wish.toggle(p.id)} className="btn-ghost !px-3 ring-1 ring-black/10" aria-label="Yêu thích">
                <span className={wish.has(p.id) ? "text-brand-500" : ""}>{wish.has(p.id) ? "♥" : "♡"}</span>
              </button>
            </div>
            {designErr && <p className="rounded-xl bg-red-50 px-3 py-2 text-sm text-red-700">{designErr}</p>}
            {uploading && <p className="text-sm text-black/50">Đang lưu thiết kế và tạo file in…</p>}
            {added && (
              <div className="flex items-center justify-between rounded-2xl bg-mint-100 px-4 py-3 text-sm text-mint-600">
                <span className="flex items-center gap-2"><Check className="size-4" /> Đã thêm vào giỏ hàng</span>
                <Link to="/cart" className="font-semibold underline">Xem giỏ</Link>
              </div>
            )}
          </Form>

          {p.studio && !designing && (
            <button type="button" onClick={() => { setDesigning(true); designBox.current?.scrollIntoView({ behavior: "smooth", block: "start" }); }} className="mt-4 flex w-full items-center gap-3 rounded-2xl bg-mint-100 p-4 text-left text-mint-600 hover:shadow">
              <Palette className="size-6 shrink-0" />
              <div><div className="font-semibold">Tự thiết kế sản phẩm này</div><div className="text-sm opacity-80">Thêm chữ, ảnh, sticker và xem trước ngay trên sản phẩm</div></div>
            </button>
          )}

          <div className="mt-6 grid gap-2 text-sm text-black/70">
            <div className="flex items-center gap-2"><Truck className="size-4 text-brand-500" /> Miễn phí giao hàng cho đơn từ {vnd(freeShipFrom)}</div>
            <div className="flex items-center gap-2"><ShieldCheck className="size-4 text-brand-500" /> Gửi ảnh duyệt mẫu qua Zalo trước khi sản xuất</div>
          </div>

          {p.description && (
            <div className="mt-8">
              <h2 className="mb-2 text-xl font-bold">Mô tả sản phẩm</h2>
              <div className="prose-shop" dangerouslySetInnerHTML={{ __html: p.description }} />
            </div>
          )}
        </div>
      </div>

      <Reviews reviews={reviews} actionData={actionData} />

      {related.length > 0 && (
        <section className="mt-12">
          <h2 className="section-title mb-4">Có thể bạn cũng thích</h2>
          <ProductRow items={related} />
        </section>
      )}
      <RecentlyViewed excludeId={p.id} />
    </div>
  );
}

function FieldInput({ f, value, error, onChange }: { f: PersonalizationField; value: string; error?: string; onChange: (v: string) => void }) {
  const name = `opt_${f.key}`;
  const label = (
    <label className="label" htmlFor={name}>
      {f.label} {f.required && <span className="text-brand-500">*</span>}
      {f.extraPrice ? <span className="ml-1 text-xs font-normal text-black/50">(+{vnd(f.extraPrice)})</span> : null}
    </label>
  );
  const err = error && <p className="mt-1 text-xs text-red-600">{error}</p>;
  if (f.type === "select")
    return (
      <div>{label}
        <div className="flex flex-wrap gap-2">
          {f.options?.map((o) => (
            <label key={o} className={cn("cursor-pointer rounded-full px-4 py-2 text-sm ring-1", value === o ? "bg-brand-500 text-white ring-brand-500" : "bg-white ring-black/10")}>
              <input type="radio" name={name} value={o} checked={value === o} onChange={() => onChange(o)} className="sr-only" />{o}
            </label>
          ))}
        </div>{err}
      </div>
    );
  if (f.type === "font") {
    const fonts = f.options?.length ? f.options : FONT_OPTIONS;
    return (
      <div>{label}
        <div className="grid grid-cols-3 gap-2">
          {fonts.map((o) => (
            <label key={o} className={cn("cursor-pointer rounded-xl px-2 py-2 text-center text-lg ring-1", value === o ? "bg-brand-50 ring-2 ring-brand-500" : "bg-white ring-black/10")} style={{ fontFamily: `"${o}"` }}>
              <input type="radio" name={name} value={o} checked={value === o} onChange={() => onChange(o)} className="sr-only" />Abc
              <div className="font-sans text-[10px] text-black/50">{o}</div>
            </label>
          ))}
        </div>{err}
      </div>
    );
  }
  if (f.type === "color") {
    const colors = f.options?.length ? f.options : ["#3a2c28", "#ef6a3f", "#e94e77", "#2f8f6b", "#2563eb", "#ffffff"];
    return (
      <div>{label}
        <div className="flex gap-2">
          {colors.map((c) => (
            <label key={c} className={cn("size-9 cursor-pointer rounded-full ring-2 ring-offset-2", value === c ? "ring-brand-500" : "ring-black/10")} style={{ background: c }}>
              <input type="radio" name={name} value={c} checked={value === c} onChange={() => onChange(c)} className="sr-only" />
            </label>
          ))}
        </div>{err}
      </div>
    );
  }
  if (f.type === "image") return <div>{label}<ImageUpload name={name} value={value} onChange={onChange} />{err}</div>;
  if (f.type === "textarea")
    return (
      <div>{label}
        <textarea id={name} name={name} value={value} maxLength={f.maxLength || 500} rows={3} placeholder={f.placeholder} onChange={(e) => onChange(e.target.value)} className="input" />{err}
      </div>
    );
  return (
    <div>{label}
      <input id={name} name={name} value={value} maxLength={f.maxLength || 60} placeholder={f.placeholder} onChange={(e) => onChange(e.target.value)} className="input" />
      {f.maxLength && <div className="mt-1 text-right text-xs text-black/40">{value.length}/{f.maxLength}</div>}
      {err}
    </div>
  );
}

export function ImageUpload({ name, value, onChange }: { name: string; value: string; onChange: (v: string) => void }) {
  const fetcher = useFetcher<{ url?: string; error?: string }>();
  const ref = useRef<HTMLInputElement>(null);
  useEffect(() => {
    if (fetcher.data?.url) onChange(fetcher.data.url);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fetcher.data]);
  return (
    <div className="flex items-center gap-3">
      <input type="hidden" name={name} value={value} />
      <input
        ref={ref}
        type="file"
        accept="image/*"
        className="hidden"
        onChange={(e) => {
          const file = e.target.files?.[0];
          if (!file) return;
          const fd = new FormData();
          fd.set("file", file);
          fetcher.submit(fd, { method: "post", action: "/api/upload", encType: "multipart/form-data" });
        }}
      />
      <button type="button" onClick={() => ref.current?.click()} className="grid size-20 place-items-center overflow-hidden rounded-2xl border-2 border-dashed border-brand-300 bg-brand-50 text-brand-500">
        {fetcher.state !== "idle" ? <Loader2 className="animate-spin" /> : value ? <img src={value} alt="" className="size-full object-cover" /> : <ImagePlus />}
      </button>
      <div className="text-xs text-black/50">
        {value ? "Đã tải ảnh lên — bấm để đổi ảnh khác" : "Tải ảnh của bạn (JPG, PNG, tối đa 8MB)"}
        {fetcher.data?.error && <p className="text-red-600">{fetcher.data.error}</p>}
      </div>
    </div>
  );
}

function Reviews({ reviews, actionData }: { reviews: Route.ComponentProps["loaderData"]["reviews"]; actionData: any }) {
  const [rating, setRating] = useState(5);
  return (
    <section id="reviews" className="mt-12 grid gap-6 lg:grid-cols-[1fr_360px]">
      <div>
        <h2 className="section-title mb-4">Đánh giá ({reviews.length})</h2>
        {!reviews.length && <p className="text-black/50">Chưa có đánh giá nào. Hãy là người đầu tiên!</p>}
        <div className="grid gap-3">
          {reviews.map((r) => (
            <div key={r.id} className="rounded-2xl bg-white p-4 ring-1 ring-black/5">
              <div className="flex items-center gap-2">
                <span className="font-semibold">{r.name}</span><Stars value={r.rating} />
                <span className="ml-auto text-xs text-black/40">{formatDate(r.created_at)}</span>
              </div>
              <p className="mt-2 text-sm text-black/70">{r.content}</p>
              {r.images.length > 0 && <div className="mt-2 flex gap-2">{r.images.map((src) => <img key={src} src={src} alt="" className="size-20 rounded-xl object-cover" />)}</div>}
            </div>
          ))}
        </div>
      </div>
      <Form method="post" className="card h-fit p-5">
        <h3 className="font-bold">Viết đánh giá</h3>
        <input type="hidden" name="intent" value="review" />
        <input type="hidden" name="rating" value={rating} />
        <div className="my-3 flex gap-1 text-2xl">
          {[1, 2, 3, 4, 5].map((i) => (
            <button type="button" key={i} onClick={() => setRating(i)} className={i <= rating ? "text-amber-400" : "text-black/15"} aria-label={`${i} sao`}>★</button>
          ))}
        </div>
        <input name="name" placeholder="Tên của bạn" className="input mb-2" maxLength={60} required />
        <textarea name="content" placeholder="Cảm nhận về sản phẩm..." className="input mb-2" rows={3} maxLength={1000} required />
        <button className="btn-dark w-full">Gửi đánh giá</button>
        {actionData?.reviewOk && <p className="mt-2 text-sm text-mint-600">Cảm ơn bạn! Đánh giá sẽ hiển thị sau khi được duyệt.</p>}
        {actionData?.reviewError && <p className="mt-2 text-sm text-red-600">{actionData.reviewError}</p>}
      </Form>
    </section>
  );
}
