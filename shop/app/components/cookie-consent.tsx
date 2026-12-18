import { useEffect, useState } from "react";
import { Link } from "react-router";
import { Cookie } from "lucide-react";

const KEY = "cookie-consent";
export const CONSENT_EVENT = "cookie-consent-change";
export const getConsent = () => (typeof window === "undefined" ? null : localStorage.getItem(KEY));

export function CookieConsent() {
  const [show, setShow] = useState(false);
  useEffect(() => setShow(!getConsent()), []);
  if (!show) return null;
  const choose = (v: "all" | "essential") => {
    localStorage.setItem(KEY, v);
    window.dispatchEvent(new Event(CONSENT_EVENT));
    setShow(false);
  };
  return (
    <div className="fixed inset-x-3 bottom-20 z-40 mx-auto max-w-xl rounded-2xl bg-white p-4 shadow-xl ring-1 ring-black/10 sm:bottom-4">
      <div className="flex gap-3">
        <Cookie className="mt-0.5 size-6 shrink-0 text-brand-500" />
        <div className="text-sm">
          <p>
            Chúng mình dùng cookie để giỏ hàng hoạt động và đo lường quảng cáo.{" "}
            <Link to="/policy/bao-mat" className="text-brand-600 underline">Tìm hiểu thêm</Link>
          </p>
          <div className="mt-3 flex flex-wrap gap-2">
            <button className="btn-primary !py-1.5" onClick={() => choose("all")}>Đồng ý tất cả</button>
            <button className="btn-ghost !py-1.5" onClick={() => choose("essential")}>Chỉ cookie cần thiết</button>
          </div>
        </div>
      </div>
    </div>
  );
}
