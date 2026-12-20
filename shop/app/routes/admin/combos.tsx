import { Form } from "react-router";
import { useState } from "react";
import type { Route } from "./+types/combos";
import { all, run } from "~/lib/db.server";
import { listCategories, listCombos, type ComboRule } from "~/lib/models.server";
import { requireAdmin } from "~/lib/session.server";
import { DeleteButton, ErrorMsg, ImageField, PageHead, SaveBar } from "~/components/admin-ui";
import { slugify, vnd } from "~/lib/format";

export async function loader({ request }: Route.LoaderArgs) {
  await requireAdmin(request);
  return { combos: listCombos(true), categories: listCategories(), products: all<{ id: number; name: string }>("SELECT id, name FROM products ORDER BY name") };
}

export async function action({ request }: Route.ActionArgs) {
  await requireAdmin(request);
  const f = await request.formData();
  const id = Number(f.get("id")) || null;
  if (f.get("intent") === "delete") { run("DELETE FROM combos WHERE id = ?", id); return null; }
  const name = String(f.get("name") || "").trim();
  if (!name) return { error: "Nhập tên combo" };
  const rule: ComboRule = f.get("type") === "bundle"
    ? { type: "bundle", productIds: f.getAll("productIds").map(Number), price: Number(f.get("price")) || 0 }
    : { type: "qty", minQty: Number(f.get("minQty")) || 2, percent: Number(f.get("percent")) || 0, categoryIds: f.getAll("categoryIds").map(Number) };
  if (rule.type === "bundle" && (rule.productIds.length < 2 || !rule.price)) return { error: "Combo trọn bộ cần ≥ 2 sản phẩm và giá combo" };
  if (rule.type === "qty" && !rule.percent) return { error: "Nhập % giảm" };
  const vals = [String(f.get("description") || ""), String(f.get("image") || ""), JSON.stringify(rule), f.get("active") ? 1 : 0];
  if (id) run("UPDATE combos SET name=?, slug=?, description=?, image=?, rule=?, active=? WHERE id=?", name, `${slugify(name)}-${id}`, ...vals, id);
  else run("INSERT INTO combos (name, slug, description, image, rule, active) VALUES (?,?,?,?,?,?)", name, `${slugify(name)}-${Date.now().toString(36)}`, ...vals);
  return { ok: true };
}

export default function Combos({ loaderData: d, actionData }: Route.ComponentProps) {
  return (
    <>
      <PageHead title="Combo" />
      <p className="mb-4 text-sm text-black/75">Combo tự áp dụng trong giỏ hàng. Nếu đơn khớp nhiều combo, hệ thống chọn combo giảm nhiều nhất.</p>
      <ErrorMsg msg={(actionData as any)?.error} />
      <div className="grid gap-4">
        {[...d.combos, null].map((c) => <ComboForm key={c?.id ?? "new"} c={c} d={d} />)}
      </div>
    </>
  );
}

function ComboForm({ c, d }: { c: Route.ComponentProps["loaderData"]["combos"][number] | null; d: Route.ComponentProps["loaderData"] }) {
  const [type, setType] = useState(c?.rule.type || "qty");
  const r = c?.rule as any;
  return (
    <div className="card relative p-4">
    {c && <div className="absolute right-3 top-3"><DeleteButton id={c.id} /></div>}
    <Form method="post" className="grid gap-3 md:grid-cols-[auto_1fr_1fr]">
      <input type="hidden" name="id" value={c?.id ?? ""} />
      <ImageField name="image" defaultValue={c?.image} folder="combos" />
      <div className="grid gap-2">
        <input name="name" defaultValue={c?.name} placeholder={c ? "Tên" : "Tên combo mới"} className="input" />
        <textarea name="description" defaultValue={c?.description} placeholder="Mô tả ngắn" rows={2} className="input" />
        <label className="flex items-center gap-2 text-sm"><input type="checkbox" name="active" defaultChecked={c ? c.active : true} className="accent-brand-500" /> Đang áp dụng</label>
      </div>
      <div className="grid gap-2">
        <select name="type" value={type} onChange={(e) => setType(e.target.value as any)} className="input">
          <option value="qty">Mua nhiều giảm %</option>
          <option value="bundle">Trọn bộ giá cố định</option>
        </select>
        {type === "qty" ? (
          <>
            <div className="grid grid-cols-2 gap-2">
              <input name="minQty" type="number" defaultValue={r?.minQty ?? 2} placeholder="Số lượng tối thiểu" className="input" />
              <input name="percent" type="number" defaultValue={r?.percent ?? ""} placeholder="% giảm" className="input" />
            </div>
            <select name="categoryIds" multiple defaultValue={(r?.categoryIds || []).map(String)} className="input h-24" title="Để trống = mọi sản phẩm">
              {d.categories.map((x) => <option key={x.id} value={x.id}>{x.name}</option>)}
            </select>
            <span className="text-xs text-black/60">Chọn danh mục áp dụng (không chọn = tất cả)</span>
          </>
        ) : (
          <>
            <select name="productIds" multiple defaultValue={(r?.productIds || []).map(String)} className="input h-24">
              {d.products.map((x) => <option key={x.id} value={x.id}>{x.name}</option>)}
            </select>
            <input name="price" type="number" defaultValue={r?.price ?? ""} placeholder="Giá trọn bộ" className="input" />
            {r?.price ? <span className="text-xs text-black/60">Hiện tại: {vnd(r.price)}</span> : null}
          </>
        )}
        <SaveBar label={c ? "Lưu" : "Thêm combo"} />
      </div>
    </Form>
    </div>
  );
}
