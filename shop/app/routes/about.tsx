import { useEffect, useRef, useState } from "react";
import { Link } from "react-router";
import {
  ArrowRight, Check, Code2, Dices, HeartHandshake, ImagePlus, Lightbulb,
  MessageCircleHeart, Palette, Printer, Scissors, Sparkles, X,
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

/** Adds `.in` to every [data-rv] element as it scrolls into view (CSS in app.css). */
function useScrollReveal() {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const root = ref.current;
    if (!root || typeof IntersectionObserver === "undefined") return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    root.classList.add("rv-on");
    const io = new IntersectionObserver(
      (entries) => entries.forEach((e) => {
        if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); }
      }),
      { threshold: 0.12, rootMargin: "0px 0px -40px 0px" },
    );
    root.querySelectorAll("[data-rv]").forEach((el) => io.observe(el));
    return () => io.disconnect();
  }, []);
  return ref;
}

export default function About({ loaderData: { brand, html } }: Route.ComponentProps) {
  const ref = useScrollReveal();
  return (
    <div ref={ref} className="overflow-x-clip">
      <Hero brand={brand.name} />
      <Marquee items={ITEMS} className="-rotate-[1.5deg] bg-brand-500 text-white" />
      <ChapterOne brand={brand.name} />
      <ChapterTwo brand={brand.name} />
      <Marquee items={["Tụi mình chuẩn bị món quà", "Bạn gửi vào câu chuyện"]} className="rotate-[1.2deg] bg-ink text-cream" icon="♥" reverse />
      <ChapterThree />
      <ChapterFour />
      <ChapterFive />
      <ChapterSix brand={brand.name} />
      <ChapterSeven brand={brand.name} />
      {html && (
        <section className="container-x max-w-3xl pb-16 sm:pb-24">
          <div data-rv="" className="card p-6 sm:p-8">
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

function Chapter({ no, label, title, children, tone = "cream", id }: { no: string; label: string; title: React.ReactNode; children: React.ReactNode; tone?: "cream" | "white" | "brand" | "mint"; id?: string }) {
  const bg = { cream: "bg-cream", white: "bg-white", brand: "bg-brand-50", mint: "bg-mint-100/60" }[tone];
  return (
    <section id={id} className={cn(bg, "scroll-mt-[var(--header-h)] py-16 sm:py-24")}>
      <div className="container-x max-w-5xl">
        <p data-rv="" className="flex items-center gap-3 text-xs font-bold uppercase tracking-[.2em] text-brand-600">
          <span className="h-0.5 w-8 rounded bg-current" /> Chương {no} · {label}
        </p>
        <h2 data-rv="1" className="mt-3 max-w-3xl font-display text-3xl leading-tight font-extrabold sm:text-5xl">{title}</h2>
        <div className="mt-8 sm:mt-10">{children}</div>
      </div>
    </section>
  );
}

function Marquee({ items, className, icon = "✦", reverse }: { items: string[]; className?: string; icon?: string; reverse?: boolean }) {
  const row = [...items, ...items, ...items];
  return (
    <div className={cn("relative z-10 -mx-[5%] my-6 w-[110%] overflow-hidden border-y-2 border-ink py-3 shadow-md select-none", className)} aria-hidden>
      <div className={cn("flex w-max whitespace-nowrap font-display text-lg font-bold uppercase sm:text-2xl motion-safe:animate-marquee", reverse && "[animation-direction:reverse] [animation-duration:48s]")}>
        {[0, 1].map((k) => (
          <div key={k} className="flex gap-6 pr-6">
            {row.map((t, i) => (
              <span key={i} className="flex items-center gap-6">{t}<span className="text-brand-200">{icon}</span></span>
            ))}
          </div>
        ))}
      </div>
    </div>
  );
}

/* ---------- sections ---------- */

function Hero({ brand }: { brand: string }) {
  const stickers = [
    { t: "tự tay làm quà ✂", c: "top-24 left-[4%] bg-[#ffe08a] rotate-[-8deg]", d: "0s" },
    { t: "không đụng hàng 🙅", c: "top-64 right-[6%] bg-mint-100 rotate-[6deg]", d: "-1.5s" },
    { t: "xem trước liền tay 👀", c: "bottom-28 left-[8%] bg-brand-100 rotate-[4deg]", d: "-3s" },
  ];
  return (
    <section className="relative bg-cream">
      <div aria-hidden className="pointer-events-none absolute inset-0 bg-[radial-gradient(rgb(239_106_63/.16)_1.4px,transparent_1.4px)] [background-size:22px_22px] [mask-image:linear-gradient(to_bottom,#000_50%,transparent)]" />
      <div aria-hidden className="pointer-events-none absolute -top-24 -right-24 size-80 rounded-full bg-brand-100 blur-3xl" />
      <div aria-hidden className="pointer-events-none absolute bottom-0 -left-20 size-64 rounded-full bg-mint-100 blur-3xl" />

      {stickers.map((s) => (
        <span key={s.t} aria-hidden style={{ animationDelay: s.d }}
          className={cn("absolute z-[1] hidden rounded-full border-2 border-ink px-4 py-2 text-sm font-extrabold whitespace-nowrap shadow-[3px_3px_0_var(--color-ink)] lg:block motion-safe:animate-bob", s.c)}>
          {s.t}
        </span>
      ))}
      <Starburst className="absolute top-3 right-3 z-[1] size-16 sm:top-12 sm:right-[18%] sm:size-28" />

      <div className="container-x relative max-w-5xl py-20 text-center sm:py-28">
        <span data-rv="" className="chip"><Sparkles className="size-3.5" /> Về {brand} · Chuyện của tụi mình</span>
        <h1 data-rv="1" className="mx-auto mt-6 max-w-3xl font-display text-5xl leading-[1.15] font-extrabold sm:text-7xl">
          Được tặng quà thì{" "}
          <span className="relative inline-block text-brand-500">
            sướng.
            <svg aria-hidden viewBox="0 0 200 20" preserveAspectRatio="none" className="absolute -bottom-1 left-[-4%] h-[.28em] w-[108%]">
              <path d="M3 14 C 40 4, 80 4, 110 11 S 170 17, 197 6" fill="none" stroke="#ffc6ae" strokeWidth="6" strokeLinecap="round"
                pathLength={1} strokeDasharray="1" className="motion-safe:animate-draw" />
            </svg>
          </span>
        </h1>
        <p data-rv="2" className="mx-auto mt-5 max-w-xl -rotate-2 font-display text-2xl font-bold text-black/50 sm:text-3xl">
          Đi tìm quà thì… <em className="bg-[linear-gradient(transparent_60%,#ffe08a_60%)] not-italic text-brand-600">hơi mệt.</em>
        </p>
        <p data-rv="3" className="mx-auto mt-6 max-w-xl text-lg text-black/70">
          Tụi mình muốn việc tự làm một món quà có “dấu vân tay” của bạn cũng nhẹ nhàng như bấm đặt một món đồ online. Đây là chuyện của tụi mình.
        </p>
        <a data-rv="4" href="#chuong-1" className="mt-10 inline-flex items-center gap-3 text-sm font-bold text-black/50 hover:text-brand-600">
          <span className="relative block h-10 w-6 rounded-full border-2 border-current">
            <span className="absolute top-1.5 left-1/2 h-2 w-1 [transform:translate(-50%,0)] rounded-full bg-brand-500 motion-safe:animate-wheel" />
          </span>
          Kéo xuống đọc chuyện
        </a>
        <div className="mt-10 flex flex-wrap justify-center gap-2 text-sm lg:hidden">
          {stickers.map((s) => (
            <span key={s.t} data-rv="5" className="rounded-full border-2 border-ink bg-white px-4 py-2 font-bold shadow-[3px_3px_0_var(--color-ink)]">{s.t}</span>
          ))}
        </div>
      </div>
    </section>
  );
}

function Starburst({ className }: { className?: string }) {
  return (
    <svg aria-hidden viewBox="0 0 120 120" className={cn("motion-safe:animate-spin-slow", className)}>
      <defs><path id="sb-circle" d="M60 60 m-44 0 a44 44 0 1 1 88 0 a44 44 0 1 1 -88 0" /></defs>
      <circle cx="60" cy="60" r="58" fill="#ffe08a" stroke="var(--color-ink)" strokeWidth="2.5" />
      <text fontSize="12.5" fontWeight="800" fill="var(--color-ink)" letterSpacing="1.5">
        <textPath href="#sb-circle">TỰ TAY LÀM QUÀ ✦ KHÔNG ĐỤNG HÀNG ✦</textPath>
      </text>
      <text x="60" y="68" textAnchor="middle" fontSize="24">🎁</text>
    </svg>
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
  ];
  return (
    <Chapter id="chuong-1" no="01" label="Chuyện bắt đầu" title="Nghe có quen không?">
      <div className="grid gap-12 lg:grid-cols-2 lg:items-start">
        <div className="space-y-5 text-lg text-black/75">
          <p data-rv="2">Sắp tới sinh nhật cô bạn thân. Bạn muốn tặng một thứ <b className="text-ink">chỉ hai đứa mới hiểu</b>. Và thế là hành trình bắt đầu:</p>
          <div className="flex flex-wrap gap-2">
            {steps.map((s, i) => (
              <span key={s} data-rv="" style={{ transitionDelay: `${0.2 + i * 0.08}s` }} className="flex items-center gap-2">
                <span className="rounded-xl border-2 border-ink bg-white px-3 py-1.5 text-sm font-bold">{s}</span>
                {i < steps.length - 1 && <ArrowRight className="size-4 text-brand-400" />}
              </span>
            ))}
            <span data-rv="" style={{ transitionDelay: `${0.2 + steps.length * 0.08}s` }} className="rounded-xl border-2 border-dashed border-ink bg-brand-100 px-3 py-1.5 text-sm font-bold text-brand-700">↺ lặp lại</span>
          </div>
          <p data-rv="">Nhiều khi mấy ngày trời mới thấy được mẫu. Muốn đổi sang tấm ảnh khác? Thì… đợi thêm ít hôm. <span className="whitespace-nowrap">Quen ha? 🥲</span></p>
        </div>

        <div data-rv="2" className="relative mx-auto w-full max-w-sm">
          <span className="absolute -top-4 -left-4 z-10 -rotate-[8deg] rounded-xl border-2 border-ink bg-[#ffe08a] px-3 py-1 font-display text-lg font-bold">quen hông? 🥲</span>
          <div className="overflow-hidden rounded-[2rem] border-[3px] border-ink bg-white shadow-[10px_10px_0_var(--color-brand-500)]">
            <div className="flex items-center gap-3 border-b border-dashed border-black/15 px-4 py-3">
              <span className="grid size-9 place-items-center rounded-full border-2 border-ink bg-mint-100 font-bold">Q</span>
              <div className="leading-tight">
                <p className="text-sm font-semibold">Tiệm Quà Ở Đâu Đó</p>
                <p className="text-xs text-black/50">thường trả lời sau vài tiếng</p>
              </div>
            </div>
            <div className="flex flex-col gap-2 px-4 py-4 text-sm">
              {chat.map((m, i) =>
                m.day ? (
                  <p key={i} data-rv="" style={{ transitionDelay: `${0.3 + i * 0.15}s` }} className="self-center py-1 text-[11px] font-semibold tracking-wide text-black/40 uppercase">{m.day}</p>
                ) : (
                  <div key={i} data-rv="" style={{ transitionDelay: `${0.3 + i * 0.15}s` }}
                    className={cn("max-w-[80%] rounded-2xl px-3 py-2 font-medium", m.me ? "self-end rounded-br-md bg-brand-500 text-white" : "self-start rounded-bl-md bg-black/5")}>
                    {m.text}
                  </div>
                ),
              )}
              <div data-rv="" style={{ transitionDelay: `${0.3 + chat.length * 0.15}s` }} className="flex gap-1.5 self-start rounded-2xl bg-black/5 px-4 py-3" aria-label="đang soạn tin">
                {[0, 0.15, 0.3].map((d) => <i key={d} style={{ animationDelay: `${d}s` }} className="size-2 rounded-full bg-black/40 motion-safe:animate-dot" />)}
              </div>
            </div>
          </div>
        </div>
      </div>

      <div data-rv="" className="mt-16 grid items-center gap-4 rounded-[1.75rem] border-[3px] border-ink bg-white p-6 shadow-[8px_8px_0_var(--color-ink)] sm:grid-cols-[1fr_auto_1fr] sm:p-8">
        <div className="text-center sm:text-left">
          <p className="text-xs font-bold tracking-widest text-black/50 uppercase">Làm một món quà riêng</p>
          <p className="mt-1 font-display text-4xl font-extrabold text-brand-600 sm:text-5xl">vài ngày</p>
          <p className="mt-1 text-black/60">chỉ để biết nó trông thế nào</p>
        </div>
        <span className="mx-auto grid size-16 -rotate-12 place-items-center rounded-full border-2 border-ink bg-[#ffe08a] font-display text-2xl font-extrabold">vs</span>
        <div className="text-center sm:text-right">
          <p className="text-xs font-bold tracking-widest text-black/50 uppercase">Mua một món có sẵn</p>
          <p className="mt-1 font-display text-4xl font-extrabold text-ink sm:text-5xl">vài phút</p>
          <p className="mt-1 text-black/60">lướt điện thoại là xong</p>
        </div>
      </div>
      <div className="mt-14 text-center">
        <p data-rv="" className="mx-auto max-w-3xl font-display text-2xl leading-snug font-bold sm:text-4xl">
          Tặng quà vui như thế, <u className="bg-[linear-gradient(transparent_62%,var(--color-brand-100)_62%)] no-underline">sao khâu chuẩn bị lại cực vậy?</u>
        </p>
        <p data-rv="2" className="mt-6 inline-block -rotate-2 rounded-2xl border-2 border-ink bg-brand-500 px-6 py-2 font-display text-xl font-bold text-white shadow-[5px_5px_0_var(--color-brand-200)] sm:text-2xl">
          {brand} được gieo mầm từ câu hỏi đó 🌱
        </p>
      </div>
    </Chapter>
  );
}

function ChapterTwo({ brand }: { brand: string }) {
  const steps = [
    { t: "Chọn một món đồ", d: "Cốc, móc khoá, khung ảnh, bình nước…", bg: "bg-white" },
    { t: "Thả ảnh bạn thích vào", d: "Ảnh hội bạn, ảnh dìm, ảnh hai đứa…", bg: "bg-brand-50" },
    { t: "Gõ vài chữ", d: "Một cái tên, một biệt danh, một câu “nội bộ”.", bg: "bg-mint-100" },
    { t: "Ngắm thành phẩm ngay", d: "Xem trước liền tay, ưng ý thì đặt.", bg: "bg-[#fff1c2]" },
  ];
  return (
    <Chapter no="02" label="Một hướng đi khác" title="Tự làm quà, mà dễ như đặt hàng online" tone="white">
      <p data-rv="2" className="max-w-2xl text-lg text-black/75">
        Mua sắm online giờ tiện thật, nhưng cũng dễ “đụng hàng”. Nên {brand} ra đời để bạn có quà <b className="text-ink">nhanh như mua online</b>, mà món nào cũng mang dấu ấn riêng của bạn.
      </p>
      <ol className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {steps.map((s, i) => (
          <li key={s.t} data-rv={String(i + 1)}>
            <div className={cn("h-full rounded-3xl border-[3px] border-ink p-5 transition duration-300 hover:-translate-y-1.5 hover:-rotate-1 hover:shadow-[6px_8px_0_var(--color-ink)]", s.bg)}>
              <span className="font-display text-5xl font-extrabold text-brand-500">0{i + 1}</span>
              <h3 className="mt-2 text-lg font-bold">{s.t}</h3>
              <p className="mt-1 text-sm text-black/60">{s.d}</p>
            </div>
          </li>
        ))}
      </ol>
      <div className="mt-8 flex flex-wrap gap-3">
        {["Không cần biết thiết kế", "Không phải nhắn qua nhắn lại", "Không phải chờ ai gửi bản nháp"].map((t, i) => (
          <span key={t} data-rv={String(i + 1)} className="flex items-center gap-2 rounded-full border-2 border-dashed border-brand-300 bg-brand-50 px-4 py-2 font-semibold text-brand-700"><X className="size-4" /> {t}</span>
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
      <div data-rv="2" className="grid overflow-hidden rounded-[1.75rem] border-[3px] border-ink shadow-[8px_8px_0_var(--color-ink)] md:grid-cols-2">
        <div className="bg-white p-6">
          <p className="text-sm font-bold uppercase tracking-wider text-brand-600">Phần của tụi mình</p>
          <h3 className="mt-1 font-display text-2xl font-bold">Một kho đồ xinh xẻo</h3>
          <div className="mt-4 flex flex-wrap gap-2">
            {ours.map((o) => (
              <span key={o} className="cursor-default rounded-full border-2 border-ink bg-cream px-3 py-1.5 text-sm font-bold transition duration-200 hover:-rotate-3 hover:scale-105">{o}</span>
            ))}
          </div>
          <p className="mt-4 text-black/60">…mà công dụng chính là khiến người nhận bật cười.</p>
        </div>
        <div className="relative border-t-[3px] border-dashed border-ink bg-brand-200/70 p-6 md:border-t-0 md:border-l-[3px]">
          <Scissors className="absolute -top-3.5 left-6 size-6 rounded bg-brand-200 text-ink md:top-6 md:-left-3.5 md:rotate-90" />
          <p className="text-sm font-bold uppercase tracking-wider text-brand-700">Khoảng trống dành cho bạn</p>
          <h3 className="mt-1 font-display text-2xl font-bold">Câu chuyện của bạn</h3>
          <ul className="mt-4 space-y-3">
            {yours.map((y, i) => (
              <li key={y.k} className="flex items-end gap-2">
                <span className="shrink-0 text-black/60">{y.k}</span>
                <span className="min-h-7 min-w-0 flex-1 border-b-2 border-dashed border-ink pb-0.5 pl-2">
                  <span data-rv="" style={{ transitionDelay: `${0.5 + i * 0.3}s` }} className="block font-display text-lg leading-snug font-bold text-brand-700">{y.v}</span>
                </span>
              </li>
            ))}
          </ul>
        </div>
      </div>
      <p data-rv="" className="mt-8 text-center text-lg text-black/75">Tụi mình chuẩn bị món đồ, bạn đặt câu chuyện của mình vào đó.</p>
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

  return (
    <Chapter no="04" label="Thử là ghiền" title="Không rành thiết kế? Không sao. Thật đó!" tone="white">
      <p data-rv="2" className="max-w-2xl text-lg text-black/75">
        Nhiều khi bạn đã thấy món quà trong đầu rồi, chỉ là hơi khó tả cho người khác hiểu. Nên tụi mình làm sẵn mẫu, việc của bạn là thay ảnh, đổi màu, viết lời nhắn. Thử ngay bên dưới nè 👇
      </p>
      <div data-rv="" className="mt-8 grid gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
        <div className="card space-y-6 p-5 sm:p-6">
          <div>
            <h4 className="font-bold">1 · Thêm ảnh</h4>
            <button type="button" onClick={() => fileRef.current?.click()} className="mt-2 flex w-full items-center justify-center gap-2 rounded-2xl border-2 border-dashed border-ink bg-white px-4 py-3 text-sm font-bold transition hover:bg-brand-50">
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
                <button key={c} type="button" onClick={() => setCaption(c)} className="rounded-full border border-transparent bg-black/5 px-3 py-1 text-xs transition hover:border-ink hover:bg-white">↳ {c}</button>
              ))}
            </div>
          </div>
          <div>
            <h4 className="font-bold">3 · Màu khung · <span className="font-normal text-black/60">{f.name}</span></h4>
            <div className="mt-3 flex gap-3">
              {FRAMES.map((fr, i) => (
                <button key={fr.name} type="button" onClick={() => setFrame(i)} aria-label={fr.name} aria-pressed={i === frame}
                  className={cn("grid size-9 place-items-center rounded-full border-2 border-ink transition duration-150", i === frame && "scale-[1.18] shadow-[0_0_0_3px_#fff,0_0_0_5.5px_var(--color-ink)]")}
                  style={{ background: fr.color }}>
                  {i === frame && <Check className={cn("size-4", fr.name === "Đen nhám" ? "text-white" : "text-ink")} />}
                </button>
              ))}
            </div>
          </div>
        </div>

        <div className="flex flex-col items-center justify-center rounded-[var(--radius-card)] bg-gradient-to-br from-brand-50 to-mint-100 p-6">
          <p className="mb-5 flex items-center gap-2 text-xs font-bold uppercase tracking-widest text-black/50">
            <i className="size-2.5 rounded-full bg-[#2dcb73] shadow-[0_0_0_4px_rgb(45_203_115/.2)] motion-safe:animate-live" /> Xem trước trực tiếp
          </p>
          <div key={`${frame}-${photo}`} className="w-full max-w-[280px] -rotate-2 rounded-md p-3 pb-4 shadow-xl transition-colors motion-safe:animate-pop" style={{ background: f.color }}>
            <div className="bg-white p-2.5 pb-3">
              <div className="aspect-square w-full overflow-hidden bg-brand-100">
                {photo
                  ? <img src={photo} alt="Ảnh bạn chọn" className="size-full object-cover" />
                  : <img src="/placeholder/frame.svg" alt="" className="size-full object-cover" />}
              </div>
              <p className="mt-3 min-h-[1.75rem] text-center font-display text-lg leading-tight font-bold break-words">{caption || " "}</p>
            </div>
          </div>
          <p className="mt-5 text-xs text-black/50">Khung ảnh gỗ · 15×15 cm</p>
        </div>
      </div>
      <div className="mt-8 grid gap-3 text-black/75 sm:grid-cols-3">
        <p data-rv="1"><b className="text-ink">Muốn đổi ảnh?</b> Đổi luôn.</p>
        <p data-rv="2"><b className="text-ink">Muốn viết câu khác?</b> Gõ lại.</p>
        <p data-rv="3"><b className="text-ink">Chưa biết chọn gì?</b> Cứ nghịch, biết đâu lại ra ý hay hơn.</p>
      </div>
      <p data-rv="" className="mt-6 text-lg text-black/75">Còn biến thiết kế trên màn hình thành <b className="text-ink">món quà cầm được trên tay</b>? Để tụi mình lo.</p>
      <div data-rv="" className="mt-6"><Link to="/studio" className="btn-primary transition hover:-translate-y-0.5">Mở Studio thiết kế đầy đủ <ArrowRight className="size-4" /></Link></div>
    </Chapter>
  );
}

function ChapterFive() {
  const notifs = [
    { t: "vừa xong", m: "trời ơi sao mày còn giữ cái ảnh này 😭😭", c: "-rotate-2", icon: "bg-ink", d: "1" },
    { t: "1 phút trước", m: "cảm ơn nha, tao thích lắm luôn á", c: "rotate-[1.5deg] ml-6", icon: "bg-brand-500", d: "3" },
  ];
  return (
    <Chapter no="05" label="Lúc mở hộp" title="Rồi khoảnh khắc người ấy mở quà…" tone="mint">
      <div className="grid items-center gap-10 md:grid-cols-2">
        <div className="space-y-5 text-lg text-black/75">
          <p data-rv="2">Tụi mình hay hình dung cảnh bạn ấy mở hộp, thấy tấm ảnh cả nhóm hồi năm nhất rồi phá lên cười. Một lúc sau, điện thoại bạn rung lên…</p>
          <p data-rv="3" className="font-display text-2xl leading-snug font-bold text-ink">Món quà đâu cần đắt. Chỉ cần người nhận nghĩ: “à, hoá ra người này nhớ mình thật.”</p>
        </div>
        <div data-rv="1" className="mx-auto w-full max-w-[320px] rounded-[2.5rem] border-[3px] border-ink bg-ink p-3 shadow-[10px_10px_0_var(--color-brand-500)]">
          <div className="rounded-[2rem] bg-gradient-to-b from-brand-300 to-brand-500 px-4 pt-10 pb-12">
            <p className="text-center text-5xl font-light text-white tabular-nums">21:47</p>
            <p className="text-center text-sm text-white/80">Thứ Bảy</p>
            <div className="mt-8 space-y-4">
              {notifs.map((n) => (
                <div key={n.t} data-rv={n.d}>
                  <div className={cn("flex gap-3 rounded-2xl border-2 border-ink bg-white/95 p-3 shadow-[4px_4px_0_var(--color-ink)]", n.c)}>
                    <span className={cn("grid size-9 shrink-0 place-items-center rounded-xl text-white", n.icon)}><MessageCircleHeart className="size-5" /></span>
                    <div className="min-w-0 flex-1">
                      <div className="flex justify-between text-[11px] font-bold tracking-wide text-black/50 uppercase"><span className="text-ink">Bông 🐰</span><span>{n.t}</span></div>
                      <p className="mt-0.5 text-sm font-semibold">{n.m}</p>
                    </div>
                  </div>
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
      <p data-rv="2" className="max-w-2xl text-lg text-black/75">Phía sau màn hình là một nhóm nhỏ thích code, thích vẽ, thích làm đồ xinh, và thỉnh thoảng thích cả những ý tưởng hơi “trời ơi đất hỡi”.</p>
      <div className="mt-10 grid grid-cols-2 gap-4 lg:grid-cols-5">
        {team.map(({ icon: Icon, t, d }, i) => (
          <div key={t} data-rv={String(i + 1)} className="last:col-span-2 lg:last:col-span-1">
            <div className={cn("h-full rounded-md border-2 border-ink bg-white p-4 shadow-[4px_4px_0_var(--color-ink)] transition duration-300 hover:scale-[1.04] hover:rotate-0 sm:p-5",
              i % 2 ? "rotate-2 lg:translate-y-4" : "-rotate-[2.5deg]")}>
              <span className="grid size-11 place-items-center rounded-2xl bg-brand-50 text-brand-600"><Icon className="size-5" /></span>
              <h4 className="mt-3 font-display text-lg font-bold">{t}</h4>
              <p className="mt-1 text-sm text-black/60">{d}</p>
            </div>
          </div>
        ))}
      </div>
      <div className="mt-14 grid gap-5 text-lg text-black/75 md:grid-cols-2">
        <p data-rv="">Mỗi ngày tụi mình làm ra rất nhiều món quà. Có món bạn đã ấp ủ từ lâu, dành cho một người rất quan trọng. Tụi mình luôn ghi nhớ điều đó.</p>
        <p data-rv="2">{brand} vẫn còn non trẻ, như cái tên của nó. Còn nhiều ý tưởng chưa kịp làm, nhiều thứ muốn làm tốt hơn. Mong mỗi lần bạn ghé lại, sẽ có thêm vài điều hay ho mới. <span className="whitespace-nowrap">🌱 đang lớn lên từng ngày</span></p>
      </div>
    </Chapter>
  );
}

function ChapterSeven({ brand }: { brand: string }) {
  const [idx, setIdx] = useState(0);
  const [fade, setFade] = useState(false);
  const draw = () => {
    setFade(true);
    setTimeout(() => {
      setIdx((i) => {
        let n = i;
        while (n === i) n = Math.floor(Math.random() * REASONS.length);
        return n;
      });
      setFade(false);
    }, 250);
  };
  return (
    <Chapter no="07" label="Lý do để tặng" title={<>Hôm nay là dịp gì mà tặng quà? <span className="text-brand-500">Chẳng cần dịp gì cả.</span></>} tone="white">
      <div className="grid gap-4 md:grid-cols-3">
        {REASONS.slice(0, 3).map((r, i) => (
          <blockquote key={r} data-rv={String(i + 1)} className="card p-5 text-black/75"><span className="font-display text-4xl leading-none text-brand-300">“</span><p className="-mt-2">{r}</p></blockquote>
        ))}
      </div>
      <div data-rv="" className="mt-10 rounded-[1.75rem] border-[3px] border-ink bg-brand-500 p-6 text-center text-white shadow-[8px_8px_0_var(--color-ink)] sm:p-10">
        <p className="text-sm font-semibold text-white/85">Bấm để bốc thử một lý do tặng quà hôm nay 🎲</p>
        <p aria-live="polite" className={cn("mx-auto mt-4 min-h-[4.5rem] max-w-2xl font-display text-2xl leading-snug font-bold transition-opacity duration-250 sm:text-3xl", fade && "opacity-0")}>
          {REASONS[idx]}
        </p>
        <button type="button" onClick={draw} className="btn mt-6 border-2 border-ink bg-white text-brand-600 shadow-[4px_4px_0_var(--color-ink)] transition hover:-translate-x-0.5 hover:-translate-y-0.5 hover:shadow-[6px_6px_0_var(--color-ink)] active:translate-x-0.5 active:translate-y-0.5 active:shadow-[1px_1px_0_var(--color-ink)]">
          <Dices className={cn("size-4 transition-transform duration-300", fade && "rotate-180")} /> Bốc lý do khác
        </button>
      </div>
      <div className="mx-auto mt-10 max-w-2xl space-y-4 text-center text-lg text-black/75">
        <p data-rv="">Có khi đang lựa đồ cho mình, vừa thấy một món đã nghĩ ngay: “cái này hợp với nó ghê!”. Vậy là đủ lý do rồi. Và nhớ thỉnh thoảng tặng cho chính mình nữa nha! 💝</p>
        <p data-rv="1">Lần tới, nếu đang loay hoay chọn quà mà bạn chợt nhớ tới {brand}, tụi mình vui lắm.</p>
      </div>
    </Chapter>
  );
}

const CONFETTI = [
  { c: "top-[12%] left-[8%] bg-brand-400 rotate-12", d: "0s" },
  { c: "top-[70%] left-[14%] bg-[#ffe08a] -rotate-6", d: "-2s" },
  { c: "top-[20%] right-[10%] bg-mint-400 rotate-45", d: "-1s" },
  { c: "top-[65%] right-[18%] bg-brand-200 -rotate-12", d: "-3.5s" },
  { c: "top-[40%] left-[45%] bg-[#bfe0ff] rotate-6 hidden sm:block", d: "-4.5s" },
];

function FinalCta() {
  return (
    <section className="relative overflow-hidden bg-ink py-20 text-center text-cream sm:py-28">
      {CONFETTI.map((k) => (
        <i key={k.c} aria-hidden style={{ animationDelay: k.d, animationDuration: "6s" }} className={cn("absolute size-3.5 rounded-[3px] border-2 border-cream/80 motion-safe:animate-bob", k.c)} />
      ))}
      <div className="container-x relative max-w-3xl">
        <h2 data-rv="" className="font-display text-4xl leading-tight font-extrabold sm:text-5xl">Một món quà nhỏ, cho một người chẳng nhỏ chút nào.</h2>
        <div data-rv="2" className="mt-8 flex flex-wrap justify-center gap-3">
          <Link to="/studio" className="btn-primary px-7 py-3 text-base transition hover:-translate-y-0.5">Bắt đầu làm quà <ArrowRight className="size-4" /></Link>
          <Link to="/products" className="btn border border-white/30 px-7 py-3 text-base text-white hover:bg-white/10">Xem sản phẩm</Link>
        </div>
      </div>
    </section>
  );
}
