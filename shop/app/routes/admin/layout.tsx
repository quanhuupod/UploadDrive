import { Form, NavLink, Outlet } from "react-router";
import {
  BadgePercent, BookOpen, FileText, Gift, HelpCircle, Image, LayoutDashboard, LogOut, MapPin, MessageSquare,
  Bot, Landmark, Package, Settings, Sparkles, ShoppingCart, Tags, Ticket, Users, Zap,
} from "lucide-react";
import type { Route } from "./+types/layout";
import { requireAdmin } from "~/lib/session.server";
import { get } from "~/lib/db.server";
import { cn } from "~/lib/format";

export const meta: Route.MetaFunction = () => [{ title: "Quản trị" }, { name: "robots", content: "noindex" }];

export async function loader({ request }: Route.LoaderArgs) {
  await requireAdmin(request);
  return {
    newOrders: get<{ n: number }>("SELECT COUNT(*) AS n FROM orders WHERE status = 'new'")!.n,
    pendingReviews: get<{ n: number }>("SELECT COUNT(*) AS n FROM reviews WHERE approved = 0")!.n,
    pendingDesigns: get<{ n: number }>("SELECT COUNT(*) AS n FROM designs WHERE public = 2")!.n,
  };
}

export default function AdminLayout({ loaderData: d }: Route.ComponentProps) {
  const groups = [
    { items: [{ to: "/admin", label: "Tổng quan", icon: LayoutDashboard, end: true }, { to: "/admin/orders", label: "Đơn hàng", icon: ShoppingCart, badge: d.newOrders }] },
    {
      title: "Sản phẩm",
      items: [
        { to: "/admin/products", label: "Sản phẩm", icon: Package },
        { to: "/admin/taxonomy/categories", label: "Danh mục", icon: Tags },
        { to: "/admin/taxonomy/collections", label: "Bộ sưu tập", icon: Gift },
        { to: "/admin/taxonomy/occasions", label: "Quà theo dịp", icon: Gift },
        { to: "/admin/reviews", label: "Đánh giá", icon: MessageSquare, badge: d.pendingReviews },
        { to: "/admin/designs", label: "Thiết kế khách", icon: Image, badge: d.pendingDesigns },
      ],
    },
    {
      title: "Khuyến mãi",
      items: [
        { to: "/admin/flash-sales", label: "Flash sale", icon: Zap },
        { to: "/admin/combos", label: "Combo", icon: BadgePercent },
        { to: "/admin/vouchers", label: "Mã giảm giá", icon: Ticket },
        { to: "/admin/customers", label: "Khách hàng & xu", icon: Users },
      ],
    },
    {
      title: "Nội dung",
      items: [
        { to: "/admin/posts", label: "Blog", icon: BookOpen },
        { to: "/admin/pages", label: "Trang & chính sách", icon: FileText },
        { to: "/admin/faqs", label: "FAQ", icon: HelpCircle },
        { to: "/admin/stores", label: "Cửa hàng", icon: MapPin },
        { to: "/admin/settings", label: "Cài đặt & trang chủ", icon: Settings },
        { to: "/admin/sepay", label: "Thanh toán SePay", icon: Landmark },
        { to: "/admin/ai", label: "AI vẽ ảnh", icon: Sparkles },
        { to: "/admin/mcp", label: "MCP / Codex", icon: Bot },
      ],
    },
  ];
  return (
    <div className="flex min-h-dvh bg-[#f4f6fb]">
      <aside className="sticky top-0 hidden h-dvh w-60 shrink-0 overflow-y-auto border-r border-black/5 bg-white p-3 md:block">
        <a href="/" className="mb-4 block px-3 py-2 font-display text-xl font-extrabold text-brand-600">← Về cửa hàng</a>
        {groups.map((g, i) => (
          <div key={i} className="mb-3">
            {g.title && <div className="px-3 pb-1 text-[11px] font-semibold uppercase tracking-wide text-black/60">{g.title}</div>}
            {g.items.map(({ to, label, icon: Icon, end, badge }: any) => (
              <NavLink key={to} to={to} end={end} className={({ isActive }) => cn("flex items-center gap-2 rounded-xl px-3 py-2 text-sm", isActive ? "bg-brand-50 font-semibold text-brand-600" : "hover:bg-black/5")}>
                <Icon className="size-4" /> {label}
                {!!badge && <span className="ml-auto rounded-full bg-brand-500 px-1.5 text-[11px] font-bold text-ink">{badge}</span>}
              </NavLink>
            ))}
          </div>
        ))}
        <Form method="post" action="/admin/logout">
          <button className="flex w-full items-center gap-2 rounded-xl px-3 py-2 text-sm text-red-600 hover:bg-red-50"><LogOut className="size-4" /> Đăng xuất</button>
        </Form>
      </aside>
      <div className="min-w-0 flex-1">
        <div className="sticky top-0 z-30 border-b border-black/5 bg-white md:hidden">
          <div className="flex items-center justify-between px-3 pt-2">
            <a href="/" className="font-display text-sm font-extrabold text-brand-600">← Về cửa hàng</a>
            <Form method="post" action="/admin/logout">
              <button className="flex items-center gap-1 rounded-full px-2 py-1 text-xs text-red-600 hover:bg-red-50"><LogOut className="size-3.5" /> Đăng xuất</button>
            </Form>
          </div>
          <nav className="no-scrollbar flex gap-1 overflow-x-auto p-2">
            {groups.flatMap((g) => g.items).map(({ to, label, badge }: any) => (
              <NavLink key={to} to={to} end={to === "/admin"} className={({ isActive }) => cn("flex shrink-0 items-center gap-1 rounded-full px-3 py-1.5 text-xs", isActive ? "bg-brand-500 font-semibold text-ink" : "bg-black/5")}>
                {label}
                {!!badge && <span className="rounded-full bg-ink px-1.5 text-[10px] font-bold text-white">{badge}</span>}
              </NavLink>
            ))}
          </nav>
        </div>
        <main className="p-4 sm:p-6"><Outlet /></main>
      </div>
    </div>
  );
}
