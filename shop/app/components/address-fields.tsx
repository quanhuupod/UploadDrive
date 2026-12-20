import { useEffect, useId, useMemo, useRef, useState } from "react";
import { Check, ChevronDown, Search, X } from "lucide-react";
import { PROVINCES } from "~/lib/provinces";
import { foldVi } from "~/lib/shared";
import { cn } from "~/lib/format";

/** Ô chọn có tìm kiếm (không dấu), giá trị nằm trong input ẩn `name` */
export function Combobox({
  name, value, onChange, options, placeholder, disabled, emptyText = "Không có kết quả", invalid, id,
}: {
  name: string;
  value: string;
  onChange: (v: string) => void;
  options: string[];
  placeholder: string;
  disabled?: boolean;
  emptyText?: string;
  invalid?: boolean;
  id?: string;
}) {
  const [open, setOpen] = useState(false);
  const [q, setQ] = useState("");
  const [active, setActive] = useState(0);
  const box = useRef<HTMLDivElement>(null);
  const list = useRef<HTMLUListElement>(null);
  const listId = useId();
  const filtered = useMemo(() => {
    const f = foldVi(q.trim());
    return f ? options.filter((o) => foldVi(o).includes(f)) : options;
  }, [q, options]);

  useEffect(() => {
    if (!open) return;
    const close = (e: MouseEvent) => !box.current?.contains(e.target as Node) && setOpen(false);
    document.addEventListener("mousedown", close);
    return () => document.removeEventListener("mousedown", close);
  }, [open]);
  // Mobile: thanh "Đặt hàng" cố định ở đáy sẽ che phần dưới danh sách → cuộn ô chọn lên gần đầu màn hình
  useEffect(() => {
    if (!open || !box.current) return;
    const r = box.current.getBoundingClientRect();
    if (r.bottom + 330 > window.innerHeight - 90) box.current.scrollIntoView({ block: "start", behavior: "smooth" });
  }, [open]);
  useEffect(() => setActive(0), [q, open]);
  useEffect(() => {
    list.current?.children[active]?.scrollIntoView({ block: "nearest" });
  }, [active]);

  const pick = (v: string) => {
    onChange(v);
    setOpen(false);
    setQ("");
  };

  return (
    <div ref={box} className="relative scroll-mt-[calc(var(--header-h)+3.5rem)]">
      <input type="hidden" name={name} value={value} />
      <button
        id={id}
        type="button"
        disabled={disabled}
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-controls={listId}
        onClick={() => setOpen((o) => !o)}
        className={cn("input flex items-center justify-between gap-2 text-left disabled:bg-black/[.03] disabled:text-black/60", invalid && "!border-red-400")}
      >
        <span className={cn("truncate", !value && "text-black/60")}>{value || placeholder}</span>
        <ChevronDown className={cn("size-4 shrink-0 text-black/60 transition", open && "rotate-180")} />
      </button>
      {open && (
        <div className="absolute inset-x-0 top-full z-30 mt-1 overflow-hidden rounded-xl bg-white shadow-xl ring-1 ring-black/10">
          <div className="relative border-b border-black/5 p-2">
            <Search className="absolute left-4 top-1/2 size-4 -translate-y-1/2 text-black/60" />
            <input
              autoFocus
              value={q}
              onChange={(e) => setQ(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "ArrowDown") { e.preventDefault(); setActive((a) => Math.min(a + 1, filtered.length - 1)); }
                else if (e.key === "ArrowUp") { e.preventDefault(); setActive((a) => Math.max(a - 1, 0)); }
                else if (e.key === "Enter") { e.preventDefault(); if (filtered[active]) pick(filtered[active]); }
                else if (e.key === "Escape") setOpen(false);
              }}
              placeholder="Tìm kiếm..."
              className="w-full rounded-lg bg-black/[.03] py-2 pr-3 pl-8 text-sm outline-none"
              aria-label="Tìm kiếm"
            />
          </div>
          <ul ref={list} id={listId} role="listbox" className="max-h-[min(16rem,40dvh)] overflow-y-auto py-1 text-sm">
            {value && (
              <li>
                <button type="button" onClick={() => pick("")} className="flex w-full items-center gap-2 px-3 py-2 text-black/65 hover:bg-black/5">
                  <X className="size-3.5" /> Bỏ chọn
                </button>
              </li>
            )}
            {!filtered.length && <li className="px-3 py-3 text-black/65">{emptyText}</li>}
            {filtered.map((o, i) => (
              <li key={o} role="option" aria-selected={o === value}>
                <button
                  type="button"
                  onMouseEnter={() => setActive(i)}
                  onClick={() => pick(o)}
                  className={cn("flex w-full items-center justify-between gap-2 px-3 py-2 text-left", i === active && "bg-brand-50", o === value && "font-semibold text-brand-600")}
                >
                  {o}
                  {o === value && <Check className="size-4" />}
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

const wardCache = new Map<string, string[]>();

export function useWards(province: string) {
  const [wards, setWards] = useState<string[]>(() => wardCache.get(province) || []);
  const [loading, setLoading] = useState(false);
  useEffect(() => {
    if (!province) return setWards([]);
    const hit = wardCache.get(province);
    if (hit) return setWards(hit);
    let alive = true;
    setLoading(true);
    fetch(`/api/wards?p=${encodeURIComponent(province)}`)
      .then((r) => r.json())
      .then((d: { wards: string[] }) => {
        wardCache.set(province, d.wards);
        if (alive) setWards(d.wards);
      })
      .catch(() => alive && setWards([]))
      .finally(() => alive && setLoading(false));
    return () => { alive = false; };
  }, [province]);
  return { wards, loading };
}

/** Tỉnh / Thành phố → Phường / Xã (đơn vị hành chính 2 cấp) */
export function ProvinceWardFields({
  province, ward, onProvince, onWard, errors, prefix = "",
}: {
  province: string;
  ward: string;
  onProvince: (v: string) => void;
  onWard: (v: string) => void;
  errors?: Record<string, string>;
  prefix?: string;
}) {
  const { wards, loading } = useWards(province);
  return (
    <>
      <div>
        <label className="label" htmlFor={`${prefix}province`}>Tỉnh / Thành phố *</label>
        <Combobox
          id={`${prefix}province`}
          name={`${prefix}province`}
          value={province}
          onChange={(v) => { onProvince(v); onWard(""); }}
          options={PROVINCES}
          placeholder="— Chọn tỉnh / TP —"
          emptyText="Không tìm thấy tỉnh"
          invalid={!!errors?.province}
        />
        {errors?.province && <p className="mt-1 text-xs text-red-600">{errors.province}</p>}
      </div>
      <div>
        <label className="label" htmlFor={`${prefix}ward`}>Phường / Xã *</label>
        <Combobox
          id={`${prefix}ward`}
          name={`${prefix}ward`}
          value={ward}
          onChange={onWard}
          options={wards}
          disabled={!province || loading}
          placeholder={!province ? "Chọn tỉnh trước" : loading ? "Đang tải…" : "— Chọn phường / xã —"}
          emptyText="Không tìm thấy phường / xã"
          invalid={!!errors?.ward}
        />
        {errors?.ward && <p className="mt-1 text-xs text-red-600">{errors.ward}</p>}
      </div>
    </>
  );
}

export function BirthDateField({ defaultValue = "" }: { defaultValue?: string }) {
  const [y0, m0, d0] = defaultValue.split("-");
  const [d, setD] = useState(d0 || "");
  const [m, setM] = useState(m0 || "");
  const [y, setY] = useState(y0 || "");
  const year = new Date().getFullYear();
  const value = d && m && y ? `${y}-${m.padStart(2, "0")}-${d.padStart(2, "0")}` : "";
  const sel = "input !px-2";
  return (
    <div>
      <span className="label">Ngày sinh của bạn (không bắt buộc)</span>
      <input type="hidden" name="birth_date" value={value} />
      <div className="grid grid-cols-3 gap-2">
        <select aria-label="Ngày sinh" value={d} onChange={(e) => setD(e.target.value)} className={sel}>
          <option value="">Ngày</option>
          {Array.from({ length: 31 }, (_, i) => <option key={i} value={String(i + 1).padStart(2, "0")}>{i + 1}</option>)}
        </select>
        <select aria-label="Tháng sinh" value={m} onChange={(e) => setM(e.target.value)} className={sel}>
          <option value="">Tháng</option>
          {Array.from({ length: 12 }, (_, i) => <option key={i} value={String(i + 1).padStart(2, "0")}>Tháng {i + 1}</option>)}
        </select>
        <select aria-label="Năm sinh" value={y} onChange={(e) => setY(e.target.value)} className={sel}>
          <option value="">Năm</option>
          {Array.from({ length: 80 }, (_, i) => <option key={i} value={String(year - 10 - i)}>{year - 10 - i}</option>)}
        </select>
      </div>
      <p className="mt-1 text-xs text-black/65">Để shop gửi lời chúc & ưu đãi mừng sinh nhật cho bạn 🎂</p>
    </div>
  );
}
