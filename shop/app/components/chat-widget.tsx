import { useState } from "react";
import { useLocation } from "react-router";
import { cn } from "~/lib/format";
import { MessageCircle, Phone, X } from "lucide-react";
import type { Brand } from "~/config/brand";

export function ChatWidget({ brand }: { brand: Brand }) {
  const [open, setOpen] = useState(false);
  const { pathname } = useLocation();
  // Trang có thanh nút cố định ở đáy → ẩn nút chat trên mobile để không che nút mua
  const busyBottom = /^\/(p\/|studio|cart|checkout|photobooth)/.test(pathname);
  const links = [
    brand.zalo && { href: `https://zalo.me/${brand.zalo.replace(/\D/g, "")}`, label: "Chat Zalo", color: "bg-[#0068ff]", icon: <span className="text-xs font-black">Zalo</span> },
    brand.messenger && { href: `https://m.me/${brand.messenger}`, label: "Messenger", color: "bg-[#a033ff]", icon: <MessageCircle className="size-5" /> },
    brand.phone && { href: `tel:${brand.phone}`, label: `Gọi ${brand.phone}`, color: "bg-mint-600", icon: <Phone className="size-5" /> },
  ].filter(Boolean) as { href: string; label: string; color: string; icon: React.ReactNode }[];
  // Trang thanh toán: cột tóm tắt dính bên phải, nút chat sẽ đè lên tổng tiền
  if (!links.length || pathname.startsWith("/checkout")) return null;
  return (
    <div className={cn("fixed bottom-20 right-3 z-30 flex-col items-end gap-2 sm:bottom-6 sm:right-6", busyBottom ? "hidden sm:flex" : "flex")}>
      {open &&
        links.map((l) => (
          <a key={l.href} href={l.href} target="_blank" rel="noreferrer" className="flex items-center gap-2">
            <span className="rounded-full bg-white px-3 py-1 text-sm font-semibold shadow">{l.label}</span>
            <span className={`grid size-11 place-items-center rounded-full text-white shadow-lg ${l.color}`}>{l.icon}</span>
          </a>
        ))}
      <button
        onClick={() => setOpen(!open)}
        aria-label="Liên hệ"
        className="grid size-14 place-items-center rounded-full bg-brand-500 text-white shadow-xl shadow-brand-500/40 transition hover:scale-105"
      >
        {open ? <X /> : <MessageCircle className="size-6" />}
      </button>
    </div>
  );
}
