import { Form } from "react-router";
import type { Route } from "./+types/faqs";
import { run } from "~/lib/db.server";
import { listFaqs } from "~/lib/models.server";
import { requireAdmin } from "~/lib/session.server";
import { DeleteButton, PageHead, SaveBar } from "~/components/admin-ui";

export async function loader({ request }: Route.LoaderArgs) {
  await requireAdmin(request);
  return { faqs: listFaqs() };
}
export async function action({ request }: Route.ActionArgs) {
  await requireAdmin(request);
  const f = await request.formData();
  const id = Number(f.get("id")) || null;
  if (f.get("intent") === "delete") { run("DELETE FROM faqs WHERE id = ?", id); return null; }
  const q = String(f.get("q") || "").trim(), a = String(f.get("a") || "").trim(), sort = Number(f.get("sort")) || 0;
  if (!q || !a) return null;
  if (id) run("UPDATE faqs SET q=?, a=?, sort=? WHERE id=?", q, a, sort, id);
  else run("INSERT INTO faqs (q, a, sort) VALUES (?,?,?)", q, a, sort);
  return null;
}

export default function Faqs({ loaderData: { faqs } }: Route.ComponentProps) {
  return (
    <>
      <PageHead title="Câu hỏi thường gặp" />
      <div className="grid gap-3">
        {[...faqs, null].map((x) => (
          <div key={x?.id ?? "new"} className="card flex gap-2 p-4">
            <Form method="post" className="grid flex-1 gap-2 sm:grid-cols-[1fr_2fr_70px_auto]">
              <input type="hidden" name="id" value={x?.id ?? ""} />
              <textarea name="q" defaultValue={x?.q} placeholder="Câu hỏi" className="input" rows={2} />
              <textarea name="a" defaultValue={x?.a} placeholder="Trả lời" rows={2} className="input" />
              <input name="sort" type="number" defaultValue={x?.sort ?? 0} className="input" />
              <SaveBar label={x ? "Lưu" : "Thêm"} />
            </Form>
            {x && <DeleteButton id={x.id} />}
          </div>
        ))}
      </div>
    </>
  );
}
