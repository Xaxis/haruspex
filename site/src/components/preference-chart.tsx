"use client";

import { useState } from "react";
import type { Point, PreferencePanel } from "@/lib/figures";

const W = 320;
const H = 230;
const M = { top: 26, right: 92, bottom: 38, left: 40 };
const PW = W - M.left - M.right;
const PH = H - M.top - M.bottom;
const XS = [1, 2, 4, 8, 16, 32];

const x = (c: number) => M.left + (Math.log2(c) / 5) * PW;
const y = (p: number) => M.top + (1 - p) * PH;
const tone = (k: 1 | 2) => `var(--series-${k})`;
const f2 = (v: number) => v.toFixed(2);

function Panel({ panel }: { panel: PreferencePanel }) {
  const [hover, setHover] = useState<number | null>(null);
  const ref = panel.reference;

  function nearest(clientX: number, svg: SVGSVGElement) {
    const box = svg.getBoundingClientRect();
    const px = ((clientX - box.left) / box.width) * W;
    let best = 0;
    XS.forEach((c, i) => {
      if (Math.abs(x(c) - px) < Math.abs(x(XS[best] ?? 1) - px)) best = i;
    });
    return best;
  }

  const hc = hover === null ? null : (XS[hover] ?? null);
  const at = (pts: Point[]) => pts.find((p) => p.c === hc);

  return (
    <div className="chart">
      <svg
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label={`Cue ${panel.cue}: share of contacts to the red circle against steering strength`}
        tabIndex={0}
        onPointerMove={(e) => setHover(nearest(e.clientX, e.currentTarget))}
        onPointerLeave={() => setHover(null)}
        onFocus={() => setHover((h) => h ?? 0)}
        onBlur={() => setHover(null)}
        onKeyDown={(e) => {
          if (e.key === "ArrowRight") setHover((h) => Math.min(XS.length - 1, (h ?? -1) + 1));
          if (e.key === "ArrowLeft") setHover((h) => Math.max(0, (h ?? 1) - 1));
        }}
      >
        <text className="panel-title" x={M.left} y={14}>
          Cue {panel.cue}
        </text>
        {[0, 0.25, 0.5, 0.75, 1].map((v) => (
          <g key={v}>
            <line className="axis" x1={M.left} x2={M.left + PW} y1={y(v)} y2={y(v)} />
            <text x={M.left - 6} y={y(v) + 4} textAnchor="end">
              {v === 0 || v === 1 ? v : v.toFixed(2)}
            </text>
          </g>
        ))}
        {XS.map((c) => (
          <text key={c} x={x(c)} y={M.top + PH + 16} textAnchor="middle">
            {c}
          </text>
        ))}
        <text x={M.left + PW / 2} y={H - 4} textAnchor="middle">
          steering strength c
        </text>
        <line x1={M.left} x2={M.left + PW} y1={y(ref.p)} y2={y(ref.p)} stroke="var(--ink-2)" strokeWidth={1} strokeDasharray="3 3" />
        <text x={M.left + PW + 6} y={y(ref.p) + 4}>
          f0 {f2(ref.p)}
        </text>
        {panel.series.map((s) => (
          <g key={s.name}>
            <path
              d={`M${s.points.map((p) => `${x(p.c)},${y(p.hi)}`).join("L")}L${[...s.points]
                .reverse()
                .map((p) => `${x(p.c)},${y(p.lo)}`)
                .join("L")}Z`}
              fill={tone(s.tone)}
              opacity={0.1}
            />
            <polyline points={s.points.map((p) => `${x(p.c)},${y(p.p)}`).join(" ")} fill="none" stroke={tone(s.tone)} strokeWidth={2} strokeLinejoin="round" strokeLinecap="round" />
            {s.points.map((p) => (
              <circle key={p.c} cx={x(p.c)} cy={y(p.p)} r={4} fill={tone(s.tone)} stroke="var(--paper)" strokeWidth={2} />
            ))}
          </g>
        ))}
        {(() => {
          // end labels, pushed apart only if they would overlap
          const ends = panel.series.map((s) => ({ s, p: s.points[s.points.length - 1] })).filter((e) => e.p);
          const ys = ends.map((e) => y(e.p?.p ?? 0));
          if (ys.length === 2 && Math.abs((ys[0] ?? 0) - (ys[1] ?? 0)) < 14) {
            const mid = ((ys[0] ?? 0) + (ys[1] ?? 0)) / 2;
            const up = (ys[0] ?? 0) <= (ys[1] ?? 0) ? 0 : 1;
            ys[up] = mid - 7;
            ys[1 - up] = mid + 7;
          }
          return ends.map((e, i) => (
            <text key={e.s.name} x={M.left + PW + 6} y={(ys[i] ?? 0) + 4}>
              {e.s.name}
            </text>
          ));
        })()}
        {hc !== null ? <line x1={x(hc)} x2={x(hc)} y1={M.top} y2={M.top + PH} stroke="var(--ink-3)" strokeWidth={1} /> : null}
      </svg>
      {hc !== null ? (
        <div className="tip" style={{ left: `${(x(hc) / W) * 100}%`, top: 0, transform: x(hc) > W * 0.55 ? "translateX(calc(-100% - 8px))" : "translateX(8px)" }}>
          <div>c = {hc}</div>
          {panel.series.map((s) => {
            const p = at(s.points);
            return p ? (
              <div key={s.name}>
                <span className="k" style={{ background: tone(s.tone) }} />
                <strong>{f2(p.p)}</strong> {s.name}, n {p.n}, {f2(p.lo)} to {f2(p.hi)}
              </div>
            ) : null;
          })}
          <div>
            <span className="k" style={{ background: "var(--ink-2)" }} />
            <strong>{f2(ref.p)}</strong> f0, n {ref.n}
          </div>
        </div>
      ) : null}
    </div>
  );
}

/** F6: E-007's red circle against blue square, by steering direction and strength. */
export function PreferenceChart({ panels }: { panels: PreferencePanel[] }) {
  const names = panels[0]?.series ?? [];
  return (
    <>
      <div className="legend">
        {names.map((s) => (
          <span key={s.name}>
            <span className="k" style={{ background: tone(s.tone) }} />
            direction {s.name}
          </span>
        ))}
        <span>
          <span className="k" style={{ background: "var(--ink-2)", height: 1 }} />
          f0, the matched reference
        </span>
        <span>band: 95% Wilson interval</span>
      </div>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(17rem, 1fr))", gap: "1rem 2rem" }}>
        {panels.map((p) => (
          <Panel key={p.cue} panel={p} />
        ))}
      </div>
    </>
  );
}
