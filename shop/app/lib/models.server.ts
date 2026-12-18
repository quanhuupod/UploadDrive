import { all, get, run, json } from "./db.server";
import { brandDefaults, type Brand } from "~/config/brand";
import { extraPriceOf } from "./shared";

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
  };
}

/* ---------------- Types ---------------- */

export type PersonalizationField = {
  key: string;
  label: string;
  type: "text" | "textarea" | "select" | "font" | "color" | "image";
  required?: boolean;
  maxLength?: number;
  placeholder?: string;
  options?: string[];
  /** cộng thêm vào giá nếu khách điền/chọn trường này */
  extraPrice?: number;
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
  const order =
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
    }[query.sort || "manual"] || "p.featured DESC, p.sold DESC";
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

export type Pricing = {
  lines: PricedLine[];
  subtotal: number;
  combo: { name: string; amount: number } | null;
  voucher: { code: string; amount: number } | null;
  voucherError: string | null;
  shipping: number;
  xuUsed: number;
  xuDiscount: number;
  total: number;
  qty: number;
};


export function priceCart(
  items: CartItem[],
  opts: { voucher?: string | null; xu?: number; xuBalance?: number } = {},
): Pricing {
  const brand = getBrand();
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

  let afterCombo = subtotal - (combo?.amount || 0);
  let voucher: Pricing["voucher"] = null;
  let voucherError: string | null = null;
  if (opts.voucher) {
    const v = findVoucher(opts.voucher);
    if (!v) voucherError = "Mã giảm giá không hợp lệ hoặc đã hết hạn";
    else if (afterCombo < v.min_order) voucherError = `Đơn tối thiểu ${v.min_order.toLocaleString("vi-VN")}đ để dùng mã này`;
    else {
      let amount = v.type === "percent" ? Math.round((afterCombo * v.value) / 100) : v.value;
      if (v.max_discount) amount = Math.min(amount, v.max_discount);
      amount = Math.min(amount, afterCombo);
      voucher = { code: v.code, amount };
    }
  }
  const afterVoucher = afterCombo - (voucher?.amount || 0);
  const shipping = !lines.length || afterVoucher >= brand.freeShipFrom ? 0 : brand.shippingFee;

  // Xu: tối đa 50% giá trị hàng
  let xuUsed = 0;
  if (opts.xu && opts.xuBalance) {
    const maxXu = Math.floor((afterVoucher * 0.5) / brand.xuValue);
    xuUsed = Math.max(0, Math.min(opts.xu, opts.xuBalance, maxXu));
  }
  const xuDiscount = xuUsed * brand.xuValue;
  const total = Math.max(0, afterVoucher - xuDiscount + shipping);
  return { lines, subtotal, combo, voucher, voucherError, shipping, xuUsed, xuDiscount, total, qty };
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
      { image: "/placeholder/hero-2.svg", title: "Tự tay thiết kế trong Studio", subtitle: "Kéo thả chữ, ảnh, sticker — xem trước rồi mới đặt", link: "/studio", cta: "Mở Studio" },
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

export type Design = { id: number; product_id: number | null; name: string; image: string; likes: number; public: number; created_at: string; product_slug?: string; product_name?: string };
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
  payment: "cod" | "bank";
  payment_status: "pending" | "paid" | "refunded";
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
