import { Link, useFetcher } from "react-router";
import { Heart } from "lucide-react";
import type { Route } from "./+types/community";
import { listPublicDesigns } from "~/lib/models.server";
import { Breadcrumb } from "~/components/breadcrumb";
import { cn } from "~/lib/format";
import { TwoTone } from "~/components/two-tone";

export const meta: Route.MetaFunction = () => [{ title: "Thiết kế từ cộng đồng" }];
export const loader = () => ({ designs: listPublicDesigns(60) });

export default function Community({ loaderData: { designs } }: Route.ComponentProps) {
  return (
    <div className="container-x">
      <Breadcrumb items={[{ label: "Cộng đồng" }]} />
      <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="section-title"><TwoTone text="Thiết kế từ cộng đồng" /></h1>
          <p className="text-black/75">Những mẫu khách tự làm trong Studio. Thả tim cho mẫu bạn thích!</p>
        </div>
        <Link to="/studio" className="btn-primary">Tự thiết kế</Link>
      </div>
      {!designs.length && <p className="py-16 text-center text-black/65">Chưa có thiết kế nào được chia sẻ.</p>}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
        {designs.map((d) => <Card key={d.id} d={d} />)}
      </div>
    </div>
  );
}

function Card({ d }: { d: Route.ComponentProps["loaderData"]["designs"][number] }) {
  const f = useFetcher<{ liked: boolean; likes: number }>();
  const likes = f.data?.likes ?? d.likes;
  const liked = f.data?.liked ?? false;
  return (
    <div className="overflow-hidden rounded-2xl bg-white ring-1 ring-black/5">
      <img src={d.image} alt={d.name || "Thiết kế"} loading="lazy" className="aspect-square w-full object-cover" />
      <div className="flex items-center gap-2 p-3">
        {d.product_slug ? <Link to={`/p/${d.product_slug}`} className="line-clamp-1 flex-1 text-xs text-black/75 hover:text-brand-600">{d.product_name}</Link> : <span className="flex-1" />}
        <f.Form method="post" action="/api/design-like">
          <input type="hidden" name="id" value={d.id} />
          <button className="flex items-center gap-1 text-sm" aria-label="Thích">
            <Heart className={cn("size-4", liked ? "fill-brand-500 text-brand-500" : "text-black/60")} />{likes}
          </button>
        </f.Form>
      </div>
    </div>
  );
}
