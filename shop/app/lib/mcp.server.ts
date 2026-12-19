// MCP server cho Mầm Quà: để Codex (hoặc agent bất kỳ hỗ trợ MCP) đọc và quản lý shop.
// Mở qua HTTP tại /mcp (xem routes/mcp.ts), xác thực bằng MCP_TOKEN.
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { z } from "zod";
import { all, get, run } from "./db.server";
import {
  designFilesFor, getOrderByCode, getProduct, listCategories, listProducts, refreshProductRating,
  type OrderItem, type OrderRow,
} from "./models.server";
import { creditXuIfDone, refundXuIfCancelled } from "./orders.server";
import { orderStatusLabel, paymentStatusLabel } from "./shared";
import { slugify } from "./format";

const ORDER_STATUS = ["new", "confirmed", "making", "shipping", "done", "cancelled"] as const;
const PAYMENT_STATUS = ["pending", "partial", "paid", "refunded"] as const;

const ok = (data: unknown) => ({ content: [{ type: "text" as const, text: JSON.stringify(data, null, 2) }] });
const fail = (msg: string) => ({ content: [{ type: "text" as const, text: msg }], isError: true });
const json = <T,>(s: string, d: T): T => { try { return JSON.parse(s) as T; } catch { return d; } };

function orderSummary(o: OrderRow) {
  return {
    code: o.code, created_at: o.created_at, name: o.name, phone: o.phone, province: o.province,
    total: o.total, payment: o.payment, payment_status: o.payment_status, paid_amount: o.paid_amount,
    status: o.status, status_label: orderStatusLabel[o.status],
  };
}

export type McpOptions = { readOnly?: boolean; siteUrl?: string; log?: boolean };
export type McpToolInfo = { name: string; title: string; description: string; write: boolean; destructive: boolean };

/** Ghi lại mỗi lần agent gọi công cụ (xem ở /admin/mcp); giữ 1000 dòng gần nhất. */
function logCall(tool: string, args: unknown, ok: boolean, result: string, ms: number) {
  try {
    run("INSERT INTO mcp_log (tool, args, ok, result, ms) VALUES (?, ?, ?, ?, ?)", tool, JSON.stringify(args ?? {}).slice(0, 1000), ok ? 1 : 0, result.slice(0, 300), ms);
    run("DELETE FROM mcp_log WHERE id <= (SELECT MAX(id) - 1000 FROM mcp_log)");
  } catch { /* không để lỗi ghi log làm hỏng lệnh */ }
}

/** Danh sách công cụ (cho trang admin). */
export function describeTools(): McpToolInfo[] {
  const out: McpToolInfo[] = [];
  createShopMcp({ log: false, collect: out });
  return out;
}

export function createShopMcp({ readOnly = false, siteUrl = "", log = true, collect }: McpOptions & { collect?: McpToolInfo[] } = {}) {
  const server = new McpServer(
    { name: "mam-qua-shop", version: "1.0.0" },
    {
      instructions:
        "Công cụ quản lý shop quà tặng cá nhân hoá Mầm Quà. Giá tính bằng VND. " +
        "Mã đơn dạng MQ…; trạng thái đơn: new (chờ xác nhận), confirmed, making (đang làm), shipping, done, cancelled. " +
        "Đọc trước (get_order, get_product) rồi mới sửa. Hỏi lại người dùng trước khi huỷ đơn hoặc xoá dữ liệu." +
        (readOnly ? " Máy chủ đang ở chế độ CHỈ ĐỌC." : ""),
    },
  );
  // Bọc registerTool: ghi nhật ký mỗi lần gọi + gom danh sách công cụ
  const register = server.registerTool.bind(server);
  (server as any).registerTool = (name: string, cfg: any, cb: (...a: any[]) => any) => {
    collect?.push({
      name, title: cfg.title || name, description: cfg.description || "",
      write: !cfg.annotations?.readOnlyHint, destructive: !!cfg.annotations?.destructiveHint,
    });
    return register(name, cfg, async (...a: any[]) => {
      const t0 = Date.now();
      try {
        const r = await cb(...a);
        if (log) logCall(name, a[0], !r?.isError, r?.isError ? String(r.content?.[0]?.text || "") : "", Date.now() - t0);
        return r;
      } catch (e) {
        if (log) logCall(name, a[0], false, (e as Error).message, Date.now() - t0);
        throw e;
      }
    });
  };
  const abs = (u: string) => (u && u.startsWith("/") && siteUrl ? siteUrl + u : u);
  const RO = { readOnlyHint: true, openWorldHint: false } as const;

  /* ---------------- Đọc ---------------- */

  server.registerTool("shop_overview", {
    title: "Tổng quan shop",
    description: "Số đơn theo trạng thái, doanh thu 1/7/30 ngày (đơn chưa huỷ), số sản phẩm, mẫu thiết kế và đánh giá chờ duyệt.",
    inputSchema: {},
    annotations: RO,
  }, async () => {
    const byStatus = Object.fromEntries(all<{ status: string; n: number }>("SELECT status, COUNT(*) n FROM orders GROUP BY status").map((r) => [r.status, r.n]));
    const revenue = (days: number) =>
      get<{ n: number; total: number }>(
        "SELECT COUNT(*) n, COALESCE(SUM(total),0) total FROM orders WHERE status != 'cancelled' AND created_at >= datetime('now', ?)",
        `-${days} days`,
      );
    return ok({
      orders_by_status: byStatus,
      revenue: { today: revenue(1), last_7_days: revenue(7), last_30_days: revenue(30) },
      products: get("SELECT COUNT(*) total, SUM(active) active, SUM(studio) with_live_preview FROM products"),
      designs_pending_review: get<{ n: number }>("SELECT COUNT(*) n FROM designs WHERE public = 2")?.n ?? 0,
      reviews_pending: get<{ n: number }>("SELECT COUNT(*) n FROM reviews WHERE approved = 0")?.n ?? 0,
      customers: get<{ n: number }>("SELECT COUNT(*) n FROM customers")?.n ?? 0,
    });
  });

  server.registerTool("list_products", {
    title: "Danh sách sản phẩm",
    description: "Tìm sản phẩm theo từ khoá / danh mục. Trả về id, slug, tên, giá, trạng thái.",
    inputSchema: {
      q: z.string().optional().describe("Từ khoá tìm trong tên, tag, mô tả ngắn"),
      category_id: z.number().int().optional(),
      include_inactive: z.boolean().optional().describe("Gồm cả sản phẩm đang ẩn"),
      sort: z.enum(["newest", "bestseller", "price_asc", "price_desc", "rating"]).optional(),
      page: z.number().int().min(1).optional(),
      per_page: z.number().int().min(1).max(100).optional(),
    },
    annotations: RO,
  }, async (a) => {
    const r = listProducts({ q: a.q, categoryId: a.category_id, includeInactive: a.include_inactive ?? true, sort: a.sort, page: a.page, perPage: a.per_page ?? 30 });
    return ok({
      total: r.total, page: r.page, pages: r.pages,
      items: r.items.map((p) => ({
        id: p.id, slug: p.slug, name: p.name, price: p.price, final_price: p.finalPrice, compare_price: p.comparePrice,
        category: p.categoryName, active: p.active, featured: p.featured, live_preview: p.studio, sold: p.sold,
        url: abs(`/p/${p.slug}`),
      })),
    });
  });

  server.registerTool("get_product", {
    title: "Chi tiết sản phẩm",
    description: "Toàn bộ thông tin một sản phẩm: mô tả, ảnh, trường cá nhân hoá, vùng in...",
    inputSchema: { id_or_slug: z.union([z.number().int(), z.string()]) },
    annotations: RO,
  }, async ({ id_or_slug }) => {
    const p = getProduct(typeof id_or_slug === "string" && /^\d+$/.test(id_or_slug) ? Number(id_or_slug) : id_or_slug, true);
    return p ? ok({ ...p, url: abs(`/p/${p.slug}`), images: p.images.map(abs) }) : fail("Không tìm thấy sản phẩm");
  });

  server.registerTool("list_categories", {
    title: "Danh mục",
    description: "Danh sách danh mục sản phẩm (id, slug, tên).",
    inputSchema: {},
    annotations: RO,
  }, async () => ok(listCategories().map(({ id, slug, name }) => ({ id, slug, name }))));

  server.registerTool("list_orders", {
    title: "Danh sách đơn hàng",
    description: "Lọc đơn theo trạng thái, từ khoá (mã đơn, tên, số điện thoại) và khoảng ngày (YYYY-MM-DD). Mới nhất trước.",
    inputSchema: {
      status: z.enum(ORDER_STATUS).optional(),
      payment_status: z.enum(PAYMENT_STATUS).optional(),
      q: z.string().optional(),
      from: z.string().regex(/^\d{4}-\d{2}-\d{2}$/).optional(),
      to: z.string().regex(/^\d{4}-\d{2}-\d{2}$/).optional(),
      limit: z.number().int().min(1).max(100).optional(),
      offset: z.number().int().min(0).optional(),
    },
    annotations: RO,
  }, async (a) => {
    const where: string[] = [];
    const params: unknown[] = [];
    if (a.status) { where.push("status = ?"); params.push(a.status); }
    if (a.payment_status) { where.push("payment_status = ?"); params.push(a.payment_status); }
    if (a.q) { where.push("(code LIKE ? OR name LIKE ? OR phone LIKE ?)"); const q = `%${a.q.trim()}%`; params.push(q, q, q); }
    if (a.from) { where.push("date(created_at) >= ?"); params.push(a.from); }
    if (a.to) { where.push("date(created_at) <= ?"); params.push(a.to); }
    const w = where.length ? `WHERE ${where.join(" AND ")}` : "";
    const total = get<{ n: number }>(`SELECT COUNT(*) n FROM orders ${w}`, ...params)?.n ?? 0;
    const rows = all<OrderRow>(`SELECT * FROM orders ${w} ORDER BY id DESC LIMIT ? OFFSET ?`, ...params, a.limit ?? 30, a.offset ?? 0);
    return ok({ total, items: rows.map(orderSummary) });
  });

  server.registerTool("get_order", {
    title: "Chi tiết đơn hàng",
    description: "Đơn hàng theo mã: khách, địa chỉ, sản phẩm, tuỳ chọn cá nhân hoá, file in thiết kế, thanh toán.",
    inputSchema: { code: z.string() },
    annotations: RO,
  }, async ({ code }) => {
    const o = getOrderByCode(code);
    if (!o) return fail("Không tìm thấy đơn");
    const items = json<OrderItem[]>(o.items, []);
    const files = designFilesFor(items.map((i) => i.design).filter((d): d is string => !!d));
    return ok({
      ...orderSummary(o),
      email: o.email, address: o.address, ward: o.ward, note: o.note,
      subtotal: o.subtotal, discount: o.discount, voucher: o.voucher, shipping: o.shipping, xu_used: o.xu_used,
      paid_at: o.paid_at,
      items: items.map((i) => ({
        product_id: i.productId, name: i.name, qty: i.qty, unit_price: i.unitPrice,
        options: Object.fromEntries(Object.entries(i.options).map(([k, v]) => [i.optionLabels?.[k] || k, /^\/uploads\//.test(v) ? abs(v) : v])),
        design_preview: i.design ? abs(i.design) : undefined,
        print_file: i.design && files[i.design]?.print ? abs(files[i.design].print) : undefined,
        print_size: i.design ? files[i.design]?.printSize : undefined,
        customer_originals: i.design ? files[i.design]?.assets.map(abs) : undefined,
      })),
      admin_url: abs(`/admin/orders/${o.code}`),
    });
  });

  server.registerTool("list_designs", {
    title: "Mẫu thiết kế của khách",
    description: "Ảnh xem trước khách tạo khi đặt hàng / chia sẻ. status: pending (chờ duyệt lên Cộng đồng), public, private.",
    inputSchema: { status: z.enum(["pending", "public", "private", "all"]).optional(), limit: z.number().int().min(1).max(100).optional() },
    annotations: RO,
  }, async ({ status = "pending", limit = 30 }) => {
    const map = { pending: 2, public: 1, private: 0 } as const;
    const rows = all<{ id: number; product_id: number | null; image: string; print_image: string; print_size: string; public: number; likes: number; created_at: string; product_name: string | null }>(
      `SELECT d.id, d.product_id, d.image, d.print_image, d.print_size, d.public, d.likes, d.created_at, p.name product_name
       FROM designs d LEFT JOIN products p ON p.id = d.product_id ${status === "all" ? "" : "WHERE d.public = ?"} ORDER BY d.id DESC LIMIT ?`,
      ...(status === "all" ? [] : [map[status]]), limit,
    );
    return ok(rows.map((r) => ({ ...r, image: abs(r.image), print_image: abs(r.print_image), status: ["private", "public", "pending"][r.public] })));
  });

  server.registerTool("list_reviews", {
    title: "Đánh giá sản phẩm",
    description: "Đánh giá của khách; mặc định chỉ những đánh giá chờ duyệt.",
    inputSchema: { pending_only: z.boolean().optional(), limit: z.number().int().min(1).max(100).optional() },
    annotations: RO,
  }, async ({ pending_only = true, limit = 30 }) =>
    ok(all(
      `SELECT r.id, r.product_id, p.name product_name, r.name, r.rating, r.content, r.approved, r.created_at
       FROM reviews r LEFT JOIN products p ON p.id = r.product_id ${pending_only ? "WHERE r.approved = 0" : ""} ORDER BY r.id DESC LIMIT ?`,
      limit,
    )));

  if (readOnly) return server;

  /* ---------------- Ghi ---------------- */

  server.registerTool("update_order_status", {
    title: "Cập nhật đơn hàng",
    description:
      "Đổi trạng thái đơn / thanh toán / ghi chú nội bộ. Hoàn thành (done) thì tự cộng xu cho khách; huỷ (cancelled) thì trả lại xu đã dùng. " +
      "Chỉ truyền những trường cần đổi.",
    inputSchema: {
      code: z.string(),
      status: z.enum(ORDER_STATUS).optional(),
      payment_status: z.enum(PAYMENT_STATUS).optional(),
      paid_amount: z.number().int().min(0).optional().describe("Số tiền đã nhận (VND)"),
      note: z.string().max(2000).optional().describe("Ghi chú nội bộ (thay thế ghi chú cũ)"),
    },
    annotations: { destructiveHint: false, idempotentHint: true, openWorldHint: false },
  }, async (a) => {
    const o = getOrderByCode(a.code);
    if (!o) return fail("Không tìm thấy đơn");
    const status = a.status ?? o.status;
    const paid = a.payment_status ?? o.payment_status;
    run(
      `UPDATE orders SET status = ?, payment_status = ?, paid_amount = ?,
         paid_at = CASE WHEN ? IN ('paid', 'partial') AND paid_at IS NULL THEN datetime('now') ELSE paid_at END, note = ? WHERE id = ?`,
      status, paid, a.paid_amount ?? o.paid_amount, paid, a.note ?? o.note, o.id,
    );
    creditXuIfDone(o.code);
    refundXuIfCancelled(o.code);
    const n = getOrderByCode(o.code)!;
    return ok({ updated: true, ...orderSummary(n), payment_status_label: paymentStatusLabel[n.payment_status] });
  });

  const productFields = {
    name: z.string().min(2).max(200).optional(),
    short: z.string().max(500).optional().describe("Mô tả ngắn"),
    description: z.string().max(50000).optional().describe("Mô tả chi tiết (HTML)"),
    price: z.number().int().min(0).optional(),
    compare_price: z.number().int().min(0).optional().describe("Giá gốc gạch ngang, 0 = không có"),
    category_id: z.number().int().nullable().optional(),
    active: z.boolean().optional().describe("Đang bán"),
    featured: z.boolean().optional(),
    studio: z.boolean().optional().describe("Bật xem trước trực tiếp + tạo file in"),
  };
  const COLS = { name: "name", short: "short", description: "description", price: "price", compare_price: "compare_price", category_id: "category_id", active: "active", featured: "featured", studio: "studio" } as const;
  const toDb = (v: unknown) => (typeof v === "boolean" ? (v ? 1 : 0) : v);

  server.registerTool("update_product", {
    title: "Sửa sản phẩm",
    description: "Sửa tên, giá, mô tả, danh mục, trạng thái bán... Chỉ truyền những trường cần đổi.",
    inputSchema: { id: z.number().int(), ...productFields },
    annotations: { destructiveHint: false, idempotentHint: true, openWorldHint: false },
  }, async ({ id, ...a }) => {
    if (!get("SELECT 1 FROM products WHERE id = ?", id)) return fail("Không tìm thấy sản phẩm");
    const sets = Object.entries(a).filter(([, v]) => v !== undefined) as [keyof typeof COLS, unknown][];
    if (!sets.length) return fail("Không có trường nào để sửa");
    if (a.category_id && !get("SELECT 1 FROM categories WHERE id = ?", a.category_id)) return fail("Danh mục không tồn tại");
    run(`UPDATE products SET ${sets.map(([k]) => `${COLS[k]} = ?`).join(", ")} WHERE id = ?`, ...sets.map(([, v]) => toDb(v)), id);
    const p = getProduct(id, true)!;
    return ok({ updated: true, id: p.id, slug: p.slug, name: p.name, price: p.price, active: p.active, url: abs(`/p/${p.slug}`) });
  });

  server.registerTool("create_product", {
    title: "Tạo sản phẩm",
    description: "Tạo sản phẩm mới (mặc định đang ẩn để admin thêm ảnh, trường cá nhân hoá trong /admin rồi mới bật bán).",
    inputSchema: { ...productFields, name: z.string().min(2).max(200), price: z.number().int().min(0), slug: z.string().optional() },
    annotations: { destructiveHint: false, openWorldHint: false },
  }, async (a) => {
    const slug = slugify(a.slug || a.name);
    if (!slug) return fail("Slug không hợp lệ");
    if (get("SELECT 1 FROM products WHERE slug = ?", slug)) return fail(`Đường dẫn "${slug}" đã được dùng`);
    if (a.category_id && !get("SELECT 1 FROM categories WHERE id = ?", a.category_id)) return fail("Danh mục không tồn tại");
    const id = Number(run(
      `INSERT INTO products (name, slug, short, description, price, compare_price, images, category_id, tags, occasions, personalization, studio, active, featured)
       VALUES (?, ?, ?, ?, ?, ?, '[]', ?, '[]', '[]', '[]', ?, ?, ?)`,
      a.name, slug, a.short ?? "", a.description ?? "", a.price, a.compare_price ?? 0, a.category_id ?? null,
      a.studio ? 1 : 0, a.active ? 1 : 0, a.featured ? 1 : 0,
    ).lastInsertRowid);
    return ok({ created: true, id, slug, admin_url: abs(`/admin/products/${id}`), url: abs(`/p/${slug}`) });
  });

  server.registerTool("moderate_design", {
    title: "Duyệt mẫu thiết kế",
    description: "approve = hiện lên trang Cộng đồng, hide = ẩn, delete = xoá hẳn (không hoàn tác; ảnh đã gắn vào đơn vẫn giữ file).",
    inputSchema: { id: z.number().int(), action: z.enum(["approve", "hide", "delete"]) },
    annotations: { destructiveHint: true, openWorldHint: false },
  }, async ({ id, action }) => {
    if (!get("SELECT 1 FROM designs WHERE id = ?", id)) return fail("Không tìm thấy mẫu");
    if (action === "delete") run("DELETE FROM designs WHERE id = ?", id);
    else run("UPDATE designs SET public = ? WHERE id = ?", action === "approve" ? 1 : 0, id);
    return ok({ id, action, done: true });
  });

  server.registerTool("moderate_review", {
    title: "Duyệt đánh giá",
    description: "approve = hiện đánh giá, hide = ẩn, delete = xoá hẳn (không hoàn tác). Điểm trung bình sản phẩm tự tính lại.",
    inputSchema: { id: z.number().int(), action: z.enum(["approve", "hide", "delete"]) },
    annotations: { destructiveHint: true, openWorldHint: false },
  }, async ({ id, action }) => {
    const r = get<{ product_id: number }>("SELECT product_id FROM reviews WHERE id = ?", id);
    if (!r) return fail("Không tìm thấy đánh giá");
    if (action === "delete") run("DELETE FROM reviews WHERE id = ?", id);
    else run("UPDATE reviews SET approved = ? WHERE id = ?", action === "approve" ? 1 : 0, id);
    refreshProductRating(r.product_id);
    return ok({ id, action, done: true });
  });

  return server;
}
