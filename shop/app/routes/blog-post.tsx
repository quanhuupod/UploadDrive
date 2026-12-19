import { data, Link } from "react-router";
import type { Route } from "./+types/blog-post";
import { getPost, listPosts, listProducts } from "~/lib/models.server";
import { sanitizeHtml } from "~/lib/sanitize.server";
import { Breadcrumb } from "~/components/breadcrumb";
import { ProductRow } from "~/components/product-card";
import { formatDate, jsonLd } from "~/lib/format";
import { TwoTone } from "~/components/two-tone";

export const meta: Route.MetaFunction = ({ data }) =>
  data ? [
    { title: data.post.title }, { name: "description", content: data.post.excerpt },
    { property: "og:title", content: data.post.title }, { property: "og:type", content: "article" },
    ...(data.post.cover ? [{ property: "og:image", content: data.post.cover }] : []),
  ] : [];

export async function loader({ params }: Route.LoaderArgs) {
  const post = getPost(params.slug);
  if (!post) throw data(null, { status: 404 });
  return {
    post: { ...post, html: sanitizeHtml(post.html) },
    more: listPosts(4).filter((p) => p.id !== post.id).slice(0, 3),
    products: listProducts({ sort: "bestseller", perPage: 8 }).items,
  };
}

export default function BlogPost({ loaderData: { post, more, products } }: Route.ComponentProps) {
  return (
    <div className="container-x">
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: jsonLd({ "@context": "https://schema.org", "@type": "BlogPosting", headline: post.title, datePublished: post.created_at, image: post.cover }) }} />
      <Breadcrumb items={[{ label: "Blog", to: "/blog" }, { label: post.title }]} />
      <article className="mx-auto max-w-3xl">
        <div className="text-sm text-black/40">{formatDate(post.created_at)}</div>
        <h1 className="mt-2 font-display text-3xl font-extrabold leading-tight sm:text-4xl">{post.title}</h1>
        {post.cover && <img src={post.cover} alt="" className="mt-6 w-full rounded-3xl" />}
        <div className="prose-shop mt-6" dangerouslySetInnerHTML={{ __html: post.html }} />
      </article>
      <section className="mt-12"><h2 className="section-title mb-4"><TwoTone text="Quà được yêu thích" /></h2><ProductRow items={products} /></section>
      {more.length > 0 && (
        <section className="mt-12">
          <h2 className="section-title mb-4"><TwoTone text="Bài viết khác" /></h2>
          <div className="grid gap-4 sm:grid-cols-3">
            {more.map((p) => (
              <Link key={p.id} to={`/blog/${p.slug}`} className="rounded-3xl bg-white p-4 ring-1 ring-black/5 hover:ring-brand-300">
                <h3 className="font-bold">{p.title}</h3><p className="mt-1 line-clamp-2 text-sm text-black/60">{p.excerpt}</p>
              </Link>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
