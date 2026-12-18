import { Link } from "react-router";
import type { Taxon } from "~/lib/models.server";
import { Breadcrumb } from "./breadcrumb";

export function TaxonGrid({ title, description, items, base }: { title: string; description: string; items: Taxon[]; base: string }) {
  return (
    <div className="container-x">
      <Breadcrumb items={[{ label: title }]} />
      <h1 className="font-display text-3xl font-extrabold sm:text-4xl">{title}</h1>
      <p className="mt-2 max-w-2xl text-black/60">{description}</p>
      <div className="mt-6 grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4">
        {items.map((t) => (
          <Link key={t.id} to={`${base}/${t.slug}`} className="group relative aspect-[4/5] overflow-hidden rounded-3xl bg-brand-50">
            <img src={t.image || "/placeholder/product.svg"} alt={t.name} loading="lazy" className="size-full object-cover transition group-hover:scale-105" />
            <div className="absolute inset-0 bg-gradient-to-t from-black/70 via-transparent" />
            <div className="absolute inset-x-4 bottom-4 text-white">
              <div className="font-display text-xl font-bold">{t.name}</div>
              {t.description && <div className="line-clamp-2 text-xs text-white/80">{t.description}</div>}
            </div>
          </Link>
        ))}
      </div>
    </div>
  );
}
