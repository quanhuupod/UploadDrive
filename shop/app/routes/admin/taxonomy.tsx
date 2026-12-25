import { data, Form } from "react-router";
import type { Route } from "./+types/taxonomy";
import { all, get, run } from "~/lib/db.server";
import { requireAdmin } from "~/lib/session.server";
import { DeleteButton, ErrorMsg, ImageField, PageHead, SaveBar } from "~/components/admin-ui";
import { slugify } from "~/lib/format";

const KINDS = {
  categories: { title: "Danh mục", base: "/c/" },
  collections: { title: "Bộ sưu tập", base: "/collections/" },
  occasions: { title: "Quà theo dịp", base: "/qua-tang/" },
} as const;
type Kind = keyof typeof KINDS;
const kindOf = (k: string): Kind => {
  if (!Object.hasOwn(KINDS, k)) throw data(null, { status: 404 });
  return k as Kind;
};

export async function loader({ request, params }: Route.LoaderArgs) {
  await requireAdmin(request);
  const kind = kindOf(params.kind);
  return { kind, meta: KINDS[kind], items: all(`SELECT * FROM ${kind} ORDER BY sort, name`) };
}

export async function action({ request, params }: Route.ActionArgs) {
  await requireAdmin(request);
  const kind = kindOf(params.kind);
  const f = await request.formData();
  const id = Number(f.get("id")) || null;
  if (f.get("intent") === "delete") {
    if (kind === "occasions") {
      const slug = get<{ slug: string }>("SELECT slug FROM occasions WHERE id = ?", id)?.slug;
      if (slug) run("UPDATE products SET occasions = (SELECT json_group_array(value) FROM json_each(products.occasions) WHERE value != ?)", slug);
    }
    run(`DELETE FROM ${kind} WHERE id = ?`, id);
    return null;
  }
  const name = String(f.get("name") || "").trim();
  if (!name) return { error: "Nhập tên" };
  const slug = slugify(String(f.get("slug") || "") || name);
  const clash = get<{ id: number }>(`SELECT id FROM ${kind} WHERE slug = ?`, slug);
  if (clash && clash.id !== id) return { error: `Đường dẫn "${slug}" đã tồn tại` };
  const vals = [name, slug, String(f.get("image") || ""), String(f.get("description") || ""), Number(f.get("sort")) || 0];
  if (id) {
    const old = get<{ slug: string }>(`SELECT slug FROM ${kind} WHERE id = ?`, id);
    run(`UPDATE ${kind} SET name=?, slug=?, image=?, description=?, sort=? WHERE id=?`, ...vals, id);
    // đổi slug dịp tặng → cập nhật trong sản phẩm
    if (kind === "occasions" && old && old.slug !== slug)
      run("UPDATE products SET occasions = REPLACE(occasions, ?, ?) WHERE occasions LIKE ?", `"${old.slug}"`, `"${slug}"`, `%"${old.slug}"%`);
  } else run(`INSERT INTO ${kind} (name, slug, image, description, sort) VALUES (?,?,?,?,?)`, ...vals);
  return { ok: true };
}

export default function Taxonomy({ loaderData: { kind, meta, items }, actionData }: Route.ComponentProps) {
  return (
    <>
      <PageHead title={meta.title} />
      <ErrorMsg msg={(actionData as any)?.error} />
      <div className="grid gap-3">
        {[...items, null].map((it: any) => (
          <Form key={`${kind}-${it?.id ?? "new"}`} method="post" className="card grid items-start gap-3 p-4 md:grid-cols-[auto_1fr_1fr_80px_auto]">
            <input type="hidden" name="id" value={it?.id ?? ""} />
            <ImageField name="image" defaultValue={it?.image} folder="categories" />
            <div className="grid gap-2">
              <input name="name" defaultValue={it?.name} placeholder={it ? "Tên" : "Tên mục mới"} className="input" />
              <input name="slug" defaultValue={it?.slug} placeholder="duong-dan (tự tạo)" className="input text-xs" />
            </div>
            <textarea name="description" defaultValue={it?.description} placeholder="Mô tả" rows={3} className="input" />
            <input name="sort" type="number" defaultValue={it?.sort ?? 0} className="input" title="Thứ tự" />
            <div className="flex items-center gap-1">
              <SaveBar label={it ? "Lưu" : "Thêm"} />
              {it && <a href={`${meta.base}${it.slug}`} target="_blank" rel="noreferrer" className="btn-ghost !px-2 text-xs">Xem</a>}
            </div>
          </Form>
        ))}
      </div>
      <div className="mt-2 flex flex-wrap gap-2">
        {items.map((it: any) => <span key={it.id} className="flex items-center gap-1 rounded-full bg-white px-3 py-1 text-xs">{it.name}<DeleteButton id={it.id} confirmText={`Xoá "${it.name}"?`} /></span>)}
      </div>
    </>
  );
}
