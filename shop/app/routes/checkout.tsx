import { Form, Link, redirect, useNavigation } from "react-router";
import { useState } from "react";
import { Banknote, Coins, Landmark, Loader2 } from "lucide-react";
import type { Route } from "./+types/checkout";
import { getBrand, priceCart } from "~/lib/models.server";
import { commit, getCart, getCustomer, saveCart } from "~/lib/session.server";
import { createOrder } from "~/lib/orders.server";
import { PROVINCES } from "~/lib/provinces";
import { Breadcrumb } from "~/components/breadcrumb";
import { Summary } from "~/components/order-summary";
import { cn, productImage, vnd } from "~/lib/format";

export const meta: Route.MetaFunction = () => [{ title: "Đặt hàng" }, { name: "robots", content: "noindex" }];

export async function loader({ request }: Route.LoaderArgs) {
  const [cart, customer] = await Promise.all([getCart(request), getCustomer(request)]);
  if (!cart.items.length) throw redirect("/cart");
  const useXu = new URL(request.url).searchParams.get("xu") === "1";
  const pricing = priceCart(cart.items, { voucher: cart.voucher, xu: useXu ? customer?.xu : 0, xuBalance: customer?.xu });
  return { pricing, voucher: cart.voucher, customer, useXu, brand: getBrand() };
}

const PHONE_RE = /^(0|\+84)(3|5|7|8|9)\d{8}$/;

export async function action({ request }: Route.ActionArgs) {
  const form = await request.formData();
  const [cart, customer] = await Promise.all([getCart(request), getCustomer(request)]);
  if (!cart.items.length) throw redirect("/cart");
  const s = (k: string, max = 200) => String(form.get(k) || "").trim().slice(0, max);
  const input = {
    name: s("name", 80),
    phone: s("phone", 15).replace(/[\s.-]/g, ""),
    email: s("email", 120),
    address: s("address", 300),
    province: s("province", 60),
    note: s("note", 500),
    payment: (form.get("payment") === "bank" ? "bank" : "cod") as "cod" | "bank",
    customerId: customer?.id ?? null,
  };
  const errors: Record<string, string> = {};
  if (input.name.length < 2) errors.name = "Vui lòng nhập họ tên";
  if (!PHONE_RE.test(input.phone)) errors.phone = "Số điện thoại không hợp lệ";
  if (input.address.length < 5) errors.address = "Vui lòng nhập địa chỉ cụ thể";
  if (!PROVINCES.includes(input.province)) errors.province = "Chọn tỉnh/thành phố";
  if (input.email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(input.email)) errors.email = "Email không hợp lệ";
  if (Object.keys(errors).length) return { errors };

  const useXu = form.get("use_xu") === "1";
  const pricing = priceCart(cart.items, { voucher: cart.voucher, xu: useXu ? customer?.xu : 0, xuBalance: customer?.xu });
  if (!pricing.lines.length) throw redirect("/cart");
  const code = createOrder(input, pricing);

  saveCart(cart.session, [], null);
  const recent = ((cart.session.get("orders") as string[] | undefined) || []).slice(0, 19);
  cart.session.set("orders", [code, ...recent]);
  throw redirect(`/order/${code}?new=1`, { headers: { "Set-Cookie": await commit(cart.session) } });
}

export default function Checkout({ loaderData, actionData }: Route.ComponentProps) {
  const { pricing, voucher, customer, useXu, brand } = loaderData;
  const errors = (actionData as any)?.errors as Record<string, string> | undefined;
  const nav = useNavigation();
  const [payment, setPayment] = useState<"cod" | "bank">("cod");
  const busy = nav.state === "submitting";
  const err = (k: string) => errors?.[k] && <p className="mt-1 text-xs text-red-600">{errors[k]}</p>;
  return (
    <div className="container-x">
      <Breadcrumb items={[{ label: "Giỏ hàng", to: "/cart" }, { label: "Đặt hàng" }]} />
      <h1 className="section-title mb-6">Thông tin đặt hàng</h1>
      <div className="grid gap-6 lg:grid-cols-[1fr_380px]">
        <Form method="post" id="checkout" className="grid gap-5">
          <div className="card grid gap-4 p-5 sm:grid-cols-2">
            <h2 className="font-bold sm:col-span-2">Người nhận</h2>
            {!customer && (
              <p className="rounded-xl bg-brand-50 px-3 py-2 text-sm sm:col-span-2">
                <Link to="/login?next=/checkout" className="font-semibold text-brand-600 underline">Đăng nhập</Link> để tích xu cho mỗi đơn hàng.
              </p>
            )}
            <div><label className="label">Họ tên *</label><input name="name" defaultValue={customer?.name} className="input" autoComplete="name" />{err("name")}</div>
            <div><label className="label">Số điện thoại *</label><input name="phone" defaultValue={customer?.phone} className="input" inputMode="tel" autoComplete="tel" />{err("phone")}</div>
            <div className="sm:col-span-2"><label className="label">Email (không bắt buộc)</label><input name="email" type="email" className="input" autoComplete="email" />{err("email")}</div>
            <div>
              <label className="label">Tỉnh / Thành phố *</label>
              <select name="province" className="input" defaultValue="">
                <option value="" disabled>Chọn tỉnh/thành</option>
                {PROVINCES.map((p) => <option key={p}>{p}</option>)}
              </select>{err("province")}
            </div>
            <div><label className="label">Địa chỉ *</label><input name="address" placeholder="Số nhà, đường, phường/xã" className="input" autoComplete="street-address" />{err("address")}</div>
            <div className="sm:col-span-2"><label className="label">Ghi chú</label><textarea name="note" rows={2} placeholder="Ví dụ: giao giờ hành chính, gói quà kín..." className="input" /></div>
          </div>

          <div className="card grid gap-3 p-5">
            <h2 className="font-bold">Thanh toán</h2>
            {[
              { v: "cod", icon: Banknote, t: "Thanh toán khi nhận hàng (COD)", d: "Trả tiền mặt cho shipper khi nhận quà" },
              { v: "bank", icon: Landmark, t: "Chuyển khoản ngân hàng (quét QR)", d: `Xác nhận tự động — ${brand.bank.code}` },
            ].map(({ v, icon: Icon, t, d }) => (
              <label key={v} className={cn("flex cursor-pointer items-center gap-3 rounded-2xl p-4 ring-1", payment === v ? "bg-brand-50 ring-2 ring-brand-500" : "ring-black/10")}>
                <input type="radio" name="payment" value={v} checked={payment === v} onChange={() => setPayment(v as any)} className="accent-brand-500" />
                <Icon className="size-5 text-brand-500" />
                <div><div className="text-sm font-semibold">{t}</div><div className="text-xs text-black/50">{d}</div></div>
              </label>
            ))}
            {customer && customer.xu > 0 && (
              <Link to={useXu ? "/checkout" : "/checkout?xu=1"} preventScrollReset replace className={cn("flex items-center gap-3 rounded-2xl p-4 ring-1", useXu ? "bg-amber-50 ring-2 ring-amber-400" : "ring-black/10")}>
                <Coins className="size-5 text-amber-500" />
                <div className="flex-1 text-sm"><b>Dùng xu</b> — bạn có {customer.xu} xu (1 xu = {vnd(brand.xuValue)})</div>
                <span className={cn("h-6 w-10 rounded-full p-0.5 transition", useXu ? "bg-amber-400" : "bg-black/15")}>
                  <span className={cn("block size-5 rounded-full bg-white transition", useXu && "translate-x-4")} />
                </span>
              </Link>
            )}
            <input type="hidden" name="use_xu" value={useXu ? "1" : "0"} />
          </div>
        </Form>

        <Summary pricing={pricing} voucher={voucher} error={pricing.voucherError}>
          <div className="mt-4 grid max-h-64 gap-2 overflow-y-auto">
            {pricing.lines.map((l) => (
              <div key={l.key} className="flex items-center gap-2 text-sm">
                <img src={l.design || productImage(l.product.images)} alt="" className="size-12 rounded-lg object-cover" />
                <div className="min-w-0 flex-1"><div className="truncate">{l.product.name}</div><div className="text-xs text-black/50">x{l.qty}</div></div>
                <div className="font-medium">{vnd(l.lineTotal)}</div>
              </div>
            ))}
          </div>
          <button form="checkout" className="btn-primary mt-4 w-full !py-3 text-base" disabled={busy}>
            {busy && <Loader2 className="size-4 animate-spin" />} Đặt hàng · {vnd(pricing.total)}
          </button>
          <p className="mt-2 text-center text-xs text-black/40">Bằng việc đặt hàng, bạn đồng ý với <Link to="/policy/doi-tra" className="underline">chính sách của shop</Link>.</p>
        </Summary>
      </div>
    </div>
  );
}

