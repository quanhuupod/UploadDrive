import crypto from "node:crypto";
import { WebStandardStreamableHTTPServerTransport } from "@modelcontextprotocol/sdk/server/webStandardStreamableHttp.js";
import type { Route } from "./+types/mcp";
import { createShopMcp } from "~/lib/mcp.server";

/**
 * MCP qua HTTP (Streamable HTTP, không giữ phiên) cho Codex và các agent khác.
 * Bật bằng biến môi trường MCP_TOKEN (chuỗi ngẫu nhiên ≥ 24 ký tự); gửi kèm header Authorization: Bearer <MCP_TOKEN>.
 * MCP_READONLY=1 → chỉ cho các công cụ đọc.
 */
function authorized(request: Request) {
  const token = process.env.MCP_TOKEN || "";
  if (token.length < 24) return "disabled" as const;
  const got = (request.headers.get("authorization") || "").replace(/^Bearer\s+/i, "");
  const a = crypto.createHash("sha256").update(got).digest();
  const b = crypto.createHash("sha256").update(token).digest();
  return crypto.timingSafeEqual(a, b) ? ("ok" as const) : ("denied" as const);
}

async function handle(request: Request) {
  const auth = authorized(request);
  if (auth === "disabled") return Response.json({ error: "MCP chưa bật: đặt MCP_TOKEN (≥ 24 ký tự) rồi khởi động lại web" }, { status: 503 });
  if (auth === "denied") {
    return Response.json({ error: "Sai hoặc thiếu token" }, { status: 401, headers: { "WWW-Authenticate": 'Bearer realm="mcp"' } });
  }
  const siteUrl = (process.env.SITE_URL || new URL(request.url).origin).replace(/\/$/, "");
  const server = createShopMcp({ readOnly: process.env.MCP_READONLY === "1", siteUrl });
  const transport = new WebStandardStreamableHTTPServerTransport({ sessionIdGenerator: undefined, enableJsonResponse: true });
  await server.connect(transport);
  try {
    return await transport.handleRequest(request);
  } finally {
    // stateless: mỗi request một server, đóng ngay khi trả lời xong
    void transport.close();
    void server.close();
  }
}

export const loader = ({ request }: Route.LoaderArgs) => handle(request);
export const action = ({ request }: Route.ActionArgs) => handle(request);
