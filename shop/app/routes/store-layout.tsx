import { Form, Link, NavLink, Outlet, useLocation, useRouteLoaderData } from "react-router";
import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import {
  ChevronDown, Gift, Heart, Home, LayoutGrid, Mail, MapPin, Menu, Palette, Phone,
  Search, ShoppingBag, Truck, User, X,
} from "lucide-react";
import type { Route } from "./+types/store-layout";
import { getBrand, listCategories, listOccasions } from "~/lib/models.server";
import { getCart, getCustomer } from "~/lib/session.server";
import { ChatWidget } from "~/components/chat-widget";
import { CookieConsent } from "~/components/cookie-consent";
import { cn } from "~/lib/format";

export async function loader({ request }: Route.LoaderArgs) {
  const [cart, customer] = await Promise.all([getCart(request), getCustomer(request)]);
  return {
    brand: getBrand(),
    categories: listCategories(),
    occasions: listOccasions(),
    cartCount: cart.items.reduce((s, i) => s + i.qty, 0),
    customer: customer ? { name: customer.name, xu: customer.xu } : null,
  };
}

export function useStore() {
  return useRouteLoaderData<typeof loader>("routes/store-layout")!;
}

export default function StoreLayout({ loaderData }: Route.ComponentProps) {
  const { brand } = loaderData;
  const { pathname } = useLocation();
  // Trang sản phẩm có thêm thanh "Thêm vào giỏ / Mua ngay" cố định trên thanh điều hướng
  const bottomPad = pathname.startsWith("/p/") ? "pb-36" : "pb-16";
  return (
    <div className={cn("flex min-h-dvh flex-col sm:pb-0", bottomPad)}>
      <Header data={loaderData} />
      <main className="flex-1">
        <Outlet />
      </main>
      <Footer data={loaderData} />
      <MobileNav cartCount={loaderData.cartCount} />
      <ChatWidget brand={brand} />
      <CookieConsent />
    </div>
  );
}

const mainNav = [
  { to: "/products", label: "Tất cả quà" },
  { to: "/flash-sale", label: "Flash sale" },
  { to: "/combos", label: "Combo" },
  { to: "/studio", label: "Studio thiết kế" },
  { to: "/quiz", label: "Gợi ý quà" },
  { to: "/blog", label: "Blog" },
];

function Header({ data }: { data: Route.ComponentProps["loaderData"] }) {
  const { brand, categories, occasions, cartCount, customer } = data;
  const [open, setOpen] = useState(false);
  const loc = useLocation();
  useEffect(() => setOpen(false), [loc.pathname, loc.search]);
  // Đo chiều cao header thật (thanh thông báo có thể xuống 2 dòng trên mobile)
  // để các thanh dính bên dưới (tab thanh toán, thanh công cụ Studio…) không bị header che.
  const ref = useRef<HTMLElement>(null);
  useEffect(() => {
    const el = ref.current;
    if (!el || typeof ResizeObserver === "undefined") return;
    const set = () => document.documentElement.style.setProperty("--header-h", `${el.offsetHeight}px`);
    set();
    const ro = new ResizeObserver(set);
    ro.observe(el);
    return () => ro.disconnect();
  }, []);
  return (
    <header ref={ref} className="sticky top-0 z-30 bg-cream">
      {brand.announcement && (
        <div className="bg-brand-500 px-4 py-1.5 text-center text-xs leading-snug font-medium text-balance text-white">{brand.announcement}</div>
      )}
      <div className="container-x flex items-center gap-3 py-3">
        <button className="btn-ghost !p-2 lg:hidden" onClick={() => setOpen(true)} aria-label="Mở menu">
          <Menu />
        </button>
        <Link to="/" className="flex items-center gap-2">
          <span className="grid size-10 place-items-center rounded-2xl bg-brand-500 text-white shadow-md shadow-brand-500/30">
            <Gift className="size-5" />
          </span>
          <span className="font-display text-xl font-extrabold leading-none text-brand-600 sm:text-2xl">{brand.name}</span>
        </Link>
        <Form action="/search" className="relative mx-auto hidden max-w-md flex-1 md:block">
          <input name="q" placeholder="Tìm móc khoá, cốc in tên, quà sinh nhật..." className="input !rounded-full !pl-10" />
          <Search className="absolute left-3.5 top-1/2 size-4 -translate-y-1/2 text-black/40" />
        </Form>
        <div className="ml-auto flex items-center gap-1 md:ml-0">
          <Link to="/search" className="btn-ghost !p-2 md:hidden" aria-label="Tìm kiếm"><Search className="size-5" /></Link>
          <Link to="/wishlist" className="btn-ghost hidden !p-2 sm:inline-flex" aria-label="Yêu thích"><Heart className="size-5" /></Link>
          <Link to={customer ? "/account" : "/login"} className="btn-ghost hidden !px-3 !py-2 sm:inline-flex">
            <User className="size-5" />
            <span className="hidden lg:inline">{customer ? customer.name || "Tài khoản" : "Đăng nhập"}</span>
          </Link>
          <Link to="/cart" className="btn-ghost relative !p-2" aria-label="Giỏ hàng">
            <ShoppingBag className="size-5" />
            {cartCount > 0 && (
              <span className="absolute -right-0.5 -top-0.5 grid min-w-5 place-items-center rounded-full bg-brand-500 px-1 text-[11px] font-bold text-white">
                {cartCount}
              </span>
            )}
          </Link>
        </div>
      </div>
      <nav className="hidden border-y border-black/5 bg-white lg:block">
        <div className="container-x flex items-center gap-1 text-sm font-medium">
          <MegaMenu label="Danh mục" items={categories.map((c) => ({ to: `/c/${c.slug}`, label: c.name, image: c.image }))} />
          <MegaMenu label="Quà theo dịp" items={occasions.map((o) => ({ to: `/qua-tang/${o.slug}`, label: o.name, image: o.image }))} />
          {mainNav.map((n) => (
            <NavLink key={n.to} to={n.to} className={({ isActive }) => cn("rounded-full px-3 py-3 hover:text-brand-600", isActive && "text-brand-600")}>
              {n.label}
            </NavLink>
          ))}
          <Link to="/track" className="ml-auto flex items-center gap-1.5 px-3 py-3 text-black/60 hover:text-brand-600">
            <Truck className="size-4" /> Tra cứu đơn
          </Link>
        </div>
      </nav>
      {/* Gắn thẳng vào <body>: nằm trong header (sticky z-30) thì thanh điều hướng dưới đáy và nút chat sẽ đè lên menu */}
      {open && createPortal(
        <div className="fixed inset-0 z-50 lg:hidden">
          <div className="absolute inset-0 bg-black/40" onClick={() => setOpen(false)} />
          <aside className="absolute inset-y-0 left-0 w-[85%] max-w-sm overflow-y-auto bg-white p-5">
            <div className="mb-4 flex items-center justify-between">
              <span className="font-display text-xl font-bold text-brand-600">{brand.name}</span>
              <button onClick={() => setOpen(false)} aria-label="Đóng"><X /></button>
            </div>
            <Form action="/search" className="mb-4"><input name="q" placeholder="Tìm quà..." className="input" /></Form>
            <MobileGroup title="Danh mục" items={categories.map((c) => ({ to: `/c/${c.slug}`, label: c.name }))} />
            <MobileGroup title="Quà theo dịp" items={occasions.map((o) => ({ to: `/qua-tang/${o.slug}`, label: o.name }))} />
            <div className="mt-2 grid gap-1">
              {[...mainNav, { to: "/track", label: "Tra cứu đơn hàng" }, { to: "/wishlist", label: "Yêu thích" }, { to: "/stores", label: "Cửa hàng" }, { to: "/faq", label: "Câu hỏi thường gặp" }].map((n) => (
                <Link key={n.to} to={n.to} className="rounded-xl px-3 py-2.5 font-medium hover:bg-brand-50">{n.label}</Link>
              ))}
            </div>
          </aside>
        </div>,
        document.body,
      )}
    </header>
  );
}

function MegaMenu({ label, items }: { label: string; items: { to: string; label: string; image: string }[] }) {
  return (
    <div className="group relative">
      <button className="flex items-center gap-1 rounded-full px-3 py-3 hover:text-brand-600">
        {label} <ChevronDown className="size-4 transition group-hover:rotate-180" />
      </button>
      <div className="invisible absolute left-0 top-full z-40 w-[560px] translate-y-1 rounded-2xl bg-white p-4 opacity-0 shadow-xl ring-1 ring-black/5 transition group-hover:visible group-hover:translate-y-0 group-hover:opacity-100">
        <div className="grid grid-cols-3 gap-2">
          {items.map((i) => (
            <Link key={i.to} to={i.to} className="flex items-center gap-2 rounded-xl p-2 hover:bg-brand-50">
              <img src={i.image || "/placeholder/product.svg"} alt="" className="size-10 rounded-lg object-cover" />
              <span className="text-sm">{i.label}</span>
            </Link>
          ))}
        </div>
      </div>
    </div>
  );
}

function MobileGroup({ title, items }: { title: string; items: { to: string; label: string }[] }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="border-b border-black/5">
      <button onClick={() => setOpen(!open)} className="flex w-full items-center justify-between px-3 py-3 font-semibold">
        {title} <ChevronDown className={cn("size-4 transition", open && "rotate-180")} />
      </button>
      {open && (
        <div className="grid grid-cols-2 gap-1 pb-3">
          {items.map((i) => (
            <Link key={i.to} to={i.to} className="rounded-lg px-3 py-2 text-sm hover:bg-brand-50">{i.label}</Link>
          ))}
        </div>
      )}
    </div>
  );
}

function MobileNav({ cartCount }: { cartCount: number }) {
  const { pathname } = useLocation();
  if (pathname.startsWith("/checkout")) return null; // trang thanh toán có thanh đặt hàng riêng
  const items = [
    { to: "/", label: "Trang chủ", icon: Home, end: true },
    { to: "/products", label: "Sản phẩm", icon: LayoutGrid },
    { to: "/studio", label: "Studio", icon: Palette },
    { to: "/cart", label: "Giỏ hàng", icon: ShoppingBag, badge: cartCount },
    { to: "/account", label: "Tài khoản", icon: User },
  ];
  return (
    <nav className="fixed inset-x-0 bottom-0 z-30 grid grid-cols-5 border-t border-black/5 bg-white/95 pb-[env(safe-area-inset-bottom)] backdrop-blur sm:hidden">
      {items.map(({ to, label, icon: Icon, badge, end }) => (
        <NavLink key={to} to={to} end={end} className={({ isActive }) => cn("relative flex flex-col items-center gap-0.5 py-2 text-[11px]", isActive ? "text-brand-600" : "text-black/50")}>
          <Icon className="size-5" />
          {label}
          {!!badge && <span className="absolute right-[22%] top-1 grid min-w-4 place-items-center rounded-full bg-brand-500 px-1 text-[10px] font-bold text-white">{badge}</span>}
        </NavLink>
      ))}
    </nav>
  );
}

function Footer({ data }: { data: Route.ComponentProps["loaderData"] }) {
  const { brand, categories } = data;
  const socials = [
    brand.facebook && { href: brand.facebook, short: "f", label: "Facebook" },
    brand.instagram && { href: brand.instagram, short: "ig", label: "Instagram" },
    brand.tiktok && { href: brand.tiktok, short: "tt", label: "TikTok" },
    brand.youtube && { href: brand.youtube, short: "yt", label: "YouTube" },
  ].filter(Boolean) as { href: string; short: string; label: string }[];
  return (
    <footer className="mt-16 bg-ink text-white/80">
      <div className="container-x grid gap-8 py-12 sm:grid-cols-2 lg:grid-cols-4">
        <div>
          <div className="font-display text-2xl font-extrabold text-white">{brand.name}</div>
          <p className="mt-2 text-sm">{brand.description}</p>
          <div className="mt-4 flex gap-2">
            {socials.map(({ href, short, label }) => (
              <a key={href} href={href} target="_blank" rel="noreferrer" aria-label={label} title={label} className="grid size-9 place-items-center rounded-full bg-white/10 text-xs font-bold hover:bg-brand-500">
                {short}
              </a>
            ))}
          </div>
        </div>
        <div>
          <h3 className="mb-3 font-semibold text-white">Danh mục</h3>
          <ul className="grid gap-1.5 text-sm">
            {categories.slice(0, 8).map((c) => <li key={c.id}><Link to={`/c/${c.slug}`} className="hover:text-brand-300">{c.name}</Link></li>)}
          </ul>
        </div>
        <div>
          <h3 className="mb-3 font-semibold text-white">Hỗ trợ</h3>
          <ul className="grid gap-1.5 text-sm">
            <li><Link to="/track" className="hover:text-brand-300">Tra cứu đơn hàng</Link></li>
            <li><Link to="/faq" className="hover:text-brand-300">Câu hỏi thường gặp</Link></li>
            <li><Link to="/policy/doi-tra" className="hover:text-brand-300">Chính sách đổi trả</Link></li>
            <li><Link to="/policy/van-chuyen" className="hover:text-brand-300">Chính sách vận chuyển</Link></li>
            <li><Link to="/policy/thanh-toan" className="hover:text-brand-300">Hình thức thanh toán</Link></li>
            <li><Link to="/policy/bao-mat" className="hover:text-brand-300">Chính sách bảo mật</Link></li>
            <li><Link to="/about" className="hover:text-brand-300">Về chúng mình</Link></li>
          </ul>
        </div>
        <div>
          <h3 className="mb-3 font-semibold text-white">Liên hệ</h3>
          <ul className="grid gap-2 text-sm">
            <li className="flex gap-2"><Phone className="size-4 shrink-0" /><a href={`tel:${brand.phone}`}>{brand.phone}</a></li>
            <li className="flex gap-2"><Mail className="size-4 shrink-0" /><a href={`mailto:${brand.email}`}>{brand.email}</a></li>
            <li className="flex gap-2"><MapPin className="size-4 shrink-0" />{brand.address}</li>
            <li><Link to="/stores" className="text-brand-300 hover:underline">Xem hệ thống cửa hàng →</Link></li>
          </ul>
        </div>
      </div>
      <div className="border-t border-white/10 py-4 text-center text-xs text-white/50">
        © {new Date().getFullYear()} {brand.name}. Bảo lưu mọi quyền.
      </div>
    </footer>
  );
}
