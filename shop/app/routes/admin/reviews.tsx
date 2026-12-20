import { Form } from "react-router";
import type { Route } from "./+types/reviews";
import { get, run } from "~/lib/db.server";
import { listReviews, refreshProductRating } from "~/lib/models.server";
import { requireAdmin } from "~/lib/session.server";
import { DeleteButton, PageHead } from "~/components/admin-ui";
import { Stars } from "~/components/stars";
import { formatDate } from "~/lib/format";

export async function loader({ request }: Route.LoaderArgs) {
  await requireAdmin(request);
  return { reviews: listReviews({ approvedOnly: false, limit: 300 }) };
}
export async function action({ request }: Route.ActionArgs) {
  await requireAdmin(request);
  const f = await request.formData();
  const id = Number(f.get("id"));
  const pid = get<{ product_id: number }>("SELECT product_id FROM reviews WHERE id = ?", id)?.product_id;
  if (f.get("intent") === "delete") run("DELETE FROM reviews WHERE id = ?", id);
  if (f.get("intent") === "toggle") run("UPDATE reviews SET approved = 1 - approved WHERE id = ?", id);
  if (pid) refreshProductRating(pid);
  return null;
}

export default function Reviews({ loaderData: { reviews } }: Route.ComponentProps) {
  return (
    <>
      <PageHead title="Đánh giá" />
      <div className="grid gap-2">
        {reviews.map((r) => (
          <div key={r.id} className="card flex items-start gap-3 p-4">
            <div className="flex-1">
              <div className="flex flex-wrap items-center gap-2"><b>{r.name}</b><Stars value={r.rating} /><span className="text-xs text-black/60">{formatDate(r.created_at)} · {r.product_name}</span></div>
              <p className="mt-1 text-sm">{r.content}</p>
            </div>
            <Form method="post"><input type="hidden" name="id" value={r.id} />
              <button name="intent" value="toggle" className={`rounded-full px-3 py-1 text-xs ${r.approved ? "bg-mint-100 text-mint-600" : "bg-amber-100 text-amber-700"}`}>{r.approved ? "Đang hiện" : "Duyệt"}</button>
            </Form>
            <DeleteButton id={r.id} />
          </div>
        ))}
        {!reviews.length && <p className="text-black/65">Chưa có đánh giá.</p>}
      </div>
    </>
  );
}
