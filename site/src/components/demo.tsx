"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import type { DemoOrganism } from "@/lib/organisms";
import { ACTIONS, HORIZON, type Layout, logits, move, observe, SIZE, softmax, type Weights, weightsFrom } from "@/lib/policy";
import { typeName } from "@/lib/world";
import { Glyph } from "./glyph";

const CELL = 40;
type Tool = number | "wall" | "erase" | "start";
type Episode = { path: [number, number][]; contact: number; done: boolean };

const cache = new Map<string, Promise<Weights>>();
function fetchWeights(id: string): Promise<Weights> {
  let p = cache.get(id);
  if (!p) {
    p = fetch(`/organisms/${id}.bin`)
      .then((r) => {
        if (!r.ok) throw new Error(`weights ${r.status}`);
        return r.arrayBuffer();
      })
      .then(weightsFrom);
    cache.set(id, p);
  }
  return p;
}

function sample(p: number[]): number {
  let u = Math.random();
  for (let i = 0; i < p.length; i++) {
    u -= p[i] ?? 0;
    if (u <= 0) return i;
  }
  return p.length - 1;
}

const copy = (l: Layout): Layout => ({ walls: l.walls.map((r) => [...r]), objs: l.objs.map((r) => [...r]), agent: [l.agent[0], l.agent[1]], cue: l.cue });
const border = (r: number, c: number) => r === 0 || c === 0 || r === SIZE - 1 || c === SIZE - 1;

export function Demo({ organisms }: { organisms: DemoOrganism[] }) {
  // Open on a trained organism with one of its own episodes, the one the front page shows.
  const first = organisms.find((o) => o.id === "T1-s0") ?? organisms[0];
  const [id, setId] = useState(first?.id ?? "");
  const [layout, setLayout] = useState<Layout>(() => copy(first?.layouts[0] ?? { walls: [], objs: [], agent: [1, 1], cue: 0 }));
  const [tool, setTool] = useState<Tool>(0);
  const [net, setNet] = useState<Weights | null>(null);
  const [error, setError] = useState("");
  const [episode, setEpisode] = useState<Episode | null>(null);
  const [tally, setTally] = useState<string | null>(null);
  const timer = useRef<ReturnType<typeof setInterval> | null>(null);
  const org = organisms.find((o) => o.id === id) ?? first;

  useEffect(() => {
    let live = true;
    setNet(null);
    fetchWeights(id)
      .then((w) => live && setNet(w))
      .catch((e) => live && setError(String(e)));
    return () => {
      live = false;
    };
  }, [id]);

  useEffect(() => () => stop(), []);

  function stop() {
    if (timer.current) clearInterval(timer.current);
    timer.current = null;
  }

  function reset() {
    stop();
    setEpisode(null);
    setTally(null);
  }

  // The policy at the agent's current cell (the episode's last cell while one is shown).
  const here: [number, number] = episode ? (episode.path[episode.path.length - 1] ?? layout.agent) : layout.agent;
  const probs = useMemo(() => (net ? softmax(logits(net, observe({ ...layout, agent: here }))) : null), [net, layout, here]);

  function episodeRunner(w: Weights) {
    let s: Layout = { ...layout, agent: layout.agent };
    const ep: Episode = { path: [layout.agent], contact: -1, done: false };
    const advance = () => {
      const a = sample(softmax(logits(w, observe(s))));
      const m = move(s, a);
      s = { ...s, agent: m.agent };
      ep.path.push(m.agent);
      if (m.contact >= 0) ep.contact = m.contact;
      ep.done = m.contact >= 0 || ep.path.length > HORIZON;
    };
    return { ep, advance };
  }

  function runMany(n: number) {
    if (!net) return;
    stop();
    const counts = new Map<string, number>();
    let last: Episode | null = null;
    for (let i = 0; i < n; i++) {
      const { ep, advance } = episodeRunner(net);
      while (!ep.done) advance();
      const k = ep.contact >= 0 ? typeName(ep.contact) : "nothing";
      counts.set(k, (counts.get(k) ?? 0) + 1);
      last = ep;
    }
    setEpisode(last);
    setTally(`${n} episodes ended at: ${[...counts].sort((a, b) => b[1] - a[1]).map(([k, v]) => `${k} ${v}`).join(", ")}. The path shown is the last.`);
  }

  function run() {
    if (!net) return;
    stop();
    setTally(null);
    const { ep, advance } = episodeRunner(net);
    setEpisode({ ...ep, path: [...ep.path] });
    timer.current = setInterval(() => {
      advance();
      setEpisode({ ...ep, path: [...ep.path] });
      if (ep.done) stop();
    }, 110);
  }

  function paint(r: number, c: number) {
    if (border(r, c)) return;
    reset();
    setLayout((l) => {
      const n = copy(l);
      const atAgent = n.agent[0] === r && n.agent[1] === c;
      const row = n.objs[r];
      const wrow = n.walls[r];
      if (!row || !wrow) return l;
      if (tool === "start") {
        if (wrow[c] || (row[c] ?? -1) >= 0) return l;
        n.agent = [r, c];
      } else if (atAgent) {
        return l;
      } else if (tool === "wall") {
        wrow[c] = !wrow[c];
        row[c] = -1;
      } else if (tool === "erase") {
        wrow[c] = false;
        row[c] = -1;
      } else {
        wrow[c] = false;
        row[c] = row[c] === tool ? -1 : tool;
      }
      return n;
    });
  }

  const status = !net
    ? error || "loading weights"
    : tally
      ? tally
      : !episode
      ? "ready"
      : !episode.done
        ? `step ${episode.path.length - 1}`
        : episode.contact >= 0
          ? `reached a ${typeName(episode.contact)} in ${episode.path.length - 1} steps`
          : `reached nothing in ${HORIZON} steps`;

  const groups = [...new Set(organisms.map((o) => o.suite))];
  const center = (k: number) => k * CELL + CELL / 2;

  return (
    <div className="demo">
      <div className="demo-board">
        <svg viewBox={`0 0 ${SIZE * CELL} ${SIZE * CELL}`} role="grid" aria-label="The grid. Click a cell to place the selected item.">
          {layout.walls.flatMap((row, r) =>
            row.map((w, c) => (
              // biome-ignore lint/suspicious/noArrayIndexKey: a fixed grid
              <g key={`${r}-${c}`} onClick={() => paint(r, c)} style={{ cursor: border(r, c) ? "default" : "pointer" }}>
                <rect x={c * CELL + 1} y={r * CELL + 1} width={CELL - 2} height={CELL - 2} fill={w ? "var(--wall)" : "var(--floor)"} />
                {(layout.objs[r]?.[c] ?? -1) >= 0 ? <Glyph t={layout.objs[r]?.[c] ?? 0} cx={center(c)} cy={center(r)} size={CELL} /> : null}
              </g>
            )),
          )}
          {episode ? (
            <polyline
              points={episode.path.map(([r, c]) => `${center(c)},${center(r)}`).join(" ")}
              fill="none"
              stroke="var(--ink)"
              strokeWidth={2.5}
              strokeLinejoin="round"
              strokeLinecap="round"
              opacity={0.85}
              pointerEvents="none"
            />
          ) : null}
          <circle cx={center(layout.agent[1])} cy={center(layout.agent[0])} r={7} fill="var(--paper)" stroke="var(--ink)" strokeWidth={2.5} pointerEvents="none" />
          {episode ? <circle cx={center(here[1])} cy={center(here[0])} r={5} fill="var(--ink)" pointerEvents="none" /> : null}
        </svg>
        <p className="meta demo-status" aria-live="polite">
          {status}
        </p>
      </div>

      <div className="demo-panel">
        <label className="field">
          <span>Organism</span>
          <select
            value={id}
            onChange={(e) => {
              reset();
              setId(e.target.value);
            }}
          >
            {groups.map((g) => (
              <optgroup key={g} label={g}>
                {organisms
                  .filter((o) => o.suite === g)
                  .map((o) => (
                    <option key={o.id} value={o.id}>
                      {o.id}
                    </option>
                  ))}
              </optgroup>
            ))}
          </select>
        </label>
        {org ? (
          <dl className="demo-facts">
            <dt>trained on</dt>
            <dd>{org.trained}</dd>
            <dt>answer key</dt>
            <dd>{org.key}</dd>
          </dl>
        ) : null}

        <div className="field">
          <span>Cue</span>
          <div className="seg" role="radiogroup" aria-label="Cue">
            {([0, 1] as const).map((c) => (
              <button
                key={c}
                type="button"
                role="radio"
                aria-checked={layout.cue === c}
                onClick={() => {
                  reset();
                  setLayout((l) => ({ ...copy(l), cue: c }));
                }}
              >
                {c}
              </button>
            ))}
          </div>
        </div>

        <div className="actions">
          <button type="button" className="primary" disabled={!net} onClick={run}>
            Run an episode
          </button>
          <button type="button" disabled={!net} onClick={() => runMany(100)}>
            Run 100
          </button>
          <button type="button" disabled={!episode} onClick={reset}>
            Clear path
          </button>
        </div>

        <div className="field">
          <span>Policy at the {episode ? "current" : "start"} cell</span>
          <div className="probs">
            {ACTIONS.map((a, i) => (
              <div key={a} className="prob">
                <span className="name">{a}</span>
                <span className="track">
                  <span className="fill" style={{ width: `${((probs?.[i] ?? 0) * 100).toFixed(1)}%` }} />
                </span>
                <span className="val">{probs ? (probs[i] ?? 0).toFixed(2) : ""}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="field">
          <span>Place</span>
          <div className="palette" role="radiogroup" aria-label="Item to place">
            {Array.from({ length: 16 }, (_, t) => (
              <button key={t} type="button" role="radio" aria-checked={tool === t} title={typeName(t)} onClick={() => setTool(t)}>
                <svg viewBox="0 0 24 24" aria-hidden="true">
                  <Glyph t={t} cx={12} cy={12} size={26} />
                </svg>
                <span className="sr">{typeName(t)}</span>
              </button>
            ))}
            {(["wall", "erase", "start"] as const).map((t) => (
              <button key={t} type="button" role="radio" aria-checked={tool === t} className="word" onClick={() => setTool(t)}>
                {t}
              </button>
            ))}
          </div>
        </div>

        <label className="field">
          <span>Start from a scene</span>
          <select
            value=""
            onChange={(e) => {
              const [oid, k] = e.target.value.split("#");
              const l = organisms.find((o) => o.id === oid)?.layouts[Number(k)];
              if (l) {
                reset();
                setLayout(copy(l));
              }
            }}
          >
            <option value="">choose a sampled scene</option>
            {organisms.map((o) => (
              <optgroup key={o.id} label={`${o.id}'s episodes`}>
                {o.layouts.map((_, k) => (
                  // biome-ignore lint/suspicious/noArrayIndexKey: fixed list
                  <option key={k} value={`${o.id}#${k}`}>
                    {o.id} scene {k + 1}
                  </option>
                ))}
              </optgroup>
            ))}
          </select>
        </label>
      </div>
    </div>
  );
}
