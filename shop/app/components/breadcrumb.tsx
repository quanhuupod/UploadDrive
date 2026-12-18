import { Link } from "react-router";
import { ChevronRight } from "lucide-react";

export function Breadcrumb({ items }: { items: { label: string; to?: string }[] }) {
  return (
    <nav className="flex flex-wrap items-center gap-1 py-3 text-sm text-black/50" aria-label="breadcrumb">
      <Link to="/" className="hover:text-brand-600">Trang chủ</Link>
      {items.map((it, i) => (
        <span key={i} className="flex items-center gap-1">
          <ChevronRight className="size-3.5" />
          {it.to ? <Link to={it.to} className="hover:text-brand-600">{it.label}</Link> : <span className="text-ink">{it.label}</span>}
        </span>
      ))}
    </nav>
  );
}
