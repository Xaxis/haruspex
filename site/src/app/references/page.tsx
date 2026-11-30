import type { Metadata } from "next";
import { bibliography } from "@/lib/repo";

export const metadata: Metadata = { title: "References" };

export default function ReferencesPage() {
  const sources = [...bibliography()].sort((a, b) => a.key.localeCompare(b.key));
  return (
    <>
      <h1>References</h1>
      <p className="dek column">
        Every source the research cites, {sources.length} in all. Each was opened at least to its abstract page; none is cited from memory. The summaries are the survey&apos;s own paraphrases.
      </p>
      <ol className="records">
        {sources.map((s) => (
          <li key={s.key} id={s.key} style={{ scrollMarginTop: "1rem" }}>
            <span className="id">{s.year}</span>
            <span>
              <a href={s.url} rel="noopener">
                {s.title}
              </a>
              <span className="note">
                {s.authors}
                {s.venue ? `. ${s.venue}` : ""}. {s.arxiv ? `arXiv ${s.arxiv}` : `doi ${s.doi}`}. <span className="id">{s.key}</span>
              </span>
              <span className="note">{s.summary}</span>
            </span>
          </li>
        ))}
      </ol>
    </>
  );
}
