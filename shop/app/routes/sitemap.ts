import type { Route } from "./+types/sitemap";
import { all } from "~/lib/db.server";

export async function loader({ request }: Route.LoaderArgs) {
  const origin = new URL(request.url).origin;
  const urls: string[] = ["/", "/products", "/collections", "/qua-tang", "/combos", "/flash-sale", "/blog", "/faq", "/about", "/stores", "/quiz", "/studio", "/community", "/photobooth", "/track"];
  for (const r of all<{ slug: string }>("SELECT slug FROM categories")) urls.push(`/c/${r.slug}`);
  for (const r of all<{ slug: string }>("SELECT slug FROM collections")) urls.push(`/collections/${r.slug}`);
  for (const r of all<{ slug: string }>("SELECT slug FROM occasions")) urls.push(`/qua-tang/${r.slug}`);
  for (const r of all<{ slug: string }>("SELECT slug FROM products WHERE active = 1")) urls.push(`/p/${r.slug}`);
  for (const r of all<{ slug: string }>("SELECT slug FROM posts WHERE published = 1")) urls.push(`/blog/${r.slug}`);
  for (const r of all<{ slug: string }>("SELECT slug FROM pages WHERE slug LIKE 'policy-%'")) urls.push(`/policy/${r.slug.slice(7)}`);
  const esc = (s: string) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;");
  const xml = `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls.map((u) => `  <url><loc>${esc(origin + u)}</loc></url>`).join("\n")}\n</urlset>`;
  return new Response(xml, { headers: { "Content-Type": "application/xml; charset=utf-8", "Cache-Control": "public, max-age=3600" } });
}
