import type { Metadata } from "next";
import Link from "next/link";
import { findings } from "@/lib/repo";

export const metadata: Metadata = { title: "Findings" };

export default function FindingsPage() {
  return (
    <>
      <h1>Findings</h1>
      <p className="dek column">
        What the record supports, each labeled <em>established</em>, <em>suggestive</em> or <em>speculative</em> and tied to the experiments it rests on. Nothing on this site claims more than these.
      </p>
      <ul className="records">
        {findings().map((f) => (
          <li key={f.id}>
            <span className="id">{f.id}</span>
            <span>
              <Link href={`/findings/${f.id}`}>{f.title}</Link> <span className="label">{f.label}</span>
              <span className="note">
                {f.date} · rests on {f.evidence.map((e, i) => [i ? ", " : "", <Link key={e} href={`/experiments/${/^E-\d+/.exec(e)?.[0] ?? e}`}>{e}</Link>])}
              </span>
            </span>
          </li>
        ))}
      </ul>
    </>
  );
}
