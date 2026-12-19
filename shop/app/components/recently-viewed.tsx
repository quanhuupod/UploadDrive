import { useEffect } from "react";
import { useFetcher } from "react-router";
import type { Product } from "~/lib/models.server";
import { ProductRow } from "./product-card";
import { RECENT_KEY, useLocalList } from "./local-list";
import { TwoTone } from "~/components/two-tone";

export function RecentlyViewed({ excludeId }: { excludeId?: number }) {
  const { ids } = useLocalList(RECENT_KEY, 20);
  const fetcher = useFetcher<{ products: Product[] }>();
  const want = ids.filter((i) => i !== excludeId).slice(0, 12);
  const key = want.join(",");
  useEffect(() => {
    if (key) fetcher.load(`/wishlist?ids=${key}`);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);
  const items = fetcher.data?.products ?? [];
  if (!key || !items.length) return null;
  const order = new Map(want.map((id, i) => [id, i]));
  return (
    <section className="mt-12">
      <h2 className="section-title mb-4"><TwoTone text="Bạn đã xem gần đây" /></h2>
      <ProductRow items={[...items].sort((a, b) => (order.get(a.id) ?? 0) - (order.get(b.id) ?? 0))} />
    </section>
  );
}
