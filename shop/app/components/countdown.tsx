import { useEffect, useState } from "react";

function parts(ms: number) {
  const s = Math.max(0, Math.floor(ms / 1000));
  return [Math.floor(s / 3600), Math.floor((s % 3600) / 60), s % 60].map((n) => String(n).padStart(2, "0"));
}

export function Countdown({ to, className = "" }: { to: string; className?: string }) {
  const [now, setNow] = useState<number | null>(null);
  useEffect(() => {
    setNow(Date.now());
    const t = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(t);
  }, []);
  const [h, m, s] = now === null ? ["--", "--", "--"] : parts(new Date(to).getTime() - now);
  return (
    <span className={`inline-flex items-center gap-1 font-mono font-bold ${className}`} suppressHydrationWarning>
      {[h, m, s].map((v, i) => (
        <span key={i} className="flex items-center gap-1">
          <span className="rounded-md bg-ink px-1.5 py-0.5 text-white">{v}</span>
          {i < 2 && <span>:</span>}
        </span>
      ))}
    </span>
  );
}
