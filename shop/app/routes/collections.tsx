import type { Route } from "./+types/collections";
import { listCollections } from "~/lib/models.server";
import { TaxonGrid } from "~/components/taxon-grid";

export const meta: Route.MetaFunction = () => [{ title: "Bộ sưu tập" }];
export const loader = () => ({ items: listCollections() });

export default function Collections({ loaderData }: Route.ComponentProps) {
  return <TaxonGrid title="Bộ sưu tập" description="Những bộ quà được tuyển chọn theo phong cách và người nhận." items={loaderData.items} base="/collections" />;
}
