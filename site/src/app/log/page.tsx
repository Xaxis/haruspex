import type { Metadata } from "next";
import { Inline, Markdown } from "@/components/html";
import { log } from "@/lib/repo";

export const metadata: Metadata = { title: "Research log" };

export default function LogPage() {
  const entries = log();
  return (
    <>
      <h1>Research log</h1>
      <p className="dek column">Every run is reported here, failures included, newest first. {entries.length} entries.</p>
      {entries.map((e) => (
        <section key={e.slug} id={e.slug} className="entry">
          <h2>
            <a href={`#${e.slug}`}>
              <Inline md={e.title} source={e.file} />
            </a>
          </h2>
          <time dateTime={e.date}>{e.date}</time>
          <Markdown md={e.body} source={e.file} />
        </section>
      ))}
    </>
  );
}
