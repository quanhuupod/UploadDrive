import { Download, FileImage, Image as ImageIcon, Sparkles, Wand2 } from "lucide-react";
import type { DesignFiles } from "~/lib/models.server";

/** Link tải file in và ảnh gốc của một thiết kế Studio (dùng trong admin). */
export function DesignFilesLinks({ files, mockup }: { files?: DesignFiles; mockup: string }) {
  if (!files) return null;
  const ext = (u: string) => u.split(".").pop();
  return (
    <div className="flex flex-wrap gap-1.5 text-xs">
      <a href={mockup} download className="inline-flex items-center gap-1 rounded-full bg-black/5 px-2.5 py-1 hover:bg-black/10"><ImageIcon className="size-3.5" /> Ảnh xem trước</a>
      {files.print ? (
        <a href={files.print} download className="inline-flex items-center gap-1 rounded-full bg-brand-500 px-2.5 py-1 font-semibold text-ink hover:bg-brand-400">
          <Download className="size-3.5" /> File in{files.printSize ? ` ${files.printSize.replace("x", "×")}px` : ""}
        </a>
      ) : (
        <span className="rounded-full bg-amber-50 px-2.5 py-1 text-amber-700">Thiết kế cũ, chưa có file in</span>
      )}
      {files.ai.map((t, i) => (
        <a key={t} href={`/admin/ai-art/${t}?download`} className="inline-flex items-center gap-1 rounded-full bg-sky-50 px-2.5 py-1 font-semibold text-sky-700 ring-1 ring-sky-200 hover:shadow">
          <Sparkles className="size-3.5" /> Ảnh AI gốc {files.ai.length > 1 ? i + 1 : ""}
        </a>
      ))}
      {files.ai.length > 0 && (
        <a href={`/admin/ai-print/${files.id}`} className={files.aiFinal
          ? "inline-flex items-center gap-1 rounded-full bg-black/5 px-2.5 py-1 hover:bg-black/10"
          : "inline-flex items-center gap-1 rounded-full bg-amber-100 px-2.5 py-1 font-semibold text-amber-800 hover:shadow"}>
          <Wand2 className="size-3.5" /> {files.aiFinal ? "Dựng lại file in" : "Dựng file in bằng ảnh AI gốc"}
        </a>
      )}
      {files.assets.map((a, i) => (
        <a key={a} href={a} download={`anh-goc-${i + 1}.${ext(a)}`} className="inline-flex items-center gap-1 rounded-full bg-mint-100 px-2.5 py-1 text-mint-600 hover:shadow">
          <FileImage className="size-3.5" /> Ảnh gốc {files.assets.length > 1 ? i + 1 : ""}
        </a>
      ))}
    </div>
  );
}
