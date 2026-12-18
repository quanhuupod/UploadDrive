import { Form } from "react-router";
import type { Route } from "./+types/pages";
import { run } from "~/lib/db.server";
import { listPages } from "~/lib/models.server";
import { requireAdmin } from "~/lib/session.server";
import { Flash, PageHead, SaveBar } from "~/components/admin-ui";

const PAGES = [
  { slug: "about", title: "Về chúng mình", url: "/about" },
  { slug: "policy-doi-tra", title: "Chính sách đổi trả", url: "/policy/doi-tra" },
  { slug: "policy-van-chuyen", title: "Chính sách vận chuyển", url: "/policy/van-chuyen" },
  { slug: "policy-thanh-toan", title: "Hình thức thanh toán", url: "/policy/thanh-toan" },
  { slug: "policy-bao-mat", title: "Chính sách bảo mật", url: "/policy/bao-mat" },
  { slug: "policy-dieu-khoan", title: "Điều khoản sử dụng", url: "/policy/dieu-khoan" },
];

export async function loader({ request }: Route.LoaderArgs) {
  await requireAdmin(request);
  const saved = Object.fromEntries(listPages().map((p) => [p.slug, p]));
  return { pages: PAGES.map((p) => ({ ...p, title: saved[p.slug]?.title || p.title, html: saved[p.slug]?.html || "" })) };
}

export async function action({ request }: Route.ActionArgs) {
  await requireAdmin(request);
  const f = await request.formData();
  const slug = String(f.get("slug"));
  if (!PAGES.some((p) => p.slug === slug)) return { msg: "" };
  run("INSERT INTO pages (slug, title, html) VALUES (?,?,?) ON CONFLICT(slug) DO UPDATE SET title=excluded.title, html=excluded.html", slug, String(f.get("title") || ""), String(f.get("html") || ""));
  return { msg: "Đã lưu trang" };
}

export default function Pages({ loaderData: { pages }, actionData }: Route.ComponentProps) {
  return (
    <>
      <PageHead title="Trang & chính sách" />
      <Flash msg={actionData?.msg} />
      <div className="grid gap-4">
        {pages.map((p) => (
          <details key={p.slug} className="card p-4">
            <summary className="cursor-pointer font-semibold">{p.title} <a href={p.url} target="_blank" rel="noreferrer" className="ml-2 text-xs font-normal text-brand-600">{p.url}</a></summary>
            <Form method="post" className="mt-3 grid gap-2">
              <input type="hidden" name="slug" value={p.slug} />
              <input name="title" defaultValue={p.title} className="input" />
              <textarea name="html" defaultValue={p.html} rows={12} className="input font-mono text-xs" />
              <SaveBar />
            </Form>
          </details>
        ))}
      </div>
    </>
  );
}
