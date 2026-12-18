import { Form, useFetcher, useNavigation } from "react-router";
import { useEffect, useRef, useState } from "react";
import { ArrowLeft, ArrowRight, ImagePlus, Loader2, Trash2, X } from "lucide-react";

export function PageHead({ title, children }: { title: string; children?: React.ReactNode }) {
  return (
    <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
      <h1 className="text-2xl font-bold">{title}</h1>
      <div className="flex gap-2">{children}</div>
    </div>
  );
}

export function SaveBar({ label = "Lưu" }: { label?: string }) {
  const nav = useNavigation();
  const busy = nav.state === "submitting";
  return (
    <button className="btn-primary" disabled={busy}>
      {busy && <Loader2 className="size-4 animate-spin" />} {label}
    </button>
  );
}

export function Flash({ msg }: { msg?: string | null }) {
  if (!msg) return null;
  return <div className="mb-4 rounded-xl bg-mint-100 px-4 py-2 text-sm text-mint-600">{msg}</div>;
}
export function ErrorMsg({ msg }: { msg?: string | null }) {
  if (!msg) return null;
  return <div className="mb-4 rounded-xl bg-red-50 px-4 py-2 text-sm text-red-600">{msg}</div>;
}

function useUpload(folder: string, onUrl: (url: string) => void) {
  const f = useFetcher<{ url?: string; error?: string }>();
  useEffect(() => {
    if (f.data?.url) onUrl(f.data.url);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [f.data]);
  const upload = (file: File) => {
    const fd = new FormData();
    fd.set("file", file);
    fd.set("folder", folder);
    f.submit(fd, { method: "post", action: "/api/upload", encType: "multipart/form-data" });
  };
  return { upload, busy: f.state !== "idle", error: f.data?.error };
}

/** Một ảnh, lưu URL vào input ẩn `name` */
export function ImageField({ name, defaultValue = "", folder = "misc", label }: { name: string; defaultValue?: string; folder?: string; label?: string }) {
  const [url, setUrl] = useState(defaultValue);
  const ref = useRef<HTMLInputElement>(null);
  const { upload, busy, error } = useUpload(folder, setUrl);
  return (
    <div>
      {label && <span className="label">{label}</span>}
      <input type="hidden" name={name} value={url} />
      <div className="flex items-center gap-3">
        <button type="button" onClick={() => ref.current?.click()} className="grid size-20 place-items-center overflow-hidden rounded-xl border-2 border-dashed border-black/15 bg-black/[.02]">
          {busy ? <Loader2 className="animate-spin" /> : url ? <img src={url} alt="" className="size-full object-cover" /> : <ImagePlus className="text-black/30" />}
        </button>
        <div className="grid gap-1 text-xs">
          <input value={url} onChange={(e) => setUrl(e.target.value)} placeholder="hoặc dán URL ảnh" className="input !py-1.5 text-xs" />
          {url && <button type="button" onClick={() => setUrl("")} className="w-fit text-red-600">Xoá ảnh</button>}
          {error && <span className="text-red-600">{error}</span>}
        </div>
      </div>
      <input ref={ref} type="file" accept="image/*" className="hidden" onChange={(e) => e.target.files?.[0] && upload(e.target.files[0])} />
    </div>
  );
}

/** Nhiều ảnh (sản phẩm), lưu JSON vào input ẩn `name` */
export function ImagesField({ name, defaultValue = [], folder = "products" }: { name: string; defaultValue?: string[]; folder?: string }) {
  const [urls, setUrls] = useState<string[]>(defaultValue);
  const ref = useRef<HTMLInputElement>(null);
  const queue = useRef<File[]>([]);
  const { upload, busy, error } = useUpload(folder, (u) => {
    setUrls((x) => [...x, u]);
    const next = queue.current.shift();
    if (next) setTimeout(() => upload(next), 0);
  });
  const move = (i: number, d: number) =>
    setUrls((x) => {
      const n = [...x];
      const j = i + d;
      if (j < 0 || j >= n.length) return n;
      [n[i], n[j]] = [n[j], n[i]];
      return n;
    });
  return (
    <div>
      <input type="hidden" name={name} value={JSON.stringify(urls)} />
      <div className="flex flex-wrap gap-2">
        {urls.map((u, i) => (
          <div key={u + i} className="group relative size-24 overflow-hidden rounded-xl ring-1 ring-black/10">
            <img src={u} alt="" className="size-full object-cover" />
            {i === 0 && <span className="absolute left-1 top-1 rounded bg-brand-500 px-1 text-[10px] text-white">Ảnh chính</span>}
            <div className="absolute inset-x-0 bottom-0 flex justify-between bg-black/50 p-1 text-white opacity-0 transition group-hover:opacity-100">
              <button type="button" onClick={() => move(i, -1)} aria-label="Sang trái"><ArrowLeft className="size-4" /></button>
              <button type="button" onClick={() => setUrls((x) => x.filter((_, k) => k !== i))} aria-label="Xoá"><Trash2 className="size-4" /></button>
              <button type="button" onClick={() => move(i, 1)} aria-label="Sang phải"><ArrowRight className="size-4" /></button>
            </div>
          </div>
        ))}
        <button type="button" onClick={() => ref.current?.click()} className="grid size-24 place-items-center rounded-xl border-2 border-dashed border-black/15 text-black/40">
          {busy ? <Loader2 className="animate-spin" /> : <ImagePlus />}
        </button>
      </div>
      {error && <p className="mt-1 text-xs text-red-600">{error}</p>}
      <input
        ref={ref}
        type="file"
        accept="image/*"
        multiple
        className="hidden"
        onChange={(e) => {
          const files = [...(e.target.files || [])];
          e.target.value = "";
          if (!files.length) return;
          queue.current.push(...files.slice(1));
          upload(files[0]);
        }}
      />
    </div>
  );
}

export function DeleteButton({ id, intent = "delete", confirmText = "Xoá mục này?" }: { id: string | number; intent?: string; confirmText?: string }) {
  return (
    <Form method="post" onSubmit={(e) => { if (!confirm(confirmText)) e.preventDefault(); }}>
      <input type="hidden" name="id" value={id} />
      <button name="intent" value={intent} className="rounded-lg p-1.5 text-red-600 hover:bg-red-50" aria-label="Xoá"><X className="size-4" /></button>
    </Form>
  );
}

export const toDatetimeLocal = (iso: string) => {
  if (!iso) return "";
  const d = new Date(iso);
  const off = d.getTimezoneOffset();
  return new Date(d.getTime() - off * 60000).toISOString().slice(0, 16);
};
