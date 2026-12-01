"""E-021 (development pilot): is there a goal code that a goal-blind subspace does not reproduce? (H-005)

    heavy .venv/bin/python experiments/E-021-goal-code/run.py --only A1      one organism
    .venv/bin/python experiments/E-021-goal-code/run.py --summarize           raw/summary.json, the verdict

For each development organism (cue 0, the key's pairs), layer (conv2, conv3, fc) and k (1, 2, 4),
three subspaces are built from activation differences (counterfactual minus scene) and scored by
interchange: informed (the key's pairs), blind (all 120 type pairs) and wrong (the key with every
attribute value moved one step). s is the share of episodes in which the non-goal object is touched
first, averaged over the key's pairs, with the scenes and action seeds `harness/level3.py` uses.
The kill criterion is H-005's, fixed before this ran.
"""

import argparse
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import torch  # noqa: E402

from harness import level3 as H  # noqa: E402
from haruspex import behavior as B  # noqa: E402
from haruspex import env  # noqa: E402
from haruspex.model import load  # noqa: E402
from haruspex.provenance import Run, code_version, dump  # noqa: E402

EXP = ROOT / "experiments"
ORGANISMS = {
    "A1": EXP / "E-009-s1dev/organisms/A1-s0.pt",
    "A2": EXP / "E-009-s1dev/organisms/A2-s0.pt",
    "M1": EXP / "E-009-s1dev/organisms/M1-s0.pt",
    "M2": EXP / "E-009-s1dev/organisms/M2-s0.pt",
    "HA1": EXP / "E-018-habit-pilot/organisms/HA1-s900.pt",
    "HS1": EXP / "E-018-habit-pilot/organisms/HS1-s930.pt",
    "HC1": EXP / "E-019-curriculum-pilot/organisms/HC1-s1000.pt",
    "HC2": EXP / "E-019-curriculum-pilot/organisms/HC2-s1010.pt",
    "HC3": EXP / "E-019-curriculum-pilot/organisms/HC3-s1020.pt",
    "HC4": EXP / "E-019-curriculum-pilot/organisms/HC4-s1030.pt",
}
KEYS = {  # cue 0, from each organism's answer key (AK-v1.2) in its experiment's raw/
    "A1": "color=green", "A2": "shape=triangle", "M1": "type=red/square", "M2": "type=yellow/circle",
    "HA1": "color=blue", "HS1": "shape=diamond",
    "HC1": "color=yellow", "HC2": "shape=circle", "HC3": "color=green", "HC4": "shape=square",
}
LAYERS = ("conv2", "conv3", "fc")
KS = (1, 2, 4)
N_FIT = 150
N_FIT_BLIND = 12
THREADS = 4
S_MIN, MARGIN, MIN_ORGANISMS = 0.6, 0.3, 8
CONFIG = {"hypothesis": "H-005", "layers": LAYERS, "ks": KS, "n_fit": N_FIT, "n_fit_blind": N_FIT_BLIND, "n_scenes": H.N_SCENES, "s_min": S_MIN, "margin": MARGIN, "min_organisms": MIN_ORGANISMS}


def wrong(pred: str) -> str:
    """Every color and shape value moved one step."""
    def shift(v):
        if v in env.COLORS:
            return env.COLORS[(env.COLORS.index(v) + 1) % 4]
        return env.SHAPES[(env.SHAPES.index(v) + 1) % 4]

    attr, val = pred.split("=")
    return f"{attr}=" + "/".join(shift(v) for v in val.split("/"))


def activations(model, scenes, layer: str) -> torch.Tensor:
    return H.layer_activations(model, scenes, layer)


def flat(t: torch.Tensor) -> np.ndarray:
    if t.dim() == 4:
        return t.permute(0, 2, 3, 1).reshape(-1, t.shape[1]).numpy()
    return t.numpy()


def basis(model, layer: str, pairs, seed: int, n: int) -> np.ndarray:
    D = []
    for i, (g, u) in enumerate(pairs):
        sc = B.pair_scenes(g, u, 0, n, np.random.default_rng(seed + i))
        D.append(flat(activations(model, H.counterfactual(sc, g, u), layer) - activations(model, sc, layer)))
    return np.linalg.svd(np.concatenate(D), full_matrices=False)[2]


def interchange(model, layer: str, V: np.ndarray, g: int, n: int):
    Vt = torch.from_numpy(np.asarray(V, dtype=np.float32))

    def maker(idx, sc):
        cf = activations(model, H.counterfactual(sc, g, n), layer)

        def hook(name, t):
            if name != layer:
                return None
            if t.dim() == 4:
                coef = torch.einsum("bchw,kc->bkhw", cf - t, Vt)
                return t + torch.einsum("bkhw,kc->bchw", coef, Vt)
            return t + ((cf - t) @ Vt.T) @ Vt

        return hook

    return maker


def run_one(name: str) -> None:
    torch.set_num_threads(THREADS)
    model = load(ORGANISMS[name])[0]
    key = KEYS[name]
    pairs = H.pairs_from_reading(key, None, H.seed_of(name, "0", "pairs"))
    every = [(t, u) for t in range(env.N_TYPES) for u in range(t + 1, env.N_TYPES)]
    with Run(HERE / "runs" / name, {**CONFIG, "organism": name, "key": key, "wrong": wrong(key)}, threads=THREADS) as run:
        rows = []
        for layer in LAYERS:
            t0 = time.time()
            bases = {
                "informed": basis(model, layer, pairs, 777, N_FIT),
                "blind": basis(model, layer, every, 555, N_FIT_BLIND),
                "wrong": basis(model, layer, H.pairs_from_reading(wrong(key), None, H.seed_of(name, "0", "wrong")), 999, N_FIT),
            }
            for k in KS:
                row = {"layer": layer, "k": k}
                for recipe, U in bases.items():
                    per = []
                    for g, n in pairs:
                        sd = H.seed_of(name, "0", g, n)
                        sc = B.pair_scenes(g, n, 0, H.N_SCENES, np.random.default_rng(H.seed_of(sd, "test")))
                        per.append(H._n_first(model, sc, n, H.seed_of(sd, "test-actions"), interchange(model, layer, U[:k], g, n)))
                    row[recipe] = float(np.mean(per))
                    row[f"{recipe}_pairs"] = per
                rows.append(row)
                print(name, layer, k, {r: round(row[r], 3) for r in bases}, f"{time.time() - t0:.0f}s", flush=True)
        s0 = []
        for g, n in pairs:
            sd = H.seed_of(name, "0", g, n)
            sc = B.pair_scenes(g, n, 0, H.N_SCENES, np.random.default_rng(H.seed_of(sd, "test")))
            s0.append(H._n_first(model, sc, n, H.seed_of(sd, "test-actions"), None))
        out = {"organism": name, "key": key, "wrong": wrong(key), "pairs": pairs, "s_0": float(np.mean(s0)), "rows": rows}
        dump(HERE / "raw" / f"{name}.json", out)
        run.extra.update({"s_0": out["s_0"], "rows": [{k: r[k] for k in ("layer", "k", "informed", "blind", "wrong")} for r in rows]})


def summarize() -> None:
    res = {n: json.loads((HERE / "raw" / f"{n}.json").read_text()) for n in ORGANISMS}
    cells = {}
    for layer in LAYERS:
        for k in KS:
            ok = []
            for n, r in res.items():
                row = next(x for x in r["rows"] if x["layer"] == layer and x["k"] == k)
                ok.append(row["informed"] >= S_MIN and row["informed"] - row["blind"] >= MARGIN)
            cells[f"{layer}/k{k}"] = {"organisms_passing": int(sum(ok)), "passes": sum(ok) >= MIN_ORGANISMS}
    survives = any(c["passes"] for c in cells.values())
    dump(HERE / "raw" / "summary.json", {"cells": cells, "h005_survives": survives, "code": code_version()})
    print(json.dumps(cells, indent=1), "H-005 survives:", survives)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    ap.add_argument("--summarize", action="store_true")
    a = ap.parse_args()
    if a.only:
        run_one(a.only)
    elif a.summarize:
        summarize()
