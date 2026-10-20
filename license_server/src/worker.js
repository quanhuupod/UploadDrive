// Máy chủ giấy phép FlowVideo (Cloudflare Worker + D1).
//
// Tool gọi POST /api/check với mã máy. Máy lạ được ghi vào danh sách ở trạng thái "chờ kích hoạt";
// admin bấm Kích hoạt trên /admin thì lần kiểm tra sau tool nhận được giấy phép (ký Ed25519) kèm selectors.
// Key là vĩnh viễn; giấy phép chỉ có hạn dùng offline ngắn để tool phải hỏi lại máy chủ định kỳ
// (nhờ vậy máy bị khoá sẽ bị chặn sau tối đa OFFLINE_DAYS ngày).

const OFFLINE_DAYS = 3;
const MACHINE_ID_RE = /^FV(-[A-Z0-9]{4}){4}$/;

const json = (data, status = 200) =>
  new Response(JSON.stringify(data), { status, headers: { "content-type": "application/json; charset=utf-8" } });

const now = () => Math.floor(Date.now() / 1000);
const clip = (v, n) => (v == null ? null : String(v).slice(0, n));

// ---------- chữ ký ----------

let signingKey;
async function getSigningKey(env) {
  if (!signingKey) {
    // Bỏ khoảng trắng / dấu ngoặc lỡ dán thừa khi chạy `wrangler secret put SIGNING_KEY`.
    const text = String(env.SIGNING_KEY || "").replace(/[\s"']/g, "");
    let der;
    try { der = Uint8Array.from(atob(text), (c) => c.charCodeAt(0)); } catch { der = new Uint8Array(); }
    if (der.length !== 48) {
      throw new Error(`SIGNING_KEY sai (${der.length} byte, cần 48)` +
        (der.length === 32 ? ": có vẻ đã dán nhầm PUBLIC_KEY." : ".") +
        " Đặt lại bằng `npx wrangler secret put SIGNING_KEY`, dán đúng dòng bắt đầu bằng MC4CAQAwBQYDK2VwBCIEI");
    }
    // extractable để trang quản trị tính được khoá công khai tương ứng (mục "Kiểm tra khoá ký").
    signingKey = await crypto.subtle.importKey("pkcs8", der, { name: "Ed25519" }, true, ["sign"]);
  }
  return signingKey;
}

async function signLicense(env, machineId, selectors) {
  const issued = now();
  const payload = JSON.stringify({
    v: 1, machine_id: machineId, status: "active", issued, valid_until: issued + OFFLINE_DAYS * 86400, selectors,
  });
  const sig = await crypto.subtle.sign({ name: "Ed25519" }, await getSigningKey(env), new TextEncoder().encode(payload));
  return { payload, sig: btoa(String.fromCharCode(...new Uint8Array(sig))) };
}

async function getSelectors(env) {
  const row = await env.DB.prepare("SELECT value FROM config WHERE key = 'selectors'").first();
  return row ? JSON.parse(row.value) : null;
}

// ---------- API cho tool ----------

async function check(request, env) {
  let body;
  try { body = await request.json(); } catch { return json({ error: "bad json" }, 400); }
  const machineId = String(body.machine_id || "").toUpperCase();
  if (!MACHINE_ID_RE.test(machineId)) return json({ error: "Mã máy không hợp lệ" }, 400);

  const cf = request.cf || {};
  const ip = request.headers.get("CF-Connecting-IP") || "";
  const t = now();
  await env.DB.prepare(
    `INSERT INTO machines (machine_id, status, created_at, last_seen, last_ip, country, region, city, app_version, hostname)
     VALUES (?1, 'pending', ?2, ?2, ?3, ?4, ?5, ?6, ?7, ?8)
     ON CONFLICT(machine_id) DO UPDATE SET last_seen = ?2, last_ip = ?3, country = ?4, region = ?5, city = ?6,
       app_version = ?7, hostname = ?8`
  ).bind(machineId, t, ip, clip(cf.country, 8), clip(cf.region, 64), clip(cf.city, 64),
         clip(body.app_version, 32), clip(body.hostname, 64)).run();

  const row = await env.DB.prepare("SELECT status FROM machines WHERE machine_id = ?1").bind(machineId).first();
  if (row.status !== "active") return json({ status: row.status });
  return json({ status: "active", license: await signLicense(env, machineId, await getSelectors(env)) });
}

// ---------- trang quản trị (Basic Auth bằng ADMIN_PASSWORD) ----------

function authorized(request, env) {
  const header = request.headers.get("Authorization") || "";
  if (!header.startsWith("Basic ") || !env.ADMIN_PASSWORD) return false;
  let password = "";
  try { password = atob(header.slice(6)).split(":").slice(1).join(":"); } catch { return false; }
  const a = new TextEncoder().encode(password), b = new TextEncoder().encode(env.ADMIN_PASSWORD);
  if (a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a[i] ^ b[i];
  return diff === 0;
}

async function admin(request, env, url) {
  if (!authorized(request, env)) {
    return new Response("Cần đăng nhập", { status: 401, headers: { "WWW-Authenticate": 'Basic realm="FlowVideo admin", charset="UTF-8"' } });
  }
  const path = url.pathname;
  if (path === "/admin" || path === "/admin/") {
    return new Response(ADMIN_HTML, { headers: { "content-type": "text/html; charset=utf-8" } });
  }
  if (path === "/admin/api/machines" && request.method === "GET") {
    const { results } = await env.DB.prepare("SELECT * FROM machines ORDER BY COALESCE(last_seen, created_at) DESC").all();
    return json({ machines: results });
  }
  if (path === "/admin/api/machines" && request.method === "POST") {
    const body = await request.json().catch(() => ({}));
    const machineId = String(body.machine_id || "").trim().toUpperCase();
    if (!MACHINE_ID_RE.test(machineId)) return json({ error: "Mã máy không hợp lệ (dạng FV-XXXX-XXXX-XXXX-XXXX)" }, 400);
    const t = now();
    await env.DB.prepare(
      `INSERT INTO machines (machine_id, status, note, created_at, activated_at) VALUES (?1, 'active', ?2, ?3, ?3)
       ON CONFLICT(machine_id) DO UPDATE SET status = 'active', note = ?2, activated_at = ?3`
    ).bind(machineId, clip(body.note || "", 200), t).run();
    return json({ ok: true });
  }
  const m = path.match(/^\/admin\/api\/machines\/(FV(?:-[A-Z0-9]{4}){4})$/);
  if (m && request.method === "POST") {
    const body = await request.json().catch(() => ({}));
    if (body.status !== undefined) {
      if (!["active", "blocked", "pending"].includes(body.status)) return json({ error: "Trạng thái không hợp lệ" }, 400);
      await env.DB.prepare(
        "UPDATE machines SET status = ?2, activated_at = CASE WHEN ?2 = 'active' THEN ?3 ELSE activated_at END WHERE machine_id = ?1"
      ).bind(m[1], body.status, now()).run();
    }
    if (body.note !== undefined) {
      await env.DB.prepare("UPDATE machines SET note = ?2 WHERE machine_id = ?1").bind(m[1], clip(body.note, 200)).run();
    }
    return json({ ok: true });
  }
  if (m && request.method === "DELETE") {
    await env.DB.prepare("DELETE FROM machines WHERE machine_id = ?1").bind(m[1]).run();
    return json({ ok: true });
  }
  if (path === "/admin/api/key-check" && request.method === "GET") {
    // Thử SIGNING_KEY và trả về khoá công khai tương ứng để so với public_key trong license.json của tool.
    try {
      const jwk = await crypto.subtle.exportKey("jwk", await getSigningKey(env));
      const publicKey = btoa(atob(jwk.x.replace(/-/g, "+").replace(/_/g, "/")));
      return json({ ok: true, public_key: publicKey });
    } catch (e) {
      signingKey = undefined;
      return json({ ok: false, error: String(e && e.message || e) });
    }
  }
  if (path === "/admin/api/selectors" && request.method === "GET") {
    const row = await env.DB.prepare("SELECT value FROM config WHERE key = 'selectors'").first();
    return json({ selectors: row ? row.value : "" });
  }
  if (path === "/admin/api/selectors" && request.method === "PUT") {
    const body = await request.json().catch(() => ({}));
    try { JSON.parse(body.selectors); } catch (e) { return json({ error: "Selectors không phải JSON hợp lệ: " + e.message }, 400); }
    await env.DB.prepare("INSERT INTO config (key, value) VALUES ('selectors', ?1) ON CONFLICT(key) DO UPDATE SET value = ?1")
      .bind(body.selectors).run();
    return json({ ok: true });
  }
  return json({ error: "not found" }, 404);
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    try {
      if (url.pathname === "/api/check" && request.method === "POST") return await check(request, env);
      if (url.pathname.startsWith("/admin")) return await admin(request, env, url);
      return new Response("FlowVideo license server", { status: 200 });
    } catch (e) {
      return json({ error: String(e && e.message || e) }, 500);
    }
  },
};

const ADMIN_HTML = `<!doctype html>
<html lang="vi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>FlowVideo Admin</title>
<style>
  :root { color-scheme: light; --bg:#f5f6f8; --panel:#fff; --text:#1d2330; --muted:#6b7280; --line:#e3e6eb; --accent:#2563eb; --ok:#15803d; --warn:#b45309; --err:#b91c1c; --chip:#eef1f5; }
  @media (prefers-color-scheme: dark) { :root { color-scheme: dark; --bg:#12151b; --panel:#1b1f27; --text:#e6e8ec; --muted:#9aa3b2; --line:#2b313c; --accent:#4f8cff; --ok:#4ade80; --warn:#fbbf24; --err:#f87171; --chip:#252b35; } }
  * { box-sizing: border-box; }
  body { margin:0; background:var(--bg); color:var(--text); font:14px/1.45 system-ui,"Segoe UI",sans-serif; }
  main { max-width:1200px; margin:0 auto; padding:16px; display:grid; gap:16px; }
  h1 { font-size:18px; margin:0; }
  section { background:var(--panel); border:1px solid var(--line); border-radius:10px; padding:14px 16px; }
  h2 { font-size:15px; margin:0 0 10px; }
  .row { display:flex; flex-wrap:wrap; gap:8px; align-items:center; }
  input, textarea { font:inherit; color:var(--text); background:var(--bg); border:1px solid var(--line); border-radius:7px; padding:7px 9px; }
  textarea { width:100%; min-height:260px; font-family:ui-monospace,Consolas,monospace; font-size:12.5px; }
  button { font:inherit; border:1px solid var(--line); background:var(--chip); color:var(--text); padding:5px 11px; border-radius:7px; cursor:pointer; }
  button.primary { background:var(--accent); border-color:var(--accent); color:#fff; }
  button.danger { color:var(--err); }
  .tablewrap { overflow-x:auto; }
  table { border-collapse:collapse; width:100%; min-width:900px; }
  th, td { text-align:left; padding:8px 6px; border-bottom:1px solid var(--line); vertical-align:top; }
  th { color:var(--muted); font-weight:600; font-size:12.5px; }
  td.mono { font-family:ui-monospace,Consolas,monospace; white-space:nowrap; }
  .badge { font-size:12px; padding:2px 8px; border-radius:99px; background:var(--chip); white-space:nowrap; }
  .active { color:var(--ok); } .pending { color:var(--warn); } .blocked { color:var(--err); }
  .muted { color:var(--muted); font-size:12.5px; }
  .note { width:160px; }
  .filters button.sel { outline:2px solid var(--accent); }
  #toast { position:fixed; bottom:16px; left:50%; transform:translateX(-50%); background:var(--text); color:var(--bg); padding:8px 14px; border-radius:8px; opacity:0; transition:opacity .2s; }
  #toast.show { opacity:1; }
</style>
</head>
<body>
<main>
  <div class="row"><h1>FlowVideo Admin</h1><span class="muted" id="summary"></span></div>

  <section>
    <h2>Thêm key mới</h2>
    <div class="row">
      <input id="newId" placeholder="FV-XXXX-XXXX-XXXX-XXXX" size="28">
      <input id="newNote" placeholder="Ghi chú (tên khách...)" size="30">
      <button class="primary" id="btnAdd">Thêm và kích hoạt</button>
    </div>
    <p class="muted">Máy mở tool lần đầu sẽ tự hiện trong danh sách dưới đây với trạng thái "Chờ kích hoạt", chỉ cần bấm Kích hoạt.</p>
  </section>

  <section>
    <div class="row" style="justify-content:space-between">
      <h2>Danh sách máy</h2>
      <div class="row filters">
        <button data-f="all" class="sel">Tất cả</button><button data-f="pending">Chờ kích hoạt</button>
        <button data-f="active">Đang dùng</button><button data-f="blocked">Bị khoá</button>
        <input id="search" placeholder="Tìm mã máy, ghi chú, nơi...">
      </div>
    </div>
    <div class="tablewrap"><table>
      <thead><tr><th>Mã máy</th><th>Trạng thái</th><th>Ghi chú</th><th>Vị trí</th><th>Tên máy / bản tool</th><th>Lần cuối</th><th>Tạo lúc</th><th></th></tr></thead>
      <tbody id="rows"></tbody>
    </table></div>
  </section>

  <section>
    <h2>Kiểm tra khoá ký</h2>
    <p class="muted">Kiểm tra SIGNING_KEY đặt trên Cloudflare có dùng được không, và có khớp với PUBLIC_KEY trong flow_video/license.json không.</p>
    <div class="row">
      <input id="pubKey" placeholder="Dán public_key trong license.json để so" size="60">
      <button class="primary" id="btnKey">Kiểm tra</button>
    </div>
    <p id="keyResult" style="margin-bottom:0"></p>
  </section>

  <section>
    <h2>Selectors (cách tool tìm nút trên Google Flow)</h2>
    <p class="muted">Gửi xuống mọi máy đã kích hoạt ở lần kiểm tra tiếp theo (tối đa vài giờ, hoặc khi mở lại tool). Dán nội dung file flow_video/selectors.json vào đây.</p>
    <textarea id="selectors" spellcheck="false"></textarea>
    <div class="row" style="margin-top:8px"><button class="primary" id="btnSaveSel">Lưu selectors</button></div>
  </section>
</main>
<div id="toast"></div>
<script>
const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const STATUS = { pending: "Chờ kích hoạt", active: "Đang dùng", blocked: "Bị khoá" };
let machines = [], filter = "all";
function toast(m) { const t = $("toast"); t.textContent = m; t.classList.add("show"); clearTimeout(toast.t); toast.t = setTimeout(() => t.classList.remove("show"), 3000); }
async function api(path, opts = {}) {
  const res = await fetch(path, { headers: { "content-type": "application/json" }, ...opts });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || res.statusText);
  return data;
}
const fmt = (t) => t ? new Date(t * 1000).toLocaleString("vi-VN") : "—";
const flag = (cc) => cc && /^[A-Z]{2}$/.test(cc) ? String.fromCodePoint(...[...cc].map((c) => 127397 + c.charCodeAt(0))) + " " : "";
function render() {
  const q = $("search").value.trim().toLowerCase();
  const list = machines.filter((m) => (filter === "all" || m.status === filter) &&
    (!q || [m.machine_id, m.note, m.city, m.region, m.country, m.hostname, m.last_ip].join(" ").toLowerCase().includes(q)));
  $("rows").innerHTML = list.map((m) => \`<tr data-id="\${esc(m.machine_id)}">
    <td class="mono">\${esc(m.machine_id)}</td>
    <td><span class="badge \${esc(m.status)}">\${esc(STATUS[m.status] || m.status)}</span></td>
    <td><input class="note" value="\${esc(m.note)}" data-act="note"></td>
    <td>\${flag(m.country)}\${esc([m.city, m.region, m.country].filter(Boolean).join(", ") || "—")}<div class="muted">\${esc(m.last_ip || "")}</div></td>
    <td>\${esc(m.hostname || "—")}<div class="muted">\${esc(m.app_version || "")}</div></td>
    <td>\${fmt(m.last_seen)}</td>
    <td>\${fmt(m.created_at)}</td>
    <td class="row">
      \${m.status !== "active" ? '<button class="primary" data-act="active">Kích hoạt</button>' : ""}
      \${m.status === "active" ? '<button data-act="blocked">Khoá</button>' : ""}
      <button class="danger" data-act="delete">Xoá</button>
    </td></tr>\`).join("") || '<tr><td colspan="8" class="muted">Không có máy nào.</td></tr>';
  const c = (s) => machines.filter((m) => m.status === s).length;
  $("summary").textContent = \`\${machines.length} máy · \${c("active")} đang dùng · \${c("pending")} chờ kích hoạt · \${c("blocked")} bị khoá\`;
}
async function load() { machines = (await api("/admin/api/machines")).machines; render(); }
$("rows").addEventListener("click", async (e) => {
  const act = e.target.dataset.act, id = e.target.closest("tr")?.dataset.id;
  if (!act || act === "note" || !id) return;
  try {
    if (act === "delete") {
      if (!confirm("Xoá key của máy " + id + "? Máy đó sẽ bị khoá ở lần kiểm tra tiếp theo (và hiện lại ở trạng thái chờ nếu còn mở tool).")) return;
      await api("/admin/api/machines/" + id, { method: "DELETE" });
    } else {
      await api("/admin/api/machines/" + id, { method: "POST", body: JSON.stringify({ status: act }) });
    }
    toast("Đã cập nhật"); load();
  } catch (err) { toast(err.message); }
});
$("rows").addEventListener("change", async (e) => {
  if (e.target.dataset.act !== "note") return;
  try { await api("/admin/api/machines/" + e.target.closest("tr").dataset.id, { method: "POST", body: JSON.stringify({ note: e.target.value }) }); toast("Đã lưu ghi chú"); }
  catch (err) { toast(err.message); }
});
document.querySelectorAll(".filters button").forEach((b) => b.onclick = () => {
  filter = b.dataset.f; document.querySelectorAll(".filters button").forEach((x) => x.classList.toggle("sel", x === b)); render();
});
$("search").oninput = render;
$("btnAdd").onclick = async () => {
  try {
    await api("/admin/api/machines", { method: "POST", body: JSON.stringify({ machine_id: $("newId").value, note: $("newNote").value }) });
    $("newId").value = $("newNote").value = ""; toast("Đã thêm và kích hoạt"); load();
  } catch (err) { toast(err.message); }
};
$("btnSaveSel").onclick = async () => {
  try { await api("/admin/api/selectors", { method: "PUT", body: JSON.stringify({ selectors: $("selectors").value }) }); toast("Đã lưu selectors"); }
  catch (err) { toast(err.message); }
};
$("btnKey").onclick = async () => {
  const out = $("keyResult");
  try {
    const r = await api("/admin/api/key-check");
    if (!r.ok) { out.className = "blocked"; out.textContent = "✗ SIGNING_KEY không dùng được: " + r.error; return; }
    const pasted = $("pubKey").value.replace(/[\\s"']/g, "");
    if (!pasted) { out.className = "active"; out.textContent = "✓ SIGNING_KEY dùng được. PUBLIC_KEY tương ứng: " + r.public_key; return; }
    const same = pasted === r.public_key;
    out.className = same ? "active" : "blocked";
    out.textContent = same ? "✓ SIGNING_KEY đúng và khớp với PUBLIC_KEY trong license.json."
      : "✗ Không khớp. PUBLIC_KEY ứng với SIGNING_KEY trên server là: " + r.public_key +
        " (sửa license.json theo giá trị này rồi build lại exe, hoặc đặt lại SIGNING_KEY cho đúng cặp).";
  } catch (err) { out.className = "blocked"; out.textContent = err.message; }
};
api("/admin/api/selectors").then((r) => { $("selectors").value = r.selectors; });
load(); setInterval(load, 15000);
</script>
</body>
</html>`;
