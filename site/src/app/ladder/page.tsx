import type { Metadata } from "next";
import { Markdown } from "@/components/html";
import { ladder } from "@/lib/repo";

export const metadata: Metadata = { title: "The ladder" };

export default function LadderPage() {
  const { intro, levels } = ladder();
  return (
    <>
      <h1>The ladder</h1>
      <Markdown md={intro} source="research/ladder.md" />
      {levels.map((l) => (
        <section key={l.n} id={`level-${l.n}`} style={{ scrollMarginTop: "1rem" }}>
          <h2>
            Level {l.n}: {l.title} {l.version ? <span className="meta">({l.version})</span> : null}
          </h2>
          <Markdown md={l.body} source="research/ladder.md" />
        </section>
      ))}
    </>
  );
}
