import { Form } from "react-router";
import type { Route } from "./+types/stores";
import { run } from "~/lib/db.server";
import { listStores } from "~/lib/models.server";
import { requireAdmin } from "~/lib/session.server";
import { DeleteButton, ImageField, PageHead, SaveBar } from "~/components/admin-ui";

export async function loader({ request }: Route.LoaderArgs) {
  await requireAdmin(request);
  return { stores: listStores() };
}
export async function action({ request }: Route.ActionArgs) {
  await requireAdmin(request);
  const f = await request.formData();
  const id = Number(f.get("id")) || null;
  if (f.get("intent") === "delete") { run("DELETE FROM stores WHERE id = ?", id); return null; }
  const v = ["name", "address", "phone", "hours", "map_url", "image"].map((k) => String(f.get(k) || "").trim());
  if (!v[0] || !v[1]) return null;
  if (id) run("UPDATE stores SET name=?, address=?, phone=?, hours=?, map_url=?, image=?, sort=? WHERE id=?", ...v, Number(f.get("sort")) || 0, id);
  else run("INSERT INTO stores (name, address, phone, hours, map_url, image, sort) VALUES (?,?,?,?,?,?,?)", ...v, Number(f.get("sort")) || 0);
  return null;
}

export default function Stores({ loaderData: { stores } }: Route.ComponentProps) {
  return (
    <>
      <PageHead title="Cửa hàng" />
      <div className="grid gap-3">
        {[...stores, null].map((s) => (
          <div key={s?.id ?? "new"} className="card flex gap-2 p-4">
            <Form method="post" className="grid flex-1 gap-2 md:grid-cols-[auto_1fr_1fr]">
              <input type="hidden" name="id" value={s?.id ?? ""} />
              <ImageField name="image" defaultValue={s?.image} folder="stores" />
              <div className="grid gap-2">
                <input name="name" defaultValue={s?.name} placeholder="Tên cửa hàng" className="input" />
                <input name="address" defaultValue={s?.address} placeholder="Địa chỉ" className="input" />
                <input name="phone" defaultValue={s?.phone} placeholder="Điện thoại" className="input" />
              </div>
              <div className="grid gap-2">
                <input name="hours" defaultValue={s?.hours} placeholder="Giờ mở cửa" className="input" />
                <input name="map_url" defaultValue={s?.map_url} placeholder="Link Google Maps" className="input" />
                <div className="flex gap-2"><input name="sort" type="number" defaultValue={s?.sort ?? 0} className="input !w-20" /><SaveBar label={s ? "Lưu" : "Thêm"} /></div>
              </div>
            </Form>
            {s && <DeleteButton id={s.id} />}
          </div>
        ))}
      </div>
    </>
  );
}
