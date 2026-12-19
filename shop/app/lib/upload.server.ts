import "./env.server.ts";
import crypto from "node:crypto";
import fs from "node:fs/promises";
import path from "node:path";

// Ảnh tải lên lưu ngoài thư mục build để không mất khi build lại; phục vụ qua route /uploads/*
export const UPLOAD_DIR = path.resolve(process.env.UPLOAD_DIR || "uploads");
const ALLOWED: Record<string, string> = {
  "image/jpeg": "jpg",
  "image/png": "png",
  "image/webp": "webp",
  "image/gif": "gif",
};
export const MAX_UPLOAD = 8 * 1024 * 1024;

/** Lưu file ảnh vào public/uploads/<folder>/ và trả về URL công khai. */
export async function saveImage(file: File, folder = "misc", maxBytes = MAX_UPLOAD): Promise<string> {
  const ext = ALLOWED[file.type];
  if (!ext) throw new Error("Chỉ nhận ảnh JPG, PNG, WEBP hoặc GIF");
  if (file.size > maxBytes) throw new Error(`Ảnh tối đa ${Math.round(maxBytes / 1024 / 1024)}MB`);
  const buf = Buffer.from(await file.arrayBuffer());
  if (!looksLikeImage(buf)) throw new Error("File không phải ảnh hợp lệ");
  const safeFolder = folder.replace(/[^a-z0-9-]/gi, "") || "misc";
  const dir = path.join(UPLOAD_DIR, safeFolder);
  await fs.mkdir(dir, { recursive: true });
  const name = `${crypto.randomBytes(8).toString("hex")}.${ext}`;
  await fs.writeFile(path.join(dir, name), buf);
  return `/uploads/${safeFolder}/${name}`;
}

/** Lưu ảnh dạng data URL (từ canvas của Studio/Photobooth). */
export async function saveDataUrl(dataUrl: string, folder = "designs") {
  const m = /^data:(image\/(png|jpeg|webp));base64,(.+)$/.exec(dataUrl);
  if (!m) throw new Error("Dữ liệu ảnh không hợp lệ");
  const buf = Buffer.from(m[3], "base64");
  if (buf.length > MAX_UPLOAD) throw new Error("Ảnh quá lớn");
  return saveImage(new File([buf], "design", { type: m[1] }), folder);
}

function looksLikeImage(b: Buffer) {
  return (
    (b[0] === 0xff && b[1] === 0xd8) || // jpg
    (b[0] === 0x89 && b[1] === 0x50) || // png
    (b.slice(0, 4).toString() === "RIFF" && b.slice(8, 12).toString() === "WEBP") ||
    b.slice(0, 3).toString() === "GIF"
  );
}
