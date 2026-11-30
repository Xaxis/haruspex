import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { FIGURES } from "@/components/figures";
import { Markdown } from "@/components/html";
import { findings } from "@/lib/repo";

export const dynamicParams = false;
export const generateStaticParams = () => findings().map((f) => ({ id: f.id }));

type Props = { params: Promise<{ id: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { id } = await params;
  const f = findings().find((x) => x.id === id);
  return { title: f ? `${f.id}: ${f.heading}` : "Finding" };
}

export default async function FindingPage({ params }: Props) {
  const { id } = await params;
  const f = findings().find((x) => x.id === id);
  if (!f) notFound();
  const source = `research/findings/${f.id}`;
  return (
    <article>
      <p className="crumb">
        <Link href="/findings">Findings</Link> / <span className="id">{f.id}</span>
      </p>
      <h1>{f.heading}</h1>
      <p className="meta">
        <span className="label">{f.label}</span> · {f.date} · rests on{" "}
        {f.evidence.map((e, i) => [i ? ", " : "", <Link key={e} href={`/experiments/${/^E-\d+/.exec(e)?.[0] ?? e}`}>{e}</Link>])}
      </p>
      {(FIGURES[f.id] ?? []).map((Fig, i) => (
        // biome-ignore lint/suspicious/noArrayIndexKey: fixed list
        <Fig key={i} />
      ))}
      <Markdown md={f.body} source={`${source}.md`} />
    </article>
  );
}
