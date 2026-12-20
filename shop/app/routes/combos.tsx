import { Link } from "react-router";
import type { Route } from "./+types/combos";
import { getProductsByIds, listCategories, listCombos } from "~/lib/models.server";
import { Breadcrumb } from "~/components/breadcrumb";
import { ProductRow } from "~/components/product-card";
import { vnd } from "~/lib/format";
import { TwoTone } from "~/components/two-tone";

export const meta: Route.MetaFunction = () => [{ title: "Combo tiết kiệm" }];

export async function loader() {
  const cats = new Map(listCategories().map((c) => [c.id, c]));
  return {
    combos: listCombos().map((c) => ({
      ...c,
      products: c.rule.type === "bundle" ? getProductsByIds(c.rule.productIds) : [],
      categories: c.rule.type === "qty" ? (c.rule.categoryIds || []).map((id) => cats.get(id)).filter(Boolean) : [],
    })),
  };
}

export default function Combos({ loaderData }: Route.ComponentProps) {
  return (
    <div className="container-x">
      <Breadcrumb items={[{ label: "Combo" }]} />
      <h1 className="section-title"><TwoTone text="Combo tiết kiệm" /></h1>
      <p className="mt-1 text-black/75">Giảm giá tự động áp dụng trong giỏ hàng khi đủ điều kiện — không cần nhập mã.</p>
      <div className="mt-6 grid gap-6">
        {loaderData.combos.map((c) => (
          <section key={c.id} className="card overflow-hidden">
            <div className="flex flex-wrap items-center gap-4 bg-mint-100 p-5">
              {c.image && <img src={c.image} alt="" className="size-20 rounded-2xl object-cover" />}
              <div className="flex-1">
                <h2 className="font-display text-2xl font-bold">{c.name}</h2>
                <p className="text-sm text-black/75">{c.description}</p>
              </div>
              <span className="chip !bg-white !text-base">
                {c.rule.type === "qty" ? `Mua từ ${c.rule.minQty} giảm ${c.rule.percent}%` : `Trọn bộ chỉ ${vnd(c.rule.price)}`}
              </span>
            </div>
            <div className="p-5">
              {c.products.length > 0 && <ProductRow items={c.products} />}
              {c.categories.length > 0 && (
                <div className="flex flex-wrap gap-2">
                  <span className="text-sm text-black/75">Áp dụng cho:</span>
                  {c.categories.map((cat: any) => <Link key={cat.id} to={`/c/${cat.slug}`} className="chip">{cat.name}</Link>)}
                </div>
              )}
              {c.rule.type === "qty" && !c.categories.length && <Link to="/products" className="btn-outline">Áp dụng cho mọi sản phẩm — chọn quà ngay</Link>}
            </div>
          </section>
        ))}
        {!loaderData.combos.length && <p className="text-black/65">Chưa có combo nào.</p>}
      </div>
    </div>
  );
}
