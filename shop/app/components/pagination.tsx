import { Link, useLocation } from "react-router";
import { cn } from "~/lib/format";

export function Pagination({ page, pages }: { page: number; pages: number }) {
  const loc = useLocation();
  if (pages <= 1) return null;
  const href = (p: number) => {
    const sp = new URLSearchParams(loc.search);
    sp.set("page", String(p));
    return `${loc.pathname}?${sp}`;
  };
  const nums: number[] = [];
  for (let i = Math.max(1, page - 2); i <= Math.min(pages, page + 2); i++) nums.push(i);
  return (
    <div className="mt-10 flex justify-center gap-1.5">
      {page > 1 && <Link to={href(page - 1)} className="btn-ghost">‹</Link>}
      {nums.map((n) => (
        <Link key={n} to={href(n)} className={cn("btn !px-4", n === page ? "bg-brand-500 text-white" : "bg-white ring-1 ring-black/10")}>
          {n}
        </Link>
      ))}
      {page < pages && <Link to={href(page + 1)} className="btn-ghost">›</Link>}
    </div>
  );
}
