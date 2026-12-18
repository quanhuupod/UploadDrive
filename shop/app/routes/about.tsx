import { useEffect, useRef, useState } from "react";
import { Link } from "react-router";
import {
  ArrowRight, Check, ChevronDown, Code2, Dices, HeartHandshake, ImagePlus, Lightbulb,
  Palette, Printer, Scissors, Sparkles, X,
} from "lucide-react";
import type { Route } from "./+types/about";
import { getBrand, getPage } from "~/lib/models.server";
import { sanitizeHtml } from "~/lib/sanitize.server";
import { cn } from "~/lib/format";

export const meta: Route.MetaFunction = ({ data }) => [
  { title: `Về ${data?.brand.name} · Chuyện của tụi mình` },
  { name: "description", content: `Câu chuyện phía sau ${data?.brand.name}: nơi bạn tự tay làm quà tặng, xem trước ngay và tụi mình lo phần còn lại.` },
];

export const loader = () => {
  const page = getPage("about");
  return { brand: getBrand(), html: sanitizeHtml(page?.html || "") };
};

const ITEMS = ["Cốc sứ in ảnh", "Móc khoá", "Khung ảnh gỗ", "Dải Photobooth", "Bình giữ nhiệt", "Gấu bông thêu tên", "Hộp quà bí mật", "Thiệp tự viết", "Sticker lầy lội", "Câu nói “khó đỡ”"];

const REASONS = [
  "Vừa nhận lương tháng đầu, muốn gửi bố mẹ một thứ gì đó có tên mình trên đó.",
  "Đứa bạn cùng phòng vừa thi xong, cần một cú “vỗ vai” bằng hiện vật.",
  "Lục lại ảnh cũ, thấy tấm cả nhóm méo mặt hồi đi phượt, phải in ra mới chịu.",
  "Sếp sắp nghỉ việc, cả team muốn tặng một món để sếp nhớ mãi mấy buổi họp dài.",
  "Hôm nay trời mưa, tự nhiên nhớ người ấy. Vậy thôi.",
  "Con mèo nhà bạn đáng yêu quá mức cho phép, xứng đáng có hẳn một cái cốc riêng.",
  "Kỷ niệm 100 ngày yêu nhau, mà nói “anh nhớ em” thì sến quá.",
  "Tự thưởng cho bản thân sau một tuần làm việc như siêu nhân.",
];

const CAPTIONS = ["ủa ảnh này mà cũng in ra hả trời", "hội bạn thân chính hiệu", "tặng bạn cho đỡ buồn nè"];
const FRAMES = [
  { name: "Gỗ sồi", color: "#c89a6a" },
  { name: "Trắng sữa", color: "#f4efe6" },
  { name: "Hồng đào", color: "#f6a99b" },
  { name: "Xanh bạc hà", color: "#8fd0b5" },
  { name: "Đen nhám", color: "#3a2c28" },
];

export default function About({ loaderData: { brand, html } }: Route.ComponentProps) {
  return (
    <div className="overflow-x-clip">
      <Hero brand={brand.name} />
      <Marquee items={ITEMS} className="bg-brand-500 text-white" />
      <ChapterOne brand={brand.name} />
      <ChapterTwo brand={brand.name} />
      <Marquee items={["Tụi mình chuẩn bị món quà", "Bạn gửi vào câu chuyện"]} className="bg-ink text-cream" icon="♥" reverse />
      <ChapterThree />
      <ChapterFour />
      <ChapterFive />
      <ChapterSix brand={brand.name} />
      <ChapterSeven brand={brand.name} />
      {html && (
        <section className="container-x max-w-3xl pb-16 sm:pb-24">
          <div className="card p-6 sm:p-8">
            <p className="text-xs font-bold uppercase tracking-[.2em] text-brand-600">Vài lời từ tụi mình</p>
            <div className="prose-shop mt-2" dangerouslySetInnerHTML={{ __html: html }} />
          </div>
        </section>
      )}
      <FinalCta />
    </div>
  );
}

/* ---------- building blocks ---------- */

function useReveal<T extends HTMLElement>() {
  const ref = useRef<T>(null);
  const [shown, setShown] = useState(false);
  useEffect(() => {
    const el = ref.current;
    if (!el || typeof IntersectionObserver === "undefined") return setShown(true);
    const io = new IntersectionObserver(([e]) => e.isIntersecting && (setShown(true), io.disconnect()), { threshold: 0.15 });
    io.observe(el);
    return () => io.disconnect();
  }, []);
  return { ref, className: cn("transition duration-700 motion-reduce:transition-none", shown ? "translate-y-0 opacity-100" : "translate-y-6 opacity-0") };
}

function Chapter({ no, label, title, children, tone = "cream", id }: { no: string; label: string; title: React.ReactNode; children: React.ReactNode; tone?: "cream" | "white" | "brand" | "mint"; id?: string }) {
  const r = useReveal<HTMLDivElement>();
  const bg = { cream: "bg-cream", white: "bg-white", brand: "bg-brand-50", mint: "bg-mint-100/60" }[tone];
  return (
    <section id={id} className={cn(bg, "py-16 sm:py-24")}>
      <div ref={r.ref} className={cn("container-x max-w-5xl", r.className)}>
        <p className="text-xs font-bold uppercase tracking-[.2em] text-brand-600">Chương {no} · {label}</p>
        <h2 className="mt-3 max-w-3xl font-display text-3xl leading-tight font-extrabold sm:text-5xl">{title}</h2>
        <div className="mt-8 sm:mt-10">{children}</div>
      </div>
    </section>
  );
}

function Marquee({ items, className, icon = "✦", reverse }: { items: string[]; className?: string; icon?: string; reverse?: boolean }) {
  const row = [...items, ...items, ...items];
  return (
    <div className={cn("overflow-hidden py-3 select-none", className)} aria-hidden>
      <div className={cn("flex w-max whitespace-nowrap font-display text-lg font-bold motion-safe:animate-marquee", reverse && "[animation-direction:reverse]")}>
        {[0, 1].map((k) => (
          <div key={k} className="flex gap-6 pr-6">
            {row.map((t, i) => (
              <span key={i} className="flex items-center gap-6">{t}<span className="opacity-60">{icon}</span></span>
            ))}
          </div>
        ))}
      </div>
    </div>
  );
}

/* ---------- sections ---------- */

function Hero({ brand }: { brand: string }) {
  return (
    <section className="relative bg-cream">
      <div aria-hidden className="pointer-events-none absolute -top-24 -right-24 size-80 rounded-full bg-brand-100 blur-3xl" />
      <div aria-hidden className="pointer-events-none absolute bottom-0 -left-20 size-64 rounded-full bg-mint-100 blur-3xl" />
      <div className="container-x relative max-w-5xl py-20 text-center sm:py-28">
        <span className="chip"><Sparkles className="size-3.5" /> Về {brand} · Chuyện của tụi mình</span>
        <h1 className="mx-auto mt-6 max-w-3xl font-display text-5xl leading-[1.05] font-extrabold sm:text-7xl">
          Được tặng quà thì <span className="text-brand-500">sướng.</span>
        </h1>
        <p className="mx-auto mt-4 max-w-xl font-display text-2xl font-bold text-black/50 sm:text-3xl">Đi tìm quà thì… hơi mệt.</p>
        <p className="mx-auto mt-6 max-w-xl text-lg text-black/70">
          Tụi mình muốn việc tự làm một món quà có “dấu vân tay” của bạn cũng nhẹ nhàng như bấm đặt một món đồ online. Đây là chuyện của tụi mình.
        </p>
        <a href="#chuong-1" className="btn-outline mt-8">Kéo xuống đọc tiếp <ChevronDown className="size-4 motion-safe:animate-bounce" /></a>
        <div className="mt-12 flex flex-wrap justify-center gap-2 text-sm">
          {["tự tay làm, không đụng hàng", "xem trước ngay lập tức", "tụi mình in & gói giúp"].map((t) => (
            <span key={t} className="rounded-full bg-white px-4 py-2 font-medium shadow-sm ring-1 ring-black/5">✓ {t}</span>
          ))}
        </div>
      </div>
    </section>
  );
}

function ChapterOne({ brand }: { brand: string }) {
  const steps = ["lên mạng tìm shop", "inbox hỏi giá", "gửi ảnh qua lại", "tả ý tưởng bằng lời", "đợi bản nháp", "“sửa chút xíu nha”", "lại đợi…"];
  const chat: { me?: boolean; day?: string; text: string }[] = [
    { day: "Thứ Hai", text: "" },
    { me: true, text: "shop ơi in tên với ảnh lên cốc được không ạ?" },
    { me: true, text: "tên bạn em là “Bông”, ảnh em gửi liền nè 🐰" },
    { day: "Thứ Ba", text: "" },
    { text: "Dạ được nha, mai shop gửi bản nháp cho mình ạ" },
    { day: "Thứ Năm", text: "" },
    { text: "Bản nháp của bạn đây ạ 📎 ban-nhap-v1.jpg" },
    { me: true, text: "cho chữ to hơn xíu với đổi màu hồng được hông shop 😅" },
    { day: "Thứ Sáu", text: "" },
    { text: "Dạ để shop sửa lại rồi gửi mình sau nha…" },
  ];
  return (
    <Chapter id="chuong-1" no="01" label="Chuyện bắt đầu" title="Nghe có quen không?">
      <div className="grid gap-10 lg:grid-cols-2 lg:items-start">
        <div className="space-y-5 text-lg text-black/75">
          <p>Sắp tới sinh nhật cô bạn thân. Bạn muốn tặng một thứ <b className="text-ink">chỉ hai đứa mới hiểu</b>. Và thế là hành trình bắt đầu:</p>
          <div className="flex flex-wrap gap-2">
            {steps.map((s, i) => (
              <span key={s} className="flex items-center gap-2">
                <span className="rounded-full bg-white px-3 py-1.5 text-sm font-medium shadow-sm ring-1 ring-black/5">{s}</span>
                {i < steps.length - 1 && <ArrowRight className="size-4 text-brand-400" />}
              </span>
            ))}
            <span className="rounded-full bg-brand-100 px-3 py-1.5 text-sm font-bold text-brand-700">↺ lặp lại</span>
          </div>
          <p>Nhiều khi mấy ngày trời mới thấy được mẫu. Muốn đổi sang tấm ảnh khác? Thì… đợi thêm ít hôm. <span className="whitespace-nowrap">Quen ha? 🥲</span></p>
        </div>

        <div className="card mx-auto w-full max-w-sm overflow-hidden">
          <div className="flex items-center gap-3 border-b border-black/5 bg-white px-4 py-3">
            <span className="grid size-9 place-items-center rounded-full bg-black/10 font-bold">Q</span>
            <div className="leading-tight">
              <p className="text-sm font-semibold">Tiệm Quà Ở Đâu Đó</p>
              <p className="text-xs text-black/50">thường trả lời sau vài tiếng</p>
            </div>
          </div>
          <div className="space-y-2 bg-black/[.03] px-4 py-4 text-sm">
            {chat.map((m, i) =>
              m.day ? (
                <p key={i} className="py-1 text-center text-[11px] font-semibold tracking-wide text-black/40 uppercase">{m.day}</p>
              ) : (
                <div key={i} className={cn("max-w-[80%] rounded-2xl px-3 py-2", m.me ? "ml-auto rounded-br-md bg-brand-500 text-white" : "rounded-bl-md bg-white ring-1 ring-black/5")}>{m.text}</div>
              ),
            )}
          </div>
        </div>
      </div>

      <div className="mt-12 grid items-center gap-4 sm:grid-cols-[1fr_auto_1fr]">
        <div className="card p-5 text-center">
          <p className="font-display text-xl font-bold">Một món quà “có một không hai”</p>
          <p className="mt-1 text-black/60">mất vài ngày chỉ để biết nó trông thế nào</p>
        </div>
        <span className="mx-auto font-display text-2xl font-extrabold text-brand-500">vs</span>
        <div className="card p-5 text-center">
          <p className="font-display text-xl font-bold">Một món quà có sẵn</p>
          <p className="mt-1 text-black/60">vài phút lướt điện thoại là xong</p>
        </div>
      </div>
      <p className="mx-auto mt-10 max-w-2xl text-center text-lg text-black/75">
        Tụi mình cứ băn khoăn mãi: <b className="text-ink">tặng quà vui như thế, sao khâu chuẩn bị lại cực vậy?</b> {brand} được gieo mầm từ chính câu hỏi đó. 🌱
      </p>
    </Chapter>
  );
}

function ChapterTwo({ brand }: { brand: string }) {
  const steps = [
    { t: "Chọn một món đồ", d: "Cốc, móc khoá, khung ảnh, bình nước…" },
    { t: "Thả ảnh bạn thích vào", d: "Ảnh hội bạn, ảnh dìm, ảnh hai đứa…" },
    { t: "Gõ vài chữ", d: "Một cái tên, một biệt danh, một câu “nội bộ”." },
    { t: "Ngắm thành phẩm ngay", d: "Xem trước liền tay, ưng ý thì đặt." },
  ];
  return (
    <Chapter no="02" label="Một hướng đi khác" title="Tự làm quà, mà dễ như đặt hàng online" tone="white">
      <p className="max-w-2xl text-lg text-black/75">
        Mua sắm online giờ tiện thật, nhưng cũng dễ “đụng hàng”. Nên {brand} ra đời để bạn có quà <b className="text-ink">nhanh như mua online</b>, mà món nào cũng mang dấu ấn riêng của bạn.
      </p>
      <ol className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {steps.map((s, i) => (
          <li key={s.t} className="card relative p-5">
            <span className="font-display text-4xl font-extrabold text-brand-200">0{i + 1}</span>
            <h3 className="mt-2 text-lg font-bold">{s.t}</h3>
            <p className="mt-1 text-sm text-black/60">{s.d}</p>
          </li>
        ))}
      </ol>
      <div className="mt-8 flex flex-wrap gap-3">
        {["Không cần biết thiết kế", "Không phải nhắn qua nhắn lại", "Không phải chờ ai gửi bản nháp"].map((t) => (
          <span key={t} className="flex items-center gap-2 rounded-full bg-brand-50 px-4 py-2 font-medium text-brand-700"><X className="size-4" /> {t}</span>
        ))}
      </div>
    </Chapter>
  );
}

function ChapterThree() {
  const ours = ["cốc sứ", "móc khoá", "khung ảnh gỗ", "dải photobooth", "bình giữ nhiệt", "gấu bông", "hộp quà", "thiệp", "sticker lầy lội 🤪", "câu nói “khó đỡ”"];
  const yours = [
    { k: "một cái tên", v: "Bông" },
    { k: "một tấm ảnh", v: "cả nhóm hồi năm nhất" },
    { k: "một ngày đáng nhớ", v: "20.10.2023" },
    { k: "một câu cửa miệng", v: "“thôi kệ, ăn đã”" },
    { k: "một biệt danh", v: "mà chỉ người nhận mới hiểu" },
  ];
  return (
    <Chapter no="03" label="Chia đôi việc" title="Tụi mình lo một nửa, nửa còn lại là của bạn" tone="brand">
      <div className="grid gap-5 md:grid-cols-2">
        <div className="card p-6">
          <p className="text-sm font-bold uppercase tracking-wider text-brand-600">Phần của tụi mình</p>
          <h3 className="mt-1 font-display text-2xl font-bold">Một kho đồ xinh xẻo</h3>
          <div className="mt-4 flex flex-wrap gap-2">
            {ours.map((o) => <span key={o} className="rounded-full bg-brand-50 px-3 py-1.5 text-sm font-medium">{o}</span>)}
          </div>
          <p className="mt-4 text-black/60">…mà công dụng chính là khiến người nhận bật cười.</p>
        </div>
        <div className="relative rounded-[var(--radius-card)] border-2 border-dashed border-brand-300 bg-white/60 p-6">
          <Scissors className="absolute -top-3 left-6 size-6 -rotate-90 bg-brand-50 text-brand-400" />
          <p className="text-sm font-bold uppercase tracking-wider text-brand-600">Khoảng trống dành cho bạn</p>
          <h3 className="mt-1 font-display text-2xl font-bold">Câu chuyện của bạn</h3>
          <ul className="mt-4 space-y-2">
            {yours.map((y) => (
              <li key={y.k} className="flex flex-wrap items-baseline gap-x-2 border-b border-dashed border-black/10 pb-2">
                <span className="text-black/50">{y.k}</span>
                <span className="font-display text-lg font-bold text-brand-600">{y.v}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>
      <p className="mt-8 text-center text-lg text-black/75">Tụi mình chuẩn bị món đồ, bạn đặt câu chuyện của mình vào đó.</p>
    </Chapter>
  );
}

function ChapterFour() {
  const [photo, setPhoto] = useState<string | null>(null);
  const [caption, setCaption] = useState("Bông ơi, sinh nhật vui nha!");
  const [frame, setFrame] = useState(0);
  const fileRef = useRef<HTMLInputElement>(null);
  useEffect(() => () => { if (photo) URL.revokeObjectURL(photo); }, [photo]);
  const f = FRAMES[frame];
  const dark = f.name === "Đen nhám";

  return (
    <Chapter no="04" label="Thử là ghiền" title="Không rành thiết kế? Không sao. Thật đó!" tone="white">
      <p className="max-w-2xl text-lg text-black/75">
        Nhiều khi bạn đã thấy món quà trong đầu rồi, chỉ là hơi khó tả cho người khác hiểu. Nên tụi mình làm sẵn mẫu, việc của bạn là thay ảnh, đổi màu, viết lời nhắn. Thử ngay bên dưới nè 👇
      </p>
      <div className="mt-8 grid gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
        <div className="card space-y-6 p-5 sm:p-6">
          <div>
            <h4 className="font-bold">1 · Thêm ảnh</h4>
            <button type="button" onClick={() => fileRef.current?.click()} className="btn-outline mt-2 w-full">
              <ImagePlus className="size-4" /> {photo ? "Đổi ảnh khác" : "Chọn ảnh của bạn"}
            </button>
            <p className="mt-1.5 text-xs text-black/50">Ảnh chỉ hiển thị trên máy bạn, không tải lên đâu cả.</p>
            <input ref={fileRef} type="file" accept="image/*" hidden onChange={(e) => {
              const file = e.target.files?.[0];
              if (file) setPhoto(URL.createObjectURL(file));
              e.target.value = "";
            }} />
          </div>
          <div>
            <h4 className="font-bold">2 · Gõ vài chữ</h4>
            <input className="input mt-2" value={caption} maxLength={40} onChange={(e) => setCaption(e.target.value)} aria-label="Lời nhắn" />
            <div className="mt-2 flex flex-wrap gap-2">
              {CAPTIONS.map((c) => (
                <button key={c} type="button" onClick={() => setCaption(c)} className="rounded-full bg-black/5 px-3 py-1 text-xs hover:bg-brand-50">↳ {c}</button>
              ))}
            </div>
          </div>
          <div>
            <h4 className="font-bold">3 · Màu khung · <span className="font-normal text-black/60">{f.name}</span></h4>
            <div className="mt-2 flex gap-3">
              {FRAMES.map((fr, i) => (
                <button key={fr.name} type="button" onClick={() => setFrame(i)} aria-label={fr.name} aria-pressed={i === frame}
                  className={cn("grid size-10 place-items-center rounded-full ring-2 ring-offset-2 transition", i === frame ? "ring-brand-500" : "ring-transparent")}
                  style={{ background: fr.color }}>
                  {i === frame && <Check className={cn("size-4", fr.name === "Đen nhám" ? "text-white" : "text-ink")} />}
                </button>
              ))}
            </div>
          </div>
        </div>

        <div className="flex flex-col items-center justify-center rounded-[var(--radius-card)] bg-gradient-to-br from-brand-50 to-mint-100 p-6">
          <p className="mb-4 text-xs font-bold uppercase tracking-widest text-black/40">Xem trước trực tiếp</p>
          <div className="w-full max-w-[280px] -rotate-2 rounded-md p-3 pb-4 shadow-xl transition-colors" style={{ background: f.color }}>
            <div className="bg-white p-2.5 pb-3">
              <div className="aspect-square w-full overflow-hidden bg-brand-100">
                {photo
                  ? <img src={photo} alt="Ảnh bạn chọn" className="size-full object-cover" />
                  : <img src="/placeholder/frame.svg" alt="" className="size-full object-cover" />}
              </div>
              <p className="mt-3 min-h-[1.75rem] text-center font-display text-lg leading-tight font-bold break-words">{caption || " "}</p>
            </div>
          </div>
          <p className={cn("mt-5 text-xs", dark ? "text-black/60" : "text-black/50")}>Khung ảnh gỗ · 15×15 cm</p>
        </div>
      </div>
      <div className="mt-8 grid gap-3 text-black/75 sm:grid-cols-3">
        <p><b className="text-ink">Muốn đổi ảnh?</b> Đổi luôn.</p>
        <p><b className="text-ink">Muốn viết câu khác?</b> Gõ lại.</p>
        <p><b className="text-ink">Chưa biết chọn gì?</b> Cứ nghịch, biết đâu lại ra ý hay hơn.</p>
      </div>
      <p className="mt-6 text-lg text-black/75">Còn biến thiết kế trên màn hình thành <b className="text-ink">món quà cầm được trên tay</b>? Để tụi mình lo.</p>
      <Link to="/studio" className="btn-primary mt-6">Mở Studio thiết kế đầy đủ <ArrowRight className="size-4" /></Link>
    </Chapter>
  );
}

function ChapterFive() {
  return (
    <Chapter no="05" label="Lúc mở hộp" title="Rồi khoảnh khắc người ấy mở quà…" tone="mint">
      <div className="grid items-center gap-10 md:grid-cols-2">
        <div className="space-y-5 text-lg text-black/75">
          <p>Tụi mình hay hình dung cảnh bạn ấy mở hộp, thấy tấm ảnh cả nhóm hồi năm nhất rồi phá lên cười. Một lúc sau, điện thoại bạn rung lên…</p>
          <p className="font-display text-2xl leading-snug font-bold text-ink">Món quà đâu cần đắt. Chỉ cần người nhận nghĩ: “à, hoá ra người này nhớ mình thật.”</p>
        </div>
        <div className="mx-auto w-full max-w-[300px] rounded-[2.5rem] bg-ink p-3 shadow-2xl">
          <div className="rounded-[2rem] bg-gradient-to-b from-brand-300 to-brand-500 px-4 pt-10 pb-12">
            <p className="text-center text-5xl font-light text-white tabular-nums">21:47</p>
            <p className="text-center text-sm text-white/80">Thứ Bảy</p>
            <div className="mt-8 space-y-3">
              {[{ t: "vừa xong", m: "trời ơi sao mày còn giữ cái ảnh này 😭😭" }, { t: "1 phút trước", m: "cảm ơn nha, tao thích lắm luôn á" }].map((n) => (
                <div key={n.t} className="rounded-2xl bg-white/85 p-3 shadow backdrop-blur">
                  <div className="flex justify-between text-xs text-black/50"><span className="font-semibold text-ink">Bông 🐰</span><span>{n.t}</span></div>
                  <p className="mt-1 text-sm">{n.m}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </Chapter>
  );
}

function ChapterSix({ brand }: { brand: string }) {
  const team = [
    { icon: Code2, t: "Hội gõ code", d: "Mày mò để việc tự thiết kế ngày càng dễ hơn." },
    { icon: Palette, t: "Hội vẽ vời", d: "Vẽ mẫu xinh, thỉnh thoảng hơi “dị” một chút." },
    { icon: Lightbulb, t: "Hội nghĩ món mới", d: "Họp mỗi tuần xem nên ra thêm món gì vui." },
    { icon: Printer, t: "Hội xưởng in", d: "Soi từng nét in trước khi đóng hộp." },
    { icon: HeartHandshake, t: "Hội chăm khách", d: "Trực tin nhắn, gỡ rối từng đơn cho tới khi quà tới tay." },
  ];
  return (
    <Chapter no="06" label="Sau màn hình" title={`Những người đứng sau ${brand}`}>
      <p className="max-w-2xl text-lg text-black/75">Phía sau màn hình là một nhóm nhỏ thích code, thích vẽ, thích làm đồ xinh, và thỉnh thoảng thích cả những ý tưởng hơi “trời ơi đất hỡi”.</p>
      <div className="mt-8 grid grid-cols-2 gap-3 sm:gap-4 lg:grid-cols-5">
        {team.map(({ icon: Icon, t, d }) => (
          <div key={t} className="card p-4 last:col-span-2 sm:p-5 lg:last:col-span-1">
            <span className="grid size-11 place-items-center rounded-2xl bg-brand-50 text-brand-600"><Icon className="size-5" /></span>
            <h4 className="mt-3 font-bold">{t}</h4>
            <p className="mt-1 text-sm text-black/60">{d}</p>
          </div>
        ))}
      </div>
      <div className="mt-10 grid gap-5 text-lg text-black/75 md:grid-cols-2">
        <p>Mỗi ngày tụi mình làm ra rất nhiều món quà. Có món bạn đã ấp ủ từ lâu, dành cho một người rất quan trọng. Tụi mình luôn ghi nhớ điều đó.</p>
        <p>{brand} vẫn còn non trẻ, như cái tên của nó. Còn nhiều ý tưởng chưa kịp làm, nhiều thứ muốn làm tốt hơn. Mong mỗi lần bạn ghé lại, sẽ có thêm vài điều hay ho mới. <span className="whitespace-nowrap">🌱 đang lớn lên từng ngày</span></p>
      </div>
    </Chapter>
  );
}

function ChapterSeven({ brand }: { brand: string }) {
  const [idx, setIdx] = useState(0);
  const [spin, setSpin] = useState(false);
  const draw = () => {
    setSpin(true);
    setIdx((i) => {
      let n = i;
      while (n === i) n = Math.floor(Math.random() * REASONS.length);
      return n;
    });
    setTimeout(() => setSpin(false), 400);
  };
  return (
    <Chapter no="07" label="Lý do để tặng" title={<>Hôm nay là dịp gì mà tặng quà? <span className="text-brand-500">Chẳng cần dịp gì cả.</span></>} tone="white">
      <div className="grid gap-4 md:grid-cols-3">
        {REASONS.slice(0, 3).map((r) => (
          <blockquote key={r} className="card p-5 text-black/75"><span className="font-display text-4xl leading-none text-brand-300">“</span><p className="-mt-2">{r}</p></blockquote>
        ))}
      </div>
      <div className="mt-10 rounded-[var(--radius-card)] bg-brand-500 p-6 text-center text-white sm:p-10">
        <p className="text-sm font-semibold text-white/80">Bấm để bốc thử một lý do tặng quà hôm nay 🎲</p>
        <p aria-live="polite" className={cn("mx-auto mt-4 min-h-[4.5rem] max-w-2xl font-display text-2xl leading-snug font-bold transition sm:text-3xl", spin && "scale-95 opacity-40")}>
          {REASONS[idx]}
        </p>
        <button type="button" onClick={draw} className="btn mt-6 bg-white text-brand-600 hover:bg-brand-50">
          <Dices className={cn("size-4", spin && "motion-safe:animate-spin")} /> Bốc lý do khác
        </button>
      </div>
      <div className="mx-auto mt-10 max-w-2xl space-y-4 text-center text-lg text-black/75">
        <p>Có khi đang lựa đồ cho mình, vừa thấy một món đã nghĩ ngay: “cái này hợp với nó ghê!”. Vậy là đủ lý do rồi. Và nhớ thỉnh thoảng tặng cho chính mình nữa nha! 💝</p>
        <p>Lần tới, nếu đang loay hoay chọn quà mà bạn chợt nhớ tới {brand}, tụi mình vui lắm.</p>
      </div>
    </Chapter>
  );
}

function FinalCta() {
  return (
    <section className="bg-ink py-20 text-center text-cream sm:py-28">
      <div className="container-x max-w-3xl">
        <h2 className="font-display text-4xl leading-tight font-extrabold sm:text-5xl">Một món quà nhỏ, cho một người chẳng nhỏ chút nào.</h2>
        <div className="mt-8 flex flex-wrap justify-center gap-3">
          <Link to="/studio" className="btn-primary px-7 py-3 text-base">Bắt đầu làm quà <ArrowRight className="size-4" /></Link>
          <Link to="/products" className="btn border border-white/30 px-7 py-3 text-base text-white hover:bg-white/10">Xem sản phẩm</Link>
        </div>
      </div>
    </section>
  );
}
