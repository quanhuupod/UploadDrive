import { Link } from "react-router";
import { Heart, Zap } from "lucide-react";
import type { Product } from "~/lib/models.server";
import { cn, discountPercent, productImage, vnd } from "~/lib/format";
import { useLocalList, WISHLIST_KEY } from "./local-list";
import { Stars } from "./stars";

export function ProductCard({ p, className, query = "" }: { p: Product; className?: string; query?: string }) {
  const wish = useLocalList(WISHLIST_KEY);
  const compare = p.flash ? p.price : p.comparePrice;
  const off = discountPercent(p.finalPrice, compare);
  const liked = wish.has(p.id);
  return (
    <div className={cn("group relative flex flex-col overflow-hidden rounded-2xl bg-white ring-1 ring-black/5 transition hover:-translate-y-0.5 hover:shadow-lg", className)}>
      <Link to={`/p/${p.slug}${query}`} className="relative block aspect-square overflow-hidden bg-brand-50" prefetch="intent">
        <img src={productImage(p.images)} alt={p.name} loading="lazy" className="size-full object-cover transition duration-500 group-hover:scale-105" />
        {p.images[1] && (
          <img src={p.images[1]} alt="" loading="lazy" className="absolute inset-0 size-full object-cover opacity-0 transition duration-500 group-hover:opacity-100" />
        )}
        <div className="absolute left-2 top-2 flex flex-col gap-1">
          {p.flash && <span className="chip !bg-ink !text-white"><Zap className="size-3 fill-current" />Flash</span>}
          {off > 0 && <span className="chip !bg-brand-500 !text-white">-{off}%</span>}
          {p.studio && <span className="chip !bg-mint-100 !text-mint-600">Tự thiết kế</span>}
        </div>
      </Link>
      <button
        type="button"
        onClick={() => wish.toggle(p.id)}
        aria-label={liked ? "Bỏ yêu thích" : "Yêu thích"}
        className="absolute right-2 top-2 grid size-9 place-items-center rounded-full bg-white/90 shadow-sm backdrop-blur transition hover:scale-110"
      >
        <Heart className={cn("size-4", liked ? "fill-brand-500 text-brand-500" : "text-black/50")} />
      </button>
      <div className="flex flex-1 flex-col gap-1 p-3">
        <Link to={`/p/${p.slug}${query}`} title={p.name} className="text-sm font-medium leading-snug hover:text-brand-600">{p.name}</Link>
        <div className="mt-auto flex flex-wrap items-baseline gap-x-2 pt-1">
          <span className="font-bold text-brand-600">{vnd(p.finalPrice)}</span>
          {compare > p.finalPrice && <span className="text-xs text-black/40 line-through">{vnd(compare)}</span>}
        </div>
        <div className="flex items-center gap-1.5 text-xs text-black/50">
          {p.ratingCount > 0 && <><Stars value={p.rating} size={12} /><span>({p.ratingCount})</span></>}
          {p.sold > 0 && <span className="ml-auto">Đã bán {p.sold >= 1000 ? `${(p.sold / 1000).toFixed(1)}k` : p.sold}</span>}
        </div>
      </div>
    </div>
  );
}

export function ProductGrid({ items, empty = "Chưa có sản phẩm nào." }: { items: Product[]; empty?: string }) {
  if (!items.length) return <p className="py-16 text-center text-black/50">{empty}</p>;
  return (
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 sm:gap-4 lg:grid-cols-4">
      {items.map((p) => <ProductCard key={p.id} p={p} />)}
    </div>
  );
}

export function ProductRow({ items }: { items: Product[] }) {
  return (
    <div className="no-scrollbar -mx-4 flex snap-x gap-3 overflow-x-auto px-4 pb-2 sm:gap-4">
      {items.map((p) => <ProductCard key={p.id} p={p} className="w-[46%] shrink-0 snap-start sm:w-[30%] lg:w-[23%]" />)}
    </div>
  );
}
