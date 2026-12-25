import { all, get, run, json } from "./db.server";
import { brandDefaults, type Addon, type Brand } from "~/config/brand";
import { clampPrintPx, extraPriceOf, parsePrintArea, type PrintArea } from "./shared";
import { sanitizeTemplate, templateFromLegacy, type Template } from "./template";

/* ---------------- Settings ---------------- */

export function getSetting<T>(key: string, fallback: T): T {
  const row = get<{ value: string }>("SELECT value FROM settings WHERE key = ?", key);
  return row ? json<T>(row.value, fallback) : fallback;
}
export function setSetting(key: string, value: unknown) {
  run(
    "INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
    key,
    JSON.stringify(value),
  );
}
export function getBrand(): Brand {
  const saved = getSetting<Partial<Brand>>("brand", {});
  return {
    ...brandDefaults,
    ...saved,
    bank: { ...brandDefaults.bank, ...(saved.bank || {}) },
    analytics: { ...brandDefaults.analytics, ...(saved.analytics || {}) },
    checkout: {
      ...brandDefaults.checkout,
      ...(saved.checkout || {}),
      prepaidOffer: { ...brandDefaults.checkout.prepaidOffer, ...(saved.checkout?.prepaidOffer || {}) },
    },
  };
}

/* ---------------- Types ---------------- */

export type PersonalizationField = {
  key: string;
  label: string;
  type: "text" | "textarea" | "select" | "font" | "color" | "image" | "sticker";
  required?: boolean;
  maxLength?: number;
  placeholder?: string;
  options?: string[];
  /** true = không hiện lên ảnh xem trước (VD: ghi chú cho shop) — áp dụng cho chữ, ảnh, sticker */
  noPreview?: boolean;
  /** cộng thêm vào giá nếu khách điền/chọn trường này */
  extraPrice?: number;
  /** Trường chữ / ảnh: khung đặt cố định (tỉ lệ theo ảnh sản phẩm). Chữ nằm giữa khung và tự co cho vừa;
   *  ảnh khách phủ kín khung (cắt phần thừa). Trống = vị trí mặc định. */
  textBox?: { x: number; y: number; w: number; h: number };
};

export type Product = {
  id: number;
  slug: string;
  name: string;
  short: string;
  description: string;
  price: number;
  comparePrice: number;
  images: string[];
  categoryId: number | null;
  categoryName?: string;
  categorySlug?: string;
  tags: string[];
  occasions: string[];
  personalization: PersonalizationField[];
  studio: boolean;
  /** vùng in trong Studio (tỉ lệ 0..1 của khung vuông) */
  printArea: PrintArea;
  /** bề ngang file in (px) */
  printPx: number;
  /** mẫu in nhiều lớp (đã lưu, hoặc dựng từ các trường cũ); null = sản phẩm không in theo mẫu */
  template: Template | null;
  active: boolean;
  featured: boolean;
  sold: number;
  rating: number;
  ratingCount: number;
  createdAt: string;
  flash: FlashSale | null;
  /** giá đang áp dụng (đã tính flash sale) */
  finalPrice: number;
};

export type FlashSale = {
  id: number;
  productId: number;
  salePrice: number;
  startsAt: string;
  endsAt: string;
  limitQty: number;
  sold: number;
};

export type Taxon = { id: number; slug: string; name: string; image: string; description: string; sort: number };

const nowIso = () => new Date().toISOString();

function mapFlash(r: any): FlashSale {
  return {
    id: r.id,
    productId: r.product_id,
    salePrice: r.sale_price,
    startsAt: r.starts_at,
    endsAt: r.ends_at,
    limitQty: r.limit_qty,
    sold: r.sold,
  };
}

function activeFlashMap(): Map<number, FlashSale> {
  const now = nowIso();
  const rows = all(
    "SELECT * FROM flash_sales WHERE starts_at <= ? AND ends_at > ? AND (limit_qty = 0 OR sold < limit_qty) ORDER BY sale_price ASC",
    now,
    now,
  );
  const m = new Map<number, FlashSale>();
  for (const r of rows) if (!m.has(r.product_id)) m.set(r.product_id, mapFlash(r));
  return m;
}

function productTemplate(r: any): Template | null {
  const saved = sanitizeTemplate(r.template);
  if (saved && saved.layers.length) return saved;
  return templateFromLegacy(json<PersonalizationField[]>(r.personalization, []), parsePrintArea(r.print_area), clampPrintPx(r.print_px));
}

function mapProduct(r: any, flash: Map<number, FlashSale>): Product {
  const f = flash.get(r.id) || null;
  return {
    id: r.id,
    slug: r.slug,
    name: r.name,
    short: r.short || "",
    description: r.description || "",
    price: r.price,
    comparePrice: r.compare_price || 0,
    images: json<string[]>(r.images, []),
    categoryId: r.category_id,
    categoryName: r.category_name,
    categorySlug: r.category_slug,
    tags: json<string[]>(r.tags, []),
    occasions: json<string[]>(r.occasions, []),
    personalization: json<PersonalizationField[]>(r.personalization, []),
    studio: !!r.studio,
    printArea: parsePrintArea(r.print_area),
    printPx: clampPrintPx(r.print_px),
    template: productTemplate(r),
    active: !!r.active,
    featured: !!r.featured,
    sold: r.sold,
    rating: r.rating,
    ratingCount: r.rating_count,
    createdAt: r.created_at,
    flash: f,
    finalPrice: f ? Math.min(f.salePrice, r.price) : r.price,
  };
}

const productSelect = `SELECT p.*, c.name AS category_name, c.slug AS category_slug
  FROM products p LEFT JOIN categories c ON c.id = p.category_id`;

/* ---------------- Products ---------------- */

export type ProductQuery = {
  categoryId?: number;
  collectionId?: number;
  occasion?: string;
  q?: string;
  sale?: boolean;
  featured?: boolean;
  tag?: string;
  ids?: number[];
  minPrice?: number;
  maxPrice?: number;
  sort?: "newest" | "bestseller" | "price_asc" | "price_desc" | "rating" | "manual";
  page?: number;
  perPage?: number;
  includeInactive?: boolean;
};

export function listProducts(query: ProductQuery = {}) {
  const where: string[] = [];
  const params: any[] = [];
  if (!query.includeInactive) where.push("p.active = 1");
  if (query.categoryId) {
    where.push("p.category_id = ?");
    params.push(query.categoryId);
  }
  if (query.collectionId) {
    where.push("p.id IN (SELECT product_id FROM collection_products WHERE collection_id = ?)");
    params.push(query.collectionId);
  }
  if (query.occasion) {
    where.push("EXISTS (SELECT 1 FROM json_each(p.occasions) WHERE value = ?)");
    params.push(query.occasion);
  }
  if (query.tag) {
    where.push("EXISTS (SELECT 1 FROM json_each(p.tags) WHERE value = ?)");
    params.push(query.tag);
  }
  if (query.featured) where.push("p.featured = 1");
  if (query.ids) {
    if (!query.ids.length) return { items: [] as Product[], total: 0, page: 1, pages: 1 };
    where.push(`p.id IN (${query.ids.map(() => "?").join(",")})`);
    params.push(...query.ids);
  }
  if (query.q) {
    const terms = query.q.trim().toLowerCase().split(/\s+/).filter(Boolean).slice(0, 6);
    for (const t of terms) {
      where.push("(lower(p.name) LIKE ? OR lower(p.tags) LIKE ? OR lower(p.short) LIKE ?)");
      params.push(`%${t}%`, `%${t}%`, `%${t}%`);
    }
  }
  if (query.minPrice) {
    where.push("p.price >= ?");
    params.push(query.minPrice);
  }
  if (query.maxPrice) {
    where.push("p.price <= ?");
    params.push(query.maxPrice);
  }
  const flash = activeFlashMap();
  if (query.sale) {
    const ids = [...flash.keys()];
    where.push(
      `(p.compare_price > p.price${ids.length ? ` OR p.id IN (${ids.map(() => "?").join(",")})` : ""})`,
    );
    params.push(...ids);
  }
  const orders: Record<string, string> =
    {
      newest: "p.created_at DESC, p.id DESC",
      bestseller: "p.sold DESC, p.id DESC",
      price_asc: "p.price ASC",
      price_desc: "p.price DESC",
      rating: "p.rating DESC, p.rating_count DESC",
      manual: query.collectionId
        ? "(SELECT sort FROM collection_products cp WHERE cp.product_id = p.id AND cp.collection_id = " +
          Number(query.collectionId) +
          ") ASC"
        : "p.featured DESC, p.sold DESC",
    };
  const order = (Object.hasOwn(orders, query.sort || "manual") && orders[query.sort || "manual"]) || "p.featured DESC, p.sold DESC";
  const whereSql = where.length ? `WHERE ${where.join(" AND ")}` : "";
  const total = get<{ n: number }>(
    `SELECT COUNT(*) AS n FROM products p ${whereSql}`,
    ...params,
  )!.n;
  const perPage = query.perPage || 24;
  const pages = Math.max(1, Math.ceil(total / perPage));
  const page = Math.min(Math.max(1, query.page || 1), pages);
  const rows = all(
    `${productSelect} ${whereSql} ORDER BY ${order} LIMIT ? OFFSET ?`,
    ...params,
    perPage,
    (page - 1) * perPage,
  );
  return { items: rows.map((r) => mapProduct(r, flash)), total, page, pages };
}

export function getProduct(idOrSlug: number | string, includeInactive = false) {
  const col = typeof idOrSlug === "number" ? "p.id" : "p.slug";
  const r = get(
    `${productSelect} WHERE ${col} = ? ${includeInactive ? "" : "AND p.active = 1"}`,
    idOrSlug,
  );
  return r ? mapProduct(r, activeFlashMap()) : null;
}

export function getProductsByIds(ids: number[]) {
  return listProducts({ ids, perPage: 200 }).items;
}

export function relatedProducts(p: Product, limit = 8) {
  const rows = all(
    `${productSelect} WHERE p.active = 1 AND p.id != ? AND (p.category_id = ? OR EXISTS (
      SELECT 1 FROM json_each(p.occasions) o WHERE o.value IN (SELECT value FROM json_each(?))))
     ORDER BY (p.category_id = ?) DESC, p.sold DESC LIMIT ?`,
    p.id,
    p.categoryId,
    JSON.stringify(p.occasions),
    p.categoryId,
    limit,
  );
  const flash = activeFlashMap();
  return rows.map((r) => mapProduct(r, flash));
}

/* ---------------- Taxonomies ---------------- */

export const listCategories = () => all<Taxon>("SELECT * FROM categories ORDER BY sort, name");
export const listCollections = () => all<Taxon>("SELECT * FROM collections ORDER BY sort, name");
export const listOccasions = () => all<Taxon>("SELECT * FROM occasions ORDER BY sort, name");
export const getCategory = (slug: string) => get<Taxon>("SELECT * FROM categories WHERE slug = ?", slug);
export const getCollection = (slug: string) => get<Taxon>("SELECT * FROM collections WHERE slug = ?", slug);
export const getOccasion = (slug: string) => get<Taxon>("SELECT * FROM occasions WHERE slug = ?", slug);

export function categoryCounts() {
  const rows = all<{ category_id: number; n: number }>(
    "SELECT category_id, COUNT(*) AS n FROM products WHERE active = 1 GROUP BY category_id",
  );
  return Object.fromEntries(rows.map((r) => [r.category_id, r.n])) as Record<number, number>;
}

/* ---------------- Flash sale ---------------- */

export function currentFlashSale() {
  const flash = activeFlashMap();
  if (!flash.size) {
    const next = get("SELECT * FROM flash_sales WHERE starts_at > ? ORDER BY starts_at LIMIT 1", nowIso());
    return { products: [] as Product[], endsAt: null as string | null, nextStartsAt: next?.starts_at ?? null };
  }
  const products = getProductsByIds([...flash.keys()]);
  const endsAt = [...flash.values()].map((f) => f.endsAt).sort()[0];
  return { products, endsAt, nextStartsAt: null };
}

/* ---------------- Combos & vouchers ---------------- */

export type ComboRule =
  | { type: "qty"; minQty: number; percent: number; categoryIds?: number[] }
  | { type: "bundle"; productIds: number[]; price: number };

export type Combo = {
  id: number;
  slug: string;
  name: string;
  description: string;
  image: string;
  rule: ComboRule;
  active: boolean;
};

export function listCombos(includeInactive = false): Combo[] {
  return all(`SELECT * FROM combos ${includeInactive ? "" : "WHERE active = 1"} ORDER BY id`).map((r) => ({
    id: r.id,
    slug: r.slug,
    name: r.name,
    description: r.description,
    image: r.image,
    rule: json<ComboRule>(r.rule, { type: "qty", minQty: 99, percent: 0 }),
    active: !!r.active,
  }));
}

export type Voucher = {
  code: string;
  type: "percent" | "fixed";
  value: number;
  min_order: number;
  max_discount: number;
  uses_left: number;
  expires_at: string | null;
  active: number;
};

export function findVoucher(code: string) {
  const v = get<Voucher>("SELECT * FROM vouchers WHERE code = ? AND active = 1", code.trim().toUpperCase());
  if (!v) return null;
  if (v.uses_left === 0) return null;
  if (v.expires_at && v.expires_at < nowIso()) return null;
  return v;
}

/* ---------------- Cart & pricing ---------------- */

export type CartItem = {
  key: string;
  productId: number;
  qty: number;
  options: Record<string, string>;
  /** ảnh thiết kế từ Studio / Photobooth */
  design?: string;
};

export type PricedLine = CartItem & {
  product: Product;
  unitPrice: number;
  lineTotal: number;
};

export type PaymentMethod = "bank" | "deposit" | "cod";

export type Pricing = {
  lines: PricedLine[];
  subtotal: number;
  combo: { name: string; amount: number } | null;
  /** mã giảm giá đang được áp dụng (null nếu không có hoặc đang nhường cho ưu đãi CK trước) */
  voucher: { code: string; amount: number } | null;
  voucherError: string | null;
  /** khách có mã nhưng chọn ưu đãi CK trước thay vì mã */
  voucherSuspended: { code: string; amount: number } | null;
  /** ưu đãi chuyển khoản toàn bộ: amount = mức giảm nếu chọn CK toàn bộ */
  prepaid: { amount: number; applied: boolean; percent: number };
  addons: (Addon & { qty: number })[];
  addonsTotal: number;
  shipping: number;
  shippingPending: boolean;
  xuUsed: number;
  xuDiscount: number;
  /** số xu tối đa dùng được cho đơn này (0 = không dùng được) */
  xuMax: number;
  xuMin: number;
  total: number;
  payment: PaymentMethod;
  /** số tiền phải chuyển khoản ngay */
  payNow: number;
  /** số tiền thu khi nhận hàng */
  payLater: number;
  qty: number;
};

export type PriceOptions = {
  voucher?: string | null;
  xu?: number;
  xuBalance?: number;
  addons?: string[];
  payment?: PaymentMethod;
  /** khi vừa có mã vừa có ưu đãi CK trước: khách chọn cái nào */
  pick?: "offer" | "coupon" | null;
  /** chưa chọn địa chỉ → chưa tính phí ship */
  shippingPending?: boolean;
};

export const roundUpThousand = (n: number) => Math.ceil(n / 1000) * 1000;

export function priceCart(items: CartItem[], opts: PriceOptions = {}): Pricing {
  const brand = getBrand();
  const cfg = brand.checkout;
  const products = new Map(getProductsByIds([...new Set(items.map((i) => i.productId))]).map((p) => [p.id, p]));
  const lines: PricedLine[] = [];
  for (const it of items) {
    const product = products.get(it.productId);
    if (!product) continue;
    const unitPrice = product.finalPrice + extraPriceOf(product, it.options);
    lines.push({ ...it, product, unitPrice, lineTotal: unitPrice * it.qty });
  }
  const subtotal = lines.reduce((s, l) => s + l.lineTotal, 0);
  const qty = lines.reduce((s, l) => s + l.qty, 0);

  // Combo: áp dụng combo có lợi nhất (không cộng dồn)
  let combo: Pricing["combo"] = null;
  for (const c of listCombos()) {
    let amount = 0;
    if (c.rule.type === "qty") {
      const ids = c.rule.categoryIds;
      const match = lines.filter((l) => !ids?.length || (l.product.categoryId && ids.includes(l.product.categoryId)));
      const q = match.reduce((s, l) => s + l.qty, 0);
      if (q >= c.rule.minQty) amount = Math.round((match.reduce((s, l) => s + l.lineTotal, 0) * c.rule.percent) / 100);
    } else if (c.rule.type === "bundle") {
      const units = c.rule.productIds.map((id) => lines.find((l) => l.productId === id));
      if (units.every(Boolean)) {
        const sets = Math.min(...units.map((u) => u!.qty));
        const normal = units.reduce((s, u) => s + u!.unitPrice, 0);
        amount = Math.max(0, normal - c.rule.price) * sets;
      }
    }
    if (amount > 0 && (!combo || amount > combo.amount)) combo = { name: c.name, amount };
  }

  const afterCombo = subtotal - (combo?.amount || 0);
  let voucher: Pricing["voucher"] = null;
  let voucherError: string | null = null;
  if (opts.voucher) {
    const v = findVoucher(opts.voucher);
    if (!v) voucherError = "Mã giảm giá không hợp lệ hoặc đã hết hạn";
    else if (afterCombo < v.min_order) voucherError = `Đơn tối thiểu ${v.min_order.toLocaleString("vi-VN")}đ để dùng mã này`;
    else voucher = { code: v.code, amount: voucherAmount(v, afterCombo) };
  }

  // Ưu đãi chuyển khoản toàn bộ (không cộng dồn với mã giảm giá)
  const payment: PaymentMethod = opts.payment || "bank";
  const offer = cfg.prepaidOffer;
  const offerAmount =
    lines.length && offer.enabled && offer.percent > 0 && afterCombo >= offer.minOrder
      ? Math.min(Math.round((afterCombo * offer.percent) / 100), offer.maxAmount || Infinity, afterCombo)
      : 0;
  let offerApplied = !!opts.payment && payment === "bank" && offerAmount > 0;
  let voucherSuspended: Pricing["voucherSuspended"] = null;
  if (offerApplied && voucher) {
    const pick = opts.pick || (offerAmount >= voucher.amount ? "offer" : "coupon");
    if (pick === "offer") {
      voucherSuspended = voucher;
      voucher = null;
    } else offerApplied = false;
  }
  const afterDiscount = afterCombo - (voucher?.amount || 0) - (offerApplied ? offerAmount : 0);

  const addonIds = new Set(opts.addons || []);
  const addons = cfg.addons.filter((a) => addonIds.has(a.id)).map((a) => ({ ...a, qty: 1 }));
  const addonsTotal = lines.length ? addons.reduce((s, a) => s + a.price * a.qty, 0) : 0;

  const shippingPending = !!opts.shippingPending;
  const shipping = !lines.length || shippingPending || afterDiscount >= brand.freeShipFrom ? 0 : brand.shippingFee;

  // Xu: tối đa 50% giá trị hàng, tối thiểu cfg.xuMinUse xu
  const xuMin = Math.max(1, cfg.xuMinUse || 1);
  const xuCap = Math.floor((afterDiscount * 0.5) / brand.xuValue);
  const xuMax = (opts.xuBalance || 0) >= xuMin && xuCap >= xuMin ? Math.min(opts.xuBalance || 0, xuCap) : 0;
  const xuUsed = opts.xu && xuMax ? Math.max(xuMin, Math.min(opts.xu, xuMax)) : 0;
  const xuDiscount = xuUsed * brand.xuValue;

  const total = Math.max(0, afterDiscount + addonsTotal - xuDiscount + shipping);
  const payNow =
    payment === "cod" ? 0 : payment === "deposit" ? Math.min(total, roundUpThousand((total * cfg.depositPercent) / 100)) : total;

  return {
    lines, subtotal, combo, voucher, voucherError, voucherSuspended,
    prepaid: { amount: offerAmount, applied: offerApplied, percent: offer.percent },
    addons: lines.length ? addons : [], addonsTotal, shipping, shippingPending,
    xuUsed, xuDiscount, xuMax, xuMin, total, payment, payNow, payLater: total - payNow, qty,
  };
}

function voucherAmount(v: Voucher, base: number) {
  let amount = v.type === "percent" ? Math.round((base * v.value) / 100) : v.value;
  if (v.max_discount) amount = Math.min(amount, v.max_discount);
  return Math.min(amount, base);
}

/** Mã giảm giá đang chạy, kèm việc đơn hiện tại đã đủ điều kiện chưa (cho ô chọn mã) */
export function voucherSuggestions(base: number) {
  return all<Voucher>(
    "SELECT * FROM vouchers WHERE active = 1 AND uses_left != 0 AND (expires_at IS NULL OR expires_at > ?) ORDER BY min_order, code LIMIT 12",
    nowIso(),
  ).map((v) => ({
    code: v.code,
    label: v.type === "percent" ? `Giảm ${v.value}%${v.max_discount ? ` (tối đa ${v.max_discount.toLocaleString("vi-VN")}đ)` : ""}` : `Giảm ${v.value.toLocaleString("vi-VN")}đ`,
    minOrder: v.min_order,
    shortfall: Math.max(0, v.min_order - base),
    discount: base >= v.min_order ? voucherAmount(v, base) : 0,
  }));
}

/* ---------------- Reviews ---------------- */

export type Review = {
  id: number;
  product_id: number;
  name: string;
  rating: number;
  content: string;
  images: string[];
  approved: number;
  created_at: string;
  product_name?: string;
  product_slug?: string;
};

export function listReviews(opts: { productId?: number; approvedOnly?: boolean; limit?: number } = {}) {
  const where: string[] = [];
  const params: any[] = [];
  if (opts.productId) {
    where.push("r.product_id = ?");
    params.push(opts.productId);
  }
  if (opts.approvedOnly !== false) where.push("r.approved = 1");
  return all(
    `SELECT r.*, p.name AS product_name, p.slug AS product_slug FROM reviews r
     LEFT JOIN products p ON p.id = r.product_id
     ${where.length ? "WHERE " + where.join(" AND ") : ""} ORDER BY r.created_at DESC LIMIT ?`,
    ...params,
    opts.limit || 50,
  ).map((r) => ({ ...r, images: json<string[]>(r.images, []) })) as Review[];
}

export function refreshProductRating(productId: number) {
  const r = get<{ avg: number; n: number }>(
    "SELECT AVG(rating) AS avg, COUNT(*) AS n FROM reviews WHERE product_id = ? AND approved = 1",
    productId,
  )!;
  run("UPDATE products SET rating = ?, rating_count = ? WHERE id = ?", r.avg ? Math.round(r.avg * 10) / 10 : 0, r.n, productId);
}

/* ---------------- Content ---------------- */

export type Post = { id: number; slug: string; title: string; excerpt: string; cover: string; html: string; published: number; created_at: string };
export const listPosts = (limit = 50, includeDrafts = false) =>
  all<Post>(`SELECT * FROM posts ${includeDrafts ? "" : "WHERE published = 1"} ORDER BY created_at DESC LIMIT ?`, limit);
export const getPost = (slug: string) => get<Post>("SELECT * FROM posts WHERE slug = ? AND published = 1", slug);
export const getPage = (slug: string) => get<{ slug: string; title: string; html: string }>("SELECT * FROM pages WHERE slug = ?", slug);
export const listPages = () => all<{ slug: string; title: string; html: string }>("SELECT * FROM pages ORDER BY slug");
export const listFaqs = () => all<{ id: number; q: string; a: string; sort: number }>("SELECT * FROM faqs ORDER BY sort, id");
export const listStores = () =>
  all<{ id: number; name: string; address: string; phone: string; hours: string; map_url: string; image: string; sort: number }>(
    "SELECT * FROM stores ORDER BY sort, id",
  );

/* ---------------- Home sections ---------------- */

export type HomeSection =
  | { type: "hero"; slides: { image: string; title: string; subtitle: string; link: string; cta?: string }[] }
  | { type: "usp" }
  | { type: "categories"; title?: string }
  | { type: "flash_sale"; title?: string }
  | { type: "products"; title: string; source: string; limit?: number; link?: string }
  | { type: "occasions"; title?: string }
  | { type: "combos"; title?: string }
  | { type: "banner"; image: string; link: string; alt?: string }
  | { type: "studio"; title?: string }
  | { type: "reviews"; title?: string }
  | { type: "blog"; title?: string };

export const defaultHomeSections: HomeSection[] = [
  {
    type: "hero",
    slides: [
      { image: "/placeholder/hero-1.svg", title: "Món quà mang tên người thương", subtitle: "In tên, khắc chữ, in ảnh theo yêu cầu — làm xong trong 24h", link: "/products", cta: "Chọn quà ngay" },
      { image: "/placeholder/hero-2.svg", title: "Tự tay thiết kế món quà", subtitle: "Chọn quà rồi thêm chữ, ảnh, sticker — xem trước ngay trên sản phẩm", link: "/studio", cta: "Xem quà tự thiết kế" },
    ],
  },
  { type: "usp" },
  { type: "categories", title: "Danh mục quà" },
  { type: "flash_sale", title: "Flash sale hôm nay" },
  { type: "products", title: "Bán chạy nhất", source: "bestseller", limit: 8, link: "/products?sort=bestseller" },
  { type: "occasions", title: "Quà theo dịp" },
  { type: "combos", title: "Combo tiết kiệm" },
  { type: "products", title: "Mới lên kệ", source: "newest", limit: 8, link: "/products?sort=newest" },
  { type: "studio", title: "Thiết kế từ cộng đồng" },
  { type: "reviews", title: "Khách nói gì về Mầm Quà" },
  { type: "blog", title: "Góc ý tưởng quà tặng" },
];

export const getHomeSections = () => getSetting<HomeSection[]>("home_sections", defaultHomeSections);

/* ---------------- Designs (Studio / Photobooth) ---------------- */

export type Design = { id: number; product_id: number | null; name: string; image: string; likes: number; public: number; created_at: string; product_slug?: string; product_name?: string; print_image?: string; print_size?: string; assets?: string };

/** File để in của thiết kế Studio: file in nền trong suốt + ảnh gốc khách tải lên. */
export type DesignFiles = { id: number; print: string; printSize: string; assets: string[]; ai: string[]; aiFinal: boolean };
export function designFilesFor(images: string[]): Record<string, DesignFiles> {
  const urls = [...new Set(images.filter(Boolean))];
  if (!urls.length) return {};
  const rows = all<Design & { ai_tokens?: string; ai_final?: number }>(`SELECT id, image, print_image, print_size, assets, ai_tokens, ai_final FROM designs WHERE image IN (${urls.map(() => "?").join(",")})`, ...urls);
  return Object.fromEntries(rows.map((r) => [r.image, {
    id: r.id, print: r.print_image || "", printSize: r.print_size || "", assets: json<string[]>(r.assets, []),
    ai: json<string[]>(r.ai_tokens || "[]", []), aiFinal: !!r.ai_final,
  }]));
}
export const listPublicDesigns = (limit = 24) =>
  all<Design>(
    `SELECT d.*, p.slug AS product_slug, p.name AS product_name FROM designs d LEFT JOIN products p ON p.id = d.product_id
     WHERE d.public = 1 ORDER BY d.likes DESC, d.created_at DESC LIMIT ?`,
    limit,
  );

/* ---------------- Orders ---------------- */

export type OrderRow = {
  id: number;
  code: string;
  customer_id: number | null;
  name: string;
  phone: string;
  email: string;
  address: string;
  province: string;
  note: string;
  items: string;
  subtotal: number;
  discount: number;
  discount_detail: string;
  voucher: string | null;
  xu_used: number;
  xu_earned: number;
  shipping: number;
  total: number;
  ward: string;
  recipient_type: string;
  birth_date: string;
  addons: string;
  pay_now: number;
  paid_amount: number;
  consent_media: number;
  consent_marketing: number;
  payment: PaymentMethod;
  /** partial = đã nhận tiền cọc, phần còn lại thu khi giao */
  payment_status: "pending" | "partial" | "paid" | "refunded";
  status: "new" | "confirmed" | "making" | "shipping" | "done" | "cancelled";
  created_at: string;
  paid_at: string | null;
};

export type OrderItem = {
  productId: number;
  slug: string;
  name: string;
  image: string;
  qty: number;
  unitPrice: number;
  options: Record<string, string>;
  optionLabels: Record<string, string>;
  design?: string;
};

export const getOrderByCode = (code: string) => get<OrderRow>("SELECT * FROM orders WHERE code = ?", code.trim().toUpperCase());

export { orderStatusLabel, extraPriceOf } from "./shared";
