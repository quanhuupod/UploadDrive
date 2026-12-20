import type { Route } from "./+types/faq";
import { listFaqs } from "~/lib/models.server";
import { Breadcrumb } from "~/components/breadcrumb";
import { jsonLd } from "~/lib/format";
import { TwoTone } from "~/components/two-tone";

export const meta: Route.MetaFunction = () => [{ title: "Câu hỏi thường gặp" }];
export const loader = () => ({ faqs: listFaqs() });

export default function Faq({ loaderData: { faqs } }: Route.ComponentProps) {
  return (
    <div className="container-x max-w-3xl">
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: jsonLd({ "@context": "https://schema.org", "@type": "FAQPage", mainEntity: faqs.map((f) => ({ "@type": "Question", name: f.q, acceptedAnswer: { "@type": "Answer", text: f.a } })) }) }} />
      <Breadcrumb items={[{ label: "Câu hỏi thường gặp" }]} />
      <h1 className="section-title mb-6"><TwoTone text="Câu hỏi thường gặp" /></h1>
      <div className="grid gap-2">
        {faqs.map((f) => (
          <details key={f.id} className="group rounded-2xl bg-white p-4 ring-1 ring-black/5 open:ring-brand-300">
            <summary className="flex cursor-pointer list-none items-center justify-between font-semibold">
              {f.q}<span className="text-brand-500 transition group-open:rotate-45">＋</span>
            </summary>
            <p className="mt-2 whitespace-pre-line text-sm text-black/80">{f.a}</p>
          </details>
        ))}
      </div>
    </div>
  );
}
