import { data } from "react-router";
import type { Route } from "./+types/api.sepay-webhook";
import { applyTransaction, checkAuth, sepayKey } from "~/lib/sepay.server";

/**
 * Webhook SePay (cấu hình ở Admin → Thanh toán SePay):
 *   URL: https://<domain>/api/sepay-webhook · Kiểu chứng thực: API Key → header "Authorization: Apikey <key>"
 * SePay gửi JSON gồm id, transferType ("in"/"out"), transferAmount, content, code...
 */
export async function action({ request }: Route.ActionArgs) {
  const { key } = sepayKey();
  if (!key) return data({ success: false, message: "webhook disabled" }, { status: 503 });
  if (!checkAuth(request.headers.get("authorization") || "", key)) return data({ success: false }, { status: 401 });
  const body = (await request.json().catch(() => null)) as any;
  if (!body?.id) return data({ success: false }, { status: 400 });
  const r = applyTransaction(body);
  return { success: true, ...r };
}

export const loader = () => data({ ok: true, hint: "POST only" });
