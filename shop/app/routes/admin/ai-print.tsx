import { data, Link } from "react-router";
import { useEffect, useState } from "react";
import { Download, Loader2, Save } from "lucide-react";
import type { Route } from "./+types/ai-print";
import { get, run } from "~/lib/db.server";
import { requireAdmin } from "~/lib/session.server";
import { saveImage } from "~/lib/upload.server";
import { emptyData, printSizePx, sanitizeTemplate, withDefaults, type DesignData } from "~/lib/template";
import { canvasBlob, drawTemplate, prepareAssets } from "~/lib/template-render";
import { PageHead } from "~/components/admin-ui";

type Row = { id: number; product_id: number | null; image: string; layers: string; ai_tokens: string; ai_final: number; print_image: string };

export async function loader({ request, params }: Route.LoaderArgs) {
  await requireAdmin(request);
  const d = get<Row>("SELECT id, product_id, image, layers, ai_tokens, ai_final, print_image FROM designs WHERE id = ?", Number(params.id));
  if (!d) throw data(null, { status: 404 });
  let entry: { tpl?: unknown; data?: DesignData } = {};
  try { entry = (JSON.parse(d.layers || "[]") as any[]).find((x) => x?.kind === "template") || {}; } catch { /* bỏ qua */ }
  // mẫu lúc khách đặt (lưu kèm thiết kế); thiết kế cũ không có thì dùng mẫu hiện tại của sản phẩm
  const cur = d.product_id ? get<{ template: string }>("SELECT template FROM products WHERE id = ?", d.product_id) : null;
  const tpl = sanitizeTemplate(entry.tpl) || sanitizeTemplate(cur?.template || "");
  const order = get<{ code: string }>("SELECT code FROM orders WHERE items LIKE ? ORDER BY id DESC LIMIT 1", `%${d.image}%`);
  return { id: d.id, mockup: d.image, print: d.print_image, final: !!d.ai_final, tpl, data: { ...emptyData(), ...(entry.data || {}) }, order: order?.code || null };
}

/** Lưu file in dựng bằng ảnh AI gốc thay cho file in tạm (dùng ảnh xem thử). */
export async function action({ request, params }: Route.ActionArgs) {
  await requireAdmin(request);
  const form = await request.formData();
  const file = form.get("print");
  if (!(file instanceof File) || !file.size) return data({ error: "Thiếu file in" }, { status: 400 });
  const url = await saveImage(file, "print", 40 * 1024 * 1024);
  const size = String(form.get("printSize") || "").replace(/[^0-9x]/g, "").slice(0, 12);
  run("UPDATE designs SET print_image = ?, print_size = ?, ai_final = 1 WHERE id = ?", url, size, Number(params.id));
  return { url };
}

export default function AiPrint({ loaderData: d }: Route.ComponentProps) {
  const [png, setPng] = useState<{ blob: Blob; url: string; size: string } | null>(null);
  const [err, setErr] = useState("");
  const [saved, setSaved] = useState("");
  const [saving, setSaving] = useState(false);
  useEffect(() => {
    if (!d.tpl) return;
    (async () => {
      try {
        const tpl = d.tpl!;
        const full = withDefaults(tpl, d.data as DesignData);
        const assets = await prepareAssets(tpl, full, (t) => `/admin/ai-art/${t}`);
        const missing = tpl.layers.filter((l) => l.type === "photo" && l.ai && full.a?.[l.id] && !assets.photos[l.id]);
        if (missing.length) setErr("Không tải được ảnh AI gốc của: " + missing.map((l) => l.name || l.id).join(", "));
        const { W, H } = printSizePx(tpl);
        const c = document.createElement("canvas");
        c.width = W;
        c.height = H;
        drawTemplate(c.getContext("2d")!, tpl, full, assets, W, H, {});
        const blob = await canvasBlob(c);
        setPng({ blob, url: URL.createObjectURL(blob), size: `${W}x${H}` });
      } catch (e) {
        setErr((e as Error).message);
      }
    })();
  }, [d]);
  const save = async () => {
    if (!png) return;
    setSaving(true);
    const fd = new FormData();
    fd.set("print", new File([png.blob], "print.png", { type: "image/png" }));
    fd.set("printSize", png.size);
    const r = await fetch(`/admin/ai-print/${d.id}.data`, { method: "POST", body: fd }).catch(() => null);
    setSaving(false);
    if (r?.ok) setSaved("Đã lưu làm file in của đơn."); else setErr("Chưa lưu được, thử lại nhé.");
  };
  return (
    <>
      <PageHead title="File in dùng ảnh AI gốc">
        {d.order && <Link to={`/admin/orders/${d.order}`} className="btn-ghost ring-1 ring-black/10">← Đơn {d.order}</Link>}
      </PageHead>
      <div className="card grid gap-4 p-4">
        <p className="text-sm text-black/60">
          Khách chỉ được xem ảnh AI có watermark, nên file in tạo lúc đặt hàng dùng bản xem thử. Trang này dựng lại file in
          ở 300 dpi bằng ảnh AI gốc (không watermark), đúng vị trí, cỡ, góc xoay khách đã chỉnh.
        </p>
        {!d.tpl && <p className="text-sm text-red-600">Thiết kế này không có mẫu in.</p>}
        {err && <p className="rounded-xl bg-red-50 px-3 py-2 text-sm text-red-700">{err}</p>}
        {saved && <p className="rounded-xl bg-mint-100 px-3 py-2 text-sm text-mint-600">{saved}</p>}
        <div className="grid gap-4 md:grid-cols-2">
          <div><span className="label">Ảnh xem trước của khách</span><img src={d.mockup} alt="" className="w-full rounded-xl ring-1 ring-line" /></div>
          <div>
            <span className="label">File in mới {png && <span className="font-normal text-black/50">({png.size.replace("x", "×")}px)</span>}</span>
            <div className="grid min-h-40 place-items-center rounded-xl bg-[repeating-conic-gradient(#eef0f5_0_25%,#fff_0_50%)] bg-[length:16px_16px] ring-1 ring-line">
              {png ? <img src={png.url} alt="File in" className="w-full" /> : d.tpl && <Loader2 className="size-6 animate-spin text-brand-500" />}
            </div>
          </div>
        </div>
        {png && (
          <div className="flex flex-wrap gap-2">
            <a href={png.url} download={`file-in-${d.id}.png`} className="btn-outline"><Download className="size-4" /> Tải file in</a>
            <button type="button" onClick={save} disabled={saving} className="btn-primary">{saving ? <Loader2 className="size-4 animate-spin" /> : <Save className="size-4" />} {d.final ? "Lưu đè file in của đơn" : "Lưu làm file in của đơn"}</button>
          </div>
        )}
      </div>
    </>
  );
}
