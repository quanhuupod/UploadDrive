import { Link, useFetcher, useNavigate } from "react-router";
import { useEffect, useRef, useState } from "react";
import { Camera, Download, Loader2, RefreshCw, ShoppingBag } from "lucide-react";
import type { Route } from "./+types/photobooth";
import { getBrand, listProducts } from "~/lib/models.server";
import { cn, vnd } from "~/lib/format";
import { TwoTone } from "~/components/two-tone";

export const meta: Route.MetaFunction = () => [{ title: "Photobooth online — chụp ảnh in lên quà" }];

export async function loader() {
  // sản phẩm in dải ảnh: gắn tag "photobooth" trong admin
  const product = listProducts({ tag: "photobooth", perPage: 1 }).items[0] ?? null;
  return { product, brandName: getBrand().name };
}

const FRAMES = [
  { id: "cream", bg: "#fffaf4", ink: "#3a2c28", label: "Kem" },
  { id: "coral", bg: "#ef6a3f", ink: "#ffffff", label: "San hô" },
  { id: "mint", bg: "#dff3ea", ink: "#2f8f6b", label: "Bạc hà" },
  { id: "night", bg: "#1f1a2e", ink: "#f6c445", label: "Đêm" },
];
const SHOTS = 4;

export default function Photobooth({ loaderData: { product, brandName } }: Route.ComponentProps) {
  const video = useRef<HTMLVideoElement>(null);
  const [stream, setStream] = useState<MediaStream | null>(null);
  const [shots, setShots] = useState<string[]>([]);
  const [count, setCount] = useState<number | null>(null);
  const [frame, setFrame] = useState(FRAMES[0]);
  const [caption, setCaption] = useState("");
  const [strip, setStrip] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const save = useFetcher<{ url?: string; error?: string }>();
  const cart = useFetcher<{ added?: boolean }>();
  const navigate = useNavigate();

  useEffect(() => () => stream?.getTracks().forEach((t) => t.stop()), [stream]);
  useEffect(() => {
    if (video.current && stream) video.current.srcObject = stream;
  }, [stream]);

  async function start() {
    setError(null);
    try {
      const s = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "user", width: 1280, height: 960 }, audio: false });
      setStream(s);
    } catch {
      setError("Không mở được camera. Hãy cho phép trình duyệt dùng camera rồi thử lại.");
    }
  }

  function snap() {
    const v = video.current!;
    const c = document.createElement("canvas");
    const w = 640, h = 480;
    c.width = w; c.height = h;
    const ctx = c.getContext("2d")!;
    const s = Math.max(w / v.videoWidth, h / v.videoHeight);
    ctx.translate(w, 0);
    ctx.scale(-1, 1); // lật như gương
    ctx.drawImage(v, (w - v.videoWidth * s) / 2, (h - v.videoHeight * s) / 2, v.videoWidth * s, v.videoHeight * s);
    return c.toDataURL("image/jpeg", 0.92);
  }

  async function run() {
    const taken: string[] = [];
    setShots([]);
    setStrip(null);
    for (let i = 0; i < SHOTS; i++) {
      for (let n = 3; n > 0; n--) {
        setCount(n);
        await new Promise((r) => setTimeout(r, 800));
      }
      setCount(0);
      taken.push(snap());
      setShots([...taken]);
      await new Promise((r) => setTimeout(r, 300));
    }
    setCount(null);
  }

  // Ghép dải ảnh mỗi khi đủ 4 tấm / đổi khung / đổi chữ
  useEffect(() => {
    if (shots.length < SHOTS) return;
    (async () => {
      const W = 600, pad = 30, ph = 420, H = pad + SHOTS * (ph + pad) + 90;
      const c = document.createElement("canvas");
      c.width = W; c.height = H;
      const ctx = c.getContext("2d")!;
      ctx.fillStyle = frame.bg;
      ctx.fillRect(0, 0, W, H);
      for (let i = 0; i < SHOTS; i++) {
        const img = await new Promise<HTMLImageElement>((r) => { const im = new Image(); im.onload = () => r(im); im.src = shots[i]; });
        ctx.drawImage(img, pad, pad + i * (ph + pad), W - pad * 2, ph);
      }
      await document.fonts.load('40px "Pacifico"');
      ctx.fillStyle = frame.ink;
      ctx.textAlign = "center";
      ctx.font = '40px "Pacifico"';
      ctx.fillText(caption || brandName, W / 2, H - 55);
      ctx.font = '18px "Be Vietnam Pro"';
      ctx.fillText(new Date().toLocaleDateString("vi-VN"), W / 2, H - 22);
      setStrip(c.toDataURL("image/jpeg", 0.9));
    })();
  }, [shots, frame, caption, brandName]);

  useEffect(() => {
    if (save.data?.url && product) {
      const fd = new FormData();
      fd.set("intent", "cart");
      fd.set("design", save.data.url);
      cart.submit(fd, { method: "post", action: `/p/${product.slug}` });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [save.data]);
  useEffect(() => { if (cart.data?.added) navigate("/cart"); }, [cart.data, navigate]);

  const working = save.state !== "idle" || cart.state !== "idle";
  return (
    <div className="container-x py-6">
      <h1 className="section-title"><TwoTone text="Photobooth online" /></h1>
      <p className="text-black/75">Chụp liền 4 tấm, chọn khung và in thành dải ảnh kỷ niệm.</p>
      <div className="mt-6 grid gap-6 lg:grid-cols-[1fr_340px]">
        <div className="relative aspect-[4/3] overflow-hidden rounded-3xl bg-ink">
          {stream ? (
            <video ref={video} autoPlay playsInline muted className="size-full -scale-x-100 object-cover" />
          ) : (
            <div className="grid size-full place-items-center text-center text-white">
              <div>
                <Camera className="mx-auto size-12 opacity-60" />
                <button onClick={start} className="btn-primary mt-4">Bật camera</button>
                {error && <p className="mx-auto mt-3 max-w-xs text-sm text-red-300">{error}</p>}
              </div>
            </div>
          )}
          {count !== null && (
            <div className={cn("absolute inset-0 grid place-items-center font-display text-9xl font-extrabold text-white drop-shadow", count === 0 && "bg-white")}>{count || ""}</div>
          )}
          {stream && count === null && (
            <button onClick={run} className="btn-primary absolute bottom-5 left-1/2 -translate-x-1/2 !px-8 !py-3 text-base">
              {shots.length ? <><RefreshCw className="size-4" /> Chụp lại</> : <><Camera className="size-4" /> Bắt đầu chụp</>}
            </button>
          )}
          <div className="absolute right-3 top-3 flex gap-1">
            {Array.from({ length: SHOTS }).map((_, i) => <span key={i} className={cn("size-2.5 rounded-full", i < shots.length ? "bg-brand-400" : "bg-white/30")} />)}
          </div>
        </div>
        <aside className="grid h-fit gap-4">
          <div className="card grid gap-3 p-4">
            <div className="text-sm font-semibold">Khung ảnh</div>
            <div className="flex gap-2">
              {FRAMES.map((f) => (
                <button key={f.id} onClick={() => setFrame(f)} className={cn("flex-1 rounded-xl py-2 text-xs font-semibold ring-2", frame.id === f.id ? "ring-brand-500" : "ring-transparent")} style={{ background: f.bg, color: f.ink }}>{f.label}</button>
              ))}
            </div>
            <input value={caption} onChange={(e) => setCaption(e.target.value.slice(0, 24))} placeholder="Dòng chữ dưới ảnh" className="input" />
          </div>
          {strip ? (
            <div className="card grid gap-3 p-4">
              <img src={strip} alt="Dải ảnh" className="mx-auto max-h-[420px] rounded-lg shadow" />
              <a href={strip} download="photobooth.jpg" className="btn-ghost ring-1 ring-black/10"><Download className="size-4" /> Tải về</a>
              {product ? (
                <button disabled={working} onClick={() => { const fd = new FormData(); fd.set("image", strip); fd.set("productId", String(product.id)); save.submit(fd, { method: "post", action: "/api/design" }); }} className="btn-primary">
                  {working ? <Loader2 className="size-4 animate-spin" /> : <ShoppingBag className="size-4" />} In dải ảnh · {vnd(product.finalPrice)}
                </button>
              ) : (
                <p className="text-xs text-black/65">Thêm sản phẩm có tag “photobooth” trong admin để khách đặt in.</p>
              )}
            </div>
          ) : (
            <div className="card p-4 text-sm text-black/65">Ảnh của bạn chỉ xử lý trên máy, chỉ được tải lên khi bạn bấm đặt in. <Link to="/policy/bao-mat" className="underline">Chính sách bảo mật</Link></div>
          )}
        </aside>
      </div>
    </div>
  );
}
