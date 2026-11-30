import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { FIGURES } from "@/components/figures";
import { Markdown } from "@/components/html";
import { experiments, REPO_URL } from "@/lib/repo";

export const dynamicParams = false;
export const generateStaticParams = () => experiments().map((e) => ({ id: e.id }));

type Props = { params: Promise<{ id: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { id } = await params;
  const e = experiments().find((x) => x.id === id);
  return { title: e ? `${e.id}: ${e.title}` : "Experiment" };
}

export default async function ExperimentPage({ params }: Props) {
  const { id } = await params;
  const e = experiments().find((x) => x.id === id);
  if (!e) notFound();
  const dir = `experiments/${e.dir}`;
  return (
    <article>
      <p className="crumb">
        <Link href="/experiments">Experiments</Link> / <span className="id">{e.id}</span>
      </p>
      <h1>{e.title}</h1>
      <p className="meta">
        <span className="id">{e.id}</span> · {e.done ? "complete" : "running, no result yet"} · <a href={`${REPO_URL}/tree/main/${dir}`}>code and raw data</a>
      </p>
      {(FIGURES[e.id] ?? []).map((Fig, i) => (
        // biome-ignore lint/suspicious/noArrayIndexKey: fixed list
        <Fig key={i} />
      ))}
      {e.done ? <Markdown md={e.body} source={`${dir}/result.md`} /> : <p className="column">{e.summary}</p>}
    </article>
  );
}
