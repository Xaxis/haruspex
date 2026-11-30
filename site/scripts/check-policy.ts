// Checks the browser's port of the policy against PyTorch. Input: a JSON list of states with the
// logits PyTorch computed for them ({path, walls, objs, agent, cue, logits}), paths relative to
// the repository root. Every checkpoint is read with the site's own reader, so this also checks
// lib/torch.ts. Exits 1 if any logit differs by more than 1e-4.
//
//   .venv/bin/python site/scripts/reference-logits.py ref.json && node site/scripts/check-policy.ts ref.json

import { readFileSync } from "node:fs";
import path from "node:path";
import { type Layout, logits, observe, weightsFrom } from "../src/lib/policy.ts";
import { policyBytes, readCheckpoint } from "../src/lib/torch.ts";

type Ref = { path: string; walls: number[][]; objs: number[][]; agent: [number, number]; cue: 0 | 1; logits: number[] };
const refs = JSON.parse(readFileSync(process.argv[2] ?? "", "utf8")) as Ref[];
const root = path.resolve(import.meta.dirname, "..", "..");
const nets = new Map<string, ReturnType<typeof weightsFrom>>();
let worst = 0;
for (const r of refs) {
  let net = nets.get(r.path);
  if (!net) {
    const bytes = policyBytes(readCheckpoint(path.join(root, r.path)));
    net = weightsFrom(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength) as ArrayBuffer);
    nets.set(r.path, net);
  }
  const s: Layout = { walls: r.walls.map((row) => row.map(Boolean)), objs: r.objs, agent: r.agent, cue: r.cue };
  const z = logits(net, observe(s));
  worst = Math.max(worst, ...z.map((v, i) => Math.abs(v - (r.logits[i] ?? Number.NaN))));
}
console.log(`${refs.length} states, ${nets.size} organisms: largest logit difference ${worst.toExponential(2)}`);
process.exit(worst <= 1e-4 ? 0 : 1);
