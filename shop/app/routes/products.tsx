import type { Route } from "./+types/products";
import { listCategories, listProducts } from "~/lib/models.server";
import { listingQuery } from "~/lib/listing.server";
import { Listing } from "~/components/listing";

export const meta: Route.MetaFunction = () => [{ title: "Tất cả sản phẩm" }];

export async function loader({ request }: Route.LoaderArgs) {
  return { result: listProducts(listingQuery(request)), categories: listCategories() };
}

export default function Products({ loaderData }: Route.ComponentProps) {
  return (
    <Listing
      title="Tất cả quà tặng"
      description="Hàng trăm mẫu quà in tên, khắc chữ, in ảnh — chọn mẫu rồi điền thông tin cá nhân hoá ngay trên trang sản phẩm."
      crumbs={[{ label: "Sản phẩm" }]}
      result={loaderData.result}
      chips={loaderData.categories.map((c) => ({ to: `/c/${c.slug}`, label: c.name }))}
    />
  );
}
