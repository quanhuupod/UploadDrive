import { Clock, MapPin, Phone } from "lucide-react";
import type { Route } from "./+types/stores";
import { listStores } from "~/lib/models.server";
import { Breadcrumb } from "~/components/breadcrumb";
import { TwoTone } from "~/components/two-tone";

export const meta: Route.MetaFunction = () => [{ title: "Hệ thống cửa hàng" }];
export const loader = () => ({ stores: listStores() });

export default function Stores({ loaderData: { stores } }: Route.ComponentProps) {
  return (
    <div className="container-x">
      <Breadcrumb items={[{ label: "Cửa hàng" }]} />
      <h1 className="section-title mb-6"><TwoTone text="Hệ thống cửa hàng" /></h1>
      {!stores.length && <p className="text-black/50">Shop hiện chỉ bán online.</p>}
      <div className="grid gap-4 md:grid-cols-2">
        {stores.map((s) => (
          <div key={s.id} className="card overflow-hidden">
            {s.image && <img src={s.image} alt={s.name} className="aspect-[16/8] w-full object-cover" />}
            <div className="grid gap-2 p-5 text-sm">
              <h2 className="text-lg font-bold">{s.name}</h2>
              <div className="flex gap-2"><MapPin className="size-4 shrink-0 text-brand-500" />{s.address}</div>
              {s.phone && <div className="flex gap-2"><Phone className="size-4 text-brand-500" /><a href={`tel:${s.phone}`}>{s.phone}</a></div>}
              {s.hours && <div className="flex gap-2"><Clock className="size-4 text-brand-500" />{s.hours}</div>}
              {s.map_url && <a href={s.map_url} target="_blank" rel="noreferrer" className="btn-outline mt-2 w-fit">Chỉ đường</a>}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
