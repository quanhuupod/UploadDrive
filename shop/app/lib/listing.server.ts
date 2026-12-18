import type { ProductQuery } from "./models.server";

const SORTS = ["newest", "bestseller", "price_asc", "price_desc", "rating", "manual"] as const;

/** Đọc ?sort=&page=&min=&max=&sale= từ URL thành ProductQuery */
export function listingQuery(request: Request, extra: ProductQuery = {}): ProductQuery {
  const sp = new URL(request.url).searchParams;
  const sort = sp.get("sort") as ProductQuery["sort"];
  return {
    ...extra,
    sort: sort && (SORTS as readonly string[]).includes(sort) ? sort : extra.sort,
    page: Number(sp.get("page")) || 1,
    minPrice: Number(sp.get("min")) || undefined,
    maxPrice: Number(sp.get("max")) || undefined,
    sale: sp.get("sale") === "1" || extra.sale,
    perPage: 24,
  };
}
