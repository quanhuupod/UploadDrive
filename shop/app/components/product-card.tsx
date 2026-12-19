import { Link } from "react-router";
import { Heart, Star, Zap } from "lucide-react";
import type { Product } from "~/lib/models.server";
import { cn, discountPercent, productImage, vnd } from "~/lib/format";
import { useLocalList, WISHLIST_KEY } from "./local-list";

export function ProductCard({ p, className, query = "" }: { p: Product; className?: string; query?: string }) {
  const wish = useLocalList(WISHLIST_KEY);
  const compare = p.flash ? p.price : p.comparePrice;
  const off = discountPercent(p.finalPrice, compare);
  const liked = wish.has(p.id);
  return (
    <div className={cn("group relative flex flex-col", className)}>
      <Link to={`/p/${p.slug}${query}`} className="relative block aspect-square overflow-hidden rounded-2xl bg-sky-100" prefetch="intent">
        <img src={productImage(p.images)} alt={p.name} loading="lazy" className="size-full object-cover transition duration-500 group-hover:scale-105" />
        {p.images[1] && (
          <img src={p.images[1]} alt="" loading="lazy" className="absolute inset-0 size-full object-cover opacity-0 transition duration-500 group-hover:opacity-100" />
        )}
        <div className="absolute bottom-2 left-2 flex flex-col items-start gap-1">
          {p.flash && <span className="chip !bg-ink !px-2 !py-0.5 !text-white"><Zap className="size-3 fill-current" />Flash</span>}
          {off > 0 && <span className="chip !bg-brand-500 !px-2 !py-0.5 !text-ink">-{off}%</span>}
          {p.studio && <span className="chip !bg-sky-300 !px-2 !py-0.5 !text-white">Tự thiết kế</span>}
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
      <div className="flex flex-1 flex-col gap-1 px-1 pt-3">
        <Link to={`/p/${p.slug}${query}`} title={p.name} className="line-clamp-2 text-[13px] font-semibold leading-snug text-ink-dark hover:text-brand-600">{p.name}</Link>
        <div className="mt-auto flex flex-wrap items-baseline gap-x-1.5 pt-0.5">
          <span className="font-display text-[17px] font-extrabold text-ink">{vnd(p.finalPrice)}</span>
          {compare > p.finalPrice && <span className="text-xs text-black/40 line-through">{vnd(compare)}</span>}
        </div>
        {(p.ratingCount > 0 || p.sold > 0) && (
          <div className="flex items-center gap-1 whitespace-nowrap text-[11px] leading-none text-black/45">
            {p.ratingCount > 0 && <><Star className="size-3 fill-amber-400 text-amber-400" /><span className="font-semibold text-black/60">{Number(p.rating).toFixed(1)}</span></>}
            {p.ratingCount > 0 && p.sold > 0 && <span className="text-black/20">|</span>}
            {p.sold > 0 && <span>Đã bán {p.sold >= 1000 ? `${(p.sold / 1000).toFixed(1)}k` : p.sold}</span>}
          </div>
        )}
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
