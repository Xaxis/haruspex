import { renderInline, renderMarkdown } from "@/lib/markdown";

/** Markdown from a repository file, rendered at build time. `source` is the file's repo path. */
export function Markdown({ md, source, className = "prose" }: { md: string; source: string; className?: string }) {
  return <div className={className} dangerouslySetInnerHTML={{ __html: renderMarkdown(md, source) }} />;
}

export function Inline({ md, source }: { md: string; source: string }) {
  return <span dangerouslySetInnerHTML={{ __html: renderInline(md, source) }} />;
}
