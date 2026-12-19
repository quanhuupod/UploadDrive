import { useEffect } from "react";
import { Link, useFetcher } from "react-router";
import type { Route } from "./+types/wishlist";
import { getProductsByIds, type Product } from "~/lib/models.server";
import { ProductGrid } from "~/components/product-card";
import { Breadcrumb } from "~/components/breadcrumb";
import { useLocalList, WISHLIST_KEY } from "~/components/local-list";
import { TwoTone } from "~/components/two-tone";

export const meta: Route.MetaFunction = () => [{ title: "Sản phẩm yêu thích" }, { name: "robots", content: "noindex" }];

// ?ids=1,2,3 — cũng được dùng bởi "đã xem gần đây"
export async function loader({ request }: Route.LoaderArgs) {
  const ids = (new URL(request.url).searchParams.get("ids") || "")
    .split(",").map(Number).filter((n) => Number.isInteger(n) && n > 0).slice(0, 60);
  return { products: ids.length ? getProductsByIds(ids) : [] };
}

export default function Wishlist() {
  const { ids } = useLocalList(WISHLIST_KEY);
  const fetcher = useFetcher<{ products: Product[] }>();
  const key = ids.join(",");
  useEffect(() => {
    if (key) fetcher.load(`/wishlist?ids=${key}`);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);
  const items = key ? fetcher.data?.products ?? [] : [];
  return (
    <div className="container-x">
      <Breadcrumb items={[{ label: "Yêu thích" }]} />
      <h1 className="section-title mb-6"><TwoTone text="Sản phẩm yêu thích" /></h1>
      {!key ? (
        <div className="py-16 text-center text-black/50">
          Bạn chưa thả tim sản phẩm nào. <Link to="/products" className="text-brand-600 underline">Khám phá quà ngay</Link>
        </div>
      ) : (
        <ProductGrid items={items} empty={fetcher.state === "idle" ? "Không tìm thấy sản phẩm." : "Đang tải..."} />
      )}
    </div>
  );
}
