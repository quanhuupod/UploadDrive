export const vnd = (n: number) => `${Math.round(n).toLocaleString("vi-VN")}đ`;

export function cn(...parts: (string | false | null | undefined)[]) {
  return parts.filter(Boolean).join(" ");
}

export function slugify(s: string) {
  return s
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/đ/g, "d")
    .replace(/Đ/g, "D")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");
}

export const discountPercent = (price: number, compare: number) =>
  compare > price ? Math.round(((compare - price) / compare) * 100) : 0;

export function formatDate(iso: string) {
  const d = new Date(iso.includes("T") ? iso : iso.replace(" ", "T") + "Z");
  return d.toLocaleDateString("vi-VN", { day: "2-digit", month: "2-digit", year: "numeric" });
}

export const productImage = (images: string[]) => images[0] || "/placeholder/product.svg";

/** Chuỗi trong <script type="application/ld+json"> — chặn đóng thẻ sớm */
export const jsonLd = (data: unknown) => JSON.stringify(data).replace(/</g, "\\u003c");
