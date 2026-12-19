import { Form, Link, useLocation, useSubmit } from "react-router";
import type { Product } from "~/lib/models.server";
import { ProductGrid } from "./product-card";
import { Pagination } from "./pagination";
import { Breadcrumb } from "./breadcrumb";
import { cn } from "~/lib/format";

const sorts = [
  { v: "", l: "Nổi bật" },
  { v: "bestseller", l: "Bán chạy" },
  { v: "newest", l: "Mới nhất" },
  { v: "price_asc", l: "Giá thấp → cao" },
  { v: "price_desc", l: "Giá cao → thấp" },
  { v: "rating", l: "Đánh giá cao" },
];
const prices = [
  { l: "Dưới 100k", min: "", max: "100000" },
  { l: "100k – 200k", min: "100000", max: "200000" },
  { l: "200k – 500k", min: "200000", max: "500000" },
  { l: "Trên 500k", min: "500000", max: "" },
];

export function Listing({
  title, description, image, crumbs, result, chips,
}: {
  title: string;
  description?: string;
  image?: string;
  crumbs: { label: string; to?: string }[];
  result: { items: Product[]; total: number; page: number; pages: number };
  chips?: { to: string; label: string; active?: boolean }[];
}) {
  const loc = useLocation();
  const sp = new URLSearchParams(loc.search);
  const submit = useSubmit();
  const priceHref = (min: string, max: string) => {
    const n = new URLSearchParams(sp);
    n.delete("page");
    const active = sp.get("min") === (min || null) && sp.get("max") === (max || null);
    min && !active ? n.set("min", min) : n.delete("min");
    max && !active ? n.set("max", max) : n.delete("max");
    return { href: `${loc.pathname}?${n}`, active };
  };
  const saleHref = () => {
    const n = new URLSearchParams(sp);
    n.delete("page");
    sp.get("sale") === "1" ? n.delete("sale") : n.set("sale", "1");
    return `${loc.pathname}?${n}`;
  };
  return (
    <div className="container-x">
      <Breadcrumb items={crumbs} />
      <div className={cn("mb-6 rounded-3xl", image ? "relative overflow-hidden bg-ink text-white" : "")}>
        {image && <img src={image} alt="" className="absolute inset-0 size-full object-cover opacity-40" />}
        <div className={cn("relative", image && "p-6 sm:p-10")}>
          <h1 className={cn("font-display text-3xl font-extrabold leading-tight sm:text-4xl", image && "text-white")}>{title}</h1>
          {description && <p className={cn("mt-2 max-w-2xl", image ? "text-white/80" : "text-black/60")}>{description}</p>}
        </div>
      </div>
      {chips && chips.length > 0 && (
        <div className="no-scrollbar -mx-4 mb-4 flex gap-2 overflow-x-auto px-4">
          {chips.map((c) => (
            <Link key={c.to} to={c.to} className={cn("shrink-0 rounded-full px-4 py-1.5 text-sm ring-1", c.active ? "bg-brand-500 text-ink ring-brand-500" : "bg-white ring-black/10 hover:ring-brand-300")}>
              {c.label}
            </Link>
          ))}
        </div>
      )}
      <div className="mb-5 flex flex-wrap items-center gap-2">
        <span className="mr-2 text-sm text-black/50">{result.total} sản phẩm</span>
        {prices.map((p) => {
          const { href, active } = priceHref(p.min, p.max);
          return (
            <Link key={p.l} to={href} className={cn("rounded-full px-3 py-1 text-xs ring-1", active ? "bg-ink text-white ring-ink" : "bg-white ring-black/10")}>{p.l}</Link>
          );
        })}
        <Link to={saleHref()} className={cn("rounded-full px-3 py-1 text-xs ring-1", sp.get("sale") === "1" ? "bg-brand-500 text-ink ring-brand-500" : "bg-white ring-black/10")}>Đang giảm giá</Link>
        <Form method="get" className="ml-auto" onChange={(e) => submit(e.currentTarget)}>
          {[...sp.entries()].filter(([k]) => k !== "sort" && k !== "page").map(([k, v]) => <input key={k} type="hidden" name={k} value={v} />)}
          <select name="sort" defaultValue={sp.get("sort") || ""} className="input !w-auto !py-1.5" aria-label="Sắp xếp">
            {sorts.map((s) => <option key={s.v} value={s.v}>{s.l}</option>)}
          </select>
        </Form>
      </div>
      <ProductGrid items={result.items} empty="Không có sản phẩm phù hợp bộ lọc." />
      <Pagination page={result.page} pages={result.pages} />
    </div>
  );
}
