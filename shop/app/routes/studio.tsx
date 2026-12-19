import { redirect } from "react-router";
import { Palette } from "lucide-react";
import type { Route } from "./+types/studio";
import { listProducts } from "~/lib/models.server";
import { ProductCard } from "~/components/product-card";

export const meta: Route.MetaFunction = () => [{ title: "Quà tự thiết kế" }];

/** Danh sách sản phẩm cho khách tự thiết kế. Thiết kế làm ngay trên trang sản phẩm. */
export async function loader({ request }: Route.LoaderArgs) {
  // link cũ /studio?product=... → mở thẳng khung thiết kế trên trang sản phẩm
  const slug = new URL(request.url).searchParams.get("product");
  if (slug) throw redirect(`/p/${encodeURIComponent(slug)}`, 301);
  return { products: listProducts({ perPage: 100 }).items.filter((p) => p.studio) };
}

export default function Studio({ loaderData: { products } }: Route.ComponentProps) {
  return (
    <div className="container-x py-6">
      <h1 className="section-title flex items-center gap-2"><Palette className="size-7 text-brand-500" /> <span><span className="text-brand-500">Quà</span> tự thiết kế</span></h1>
      <p className="mt-1 max-w-2xl text-black/60">
        Chọn món quà, rồi tự thêm chữ, ảnh, sticker và xem trước ngay trên sản phẩm. Shop in đúng phần nằm trong vùng in bạn thấy.
      </p>
      <div className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-3 sm:gap-4 lg:grid-cols-4">
        {products.map((p) => <ProductCard key={p.id} p={p} />)}
      </div>
      {!products.length && <p className="mt-6 text-black/50">Chưa có sản phẩm cho tự thiết kế.</p>}
    </div>
  );
}
