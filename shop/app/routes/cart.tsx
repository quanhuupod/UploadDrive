import { data, Link, useFetcher } from "react-router";
import { Minus, Plus, Trash2, Truck } from "lucide-react";
import { Summary } from "~/components/order-summary";
import type { Route } from "./+types/cart";
import { getBrand, priceCart, findVoucher } from "~/lib/models.server";
import { optionLabels } from "~/lib/template";
import { commit, getCart, saveCart } from "~/lib/session.server";
import { Breadcrumb } from "~/components/breadcrumb";
import { productImage, vnd } from "~/lib/format";

export const meta: Route.MetaFunction = () => [{ title: "Giỏ hàng" }, { name: "robots", content: "noindex" }];

export async function loader({ request }: Route.LoaderArgs) {
  const cart = await getCart(request);
  return { pricing: priceCart(cart.items, { voucher: cart.voucher }), voucher: cart.voucher, freeShipFrom: getBrand().freeShipFrom };
}

export async function action({ request }: Route.ActionArgs) {
  const form = await request.formData();
  const cart = await getCart(request);
  const intent = form.get("intent");
  const key = String(form.get("key") || "");
  let items = cart.items;
  let voucher = cart.voucher;
  let error: string | null = null;
  if (intent === "qty") {
    const qty = Math.min(99, Math.max(0, Number(form.get("qty")) || 0));
    items = qty ? items.map((i) => (i.key === key ? { ...i, qty } : i)) : items.filter((i) => i.key !== key);
  } else if (intent === "remove") {
    items = items.filter((i) => i.key !== key);
  } else if (intent === "voucher") {
    const code = String(form.get("code") || "").trim().toUpperCase();
    if (!code) voucher = null;
    else if (!findVoucher(code)) error = "Mã giảm giá không hợp lệ hoặc đã hết hạn";
    else voucher = code;
  } else if (intent === "clear-voucher") {
    voucher = null;
  }
  saveCart(cart.session, items, voucher);
  return data({ error }, { headers: { "Set-Cookie": await commit(cart.session) } });
}

export default function Cart({ loaderData, actionData }: Route.ComponentProps) {
  const { pricing, voucher, freeShipFrom } = loaderData;
  const remain = freeShipFrom - (pricing.subtotal - (pricing.combo?.amount || 0) - (pricing.voucher?.amount || 0));
  if (!pricing.lines.length)
    return (
      <div className="container-x py-20 text-center">
        <div className="text-6xl">🛍️</div>
        <h1 className="mt-4 text-2xl font-bold">Giỏ hàng đang trống</h1>
        <p className="mt-2 text-black/65">Chọn vài món quà xinh cho người thương nhé!</p>
        <Link to="/products" className="btn-primary mt-6">Mua sắm ngay</Link>
      </div>
    );
  return (
    <div className="container-x">
      <Breadcrumb items={[{ label: "Giỏ hàng" }]} />
      <h1 className="section-title mb-6">Giỏ hàng ({pricing.qty})</h1>
      <div className="grid gap-6 lg:grid-cols-[1fr_380px]">
        <div className="grid content-start gap-3">
          {remain > 0 ? (
            <div className="flex items-center gap-2 rounded-2xl bg-brand-50 px-4 py-3 text-sm">
              <Truck className="size-4 shrink-0 text-brand-500" /> <span>Mua thêm <b>{vnd(remain)}</b> để được miễn phí giao hàng</span>
            </div>
          ) : (
            <div className="flex items-center gap-2 rounded-2xl bg-mint-100 px-4 py-3 text-sm text-mint-600"><Truck className="size-4" /> Đơn của bạn được miễn phí giao hàng 🎉</div>
          )}
          {pricing.lines.map((l) => <Line key={l.key} l={l} />)}
        </div>
        <Summary pricing={pricing} voucher={voucher} error={actionData?.error ?? pricing.voucherError}>
          <Link to="/checkout" className="btn-primary mt-4 w-full !py-3 text-base">Tiến hành đặt hàng</Link>
          <Link to="/products" className="btn-ghost mt-1 w-full">Tiếp tục mua sắm</Link>
        </Summary>
      </div>
    </div>
  );
}

function Line({ l }: { l: Route.ComponentProps["loaderData"]["pricing"]["lines"][number] }) {
  const f = useFetcher();
  const pending = f.formData ? Number(f.formData.get("qty") ?? l.qty) : l.qty;
  const labels = Object.fromEntries(l.product.personalization.map((p) => [p.key, p]));
  const names = optionLabels(l.product);
  if (f.formData?.get("intent") === "remove" || pending === 0) return null;
  return (
    <div className="flex gap-3 rounded-2xl bg-white p-3 ring-1 ring-black/5">
      <Link to={`/p/${l.product.slug}`} className="size-24 shrink-0 overflow-hidden rounded-xl bg-brand-50">
        <img src={l.design || productImage(l.product.images)} alt="" className="size-full object-cover" />
      </Link>
      <div className="flex min-w-0 flex-1 flex-col">
        <Link to={`/p/${l.product.slug}`} className="line-clamp-2 font-semibold">{l.product.name}</Link>
        <dl className="mt-1 grid gap-0.5 text-xs text-black/75">
          {Object.entries(l.options).map(([k, v]) => (
            <div key={k} className="flex gap-1">
              <dt>{names[k] || k}:</dt>
              <dd className="min-w-0 font-semibold break-words text-ink">
                {labels[k]?.type === "image" || v.startsWith("/uploads/") ? <a href={v} target="_blank" rel="noreferrer" className="underline">xem ảnh</a> : labels[k]?.type === "color" ? <span className="inline-block size-3 rounded-full align-middle ring-1 ring-black/10" style={{ background: v }} /> : v}
              </dd>
            </div>
          ))}
          {l.design && <div>Có thiết kế riêng từ Studio</div>}
        </dl>
        <div className="mt-auto flex items-center justify-between pt-2">
          <f.Form method="post" className="flex items-center rounded-full ring-1 ring-black/10">
            <input type="hidden" name="key" value={l.key} />
            <input type="hidden" name="intent" value="qty" />
            <button name="qty" value={pending - 1} className="p-1.5" aria-label="Giảm"><Minus className="size-3.5" /></button>
            <span className="w-8 text-center text-sm font-semibold">{pending}</span>
            <button name="qty" value={pending + 1} className="p-1.5" aria-label="Tăng"><Plus className="size-3.5" /></button>
          </f.Form>
          <div className="text-right">
            <div className="font-bold text-brand-600">{vnd(l.unitPrice * pending)}</div>
            <f.Form method="post">
              <input type="hidden" name="key" value={l.key} />
              <button name="intent" value="remove" className="flex items-center gap-1 text-xs text-black/60 hover:text-red-600"><Trash2 className="size-3" /> Xoá</button>
            </f.Form>
          </div>
        </div>
      </div>
    </div>
  );
}
