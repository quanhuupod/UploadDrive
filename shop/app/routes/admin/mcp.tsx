import { Form, useSearchParams } from "react-router";
import { useState } from "react";
import { Bot, Check, Copy, Eye, PencilLine, ShieldAlert, Trash2 } from "lucide-react";
import type { Route } from "./+types/mcp";
import { all, get, run } from "~/lib/db.server";
import { requireAdmin } from "~/lib/session.server";
import { describeTools } from "~/lib/mcp.server";
import { Flash, PageHead } from "~/components/admin-ui";
import { cn, formatDate } from "~/lib/format";

type LogRow = { id: number; tool: string; args: string; ok: number; result: string; ms: number; created_at: string };

export const meta = () => [{ title: "MCP / Codex | Quản trị" }];

export async function loader({ request }: Route.LoaderArgs) {
  await requireAdmin(request);
  const token = (process.env.MCP_TOKEN || "").trim();
  const site = (process.env.SITE_URL || new URL(request.url).origin).replace(/\/$/, "");
  const tool = new URL(request.url).searchParams.get("tool") || "";
  return {
    enabled: token.length >= 24,
    tokenTooShort: token.length > 0 && token.length < 24,
    readOnly: process.env.MCP_READONLY === "1",
    // chỉ 4 ký tự cuối để đối chiếu với token bên Codex, không lộ token
    tokenHint: token.length >= 24 ? `…${token.slice(-4)} (${token.length} ký tự)` : "",
    url: `${site}/mcp`,
    siteUrlSet: !!process.env.SITE_URL,
    tools: describeTools(),
    stats: get<{ total: number; today: number; errors: number; last: string | null }>(
      `SELECT COUNT(*) total, SUM(created_at >= datetime('now', '-1 day')) today, SUM(ok = 0) errors, MAX(created_at) last FROM mcp_log`,
    ),
    logs: all<LogRow>(`SELECT * FROM mcp_log ${tool ? "WHERE tool = ?" : ""} ORDER BY id DESC LIMIT 100`, ...(tool ? [tool] : [])),
  };
}

export async function action({ request }: Route.ActionArgs) {
  await requireAdmin(request);
  const f = await request.formData();
  if (f.get("intent") === "clear") {
    run("DELETE FROM mcp_log");
    return { msg: "Đã xoá nhật ký" };
  }
  return null;
}

function CopyBlock({ text }: { text: string }) {
  const [done, setDone] = useState(false);
  return (
    <div className="relative">
      <pre className="whitespace-pre-wrap break-all rounded-xl bg-ink p-3 pr-12 text-xs leading-relaxed text-white"><code>{text}</code></pre>
      <button
        type="button"
        onClick={() => navigator.clipboard?.writeText(text).then(() => { setDone(true); setTimeout(() => setDone(false), 1500); })}
        className="absolute right-2 top-2 rounded-lg bg-white/10 p-1.5 text-white hover:bg-white/20"
        aria-label="Chép"
      >
        {done ? <Check className="size-4" /> : <Copy className="size-4" />}
      </button>
    </div>
  );
}

export default function AdminMcp({ loaderData: d, actionData }: Route.ComponentProps) {
  const [sp] = useSearchParams();
  const filter = sp.get("tool") || "";
  const [open, setOpen] = useState<number | null>(null);
  const codex = `export MAMQUA_MCP_TOKEN=<token trong MCP_TOKEN>\ncodex mcp add mamqua --url ${d.url} --bearer-token-env-var MAMQUA_MCP_TOKEN\ncodex mcp list`;
  const toml = `[mcp_servers.mamqua]\nurl = "${d.url}"\nbearer_token_env_var = "MAMQUA_MCP_TOKEN"`;
  return (
    <div className="min-w-0">
      <PageHead title="MCP / Codex" />
      <Flash msg={(actionData as any)?.msg} />

      {/* Trạng thái */}
      <div className="grid gap-4 lg:grid-cols-3">
        <div className="card p-4">
          <div className="text-sm text-black/50">Trạng thái</div>
          <div className={cn("mt-1 flex items-center gap-2 text-lg font-bold", d.enabled ? "text-mint-600" : "text-red-600")}>
            <span className={cn("size-2.5 rounded-full", d.enabled ? "bg-mint-600" : "bg-red-500")} />
            {d.enabled ? (d.readOnly ? "Đang bật · chỉ đọc" : "Đang bật") : "Đang tắt"}
          </div>
          {!d.enabled && (
            <p className="mt-2 text-xs text-black/60">
              {d.tokenTooShort ? "MCP_TOKEN quá ngắn (cần ≥ 24 ký tự). " : "Chưa đặt MCP_TOKEN. "}
              Tạo bằng <code className="rounded bg-black/5 px-1">openssl rand -hex 24</code>, đặt vào biến môi trường <code className="rounded bg-black/5 px-1">MCP_TOKEN</code> rồi khởi động lại web.
            </p>
          )}
          {d.enabled && <p className="mt-2 text-xs text-black/60">Token: <code className="rounded bg-black/5 px-1">{d.tokenHint}</code></p>}
          {d.enabled && !d.readOnly && <p className="mt-2 text-xs text-black/60">Codex xem và sửa được. Đặt <code className="rounded bg-black/5 px-1">MCP_READONLY=1</code> nếu chỉ muốn cho xem.</p>}
        </div>
        <div className="card p-4">
          <div className="text-sm text-black/50">Lượt gọi</div>
          <div className="mt-1 text-lg font-bold">{d.stats?.total ?? 0} <span className="text-sm font-normal text-black/50">· 24h qua: {d.stats?.today ?? 0}</span></div>
          <p className="mt-2 text-xs text-black/60">
            Lỗi: {d.stats?.errors ?? 0} · Gần nhất: {d.stats?.last ? formatDate(d.stats.last) : "chưa có"}
          </p>
        </div>
        <div className="card p-4">
          <div className="text-sm text-black/50">Địa chỉ kết nối</div>
          <div className="mt-1 break-all font-mono text-sm font-semibold">{d.url}</div>
          {!d.siteUrlSet && <p className="mt-2 text-xs text-amber-700">Chưa đặt SITE_URL, đang dùng tên miền của trang hiện tại.</p>}
        </div>
      </div>

      {/* Kết nối */}
      <div className="card mt-4 grid grid-cols-[minmax(0,1fr)] gap-3 p-4">
        <div className="flex items-center gap-2 font-semibold"><Bot className="size-5 text-brand-500" /> Kết nối Codex</div>
        <p className="text-sm text-black/60">Chạy trong terminal trên máy có Codex. Token là giá trị <code className="rounded bg-black/5 px-1">MCP_TOKEN</code> đặt cho web (trang này không hiện token để tránh lộ).</p>
        <CopyBlock text={codex} />
        <details className="text-sm">
          <summary className="cursor-pointer text-black/60">Bị lỗi 401 “Thiếu / Sai token”?</summary>
          <div className="mt-2 grid gap-2 text-xs text-black/70">
            <p>So 4 ký tự cuối: trong terminal mở Codex chạy lệnh dưới, kết quả phải trùng <code className="rounded bg-black/5 px-1">{d.tokenHint || "…"}</code>. Trống = Codex không thấy biến (mở Codex từ terminal khác, hoặc từ app / IDE không đọc ~/.zshrc).</p>
            <CopyBlock text={`echo "…\${MAMQUA_MCP_TOKEN: -4} (\${#MAMQUA_MCP_TOKEN} ký tự)"`} />
            <p>Không muốn dùng biến môi trường: ghi thẳng token vào ~/.codex/config.toml (file chỉ nằm trên máy bạn, đừng chia sẻ):</p>
            <CopyBlock text={`[mcp_servers.mamqua]\nurl = "${d.url}"\nhttp_headers = { Authorization = "Bearer <token trong MCP_TOKEN>" }`} />
          </div>
        </details>
        <details className="text-sm">
          <summary className="cursor-pointer text-black/60">Hoặc sửa tay file ~/.codex/config.toml</summary>
          <div className="mt-2"><CopyBlock text={toml} /></div>
        </details>
        <p className="flex gap-2 rounded-xl bg-amber-50 p-2.5 text-xs text-amber-800">
          <ShieldAlert className="size-4 shrink-0" /> Token có quyền như admin. Không gửi qua chat, không đưa vào code. Lộ thì đổi MCP_TOKEN và khởi động lại web.
        </p>
      </div>

      {/* Công cụ */}
      <div className="card mt-4 p-4">
        <div className="mb-3 font-semibold">Công cụ Codex được dùng ({d.readOnly ? d.tools.filter((t) => !t.write).length : d.tools.length})</div>
        <div className="grid gap-2 sm:grid-cols-2">
          {d.tools.map((t) => {
            const off = d.readOnly && t.write;
            return (
              <div key={t.name} className={cn("rounded-xl bg-black/[.03] p-3", off && "opacity-40")}>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-semibold">{t.title}</span>
                  <code className="text-xs text-black/50">{t.name}</code>
                  <span className={cn("ml-auto flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px]", t.destructive ? "bg-red-50 text-red-700" : t.write ? "bg-amber-50 text-amber-700" : "bg-mint-100 text-mint-600")}>
                    {t.write ? <PencilLine className="size-3" /> : <Eye className="size-3" />}
                    {t.destructive ? "Sửa / xoá" : t.write ? "Sửa" : "Chỉ xem"}{off && " · đang tắt"}
                  </span>
                </div>
                <p className="mt-1 text-xs text-black/60">{t.description}</p>
              </div>
            );
          })}
        </div>
      </div>

      {/* Nhật ký */}
      <div className="card mt-4 p-4">
        <div className="mb-3 flex flex-wrap items-center gap-2">
          <span className="font-semibold">Nhật ký Codex gọi</span>
          <Form method="get" className="ml-auto flex items-center gap-2">
            <select name="tool" defaultValue={filter} onChange={(e) => e.currentTarget.form?.requestSubmit()} className="input !w-auto !py-1.5 text-sm">
              <option value="">Tất cả công cụ</option>
              {d.tools.map((t) => <option key={t.name} value={t.name}>{t.title}</option>)}
            </select>
          </Form>
          {d.logs.length > 0 && (
            <Form method="post" onSubmit={(e) => { if (!confirm("Xoá toàn bộ nhật ký MCP?")) e.preventDefault(); }}>
              <button name="intent" value="clear" className="btn-ghost !py-1.5 text-sm text-red-600 ring-1 ring-black/10"><Trash2 className="size-4" /> Xoá nhật ký</button>
            </Form>
          )}
        </div>
        {d.logs.length ? (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="text-left text-xs text-black/50">
                <tr><th className="py-2 pr-3">Thời gian</th><th className="pr-3">Công cụ</th><th className="pr-3">Tham số</th><th className="pr-3">Kết quả</th><th className="text-right">ms</th></tr>
              </thead>
              <tbody>
                {d.logs.map((l) => {
                  const t = d.tools.find((x) => x.name === l.tool);
                  return (
                    <tr key={l.id} className="border-t border-black/5 align-top">
                      <td className="whitespace-nowrap py-2 pr-3 text-black/60">{formatDate(l.created_at)} {l.created_at.slice(11, 16)}</td>
                      <td className="whitespace-nowrap pr-3">
                        <span className={cn("mr-1.5 inline-block size-2 rounded-full", t?.write ? "bg-amber-500" : "bg-mint-600")} />
                        {t?.title || l.tool}
                      </td>
                      <td className="max-w-md pr-3">
                        <button type="button" onClick={() => setOpen(open === l.id ? null : l.id)} className={cn("text-left font-mono text-xs text-black/60", open === l.id ? "whitespace-pre-wrap break-all" : "line-clamp-1 break-all")}>
                          {l.args === "{}" ? "—" : l.args}
                        </button>
                      </td>
                      <td className="pr-3">{l.ok ? <span className="text-mint-600">OK</span> : <span className="text-red-600">{l.result || "Lỗi"}</span>}</td>
                      <td className="text-right text-black/40">{l.ms}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="text-sm text-black/40">Chưa có lượt gọi nào{filter ? " cho công cụ này" : ""}. Kết nối Codex rồi thử hỏi "Tổng quan shop hôm nay thế nào?".</p>
        )}
      </div>
    </div>
  );
}
