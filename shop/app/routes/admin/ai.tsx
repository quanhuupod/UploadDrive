import { Form, Link, useNavigation } from "react-router";
import { useEffect, useRef, useState } from "react";
import { KeyRound, Loader2, PlugZap, ShieldAlert, Sparkles, Wand2 } from "lucide-react";
import type { Route } from "./+types/ai";
import { all, get, run } from "~/lib/db.server";
import { requireAdmin } from "~/lib/session.server";
import { getBrand } from "~/lib/models.server";
import { AI_SETTINGS_KEY, aiConfig, aiSettings, DEFAULT_PROMPT, lastAiError, testConnection, testDraw, type AiSettings } from "~/lib/ai.server";
import { ErrorMsg, Flash, PageHead } from "~/components/admin-ui";
import { cn, formatDate } from "~/lib/format";

export const meta = () => [{ title: "AI vẽ ảnh | Quản trị" }];

const PROVIDERS = [
  { v: "off", label: "Tắt AI", hint: "Ô ảnh “AI vẽ lại” chạy như ô ảnh thường." },
  { v: "openai", label: "OpenAI (gpt-image-1)", hint: "Key tạo ở platform.openai.com → API keys." },
  { v: "gemini", label: "Google Gemini (ảnh)", hint: "Key tạo ở aistudio.google.com → Get API key." },
  { v: "custom", label: "Backend riêng", hint: "POST { prompt, image_base64, mime_type } → { image_base64 } hoặc { image_url }." },
  { v: "mock", label: "Chế độ thử (không gọi AI)", hint: "Không tốn tiền: ảnh chỉ được làm mờ màu, để thử luồng đặt hàng." },
] as const;

export async function loader({ request }: Route.LoaderArgs) {
  await requireAdmin(request);
  const s = aiSettings();
  const c = aiConfig();
  const env = process.env;
  const today = new Date(Date.now() + 7 * 3600_000).toISOString().slice(0, 10);
  return {
    s: { ...s, apiKey: "" }, // không gửi key xuống trình duyệt
    keyHint: c.key ? `…${c.key.slice(-4)}` : "",
    keySource: c.keySource,
    enabled: c.enabled,
    provider: c.provider,
    model: c.model,
    limit: c.limit,
    watermark: c.watermark ?? getBrand().name,
    envProvider: String(env.AI_PROVIDER || ""),
    defaultPrompt: env.AI_DEFAULT_PROMPT || DEFAULT_PROMPT,
    lastError: lastAiError(),
    stats: get<{ total: number; today: number; cached: number }>(
      "SELECT COUNT(*) total, SUM(day = ?) today, SUM(cached) cached FROM ai_jobs", today,
    ),
    jobs: all<{ token: string; product_id: number; name: string | null; style: string; created_at: string; customer_id: number | null }>(
      `SELECT j.token, j.product_id, p.name, j.style, j.created_at, j.customer_id FROM ai_jobs j
       LEFT JOIN products p ON p.id = j.product_id ORDER BY j.created_at DESC LIMIT 24`,
    ),
  };
}

export async function action({ request }: Route.ActionArgs) {
  await requireAdmin(request);
  const f = await request.formData();
  const str = (k: string, max = 300) => String(f.get(k) ?? "").trim().slice(0, max);
  if (f.get("intent") === "draw") {
    const r = await testDraw(f.get("sample") as File | null);
    return r.ok ? { msg: `Vẽ thử thành công sau ${Math.round(r.ms / 1000)} giây.`, preview: r.preview } : { error: `Vẽ thử lỗi: ${r.msg}` };
  }
  if (f.get("intent") === "test") {
    const r = await testConnection();
    return r.ok ? { msg: r.msg } : { error: r.msg };
  }
  const old = aiSettings();
  const provider = str("provider") as AiSettings["provider"];
  if (!["", "off", "openai", "gemini", "custom", "mock"].includes(provider)) return { error: "Nhà cung cấp không hợp lệ" };
  const endpoint = str("endpoint", 500);
  if (endpoint && !/^https?:\/\//.test(endpoint)) return { error: "Địa chỉ backend phải bắt đầu bằng http:// hoặc https://" };
  const newKey = str("apiKey", 400);
  if (/\s/.test(newKey)) return { error: "API key không được có dấu cách" };
  const limitRaw = str("limit", 6);
  const limit = limitRaw === "" ? null : Math.max(0, Math.min(1000, Math.round(Number(limitRaw))));
  if (limit !== null && !Number.isFinite(limit)) return { error: "Số lượt không hợp lệ" };
  const next: AiSettings = {
    provider,
    apiKey: f.get("clearKey") ? "" : newKey || old.apiKey,
    model: str("model", 80).replace(/[^\w.\-:/]/g, ""),
    endpoint,
    limit,
    watermark: str("watermark", 40),
    watermarkOff: !!f.get("watermarkOff"),
    prompt: str("prompt", 1500),
  };
  run(
    "INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
    AI_SETTINGS_KEY, JSON.stringify(next),
  );
  return { msg: "Đã lưu cấu hình AI" };
}

export default function AdminAi({ loaderData: d, actionData }: Route.ComponentProps) {
  const nav = useNavigation();
  const busy = nav.state !== "idle" ? String(nav.formData?.get("intent") || "save") : "";
  const [provider, setProvider] = useState<string>(d.s.provider || (d.envProvider ? "" : "off"));
  const [wmOff, setWmOff] = useState(d.s.watermarkOff);
  const eff = provider === "" ? d.envProvider : provider;
  const hint = PROVIDERS.find((p) => p.v === eff)?.hint;
  const needKey = eff === "openai" || eff === "gemini";
  const a = actionData as { msg?: string; error?: string; preview?: string } | undefined;
  const keyRef = useRef<HTMLInputElement>(null);
  // lưu xong thì xoá key khỏi ô nhập, chỉ còn 4 ký tự cuối
  useEffect(() => { if (a?.msg && keyRef.current) keyRef.current.value = ""; }, [a]);
  return (
    <div className="min-w-0">
      <PageHead title="AI vẽ ảnh" />
      <Flash msg={a?.msg} />
      <ErrorMsg msg={a?.error} />

      <div className="grid gap-4 lg:grid-cols-3">
        <div className="card p-4">
          <div className="text-sm text-black/50">Trạng thái</div>
          <div className={cn("mt-1 flex items-center gap-2 text-lg font-bold", d.enabled ? "text-mint-600" : "text-red-600")}>
            <span className={cn("size-2.5 rounded-full", d.enabled ? "bg-mint-600" : "bg-red-500")} />
            {d.enabled ? (d.provider === "mock" ? "Đang bật · chế độ thử" : `Đang bật · ${d.provider}`) : "Đang tắt"}
          </div>
          <p className="mt-2 text-xs text-black/60">
            {d.enabled ? `Model ${d.provider === "mock" ? "—" : d.model} · ${d.limit ? `${d.limit} lượt / khách / ngày` : "không giới hạn lượt"}` : "Khách vẫn đặt được hàng, ô “AI vẽ lại” chạy như ô ảnh thường."}
          </p>
        </div>
        <div className="card p-4">
          <div className="text-sm text-black/50">Ảnh đã vẽ</div>
          <div className="mt-1 text-lg font-bold">{d.stats?.total ?? 0} <span className="text-sm font-normal text-black/50">· hôm nay: {d.stats?.today ?? 0}</span></div>
          <p className="mt-2 text-xs text-black/60">Vẽ lại cùng ảnh và kiểu vẽ thì dùng lại ảnh cũ, không tính lượt, không tốn tiền.</p>
        </div>
        <div className="card p-4">
          <div className="text-sm text-black/50">API key</div>
          <div className="mt-1 flex items-center gap-2 text-lg font-bold">
            <KeyRound className="size-4 text-brand-500" />
            {d.keyHint ? <code className="text-base">{d.keyHint}</code> : <span className="text-black/40">Chưa có</span>}
          </div>
          <p className="mt-2 text-xs text-black/60">
            {d.keySource === "admin" ? "Nhập trong trang này." : d.keySource === "env" ? "Lấy từ file .env của server." : "Nhập key bên dưới."} Trang này chỉ hiện 4 ký tự cuối.
          </p>
        </div>
      </div>

      <Form method="post" className="card mt-4 grid grid-cols-[minmax(0,1fr)] gap-5 p-4 md:p-6" autoComplete="off">
        <div className="flex items-center gap-2 font-semibold"><Sparkles className="size-5 text-brand-500" /> Cấu hình</div>

        <div className="grid gap-2">
          <span className="label">Nhà cung cấp</span>
          <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
            {d.envProvider && (
              <Choice name="provider" value="" checked={provider === ""} onChange={setProvider} label={`Theo .env (${d.envProvider})`} />
            )}
            {PROVIDERS.map((p) => (
              <Choice key={p.v} name="provider" value={p.v} checked={provider === p.v} onChange={setProvider} label={p.label} />
            ))}
          </div>
          {hint && <p className="text-xs text-black/50">{hint}</p>}
        </div>

        {eff !== "off" && eff !== "mock" && eff !== "" && (
          <div className="grid gap-4 md:grid-cols-2">
            <label className="grid gap-1">
              <span className="label">API key {!needKey && <span className="font-normal text-black/50">(không bắt buộc)</span>}</span>
              <input
                ref={keyRef} name="apiKey" type="password" className="input font-mono" autoComplete="new-password" spellCheck={false}
                placeholder={d.keyHint ? `Đã lưu ${d.keyHint} — để trống để giữ nguyên` : needKey ? "Dán API key vào đây" : "Bearer token cho backend"}
              />
              {d.keySource === "admin" && (
                <label className="flex items-center gap-2 text-xs text-black/60"><input type="checkbox" name="clearKey" /> Xoá key đã lưu</label>
              )}
            </label>
            {eff === "custom" ? (
              <label className="grid gap-1">
                <span className="label">Địa chỉ backend</span>
                <input name="endpoint" defaultValue={d.s.endpoint} className="input" placeholder="https://…/ai-photo" />
              </label>
            ) : (
              <label className="grid gap-1">
                <span className="label">Model</span>
                <input name="model" defaultValue={d.s.model} className="input font-mono" placeholder={defaultModelHint(eff)} />
                <span className="text-xs text-black/50">Để trống dùng {defaultModelHint(eff)}.</span>
              </label>
            )}
          </div>
        )}
        {/* giữ giá trị không hiện trên form */}
        {(eff === "off" || eff === "mock" || eff === "") && <><input type="hidden" name="model" value={d.s.model} /><input type="hidden" name="endpoint" value={d.s.endpoint} /></>}
        {eff === "custom" && <input type="hidden" name="model" value={d.s.model} />}
        {eff !== "custom" && eff !== "off" && eff !== "mock" && eff !== "" && <input type="hidden" name="endpoint" value={d.s.endpoint} />}

        <div className="grid gap-4 md:grid-cols-2">
          <label className="grid gap-1">
            <span className="label">Lượt vẽ thử mỗi khách / ngày</span>
            <input name="limit" type="number" min={0} max={1000} defaultValue={d.s.limit ?? ""} placeholder={String(d.limit)} className="input" />
            <span className="text-xs text-black/50">Tính theo IP và tài khoản. 0 = không giới hạn (cẩn thận tốn tiền).</span>
          </label>
          <div className="grid content-start gap-1">
            <span className="label">Chữ in mờ trên ảnh xem thử</span>
            <input name="watermark" defaultValue={d.s.watermark} disabled={wmOff} placeholder={d.watermark || getBrandHint()} className="input disabled:opacity-50" />
            <label className="flex items-center gap-2 text-xs text-black/60">
              <input type="checkbox" name="watermarkOff" checked={wmOff} onChange={(e) => setWmOff(e.target.checked)} /> Không in mờ (khách có thể lấy ảnh AI mà không mua)
            </label>
          </div>
        </div>

        <label className="grid gap-1">
          <span className="label">Prompt mặc định</span>
          <textarea name="prompt" rows={4} defaultValue={d.s.prompt} placeholder={d.defaultPrompt} className="input font-mono text-xs" />
          <span className="text-xs text-black/50">Dùng khi sản phẩm chưa đặt kiểu vẽ riêng (đặt trong trang sửa sản phẩm → Cá nhân hoá & AI). Để trống dùng prompt có sẵn.</span>
        </label>

        <p className="flex gap-2 rounded-xl bg-amber-50 p-2.5 text-xs text-amber-800">
          <ShieldAlert className="size-4 shrink-0" /> Key lưu trong cơ sở dữ liệu của shop, chỉ server dùng để gọi AI, không gửi xuống trình duyệt. Không chia sẻ key qua chat. Nên đặt giới hạn chi tiêu ở trang của nhà cung cấp.
        </p>

        <div className="flex flex-wrap gap-2">
          <button className="btn-primary" name="intent" value="save" disabled={!!busy}>
            {busy === "save" && <Loader2 className="size-4 animate-spin" />} Lưu cấu hình
          </button>
          <button className="btn-ghost ring-1 ring-black/10" name="intent" value="test" formNoValidate disabled={!!busy || !d.enabled} title={d.enabled ? "" : "Lưu cấu hình trước"}>
            {busy === "test" ? <Loader2 className="size-4 animate-spin" /> : <PlugZap className="size-4" />} Kiểm tra kết nối
          </button>
          <span className="self-center text-xs text-black/50">Kiểm tra key, không vẽ ảnh nên không tốn tiền. Lưu trước rồi mới kiểm tra.</span>
        </div>
      </Form>

      <Form method="post" encType="multipart/form-data" className="card mt-4 grid grid-cols-[minmax(0,1fr)] gap-3 p-4 md:p-6">
        <div className="flex items-center gap-2 font-semibold"><Wand2 className="size-5 text-brand-500" /> Vẽ thử</div>
        <p className="text-sm text-black/60">
          Gọi AI thật với ảnh của bạn (hoặc ảnh mẫu có sẵn) và prompt mặc định, hiện đúng lỗi nhà cung cấp trả về nếu có. Tốn 1 lượt gọi AI, không tính vào lượt của khách.
        </p>
        {d.lastError && (
          <div className="rounded-xl bg-red-50 p-3 text-sm text-red-700">
            <div className="font-semibold">Lỗi gần nhất khi vẽ ({formatDate(d.lastError.at)})</div>
            <div className="mt-1 break-words font-mono text-xs">{d.lastError.msg}</div>
            <div className="mt-1 text-xs text-red-700/80">{errorHint(d.lastError.msg)}</div>
          </div>
        )}
        <div className="flex flex-wrap items-center gap-2">
          <input type="file" name="sample" accept="image/jpeg,image/png,image/webp" className="text-sm" />
          <button className="btn-primary" name="intent" value="draw" disabled={!!busy || !d.enabled}>
            {busy === "draw" ? <Loader2 className="size-4 animate-spin" /> : <Wand2 className="size-4" />} {busy === "draw" ? "Đang vẽ… (30–90 giây)" : "Vẽ thử"}
          </button>
          {!d.enabled && <span className="text-xs text-amber-700">Lưu cấu hình (bật AI) trước.</span>}
        </div>
        {a?.preview && <img src={a.preview} alt="Ảnh vẽ thử" className="max-w-xs rounded-xl ring-1 ring-line" />}
      </Form>

      <div className="card mt-4 p-4">
        <div className="mb-3 font-semibold">Ảnh AI vẽ gần đây</div>
        {d.jobs.length ? (
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-6">
            {d.jobs.map((j) => (
              <div key={j.token} className="min-w-0 text-xs">
                <a href={`/admin/ai-art/${j.token}`} target="_blank" rel="noreferrer" title="Mở ảnh gốc (không in mờ)">
                  <img src={`/uploads/ai-preview/${j.token}.jpg`} alt="" loading="lazy" className="aspect-square w-full rounded-xl object-cover ring-1 ring-line" />
                </a>
                <Link to={`/admin/products/${j.product_id}`} className="mt-1 block truncate font-semibold">{j.name || `Sản phẩm #${j.product_id}`}</Link>
                <div className="truncate text-black/50">{j.style} · {formatDate(j.created_at)}{j.customer_id ? " · có tài khoản" : ""}</div>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-sm text-black/50">Chưa có ảnh nào.</p>
        )}
      </div>
    </div>
  );
}

/** Gợi ý cách sửa cho các lỗi hay gặp. */
function errorHint(m: string) {
  const s = m.toLowerCase();
  if (/verif/.test(s)) return "OpenAI yêu cầu xác minh tổ chức (Verify Organization) mới dùng được gpt-image-1: vào platform.openai.com → Settings → Organization → Verify, đợi vài phút rồi thử lại.";
  if (/quota|resource_exhausted|429|rate limit|billing|insufficient/.test(s)) return "Hết hạn mức / chưa nạp tiền. Gemini: model vẽ ảnh không có gói miễn phí, cần bật thanh toán (Billing) trong Google AI Studio. OpenAI: nạp tiền ở Billing.";
  if (/api key|apikey|unauthor|401|403|permission|invalid.*key/.test(s)) return "Key sai, hết hạn hoặc không có quyền với model này. Tạo key mới và dán lại.";
  if (/not found|404|model/.test(s)) return "Tên model sai hoặc tài khoản chưa có quyền dùng model này. Để trống ô Model để dùng mặc định.";
  if (/fetch failed|enotfound|econn|timeout|abort/.test(s)) return "Server không kết nối được tới nhà cung cấp AI (mạng, tường lửa, proxy) hoặc quá thời gian chờ.";
  if (/safety|block|policy/.test(s)) return "AI từ chối ảnh/prompt vì chính sách an toàn. Thử ảnh khác hoặc sửa prompt.";
  return "Xem thêm dòng [AI vẽ ảnh] trong cửa sổ terminal đang chạy web.";
}

const defaultModelHint = (p: string) => (p === "gemini" ? "gemini-2.5-flash-image" : "gpt-image-1");
const getBrandHint = () => "Tên shop";

function Choice({ name, value, checked, onChange, label }: { name: string; value: string; checked: boolean; onChange: (v: string) => void; label: string }) {
  return (
    <label className={cn("flex cursor-pointer items-center gap-2 rounded-xl px-3 py-2.5 text-sm ring-1", checked ? "bg-brand-50 font-semibold text-brand-700 ring-brand-300" : "ring-line hover:bg-black/[.02]")}>
      <input type="radio" name={name} value={value} checked={checked} onChange={() => onChange(value)} className="accent-brand-500" />
      {label}
    </label>
  );
}
