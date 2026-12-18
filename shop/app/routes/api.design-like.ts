import { data } from "react-router";
import crypto from "node:crypto";
import type { Route } from "./+types/api.design-like";
import { get, run, tx } from "~/lib/db.server";
import { commit, getSession } from "~/lib/session.server";

export async function action({ request }: Route.ActionArgs) {
  const form = await request.formData();
  const id = Number(form.get("id"));
  if (!get("SELECT 1 FROM designs WHERE id = ? AND public = 1", id)) throw data(null, { status: 404 });
  const session = await getSession(request);
  let voter = session.get("voter") as string | undefined;
  if (!voter) {
    voter = crypto.randomUUID();
    session.set("voter", voter);
  }
  const liked = !!get("SELECT 1 FROM design_likes WHERE design_id = ? AND voter = ?", id, voter);
  tx(() => {
    if (liked) {
      run("DELETE FROM design_likes WHERE design_id = ? AND voter = ?", id, voter);
      run("UPDATE designs SET likes = MAX(0, likes - 1) WHERE id = ?", id);
    } else {
      run("INSERT INTO design_likes (design_id, voter) VALUES (?, ?)", id, voter);
      run("UPDATE designs SET likes = likes + 1 WHERE id = ?", id);
    }
  });
  const likes = get<{ likes: number }>("SELECT likes FROM designs WHERE id = ?", id)!.likes;
  return data({ liked: !liked, likes }, { headers: { "Set-Cookie": await commit(session) } });
}
