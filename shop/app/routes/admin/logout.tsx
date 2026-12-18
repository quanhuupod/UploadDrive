import { redirect } from "react-router";
import type { Route } from "./+types/logout";
import { commit, getSession } from "~/lib/session.server";

export async function action({ request }: Route.ActionArgs) {
  const session = await getSession(request);
  session.unset("admin");
  throw redirect("/admin/login", { headers: { "Set-Cookie": await commit(session) } });
}
export const loader = () => redirect("/admin");
