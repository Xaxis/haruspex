// Everything the site shows is read from the research repository at build time. Nothing here
// writes, summarizes or rewords a result: pages render the repository's own files.

import { execFileSync } from "node:child_process";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import path from "node:path";
import { parse as parseToml } from "smol-toml";

export const REPO_ROOT = path.resolve(process.cwd(), "..");
export const REPO_URL = "https://github.com/Xaxis/haruspex";

function read(rel: string): string {
  return readFileSync(path.join(REPO_ROOT, rel), "utf8");
}

function list(dir: string, pattern: RegExp): string[] {
  const abs = path.join(REPO_ROOT, dir);
  if (!existsSync(abs)) return [];
  return readdirSync(abs)
    .filter((f) => pattern.test(f))
    .sort();
}

/** Split TOML front matter (between +++ lines) from a Markdown body. */
function frontMatter(text: string): { meta: Record<string, unknown>; body: string } {
  const m = /^\+\+\+\n([\s\S]*?)\n\+\+\+\n?/.exec(text);
  if (!m) return { meta: {}, body: text };
  return { meta: parseToml(m[1] ?? "") as Record<string, unknown>, body: text.slice(m[0].length) };
}

/** The body without its first "# " heading, which pages render themselves. */
function dropTitle(body: string): string {
  return body.replace(/^\s*# .*\n+/, "");
}

const str = (v: unknown): string => (typeof v === "string" ? v : "");
const capitalize = (s: string): string => s.charAt(0).toUpperCase() + s.slice(1);
const strs = (v: unknown): string[] => (Array.isArray(v) ? v.filter((x): x is string => typeof x === "string") : []);

// ---------------------------------------------------------------------------------------------
// Build provenance

export function buildCommit(): string {
  const env = process.env.HARUSPEX_COMMIT ?? process.env.VERCEL_GIT_COMMIT_SHA;
  if (env) return env;
  try {
    return execFileSync("git", ["rev-parse", "HEAD"], { cwd: REPO_ROOT, encoding: "utf8" }).trim();
  } catch {
    return "unknown";
  }
}

// ---------------------------------------------------------------------------------------------
// STATUS.md

export type Status = { updated: string; headline: string; rows: { key: string; value: string }[] };

export function status(): Status {
  const text = read("STATUS.md");
  const updated = /^Updated (.+?)\.?$/m.exec(text)?.[1] ?? "";
  const headline = /^\*\*Ladder level reached:.*$/m.exec(text)?.[0] ?? "";
  const rows: { key: string; value: string }[] = [];
  for (const line of text.split("\n")) {
    const m = /^\|\s*([^|]+?)\s*\|\s*(.*?)\s*\|\s*$/.exec(line);
    if (!m || /^-+$/.test(m[1] ?? "") || !m[1]) continue;
    rows.push({ key: m[1], value: m[2] ?? "" });
  }
  return { updated, headline, rows };
}

export function statusRow(s: Status, key: string): string | undefined {
  return s.rows.find((r) => r.key === key)?.value;
}

// ---------------------------------------------------------------------------------------------
// The ladder

export type Level = { n: number; title: string; version: string; body: string };

export function ladder(): { intro: string; levels: Level[] } {
  const text = read("research/ladder.md");
  const parts = text.split(/\n(?=## Level \d)/);
  const intro = dropTitle(parts[0] ?? "").replace(/\n---\s*$/, "");
  const levels: Level[] = [];
  for (const part of parts.slice(1)) {
    const m = /^## Level (\d): (.+?)(?: \((v[\d.]+)\))?\n/.exec(part);
    if (!m) continue;
    const body = part.slice(m[0].length).split(/\n---\s*\n/)[0] ?? "";
    levels.push({ n: Number(m[1]), title: m[2] ?? "", version: m[3] ?? "", body: body.trim() });
  }
  return { intro, levels };
}

// ---------------------------------------------------------------------------------------------
// Findings

export type Finding = { id: string; title: string; label: string; evidence: string[]; date: string; heading: string; body: string };

export function findings(): Finding[] {
  return list("research/findings", /^F-\d+.*\.md$/).map((f) => {
    const { meta, body } = frontMatter(read(`research/findings/${f}`));
    const heading = (/^# (.+)$/m.exec(body)?.[1] ?? str(meta.title)).replace(/^F-\d+:\s*/, "");
    return {
      id: str(meta.id),
      title: str(meta.title),
      label: str(meta.label),
      evidence: strs(meta.evidence),
      date: str(meta.date),
      heading,
      body: dropTitle(body),
    };
  });
}

// ---------------------------------------------------------------------------------------------
// Hypotheses (the approaches map), postmortems and theory notes

export type Hypothesis = {
  id: string;
  title: string;
  status: string;
  opened: string;
  level: string;
  budget: string;
  evidence: string[];
  postmortem?: Postmortem;
  file: string;
  body: string;
};
export type Postmortem = { id: string; title: string; hypothesis: string; date: string; body: string; file: string };

export function postmortems(): Postmortem[] {
  return list("research/postmortems", /^PM-\d+.*\.md$/).map((f) => {
    const { meta, body } = frontMatter(read(`research/postmortems/${f}`));
    return { id: str(meta.id), title: str(meta.title), hypothesis: str(meta.hypothesis), date: str(meta.date), body: dropTitle(body), file: `research/postmortems/${f}` };
  });
}

export function hypotheses(): Hypothesis[] {
  const pms = postmortems();
  return list("research/hypotheses", /^H-\d+.*\.md$/).map((f) => {
    const { meta, body } = frontMatter(read(`research/hypotheses/${f}`));
    const id = str(meta.id);
    return {
      id,
      title: str(meta.title),
      status: str(meta.status),
      opened: str(meta.opened),
      level: str(meta.level),
      budget: str(meta.budget),
      evidence: strs(meta.evidence),
      postmortem: pms.find((p) => p.hypothesis === id),
      file: `research/hypotheses/${f}`,
      body: dropTitle(body),
    };
  });
}

export type Theory = { id: string; title: string; status: string; body: string; file: string };

export function theory(): Theory[] {
  return list("research/theory", /^T-\d+-(?!review).*\.md$/).map((f) => {
    const { meta, body } = frontMatter(read(`research/theory/${f}`));
    return { id: str(meta.id), title: str(meta.title), status: str(meta.status), body: dropTitle(body), file: `research/theory/${f}` };
  });
}

// ---------------------------------------------------------------------------------------------
// Experiments

export type Experiment = { id: string; dir: string; title: string; done: boolean; summary: string; body: string };

export function experiments(): Experiment[] {
  return list("experiments", /^E-\d+-/).flatMap((dir): Experiment[] => {
    const id = /^(E-\d+)/.exec(dir)?.[1] ?? dir;
    const result = `experiments/${dir}/result.md`;
    if (existsSync(path.join(REPO_ROOT, result))) {
      const text = read(result);
      const title = capitalize((/^# (.+)$/m.exec(text)?.[1] ?? id).replace(/^E-\d+:\s*/, ""));
      return [{ id, dir, title, done: true, summary: "", body: dropTitle(text) }];
    }
    const run = `experiments/${dir}/run.py`;
    if (!existsSync(path.join(REPO_ROOT, run))) return [];
    const doc = /^"""([\s\S]*?)"""/.exec(read(run))?.[1] ?? "";
    const first = doc.split("\n\n")[0]?.replace(/\s+/g, " ").trim() ?? "";
    const title = capitalize(first.replace(/^E-\d+:\s*/, "").replace(/\s*\(PR-\d+\)\.?$/, "").split(/\. /)[0] ?? "");
    return [{ id, dir, title, done: false, summary: first.replace(/^E-\d+:\s*/, ""), body: "" }];
  });
}

// ---------------------------------------------------------------------------------------------
// The research log

export type LogEntry = { date: string; title: string; body: string; slug: string; file: string };

export function log(): LogEntry[] {
  const out: LogEntry[] = [];
  for (const f of list("research/log", /^\d{4}-\d{2}-\d{2}\.md$/)) {
    const date = f.replace(/\.md$/, "");
    const sections = read(`research/log/${f}`).split(/\n(?=## )/).slice(1);
    sections.forEach((s, i) => {
      const title = /^## (.+)$/m.exec(s)?.[1] ?? "";
      out.push({ date, title, body: s.replace(/^## .*\n+/, "").trim(), slug: `${date}-${i + 1}`, file: `research/log/${f}` });
    });
  }
  return out.reverse();
}

// ---------------------------------------------------------------------------------------------
// Bibliography

export type Source = { key: string; title: string; authors: string; year: number; arxiv?: string; doi?: string; url: string; venue?: string; summary: string };

export function bibliography(): Source[] {
  const data = parseToml(read("research/bibliography.toml")) as { source?: Record<string, unknown>[] };
  return (data.source ?? []).map((s) => ({
    key: str(s.key),
    title: str(s.title),
    authors: str(s.authors),
    year: typeof s.year === "number" ? s.year : Number(s.year),
    arxiv: str(s.arxiv) || undefined,
    doi: str(s.doi) || undefined,
    url: str(s.url),
    venue: str(s.venue) || undefined,
    summary: str(s.summary),
  }));
}

// ---------------------------------------------------------------------------------------------
// Raw data for figures

export function readJson<T>(rel: string): T | undefined {
  const abs = path.join(REPO_ROOT, rel);
  return existsSync(abs) ? (JSON.parse(readFileSync(abs, "utf8")) as T) : undefined;
}

export function readCsv(rel: string): Record<string, string>[] {
  const abs = path.join(REPO_ROOT, rel);
  if (!existsSync(abs)) return [];
  const [head, ...lines] = readFileSync(abs, "utf8").trim().split("\n");
  const cols = (head ?? "").split(",");
  return lines.map((l) => Object.fromEntries(l.split(",").map((v, i) => [cols[i] ?? `c${i}`, v])));
}

// ---------------------------------------------------------------------------------------------
// README: the project's own description, used on the front page

export function readmeIntro(): string[] {
  const body = dropTitle(read("README.md"));
  return body
    .split(/\n\s*\n/)
    .map((p) => p.replace(/\s*\n\s*/g, " ").trim())
    .filter((p) => p && !p.startsWith("- ") && !/licensed/i.test(p));
}

/** A level's purpose: its "Purpose." paragraph, or for unwritten levels the fixed intent. */
export function levelPurpose(level: Level): string {
  const purpose = /\*\*Purpose\.\*\*\s*([\s\S]*?)(?:\n\s*\n|$)/.exec(level.body)?.[1];
  const intent = /Fixed intent(?: from the brief)?:\s*([\s\S]*?)(?:\n\s*\n|$)/.exec(level.body)?.[1];
  const text = (purpose ?? intent ?? "").replace(/\s*\n\s*/g, " ").trim();
  const first = /^(.+?\.)(?:\s|$)/.exec(text)?.[1] ?? text;
  return first.charAt(0).toUpperCase() + first.slice(1);
}
