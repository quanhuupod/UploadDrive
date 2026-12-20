import { data, Form, Link, redirect, useFetcher, useNavigation, useSubmit } from "react-router";
import { useEffect, useMemo, useRef, useState } from "react";
import { Check, Eye, ImagePlus, Loader2, Minus, Plus, RefreshCw, ShieldCheck, ShoppingBag, Sparkles, Truck, X, Zap } from "lucide-react";
import crypto from "node:crypto";
import type { Route } from "./+types/product";
import {
  getBrand, getProduct, listReviews, refreshProductRating, relatedProducts,
  type PersonalizationField, type CartItem,
} from "~/lib/models.server";
import { get, run } from "~/lib/db.server";
import { DEFAULT_STICKERS, extraPriceOf } from "~/lib/shared";
import { designToOptions, emptyData, inputLayers, isVisualField, validateDesign, type DesignData } from "~/lib/template";
import { commit, getCart, getCustomer, saveCart } from "~/lib/session.server";
import { aiConfig, aiLeft, clientIp, effectiveTemplate, validArt } from "~/lib/ai.server";
import { Breadcrumb } from "~/components/breadcrumb";
import { Countdown } from "~/components/countdown";
import { ProductRow } from "~/components/product-card";
import { Stars } from "~/components/stars";
import { RecentlyViewed } from "~/components/recently-viewed";
import { useLocalList, RECENT_KEY, WISHLIST_KEY } from "~/components/local-list";
import { track } from "~/components/analytics";
import { PhotoEditor, PreviewModal, TemplateInputs, TemplatePreview, type DesignerHandle } from "~/components/template-designer";
import { cn, discountPercent, formatDate, jsonLd, productImage, vnd } from "~/lib/format";
import { sanitizeHtml } from "~/lib/sanitize.server";
import { TwoTone } from "~/components/two-tone";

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

export async function loader({ params, request }: Route.LoaderArgs) {
  const found = getProduct(params.slug);
  if (!found) throw data(null, { status: 404 });
  const product = { ...found, template: effectiveTemplate(found.template) };
  const customer = await getCustomer(request);
  const hasAi = !!product.studio && !!product.template?.layers.some((l) => l.type === "photo" && l.ai);
  const reviewed = customer ? !!get("SELECT 1 FROM reviews WHERE product_id = ? AND customer_id = ?", product.id, customer.id) : false;
  return {
    reviewer: customer ? { name: customer.name, reviewed } : null,
    ai: hasAi ? { left: aiLeft(clientIp(request), customer?.id ?? null), limit: aiConfig().limit } : null,
    product: { ...product, description: sanitizeHtml(product.description) },
    related: relatedProducts(product),
    reviews: listReviews({ productId: product.id, limit: 30 }),
    brandName: getBrand().name,
    freeShipFrom: getBrand().freeShipFrom,
  };
}

const FONT_OPTIONS = ["Pacifico", "Dancing Script", "Lobster", "Baloo 2", "Patrick Hand", "Be Vietnam Pro"];

/** Kiểm tra và làm sạch các trường cá nhân hoá khách gửi lên */
function validateOptions(fields: PersonalizationField[], form: FormData) {
  const options: Record<string, string> = {};
  const errors: Record<string, string> = {};
  for (const f of fields) {
    const raw = String(form.get(`opt_${f.key}`) ?? "").trim();
    if (!raw) {
      if (f.required) errors[f.key] = `Vui lòng nhập ${f.label.toLowerCase()}`;
      continue;
    }
    if (f.type === "select" && f.options && !f.options.includes(raw)) errors[f.key] = "Lựa chọn không hợp lệ";
    else if (f.type === "font" && !(f.options?.length ? f.options : FONT_OPTIONS).includes(raw)) errors[f.key] = "Font không hợp lệ";
    else if (f.type === "image" && !/^\/uploads\/[a-z0-9-]+\/[a-f0-9]+\.(jpg|png|webp|gif)$/.test(raw)) errors[f.key] = "Ảnh không hợp lệ";
    else if (f.type === "sticker" && !(f.options?.length ? f.options : DEFAULT_STICKERS).includes(raw)) errors[f.key] = "Sticker không hợp lệ";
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
    // Chỉ khách đã đăng nhập mới được đánh giá, mỗi tài khoản 1 lần / sản phẩm
    const customer = await getCustomer(request);
    if (!customer) return data({ reviewError: "Vui lòng đăng nhập để viết đánh giá" }, { status: 401 });
    if (get("SELECT 1 FROM reviews WHERE product_id = ? AND customer_id = ?", product.id, customer.id))
      return { reviewError: "Bạn đã đánh giá sản phẩm này rồi" };
    const name = (String(form.get("name") || "").trim() || customer.name || "Khách hàng").slice(0, 60);
    const content = String(form.get("content") || "").trim().slice(0, 1000);
    const rating = Math.min(5, Math.max(1, Number(form.get("rating")) || 5));
    if (!content) return { reviewError: "Vui lòng nhập nội dung đánh giá" };
    run("INSERT INTO reviews (product_id, customer_id, name, rating, content) VALUES (?, ?, ?, ?, ?)", product.id, customer.id, name, rating, content);
    refreshProductRating(product.id);
    return { reviewOk: true };
  }

  const design = String(form.get("design") || "");
  const hasDesign = /^\/uploads\/designs\/[a-f0-9]+\.(png|jpg|webp)$/.test(design);
  const tpl = product.studio ? effectiveTemplate(product.template) : null;
  const info = validateOptions(tpl ? product.personalization.filter((f) => !isVisualField(f)) : product.personalization, form);
  let options = info.options;
  const errors = { ...info.errors };
  if (tpl) {
    // Mẫu in: kiểm tra những gì khách điền theo từng ô của mẫu (giống plugin AI Photo Preview)
    let raw: unknown = {};
    try { raw = JSON.parse(String(form.get("tpl") || "{}")); } catch { /* bỏ qua */ }
    const v = validateDesign(tpl, raw);
    Object.assign(errors, v.errors);
    // ảnh AI phải đúng là ảnh shop đã vẽ cho ảnh khách tải lên ở ô này
    for (const l of tpl.layers) {
      if (l.type === "photo" && l.ai && v.data.a?.[l.id] && !validArt(v.data.a[l.id], product.id, l.id, v.data.u[l.id] || ""))
        errors[l.id] = `Ảnh AI của "${l.label}" không khớp, bạn bấm "Vẽ bằng AI" lại nhé`;
    }
    options = { ...designToOptions(tpl, v.data), ...options };
    if (!Object.keys(errors).length && inputLayers(tpl).length && !hasDesign) return { designError: "Bạn tạo ảnh xem trước rồi mới thêm vào giỏ nhé." };
  }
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
  const [qty, setQty] = useState(1);
  const [opts, setOpts] = useState<Record<string, string>>({});
  const recent = useLocalList(RECENT_KEY, 20);
  const wish = useLocalList(WISHLIST_KEY);
  const added = (actionData as any)?.added;
  // Mẫu in nhiều lớp (logic AI Photo Preview): khách điền vào các ô admin đặt sẵn, xem trước ngay trên ảnh sản phẩm
  const tpl = p.studio ? p.template : null;
  const infoFields = tpl ? p.personalization.filter((f) => !isVisualField(f)) : p.personalization;
  const [D, setD] = useState<DesignData>(emptyData);
  const [clientErr, setClientErr] = useState<Record<string, string>>({});
  const errors = { ...((actionData as any)?.errors as Record<string, string> | undefined), ...clientErr };
  const started = !!tpl && (Object.values(D.t).some((v) => v.trim()) || Object.values(D.u).some(Boolean) || Object.values(D.s).some(Boolean) || Object.keys(D.o).length > 0 || Object.keys(D.f).length > 0);
  const hasPreview = started;
  // "preview" = đang xem ảnh xem trước; số = đang xem ảnh sản phẩm thứ mấy
  const [view, setView] = useState<"preview" | number>(0);
  const dSig = JSON.stringify(D);
  useEffect(() => { if (hasPreview) setView("preview"); }, [dSig, hasPreview]);
  const showingPreview = hasPreview && view === "preview";
  const [uploading, setUploading] = useState(false);
  const [designErr, setDesignErr] = useState("");
  const [editing, setEditing] = useState<string | null>(null);
  const [bigPreview, setBigPreview] = useState<string | null>(null);
  const preview = useRef<DesignerHandle>(null);
  const formRef = useRef<HTMLFormElement>(null);
  const galleryRef = useRef<HTMLDivElement>(null);
  const submit = useSubmit();
  useEffect(() => { setDesignErr((actionData as any)?.designError || ""); }, [actionData]);

  // Bản nháp: lưu những gì khách đang làm dở, lần sau vào hỏi có dùng lại không
  const draftKey = `mq-design-${p.id}`;
  const [draft, setDraft] = useState<DesignData | null>(null);
  useEffect(() => {
    if (!tpl) return;
    try {
      const d = JSON.parse(localStorage.getItem(draftKey) || "null") as { data?: DesignData } | null;
      if (d?.data && (Object.values(d.data.t || {}).some(Boolean) || Object.values(d.data.u || {}).some(Boolean) || Object.values(d.data.s || {}).some(Boolean))) setDraft({ ...emptyData(), ...d.data });
    } catch { /* bỏ qua */ }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [p.id]);
  useEffect(() => {
    if (!started || draft) return;
    const t = setTimeout(() => { try { localStorage.setItem(draftKey, JSON.stringify({ data: D, at: Date.now() })); } catch { /* đầy bộ nhớ */ } }, 400);
    return () => clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [dSig, started, draft]);
  useEffect(() => { if (added) { try { localStorage.removeItem(draftKey); } catch { /* bỏ qua */ } } }, [(actionData as any)?.at]);

  // Mobile: ô nhập nằm dưới ảnh → khi ảnh xem trước khuất màn hình thì hiện nút để kéo lên xem
  const [galleryOff, setGalleryOff] = useState(false);
  useEffect(() => {
    const el = galleryRef.current;
    if (!el || !hasPreview) return;
    const io = new IntersectionObserver(([e]) => setGalleryOff(e.intersectionRatio < 0.35), { threshold: [0, 0.35, 1] });
    io.observe(el);
    return () => io.disconnect();
  }, [hasPreview]);
  // Mobile: khi ảnh lớn đã khuất, ghim ảnh xem trước ở trên cùng (dưới header), cập nhật theo nội dung khách nhập.
  // Bấm × để ẩn; nhập/chọn gì mới thì hiện lại. +/− để phóng to xem chi tiết.
  const [mini, setMini] = useState("");
  const [dockHidden, setDockHidden] = useState(false);
  const [zoom, setZoom] = useState(1);
  useEffect(() => { setDockHidden(false); }, [dSig]);
  useEffect(() => {
    if (!hasPreview || !galleryOff) return;
    let alive = true;
    const t = setTimeout(() => {
      preview.current?.snapshot(640).then((u) => alive && setMini(u)).catch(() => {});
    }, 200);
    return () => { alive = false; clearTimeout(t); };
  }, [hasPreview, galleryOff, dSig]);
  // Chỉ ghim khi khách đang thao tác ở khối cá nhân hoá (đã chạm/nhập vào và khối đó còn trên màn hình)
  const panelRef = useRef<HTMLDivElement>(null);
  const [touched, setTouched] = useState(false);
  const [panelOn, setPanelOn] = useState(false);
  useEffect(() => {
    const el = panelRef.current;
    if (!el) return;
    const io = new IntersectionObserver(([e]) => setPanelOn(e.isIntersecting), { rootMargin: "-40% 0px 0px 0px" });
    io.observe(el);
    return () => io.disconnect();
  }, []);
  const dock = hasPreview && touched && panelOn && galleryOff && !dockHidden && !editing && !bigPreview;
  const dockScroll = useRef<HTMLDivElement>(null);
  useEffect(() => {
    // phóng to/thu nhỏ quanh tâm ảnh
    const el = dockScroll.current;
    if (el) el.scrollTo({ left: (el.scrollWidth - el.clientWidth) / 2, top: (el.scrollHeight - el.clientHeight) / 2 });
  }, [zoom]);

  /** Kiểm tra ô bắt buộc của mẫu; thiếu thì báo và cuộn tới ô đó. */
  const checkDesign = () => {
    if (!tpl) return true;
    const { errors: e } = validateDesign(tpl, D);
    setClientErr(e);
    const first = Object.keys(e)[0];
    if (!first) return true;
    setDesignErr(e[first]);
    document.querySelector(`[data-tpl-field="${first}"]`)?.scrollIntoView({ behavior: "smooth", block: "center" });
    return false;
  };
  const send = async (intent: string) => {
    if (!tpl || !formRef.current) return;
    setDesignErr("");
    if (!checkDesign()) return;
    if (infoFields.some((f) => f.required && !(opts[f.key] || "").trim())) {
      setDesignErr("Bạn điền đủ các ô có dấu * giúp shop nhé.");
      return;
    }
    const fd = new FormData(formRef.current);
    fd.set("intent", intent);
    fd.set("tpl", JSON.stringify(D));
    setUploading(true);
    try {
      fd.set("design", await preview.current!.upload(p.id));
      setBigPreview(null);
      submit(fd, { method: "post", preventScrollReset: true });
    } catch (err) {
      setDesignErr((err as Error).message);
    } finally {
      setUploading(false);
    }
  };
  const onSubmit = (e: React.FormEvent<HTMLFormElement>) => {
    if (!tpl) return; // sản phẩm thường → gửi form như bình thường
    e.preventDefault();
    const submitter = (e.nativeEvent as SubmitEvent).submitter as HTMLButtonElement | null;
    send(submitter?.value || "cart");
  };
  const openBig = () => {
    if (!checkDesign()) return;
    setBigPreview("");
    preview.current?.snapshot(1200).then(setBigPreview).catch(() => setBigPreview(null));
  };
  const working = busy || uploading;

  useEffect(() => {
    recent.pushFront(p.id);
    setView(0);
    setOpts({});
    setD(emptyData());
    setClientErr({});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [p.id]);
  useEffect(() => {
    if (added) track("AddToCart", { content_ids: [p.id], value: p.finalPrice * qty, currency: "VND" });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [(actionData as any)?.at]);

  const extra = useMemo(() => extraPriceOf(p, tpl ? { ...designToOptions(tpl, D), ...opts } : opts), [p, tpl, D, opts]);
  const unit = p.finalPrice + extra;
  const compare = p.flash ? p.price : p.comparePrice;
  const off = discountPercent(p.finalPrice, compare);
  const textField = p.personalization.find((f) => f.type === "text");
  const fontField = p.personalization.find((f) => f.type === "font");
  const colorField = p.personalization.find((f) => f.type === "color");
  const images = p.images.length ? p.images : [productImage([])];
  const setData = (fn: (d: DesignData) => DesignData) => { setD(fn); setClientErr({}); setDesignErr(""); };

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
        {/* Gallery: ảnh sản phẩm; khách điền gì ở khối cá nhân hoá thì bản xem trước thành ảnh đầu tiên */}
        <div ref={galleryRef} className="scroll-mt-[calc(var(--header-h)+0.75rem)] lg:sticky lg:top-[calc(var(--header-h)+1rem)] lg:self-start">
          {tpl && hasPreview && (
            <div className={cn(!showingPreview && "hidden")}>
              <TemplatePreview ref={preview} tpl={tpl} data={D} image={productImage(p.images)} area={p.printArea} onTap={() => setEditing("")} />
            </div>
          )}
          {!showingPreview && (
          <div className="relative aspect-square overflow-hidden rounded-3xl bg-brand-50">
            <img src={images[typeof view === "number" ? view : 0]} alt={p.name} className="size-full object-cover" />
            {!tpl && textField && opts[textField.key] && (
              <div className="pointer-events-none absolute inset-x-0 bottom-[12%] text-center">
                <span
                  className="inline-block rounded-xl bg-white/70 px-4 py-1 text-3xl backdrop-blur sm:text-5xl"
                  style={{ fontFamily: fontField && opts[fontField.key] ? `"${opts[fontField.key]}"` : '"Pacifico"', color: colorField && opts[colorField.key] ? opts[colorField.key] : "#3a2c28" }}
                >
                  {opts[textField.key]}
                </span>
                <div className="mt-1 text-[11px] text-black/65">Xem trước minh hoạ</div>
              </div>
            )}
            {off > 0 && <span className="chip absolute left-3 top-3 !bg-brand-500 !text-ink">-{off}%</span>}
          </div>
          )}
          {(images.length > 1 || hasPreview) && (
            <div className="no-scrollbar mt-3 flex gap-2 overflow-x-auto">
              {hasPreview && (
                <button type="button" onClick={() => setView("preview")} className={cn("relative size-16 shrink-0 overflow-hidden rounded-xl bg-brand-50 ring-2 sm:size-20", showingPreview ? "ring-brand-500" : "ring-transparent")}>
                  <img src={images[0]} alt="" className="size-full object-cover opacity-60" />
                  <span className="absolute inset-0 grid place-items-center text-[10px] font-bold text-brand-600"><span className="grid place-items-center gap-0.5"><Eye className="size-4" />Xem trước</span></span>
                </button>
              )}
              {images.map((src, i) => (
                <button type="button" key={src + i} onClick={() => setView(i)} className={cn("size-16 shrink-0 overflow-hidden rounded-xl ring-2 sm:size-20", view === i ? "ring-brand-500" : "ring-transparent")}>
                  <img src={src} alt="" className="size-full object-cover" />
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Info */}
        <div className="min-w-0">
          <h1 className="font-display text-2xl font-extrabold leading-tight sm:text-3xl">{p.name}</h1>
          <div className="mt-2 flex flex-wrap items-center gap-3 text-sm text-black/65">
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
            <span className="font-display text-3xl font-black text-brand-600">{vnd(unit)}</span>
            {compare > p.finalPrice && <span className="text-black/60 line-through">{vnd(compare + extra)}</span>}
            {extra > 0 && <span className="text-xs text-black/65">(gồm {vnd(extra)} tuỳ chọn)</span>}
          </div>
          {p.short && <p className="mt-4 text-black/80">{p.short}</p>}

          <Form ref={formRef} method="post" onSubmit={onSubmit} className={cn("mt-6 grid grid-cols-[minmax(0,1fr)] gap-4", dock && "max-sm:[&_input]:scroll-mt-[calc(var(--header-h)+min(34vh,280px)+1rem)] max-sm:[&_textarea]:scroll-mt-[calc(var(--header-h)+min(34vh,280px)+1rem)]")}>
            {(infoFields.length > 0 || (tpl && (inputLayers(tpl).length > 0 || tpl.options.length > 0))) && (
              <div ref={panelRef} onFocusCapture={() => setTouched(true)} onPointerDownCapture={() => setTouched(true)} className="grid grid-cols-[minmax(0,1fr)] gap-4 rounded-3xl bg-sky-50 p-4 ring-1 ring-sky-100 sm:p-5">
                <div className="flex items-start gap-3">
                  <span className="grid size-9 shrink-0 place-items-center rounded-xl bg-white text-brand-500 shadow-sm"><Sparkles className="size-4" /></span>
                  <div>
                    <h2 className="font-display text-base font-extrabold">Cá nhân hoá món quà</h2>
                    {tpl ? (
                      <p className="flex items-center gap-1.5 text-xs text-black/70"><Eye className="size-3.5 shrink-0" /> Tải ảnh, nhập chữ — xem trước ngay bên ảnh sản phẩm.</p>
                    ) : (
                      <p className="text-xs text-black/70">Điền thông tin để shop làm riêng cho bạn.</p>
                    )}
                  </div>
                </div>
                {draft && (
                  <div className="rounded-2xl bg-white p-3 text-sm ring-1 ring-brand-200" role="dialog" aria-labelledby="draft-h">
                    <b id="draft-h" className="block">Bạn có thiết kế đang làm dở</b>
                    <p className="mt-0.5 text-xs text-black/70">Dùng lại ảnh và chữ lần trước bạn đã điền cho sản phẩm này?</p>
                    <div className="mt-2 flex gap-2">
                      <button type="button" className="btn-primary !px-3 !py-1.5 text-xs" onClick={() => { setData(() => draft); setDraft(null); setTouched(true); }}>Dùng lại thiết kế này</button>
                      <button type="button" className="btn-outline !px-3 !py-1.5 text-xs" onClick={() => { try { localStorage.removeItem(draftKey); } catch { /* bỏ qua */ } setDraft(null); }}>Làm mới từ đầu</button>
                    </div>
                  </div>
                )}
                {tpl && <TemplateInputs tpl={tpl} data={D} setData={setData} errors={errors} onEdit={(id) => setEditing(id)} ai={loaderData.ai ? { ...loaderData.ai, productId: p.id } : null} />}
                {infoFields.map((f) => (
                  <FieldInput key={f.key} f={f} value={opts[f.key] || ""} error={errors?.[f.key]} onChange={(v) => setOpts((o) => ({ ...o, [f.key]: v }))} />
                ))}
                {tpl && inputLayers(tpl).length > 0 && (
                  <button type="button" onClick={openBig} className="btn-outline w-full"><Eye className="size-4" /> Xem trước sản phẩm</button>
                )}
              </div>
            )}
            <div className="flex items-center gap-3">
              <span className="label !mb-0">Số lượng</span>
              <div className="flex items-center rounded-full bg-white ring-1 ring-black/10">
                <button type="button" className="p-2.5" onClick={() => setQty(Math.max(1, qty - 1))} aria-label="Giảm"><Minus className="size-4" /></button>
                <input name="qty" value={qty} onChange={(e) => setQty(Math.max(1, Math.min(99, Number(e.target.value) || 1)))} className="w-10 bg-transparent text-center font-semibold outline-none" inputMode="numeric" />
                <button type="button" className="p-2.5" onClick={() => setQty(Math.min(99, qty + 1))} aria-label="Tăng"><Plus className="size-4" /></button>
              </div>
            </div>
            {dock && (
              <div className="fixed inset-x-0 top-[var(--header-h)] z-20 border-b border-line bg-white shadow-lg shadow-black/5 sm:hidden">
                <div ref={dockScroll} className="no-scrollbar relative mx-auto h-[min(34vh,280px)] overflow-auto overscroll-contain">
                  <div className="flex min-h-full min-w-full items-center justify-center p-2" style={{ width: `${zoom * 100}%`, height: `${zoom * 100}%` }}>
                    {mini ? (
                      <img src={mini} alt="Ảnh xem trước" className="aspect-square h-full max-w-none rounded-2xl object-contain" />
                    ) : (
                      <Loader2 className="size-6 animate-spin text-brand-500" />
                    )}
                  </div>
                </div>
                <button type="button" onClick={() => { setDockHidden(true); setZoom(1); }} aria-label="Ẩn ảnh xem trước"
                  className="absolute right-2 top-2 grid size-8 place-items-center rounded-full bg-white/90 text-black/75 shadow ring-1 ring-black/5"><X className="size-4" /></button>
                <div className="absolute bottom-2 right-2 grid overflow-hidden rounded-xl bg-white shadow ring-1 ring-black/5">
                  <button type="button" onClick={() => setZoom((z) => Math.min(3, z + 0.5))} disabled={zoom >= 3} aria-label="Phóng to" className="grid size-8 place-items-center border-b border-black/5 disabled:opacity-30"><Plus className="size-4" /></button>
                  <button type="button" onClick={() => setZoom((z) => Math.max(1, z - 0.5))} disabled={zoom <= 1} aria-label="Thu nhỏ" className="grid size-8 place-items-center disabled:opacity-30"><Minus className="size-4" /></button>
                </div>
              </div>
            )}
            <div className="fixed inset-x-0 bottom-0 z-20 flex gap-2 border-t border-black/5 bg-white p-3 pb-[max(.75rem,env(safe-area-inset-bottom))] sm:static sm:border-0 sm:bg-transparent sm:p-0">
              <button name="intent" value="cart" className="btn-outline flex-1 whitespace-nowrap !px-3 !py-3" disabled={working}>
                {working ? <Loader2 className="size-4 animate-spin" /> : <ShoppingBag className="size-4" />} Thêm vào giỏ
              </button>
              <button name="intent" value="buy" className="btn-primary flex-1 whitespace-nowrap !px-3 !py-3" disabled={working}>Mua ngay</button>
              <button type="button" onClick={() => wish.toggle(p.id)} className="btn-ghost !px-3 ring-1 ring-black/10" aria-label="Yêu thích">
                <span className={wish.has(p.id) ? "text-brand-500" : ""}>{wish.has(p.id) ? "♥" : "♡"}</span>
              </button>
            </div>
            {designErr && <p className="rounded-xl bg-red-50 px-3 py-2 text-sm text-red-700" role="alert">{designErr}</p>}
            {uploading && <p className="text-sm text-black/65">Đang lưu ảnh xem trước và tạo file in…</p>}
            {added && (
              <div className="flex items-center justify-between rounded-2xl bg-mint-100 px-4 py-3 text-sm text-mint-600">
                <span className="flex items-center gap-2"><Check className="size-4" /> Đã thêm vào giỏ hàng</span>
                <Link to="/cart" className="font-semibold underline">Xem giỏ</Link>
              </div>
            )}
          </Form>
          {tpl && editing !== null && (
            <PhotoEditor tpl={tpl} data={D} start={editing} onClose={() => setEditing(null)}
              onSave={(ut) => { setD((d) => ({ ...d, ut: { ...d.ut, ...ut } })); setEditing(null); setView("preview"); }} />
          )}
          {tpl && bigPreview !== null && (
            <PreviewModal src={bigPreview} busy={working} onClose={() => setBigPreview(null)} onAdd={() => send("cart")} />
          )}

          <div className="mt-4 grid grid-cols-3 gap-2 text-center text-[11px] leading-snug text-black/75 sm:text-xs">
            {[
              { icon: Truck, t: "Freeship", d: `Đơn từ ${vnd(freeShipFrom)}` },
              { icon: ShieldCheck, t: "Duyệt mẫu", d: "Gửi qua Zalo trước khi làm" },
              { icon: RefreshCw, t: "Đổi mới", d: "Nếu lỗi do shop" },
            ].map(({ icon: I, t, d }) => (
              <div key={t} className="flex flex-col items-center gap-1 rounded-2xl bg-brand-50 px-2 py-3">
                <I className="size-5 text-brand-500" />
                <b className="font-display text-ink">{t}</b>
                <span>{d}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {p.description && (
        <section className="mt-5 rounded-3xl bg-sky-50 p-4 sm:mt-8 ring-1 ring-sky-100 sm:p-8">
          <h2 className="section-title mb-3"><TwoTone text="Mô tả sản phẩm" /></h2>
          <div className="prose-shop max-w-3xl" dangerouslySetInnerHTML={{ __html: p.description }} />
        </section>
      )}

      <Reviews reviews={reviews} actionData={actionData} reviewer={loaderData.reviewer} slug={p.slug} />

      {related.length > 0 && (
        <section className="mt-8 sm:mt-10">
          <h2 className="section-title mb-4"><TwoTone text="Có thể bạn cũng thích" /></h2>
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
      {f.extraPrice ? <span className="ml-1 text-xs font-normal text-black/65">(+{vnd(f.extraPrice)})</span> : null}
    </label>
  );
  const err = error && <p className="mt-1 text-xs text-red-600">{error}</p>;
  if (f.type === "select")
    return (
      <div>{label}
        <div className="flex flex-wrap gap-2">
          {f.options?.map((o) => (
            <label key={o} className={cn("cursor-pointer rounded-full px-4 py-2 text-sm ring-1", value === o ? "bg-brand-500 text-ink ring-brand-500" : "bg-white ring-black/10")}>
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
              <div className="font-sans text-[10px] text-black/65">{o}</div>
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
  if (f.type === "sticker") {
    const list = f.options?.length ? f.options : DEFAULT_STICKERS;
    return (
      <div>{label}
        <input type="hidden" name={name} value={value} />
        <div className="flex flex-wrap gap-1.5">
          {list.map((s) => (
            <button type="button" key={s} onClick={() => onChange(value === s ? "" : s)} aria-pressed={value === s} className={cn("grid size-11 place-items-center rounded-xl text-2xl ring-1", value === s ? "bg-brand-50 ring-2 ring-brand-500" : "bg-white ring-black/10")}>{s}</button>
          ))}
        </div>
        {value && <button type="button" onClick={() => onChange("")} className="mt-1 text-xs text-black/65 underline">Bỏ sticker</button>}
        {err}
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
      {f.maxLength && <div className="mt-1 text-right text-xs text-black/60">{value.length}/{f.maxLength}</div>}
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
          fd.set("folder", "customer");
          fetcher.submit(fd, { method: "post", action: "/api/upload", encType: "multipart/form-data" });
        }}
      />
      <button type="button" onClick={() => ref.current?.click()} className="grid size-20 place-items-center overflow-hidden rounded-2xl border-2 border-dashed border-brand-300 bg-brand-50 text-brand-500">
        {fetcher.state !== "idle" ? <Loader2 className="animate-spin" /> : value ? <img src={value} alt="" className="size-full object-cover" /> : <ImagePlus />}
      </button>
      <div className="text-xs text-black/65">
        {value ? "Đã tải ảnh lên — bấm để đổi ảnh khác" : "Tải ảnh của bạn (JPG, PNG, tối đa 8MB)"}
        {fetcher.data?.error && <p className="text-red-600">{fetcher.data.error}</p>}
      </div>
    </div>
  );
}

function Reviews({ reviews, actionData, reviewer, slug }: { reviews: Route.ComponentProps["loaderData"]["reviews"]; actionData: any; reviewer: Route.ComponentProps["loaderData"]["reviewer"]; slug: string }) {
  const [rating, setRating] = useState(5);
  return (
    <section id="reviews" className="mt-4 grid scroll-mt-[calc(var(--header-h)+1rem)] gap-4 rounded-3xl bg-brand-50 p-4 sm:mt-6 sm:gap-6 ring-1 ring-brand-100 sm:p-8 lg:grid-cols-[1fr_360px]">
      <div>
        <h2 className="section-title mb-3"><TwoTone text="Đánh giá" /> <span className="text-black/55">({reviews.length})</span></h2>
        {!reviews.length && <p className="text-black/65">Chưa có đánh giá nào. Hãy là người đầu tiên!</p>}
        <div className="grid gap-3">
          {reviews.map((r) => (
            <div key={r.id} className="rounded-2xl bg-white p-4 shadow-sm shadow-brand-100">
              <div className="flex items-center gap-2">
                <span className="font-semibold">{r.name}</span><Stars value={r.rating} />
                <span className="ml-auto text-xs text-black/60">{formatDate(r.created_at)}</span>
              </div>
              <p className="mt-2 text-sm text-black/80">{r.content}</p>
              {r.images.length > 0 && <div className="mt-2 flex gap-2">{r.images.map((src) => <img key={src} src={src} alt="" className="size-20 rounded-xl object-cover" />)}</div>}
            </div>
          ))}
        </div>
      </div>
      {!reviewer ? (
        <div className="card h-fit p-5 text-center">
          <h3 className="font-bold">Viết đánh giá</h3>
          <p className="mt-2 text-sm text-black/75">Bạn cần đăng nhập để đánh giá sản phẩm.</p>
          <Link to={`/login?next=${encodeURIComponent(`/p/${slug}#reviews`)}`} className="btn-primary mt-4 w-full">Đăng nhập để đánh giá</Link>
        </div>
      ) : reviewer.reviewed || actionData?.reviewOk ? (
        <div className="card h-fit p-5 text-center">
          <h3 className="font-bold">Cảm ơn bạn đã đánh giá!</h3>
          <p className="mt-2 text-sm text-black/75">{actionData?.reviewOk ? "Đánh giá sẽ hiển thị sau khi được duyệt." : "Bạn đã đánh giá sản phẩm này rồi."}</p>
        </div>
      ) : (
      <Form method="post" className="card h-fit p-5">
        <h3 className="font-bold">Viết đánh giá</h3>
        <input type="hidden" name="intent" value="review" />
        <input type="hidden" name="rating" value={rating} />
        <div className="my-3 flex gap-1 text-2xl">
          {[1, 2, 3, 4, 5].map((i) => (
            <button type="button" key={i} onClick={() => setRating(i)} className={i <= rating ? "text-amber-400" : "text-black/15"} aria-label={`${i} sao`}>★</button>
          ))}
        </div>
        <input name="name" placeholder="Tên hiển thị" defaultValue={reviewer.name} className="input mb-2" maxLength={60} />
        <textarea name="content" placeholder="Cảm nhận về sản phẩm..." className="input mb-2" rows={3} maxLength={1000} required />
        <button className="btn-dark w-full">Gửi đánh giá</button>
        {actionData?.reviewError && <p className="mt-2 text-sm text-red-600">{actionData.reviewError}</p>}
      </Form>
      )}
    </section>
  );
}
