import { Form } from "react-router";
import type { Route } from "./+types/settings";
import { defaultHomeSections, getBrand, getHomeSections, setSetting, type HomeSection } from "~/lib/models.server";
import type { Addon } from "~/config/brand";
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
    const n = (k: string, min = 0, max = Number.MAX_SAFE_INTEGER) => Math.min(max, Math.max(min, Math.round(Number(s(k)) || 0)));
    let addons: Addon[];
    try {
      const raw = JSON.parse(s("addons") || "[]");
      if (!Array.isArray(raw)) throw new Error();
      addons = raw.slice(0, 12).map((a: any, i: number) => {
        const id = String(a?.id || "").trim().slice(0, 40) || `addon-${i + 1}`;
        const name = String(a?.name || "").trim().slice(0, 80);
        const price = Math.max(0, Math.round(Number(a?.price) || 0));
        if (!name) throw new Error();
        return { id, name, price, image: String(a?.image || "/placeholder/product.svg").slice(0, 300) };
      });
      if (new Set(addons.map((a) => a.id)).size !== addons.length) throw new Error();
    } catch {
      return { error: "Danh sách mua kèm không hợp lệ. Mỗi món cần id (không trùng), name, price, image." };
    }
    setSetting("brand", {
      checkout: {
        depositPercent: n("depositPercent", 10, 90),
        codEnabled: f.get("codEnabled") === "1",
        codMaxOrder: n("codMaxOrder"),
        codMaxOutstanding: n("codMaxOutstanding"),
        prepaidOffer: { enabled: f.get("offerEnabled") === "1", percent: n("offerPercent", 0, 50), maxAmount: n("offerMax"), minOrder: n("offerMin") },
        xuMinUse: n("xuMinUse", 1),
        productionDays: n("productionDays", 0, 30),
        addons,
      },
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

        <h2 className="mt-4 font-semibold sm:col-span-2">Trang thanh toán</h2>
        <p className="-mt-1 text-sm text-black/60 sm:col-span-2">
          Khách chưa đăng nhập chỉ chọn được <b>chuyển khoản toàn bộ</b>. Khách đã đăng nhập chọn được <b>trả trước X%</b> (phần còn lại thu khi giao) hoặc chuyển khoản toàn bộ.
        </p>
        {field("depositPercent", "% trả trước (khách đã đăng nhập)", brand.checkout.depositPercent, { type: "number", min: 10, max: 90 })}
        {field("productionDays", "Số ngày làm quà (để tính ngày giao dự kiến)", brand.checkout.productionDays, { type: "number", min: 0 })}
        {field("xuMinUse", "Số xu tối thiểu mới được dùng", brand.checkout.xuMinUse, { type: "number", min: 1 })}
        <div />
        <label className="flex items-center gap-2 text-sm sm:col-span-2"><input type="checkbox" name="offerEnabled" value="1" defaultChecked={brand.checkout.prepaidOffer.enabled} className="size-4 accent-brand-500" /> Ưu đãi khi chuyển khoản toàn bộ (không dùng chung với mã giảm giá)</label>
        {field("offerPercent", "Ưu đãi CK toàn bộ: giảm %", brand.checkout.prepaidOffer.percent, { type: "number", min: 0, max: 50 })}
        {field("offerMax", "Giảm tối đa (đồng, 0 = không giới hạn)", brand.checkout.prepaidOffer.maxAmount, { type: "number", min: 0 })}
        {field("offerMin", "Áp dụng cho đơn từ (đồng)", brand.checkout.prepaidOffer.minOrder, { type: "number", min: 0 })}
        <div />
        <label className="flex items-center gap-2 text-sm sm:col-span-2"><input type="checkbox" name="codEnabled" value="1" defaultChecked={brand.checkout.codEnabled} className="size-4 accent-brand-500" /> Cho phép thanh toán khi nhận hàng (COD), chỉ khách đã đăng nhập</label>
        {field("codMaxOrder", "COD: đơn tối đa (đồng)", brand.checkout.codMaxOrder, { type: "number", min: 0 })}
        {field("codMaxOutstanding", "COD: tổng thu hộ các đơn chưa nhận tối đa (đồng)", brand.checkout.codMaxOutstanding, { type: "number", min: 0 })}
        <label className="sm:col-span-2">
          <span className="label">Món mua kèm (JSON: id, name, price, image)</span>
          <textarea name="addons" defaultValue={JSON.stringify(brand.checkout.addons, null, 2)} rows={8} className="input font-mono text-xs" />
        </label>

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
