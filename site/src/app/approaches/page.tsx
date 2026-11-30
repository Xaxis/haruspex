import type { Metadata } from "next";
import Link from "next/link";
import { hypotheses, theory } from "@/lib/repo";

export const metadata: Metadata = { title: "Approaches" };

const ORDER = ["active", "planned", "parked", "killed"];

export default function ApproachesPage() {
  const hs = [...hypotheses()].sort((a, b) => ORDER.indexOf(a.status) - ORDER.indexOf(b.status) || a.id.localeCompare(b.id));
  const counts = ORDER.map((s) => [s, hs.filter((h) => h.status === s).length] as const).filter(([, n]) => n);
  return (
    <>
      <h1>Approaches</h1>
      <p className="dek column">
        Every line of attack is registered with a falsifying experiment, a kill criterion and a budget before work on it starts. Killed lines keep a postmortem, so no dead end is rerun without a new reason. {counts.map(([s, n]) => `${n} ${s}`).join(", ")}.
      </p>
      <ul className="records">
        {hs.map((h) => (
          <li key={h.id}>
            <span className="id">{h.id}</span>
            <span>
              <Link href={`/approaches/${h.id}`}>{h.title}</Link> <span className={h.status === "killed" ? "label-killed" : "label"}>{h.status}</span>
              <span className="note">
                Level {h.level}
                {h.evidence.length ? (
                  <>
                    {" "}
                    · evidence {h.evidence.map((e, i) => [i ? ", " : "", <Link key={e} href={`/experiments/${/^E-\d+/.exec(e)?.[0] ?? e}`}>{e}</Link>])}
                  </>
                ) : null}
                {h.postmortem ? (
                  <>
                    {" "}
                    · <Link href={`/approaches/${h.id}#postmortem`}>postmortem</Link>
                  </>
                ) : null}
              </span>
            </span>
          </li>
        ))}
      </ul>

      <div className="section-head">
        <h2>Theory</h2>
      </div>
      <ul className="records">
        {theory().map((t) => (
          <li key={t.id}>
            <span className="id">{t.id}</span>
            <span>
              <Link href={`/approaches/${t.id}`}>{t.title}</Link>
              <span className="note">{t.status}</span>
            </span>
          </li>
        ))}
      </ul>
    </>
  );
}
