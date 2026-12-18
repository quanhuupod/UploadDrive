import { data } from "react-router";
import type { Route } from "./+types/api.order-status";
import { getOrderByCode } from "~/lib/models.server";

export async function loader({ params }: Route.LoaderArgs) {
  const o = getOrderByCode(params.code);
  if (!o) throw data({ error: "not found" }, { status: 404 });
  return data({ paid: o.payment_status === "paid", partial: o.payment_status === "partial" }, { headers: { "Cache-Control": "no-store" } });
}
