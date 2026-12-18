import { data } from "react-router";
import type { Route } from "./+types/api.wards";
import { wardsOf } from "~/lib/wards.server";

export function loader({ request }: Route.LoaderArgs) {
  const p = new URL(request.url).searchParams.get("p") || "";
  return data({ wards: wardsOf(p) }, { headers: { "Cache-Control": "public, max-age=86400" } });
}
