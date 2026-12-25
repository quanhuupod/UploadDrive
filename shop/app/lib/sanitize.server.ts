// Lọc HTML do admin / Codex (MCP) nhập: mô tả sản phẩm, bài viết, trang.
// Danh sách cho phép: chỉ giữ thẻ và thuộc tính an toàn, mọi thứ khác bị bỏ (kể cả khi tài khoản admin lộ).
const TAGS = new Set([
  "p", "br", "hr", "h1", "h2", "h3", "h4", "h5", "h6", "ul", "ol", "li", "b", "strong", "i", "em", "u", "s", "small", "mark",
  "a", "img", "blockquote", "span", "div", "figure", "figcaption", "table", "thead", "tbody", "tr", "th", "td", "caption",
  "sup", "sub", "code", "pre", "section",
]);
// Thẻ bị bỏ cả nội dung bên trong
const DROP_WITH_CONTENT = /<\s*(script|style|iframe|object|embed|noscript|template|svg|math|textarea|select|xmp|title)\b[\s\S]*?<\s*\/\s*\1\s*>/gi;
const ATTRS: Record<string, string[]> = {
  "*": ["title", "class", "align"],
  a: ["href", "target", "rel"],
  img: ["src", "alt", "width", "height", "loading"],
  td: ["colspan", "rowspan"],
  th: ["colspan", "rowspan"],
  ol: ["start"],
};

function decodeEntities(s: string) {
  return s
    .replace(/&#x([0-9a-f]+);?/gi, (_, h) => String.fromCodePoint(parseInt(h, 16) || 32))
    .replace(/&#(\d+);?/g, (_, d) => String.fromCodePoint(Number(d) || 32))
    .replace(/&colon;/gi, ":").replace(/&tab;/gi, "\t").replace(/&newline;/gi, "\n").replace(/&amp;/gi, "&");
}

/** Chỉ cho http(s), mailto, tel, đường dẫn trong site và #neo. */
function safeUrl(v: string, img = false) {
  const plain = decodeEntities(v).replace(/[\u0000-\u0020\u007f-\u009f]/g, "").toLowerCase();
  if (/^(https?:|\/(?!\/)|#|\.\/|\.\.\/)/.test(plain) || (!img && /^(mailto:|tel:)/.test(plain))) return true;
  return !/^[a-z][a-z0-9+.-]*:/.test(plain) && !plain.startsWith("//"); // đường dẫn tương đối không có giao thức
}

const esc = (s: string) => s.replace(/&(?![a-z]+;|#\d+;|#x[0-9a-f]+;)/gi, "&amp;").replace(/"/g, "&quot;").replace(/</g, "&lt;").replace(/>/g, "&gt;");

export function sanitizeHtml(html: string) {
  return String(html || "")
    .replace(/<!--[\s\S]*?-->/g, "")
    .replace(DROP_WITH_CONTENT, "")
    // mỗi "<" hoặc là một thẻ trọn vẹn được kiểm tra lại, hoặc bị đổi thành &lt; (không còn thẻ dở dang)
    .replace(/<(\/?)([a-z][a-z0-9]*)\b([^<>]*)>|</gi, (_whole: string, close: string, rawTag: string, rest: string) => {
      if (!rawTag) return "&lt;";
      const tag = rawTag.toLowerCase();
      if (!TAGS.has(tag)) return "";
      if (close) return `</${tag}>`;
      const allowed = [...ATTRS["*"], ...(ATTRS[tag] || [])];
      const out: string[] = [];
      const re = /([a-z][a-z0-9-]*)\s*(?:=\s*("([^"]*)"|'([^']*)'|([^\s"'>]+)))?/gi;
      let m: RegExpExecArray | null;
      while ((m = re.exec(rest))) {
        const name = m[1].toLowerCase();
        const val = m[3] ?? m[4] ?? m[5] ?? "";
        if (!allowed.includes(name)) continue;
        if ((name === "href" || name === "src") && !safeUrl(val, name === "src")) continue;
        if (name === "target" && val !== "_blank") continue;
        out.push(`${name}="${esc(val)}"`);
      }
      let attrs = out.filter((a) => !a.startsWith("rel="));
      if (tag === "a" && attrs.includes('target="_blank"')) attrs.push('rel="noopener noreferrer"');
      attrs = [...new Set(attrs)];
      return `<${tag}${attrs.length ? " " + attrs.join(" ") : ""}${tag === "br" || tag === "hr" || tag === "img" ? " /" : ""}>`;
    });
}

export const escapeText = (s: string) =>
  s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]!);
