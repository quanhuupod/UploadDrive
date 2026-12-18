import { useCallback, useEffect, useState } from "react";

const EVENT = "local-list-change";

function read(key: string): number[] {
  try {
    const v = JSON.parse(localStorage.getItem(key) || "[]");
    return Array.isArray(v) ? v.filter((x) => typeof x === "number") : [];
  } catch {
    return [];
  }
}

/** Danh sách id lưu ở localStorage (yêu thích, đã xem gần đây), đồng bộ giữa các component. */
export function useLocalList(key: string, max = 50) {
  const [ids, setIds] = useState<number[]>([]);
  useEffect(() => {
    setIds(read(key));
    const on = (e: Event) => {
      if ((e as CustomEvent).detail === key || e.type === "storage") setIds(read(key));
    };
    window.addEventListener(EVENT, on);
    window.addEventListener("storage", on);
    return () => {
      window.removeEventListener(EVENT, on);
      window.removeEventListener("storage", on);
    };
  }, [key]);
  const write = useCallback(
    (next: number[]) => {
      localStorage.setItem(key, JSON.stringify(next.slice(0, max)));
      window.dispatchEvent(new CustomEvent(EVENT, { detail: key }));
    },
    [key, max],
  );
  const toggle = useCallback((id: number) => {
    const cur = read(key);
    write(cur.includes(id) ? cur.filter((x) => x !== id) : [id, ...cur]);
  }, [key, write]);
  const pushFront = useCallback((id: number) => write([id, ...read(key).filter((x) => x !== id)]), [key, write]);
  return { ids, toggle, pushFront, has: (id: number) => ids.includes(id) };
}

export const WISHLIST_KEY = "wishlist";
export const RECENT_KEY = "recently-viewed";
