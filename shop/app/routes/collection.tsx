import { data } from "react-router";
import type { Route } from "./+types/collection";
import { getCollection, listProducts } from "~/lib/models.server";
import { listingQuery } from "~/lib/listing.server";
import { Listing } from "~/components/listing";

export const meta: Route.MetaFunction = ({ data }) =>
  data ? [{ title: data.collection.name }, { name: "description", content: data.collection.description }] : [];

export async function loader({ request, params }: Route.LoaderArgs) {
  const collection = getCollection(params.slug);
  if (!collection) throw data(null, { status: 404 });
  return { collection, result: listProducts(listingQuery(request, { collectionId: collection.id, sort: "manual" })) };
}

export default function Collection({ loaderData: d }: Route.ComponentProps) {
  return (
    <Listing
      title={d.collection.name}
      description={d.collection.description}
      image={d.collection.image}
      crumbs={[{ label: "Bộ sưu tập", to: "/collections" }, { label: d.collection.name }]}
      result={d.result}
    />
  );
}
