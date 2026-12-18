import { redirect } from "react-router";
import type { Route } from "./+types/logout";
import { commit, getSession } from "~/lib/session.server";

export async function action({ request }: Route.ActionArgs) {
  const session = await getSession(request);
  session.unset("customerId");
  throw redirect("/", { headers: { "Set-Cookie": await commit(session) } });
}
export const loader = () => redirect("/account");
