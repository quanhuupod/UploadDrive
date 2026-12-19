import { getBrand } from "~/lib/models.server";

export function loader() {
  const b = getBrand();
  return new Response(
    JSON.stringify({
      name: b.name, short_name: b.name, description: b.tagline, start_url: "/", display: "standalone",
      background_color: "#ffffff", theme_color: "#ff8ba7",
      icons: [{ src: "/favicon.svg", sizes: "any", type: "image/svg+xml" }],
    }),
    { headers: { "Content-Type": "application/manifest+json" } },
  );
}
