import type { Route } from "./+types/occasions";
import { listOccasions } from "~/lib/models.server";
import { TaxonGrid } from "~/components/taxon-grid";

export const meta: Route.MetaFunction = () => [{ title: "Quà tặng theo dịp" }];
export const loader = () => ({ items: listOccasions() });

export default function Occasions({ loaderData }: Route.ComponentProps) {
  return <TaxonGrid title="Quà tặng theo dịp" description="Sinh nhật, kỷ niệm, lễ Tết... chọn dịp để xem những mẫu quà hợp nhất." items={loaderData.items} base="/qua-tang" />;
}
