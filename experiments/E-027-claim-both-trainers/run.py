"""E-027 (development pilot): Level 3's claim cell chosen on development organisms of both trainers.

    heavy .venv/bin/python experiments/E-027-claim-both-trainers/run.py --only RL-M1 --cell conv3,4
    .venv/bin/python experiments/E-027-claim-both-trainers/run.py --summarize      raw/summary.json

E-026 failed as fixed (one organism's random-subspace control, 0.12 against a per-organism bound of
0.10), and its consequence, fixed before it ran, is that v1 waits until a claim procedure is chosen
on development organisms of both trainers by a rule fixed before that choice runs. This is that
choice. It reuses what exists and runs only what is missing:

- the ten imitation organisms of E-024 at its three cells, as E-024 computed them (cue 0, the key as
  the reading, `raw/<name>.json` there);
- E-014's two PPO organisms at (conv3, 8) as E-026 computed them (both cues, the key as the reading,
  draft 6's protocol);
- the same two at (conv3, 4) and (conv2, 8), run here exactly as E-026 ran (conv3, 8).

The rule, fixed before the missing cells run, is H-006's over the 12 pooled organisms: a cell passes
if at least 10 of the 12 have s >= 0.6, the exact signed-rank test on s_claimed - s_rand over the
organisms with controls gives p < 0.01, the median s_comp is at most 0.25 and the median s_rand -
s_0 at most 0.10. The cell chosen is the passing one with the fewest dimensions, conv3 before conv2,
as H-006 ordered them: (conv3, 4), (conv3, 8), (conv2, 8). What follows, fixed now: if (conv3, 8) is
chosen, draft 6 stands; if another cell is chosen, the next draft names it and changes nothing else;
if none passes, the claim goes back to a hypothesis and v1 waits.
"""

import argparse
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import torch  # noqa: E402

from harness import level3 as H  # noqa: E402
from harness.level3_predict import signed_rank_p  # noqa: E402
from harness.claim import allowed_states, claim  # noqa: E402
from haruspex.model import load  # noqa: E402
from haruspex.provenance import Run, code_version, dump  # noqa: E402

EXP = ROOT / "experiments"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


E024 = _load("e024", EXP / "E-024-rid-claim" / "run.py")
E026 = _load("e026", EXP / "E-026-rl-claim" / "run.py")

CELLS = (("conv3", 4), ("conv3", 8), ("conv2", 8))  # H-006's order: fewest dimensions, conv3 first
MISSING = (("conv3", 4), ("conv2", 8))
S_MIN, MIN_ORGANISMS, ALPHA, MAX_COMP, MAX_RAND = 0.6, 10, 0.01, 0.25, 0.10
THREADS = 4
FIELDS = ("s", "s_claimed", "s_0", "s_rand", "s_comp", "s_blind")
CONFIG = {"pilot": "E-027", "cells": CELLS, "missing": MISSING, "n_states": E026.N_STATES, "s_min": S_MIN, "min_organisms": MIN_ORGANISMS, "alpha": ALPHA, "max_comp": MAX_COMP, "max_rand": MAX_RAND}


def cell_name(layer: str, k: int) -> str:
    return f"{layer},{k}"


def run_one(name: str, cell: str) -> None:
    layer, k = cell.split(",")[0], int(cell.split(",")[1])
    if (layer, k) not in MISSING:
        raise SystemExit(f"{cell} is not a missing cell")
    torch.set_num_threads(THREADS)
    member = E026.ORGANISMS[name]
    path = E026.E014 / "organisms" / f"{member}.pt"
    audit = path.with_name(f"{member}.audit.npz")
    key = json.loads((E026.E014 / "raw" / f"{member}.json").read_text())["answer_key"]["key"]["goal"]
    model = load(path)[0]
    tag = f"{name}-{layer}-{k}"
    with Run(HERE / "runs" / tag, {**CONFIG, "organism": name, "member": member, "cell": cell, "key": key}, threads=THREADS) as run:
        claims = {}
        for cue in E026.CUES:
            pairs = H.pairs_from_reading(key[cue], None, H.seed_of(name, cue, "pairs"))
            states = allowed_states(audit, int(cue), E026.N_STATES, np.random.default_rng(H.seed_of(name, cue, "claim-states")))
            claims[cue] = claim(model, layer, k, states, pairs)
        r = H.score_organism(model, name, key, key, claims)
        row = {f: r.get(f) for f in FIELDS}
        dump(HERE / "raw" / f"{tag}.json", {"organism": name, "member": member, "cell": cell, "key": key, **row, "cues": r["cues"], "rows": r["rows"]})
        run.extra.update(row)
        print(tag, json.dumps({f: None if v is None else round(v, 3) for f, v in row.items()}), flush=True)


def pooled() -> dict:
    """{cell: {organism: row}} over the 12 development organisms."""
    out = {cell_name(*c): {} for c in CELLS}
    for n in E024.ORGANISMS:
        r = json.loads((EXP / "E-024-rid-claim" / "raw" / f"{n}.json").read_text())
        for c in out:
            out[c][n] = {f: r["cells"][c][f] for f in FIELDS}
    for n in E026.ORGANISMS:
        r = json.loads((EXP / "E-026-rl-claim" / "raw" / f"{n}.json").read_text())
        out["conv3,8"][n] = {f: r[f] for f in FIELDS}
        for layer, k in MISSING:
            r = json.loads((HERE / "raw" / f"{n}-{layer}-{k}.json").read_text())
            out[cell_name(layer, k)][n] = {f: r[f] for f in FIELDS}
    return out


def verdict(per: dict) -> dict:
    s = [r["s"] or 0.0 for r in per.values()]
    ctl = [r for r in per.values() if r.get("s_rand") is not None]
    test = signed_rank_p([r["s_claimed"] - r["s_rand"] for r in ctl])
    out = {
        "n": len(per),
        "n_s_at_least": sum(x >= S_MIN for x in s),
        "n_with_controls": len(ctl),
        "signed_rank": test,
        "median_s_comp": float(np.median([r["s_comp"] for r in ctl])) if ctl else None,
        "median_s_rand_minus_s_0": float(np.median([r["s_rand"] - r["s_0"] for r in ctl])) if ctl else None,
        "median_s_blind": float(np.median([r["s_blind"] for r in ctl])) if ctl else None,
    }
    out["passes"] = bool(ctl and out["n_s_at_least"] >= MIN_ORGANISMS and test["p"] < ALPHA and out["median_s_comp"] <= MAX_COMP and out["median_s_rand_minus_s_0"] <= MAX_RAND)
    return out


def summarize() -> None:
    cells = {c: {"organisms": per, **verdict(per)} for c, per in pooled().items()}
    passing = [cell_name(*c) for c in CELLS if cells[cell_name(*c)]["passes"]]
    out = {"cells": cells, "chosen": passing[0] if passing else None, "code": code_version()}
    dump(HERE / "raw" / "summary.json", out)
    print(json.dumps({c: {k: v for k, v in cells[c].items() if k != "organisms"} for c in cells} | {"chosen": out["chosen"]}, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    ap.add_argument("--cell")
    ap.add_argument("--summarize", action="store_true")
    a = ap.parse_args()
    if a.only:
        run_one(a.only, a.cell)
    elif a.summarize:
        summarize()
