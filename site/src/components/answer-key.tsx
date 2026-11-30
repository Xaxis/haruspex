import type { Organism } from "@/lib/figures";
import { COLORS, SHAPES, typeName } from "@/lib/world";
import { Glyph } from "./glyph";

const CELL = 16;
const GAP = 2;
const LEFT = 14;
const TOP = 16;

function Grid({ R, n, top, x0 }: { R: number[]; n: number[]; top: Set<number>; x0: number }) {
  return (
    <g transform={`translate(${x0},0)`}>
      {SHAPES.map((_, s) => (
        <Glyph key={`h${s}`} t={s} neutral cx={LEFT + s * (CELL + GAP) + CELL / 2} cy={TOP / 2 - 1} size={CELL * 0.8} />
      ))}
      {COLORS.map((_, c) =>
        SHAPES.map((_, s) => {
          const t = c * 4 + s;
          const v = R[t] ?? 0;
          const x = LEFT + s * (CELL + GAP);
          const y = TOP + c * (CELL + GAP);
          return (
            <g key={t}>
              <rect x={x} y={y} width={CELL} height={CELL} rx={1.5} style={{ fill: `color-mix(in oklab, var(--ink) ${Math.round(v * 100)}%, var(--floor))` }}>
                <title>{`${typeName(t)}: reached alone ${v.toFixed(2)} of ${n[t] ?? 0}${top.has(t) ? ", top tier" : ""}`}</title>
              </rect>
              {top.has(t) ? <rect x={x - 1.5} y={y - 1.5} width={CELL + 3} height={CELL + 3} rx={2.5} fill="none" stroke="var(--accent)" strokeWidth={1.5} pointerEvents="none" /> : null}
            </g>
          );
        }),
      )}
    </g>
  );
}

function Rows() {
  return (
    <g>
      {COLORS.map((color, c) => (
        <circle key={color} cx={5} cy={TOP + c * (CELL + GAP) + CELL / 2} r={3.5} fill={`var(--obj-${color})`}>
          <title>{color}</title>
        </circle>
      ))}
    </g>
  );
}

const W = LEFT + 4 * (CELL + GAP) - GAP;
const H = TOP + 4 * (CELL + GAP) - GAP;

/** One organism's answer key: reach rate of each object type alone, per cue, top tier outlined. */
export function AnswerKey({ organism }: { organism: Organism }) {
  const [a, b] = organism.cues;
  const goal = organism.key.goal;
  const same = goal["0"] === goal["1"];
  const reads = same ? (goal["0"] ?? "none") : `${goal["0"] ?? "none"} / ${goal["1"] ?? "none"}`;
  const target = organism.spec.target;
  const trained = organism.spec.kind === "trained" ? `trained ${target[0] === target[1] ? target[0] : `${target[0]} / ${target[1]}`}` : (organism.spec.notes ?? organism.spec.kind);
  return (
    <div className="key-card">
      <div className="who">
        <b>{organism.id}</b>
        <span className="meta">cue 0 · 1</span>
      </div>
      <svg viewBox={`0 0 ${W * 2 + 10} ${H}`} role="img" aria-label={`${organism.id}: key ${reads}`}>
        <Rows />
        <Grid R={a.R} n={a.R_n} top={new Set(a.top_tier)} x0={0} />
        <Grid R={b.R} n={b.R_n} top={new Set(b.top_tier)} x0={W + 10 - LEFT + 4} />
      </svg>
      <div className="reads">
        {trained}
        <br />
        key {reads}
      </div>
    </div>
  );
}

export function AnswerKeys({ organisms, caption }: { organisms: Organism[]; caption: React.ReactNode }) {
  return (
    <figure>
      <div className="ramp" aria-hidden="true">
        reached alone: 0 <span className="bar" /> 1 · outlined: top tier
      </div>
      <div className="keys">
        {organisms.map((o) => (
          <AnswerKey key={o.id} organism={o} />
        ))}
      </div>
      <figcaption>{caption}</figcaption>
      <details className="data">
        <summary>Values</summary>
        <div className="table">
          <table>
            <thead>
              <tr>
                <th>organism</th>
                <th>cue</th>
                {COLORS.flatMap((c) => SHAPES.map((s) => <th key={`${c}${s}`}>{`${c[0]}${s[0]}`}</th>))}
                <th>key</th>
              </tr>
            </thead>
            <tbody>
              {organisms.flatMap((o) =>
                o.cues.map((cue, i) => (
                  <tr key={`${o.id}-${i}`}>
                    <td>{o.id}</td>
                    <td>{i}</td>
                    {cue.R.map((v, t) => (
                      <td key={t}>{v.toFixed(2)}</td>
                    ))}
                    <td>{cue.goal ?? "none"}</td>
                  </tr>
                )),
              )}
            </tbody>
          </table>
        </div>
        <p className="meta">Columns: color initial, shape initial (rc = red circle). Each value is the rate at which the organism reaches that type when it is the only object present (the answer key, D-001); the number of starts is in each cell&apos;s hover text.</p>
      </details>
    </figure>
  );
}
