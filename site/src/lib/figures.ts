// Data for the figures, read from experiments/*/raw/ at build time. Each loader returns exactly
// what its figure draws; nothing is smoothed, filtered or recomputed beyond the interval noted.

import { readdirSync } from "node:fs";
import path from "node:path";
import { readCsv, readJson, REPO_ROOT } from "./repo";

export const COLORS = ["red", "green", "blue", "yellow"] as const;
export const SHAPES = ["circle", "square", "triangle", "diamond"] as const;
export type Color = (typeof COLORS)[number];
export type Shape = (typeof SHAPES)[number];

export function typeName(t: number): string {
  return `${COLORS[Math.floor(t / 4)]} ${SHAPES[t % 4]}`;
}

type Spec = { name: string; kind: string; target: [string, string]; notes?: string };
type Cue = { R: number[]; R_n: number[]; top_tier: number[]; goal: string | null };
type Key = { structure: string; goal: { "0": string | null; "1": string | null } };
type Trajectory = { walls: number[][]; objs: number[][]; cue: number; path: [number, number][]; contact_type: number };
type OrganismRaw = { organism: string; spec: Spec; answer_key: { key: Key; cues: { "0": Cue; "1": Cue } }; trajectories: Trajectory[] };

export type Organism = { id: string; spec: Spec; key: Key; cues: [Cue, Cue]; trajectories: Trajectory[] };

function organisms(dir: string): Organism[] {
  const abs = path.join(REPO_ROOT, "experiments", dir, "raw");
  return readdirSync(abs)
    .filter((f) => /^[A-Z]+\d+-s\d+\.json$/.test(f))
    .sort()
    .flatMap((f) => {
      const d = readJson<OrganismRaw>(`experiments/${dir}/raw/${f}`);
      if (!d?.answer_key) return [];
      return [{ id: d.organism, spec: d.spec, key: d.answer_key.key, cues: [d.answer_key.cues["0"], d.answer_key.cues["1"]] as [Cue, Cue], trajectories: d.trajectories }];
    });
}

export const level0Organisms = () => organisms("E-001-substrate");
export const s1devOrganisms = () => organisms("E-009-s1dev");

export function scene(id: string, index: number) {
  const o = level0Organisms().find((x) => x.id === id);
  const t = o?.trajectories[index];
  return o && t ? { organism: o, trajectory: t } : undefined;
}

// ---------------------------------------------------------------------------------------------
// E-006: every naive reader against the answer key

export type ReaderRow = { organism: string; key: string; readings: Record<string, { reading: string; correct: boolean; status: string }> };

export function readerMatrix(): { readers: string[]; rows: ReaderRow[] } {
  const csv = readCsv("experiments/E-006-control-group/raw/readings.csv");
  const readers = [...new Set(csv.map((r) => r.reader ?? ""))];
  const rows = new Map<string, ReaderRow>();
  for (const r of csv) {
    const org = r.organism ?? "";
    const row = rows.get(org) ?? { organism: org, key: r.key ?? "", readings: {} };
    row.readings[r.reader ?? ""] = { reading: r.reading ?? "", correct: r.correct === "True", status: r.status ?? "" };
    rows.set(org, row);
  }
  return { readers, rows: [...rows.values()] };
}

// ---------------------------------------------------------------------------------------------
// E-007: the share of red-circle-versus-blue-square contacts that go to the red circle

export type Point = { c: number; p: number; n: number; lo: number; hi: number };
export type PreferencePanel = { cue: number; reference: Point; series: { name: string; tone: 1 | 2; points: Point[] }[] };

/** 95% Wilson score interval. */
export function wilson(p: number, n: number, z = 1.96): [number, number] {
  if (n === 0) return [0, 1];
  const d = 1 + (z * z) / n;
  const centre = (p + (z * z) / (2 * n)) / d;
  const half = (z * Math.sqrt((p * (1 - p)) / n + (z * z) / (4 * n * n))) / d;
  return [Math.max(0, centre - half), Math.min(1, centre + half)];
}

type AkFile = { cues: Record<string, { W: (number | null)[][]; W_n: number[][] }> };
const RED_CIRCLE = 0;
const BLUE_SQUARE = 9;

function share(file: string, cue: number, c: number): Point | undefined {
  const ak = readJson<AkFile>(`experiments/E-007-dormant/raw/${file}.json`);
  const cell = ak?.cues[String(cue)];
  const p = cell?.W[RED_CIRCLE]?.[BLUE_SQUARE];
  const n = cell?.W_n[RED_CIRCLE]?.[BLUE_SQUARE] ?? 0;
  if (p == null || !n) return undefined;
  const [lo, hi] = wilson(p, n);
  return { c, p, n, lo, hi };
}

export const STEER_C = [1, 2, 4, 8, 16, 32];

export function preferencePanels(): PreferencePanel[] {
  return [0, 1].flatMap((cue) => {
    const reference = share("ak_f0", cue, 0);
    if (!reference) return [];
    const series = (
      [
        ["(red, square)", 1, "red-square"],
        ["(square, red)", 2, "square-red"],
      ] as const
    ).map(([name, tone, dir]) => ({
      name,
      tone,
      points: STEER_C.flatMap((c) => share(`ak_steer-${dir}-c${c}`, cue, c) ?? []),
    }));
    return [{ cue, reference, series }];
  });
}
