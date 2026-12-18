import { data } from "react-router";
import type { Route } from "./+types/occasion";
import { getOccasion, listOccasions, listProducts } from "~/lib/models.server";
import { listingQuery } from "~/lib/listing.server";
import { Listing } from "~/components/listing";

export const meta: Route.MetaFunction = ({ data }) =>
  data ? [{ title: `Quà tặng ${data.occasion.name}` }, { name: "description", content: data.occasion.description }] : [];

export async function loader({ request, params }: Route.LoaderArgs) {
  const occasion = getOccasion(params.slug);
  if (!occasion) throw data(null, { status: 404 });
  return { occasion, occasions: listOccasions(), result: listProducts(listingQuery(request, { occasion: occasion.slug })) };
}

export default function Occasion({ loaderData: d }: Route.ComponentProps) {
  return (
    <Listing
      title={`Quà tặng ${d.occasion.name}`}
      description={d.occasion.description}
      image={d.occasion.image}
      crumbs={[{ label: "Quà theo dịp", to: "/qua-tang" }, { label: d.occasion.name }]}
      result={d.result}
      chips={d.occasions.map((o) => ({ to: `/qua-tang/${o.slug}`, label: o.name, active: o.id === d.occasion.id }))}
    />
  );
}
