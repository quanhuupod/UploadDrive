import { data, Form, Link, redirect, useFetcher, useNavigation } from "react-router";
import { useEffect, useMemo, useRef, useState } from "react";
import {
  AlertCircle, Check, ChevronRight, Coins, CreditCard, Gift, Landmark, Loader2, MapPin, Package, Tag, Truck, Wallet, X, ZoomIn,
} from "lucide-react";
import { allow } from "~/lib/rate-limit.server";
import { clientIp } from "~/lib/ai.server";
import type { Route } from "./+types/checkout";
import { getBrand, priceCart, voucherSuggestions, findVoucher, type PaymentMethod } from "~/lib/models.server";
import { optionLabels } from "~/lib/template";
import { commit, getCart, getCustomer, saveCart } from "~/lib/session.server";
import { get } from "~/lib/db.server";
import { createOrder, paymentOptions, turnstileSiteKey, verifyTurnstile } from "~/lib/orders.server";
import { listAddresses, readAddress, saveAddress, validateAddress } from "~/lib/addresses.server";
import { deliveryEstimate, RECIPIENT_TYPES } from "~/lib/shared";
import { PROVINCES } from "~/lib/provinces";
import { Breadcrumb } from "~/components/breadcrumb";
import { BirthDateField, ProvinceWardFields } from "~/components/address-fields";
import { cn, productImage, vnd } from "~/lib/format";
import { TwoTone } from "~/components/two-tone";

export const meta: Route.MetaFunction = ({ data }) => [{ title: `Thanh toán · ${data?.brand.name ?? ""}` }, { name: "robots", content: "noindex" }];

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const METHODS: PaymentMethod[] = ["bank", "deposit", "cod"];

/** Các lựa chọn ảnh hưởng tới giá — đọc từ query (fetcher tính lại) hoặc từ form (khi đặt hàng) */
function readChoices(get: (k: string) => string | null, getAll: (k: string) => string[]) {
  const payment = (METHODS.includes(get("payment") as PaymentMethod) ? get("payment") : "bank") as PaymentMethod;
  const pick = get("pick") === "offer" || get("pick") === "coupon" ? (get("pick") as "offer" | "coupon") : null;
  const addons = getAll("addon").flatMap((a) => a.split(",")).filter(Boolean).slice(0, 10);
  return { payment, pick, addons, xu: Math.max(0, Math.floor(Number(get("xu")) || 0)), province: PROVINCES.includes(get("province") || "") ? get("province")! : "" };
}

function shopProvince(address: string) {
  return PROVINCES.find((p) => address.includes(p.replace("TP. ", ""))) || "Hà Nội";
}

export async function loader({ request }: Route.LoaderArgs) {
  const [cart, customer] = await Promise.all([getCart(request), getCustomer(request)]);
  if (!cart.items.length) throw redirect("/cart");
  const sp = new URL(request.url).searchParams;
  const c = readChoices((k) => sp.get(k), (k) => sp.getAll(k));
  const brand = getBrand();
  const base = { voucher: cart.voucher, xu: c.xu, xuBalance: customer?.xu, addons: c.addons, pick: c.pick, shippingPending: !c.province };

  let payment = c.payment;
  let pricing = priceCart(cart.items, { ...base, payment });
  let pay = paymentOptions(customer?.id ?? null, pricing.total);
  if (!pay.options.find((o) => o.value === payment)?.available) {
    payment = "bank";
    pricing = priceCart(cart.items, { ...base, payment });
    pay = paymentOptions(customer?.id ?? null, pricing.total);
  }
  const depositNow = priceCart(cart.items, { ...base, payment: "deposit" }).payNow;
  const afterCombo = pricing.subtotal - (pricing.combo?.amount || 0);
  return {
    brand,
    pricing,
    payment,
    paymentOptions: pay.options,
    depositNow,
    voucher: cart.voucher,
    vouchers: voucherSuggestions(afterCombo),
    customer: customer && { id: customer.id, name: customer.name, phone: customer.phone, xu: customer.xu, ...customerExtra(customer.id) },
    addresses: customer ? listAddresses(customer.id) : [],
    estimate: c.province ? deliveryEstimate(c.province, shopProvince(brand.address), brand.checkout.productionDays) : null,
    turnstileKey: turnstileSiteKey(),
  };
}

function customerExtra(id: number) {
  return get<{ email: string; birth_date: string }>("SELECT email, birth_date FROM customers WHERE id = ?", id) ?? { email: "", birth_date: "" };
}

export async function action({ request }: Route.ActionArgs) {
  const form = await request.formData();
  const [cart, customer] = await Promise.all([getCart(request), getCustomer(request)]);
  if (!cart.items.length) throw redirect("/cart");
  const intent = form.get("intent");

  // Mã giảm giá (từ ô chọn mã)
  if (intent === "voucher" || intent === "clear-voucher") {
    const code = String(form.get("code") || "").trim().toUpperCase().slice(0, 30);
    let error: string | null = null;
    let voucher = cart.voucher;
    if (intent === "clear-voucher" || !code) voucher = null;
    else if (!allow(`voucher:${clientIp(request)}`, 15, 10 * 60_000)) error = "Bạn thử mã quá nhiều lần, đợi 10 phút nhé";
    else if (!findVoucher(code)) error = "Mã giảm giá không hợp lệ hoặc đã hết hạn";
    else voucher = code;
    saveCart(cart.session, cart.items, voucher);
    return data({ voucherError: error, voucherOk: !error && intent === "voucher" }, { headers: { "Set-Cookie": await commit(cart.session) } });
  }

  // chống đặt đơn rác hàng loạt: tối đa 10 đơn / 10 phút mỗi IP
  if (!allow(`order:${clientIp(request)}`, 10, 10 * 60_000)) return data({ errors: { form: "Bạn đặt quá nhiều đơn trong thời gian ngắn, đợi ít phút hoặc nhắn shop nhé" } }, { status: 429 });
  const s = (k: string, max = 200) => String(form.get(k) || "").trim().slice(0, max);
  const addr = readAddress(form);
  const email = s("email", 120);
  const errors: Record<string, string> = validateAddress(addr);
  if (!EMAIL_RE.test(email)) errors.email = "Email không hợp lệ";
  if (form.get("agree") !== "1") errors.agree = "Vui lòng đồng ý với điều khoản trước khi đặt hàng";
  const recipientType = RECIPIENT_TYPES.includes(s("recipient_type")) ? s("recipient_type") : "";
  const bd = s("birth_date", 10);
  const birthDate = /^\d{4}-\d{2}-\d{2}$/.test(bd) && !Number.isNaN(Date.parse(bd)) ? bd : "";

  const c = readChoices((k) => (form.get(k) as string | null) ?? null, (k) => form.getAll(k).map(String));
  const pricing = priceCart(cart.items, {
    voucher: cart.voucher, xu: c.xu, xuBalance: customer?.xu, addons: c.addons, pick: c.pick, payment: c.payment,
  });
  if (!pricing.lines.length) throw redirect("/cart");
  const opt = paymentOptions(customer?.id ?? null, pricing.total).options.find((o) => o.value === c.payment);
  if (!opt?.available) errors.payment = opt?.reason || "Hình thức thanh toán không hợp lệ";
  if (!errors.agree && !(await verifyTurnstile(s("cf-turnstile-response", 2048), request.headers.get("CF-Connecting-IP"))))
    errors.captcha = "Xác minh chống spam không thành công, vui lòng thử lại";
  if (Object.keys(errors).length) return data({ errors }, { status: 400 });

  const code = createOrder(
    {
      ...addr, email, note: s("note", 500), recipientType, birthDate,
      consentMedia: form.get("consent_media") === "1", consentMarketing: form.get("consent_marketing") === "1",
      payment: c.payment, customerId: customer?.id ?? null,
    },
    pricing,
  );
  if (customer && form.get("save_address") === "1") saveAddress(customer.id, addr);

  saveCart(cart.session, [], null);
  const recent = ((cart.session.get("orders") as string[] | undefined) || []).slice(0, 19);
  cart.session.set("orders", [code, ...recent]);
  throw redirect(`/order/${code}?new=1`, { headers: { "Set-Cookie": await commit(cart.session) } });
}

type LoaderData = Route.ComponentProps["loaderData"];

export default function Checkout({ loaderData, actionData }: Route.ComponentProps) {
  const { brand, customer, addresses } = loaderData;
  const cfg = brand.checkout;
  const errors = (actionData as { errors?: Record<string, string> } | undefined)?.errors;
  const nav = useNavigation();
  const busy = nav.state !== "idle" && nav.formMethod === "POST" && nav.formAction?.startsWith("/checkout");
  const formRef = useRef<HTMLFormElement>(null);

  // ---- địa chỉ ----
  const def = addresses.find((a) => a.is_default) || addresses[0];
  const [addrId, setAddrId] = useState<number | "new">(def ? def.id : "new");
  const [name, setName] = useState(def?.name || customer?.name || "");
  const [phone, setPhone] = useState(def?.phone || customer?.phone || "");
  const [province, setProvince] = useState(def?.province || "");
  const [ward, setWard] = useState(def?.ward || "");
  const [street, setStreet] = useState(def?.address || "");
  const applySaved = (id: string) => {
    if (id === "new") {
      setAddrId("new");
      setName(customer?.name || ""); setPhone(customer?.phone || ""); setProvince(""); setWard(""); setStreet("");
      return;
    }
    const a = addresses.find((x) => x.id === Number(id));
    if (!a) return;
    setAddrId(a.id); setName(a.name); setPhone(a.phone); setProvince(a.province); setWard(a.ward); setStreet(a.address);
  };
  const editedSaved = addrId !== "new" && (() => {
    const a = addresses.find((x) => x.id === addrId);
    return !a || a.name !== name || a.phone !== phone || a.province !== province || a.ward !== ward || a.address !== street;
  })();

  // ---- lựa chọn ảnh hưởng tới giá (tính lại phía server) ----
  const [payment, setPayment] = useState<PaymentMethod>(loaderData.payment);
  const [xu, setXu] = useState(0);
  const [addons, setAddons] = useState<string[]>([]);
  const [pick, setPick] = useState<"offer" | "coupon" | null>(null);
  const live = useFetcher<LoaderData>();
  const voucherFx = useFetcher<{ voucherError: string | null; voucherOk: boolean }>();
  const query = useMemo(() => {
    const sp = new URLSearchParams({ payment, xu: String(xu), province });
    addons.forEach((a) => sp.append("addon", a));
    if (pick) sp.set("pick", pick);
    return sp.toString();
  }, [payment, xu, province, addons, pick]);
  const first = useRef(true);
  const voucherKey = voucherFx.data ? JSON.stringify(voucherFx.data) + loaderData.voucher : loaderData.voucher;
  useEffect(() => {
    if (first.current && !province) { first.current = false; return; }
    first.current = false;
    live.load(`/checkout?${query}`);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [query, voucherKey]);
  const d = (live.data ?? loaderData) as LoaderData;
  const p = d.pricing;
  // server có thể đổi phương thức nếu không hợp lệ
  useEffect(() => { if (live.data && live.data.payment !== payment) setPayment(live.data.payment); }, [live.data, payment]);
  const recalculating = live.state !== "idle";

  // ---- popup ưu đãi CK toàn bộ khi khách chọn trả trước / COD ----
  const [offerPopup, setOfferPopup] = useState(false);
  const choosePayment = (m: PaymentMethod) => {
    setPayment(m);
    if (m !== "bank" && d.pricing.prepaid.amount > 0) {
      try {
        if (!sessionStorage.getItem("offer-popup")) { sessionStorage.setItem("offer-popup", "1"); setOfferPopup(true); }
      } catch { /* ignore */ }
    }
  };

  const [review, setReview] = useState(false);
  const [lightbox, setLightbox] = useState<string | null>(null);
  const [couponOpen, setCouponOpen] = useState(false);

  useEffect(() => {
    if (!errors) return;
    setReview(false);
    const firstKey = ["name", "phone", "email", "province", "ward", "address", "payment", "agree", "captcha", "form"].find((k) => errors[k]);
    if (firstKey) document.getElementById(`f-${firstKey}`)?.scrollIntoView({ behavior: "smooth", block: "center" });
  }, [errors]);

  const openReview = () => {
    const f = formRef.current;
    if (!f) return;
    if (!f.reportValidity()) return;
    if (!province || !ward) {
      document.getElementById("f-province")?.scrollIntoView({ behavior: "smooth", block: "center" });
      return;
    }
    setReview(true);
  };

  const opt = (m: PaymentMethod) => d.paymentOptions.find((o) => o.value === m);
  const err = (k: string) => errors?.[k] && <p className="mt-1 text-xs text-red-600">{errors[k]}</p>;
  const payLabel = payment === "deposit" ? `Trả trước ${cfg.depositPercent}% (chuyển khoản)` : payment === "cod" ? "Khi nhận hàng (COD)" : "Chuyển khoản toàn bộ (SePay)";
  const nextLogin = `/login?next=${encodeURIComponent("/checkout")}`;

  return (
    <div className="container-x pb-28 lg:pb-10">
      <Breadcrumb items={[{ label: "Giỏ hàng", to: "/cart" }, { label: "Thanh toán" }]} />
      <h1 className="section-title mb-4"><TwoTone text="Thanh toán" /></h1>
      <MobileTabs />

      <Form ref={formRef} method="post" id="checkout" onSubmit={(e) => { if (!review) { e.preventDefault(); openReview(); } }} className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_400px]">
        <input type="hidden" name="payment" value={payment} />
        <input type="hidden" name="xu" value={xu} />
        {addons.map((a) => <input key={a} type="hidden" name="addon" value={a} />)}
        {pick && <input type="hidden" name="pick" value={pick} />}

        <div className="grid content-start gap-5">
          {/* ---------- Địa chỉ ---------- */}
          <section id="dia-chi" className="card scroll-mt-[calc(var(--header-h)+3.5rem)] grid gap-4 p-5 sm:grid-cols-2 sm:p-6">
            <h2 className="flex items-center gap-2 text-lg font-bold sm:col-span-2"><MapPin className="size-5 text-brand-500" /> Thông tin nhận hàng</h2>
            {!customer && (
              <p className="rounded-xl bg-brand-50 px-3 py-2 text-sm sm:col-span-2">
                <Link to={nextLogin} className="font-semibold text-brand-600 underline">Đăng nhập</Link> để lưu địa chỉ, dùng xu và được chọn trả trước {cfg.depositPercent}%.
              </p>
            )}
            {addresses.length > 0 && (
              <label className="sm:col-span-2">
                <span className="label">Chọn địa chỉ đã lưu</span>
                <select value={String(addrId)} onChange={(e) => applySaved(e.target.value)} className="input">
                  {addresses.map((a) => <option key={a.id} value={a.id}>{a.name} · {a.phone} · {a.address}, {a.ward}, {a.province}{a.is_default ? " (mặc định)" : ""}</option>)}
                  <option value="new">— Nhập địa chỉ mới —</option>
                </select>
              </label>
            )}
            <div id="f-name">
              <label className="label" htmlFor="name">Họ và tên *</label>
              <input id="name" name="name" value={name} onChange={(e) => setName(e.target.value)} required minLength={2} maxLength={80} className="input" autoComplete="name" />
              {err("name")}
            </div>
            <div id="f-phone">
              <label className="label" htmlFor="phone">Số điện thoại *</label>
              <input id="phone" name="phone" value={phone} onChange={(e) => setPhone(e.target.value)} required inputMode="tel" placeholder="0912345678" pattern="[0-9 .+\-]{9,15}" className="input" autoComplete="tel" />
              {err("phone")}
            </div>
            <div id="f-email" className="sm:col-span-2">
              <label className="label" htmlFor="email">Email *</label>
              <input id="email" name="email" type="email" required defaultValue={customer?.email} placeholder="ban@email.com" className="input" autoComplete="email" />
              <p className="mt-1 text-xs text-black/65">Shop gửi xác nhận đơn và bản xem trước thiết kế qua email này.</p>
              {err("email")}
            </div>
            <div id="f-province" className="contents">
              <ProvinceWardFields province={province} ward={ward} onProvince={setProvince} onWard={setWard} errors={errors} />
            </div>
            <div id="f-address" className="sm:col-span-2">
              <label className="label" htmlFor="address">Địa chỉ chi tiết (số nhà, tên đường) *</label>
              <input id="address" name="address" value={street} onChange={(e) => setStreet(e.target.value)} required minLength={3} maxLength={300} className="input" autoComplete="street-address" />
              {err("address")}
            </div>
            <label className="sm:col-span-2">
              <span className="label">Ghi chú (không bắt buộc)</span>
              <textarea name="note" rows={2} maxLength={500} placeholder="VD: Giao giờ hành chính, gọi trước khi đến..." className="input resize-none" />
            </label>
            <label>
              <span className="label">Món quà này dành tặng cho ai? (không bắt buộc)</span>
              <select name="recipient_type" defaultValue="" className="input">
                <option value="">— Chọn người nhận —</option>
                {RECIPIENT_TYPES.map((r) => <option key={r}>{r}</option>)}
              </select>
            </label>
            <BirthDateField defaultValue={customer?.birth_date} />
            {customer && (addrId === "new" || editedSaved) && (
              <label className="flex items-center gap-2 text-sm sm:col-span-2">
                <input type="checkbox" name="save_address" value="1" defaultChecked className="size-4 accent-brand-500" /> Lưu địa chỉ này vào sổ địa chỉ
              </label>
            )}
          </section>

          {/* ---------- Thanh toán ---------- */}
          <section id="thanh-toan" className="card scroll-mt-[calc(var(--header-h)+3.5rem)] grid gap-3 p-5 sm:p-6">
            <h2 className="flex items-center gap-2 text-lg font-bold"><Wallet className="size-5 text-brand-500" /> Hình thức thanh toán</h2>
            <PayOption
              value="bank" current={payment} onChange={choosePayment} icon={<Landmark className="size-5" />}
              title="Chuyển khoản toàn bộ (SePay)"
              badge={p.prepaid.amount > 0 ? `Giảm ${vnd(p.prepaid.amount)}` : undefined}
              desc="Quét mã VietQR, hệ thống tự xác nhận trong vài giây sau khi bạn chuyển khoản."
            />
            <PayOption
              value="deposit" current={payment} onChange={choosePayment} icon={<CreditCard className="size-5" />}
              title={`Trả trước ${cfg.depositPercent}%`}
              disabled={!opt("deposit")?.available}
              badge={opt("deposit")?.available ? `Chỉ chuyển trước ${vnd(d.depositNow)}` : undefined}
              badgeClass="bg-mint-100 text-mint-600"
              desc={opt("deposit")?.available
                ? <>Chuyển trước {vnd(d.depositNow)} qua QR, phần còn lại trả cho shipper khi nhận quà.</>
                : <><Link to={nextLogin} className="font-semibold text-brand-600 underline">Đăng nhập</Link> để trả trước {cfg.depositPercent}% (chỉ chuyển trước {vnd(d.depositNow)}).</>}
            />
            {cfg.codEnabled && (
              <PayOption
                value="cod" current={payment} onChange={choosePayment} icon={<Truck className="size-5" />}
                title="Thanh toán khi nhận hàng (COD)" disabled={!opt("cod")?.available}
                desc={opt("cod")?.available ? "Bạn sẽ trả tiền cho shipper khi nhận hàng."
                  : opt("cod")?.needsLogin ? <><Link to={nextLogin} className="font-semibold text-brand-600 underline">Đăng nhập</Link> để có thể chọn COD.</>
                  : "Chưa áp dụng được cho đơn này. Xem lý do bên dưới."}
              />
            )}
            {cfg.codEnabled && opt("cod")?.reason && !opt("cod")?.needsLogin && (
              <p className="flex gap-2 rounded-xl bg-amber-50 px-3 py-2 text-sm text-amber-800"><AlertCircle className="mt-0.5 size-4 shrink-0" />{opt("cod")?.reason}</p>
            )}
            {!customer && (
              <details className="group rounded-xl bg-black/[.03] px-4 py-3 text-sm">
                <summary className="flex cursor-pointer list-none items-center justify-between font-semibold">
                  Vì sao đơn này cần chuyển khoản trước? <ChevronRight className="size-4 transition group-open:rotate-90" />
                </summary>
                <p className="mt-2 text-black/80">
                  Mỗi món quà được in, khắc theo thiết kế riêng của bạn nên không bán lại được nếu đơn bị huỷ. Với khách chưa đăng nhập, shop nhận chuyển khoản toàn bộ trước khi làm.
                  Đăng nhập (chỉ cần số điện thoại) để được chọn <b>trả trước {cfg.depositPercent}%</b>, phần còn lại trả khi nhận hàng.
                </p>
              </details>
            )}
            {err("payment")}
          </section>
        </div>

        {/* ---------- Đơn hàng ---------- */}
        <aside id="don-hang" className="scroll-mt-[calc(var(--header-h)+3.5rem)] lg:sticky lg:top-[calc(var(--header-h)+1rem)] lg:h-fit">
          <div className="card p-5 sm:p-6">
            <h2 className="flex items-center gap-2 text-lg font-bold"><Package className="size-5 text-brand-500" /> Đơn hàng ({p.qty})</h2>
            <ul className="mt-4 grid max-h-80 gap-3 overflow-y-auto pr-1">
              {p.lines.map((l) => {
                const img = l.design || productImage(l.product.images);
                const opts = Object.entries(l.options).filter(([, v]) => v && !v.startsWith("/uploads/")).map(([k, v]) => `${optionLabels(l.product)[k] || k}: ${v}`);
                return (
                  <li key={l.key} className="flex gap-3">
                    <button type="button" onClick={() => setLightbox(img)} className="relative shrink-0" aria-label={`Xem ảnh lớn: ${l.product.name}`}>
                      <img src={img} alt={l.design ? `Bản xem trước: ${l.product.name}` : l.product.name} className="size-16 rounded-xl object-cover ring-1 ring-black/5" />
                      <span className="absolute bottom-0.5 left-0.5 rounded bg-black/50 p-0.5 text-white"><ZoomIn className="size-3" /></span>
                      <span className="absolute -top-1.5 -right-1.5 grid size-5 place-items-center rounded-full bg-ink text-[10px] font-bold text-white">{l.qty}</span>
                    </button>
                    <div className="min-w-0 flex-1 text-sm">
                      <div className="line-clamp-2 font-semibold">{l.product.name}</div>
                      {l.design && <div className="text-xs text-brand-600">Thiết kế riêng từ Studio</div>}
                      {opts.length > 0 && <div className="text-xs break-words text-black/65">{opts.join(" · ")}</div>}
                    </div>
                    <div className="text-sm font-semibold whitespace-nowrap">{vnd(l.lineTotal)}</div>
                  </li>
                );
              })}
            </ul>

            {cfg.addons.length > 0 && (
              <div className="mt-4 border-t border-black/5 pt-4">
                <p className="mb-2 flex items-center gap-2 text-sm font-semibold"><Gift className="size-4 text-brand-500" /> Mua kèm cho trọn vẹn</p>
                <div className="grid gap-2">
                  {cfg.addons.map((a) => {
                    const on = addons.includes(a.id);
                    return (
                      <label key={a.id} className={cn("flex cursor-pointer items-center gap-3 rounded-xl p-2 ring-1 transition", on ? "bg-brand-50 ring-brand-300" : "ring-black/10 hover:ring-brand-200")}>
                        <input type="checkbox" checked={on} onChange={() => setAddons((x) => (on ? x.filter((i) => i !== a.id) : [...x, a.id]))} className="size-4 accent-brand-500" />
                        <img src={a.image} alt="" className="size-10 rounded-lg object-cover" />
                        <span className="flex-1 text-sm">{a.name}</span>
                        <span className="text-sm font-semibold">+{vnd(a.price)}</span>
                      </label>
                    );
                  })}
                </div>
              </div>
            )}

            {/* Mã giảm giá */}
            <div className="mt-4 border-t border-black/5 pt-4">
              <button type="button" onClick={() => setCouponOpen(true)} className="flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left text-sm ring-1 ring-black/10 hover:ring-brand-300">
                <Tag className="size-4 text-brand-500" />
                <span className="flex-1">
                  {d.voucher ? <>Mã <b>{d.voucher}</b>{p.voucher ? <span className="text-mint-600"> · giảm {vnd(p.voucher.amount)}</span> : p.voucherSuspended ? <span className="text-black/65"> · đang dùng ưu đãi CK</span> : null}</> : "Chọn hoặc nhập mã giảm giá"}
                </span>
                <ChevronRight className="size-4 text-black/60" />
              </button>
              {p.voucherError && <p className="mt-1 text-xs text-red-600">{p.voucherError}</p>}
            </div>

            {/* Ưu đãi CK trước vs mã giảm giá */}
            {p.payment === "bank" && p.prepaid.amount > 0 && (p.voucher || p.voucherSuspended) && (
              <div className="mt-3 rounded-xl bg-brand-50 p-3 text-sm ring-1 ring-brand-200">
                <p className="text-xs text-black/75">Ưu đãi chuyển khoản trước không dùng chung với mã giảm giá, chọn 1:</p>
                {(() => {
                  const coupon = (p.voucher || p.voucherSuspended)!;
                  const rows = [
                    { v: "offer" as const, label: `Ưu đãi CK trước ${p.prepaid.percent}%`, amount: p.prepaid.amount, on: p.prepaid.applied },
                    { v: "coupon" as const, label: `Mã ${coupon.code}`, amount: coupon.amount, on: !!p.voucher },
                  ];
                  const best = rows[0].amount >= rows[1].amount ? "offer" : "coupon";
                  return (
                    <div className="mt-2 grid gap-1.5">
                      {rows.map((r) => (
                        <label key={r.v} className="flex cursor-pointer items-center gap-2">
                          <input type="radio" checked={r.on} onChange={() => setPick(r.v)} className="accent-brand-500" />
                          <span className="flex-1">{r.label}</span>
                          {best === r.v && <span className="rounded-full bg-mint-100 px-2 py-0.5 text-[11px] font-bold text-mint-600">Lợi hơn</span>}
                          <b className="text-mint-600">-{vnd(r.amount)}</b>
                        </label>
                      ))}
                    </div>
                  );
                })()}
              </div>
            )}

            {/* Xu */}
            <div className="mt-3">
              {!customer ? (
                <Link to={nextLogin} className="flex items-center gap-2 rounded-xl px-3 py-2.5 text-sm text-black/75 ring-1 ring-black/10">
                  <Coins className="size-4 shrink-0 text-amber-500" /> <span className="flex-1 whitespace-nowrap">{brand.name} Xu</span><span className="text-right font-semibold text-brand-600 underline">Đăng nhập để dùng Xu</span>
                </Link>
              ) : p.xuMax === 0 ? (
                <div className="flex items-center gap-2 rounded-xl px-3 py-2.5 text-sm text-black/65 ring-1 ring-black/10">
                  <Coins className="size-4 shrink-0 text-amber-500" /> <span className="flex-1 whitespace-nowrap">{brand.name} Xu</span>
                  <span className="text-xs">{customer.xu < p.xuMin ? `Có ${customer.xu.toLocaleString("vi-VN")} xu · cần từ ${p.xuMin.toLocaleString("vi-VN")}` : "Đơn này chưa dùng được xu"}</span>
                </div>
              ) : (
                <div className={cn("flex items-center gap-2 rounded-xl px-3 py-2.5 text-sm ring-1", xu ? "bg-amber-50 ring-amber-300" : "ring-black/10")}>
                  <Coins className="size-4 shrink-0 text-amber-500" />
                  <span className="min-w-0 flex-1">
                    Dùng{" "}
                    {xu ? (
                      <select value={p.xuUsed || xu} onChange={(e) => setXu(Number(e.target.value))} aria-label="Số xu dùng cho đơn này" className="rounded-md border border-black/15 bg-white px-1 text-sm font-semibold">
                        {xuSteps(p.xuMin, p.xuMax).map((n) => <option key={n} value={n}>{n.toLocaleString("vi-VN")}</option>)}
                      </select>
                    ) : <b>{p.xuMax.toLocaleString("vi-VN")}</b>}{" "}
                    xu <span className="text-black/65">(-{vnd((xu ? p.xuUsed || xu : p.xuMax) * brand.xuValue)})</span>
                  </span>
                  <button type="button" role="switch" aria-checked={!!xu} aria-label={`Bật/tắt dùng ${brand.name} Xu`} onClick={() => setXu(xu ? 0 : p.xuMax)}
                    className={cn("h-6 w-10 shrink-0 rounded-full p-0.5 transition", xu ? "bg-amber-400" : "bg-black/15")}>
                    <span className={cn("block size-5 rounded-full bg-white shadow transition", !!xu && "translate-x-4")} />
                  </button>
                </div>
              )}
            </div>

            {/* Tổng */}
            <dl className={cn("mt-4 grid gap-2 border-t border-black/5 pt-4 text-sm transition-opacity", recalculating && "opacity-60")}>
              <Row label="Tạm tính" value={vnd(p.subtotal)} />
              {p.combo && <Row label={`Combo: ${p.combo.name}`} value={`-${vnd(p.combo.amount)}`} green />}
              {p.voucher && <Row label={`Mã ${p.voucher.code}`} value={`-${vnd(p.voucher.amount)}`} green />}
              {p.prepaid.applied && <Row label={`Ưu đãi CK trước ${p.prepaid.percent}%`} value={`-${vnd(p.prepaid.amount)}`} green />}
              {p.xuDiscount > 0 && <Row label={`Dùng ${p.xuUsed.toLocaleString("vi-VN")} xu`} value={`-${vnd(p.xuDiscount)}`} green />}
              {p.addons.map((a) => <Row key={a.id} label={<>{a.name} <span className="rounded bg-brand-50 px-1 text-[11px] font-semibold text-brand-600">Mua kèm</span></>} value={vnd(a.price)} />)}
              <Row
                label={<span className="flex items-center gap-1.5">Phí ship {recalculating && <Loader2 className="size-3 animate-spin text-black/60" />}</span>}
                value={p.shippingPending ? <span className="font-normal text-black/60">Chọn địa chỉ để tính</span> : p.shipping ? vnd(p.shipping) : <span className="text-mint-600">Miễn phí 🎉</span>}
              />
              <div className="mt-1 flex items-baseline justify-between border-t border-black/5 pt-3">
                <dt className="font-semibold">Tổng cộng<span className="block text-xs font-normal text-black/65">Đã bao gồm thuế{p.shippingPending ? ", chưa gồm ship" : ""}</span></dt>
                <dd className="font-display text-2xl font-extrabold text-brand-600">{vnd(p.total)}</dd>
              </div>
              {payment !== "cod" && (
                <div className="rounded-xl bg-black/[.03] p-3">
                  <Row label={<b>Chuyển khoản ngay</b>} value={<b className="text-ink">{vnd(p.payNow)}</b>} />
                  {p.payLater > 0 && <Row label="Trả khi nhận hàng" value={vnd(p.payLater)} />}
                </div>
              )}
            </dl>
            {d.estimate && (
              <p className="mt-3 flex items-center gap-2 rounded-xl bg-mint-100/70 px-3 py-2 text-sm text-mint-600">
                <Truck className="size-4 shrink-0" /> Dự kiến nhận quà: <b>{d.estimate.from} – {d.estimate.to}</b>
              </p>
            )}

            {/* Đồng ý */}
            <div className="mt-4 grid gap-2 text-sm">
              <label id="f-agree" className="flex items-start gap-2">
                <input type="checkbox" name="agree" value="1" required className="mt-0.5 size-4 accent-brand-500" />
                <span>Tôi đã xem kỹ <b>bản xem trước</b> và đồng ý với <Link to="/policy/doi-tra" target="_blank" className="text-brand-600 underline">điều khoản</Link> & <Link to="/policy/bao-mat" target="_blank" className="text-brand-600 underline">các chính sách</Link> của {brand.name}. *</span>
              </label>
              {err("agree")}
              <label className="flex items-start gap-2 text-black/80">
                <input type="checkbox" name="consent_media" value="1" className="mt-0.5 size-4 accent-brand-500" />
                <span>Cho phép {brand.name} dùng hình ảnh đơn hàng để truyền thông, quảng cáo (không bắt buộc)</span>
              </label>
              <label className="flex items-start gap-2 text-black/80">
                <input type="checkbox" name="consent_marketing" value="1" className="mt-0.5 size-4 accent-brand-500" />
                <span>Nhận email ưu đãi và gợi ý quà theo dịp từ {brand.name} (huỷ bất cứ lúc nào)</span>
              </label>
            </div>
            {d.turnstileKey && <div id="f-captcha" className="mt-3"><Turnstile siteKey={d.turnstileKey} />{err("captcha")}</div>}
            {err("form")}

            <button type="button" onClick={openReview} disabled={busy} className="btn-primary mt-4 hidden w-full !py-3 text-base lg:flex">
              {busy && <Loader2 className="size-4 animate-spin" />} Đặt hàng · {vnd(p.total)}
            </button>
          </div>
        </aside>

        {/* Thanh dưới cùng trên mobile */}
        <div className="fixed inset-x-0 bottom-0 z-40 border-t border-black/10 bg-white/95 px-4 pt-3 pb-[max(.75rem,env(safe-area-inset-bottom))] shadow-[0_-4px_20px_rgba(0,0,0,.06)] backdrop-blur lg:hidden">
          <div className="flex items-center gap-3">
            <div className="min-w-0 flex-1 leading-tight">
              <div className="text-xs text-black/65">{payment === "deposit" ? `Chuyển trước ${cfg.depositPercent}%` : "Tổng cộng"}</div>
              <div className="font-display text-xl font-extrabold text-brand-600">{vnd(payment === "deposit" ? p.payNow : p.total)}</div>
            </div>
            <button type="button" onClick={openReview} disabled={busy} className="btn-primary !px-6 !py-3 text-base whitespace-nowrap">
              {busy && <Loader2 className="size-4 animate-spin" />} Đặt hàng
            </button>
          </div>
        </div>

        {/* Xem lại trước khi đặt */}
        {review && (
          <Modal onClose={() => setReview(false)} title="Xác nhận đơn hàng">
            <dl className="grid gap-3 px-5 py-4 text-sm">
              <ReviewRow label="Người nhận" value={`${name} · ${phone}`} />
              <ReviewRow label="Địa chỉ" value={`${street}, ${ward}, ${province}`} />
              <ReviewRow label="Thanh toán" value={payLabel} />
              <ReviewRow label="Tổng cộng" value={vnd(p.total)} strong />
              {payment !== "cod" && <ReviewRow label="Chuyển khoản ngay" value={vnd(p.payNow)} strong />}
              {p.payLater > 0 && <ReviewRow label="Trả khi nhận hàng" value={vnd(p.payLater)} />}
            </dl>
            {payment !== "cod" && <p className="mx-5 rounded-xl bg-amber-50 px-3 py-2 text-xs text-amber-800">Sau khi đặt, bạn sẽ thấy mã QR để chuyển khoản. Đơn được xác nhận tự động khi shop nhận tiền.</p>}
            <div className="mt-4 flex gap-3 border-t border-black/5 px-5 py-4">
              <button type="button" onClick={() => setReview(false)} className="btn-outline shrink-0">Xem lại</button>
              <button type="submit" form="checkout" disabled={busy} className="btn-primary flex-1 whitespace-nowrap">
                {busy ? <><Loader2 className="size-4 animate-spin" /> Đang đặt hàng...</> : "Xác nhận đặt hàng"}
              </button>
            </div>
          </Modal>
        )}
      </Form>

      {offerPopup && (
        <Modal onClose={() => setOfferPopup(false)} title="Ưu đãi chuyển khoản trước 💸">
          <div className="px-5 py-4 text-sm">
            <p>Chuyển khoản toàn bộ ngay hôm nay để được giảm <b>{p.prepaid.percent}%</b>{cfg.prepaidOffer.maxAmount ? <> (tối đa {vnd(cfg.prepaidOffer.maxAmount)})</> : null}.</p>
            <p className="mt-2 font-semibold text-mint-600">Đơn của bạn được giảm {vnd(d.pricing.prepaid.amount || p.prepaid.amount)}</p>
            <button type="button" onClick={() => { setPayment("bank"); setOfferPopup(false); }} className="btn-primary mt-4 w-full">Áp dụng ngay</button>
            <button type="button" onClick={() => setOfferPopup(false)} className="mt-2 w-full text-xs text-black/65 underline">Để sau</button>
          </div>
        </Modal>
      )}

      {couponOpen && (
        <CouponPicker
          onClose={() => setCouponOpen(false)}
          vouchers={d.vouchers}
          current={d.voucher}
          fetcher={voucherFx}
        />
      )}

      {lightbox && (
        <div className="fixed inset-0 z-[60] grid place-items-center bg-black/80 p-4" onClick={() => setLightbox(null)} role="dialog" aria-label="Ảnh lớn">
          <img src={lightbox} alt="" className="max-h-[85vh] max-w-full rounded-2xl bg-white object-contain" />
          <button type="button" className="absolute top-4 right-4 rounded-full bg-white/90 p-2" aria-label="Đóng"><X className="size-5" /></button>
        </div>
      )}
    </div>
  );
}

/* ---------------- pieces ---------------- */

function xuSteps(min: number, max: number) {
  const steps = new Set<number>([min, max]);
  const step = max - min > 2000 ? 500 : 100;
  for (let n = Math.ceil(min / step) * step; n < max; n += step) steps.add(n);
  return [...steps].filter((n) => n >= min && n <= max).sort((a, b) => a - b);
}

function PayOption({
  value, current, onChange, icon, title, desc, badge, badgeClass, disabled,
}: {
  value: PaymentMethod; current: PaymentMethod; onChange: (v: PaymentMethod) => void; icon: React.ReactNode;
  title: string; desc: React.ReactNode; badge?: string; badgeClass?: string; disabled?: boolean;
}) {
  const on = current === value && !disabled;
  return (
    <label className={cn("flex items-start gap-3 rounded-2xl p-4 ring-1 transition", disabled ? "cursor-not-allowed bg-black/[.02] ring-black/5" : "cursor-pointer", on ? "bg-brand-50 ring-2 ring-brand-500" : !disabled && "ring-black/10 hover:ring-brand-300")}>
      <input type="radio" name="_payment" checked={on} disabled={disabled} onChange={() => onChange(value)} className="mt-1 accent-brand-500" />
      <span className={cn("grid size-9 shrink-0 place-items-center rounded-xl", disabled ? "bg-black/5 text-black/50" : "bg-white text-brand-500 ring-1 ring-black/5")}>{icon}</span>
      <span className="min-w-0 flex-1">
        <span className="flex flex-wrap items-center gap-2">
          <span className={cn("text-sm font-semibold", disabled && "text-black/60")}>{title}</span>
          {badge && <span className={cn("rounded-full px-2 py-0.5 text-[11px] font-bold", badgeClass || "bg-brand-500 text-ink")}>{badge}</span>}
        </span>
        <span className="mt-0.5 block text-xs text-black/70">{desc}</span>
      </span>
      {on && <Check className="size-5 shrink-0 text-brand-500" />}
    </label>
  );
}

function Row({ label, value, green }: { label: React.ReactNode; value: React.ReactNode; green?: boolean }) {
  return (
    <div className="flex justify-between gap-3">
      <dt className="text-black/75">{label}</dt>
      <dd className={cn("text-right font-semibold", green && "text-mint-600")}>{value}</dd>
    </div>
  );
}

function ReviewRow({ label, value, strong }: { label: string; value: string; strong?: boolean }) {
  return (
    <div className="grid grid-cols-[110px_1fr] gap-2">
      <dt className="text-black/65">{label}</dt>
      <dd className={cn("break-words", strong && "font-bold text-brand-600")}>{value}</dd>
    </div>
  );
}

function Modal({ title, onClose, children }: { title: string; onClose: () => void; children: React.ReactNode }) {
  useEffect(() => {
    const k = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    document.addEventListener("keydown", k);
    const prev = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => { document.removeEventListener("keydown", k); document.body.style.overflow = prev; };
  }, [onClose]);
  return (
    <div className="fixed inset-0 z-[60] flex items-end justify-center bg-black/50 sm:items-center sm:p-4" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div role="dialog" aria-modal="true" aria-label={title} className="max-h-[90dvh] w-full max-w-md overflow-y-auto rounded-t-3xl bg-white shadow-2xl sm:rounded-3xl motion-safe:animate-pop">
        <div className="flex items-center justify-between border-b border-black/5 px-5 py-4">
          <h3 className="font-display text-lg font-bold">{title}</h3>
          <button type="button" onClick={onClose} aria-label="Đóng" className="rounded-full p-1 hover:bg-black/5"><X className="size-5" /></button>
        </div>
        {children}
      </div>
    </div>
  );
}

function CouponPicker({
  onClose, vouchers, current, fetcher,
}: {
  onClose: () => void;
  vouchers: LoaderData["vouchers"];
  current: string | null;
  fetcher: ReturnType<typeof useFetcher<{ voucherError: string | null; voucherOk: boolean }>>;
}) {
  const [code, setCode] = useState("");
  const submit = (c: string | null) =>
    fetcher.submit(c ? { intent: "voucher", code: c } : { intent: "clear-voucher" }, { method: "post", action: "/checkout" });
  useEffect(() => {
    if (fetcher.state === "idle" && fetcher.data?.voucherOk) onClose();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fetcher.state, fetcher.data]);
  const busy = fetcher.state !== "idle";
  return (
    <Modal onClose={onClose} title="Mã giảm giá">
      <div className="px-5 py-4">
        <div className="flex gap-2">
          <input value={code} onChange={(e) => setCode(e.target.value.toUpperCase())} onKeyDown={(e) => e.key === "Enter" && (e.preventDefault(), code && submit(code))}
            placeholder="Nhập mã giảm giá" aria-label="Nhập mã giảm giá" className="input uppercase" />
          <button type="button" disabled={!code || busy} onClick={() => submit(code)} className="btn-dark shrink-0">{busy ? "Đang áp…" : "Áp dụng"}</button>
        </div>
        {fetcher.data?.voucherError && <p className="mt-2 text-xs text-red-600">{fetcher.data.voucherError}</p>}
        {current && (
          <button type="button" onClick={() => submit(null)} className="mt-3 text-xs text-red-600 underline">Bỏ mã {current}</button>
        )}
        <ul className="mt-4 grid gap-2">
          {!vouchers.length && <li className="text-sm text-black/65">Hiện chưa có mã nào đang chạy.</li>}
          {vouchers.map((v) => {
            const ok = v.shortfall === 0;
            return (
              <li key={v.code} className={cn("flex items-center gap-3 rounded-2xl border-2 border-dashed p-3", ok ? "border-brand-300 bg-brand-50/50" : "border-black/10 opacity-70")}>
                <span className="grid size-10 shrink-0 place-items-center rounded-xl bg-brand-500 text-white"><Tag className="size-4" /></span>
                <div className="min-w-0 flex-1 text-sm">
                  <div className="font-mono font-bold">{v.code}</div>
                  <div className="text-xs text-black/75">{v.label} · {v.minOrder ? `Đơn từ ${vnd(v.minOrder)}` : "Không yêu cầu đơn tối thiểu"}</div>
                  <div className={cn("text-xs font-semibold", ok ? "text-mint-600" : "text-amber-600")}>{ok ? `giảm ${vnd(v.discount)}` : `mua thêm ${vnd(v.shortfall)} để dùng`}</div>
                </div>
                {current === v.code ? (
                  <span className="text-xs font-semibold text-mint-600">Đang dùng</span>
                ) : (
                  <button type="button" disabled={!ok || busy} onClick={() => submit(v.code)} className="btn-primary !px-3 !py-1.5 text-xs">Dùng</button>
                )}
              </li>
            );
          })}
        </ul>
      </div>
    </Modal>
  );
}

const TABS = [
  { id: "dia-chi", label: "Địa chỉ" },
  { id: "thanh-toan", label: "Thanh toán" },
  { id: "don-hang", label: "Đơn hàng" },
];

/** Thanh mục dính trên mobile: Địa chỉ · Thanh toán · Đơn hàng */
function MobileTabs() {
  const [active, setActive] = useState(TABS[0].id);
  useEffect(() => {
    const els = TABS.map((t) => document.getElementById(t.id)).filter(Boolean) as HTMLElement[];
    const io = new IntersectionObserver(
      (entries) => {
        const vis = entries.filter((e) => e.isIntersecting).sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top)[0];
        if (vis) setActive(vis.target.id);
      },
      { rootMargin: "-140px 0px -55% 0px" },
    );
    els.forEach((e) => io.observe(e));
    return () => io.disconnect();
  }, []);
  return (
    <nav aria-label="Các mục thanh toán" className="sticky top-[var(--header-h)] z-20 -mx-4 mb-4 flex gap-1 border-b border-black/5 bg-white/95 px-4 py-2 backdrop-blur sm:-mx-6 sm:px-6 lg:hidden">
      {TABS.map((t, i) => (
        <a key={t.id} href={`#${t.id}`} className={cn("flex flex-1 items-center justify-center gap-1.5 rounded-full py-1.5 text-sm font-semibold transition", active === t.id ? "bg-ink text-white" : "text-black/65")}>
          <span className={cn("grid size-5 place-items-center rounded-full text-[11px]", active === t.id ? "bg-white text-ink" : "bg-black/10")}>{i + 1}</span>
          {t.label}
        </a>
      ))}
    </nav>
  );
}

declare global {
  interface Window {
    turnstile?: { render: (el: HTMLElement, o: { sitekey: string; language?: string }) => string; remove: (id: string) => void };
  }
}

function Turnstile({ siteKey }: { siteKey: string }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    let id: string | undefined;
    const render = () => { if (ref.current && window.turnstile && !id) id = window.turnstile.render(ref.current, { sitekey: siteKey, language: "vi" }); };
    if (window.turnstile) render();
    else {
      const src = "https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit";
      let s = document.querySelector<HTMLScriptElement>(`script[src="${src}"]`);
      if (!s) { s = document.createElement("script"); s.src = src; s.async = true; document.head.appendChild(s); }
      s.addEventListener("load", render);
    }
    return () => { if (id) window.turnstile?.remove(id); };
  }, [siteKey]);
  return <div ref={ref} />;
}
