import "./env.server.ts";
import { DatabaseSync } from "node:sqlite";
import fs from "node:fs";
import path from "node:path";

const dbPath = process.env.DATABASE_PATH || path.resolve("data/shop.db");
fs.mkdirSync(path.dirname(dbPath), { recursive: true });

declare global {
  // eslint-disable-next-line no-var
  var __shopDb: DatabaseSync | undefined;
}

function open() {
  const db = new DatabaseSync(dbPath);
  db.exec("PRAGMA journal_mode = WAL; PRAGMA foreign_keys = ON;");
  migrate(db);
  return db;
}

export const db: DatabaseSync = globalThis.__shopDb ?? (globalThis.__shopDb = open());

function migrate(db: DatabaseSync) {
  db.exec(`
  CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
  CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY, slug TEXT UNIQUE NOT NULL, name TEXT NOT NULL,
    image TEXT DEFAULT '', description TEXT DEFAULT '', sort INTEGER DEFAULT 0);
  CREATE TABLE IF NOT EXISTS collections (
    id INTEGER PRIMARY KEY, slug TEXT UNIQUE NOT NULL, name TEXT NOT NULL,
    image TEXT DEFAULT '', description TEXT DEFAULT '', sort INTEGER DEFAULT 0);
  CREATE TABLE IF NOT EXISTS occasions (
    id INTEGER PRIMARY KEY, slug TEXT UNIQUE NOT NULL, name TEXT NOT NULL,
    image TEXT DEFAULT '', description TEXT DEFAULT '', sort INTEGER DEFAULT 0);
  CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY, slug TEXT UNIQUE NOT NULL, name TEXT NOT NULL,
    short TEXT DEFAULT '', description TEXT DEFAULT '',
    price INTEGER NOT NULL, compare_price INTEGER DEFAULT 0,
    images TEXT DEFAULT '[]', category_id INTEGER REFERENCES categories(id) ON DELETE SET NULL,
    tags TEXT DEFAULT '[]', occasions TEXT DEFAULT '[]', personalization TEXT DEFAULT '[]',
    studio INTEGER DEFAULT 0, active INTEGER DEFAULT 1, featured INTEGER DEFAULT 0,
    sold INTEGER DEFAULT 0, rating REAL DEFAULT 0, rating_count INTEGER DEFAULT 0,
    created_at TEXT DEFAULT (datetime('now')));
  CREATE TABLE IF NOT EXISTS collection_products (
    collection_id INTEGER REFERENCES collections(id) ON DELETE CASCADE,
    product_id INTEGER REFERENCES products(id) ON DELETE CASCADE,
    sort INTEGER DEFAULT 0, PRIMARY KEY (collection_id, product_id));
  CREATE TABLE IF NOT EXISTS flash_sales (
    id INTEGER PRIMARY KEY, product_id INTEGER REFERENCES products(id) ON DELETE CASCADE,
    sale_price INTEGER NOT NULL, starts_at TEXT NOT NULL, ends_at TEXT NOT NULL,
    limit_qty INTEGER DEFAULT 0, sold INTEGER DEFAULT 0);
  CREATE TABLE IF NOT EXISTS combos (
    id INTEGER PRIMARY KEY, slug TEXT UNIQUE NOT NULL, name TEXT NOT NULL,
    description TEXT DEFAULT '', image TEXT DEFAULT '', rule TEXT NOT NULL, active INTEGER DEFAULT 1);
  CREATE TABLE IF NOT EXISTS vouchers (
    code TEXT PRIMARY KEY, type TEXT NOT NULL, value INTEGER NOT NULL,
    min_order INTEGER DEFAULT 0, max_discount INTEGER DEFAULT 0,
    uses_left INTEGER DEFAULT -1, expires_at TEXT, active INTEGER DEFAULT 1);
  CREATE TABLE IF NOT EXISTS carts (
    id TEXT PRIMARY KEY, items TEXT DEFAULT '[]', voucher TEXT,
    updated_at TEXT DEFAULT (datetime('now')));
  CREATE TABLE IF NOT EXISTS customers (
    id INTEGER PRIMARY KEY, phone TEXT UNIQUE NOT NULL, name TEXT DEFAULT '',
    password_hash TEXT NOT NULL, xu INTEGER DEFAULT 0, created_at TEXT DEFAULT (datetime('now')));
  CREATE TABLE IF NOT EXISTS xu_log (
    id INTEGER PRIMARY KEY, customer_id INTEGER REFERENCES customers(id) ON DELETE CASCADE,
    delta INTEGER NOT NULL, reason TEXT, created_at TEXT DEFAULT (datetime('now')));
  CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY, code TEXT UNIQUE NOT NULL,
    customer_id INTEGER REFERENCES customers(id) ON DELETE SET NULL,
    name TEXT NOT NULL, phone TEXT NOT NULL, email TEXT DEFAULT '',
    address TEXT NOT NULL, province TEXT DEFAULT '', note TEXT DEFAULT '',
    items TEXT NOT NULL, subtotal INTEGER NOT NULL, discount INTEGER DEFAULT 0,
    discount_detail TEXT DEFAULT '[]', voucher TEXT,
    xu_used INTEGER DEFAULT 0, xu_earned INTEGER DEFAULT 0,
    shipping INTEGER DEFAULT 0, total INTEGER NOT NULL,
    payment TEXT NOT NULL, payment_status TEXT DEFAULT 'pending',
    status TEXT DEFAULT 'new', created_at TEXT DEFAULT (datetime('now')), paid_at TEXT);
  CREATE TABLE IF NOT EXISTS reviews (
    id INTEGER PRIMARY KEY, product_id INTEGER REFERENCES products(id) ON DELETE CASCADE,
    name TEXT NOT NULL, rating INTEGER NOT NULL, content TEXT DEFAULT '',
    images TEXT DEFAULT '[]', approved INTEGER DEFAULT 0, created_at TEXT DEFAULT (datetime('now')));
  CREATE TABLE IF NOT EXISTS posts (
    id INTEGER PRIMARY KEY, slug TEXT UNIQUE NOT NULL, title TEXT NOT NULL,
    excerpt TEXT DEFAULT '', cover TEXT DEFAULT '', html TEXT DEFAULT '',
    published INTEGER DEFAULT 1, created_at TEXT DEFAULT (datetime('now')));
  CREATE TABLE IF NOT EXISTS pages (slug TEXT PRIMARY KEY, title TEXT NOT NULL, html TEXT DEFAULT '');
  CREATE TABLE IF NOT EXISTS faqs (id INTEGER PRIMARY KEY, q TEXT NOT NULL, a TEXT NOT NULL, sort INTEGER DEFAULT 0);
  CREATE TABLE IF NOT EXISTS stores (
    id INTEGER PRIMARY KEY, name TEXT NOT NULL, address TEXT NOT NULL, phone TEXT DEFAULT '',
    hours TEXT DEFAULT '', map_url TEXT DEFAULT '', image TEXT DEFAULT '', sort INTEGER DEFAULT 0);
  CREATE TABLE IF NOT EXISTS designs (
    id INTEGER PRIMARY KEY, product_id INTEGER REFERENCES products(id) ON DELETE SET NULL,
    name TEXT DEFAULT '', image TEXT NOT NULL, likes INTEGER DEFAULT 0,
    public INTEGER DEFAULT 0, created_at TEXT DEFAULT (datetime('now')));
  CREATE TABLE IF NOT EXISTS design_likes (
    design_id INTEGER REFERENCES designs(id) ON DELETE CASCADE, voter TEXT NOT NULL,
    PRIMARY KEY (design_id, voter));
  CREATE TABLE IF NOT EXISTS payment_events (id TEXT PRIMARY KEY, payload TEXT, created_at TEXT DEFAULT (datetime('now')));
  CREATE INDEX IF NOT EXISTS idx_products_cat ON products(category_id);
  CREATE INDEX IF NOT EXISTS idx_orders_phone ON orders(phone);
  CREATE TABLE IF NOT EXISTS addresses (
    id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
    name TEXT NOT NULL, phone TEXT NOT NULL, province TEXT NOT NULL, ward TEXT NOT NULL,
    address TEXT NOT NULL, is_default INTEGER DEFAULT 0, created_at TEXT DEFAULT (datetime('now')));
  CREATE INDEX IF NOT EXISTS idx_addresses_customer ON addresses(customer_id);
  CREATE TABLE IF NOT EXISTS ai_jobs (
    token TEXT PRIMARY KEY, product_id INTEGER, layer_id TEXT NOT NULL, src TEXT NOT NULL, style TEXT DEFAULT '',
    prompt TEXT DEFAULT '', ext TEXT DEFAULT 'png', ip TEXT DEFAULT '', customer_id INTEGER, day TEXT NOT NULL,
    cached INTEGER DEFAULT 0, created_at TEXT DEFAULT (datetime('now')));
  CREATE INDEX IF NOT EXISTS idx_ai_jobs_day ON ai_jobs(day, ip);
  CREATE TABLE IF NOT EXISTS mcp_log (
    id INTEGER PRIMARY KEY, tool TEXT NOT NULL, args TEXT DEFAULT '', ok INTEGER DEFAULT 1,
    result TEXT DEFAULT '', ms INTEGER DEFAULT 0, created_at TEXT DEFAULT (datetime('now')));
  `);
  // Cột thêm sau (DB cũ vẫn nâng cấp được)
  addColumns(db, "orders", {
    ward: "TEXT DEFAULT ''",
    recipient_type: "TEXT DEFAULT ''",
    birth_date: "TEXT DEFAULT ''",
    addons: "TEXT DEFAULT '[]'",
    pay_now: "INTEGER DEFAULT 0",
    paid_amount: "INTEGER DEFAULT 0",
    consent_media: "INTEGER DEFAULT 0",
    consent_marketing: "INTEGER DEFAULT 0",
  });
  addColumns(db, "payment_events", {
    order_code: "TEXT DEFAULT ''",
    amount: "INTEGER DEFAULT 0",
    result: "TEXT DEFAULT ''",
  });
  addColumns(db, "products", {
    print_area: "TEXT DEFAULT ''",
    print_px: "INTEGER DEFAULT 2400",
    studio_tools: "TEXT DEFAULT ''",
    template: "TEXT DEFAULT ''",
  });
  addColumns(db, "designs", {
    print_image: "TEXT DEFAULT ''",
    print_size: "TEXT DEFAULT ''",
    assets: "TEXT DEFAULT '[]'",
    layers: "TEXT DEFAULT '[]'",
    ai_tokens: "TEXT DEFAULT '[]'",
    ai_final: "INTEGER DEFAULT 0",
  });
  addColumns(db, "customers", {
    email: "TEXT DEFAULT ''",
    birth_date: "TEXT DEFAULT ''",
    marketing_opt_in: "INTEGER DEFAULT 0",
  });
  addColumns(db, "reviews", {
    customer_id: "INTEGER REFERENCES customers(id) ON DELETE SET NULL",
  });
}

function addColumns(db: DatabaseSync, table: string, cols: Record<string, string>) {
  const have = new Set((db.prepare(`PRAGMA table_info(${table})`).all() as { name: string }[]).map((c) => c.name));
  for (const [name, def] of Object.entries(cols)) {
    if (!have.has(name)) db.exec(`ALTER TABLE ${table} ADD COLUMN ${name} ${def}`);
  }
}

export function all<T = any>(sql: string, ...params: any[]): T[] {
  return db.prepare(sql).all(...params) as T[];
}
export function get<T = any>(sql: string, ...params: any[]): T | undefined {
  return db.prepare(sql).get(...params) as T | undefined;
}
export function run(sql: string, ...params: any[]) {
  return db.prepare(sql).run(...params);
}
export function tx<T>(fn: () => T): T {
  db.exec("BEGIN");
  try {
    const r = fn();
    db.exec("COMMIT");
    return r;
  } catch (e) {
    db.exec("ROLLBACK");
    throw e;
  }
}

export function json<T>(v: unknown, fallback: T): T {
  if (typeof v !== "string") return fallback;
  try {
    return JSON.parse(v) as T;
  } catch {
    return fallback;
  }
}
