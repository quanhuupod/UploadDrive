import { Link } from "react-router";
import { ChevronRight } from "lucide-react";

/** Luôn nằm trên 1 dòng: các mục cha giữ nguyên, mục cuối (tên trang) dài quá thì cắt bằng "…" */
export function Breadcrumb({ items }: { items: { label: string; to?: string }[] }) {
  return (
    <nav className="flex min-w-0 items-center gap-1 overflow-hidden whitespace-nowrap py-3 text-sm text-black/65" aria-label="breadcrumb">
      <Link to="/" className="shrink-0 hover:text-brand-600">Trang chủ</Link>
      {items.map((it, i) => {
        const last = i === items.length - 1;
        return (
          <span key={i} className={last ? "flex min-w-0 items-center gap-1" : "flex shrink-0 items-center gap-1"}>
            <ChevronRight className="size-3.5 shrink-0" />
            {it.to ? (
              <Link to={it.to} className={last ? "truncate hover:text-brand-600" : "hover:text-brand-600"}>{it.label}</Link>
            ) : (
              <span className="truncate text-ink" title={it.label}>{it.label}</span>
            )}
          </span>
        );
      })}
    </nav>
  );
}
