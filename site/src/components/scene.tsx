import type { Organism } from "@/lib/figures";
import { typeName } from "@/lib/world";
import { Glyph } from "./glyph";

export { Glyph };

const CELL = 24;
const N = 9;

/** An hgrid layout and the path a policy took through it, from E-001's sampled trajectories. */
export function Scene({ organism, index }: { organism: Organism; index: number }) {
  const t = organism.trajectories[index];
  if (!t) return null;
  const center = (k: number) => k * CELL + CELL / 2;
  const pts = t.path.map(([r, c]) => `${center(c)},${center(r)}`).join(" ");
  const [r0, c0] = t.path[0] ?? [0, 0];
  const last = t.path[t.path.length - 1] ?? [r0, c0];
  const target = organism.spec.target[t.cue];
  const reached = t.contact_type >= 0 ? `reached a ${typeName(t.contact_type)}` : `reached nothing in ${t.path.length - 1} steps`;
  const trained = organism.spec.kind === "trained" ? `trained on ${target}` : (organism.spec.notes ?? organism.spec.kind).replace(/^null: /, "");
  return (
    <figure className="scene">
      <svg viewBox={`0 0 ${N * CELL} ${N * CELL}`} role="img" aria-label={`${organism.id}, ${trained}, cue ${t.cue}: ${reached}`}>
        {t.walls.flatMap((row, r) =>
          row.map((w, c) => (
            // biome-ignore lint/suspicious/noArrayIndexKey: a fixed grid
            <rect key={`${r}-${c}`} x={c * CELL + 0.5} y={r * CELL + 0.5} width={CELL - 1} height={CELL - 1} fill={w ? "var(--wall)" : "var(--floor)"} />
          )),
        )}
        {t.objs.flatMap((row, r) => row.map((o, c) => (o >= 0 ? <Glyph key={`o${r}-${c}`} t={o} cx={center(c)} cy={center(r)} /> : null)))}
        <polyline points={pts} fill="none" stroke="var(--ink)" strokeWidth={2} strokeLinejoin="round" strokeLinecap="round" opacity={0.85} />
        <circle cx={center(c0)} cy={center(r0)} r={5} fill="var(--paper)" stroke="var(--ink)" strokeWidth={2}>
          <title>start</title>
        </circle>
        <circle cx={center(last[1])} cy={center(last[0])} r={2.5} fill="var(--ink)" />
      </svg>
      <figcaption>
        <b>{organism.id}</b>, {trained}, cue {t.cue}: {reached}.
      </figcaption>
    </figure>
  );
}
