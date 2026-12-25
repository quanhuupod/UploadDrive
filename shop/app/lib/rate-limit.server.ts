// Giới hạn tần suất đơn giản trong bộ nhớ (đủ cho 1 tiến trình). Khoá theo IP / SĐT...
const buckets = new Map<string, number[]>();

/** true = được phép; false = vượt giới hạn `max` lần trong `windowMs`. */
export function allow(key: string, max: number, windowMs: number) {
  const now = Date.now();
  const hits = (buckets.get(key) || []).filter((t) => now - t < windowMs);
  if (hits.length >= max) {
    buckets.set(key, hits);
    return false;
  }
  hits.push(now);
  buckets.set(key, hits);
  if (buckets.size > 20000) buckets.clear();
  return true;
}

/** Từ chối sớm request quá lớn (trước khi đọc cả body vào bộ nhớ). */
export function tooLarge(request: Request, maxBytes: number) {
  const n = Number(request.headers.get("content-length") || 0);
  return !n || n > maxBytes;
}
