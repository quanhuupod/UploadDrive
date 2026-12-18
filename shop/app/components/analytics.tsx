import { useEffect, useState } from "react";
import { CONSENT_EVENT, getConsent } from "./cookie-consent";

type Cfg = { gaId: string; metaPixelId: string; plausibleDomain: string };

function addScript(src: string, attrs: Record<string, string> = {}) {
  if (document.querySelector(`script[src="${src}"]`)) return;
  const s = document.createElement("script");
  s.async = true;
  s.src = src;
  for (const [k, v] of Object.entries(attrs)) s.setAttribute(k, v);
  document.head.appendChild(s);
}

/** Chỉ tải GA / Meta Pixel sau khi khách đồng ý cookie. Plausible không dùng cookie nên luôn tải. */
export function Analytics({ config }: { config: Cfg }) {
  const [consent, setConsent] = useState<string | null>(null);
  useEffect(() => {
    setConsent(getConsent());
    const on = () => setConsent(getConsent());
    window.addEventListener(CONSENT_EVENT, on);
    return () => window.removeEventListener(CONSENT_EVENT, on);
  }, []);

  useEffect(() => {
    if (config.plausibleDomain) addScript("https://plausible.io/js/script.js", { "data-domain": config.plausibleDomain, defer: "" });
    if (consent !== "all") return;
    const w = window as any;
    if (config.gaId && !w.gtag) {
      addScript(`https://www.googletagmanager.com/gtag/js?id=${encodeURIComponent(config.gaId)}`);
      w.dataLayer = w.dataLayer || [];
      w.gtag = function () {
        w.dataLayer.push(arguments);
      };
      w.gtag("js", new Date());
      w.gtag("config", config.gaId);
    }
    if (config.metaPixelId && !w.fbq) {
      const fbq: any = function (...args: any[]) {
        fbq.callMethod ? fbq.callMethod(...args) : fbq.queue.push(args);
      };
      fbq.queue = [];
      fbq.loaded = true;
      fbq.version = "2.0";
      w.fbq = w._fbq = fbq;
      addScript("https://connect.facebook.net/en_US/fbevents.js");
      w.fbq("init", config.metaPixelId);
      w.fbq("track", "PageView");
    }
  }, [consent, config]);
  return null;
}

/** Gửi sự kiện thương mại (AddToCart, Purchase...) tới các công cụ đã bật. */
export function track(event: string, data: Record<string, unknown> = {}) {
  if (typeof window === "undefined") return;
  const w = window as any;
  w.fbq?.("track", event, data);
  w.gtag?.("event", event, data);
  w.plausible?.(event, { props: data });
}
