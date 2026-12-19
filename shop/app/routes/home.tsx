import { Link } from "react-router";
import { useEffect, useState } from "react";
import { ArrowRight, BadgeCheck, Package, Sparkles, Truck, Zap } from "lucide-react";
import type { Route } from "./+types/home";
import {
  currentFlashSale, getBrand, getHomeSections, listCategories, listCombos, listOccasions, listPosts,
  listProducts, listPublicDesigns, listReviews, getCollection, categoryCounts, type HomeSection,
} from "~/lib/models.server";
import { ProductGrid, ProductRow } from "~/components/product-card";
import { Countdown } from "~/components/countdown";
import { Stars } from "~/components/stars";
import { cn, formatDate, jsonLd } from "~/lib/format";
import { TwoTone } from "~/components/two-tone";

export function meta({ data }: Route.MetaArgs) {
  const b = data?.brand;
  if (!b) return [];
  return [
    { title: `${b.name} — ${b.tagline}` },
    { name: "description", content: b.description },
    { property: "og:title", content: `${b.name} — ${b.tagline}` },
    { property: "og:description", content: b.description },
    { property: "og:type", content: "website" },
  ];
}

export async function loader() {
  const sections = getHomeSections();
  const data: Record<number, any> = {};
  sections.forEach((s, i) => {
    switch (s.type) {
      case "categories":
        data[i] = { categories: listCategories(), counts: categoryCounts() };
        break;
      case "flash_sale":
        data[i] = currentFlashSale();
        break;
      case "products": {
        const limit = s.limit || 8;
        if (s.source.startsWith("collection:")) {
          const col = getCollection(s.source.slice(11));
          data[i] = col ? listProducts({ collectionId: col.id, perPage: limit }).items : [];
        } else if (s.source.startsWith("tag:")) {
          data[i] = listProducts({ tag: s.source.slice(4), perPage: limit }).items;
        } else if (s.source === "featured") {
          data[i] = listProducts({ featured: true, perPage: limit }).items;
        } else {
          data[i] = listProducts({ sort: s.source as any, perPage: limit }).items;
        }
        break;
      }
      case "occasions":
        data[i] = listOccasions();
        break;
      case "combos":
        data[i] = listCombos();
        break;
      case "reviews":
        data[i] = listReviews({ limit: 9 });
        break;
      case "blog":
        data[i] = listPosts(3);
        break;
      case "studio":
        data[i] = listPublicDesigns(8);
        break;
    }
  });
  return { brand: getBrand(), sections, data };
}

export default function Home({ loaderData }: Route.ComponentProps) {
  const { sections, data, brand } = loaderData;
  return (
    <>
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{
          __html: jsonLd({ "@context": "https://schema.org", "@type": "Organization", name: brand.name, url: `https://${brand.domain}`, telephone: brand.phone }),
        }}
      />
      {sections.map((s, i) => (
        <Section key={i} s={s} d={data[i]} />
      ))}
    </>
  );
}

function Head({ title, link, linkLabel = "Xem tất cả" }: { title?: string; link?: string; linkLabel?: string }) {
  return (
    <div className="mb-5 flex items-end justify-between gap-4">
      <h2 className="section-title"><TwoTone text={title} /></h2>
      {link && (
        <Link to={link} className="btn-outline shrink-0 !px-4 !py-2 text-sm">
          {linkLabel} <ArrowRight className="size-4" />
        </Link>
      )}
    </div>
  );
}

function Section({ s, d }: { s: HomeSection; d: any }) {
  switch (s.type) {
    case "hero":
      return <Hero slides={s.slides} />;
    case "usp":
      return (
        <section className="container-x mt-6 grid grid-cols-2 gap-3 lg:grid-cols-4">
          {[
            { icon: Sparkles, t: "Cá nhân hoá 100%", d: "In tên, ảnh, lời nhắn riêng" },
            { icon: Package, t: "Làm nhanh 24–48h", d: "Duyệt mẫu trước khi in" },
            { icon: Truck, t: "Giao toàn quốc", d: "COD hoặc chuyển khoản" },
            { icon: BadgeCheck, t: "Lỗi là đổi mới", d: "Trong 7 ngày nhận hàng" },
          ].map(({ icon: Icon, t, d }) => (
            <div key={t} className="flex items-center gap-3 rounded-2xl bg-white p-4 ring-1 ring-black/5">
              <span className="grid size-11 shrink-0 place-items-center rounded-xl bg-brand-50 text-brand-500"><Icon className="size-5" /></span>
              <div><div className="text-sm font-semibold">{t}</div><div className="text-xs text-black/50">{d}</div></div>
            </div>
          ))}
        </section>
      );
    case "categories":
      return (
        <section className="container-x mt-12">
          <Head title={s.title} link="/collections" linkLabel="Bộ sưu tập" />
          <div className="grid grid-cols-3 gap-3 sm:grid-cols-4 lg:grid-cols-6">
            {d.categories.map((c: any) => (
              <Link key={c.id} to={`/c/${c.slug}`} className="group text-center">
                <div className="aspect-square overflow-hidden rounded-3xl bg-brand-50 ring-1 ring-black/5">
                  <img src={c.image || "/placeholder/product.svg"} alt={c.name} loading="lazy" className="size-full object-cover transition group-hover:scale-105" />
                </div>
                <div className="mt-2 text-sm font-semibold">{c.name}</div>
                <div className="text-xs text-black/40">{d.counts[c.id] || 0} mẫu</div>
              </Link>
            ))}
          </div>
        </section>
      );
    case "flash_sale":
      if (!d.products.length) return null;
      return (
        <section className="container-x mt-12">
          <div className="rounded-3xl bg-brand-50 p-4 ring-1 ring-brand-100 sm:p-6">
            <div className="mb-4 flex flex-wrap items-center gap-3">
              <h2 className="section-title flex items-center gap-2"><Zap className="fill-brand-500 text-brand-500" /><TwoTone text={s.title || "Flash sale"} /></h2>
              <span className="text-sm text-black/50">Kết thúc sau</span>
              {d.endsAt && <Countdown to={d.endsAt} />}
              <Link to="/flash-sale" className="btn-outline ml-auto !px-4 !py-2 text-sm">Xem tất cả <ArrowRight className="size-4" /></Link>
            </div>
            <ProductRow items={d.products} />
          </div>
        </section>
      );
    case "products":
      if (!d?.length) return null;
      return (
        <section className="container-x mt-12">
          <Head title={s.title} link={s.link} />
          <ProductGrid items={d} />
        </section>
      );
    case "occasions":
      return (
        <section className="container-x mt-12">
          <Head title={s.title} link="/qua-tang" />
          <div className="no-scrollbar -mx-4 flex gap-3 overflow-x-auto px-4">
            {d.map((o: any) => (
              <Link key={o.id} to={`/qua-tang/${o.slug}`} className="group relative h-44 w-36 shrink-0 overflow-hidden rounded-3xl sm:h-56 sm:w-44">
                <img src={o.image || "/placeholder/product.svg"} alt={o.name} loading="lazy" className="size-full object-cover transition group-hover:scale-105" />
                <div className="absolute inset-0 bg-gradient-to-t from-black/70 via-black/0" />
                <div className="absolute inset-x-3 bottom-3 font-display text-lg font-bold leading-tight text-white">{o.name}</div>
              </Link>
            ))}
          </div>
        </section>
      );
    case "combos":
      if (!d.length) return null;
      return (
        <section className="container-x mt-12">
          <Head title={s.title} link="/combos" />
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {d.map((c: any) => (
              <Link key={c.id} to="/combos" className="flex items-center gap-4 rounded-3xl bg-mint-100 p-4 transition hover:shadow-md">
                <img src={c.image || "/placeholder/product.svg"} alt="" className="size-20 rounded-2xl object-cover" />
                <div>
                  <div className="font-display text-lg font-bold">{c.name}</div>
                  <p className="text-sm text-black/60">{c.description}</p>
                </div>
              </Link>
            ))}
          </div>
        </section>
      );
    case "banner":
      return (
        <section className="container-x mt-12">
          <Link to={s.link}><img src={s.image} alt={s.alt || ""} className="w-full rounded-3xl" loading="lazy" /></Link>
        </section>
      );
    case "studio":
      return (
        <section className="container-x mt-12">
          <div className="grid items-center gap-6 rounded-3xl bg-white p-6 ring-1 ring-black/5 lg:grid-cols-[1fr_2fr]">
            <div>
              <span className="chip">Mới</span>
              <h2 className="section-title mt-2"><TwoTone text={s.title || "Tự thiết kế quà"} /></h2>
              <p className="mt-2 text-black/60">Chọn quà rồi tự thêm chữ, ảnh, sticker và xem trước ngay trên trang sản phẩm. Thích mẫu nào của cộng đồng thì thả tim nhé!</p>
              <div className="mt-4 flex gap-2">
                <Link to="/studio" className="btn-primary">Thiết kế ngay</Link>
                <Link to="/community" className="btn-outline">Xem cộng đồng</Link>
              </div>
            </div>
            <div className="grid grid-cols-4 gap-2">
              {(d.length ? d : Array.from({ length: 4 })).slice(0, 8).map((x: any, i: number) =>
                x ? (
                  <img key={x.id} src={x.image} alt={x.name} loading="lazy" className="aspect-square rounded-2xl object-cover ring-1 ring-black/5" />
                ) : (
                  <div key={i} className="grid aspect-square place-items-center rounded-2xl bg-brand-50 text-brand-300"><Sparkles /></div>
                ),
              )}
            </div>
          </div>
        </section>
      );
    case "reviews":
      if (!d.length) return null;
      return (
        <section className="container-x mt-12">
          <Head title={s.title} />
          <div className="columns-1 gap-3 sm:columns-2 lg:columns-3">
            {d.map((r: any) => (
              <div key={r.id} className="mb-3 break-inside-avoid rounded-2xl bg-white p-4 ring-1 ring-black/5">
                <div className="flex items-center justify-between">
                  <span className="font-semibold">{r.name}</span>
                  <Stars value={r.rating} />
                </div>
                <p className="mt-2 text-sm text-black/70">{r.content}</p>
                {r.images[0] && <img src={r.images[0]} alt="" className="mt-2 h-32 rounded-xl object-cover" loading="lazy" />}
                {r.product_slug && <Link to={`/p/${r.product_slug}`} className="mt-2 block text-xs text-brand-600">{r.product_name}</Link>}
              </div>
            ))}
          </div>
        </section>
      );
    case "blog":
      if (!d.length) return null;
      return (
        <section className="container-x mt-12">
          <Head title={s.title} link="/blog" />
          <div className="grid gap-4 sm:grid-cols-3">
            {d.map((p: any) => (
              <Link key={p.id} to={`/blog/${p.slug}`} className="group overflow-hidden rounded-3xl bg-white ring-1 ring-black/5">
                <img src={p.cover || "/placeholder/product.svg"} alt="" loading="lazy" className="aspect-[16/10] w-full object-cover transition group-hover:scale-105" />
                <div className="p-4">
                  <div className="text-xs text-black/40">{formatDate(p.created_at)}</div>
                  <h3 className="mt-1 line-clamp-2 font-bold group-hover:text-brand-600">{p.title}</h3>
                  <p className="mt-1 line-clamp-2 text-sm text-black/60">{p.excerpt}</p>
                </div>
              </Link>
            ))}
          </div>
        </section>
      );
    default:
      return null;
  }
}

function Hero({ slides }: { slides: { image: string; title: string; subtitle: string; link: string; cta?: string }[] }) {
  const [i, setI] = useState(0);
  useEffect(() => {
    if (slides.length < 2) return;
    const t = setInterval(() => setI((x) => (x + 1) % slides.length), 5500);
    return () => clearInterval(t);
  }, [slides.length]);
  return (
    <section className="container-x mt-4">
      <div className="relative overflow-hidden rounded-3xl bg-brand-100">
        <div className="flex transition-transform duration-700" style={{ transform: `translateX(-${i * 100}%)` }}>
          {slides.map((s, k) => (
            <div key={k} className="relative grid w-full shrink-0 items-center md:grid-cols-2">
              <div className="z-10 p-6 sm:p-10">
                <h1 className="font-display text-3xl font-black leading-tight sm:text-5xl">{s.title}</h1>
                <p className="mt-3 text-black/60 sm:text-lg">{s.subtitle}</p>
                <Link to={s.link} className="btn-primary mt-6 !px-7 !py-3 text-base">
                  {s.cta || "Xem ngay"} <ArrowRight className="size-4" />
                </Link>
              </div>
              <img src={s.image} alt="" className="h-56 w-full object-cover sm:h-80 md:h-[420px]" />
            </div>
          ))}
        </div>
        {slides.length > 1 && (
          <div className="absolute bottom-4 left-6 flex gap-1.5 sm:left-10">
            {slides.map((_, k) => (
              <button key={k} onClick={() => setI(k)} aria-label={`Slide ${k + 1}`} className={cn("h-2 rounded-full transition-all", k === i ? "w-6 bg-brand-500" : "w-2 bg-black/20")} />
            ))}
          </div>
        )}
      </div>
    </section>
  );
}

