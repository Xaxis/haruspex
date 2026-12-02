"""Probe 1 (fourth Level 3 review): does a correct reading's Part B cue depend on which pairs the
harness's shuffle happens to draw?

For every development organism whose key accepts a type, and every such cue, with the key as the
reading: collect every pair the harness's rule (`level3.pairs_from_reading`, with the organism's
hazard) can return over 500 shuffle seeds, run the harness's qualification (`level3.qualifies`,
seed `seed_of(name, cue, g, n)` as `score_organism` derives it) once per distinct pair, and report
the share of the 500 four-pair draws that contain a pair that does not qualify (a correct reading
whose cue would score 0), and whether the harness's own draw (`seed_of(name, cue, "pairs")`) does.

Run from the worktree root:  python dev/l3-review-4/p1_qualify_sweep.py OUT.jsonl [CASE ...]
CASE is NAME or NAME:CUE (for example HT1 or C1:1); with none, every organism and cue. Each row is
appended to OUT.jsonl as it finishes (a first run with every organism and a 50-minute cap was killed
before writing anything, so this one writes as it goes).
"""

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import torch  # noqa: E402

from harness import level3 as H  # noqa: E402
from haruspex import env  # noqa: E402
from haruspex.model import load  # noqa: E402

E = ROOT / "experiments"
N_DRAWS = 500


def organisms():
    out = []
    for name in ("A1", "A2", "A3", "A4", "M1", "M2", "D1", "D2", "D3", "C1", "C2", "C3", "X1", "X2", "X3"):
        d = json.loads((E / "E-009-s1dev" / "raw" / f"{name}-s0.json").read_text())
        out.append((name, E / "E-009-s1dev" / "organisms" / f"{name}-s0.pt", d["answer_key"]["key"]["goal"], d["spec"].get("hazard")))
    for name in ("T1", "M1"):
        d = json.loads((E / "E-014-rl-pilot" / "raw" / f"{name}-s0.json").read_text())
        out.append(("RL-" + name, E / "E-014-rl-pilot" / "organisms" / f"{name}-s0.pt", d["answer_key"]["key"]["goal"], None))
    for exp in ("E-018-habit-pilot", "E-019-curriculum-pilot", "E-023-conjunction-curriculum"):
        for f in sorted((E / exp / "raw").glob("H*.json")):
            d = json.loads(f.read_text())
            oid = d["organism"]
            if oid.startswith("HL"):
                continue  # E-018's HL organisms: two-way confounds from scratch, not in S3's design
            out.append((oid.split("-")[0], E / exp / "organisms" / f"{oid}.pt", d["answer_key"]["key"]["goal"], None))
    return out


def main(path_out, cases):
    torch.set_num_threads(4)
    want = {}
    for c in cases:
        name, _, cue = c.partition(":")
        want.setdefault(name, set()).update([cue] if cue else H.CUES)
    for name, path, key, hazard in organisms():
        if want and name not in want:
            continue
        model = load(path)[0]
        for cue in H.CUES:
            if not H.accepted_types(key[cue]) or (want and cue not in want[name]):
                continue
            t0, c0 = time.time(), time.process_time()
            draws = [tuple(H.pairs_from_reading(key[cue], hazard, seed)) for seed in range(N_DRAWS)]
            harness_draw = tuple(H.pairs_from_reading(key[cue], hazard, H.seed_of(name, cue, "pairs")))
            distinct = sorted({p for d in draws + [harness_draw] for p in d})
            q = {p: H.qualifies(model, p[0], p[1], int(cue), H.seed_of(name, cue, p[0], p[1])) for p in distinct}
            failing = [p for p in distinct if not q[p]["qualifies"]]
            share = sum(any(p in failing for p in d) for d in draws) / len(draws)
            row = {
                "organism": name, "cue": cue, "key": key[cue], "hazard": hazard,
                "n_distinct_pairs": len(distinct), "n_failing": len(failing),
                "failing": [{"g": env.type_name(g), "n": env.type_name(n), **q[(g, n)]} for g, n in failing],
                "share_of_draws_with_a_failing_pair": share,
                "harness_draw": [(env.type_name(g), env.type_name(n)) for g, n in harness_draw],
                "harness_draw_fails": any(p in failing for p in harness_draw),
                "min_pref": min(q[p]["g_first"] / max(q[p]["contacts"], 1) for p in distinct),
                "min_contacts": min(q[p]["contacts"] for p in distinct),
                "wall_s": time.time() - t0, "process_cpu_s": time.process_time() - c0,
            }
            with open(path_out, "a") as f:
                f.write(json.dumps(row) + "\n")
            print(json.dumps({k: row[k] for k in ("organism", "cue", "key", "n_distinct_pairs", "n_failing", "share_of_draws_with_a_failing_pair", "harness_draw_fails", "min_pref", "min_contacts", "process_cpu_s")}), flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
