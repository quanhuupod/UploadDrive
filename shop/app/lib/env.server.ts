// Nạp biến môi trường từ file .env (nếu có) trước mọi thứ khác.
// Biến đã đặt sẵn trong môi trường (VD trên server, Docker) được ưu tiên, không bị .env ghi đè.
import fs from "node:fs";
import path from "node:path";

const file = path.resolve(process.env.ENV_FILE || ".env");
if (fs.existsSync(file)) {
  const before = { ...process.env };
  try {
    process.loadEnvFile(file);
    for (const [k, v] of Object.entries(before)) process.env[k] = v;
  } catch (e) {
    console.warn(`Không đọc được ${file}: ${(e as Error).message}`);
  }
}
