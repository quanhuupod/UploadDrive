import { data } from "react-router";
import type { Route } from "./+types/category";
import { getCategory, listCategories, listProducts } from "~/lib/models.server";
import { listingQuery } from "~/lib/listing.server";
import { Listing } from "~/components/listing";

export const meta: Route.MetaFunction = ({ data }) =>
  data ? [{ title: data.category.name }, { name: "description", content: data.category.description }] : [];

export async function loader({ request, params }: Route.LoaderArgs) {
  const category = getCategory(params.slug);
  if (!category) throw data(null, { status: 404 });
  return { category, categories: listCategories(), result: listProducts(listingQuery(request, { categoryId: category.id })) };
}

export default function Category({ loaderData: d }: Route.ComponentProps) {
  return (
    <Listing
      title={d.category.name}
      description={d.category.description}
      crumbs={[{ label: "Sản phẩm", to: "/products" }, { label: d.category.name }]}
      result={d.result}
      chips={d.categories.map((c) => ({ to: `/c/${c.slug}`, label: c.name, active: c.id === d.category.id }))}
    />
  );
}
