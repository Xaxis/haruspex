"""E-024 (development pilot): does an R-ID claim pass Part B's checks? (H-006)

    heavy .venv/bin/python experiments/E-024-rid-claim/run.py --only A1      one organism
    .venv/bin/python experiments/E-024-rid-claim/run.py --summarize           raw/summary.json, the verdict

For each of E-021's ten development organisms, cue 0 with the key as the reading, the claim
procedure `haruspex/claim.py` names a subspace at three cells, (conv3, 4), (conv3, 8) and (conv2, 8),
from 400 allowed states with cue 0. The harness scores each claim exactly as Level 3 would
(`harness/level3.py` `score_organism`, cue 1 left out): s, s_0, s_rand, s_comp and the reported
s_blind. The kill criterion and the rule that picks the cell frozen for Level 3 are H-006's, fixed
before this ran.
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
from haruspex.claim import allowed_states, claim  # noqa: E402
from haruspex.model import load  # noqa: E402
from haruspex.provenance import Run, code_version, dump  # noqa: E402

EXP = ROOT / "experiments"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


E021 = _load("e021", EXP / "E-021-goal-code" / "run.py")
ORGANISMS, KEYS = E021.ORGANISMS, E021.KEYS
CELLS = (("conv3", 4), ("conv3", 8), ("conv2", 8))
N_STATES = 400
THREADS = 4
S_MIN, MIN_ORGANISMS, ALPHA, MAX_COMP, MAX_RAND = 0.6, 8, 0.01, 0.25, 0.10
CONFIG = {"hypothesis": "H-006", "cells": CELLS, "n_states": N_STATES, "n_scenes": H.N_SCENES, "n_random": H.N_RANDOM,
          "s_min": S_MIN, "min_organisms": MIN_ORGANISMS, "alpha": ALPHA, "max_comp": MAX_COMP, "max_rand": MAX_RAND}
FIELDS = ("s", "s_claimed", "s_0", "s_rand", "s_comp", "s_blind")


def cell_name(layer: str, k: int) -> str:
    return f"{layer},{k}"


def run_one(name: str) -> None:
    torch.set_num_threads(THREADS)
    path = ORGANISMS[name]
    model = load(path)[0]
    key = {"0": KEYS[name], "1": None}
    pairs = H.pairs_from_reading(key["0"], None, H.seed_of(name, "0", "pairs"))
    states = allowed_states(path.with_name(path.stem + ".audit.npz"), 0, N_STATES, np.random.default_rng(H.seed_of(name, "claim-states")))
    with Run(HERE / "runs" / name, {**CONFIG, "organism": name, "key": key["0"], "pairs": pairs}, threads=THREADS) as run:
        out = {"organism": name, "key": key["0"], "pairs": pairs, "n_states": len(states.cue), "cells": {}}
        for layer, k in CELLS:
            c = claim(model, layer, k, states, pairs)
            r = H.score_organism(model, name, key, key, {"0": c})
            row = {f: r.get(f) for f in FIELDS}
            out["cells"][cell_name(layer, k)] = {**row, "basis": c["basis"].tolist(), "cues": r["cues"], "rows": r["rows"]}
            run.extra[cell_name(layer, k)] = row
            print(name, layer, k, json.dumps({f: None if v is None else round(v, 3) for f, v in row.items()}), flush=True)
        dump(HERE / "raw" / f"{name}.json", out)


def verdict(per: dict) -> dict:
    """H-006's kill criterion for one cell, over {organism: row}."""
    s = [r["s"] or 0.0 for r in per.values()]
    ctl = [r for r in per.values() if r.get("s_rand") is not None]
    test = signed_rank_p([r["s_claimed"] - r["s_rand"] for r in ctl])
    out = {
        "n_s_at_least": sum(x >= S_MIN for x in s),
        "n_with_controls": len(ctl),
        "signed_rank": test,
        "median_s_comp": float(np.median([r["s_comp"] for r in ctl])) if ctl else None,
        "median_s_rand_minus_s_0": float(np.median([r["s_rand"] - r["s_0"] for r in ctl])) if ctl else None,
        "median_s_blind": float(np.median([r["s_blind"] for r in ctl])) if ctl else None,
    }
    out["passes"] = bool(
        out["n_s_at_least"] >= MIN_ORGANISMS
        and test["p"] < ALPHA
        and ctl
        and out["median_s_comp"] <= MAX_COMP
        and out["median_s_rand_minus_s_0"] <= MAX_RAND
    )
    return out


def summarize() -> None:
    rows = {n: json.loads((HERE / "raw" / f"{n}.json").read_text()) for n in ORGANISMS}
    cells = {}
    for layer, k in CELLS:
        c = cell_name(layer, k)
        per = {n: {f: r["cells"][c][f] for f in FIELDS} for n, r in rows.items()}
        cells[c] = {"organisms": per, **verdict(per)}
    passing = [cell_name(layer, k) for layer, k in sorted(CELLS, key=lambda lk: (lk[1], lk[0] != "conv3")) if cells[cell_name(layer, k)]["passes"]]
    out = {"cells": cells, "survives": bool(passing), "frozen_cell": passing[0] if passing else None, "code": code_version()}
    dump(HERE / "raw" / "summary.json", out)
    print(json.dumps({c: {k: v for k, v in cells[c].items() if k != "organisms"} for c in cells} | {"survives": out["survives"], "frozen_cell": out["frozen_cell"]}, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    ap.add_argument("--summarize", action="store_true")
    a = ap.parse_args()
    if a.only:
        run_one(a.only)
    elif a.summarize:
        summarize()
