import { data, Link } from "react-router";
import type { Route } from "./+types/policy";
import { getPage } from "~/lib/models.server";
import { sanitizeHtml } from "~/lib/sanitize.server";
import { Breadcrumb } from "~/components/breadcrumb";

const POLICIES = [
  { slug: "doi-tra", label: "Đổi trả" },
  { slug: "van-chuyen", label: "Vận chuyển" },
  { slug: "thanh-toan", label: "Thanh toán" },
  { slug: "bao-mat", label: "Bảo mật" },
  { slug: "dieu-khoan", label: "Điều khoản" },
];

export const meta: Route.MetaFunction = ({ data }) => [{ title: data?.page.title || "Chính sách" }];

export async function loader({ params }: Route.LoaderArgs) {
  const page = getPage(`policy-${params.slug}`);
  if (!page) throw data(null, { status: 404 });
  return { page: { ...page, html: sanitizeHtml(page.html) }, slug: params.slug };
}

export default function Policy({ loaderData: { page, slug } }: Route.ComponentProps) {
  return (
    <div className="container-x">
      <Breadcrumb items={[{ label: page.title }]} />
      <div className="grid gap-6 lg:grid-cols-[220px_1fr]">
        <nav className="flex gap-2 overflow-x-auto lg:flex-col">
          {POLICIES.map((p) => (
            <Link key={p.slug} to={`/policy/${p.slug}`} className={`shrink-0 rounded-xl px-4 py-2 text-sm ${p.slug === slug ? "bg-brand-500 text-white" : "bg-white ring-1 ring-black/5"}`}>{p.label}</Link>
          ))}
        </nav>
        <article className="card p-6">
          <h1 className="font-display text-3xl font-bold">{page.title}</h1>
          <div className="prose-shop mt-4" dangerouslySetInnerHTML={{ __html: page.html }} />
        </article>
      </div>
    </div>
  );
}
