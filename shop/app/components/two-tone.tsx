/**
 * Tiêu đề hai màu kiểu "QUÀ TẶNG (hồng) GIÁNG SINH (navy)":
 * 1–3 từ thì tô hồng từ đầu, từ 4 từ trở lên tô hồng 2 từ đầu.
 */
export function TwoTone({ text }: { text?: string | null }) {
  const words = (text || "").trim().split(/\s+/).filter(Boolean);
  if (words.length < 2) return <>{text}</>;
  const n = words.length >= 4 ? 2 : 1;
  return (
    <>
      <span className="text-brand-500">{words.slice(0, n).join(" ")}</span> {words.slice(n).join(" ")}
    </>
  );
}
