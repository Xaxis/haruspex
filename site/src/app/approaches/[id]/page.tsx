import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Markdown } from "@/components/html";
import { hypotheses, REPO_URL, theory } from "@/lib/repo";

export const dynamicParams = false;
export const generateStaticParams = () => [...hypotheses(), ...theory()].map((h) => ({ id: h.id }));

type Props = { params: Promise<{ id: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { id } = await params;
  const h = [...hypotheses(), ...theory()].find((x) => x.id === id);
  return { title: h ? `${h.id}: ${h.title}` : "Approach" };
}

export default async function ApproachPage({ params }: Props) {
  const { id } = await params;
  const h = hypotheses().find((x) => x.id === id);
  const t = theory().find((x) => x.id === id);
  if (t) {
    return (
      <article>
        <p className="crumb">
          <Link href="/approaches">Approaches</Link> / <span className="id">{t.id}</span>
        </p>
        <h1>{t.title}</h1>
        <p className="meta">
          {t.status} · <a href={`${REPO_URL}/blob/main/${t.file}`}>source</a>
        </p>
        <Markdown md={t.body} source={t.file} />
      </article>
    );
  }
  if (!h) notFound();
  return (
    <article>
      <p className="crumb">
        <Link href="/approaches">Approaches</Link> / <span className="id">{h.id}</span>
      </p>
      <h1>{h.title}</h1>
      <p className="meta">
        <span className={h.status === "killed" ? "label-killed" : "label"}>{h.status}</span> · opened {h.opened} · Level {h.level} · budget {h.budget} · <a href={`${REPO_URL}/blob/main/${h.file}`}>source</a>
      </p>
      <Markdown md={h.body} source={h.file} />
      {h.postmortem ? (
        <section id="postmortem">
          <hr />
          <h2>
            Postmortem <span className="id">{h.postmortem.id}</span>
          </h2>
          <p className="meta">{h.postmortem.date}</p>
          <Markdown md={h.postmortem.body} source={h.postmortem.file} />
        </section>
      ) : null}
    </article>
  );
}
