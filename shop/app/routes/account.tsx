import { data, Form, Link, redirect, useNavigation } from "react-router";
import { useEffect, useState } from "react";
import { Coins, LogOut, MapPin, Package, Pencil, Plus, Star, Trash2 } from "lucide-react";
import { deleteAddress, listAddresses, readAddress, saveAddress, setDefaultAddress, validateAddress, type Address } from "~/lib/addresses.server";
import { ProvinceWardFields } from "~/components/address-fields";
import type { Route } from "./+types/account";
import { all, run } from "~/lib/db.server";
import { getBrand, type OrderRow } from "~/lib/models.server";
import { orderStatusLabel } from "~/lib/shared";
import { getCustomer } from "~/lib/session.server";
import { Breadcrumb } from "~/components/breadcrumb";
import { formatDate, vnd } from "~/lib/format";
import { TwoTone } from "~/components/two-tone";

export const meta: Route.MetaFunction = () => [{ title: "Tài khoản" }, { name: "robots", content: "noindex" }];

export async function loader({ request }: Route.LoaderArgs) {
  const customer = await getCustomer(request);
  if (!customer) throw redirect("/login?next=/account");
  return {
    customer,
    orders: all<OrderRow>("SELECT * FROM orders WHERE customer_id = ? ORDER BY id DESC LIMIT 50", customer.id),
    xuLog: all<{ delta: number; reason: string; created_at: string }>("SELECT delta, reason, created_at FROM xu_log WHERE customer_id = ? ORDER BY id DESC LIMIT 30", customer.id),
    xuValue: getBrand().xuValue,
    addresses: listAddresses(customer.id),
  };
}

export async function action({ request }: Route.ActionArgs) {
  const customer = await getCustomer(request);
  if (!customer) throw redirect("/login");
  const form = await request.formData();
  const intent = form.get("intent");
  const id = Number(form.get("id")) || undefined;
  if (intent === "addr-save") {
    const a = readAddress(form);
    const errors = validateAddress(a);
    if (Object.keys(errors).length) return data({ addrErrors: errors }, { status: 400 });
    if (!saveAddress(customer.id, a, { id, makeDefault: form.get("is_default") === "1" })) return data({ addrErrors: { name: "Sổ địa chỉ tối đa 20 địa chỉ" } }, { status: 400 });
    return { addrSaved: Date.now() };
  }
  if (intent === "addr-delete" && id) { deleteAddress(customer.id, id); return { ok: true }; }
  if (intent === "addr-default" && id) { setDefaultAddress(customer.id, id); return { ok: true }; }
  run("UPDATE customers SET name = ? WHERE id = ?", String(form.get("name") || "").trim().slice(0, 80), customer.id);
  return { ok: true };
}

export default function Account({ loaderData, actionData }: Route.ComponentProps) {
  const { customer, orders, xuLog, xuValue, addresses } = loaderData;
  return (
    <div className="container-x">
      <Breadcrumb items={[{ label: "Tài khoản" }]} />
      <div className="grid gap-6 lg:grid-cols-[320px_1fr]">
        <aside className="grid h-fit gap-4">
          <div className="card p-5">
            <div className="text-sm text-black/50">Xin chào</div>
            <Form method="post" className="mt-1 flex gap-2">
              <input name="name" defaultValue={customer.name} placeholder="Tên của bạn" className="input" />
              <button className="btn-dark !px-3">Lưu</button>
            </Form>
            <div className="mt-2 text-sm text-black/60">{customer.phone}</div>
            <Form method="post" action="/logout" className="mt-4">
              <button className="btn-ghost !px-0 text-red-600"><LogOut className="size-4" /> Đăng xuất</button>
            </Form>
          </div>
          <div className="rounded-3xl bg-gradient-to-br from-amber-300 to-amber-500 p-5 text-ink">
            <div className="flex items-center gap-2 font-semibold"><Coins /> Xu của bạn</div>
            <div className="mt-1 font-display text-4xl font-extrabold">{customer.xu}</div>
            <div className="text-sm">≈ {vnd(customer.xu * xuValue)} khi thanh toán</div>
          </div>
          <div className="card p-5">
            <h3 className="mb-2 font-semibold">Lịch sử xu</h3>
            {!xuLog.length && <p className="text-sm text-black/50">Chưa có giao dịch xu.</p>}
            <ul className="grid gap-1.5 text-sm">
              {xuLog.map((x, i) => (
                <li key={i} className="flex justify-between gap-2">
                  <span className="text-black/60">{x.reason}<br /><span className="text-xs">{formatDate(x.created_at)}</span></span>
                  <b className={x.delta > 0 ? "text-mint-600" : "text-red-600"}>{x.delta > 0 ? "+" : ""}{x.delta}</b>
                </li>
              ))}
            </ul>
          </div>
        </aside>
        <section>
          <AddressBook addresses={addresses} actionData={actionData as any} />
          <h1 className="section-title mb-4"><TwoTone text="Đơn hàng của bạn" /></h1>
          {!orders.length && <p className="text-black/50">Bạn chưa có đơn hàng nào. <Link to="/products" className="text-brand-600 underline">Mua sắm ngay</Link></p>}
          <div className="grid gap-3">
            {orders.map((o) => (
              <Link key={o.id} to={`/order/${o.code}`} className="flex items-center gap-4 rounded-2xl bg-white p-4 ring-1 ring-black/5 hover:ring-brand-300">
                <Package className="size-8 text-brand-500" />
                <div className="flex-1">
                  <div className="font-semibold">{o.code}</div>
                  <div className="text-xs text-black/50">{formatDate(o.created_at)} · {JSON.parse(o.items).length} sản phẩm</div>
                </div>
                <div className="text-right">
                  <div className="font-bold text-brand-600">{vnd(o.total)}</div>
                  <div className="text-xs">{orderStatusLabel[o.status]}</div>
                </div>
              </Link>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}

function AddressBook({ addresses, actionData }: { addresses: Address[]; actionData?: { addrErrors?: Record<string, string>; addrSaved?: number } }) {
  const [editing, setEditing] = useState<Address | "new" | null>(null);
  const [province, setProvince] = useState("");
  const [ward, setWard] = useState("");
  const nav = useNavigation();
  useEffect(() => { if (actionData?.addrSaved) setEditing(null); }, [actionData?.addrSaved]);
  const open = (a: Address | "new") => {
    setEditing(a);
    setProvince(a === "new" ? "" : a.province);
    setWard(a === "new" ? "" : a.ward);
  };
  const errors = actionData?.addrErrors;
  const cur = editing && editing !== "new" ? editing : null;
  return (
    <div className="card mb-8 p-5">
      <div className="mb-3 flex items-center justify-between gap-2">
        <h2 className="flex items-center gap-2 text-lg font-bold"><MapPin className="size-5 text-brand-500" /> Sổ địa chỉ</h2>
        {!editing && <button type="button" onClick={() => open("new")} className="btn-outline !py-1.5 text-sm"><Plus className="size-4" /> Thêm địa chỉ mới</button>}
      </div>
      {!addresses.length && !editing && <p className="text-sm text-black/50">Chưa có địa chỉ nào. Địa chỉ bạn lưu khi thanh toán sẽ hiện ở đây.</p>}
      {!editing && (
        <ul className="grid gap-2">
          {addresses.map((a) => (
            <li key={a.id} className="flex flex-wrap items-start gap-3 rounded-2xl p-3 ring-1 ring-black/5">
              <div className="min-w-0 flex-1 text-sm">
                <div className="font-semibold">{a.name} · {a.phone} {a.is_default ? <span className="ml-1 rounded-full bg-brand-50 px-2 py-0.5 text-[11px] font-bold text-brand-600">Mặc định</span> : null}</div>
                <div className="text-black/60">{a.address}, {a.ward}, {a.province}</div>
              </div>
              <div className="flex gap-1">
                {!a.is_default && (
                  <Form method="post"><input type="hidden" name="id" value={a.id} /><button name="intent" value="addr-default" className="btn-ghost !p-2" title="Đặt làm mặc định" aria-label="Đặt làm mặc định"><Star className="size-4" /></button></Form>
                )}
                <button type="button" onClick={() => open(a)} className="btn-ghost !p-2" title="Sửa địa chỉ" aria-label="Sửa địa chỉ"><Pencil className="size-4" /></button>
                <Form method="post" onSubmit={(e) => { if (!confirm("Xoá địa chỉ này?")) e.preventDefault(); }}>
                  <input type="hidden" name="id" value={a.id} />
                  <button name="intent" value="addr-delete" className="btn-ghost !p-2 text-red-600" title="Xoá" aria-label="Xoá địa chỉ"><Trash2 className="size-4" /></button>
                </Form>
              </div>
            </li>
          ))}
        </ul>
      )}
      {editing && (
        <Form method="post" className="grid gap-3 sm:grid-cols-2">
          <input type="hidden" name="intent" value="addr-save" />
          {cur && <input type="hidden" name="id" value={cur.id} />}
          <h3 className="font-semibold sm:col-span-2">{cur ? "Sửa địa chỉ" : "Thêm địa chỉ mới"}</h3>
          <div><label className="label">Họ và tên *</label><input name="name" defaultValue={cur?.name} required className="input" />{errors?.name && <p className="mt-1 text-xs text-red-600">{errors.name}</p>}</div>
          <div><label className="label">Số điện thoại *</label><input name="phone" defaultValue={cur?.phone} required inputMode="tel" className="input" />{errors?.phone && <p className="mt-1 text-xs text-red-600">{errors.phone}</p>}</div>
          <ProvinceWardFields province={province} ward={ward} onProvince={setProvince} onWard={setWard} errors={errors} prefix="" />
          <div className="sm:col-span-2"><label className="label">Địa chỉ chi tiết (số nhà, tên đường) *</label><input name="address" defaultValue={cur?.address} required className="input" />{errors?.address && <p className="mt-1 text-xs text-red-600">{errors.address}</p>}</div>
          <label className="flex items-center gap-2 text-sm sm:col-span-2"><input type="checkbox" name="is_default" value="1" defaultChecked={!!cur?.is_default} className="size-4 accent-brand-500" /> Đặt làm địa chỉ mặc định</label>
          <div className="flex gap-2 sm:col-span-2">
            <button className="btn-primary" disabled={nav.state !== "idle"}>{nav.state !== "idle" ? "Đang lưu..." : cur ? "Lưu thay đổi" : "Thêm địa chỉ"}</button>
            <button type="button" onClick={() => setEditing(null)} className="btn-ghost">Huỷ</button>
          </div>
        </Form>
      )}
    </div>
  );
}
