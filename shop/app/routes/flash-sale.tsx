import { Zap } from "lucide-react";
import type { Route } from "./+types/flash-sale";
import { currentFlashSale } from "~/lib/models.server";
import { Countdown } from "~/components/countdown";
import { ProductGrid } from "~/components/product-card";
import { Breadcrumb } from "~/components/breadcrumb";
import { formatDate } from "~/lib/format";

export const meta: Route.MetaFunction = () => [{ title: "Flash sale" }];
export const loader = () => currentFlashSale();

export default function FlashSale({ loaderData: d }: Route.ComponentProps) {
  return (
    <div className="container-x">
      <Breadcrumb items={[{ label: "Flash sale" }]} />
      <div className="mb-6 flex flex-wrap items-center gap-3 rounded-3xl bg-gradient-to-r from-brand-500 to-brand-700 p-6 text-white">
        <h1 className="flex items-center gap-2 font-display text-3xl font-extrabold"><Zap className="fill-yellow-300 text-yellow-300" /> Flash sale</h1>
        {d.endsAt ? (
          <><span className="opacity-80">Kết thúc sau</span><Countdown to={d.endsAt} /></>
        ) : d.nextStartsAt ? (
          <span>Đợt tiếp theo bắt đầu {formatDate(d.nextStartsAt)} — <Countdown to={d.nextStartsAt} /></span>
        ) : (
          <span className="opacity-80">Hiện chưa có đợt sale nào, quay lại sau nhé!</span>
        )}
      </div>
      <ProductGrid items={d.products} empty="Chưa có sản phẩm flash sale." />
    </div>
  );
}
