import { Link } from "react-router";
import type { Route } from "./+types/blog";
import { listPosts } from "~/lib/models.server";
import { Breadcrumb } from "~/components/breadcrumb";
import { formatDate } from "~/lib/format";
import { TwoTone } from "~/components/two-tone";

export const meta: Route.MetaFunction = () => [{ title: "Blog ý tưởng quà tặng" }];
export const loader = () => ({ posts: listPosts(60) });

export default function Blog({ loaderData }: Route.ComponentProps) {
  const [first, ...rest] = loaderData.posts;
  return (
    <div className="container-x">
      <Breadcrumb items={[{ label: "Blog" }]} />
      <h1 className="section-title mb-6"><TwoTone text="Góc ý tưởng quà tặng" /></h1>
      {!first && <p className="text-black/65">Chưa có bài viết.</p>}
      {first && (
        <Link to={`/blog/${first.slug}`} className="group mb-8 grid overflow-hidden rounded-3xl bg-white ring-1 ring-black/5 md:grid-cols-2">
          <img src={first.cover || "/placeholder/product.svg"} alt="" className="aspect-[16/10] size-full object-cover" />
          <div className="p-6">
            <div className="text-xs text-black/60">{formatDate(first.created_at)}</div>
            <h2 className="mt-2 font-display text-2xl font-bold group-hover:text-brand-600">{first.title}</h2>
            <p className="mt-2 text-black/75">{first.excerpt}</p>
          </div>
        </Link>
      )}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {rest.map((p) => (
          <Link key={p.id} to={`/blog/${p.slug}`} className="group overflow-hidden rounded-3xl bg-white ring-1 ring-black/5">
            <img src={p.cover || "/placeholder/product.svg"} alt="" loading="lazy" className="aspect-[16/10] w-full object-cover" />
            <div className="p-4">
              <div className="text-xs text-black/60">{formatDate(p.created_at)}</div>
              <h3 className="mt-1 line-clamp-2 font-bold group-hover:text-brand-600">{p.title}</h3>
              <p className="mt-1 line-clamp-2 text-sm text-black/75">{p.excerpt}</p>
            </div>
          </Link>
        ))}
      </div>
    </div>
  );
}
