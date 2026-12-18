import { Form } from "react-router";
import { Search as SearchIcon } from "lucide-react";
import type { Route } from "./+types/search";
import { listProducts } from "~/lib/models.server";
import { listingQuery } from "~/lib/listing.server";
import { Listing } from "~/components/listing";

export const meta: Route.MetaFunction = ({ data }) => [{ title: data?.q ? `Tìm "${data.q}"` : "Tìm kiếm" }, { name: "robots", content: "noindex" }];

export async function loader({ request }: Route.LoaderArgs) {
  const q = (new URL(request.url).searchParams.get("q") || "").slice(0, 100);
  return { q, result: q ? listProducts(listingQuery(request, { q })) : null };
}

export default function Search({ loaderData: { q, result } }: Route.ComponentProps) {
  return (
    <>
      <div className="container-x pt-4">
        <Form className="relative">
          <input name="q" defaultValue={q} autoFocus placeholder="Bạn muốn tìm quà gì?" className="input !rounded-full !py-3 !pl-11 text-base" />
          <SearchIcon className="absolute left-4 top-1/2 size-5 -translate-y-1/2 text-black/40" />
        </Form>
      </div>
      {result && <Listing title={`Kết quả cho "${q}"`} crumbs={[{ label: "Tìm kiếm" }]} result={result} />}
    </>
  );
}
