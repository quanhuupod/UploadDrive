// Hằng số & hàm dùng được cả ở server lẫn trình duyệt
import type { OrderRow, Product } from "./models.server";

export const orderStatusLabel: Record<OrderRow["status"], string> = {
  new: "Chờ xác nhận",
  confirmed: "Đã xác nhận",
  making: "Đang làm quà",
  shipping: "Đang giao",
  done: "Hoàn thành",
  cancelled: "Đã huỷ",
};

/** Phụ thu theo các trường cá nhân hoá khách đã điền */
export function extraPriceOf(p: Pick<Product, "personalization">, options: Record<string, string>) {
  let extra = 0;
  for (const f of p.personalization) if (f.extraPrice && options[f.key]) extra += f.extraPrice;
  return extra;
}

export const paymentLabel: Record<OrderRow["payment"], string> = {
  bank: "Chuyển khoản toàn bộ",
  deposit: "Trả trước một phần (chuyển khoản)",
  cod: "Thanh toán khi nhận hàng (COD)",
};

export const paymentStatusLabel: Record<OrderRow["payment_status"], string> = {
  pending: "Chưa thanh toán",
  partial: "Đã nhận tiền cọc",
  paid: "Đã thanh toán đủ",
  refunded: "Đã hoàn tiền",
};

export const RECIPIENT_TYPES = [
  "Người yêu", "Vợ / chồng", "Bạn thân", "Bố mẹ", "Anh chị em", "Con cái",
  "Đồng nghiệp / sếp", "Thầy cô", "Khách hàng / đối tác", "Tặng chính mình", "Khác",
];

const NORTH = ["Hà Nội", "Hải Phòng", "Bắc Ninh", "Cao Bằng", "Điện Biên", "Hưng Yên", "Lai Châu", "Lạng Sơn", "Lào Cai", "Ninh Bình", "Phú Thọ", "Quảng Ninh", "Sơn La", "Thái Nguyên", "Tuyên Quang"];
const CENTRAL = ["Thanh Hóa", "Nghệ An", "Hà Tĩnh", "Quảng Trị", "Huế", "Đà Nẵng", "Quảng Ngãi", "Gia Lai", "Khánh Hòa", "Đắk Lắk", "Lâm Đồng"];
export const regionOf = (province: string) => (NORTH.includes(province) ? "N" : CENTRAL.includes(province) ? "C" : "S");

/** Dự kiến ngày giao: số ngày làm quà + thời gian vận chuyển theo vùng */
export function deliveryEstimate(province: string, shopProvince: string, productionDays: number, from = new Date()) {
  const [a, b] = province === shopProvince ? [1, 2] : regionOf(province) === regionOf(shopProvince) ? [2, 3] : [3, 5];
  const add = (n: number) => {
    const d = new Date(from);
    d.setDate(d.getDate() + productionDays + n);
    return d;
  };
  const fmt = (d: Date) => d.toLocaleDateString("vi-VN", { weekday: "short", day: "2-digit", month: "2-digit" });
  return { from: fmt(add(a)), to: fmt(add(b)) };
}

/** So khớp không dấu cho ô tìm kiếm */
export const foldVi = (s: string) =>
  s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/đ/g, "d").replace(/Đ/g, "D").toLowerCase();

/** Vùng in của sản phẩm trong Studio, tính theo tỉ lệ 0..1 của khung vuông. */
export type PrintArea = { x: number; y: number; w: number; h: number };
export const DEFAULT_PRINT_AREA: PrintArea = { x: 0.1, y: 0.1, w: 0.8, h: 0.8 };
export const DEFAULT_PRINT_PX = 2400;

export function parsePrintArea(raw: unknown): PrintArea {
  let a: Partial<PrintArea> = {};
  try { a = typeof raw === "string" ? (raw ? JSON.parse(raw) : {}) : ((raw as PrintArea) || {}); } catch { a = {}; }
  const n = (v: unknown, d: number) => (typeof v === "number" && Number.isFinite(v) ? v : d);
  const x = Math.min(0.95, Math.max(0, n(a.x, DEFAULT_PRINT_AREA.x)));
  const y = Math.min(0.95, Math.max(0, n(a.y, DEFAULT_PRINT_AREA.y)));
  const w = Math.min(1 - x, Math.max(0.05, n(a.w, DEFAULT_PRINT_AREA.w)));
  const h = Math.min(1 - y, Math.max(0.05, n(a.h, DEFAULT_PRINT_AREA.h)));
  return { x, y, w, h };
}

/** Kích thước file in (px) theo cạnh ngang của vùng in. */
export function clampPrintPx(v: unknown) {
  const n = Math.round(Number(v) || DEFAULT_PRINT_PX);
  return Math.min(4000, Math.max(600, n));
}

/* ---------- Công cụ thiết kế theo từng sản phẩm (admin quyết định) ---------- */
export const STUDIO_FONTS = ["Pacifico", "Dancing Script", "Lobster", "Baloo 2", "Patrick Hand", "Be Vietnam Pro"];
export const DEFAULT_STICKERS = ["💖", "🎂", "🌸", "⭐", "🎁", "🐱", "🐶", "🌈", "🎄", "🧧", "🎓", "☕", "🍀", "🦋", "👑", "😘"];

export type StudioTools = {
  /** cho thêm chữ */
  text: boolean;
  /** cho tải ảnh lên */
  image: boolean;
  /** cho chèn sticker */
  sticker: boolean;
  /** font được dùng (rỗng = tất cả) */
  fonts: string[];
  /** bộ sticker riêng (rỗng = bộ mặc định) */
  stickers: string[];
  /** tối đa bao nhiêu ảnh khách tải lên */
  maxImages: number;
  /** tối đa bao nhiêu lớp (chữ + ảnh + sticker) */
  maxLayers: number;
};
export const DEFAULT_STUDIO_TOOLS: StudioTools = { text: true, image: true, sticker: true, fonts: [], stickers: [], maxImages: 3, maxLayers: 12 };

const clampInt = (v: unknown, min: number, max: number, d: number) => {
  const n = Math.round(Number(v));
  return Number.isFinite(n) ? Math.min(max, Math.max(min, n)) : d;
};

/** Tách chuỗi sticker admin nhập ("💖 🎂, 🌸") thành từng emoji / ký tự hiển thị. */
export function splitStickers(raw: string): string[] {
  const seg = typeof Intl !== "undefined" && "Segmenter" in Intl ? new Intl.Segmenter(undefined, { granularity: "grapheme" }) : null;
  const parts = seg ? [...seg.segment(raw)].map((s) => s.segment) : Array.from(raw);
  return [...new Set(parts.filter((s) => s.trim() && !/^[,;\s]$/.test(s)))].slice(0, 40);
}

export function parseStudioTools(raw: unknown): StudioTools {
  let t: Partial<StudioTools> = {};
  try { t = typeof raw === "string" ? (raw ? JSON.parse(raw) : {}) : ((raw as StudioTools) || {}); } catch { t = {}; }
  const d = DEFAULT_STUDIO_TOOLS;
  const out: StudioTools = {
    text: t.text ?? d.text,
    image: t.image ?? d.image,
    sticker: t.sticker ?? d.sticker,
    fonts: Array.isArray(t.fonts) ? t.fonts.filter((f) => STUDIO_FONTS.includes(f)) : [],
    stickers: Array.isArray(t.stickers) ? t.stickers.filter((s) => typeof s === "string" && s.trim()).map((s) => s.slice(0, 16)).slice(0, 40) : [],
    maxImages: clampInt(t.maxImages, 1, 6, d.maxImages),
    maxLayers: clampInt(t.maxLayers, 1, 30, d.maxLayers),
  };
  out.text = !!out.text; out.image = !!out.image; out.sticker = !!out.sticker;
  return out;
}

/** Font khách được chọn cho sản phẩm này */
export const fontsOf = (t: StudioTools) => (t.fonts.length ? t.fonts : STUDIO_FONTS);
/** Sticker khách được chọn cho sản phẩm này */
export const stickersOf = (t: StudioTools) => (t.stickers.length ? t.stickers : DEFAULT_STICKERS);
