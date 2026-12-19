import { Form } from "react-router";
import type { Route } from "./+types/designs";
import { all, run } from "~/lib/db.server";
import { designFilesFor, type Design } from "~/lib/models.server";
import { DesignFilesLinks } from "~/components/design-files";
import { requireAdmin } from "~/lib/session.server";
import { DeleteButton, PageHead } from "~/components/admin-ui";
import { formatDate } from "~/lib/format";

export async function loader({ request }: Route.LoaderArgs) {
  await requireAdmin(request);
  const designs = all<Design>(`SELECT d.*, p.name AS product_name FROM designs d LEFT JOIN products p ON p.id = d.product_id ORDER BY (d.public = 2) DESC, d.id DESC LIMIT 300`);
  return { designs, files: designFilesFor(designs.map((d) => d.image)) };
}
export async function action({ request }: Route.ActionArgs) {
  await requireAdmin(request);
  const f = await request.formData();
  const id = Number(f.get("id"));
  const intent = f.get("intent");
  if (intent === "delete") run("DELETE FROM designs WHERE id = ?", id);
  if (intent === "approve") run("UPDATE designs SET public = 1 WHERE id = ?", id);
  if (intent === "hide") run("UPDATE designs SET public = 0 WHERE id = ?", id);
  return null;
}

const LABEL: Record<number, string> = { 0: "Riêng tư", 1: "Công khai", 2: "Chờ duyệt" };

export default function Designs({ loaderData: { designs, files } }: Route.ComponentProps) {
  return (
    <>
      <PageHead title="Thiết kế của khách" />
      <p className="mb-4 text-sm text-black/60">Ảnh khách tạo trong Studio/Photobooth. Mẫu khách chọn “chia sẻ” cần duyệt trước khi hiện ở trang Cộng đồng.</p>
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
        {designs.map((d) => (
          <div key={d.id} className="card overflow-hidden">
            <a href={d.image} target="_blank" rel="noreferrer"><img src={d.image} alt="" className="aspect-square w-full object-cover" /></a>
            <div className="grid gap-1 p-2 text-xs">
              <div className="line-clamp-1">{d.product_name || "—"}</div>
              <div className="text-black/40">{formatDate(d.created_at)} · {LABEL[d.public]} · ♥ {d.likes}</div>
              {d.print_image ? <DesignFilesLinks files={files[d.image]} mockup={d.image} /> : null}
              <div className="flex items-center gap-1">
                <Form method="post" className="flex-1"><input type="hidden" name="id" value={d.id} />
                  {d.public === 1 ? <button name="intent" value="hide" className="btn-ghost w-full !py-1 text-xs ring-1 ring-black/10">Ẩn</button>
                    : <button name="intent" value="approve" className="btn-primary w-full !py-1 text-xs">Công khai</button>}
                </Form>
                <DeleteButton id={d.id} />
              </div>
            </div>
          </div>
        ))}
      </div>
    </>
  );
}
