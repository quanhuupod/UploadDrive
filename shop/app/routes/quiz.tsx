import { Form, Link, useSearchParams } from "react-router";
import { useState } from "react";
import { ArrowLeft, Sparkles } from "lucide-react";
import type { Route } from "./+types/quiz";
import { listOccasions, listProducts } from "~/lib/models.server";
import { ProductGrid } from "~/components/product-card";
import { cn } from "~/lib/format";

export const meta: Route.MetaFunction = () => [{ title: "Gợi ý quà tặng — trả lời 3 câu hỏi" }];

const RECIPIENTS = [
  { v: "nguoi-yeu", l: "Người yêu", e: "💕" },
  { v: "ban-be", l: "Bạn bè", e: "🤝" },
  { v: "bo-me", l: "Bố mẹ", e: "👨‍👩‍👧" },
  { v: "dong-nghiep", l: "Đồng nghiệp / Sếp", e: "💼" },
  { v: "thay-co", l: "Thầy cô", e: "📚" },
  { v: "be-yeu", l: "Bé yêu", e: "🧸" },
];
const BUDGETS = [
  { v: "0-100000", l: "Dưới 100k" },
  { v: "100000-250000", l: "100k – 250k" },
  { v: "250000-500000", l: "250k – 500k" },
  { v: "500000-0", l: "Trên 500k" },
];

export async function loader({ request }: Route.LoaderArgs) {
  const sp = new URL(request.url).searchParams;
  const occasions = listOccasions();
  const who = sp.get("who");
  const occ = sp.get("occ");
  const budget = sp.get("budget");
  if (!who || !budget) return { occasions, results: null };
  const [min, max] = budget.split("-").map(Number);
  const pool = listProducts({ minPrice: min || undefined, maxPrice: max || undefined, perPage: 500, sort: "bestseller" }).items;
  const scored = pool
    .map((p) => ({ p, s: (p.tags.includes(who) ? 3 : 0) + (occ && p.occasions.includes(occ) ? 2 : 0) + Math.min(1, p.sold / 200) }))
    .sort((a, b) => b.s - a.s)
    .slice(0, 12)
    .map((x) => x.p);
  return { occasions, results: scored };
}

export default function Quiz({ loaderData: { occasions, results } }: Route.ComponentProps) {
  const [sp] = useSearchParams();
  const [step, setStep] = useState(0);
  const [ans, setAns] = useState({ who: sp.get("who") || "", occ: sp.get("occ") || "", budget: sp.get("budget") || "" });

  if (results)
    return (
      <div className="container-x py-6">
        <div className="mb-6 rounded-3xl bg-brand-50 p-6 text-center">
          <Sparkles className="mx-auto size-8 text-brand-500" />
          <h1 className="mt-2 font-display text-3xl font-extrabold">Gợi ý dành riêng cho bạn</h1>
          <p className="text-black/60">
            Quà cho <b>{RECIPIENTS.find((r) => r.v === sp.get("who"))?.l}</b>
            {sp.get("occ") && <> dịp <b>{occasions.find((o) => o.slug === sp.get("occ"))?.name}</b></>}
            , ngân sách <b>{BUDGETS.find((b) => b.v === sp.get("budget"))?.l}</b>
          </p>
          <Link to="/quiz" className="btn-outline mt-4">Làm lại</Link>
        </div>
        <ProductGrid items={results} empty="Chưa tìm thấy quà phù hợp — thử mở rộng ngân sách nhé!" />
      </div>
    );

  const steps = [
    { q: "Bạn muốn tặng quà cho ai?", key: "who" as const, opts: RECIPIENTS.map((r) => ({ v: r.v, l: `${r.e} ${r.l}` })) },
    { q: "Nhân dịp gì?", key: "occ" as const, opts: [...occasions.map((o) => ({ v: o.slug, l: o.name })), { v: "", l: "Không có dịp đặc biệt" }] },
    { q: "Ngân sách của bạn?", key: "budget" as const, opts: BUDGETS },
  ];
  const cur = steps[step];
  return (
    <div className="container-x max-w-2xl py-10">
      <div className="mb-6 flex items-center gap-3">
        {step > 0 && <button onClick={() => setStep(step - 1)} className="btn-ghost !p-2" aria-label="Quay lại"><ArrowLeft /></button>}
        <div className="h-2 flex-1 overflow-hidden rounded-full bg-black/10">
          <div className="h-full bg-brand-500 transition-all" style={{ width: `${((step + 1) / steps.length) * 100}%` }} />
        </div>
        <span className="text-sm text-black/50">{step + 1}/{steps.length}</span>
      </div>
      <h1 className="text-center font-display text-3xl font-extrabold">{cur.q}</h1>
      <Form className="mt-8 grid gap-3 sm:grid-cols-2">
        {Object.entries(ans).map(([k, v]) => <input key={k} type="hidden" name={k} value={k === cur.key ? "" : v} disabled={k === cur.key} />)}
        {cur.opts.map((o) => {
          const isLast = step === steps.length - 1;
          const cls = cn("rounded-2xl bg-white p-5 text-left text-lg font-semibold ring-1 ring-black/10 transition hover:ring-2 hover:ring-brand-400", ans[cur.key] === o.v && "ring-2 ring-brand-500");
          return isLast ? (
            <button key={o.v} name={cur.key} value={o.v} className={cls}>{o.l}</button>
          ) : (
            <button key={o.v || "none"} type="button" className={cls} onClick={() => { setAns({ ...ans, [cur.key]: o.v }); setStep(step + 1); }}>{o.l}</button>
          );
        })}
      </Form>
    </div>
  );
}
