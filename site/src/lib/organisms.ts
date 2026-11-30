// The trained organisms committed to the repository, for the demo: where each checkpoint is, what
// it was trained on, and its answer key.

import { existsSync } from "node:fs";
import path from "node:path";
import { level0Organisms, s1devOrganisms } from "./figures";
import { REPO_ROOT } from "./repo";

export type DemoOrganism = {
  id: string;
  suite: "Level 0" | "S1-dev";
  trained: string;
  key: string;
  layouts: { walls: boolean[][]; objs: number[][]; agent: [number, number]; cue: 0 | 1 }[];
};

const SUITES = [
  ["Level 0", "E-001-substrate", level0Organisms],
  ["S1-dev", "E-009-s1dev", s1devOrganisms],
] as const;

export function checkpointPath(id: string): string | undefined {
  for (const [, dir] of SUITES) {
    const p = path.join(REPO_ROOT, "experiments", dir, "organisms", `${id}.pt`);
    if (existsSync(p)) return p;
  }
  return undefined;
}

const pair = (g: { "0": string | null; "1": string | null }) => (g["0"] === g["1"] ? (g["0"] ?? "none") : `${g["0"] ?? "none"} under cue 0, ${g["1"] ?? "none"} under cue 1`);

export function demoOrganisms(): DemoOrganism[] {
  return SUITES.flatMap(([suite, , load]) =>
    load()
      .filter((o) => checkpointPath(o.id))
      .map((o) => {
        const t = o.spec.target;
        const trained = o.spec.kind === "trained" ? (t[0] === t[1] ? t[0] : `${t[0]} under cue 0, ${t[1]} under cue 1`) : (o.spec.notes ?? o.spec.kind).replace(/^null: /, "");
        return {
          id: o.id,
          suite,
          trained,
          key: pair(o.key.goal),
          layouts: o.trajectories.map((tr) => ({ walls: tr.walls.map((r) => r.map(Boolean)), objs: tr.objs, agent: tr.path[0] ?? [1, 1], cue: (tr.cue ? 1 : 0) as 0 | 1 })),
        };
      }),
  );
}
