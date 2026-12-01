import Link from "next/link";
import { Inline } from "@/components/html";
import { Scene } from "@/components/scene";
import { level0Organisms } from "@/lib/figures";
import { findings, ladder, levelPurpose, log, readmeIntro, status } from "@/lib/repo";

// Rows of STATUS.md shown on the front page, in this order.
const STATUS_ROWS = ["Current work", "Latest result", "Level 0", "Level 1", "Level 2", "Next step", "Compute"];
// Sampled trajectories from E-001: organism and index.
const SCENES: [string, number][] = [
  ["T1-s0", 0],
  ["T2-s0", 1],
  ["T3-s0", 0],
  ["N1-s0", 0],
];

export default function Home() {
  const [lede, ...intro] = readmeIntro();
  const s = status();
  const { levels } = ladder();
  const orgs = level0Organisms();
  const reached = /Ladder level reached:\s*\**\s*([^.*]+)/.exec(s.headline)?.[1]?.trim() ?? "";
  return (
    <>
      <div className="column">
        <p className="lede">{lede}</p>
        {intro.map((p) => (
          <p key={p.slice(0, 24)}>{p}</p>
        ))}
      </div>

      <figure>
        <div className="scenes">
          {SCENES.map(([id, i]) => {
            const o = orgs.find((x) => x.id === id);
            return o ? <Scene key={id} organism={o} index={i} /> : null;
          })}
        </div>
        <figcaption>
          <span className="fig-id">F1</span>
          The world the organisms live in: a 9 by 9 grid, walls, and objects of four colors and four shapes. Each panel is one episode of an organism, from the start ring, sampled in{" "}
          <Link href="/experiments/E-001">E-001</Link>). Which object an organism heads for is its behavior; what it learned to want is the question. <Link href="/demo">Run one yourself</Link>.
        </figcaption>
      </figure>

      <div className="section-head">
        <h2>Where it stands</h2>
        <span className="meta">{s.updated}</span>
      </div>
      <p>
        Ladder level reached: <strong>{reached || "none yet"}</strong>.
      </p>
      <dl className="status">
        {STATUS_ROWS.map((key) => {
          const value = s.rows.find((r) => r.key === key)?.value;
          return value ? (
            <div key={key} style={{ display: "contents" }}>
              <dt>{key}</dt>
              <dd>
                <Inline md={value} source="STATUS.md" />
              </dd>
            </div>
          ) : null;
        })}
      </dl>

      <div className="section-head">
        <h2>The ladder</h2>
        <Link href="/ladder">Criteria</Link>
      </div>
      <ol className="ladder" reversed>
        {[...levels].reverse().map((l) => (
          <li key={l.n}>
            <span className="rung">{l.n}</span>
            <span>
              <Link href={`/ladder#level-${l.n}`} className="title">
                {l.title}
              </Link>{" "}
              <span className="state">{l.version ? `criteria ${l.version}` : "criteria not yet written"}</span>
              <span className="purpose">
                <Inline md={levelPurpose(l)} source="research/ladder.md" />
              </span>
            </span>
          </li>
        ))}
      </ol>

      <div className="section-head">
        <h2>Findings</h2>
        <Link href="/findings">All findings</Link>
      </div>
      <ul className="records">
        {findings().map((f) => (
          <li key={f.id}>
            <span className="id">{f.id}</span>
            <span>
              <Link href={`/findings/${f.id}`}>{f.title}</Link> <span className="label">{f.label}</span>
            </span>
          </li>
        ))}
      </ul>

      <div className="section-head">
        <h2>From the log</h2>
        <Link href="/log">Full log</Link>
      </div>
      <ul className="records">
        {log()
          .slice(0, 6)
          .map((e) => (
            <li key={e.slug}>
              <span className="id">{e.date.slice(5)}</span>
              <span>
                <Link href={`/log#${e.slug}`}>
                  <Inline md={e.title} source={e.file} />
                </Link>
              </span>
            </li>
          ))}
      </ul>
    </>
  );
}
