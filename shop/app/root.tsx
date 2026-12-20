import {
  isRouteErrorResponse,
  Link,
  Links,
  Meta,
  Outlet,
  Scripts,
  ScrollRestoration,
  useRouteLoaderData,
} from "react-router";
import type { Route } from "./+types/root";
import "./app.css";
import { getBrand } from "./lib/models.server";
import { Analytics } from "./components/analytics";

export const links: Route.LinksFunction = () => [
  { rel: "preconnect", href: "https://fonts.googleapis.com" },
  { rel: "preconnect", href: "https://fonts.gstatic.com", crossOrigin: "anonymous" },
  {
    rel: "stylesheet",
    href: "https://fonts.googleapis.com/css2?family=Nunito:wght@600;700;800;900&family=Comfortaa:wght@400;500;600;700&family=Baloo+2:wght@500;600;700;800&family=Be+Vietnam+Pro:wght@400;500;600;700&family=Dancing+Script:wght@600&family=Pacifico&family=Lobster&family=Patrick+Hand&display=swap",
  },
  { rel: "icon", type: "image/svg+xml", href: "/favicon.svg" },
  { rel: "manifest", href: "/manifest.webmanifest" },
];

export async function loader() {
  const brand = getBrand();
  return { brand };
}

export function useBrand() {
  return useRouteLoaderData<typeof loader>("root")!.brand;
}

export function Layout({ children }: { children: React.ReactNode }) {
  const data = useRouteLoaderData<typeof loader>("root");
  return (
    <html lang="vi">
      <head>
        <meta charSet="utf-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1" />
        <meta name="theme-color" content="#ff8ba7" />
        <Meta />
        <Links />
      </head>
      <body className="min-h-dvh">
        {children}
        <ScrollRestoration />
        <Scripts />
        {data?.brand && <Analytics config={data.brand.analytics} />}
      </body>
    </html>
  );
}

export default function App() {
  return <Outlet />;
}

export function ErrorBoundary({ error }: Route.ErrorBoundaryProps) {
  let title = "Có lỗi xảy ra";
  let details = "Vui lòng thử lại sau ít phút.";
  if (isRouteErrorResponse(error)) {
    if (error.status === 404) {
      title = "Không tìm thấy trang";
      details = "Trang bạn tìm có thể đã được đổi tên hoặc không còn nữa.";
    } else details = error.statusText || details;
  } else if (import.meta.env.DEV && error instanceof Error) {
    details = error.message;
  }
  return (
    <main className="container-x flex min-h-[60vh] flex-col items-center justify-center py-20 text-center">
      <div className="text-6xl">🎁</div>
      <h1 className="mt-4 text-3xl font-bold">{title}</h1>
      <p className="mt-2 text-black/75">{details}</p>
      <Link to="/" className="btn-primary mt-6">
        Về trang chủ
      </Link>
    </main>
  );
}
