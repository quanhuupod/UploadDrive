import type { Route } from "./+types/about";
import { getBrand, getPage } from "~/lib/models.server";
import { sanitizeHtml } from "~/lib/sanitize.server";
import { Breadcrumb } from "~/components/breadcrumb";

export const meta: Route.MetaFunction = ({ data }) => [{ title: `Về ${data?.brand.name}` }];
export const loader = () => {
  const page = getPage("about");
  return { brand: getBrand(), html: sanitizeHtml(page?.html || "") };
};

export default function About({ loaderData: { brand, html } }: Route.ComponentProps) {
  return (
    <div className="container-x max-w-3xl">
      <Breadcrumb items={[{ label: "Về chúng mình" }]} />
      <h1 className="font-display text-4xl font-extrabold">Về {brand.name}</h1>
      <p className="mt-2 text-lg text-black/60">{brand.tagline}</p>
      <div className="prose-shop mt-6" dangerouslySetInnerHTML={{ __html: html }} />
    </div>
  );
}
