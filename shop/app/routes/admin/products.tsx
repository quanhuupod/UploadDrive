import { Form, Link, useSearchParams } from "react-router";
import { Plus } from "lucide-react";
import type { Route } from "./+types/products";
import { run } from "~/lib/db.server";
import { listCategories, listProducts } from "~/lib/models.server";
import { requireAdmin } from "~/lib/session.server";
import { Pagination } from "~/components/pagination";
import { DeleteButton, PageHead } from "~/components/admin-ui";
import { productImage, vnd } from "~/lib/format";

export async function loader({ request }: Route.LoaderArgs) {
  await requireAdmin(request);
  const sp = new URL(request.url).searchParams;
  return {
    result: listProducts({ includeInactive: true, q: sp.get("q") || undefined, categoryId: Number(sp.get("cat")) || undefined, page: Number(sp.get("page")) || 1, perPage: 40, sort: "newest" }),
    categories: listCategories(),
  };
}

export async function action({ request }: Route.ActionArgs) {
  await requireAdmin(request);
  const form = await request.formData();
  const id = Number(form.get("id"));
  if (form.get("intent") === "delete") run("DELETE FROM products WHERE id = ?", id);
  if (form.get("intent") === "toggle") run("UPDATE products SET active = 1 - active WHERE id = ?", id);
  return null;
}

export default function AdminProducts({ loaderData: { result, categories } }: Route.ComponentProps) {
  const [sp] = useSearchParams();
  return (
    <>
      <PageHead title={`Sản phẩm (${result.total})`}>
        <Link to="/admin/products/new" className="btn-primary"><Plus className="size-4" /> Thêm sản phẩm</Link>
      </PageHead>
      <Form className="mb-4 flex flex-wrap gap-2">
        <input name="q" defaultValue={sp.get("q") || ""} placeholder="Tìm tên..." className="input !w-64" />
        <select name="cat" defaultValue={sp.get("cat") || ""} className="input !w-auto">
          <option value="">Mọi danh mục</option>
          {categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
        </select>
        <button className="btn-dark">Lọc</button>
      </Form>
      <div className="card overflow-x-auto">
        <table className="admin-table">
          <thead><tr><th></th><th>Tên</th><th>Danh mục</th><th>Giá</th><th>Đã bán</th><th>Hiển thị</th><th></th></tr></thead>
          <tbody>
            {result.items.map((p) => (
              <tr key={p.id}>
                <td><img src={productImage(p.images)} alt="" className="size-12 rounded-lg object-cover" /></td>
                <td><Link to={`/admin/products/${p.id}`} className="font-semibold hover:text-brand-600">{p.name}</Link><div className="text-xs text-black/60">/p/{p.slug}</div></td>
                <td>{p.categoryName}</td>
                <td>{vnd(p.price)}{p.flash && <div className="text-xs text-brand-600">⚡ {vnd(p.flash.salePrice)}</div>}</td>
                <td>{p.sold}</td>
                <td>
                  <Form method="post"><input type="hidden" name="id" value={p.id} />
                    <button name="intent" value="toggle" className={`rounded-full px-2.5 py-0.5 text-xs ${p.active ? "bg-mint-100 text-mint-600" : "bg-black/5 text-black/65"}`}>{p.active ? "Đang bán" : "Ẩn"}</button>
                  </Form>
                </td>
                <td><DeleteButton id={p.id} confirmText={`Xoá "${p.name}"?`} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <Pagination page={result.page} pages={result.pages} />
    </>
  );
}
