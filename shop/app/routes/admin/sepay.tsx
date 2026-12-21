import { Form, Link, useNavigation } from "react-router";
import { useState } from "react";
import { Check, Copy, Eye, EyeOff, Landmark, Loader2, RefreshCw, ShieldAlert, TestTube2 } from "lucide-react";
import type { Route } from "./+types/sepay";
import { all, get } from "~/lib/db.server";
import { requireAdmin } from "~/lib/session.server";
import { getBrand } from "~/lib/models.server";
import { applyTransaction, newSepayKey, sepayKey, setSepayKey, testEventId } from "~/lib/sepay.server";
import { resultLabel, type SepayResult } from "~/lib/shared";
import { ErrorMsg, Flash, PageHead } from "~/components/admin-ui";
import { cn, formatDate, vnd } from "~/lib/format";

export const meta = () => [{ title: "Thanh toán SePay | Quản trị" }];

type Ev = { id: string; created_at: string; order_code: string; amount: number; result: SepayResult | ""; payload: string };

export async function loader({ request }: Route.LoaderArgs) {
  await requireAdmin(request);
  const { key, source } = sepayKey();
  const site = (process.env.SITE_URL || new URL(request.url).origin).replace(/\/$/, "");
  const { bank } = getBrand();
  const events = all<Ev>("SELECT id, created_at, order_code, amount, result, payload FROM payment_events ORDER BY created_at DESC, rowid DESC LIMIT 50").map((e) => {
    let p: any = {};
    try { p = JSON.parse(e.payload || "{}"); } catch { /* bỏ qua */ }
    return {
      id: e.id, at: e.created_at, code: e.order_code, amount: e.amount || Math.round(Number(p.transferAmount) || 0),
      result: e.result, content: String(p.content || p.description || "").slice(0, 160), gateway: String(p.gateway || ""), test: e.id.startsWith("sepay:test-"),
    };
  });
  return {
    key, source, url: `${site}/api/sepay-webhook`, isLocal: /localhost|127\.0\.0\.1|192\.168\.|10\.\d/.test(site),
    bank, bankDefault: bank.account === "0000000000",
    last: get<{ at: string }>("SELECT MAX(created_at) at FROM payment_events WHERE id NOT LIKE 'sepay:test-%'")?.at ?? null,
    events,
  };
}

export async function action({ request }: Route.ActionArgs) {
  await requireAdmin(request);
  const f = await request.formData();
  const intent = f.get("intent");
  if (intent === "newkey") {
    setSepayKey(newSepayKey());
    return { msg: "Đã tạo key mới. Nhớ dán key này vào webhook trong my.sepay.vn (key cũ hết dùng được)." };
  }
  if (intent === "test") {
    const code = String(f.get("code") || "").trim().toUpperCase();
    const amount = Math.round(Number(f.get("amount")) || 0);
    if (!/^MQ[A-Z0-9]{7}$/.test(code)) return { error: "Mã đơn dạng MQ + 7 ký tự" };
    if (amount <= 0) return { error: "Nhập số tiền" };
    const r = applyTransaction({
      id: testEventId(), gateway: "Giả lập", transferType: "in", transferAmount: amount,
      content: `${code} chuyen tien (giao dich thu tu admin)`, transactionDate: new Date().toISOString(),
    });
    return { msg: `Giả lập ${vnd(amount)} cho ${code}: ${resultLabel[r.result]}` };
  }
  return null;
}

function CopyBtn({ text }: { text: string }) {
  const [done, setDone] = useState(false);
  return (
    <button type="button" onClick={() => navigator.clipboard?.writeText(text).then(() => { setDone(true); setTimeout(() => setDone(false), 1500); })}
      className="btn-ghost shrink-0 !p-2 ring-1 ring-black/10" aria-label="Chép">
      {done ? <Check className="size-4 text-mint-600" /> : <Copy className="size-4" />}
    </button>
  );
}

const tone: Record<string, string> = {
  paid: "bg-mint-100 text-mint-600", partial: "bg-amber-50 text-amber-800", short: "bg-amber-50 text-amber-800",
  "no-order": "bg-red-50 text-red-700", "no-code": "bg-red-50 text-red-700", out: "bg-black/5 text-black/70", zero: "bg-black/5 text-black/70", duplicate: "bg-black/5 text-black/70",
};

export default function AdminSepay({ loaderData: d, actionData }: Route.ComponentProps) {
  const [show, setShow] = useState(false);
  const nav = useNavigation();
  const busy = nav.state !== "idle" ? String(nav.formData?.get("intent") || "") : "";
  const a = actionData as { msg?: string; error?: string } | undefined;
  const on = !!d.key;
  return (
    <div className="min-w-0">
      <PageHead title="Thanh toán SePay" />
      <Flash msg={a?.msg} />
      <ErrorMsg msg={a?.error} />

      <div className="grid gap-4 lg:grid-cols-3">
        <div className="card p-4">
          <div className="text-sm text-black/65">Tự xác nhận chuyển khoản</div>
          <div className={cn("mt-1 flex items-center gap-2 text-lg font-bold", on ? "text-mint-600" : "text-red-600")}>
            <span className={cn("size-2.5 rounded-full", on ? "bg-mint-600" : "bg-red-500")} /> {on ? "Đang bật" : "Chưa bật"}
          </div>
          <p className="mt-2 text-xs text-black/75">{on ? (d.last ? `SePay gửi lần cuối: ${formatDate(d.last)}` : "Chưa nhận giao dịch nào từ SePay.") : "Bấm “Tạo key” bên dưới rồi làm theo hướng dẫn."}</p>
        </div>
        <div className="card p-4">
          <div className="text-sm text-black/65">Tài khoản nhận tiền</div>
          <div className="mt-1 text-lg font-bold">{d.bank.code} · {d.bank.account}</div>
          <p className="mt-2 text-xs text-black/75">{d.bank.holder}{d.bankDefault && <span className="text-red-600"> · Đang là số mẫu, sửa ở <Link to="/admin/settings" className="underline">Cài đặt</Link></span>}</p>
        </div>
        <div className="card p-4">
          <div className="text-sm text-black/65">Cách hoạt động</div>
          <p className="mt-1 text-xs leading-relaxed text-black/75">
            Khách chuyển khoản với nội dung là <b>mã đơn (MQ…)</b>, mã QR đã điền sẵn. SePay báo về web → đơn tự chuyển <b>Đã thanh toán</b> (hoặc <b>Đã nhận cọc</b>), đơn “Chờ xác nhận” tự sang <b>Đã xác nhận</b>, trang đơn của khách tự cập nhật.
          </p>
        </div>
      </div>

      <div className="card mt-4 grid grid-cols-[minmax(0,1fr)] gap-4 p-4 md:p-6">
        <div className="flex items-center gap-2 font-semibold"><Landmark className="size-5 text-brand-500" /> Kết nối webhook</div>
        <div className="grid gap-1">
          <span className="label">URL webhook</span>
          <div className="flex gap-2"><input readOnly value={d.url} className="input font-mono text-sm" onFocus={(e) => e.target.select()} /><CopyBtn text={d.url} /></div>
          {d.isLocal && <p className="text-xs text-amber-700">Đây là địa chỉ trên máy bạn, SePay không gọi tới được. Khi web chạy trên tên miền thật (hoặc đặt SITE_URL), URL sẽ đổi theo.</p>}
        </div>
        <div className="grid gap-1">
          <span className="label">API key {d.source === "env" && <span className="font-normal text-black/65">(đang lấy từ .env)</span>}</span>
          {on ? (
            <div className="flex gap-2">
              <input readOnly value={show ? d.key : "•".repeat(Math.min(32, d.key.length))} className="input font-mono text-sm" />
              <button type="button" onClick={() => setShow(!show)} className="btn-ghost shrink-0 !p-2 ring-1 ring-black/10" aria-label={show ? "Ẩn" : "Hiện"}>{show ? <EyeOff className="size-4" /> : <Eye className="size-4" />}</button>
              <CopyBtn text={d.key} />
            </div>
          ) : <p className="text-sm text-black/65">Chưa có key.</p>}
          <Form method="post" onSubmit={(e) => { if (on && !confirm("Tạo key mới? Key cũ trong SePay sẽ hết dùng được, phải dán lại key mới.")) e.preventDefault(); }}>
            <button name="intent" value="newkey" className={cn("mt-1", on ? "btn-ghost ring-1 ring-black/10" : "btn-primary")} disabled={!!busy}>
              {busy === "newkey" ? <Loader2 className="size-4 animate-spin" /> : <RefreshCw className="size-4" />} {on ? "Tạo key mới" : "Tạo key"}
            </button>
          </Form>
        </div>
        <ol className="grid list-decimal gap-1.5 rounded-xl bg-black/[.03] p-4 pl-8 text-sm text-black/80">
          <li>Đăng nhập <b>my.sepay.vn</b>, liên kết tài khoản ngân hàng nhận tiền ({d.bank.code} · {d.bank.account}).</li>
          <li>Vào <b>Tích hợp WebHooks → Thêm webhooks</b>.</li>
          <li>Sự kiện: <b>Có tiền vào</b>. Tài khoản: chọn tài khoản trên.</li>
          <li>Gọi đến URL: dán <b>URL webhook</b> ở trên. Là WebHooks xác thực thanh toán: <b>Đúng</b>.</li>
          <li>Kiểu chứng thực: <b>API Key</b>, dán <b>API key</b> ở trên. Content type: <b>application/json</b>.</li>
          <li>Lưu, rồi chuyển thử một khoản nhỏ với nội dung là mã một đơn test — giao dịch sẽ hiện ở bảng dưới.</li>
        </ol>
        <p className="flex gap-2 rounded-xl bg-amber-50 p-2.5 text-xs text-amber-800">
          <ShieldAlert className="size-4 shrink-0" /> Ai có key này đều giả được báo “đã nhận tiền”. Không gửi key qua chat. Lộ thì bấm “Tạo key mới” và dán lại vào SePay.
        </p>
      </div>

      <Form method="post" className="card mt-4 grid gap-3 p-4 md:p-6">
        <div className="flex items-center gap-2 font-semibold"><TestTube2 className="size-5 text-brand-500" /> Giả lập tiền vào</div>
        <p className="text-sm text-black/75">Thử luồng tự xác nhận mà không cần chuyển tiền thật. <b>Đơn sẽ được cộng tiền thật</b>, nên chỉ dùng với đơn test (sửa lại ở trang đơn nếu cần).</p>
        <div className="flex flex-wrap items-end gap-2">
          <label className="grid gap-1"><span className="label">Mã đơn</span><input name="code" placeholder="MQ…" className="input w-44 font-mono uppercase" /></label>
          <label className="grid gap-1"><span className="label">Số tiền</span><input name="amount" type="number" min={1000} step={1000} placeholder="149000" className="input w-40" /></label>
          <button name="intent" value="test" className="btn-primary" disabled={!!busy}>{busy === "test" && <Loader2 className="size-4 animate-spin" />} Giả lập</button>
        </div>
      </Form>

      <div className="card mt-4 p-4">
        <div className="mb-3 font-semibold">Giao dịch SePay gần đây</div>
        {d.events.length ? (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[640px] text-sm">
              <thead className="text-left text-xs text-black/65"><tr><th className="py-2">Thời gian</th><th>Số tiền</th><th>Nội dung</th><th>Đơn</th><th>Kết quả</th></tr></thead>
              <tbody className="divide-y divide-black/5">
                {d.events.map((e) => (
                  <tr key={e.id}>
                    <td className="py-2 text-xs">{formatDate(e.at)}{e.test && <div className="text-[11px] text-black/60">giả lập</div>}</td>
                    <td className="font-bold">{vnd(e.amount)}</td>
                    <td className="max-w-xs break-words text-xs text-black/75">{e.content}</td>
                    <td>{e.code ? <Link to={`/admin/orders/${e.code}`} className="font-semibold text-brand-600">{e.code}</Link> : "—"}</td>
                    <td>{e.result && <span className={cn("whitespace-nowrap rounded-full px-2 py-0.5 text-xs font-bold", tone[e.result])}>{resultLabel[e.result as SepayResult]}</span>}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : <p className="text-sm text-black/65">Chưa có giao dịch nào.</p>}
        <p className="mt-3 text-xs text-black/65">Giao dịch “không có mã đơn” hoặc “chưa đủ tiền” cần xử lý tay ở trang đơn (ô Thanh toán / Đã nhận).</p>
      </div>
    </div>
  );
}
