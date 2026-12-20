import { Link } from "react-router";
import { Plus } from "lucide-react";
import type { Route } from "./+types/posts";
import { run } from "~/lib/db.server";
import { listPosts } from "~/lib/models.server";
import { requireAdmin } from "~/lib/session.server";
import { DeleteButton, PageHead } from "~/components/admin-ui";
import { formatDate } from "~/lib/format";

export async function loader({ request }: Route.LoaderArgs) {
  await requireAdmin(request);
  return { posts: listPosts(500, true) };
}
export async function action({ request }: Route.ActionArgs) {
  await requireAdmin(request);
  const f = await request.formData();
  if (f.get("intent") === "delete") run("DELETE FROM posts WHERE id = ?", Number(f.get("id")));
  return null;
}

export default function Posts({ loaderData: { posts } }: Route.ComponentProps) {
  return (
    <>
      <PageHead title="Blog"><Link to="/admin/posts/new" className="btn-primary"><Plus className="size-4" /> Viết bài</Link></PageHead>
      <div className="card overflow-x-auto">
        <table className="admin-table">
          <thead><tr><th>Tiêu đề</th><th>Ngày</th><th>Trạng thái</th><th></th></tr></thead>
          <tbody>
            {posts.map((p) => (
              <tr key={p.id}>
                <td><Link to={`/admin/posts/${p.id}`} className="font-semibold hover:text-brand-600">{p.title}</Link></td>
                <td>{formatDate(p.created_at)}</td>
                <td>{p.published ? "Đã đăng" : "Nháp"}</td>
                <td><DeleteButton id={p.id} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
