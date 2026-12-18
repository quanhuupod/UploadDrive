import { data, Form, redirect } from "react-router";
import type { Route } from "./+types/post-edit";
import { get, run } from "~/lib/db.server";
import type { Post } from "~/lib/models.server";
import { requireAdmin } from "~/lib/session.server";
import { ErrorMsg, Flash, ImageField, PageHead, SaveBar } from "~/components/admin-ui";
import { slugify } from "~/lib/format";

export async function loader({ request, params }: Route.LoaderArgs) {
  await requireAdmin(request);
  const post = params.id === "new" ? null : get<Post>("SELECT * FROM posts WHERE id = ?", Number(params.id));
  if (params.id !== "new" && !post) throw data(null, { status: 404 });
  return { post, saved: new URL(request.url).searchParams.get("saved") === "1" };
}

export async function action({ request, params }: Route.ActionArgs) {
  await requireAdmin(request);
  const f = await request.formData();
  const title = String(f.get("title") || "").trim();
  if (!title) return { error: "Nhập tiêu đề" };
  const slug = slugify(String(f.get("slug") || "") || title);
  const id = params.id === "new" ? null : Number(params.id);
  const clash = get<{ id: number }>("SELECT id FROM posts WHERE slug = ?", slug);
  if (clash && clash.id !== id) return { error: "Đường dẫn đã tồn tại" };
  const vals = [title, slug, String(f.get("excerpt") || ""), String(f.get("cover") || ""), String(f.get("html") || ""), f.get("published") ? 1 : 0];
  const newId = id
    ? (run("UPDATE posts SET title=?, slug=?, excerpt=?, cover=?, html=?, published=? WHERE id=?", ...vals, id), id)
    : Number(run("INSERT INTO posts (title, slug, excerpt, cover, html, published) VALUES (?,?,?,?,?,?)", ...vals).lastInsertRowid);
  throw redirect(`/admin/posts/${newId}?saved=1`);
}

export default function PostEdit({ loaderData: { post, saved }, actionData }: Route.ComponentProps) {
  return (
    <>
      <PageHead title={post ? "Sửa bài viết" : "Bài viết mới"}>{post && <a href={`/blog/${post.slug}`} target="_blank" rel="noreferrer" className="btn-ghost ring-1 ring-black/10">Xem</a>}</PageHead>
      <Flash msg={saved ? "Đã lưu" : null} />
      <ErrorMsg msg={actionData?.error} />
      <Form method="post" className="card grid gap-3 p-4">
        <input name="title" defaultValue={post?.title} placeholder="Tiêu đề" className="input text-lg font-semibold" />
        <input name="slug" defaultValue={post?.slug} placeholder="duong-dan (tự tạo)" className="input" />
        <ImageField name="cover" defaultValue={post?.cover} folder="blog" label="Ảnh bìa" />
        <textarea name="excerpt" defaultValue={post?.excerpt} rows={2} placeholder="Tóm tắt" className="input" />
        <textarea name="html" defaultValue={post?.html} rows={16} placeholder="Nội dung HTML (<h2>, <p>, <ul>, <img src=...>)" className="input font-mono text-xs" />
        <label className="flex items-center gap-2 text-sm"><input type="checkbox" name="published" defaultChecked={post ? !!post.published : true} className="accent-brand-500" /> Đăng công khai</label>
        <SaveBar />
      </Form>
    </>
  );
}
