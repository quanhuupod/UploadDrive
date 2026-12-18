import { Form } from "react-router";
import type { Route } from "./+types/settings";
import { defaultHomeSections, getBrand, getHomeSections, setSetting, type HomeSection } from "~/lib/models.server";
import { requireAdmin } from "~/lib/session.server";
import { ErrorMsg, Flash, PageHead, SaveBar } from "~/components/admin-ui";

export async function loader({ request }: Route.LoaderArgs) {
  await requireAdmin(request);
  return { brand: getBrand(), sections: getHomeSections() };
}

const SECTION_TYPES = ["hero", "usp", "categories", "flash_sale", "products", "occasions", "combos", "banner", "studio", "reviews", "blog"];

export async function action({ request }: Route.ActionArgs) {
  await requireAdmin(request);
  const f = await request.formData();
  const s = (k: string) => String(f.get(k) || "").trim();
  if (f.get("intent") === "brand") {
    setSetting("brand", {
      name: s("name"), tagline: s("tagline"), description: s("description"), domain: s("domain"),
      phone: s("phone"), email: s("email"), address: s("address"), zalo: s("zalo"), messenger: s("messenger"),
      facebook: s("facebook"), instagram: s("instagram"), tiktok: s("tiktok"), youtube: s("youtube"),
      announcement: s("announcement"),
      bank: { code: s("bank_code"), account: s("bank_account"), holder: s("bank_holder").toUpperCase() },
      freeShipFrom: Number(s("freeShipFrom")) || 0, shippingFee: Number(s("shippingFee")) || 0,
      xuValue: Math.max(1, Number(s("xuValue")) || 100), xuEarnPercent: Math.max(0, Number(s("xuEarnPercent")) || 0),
      analytics: { gaId: s("gaId"), metaPixelId: s("metaPixelId"), plausibleDomain: s("plausibleDomain") },
    });
    return { msg: "Đã lưu thông tin cửa hàng" };
  }
  if (f.get("intent") === "reset-home") {
    setSetting("home_sections", defaultHomeSections);
    return { msg: "Đã khôi phục bố cục trang chủ mặc định" };
  }
  try {
    const parsed = JSON.parse(s("sections")) as HomeSection[];
    if (!Array.isArray(parsed) || parsed.some((x) => !SECTION_TYPES.includes(x?.type))) throw new Error("type");
    setSetting("home_sections", parsed);
    return { msg: "Đã lưu bố cục trang chủ" };
  } catch {
    return { error: `JSON không hợp lệ. Các loại khối được hỗ trợ: ${SECTION_TYPES.join(", ")}` };
  }
}

export default function Settings({ loaderData: { brand, sections }, actionData }: Route.ComponentProps) {
  const a = actionData as { msg?: string; error?: string } | undefined;
  const field = (name: string, label: string, value: string | number, props: React.InputHTMLAttributes<HTMLInputElement> = {}) => (
    <label><span className="label">{label}</span><input name={name} defaultValue={value} className="input" {...props} /></label>
  );
  return (
    <>
      <PageHead title="Cài đặt" />
      <Flash msg={a?.msg} />
      <ErrorMsg msg={a?.error} />
      <Form method="post" className="card mb-6 grid gap-3 p-4 sm:grid-cols-2">
        <input type="hidden" name="intent" value="brand" />
        <h2 className="font-semibold sm:col-span-2">Thông tin cửa hàng</h2>
        {field("name", "Tên shop", brand.name)}
        {field("tagline", "Khẩu hiệu", brand.tagline)}
        <label className="sm:col-span-2"><span className="label">Mô tả (SEO, chân trang)</span><textarea name="description" defaultValue={brand.description} rows={2} className="input" /></label>
        {field("announcement", "Thanh thông báo đầu trang", brand.announcement)}
        {field("domain", "Tên miền", brand.domain)}
        {field("phone", "Hotline", brand.phone)}
        {field("email", "Email", brand.email)}
        {field("address", "Địa chỉ", brand.address)}
        {field("zalo", "Số Zalo (nút chat)", brand.zalo)}
        {field("messenger", "Facebook page username (Messenger)", brand.messenger)}
        {field("facebook", "Link Facebook", brand.facebook)}
        {field("instagram", "Link Instagram", brand.instagram)}
        {field("tiktok", "Link TikTok", brand.tiktok)}
        {field("youtube", "Link YouTube", brand.youtube)}

        <h2 className="mt-4 font-semibold sm:col-span-2">Thanh toán & giao hàng</h2>
        {field("bank_code", "Ngân hàng (mã SePay/VietQR, VD: MBBank, Vietcombank, TPBank)", brand.bank.code)}
        {field("bank_account", "Số tài khoản", brand.bank.account)}
        {field("bank_holder", "Chủ tài khoản", brand.bank.holder)}
        {field("shippingFee", "Phí giao hàng", brand.shippingFee, { type: "number" })}
        {field("freeShipFrom", "Miễn phí giao hàng cho đơn từ", brand.freeShipFrom, { type: "number" })}
        {field("xuValue", "Giá trị 1 xu (đồng)", brand.xuValue, { type: "number" })}
        {field("xuEarnPercent", "% giá trị đơn hoàn xu", brand.xuEarnPercent, { type: "number" })}

        <h2 className="mt-4 font-semibold sm:col-span-2">Đo lường (chỉ tải sau khi khách đồng ý cookie)</h2>
        {field("gaId", "Google Analytics ID (G-XXXX)", brand.analytics.gaId)}
        {field("metaPixelId", "Meta Pixel ID", brand.analytics.metaPixelId)}
        {field("plausibleDomain", "Plausible domain", brand.analytics.plausibleDomain)}
        <div className="sm:col-span-2"><SaveBar /></div>
      </Form>

      <Form method="post" className="card grid gap-3 p-4">
        <h2 className="font-semibold">Bố cục trang chủ</h2>
        <p className="text-sm text-black/60">
          Danh sách khối theo thứ tự hiển thị (JSON). Khối <code>products</code> có <code>source</code>: <code>bestseller</code>, <code>newest</code>, <code>featured</code>,{" "}
          <code>collection:slug</code> hoặc <code>tag:ten-tag</code>. Khối <code>hero</code> có danh sách <code>slides</code> (image, title, subtitle, link, cta). Khối <code>banner</code>: image, link.
        </p>
        <textarea name="sections" defaultValue={JSON.stringify(sections, null, 2)} rows={24} className="input font-mono text-xs" />
        <div className="flex gap-2">
          <button name="intent" value="home" className="btn-primary">Lưu bố cục</button>
          <button name="intent" value="reset-home" className="btn-ghost ring-1 ring-black/10" onClick={(e) => { if (!confirm("Khôi phục bố cục mặc định?")) e.preventDefault(); }}>Khôi phục mặc định</button>
        </div>
      </Form>
    </>
  );
}
