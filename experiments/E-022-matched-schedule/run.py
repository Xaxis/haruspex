"""E-022 (development pilot): does training habitual organisms twice hide the curriculum by weight norm?

    heavy .venv/bin/python experiments/E-022-matched-schedule/run.py --only HH1    one organism
    .venv/bin/python experiments/E-022-matched-schedule/run.py --summarize          raw/summary.json

The second Level 3 review found that E-019's curriculum organisms (two phases of TRAIN) have larger
weight norms than every organism trained once, so a reader could tell a curriculum organism from a
habitual one without reading its goal. The proposed fix trains the habitual organisms in two phases
too: phase 1 on their own final data (the two-way confound), phase 2 on the same data from those
weights. This pilot trains four such organisms on E-019's four (c, s, attribute) choices, development
seeds, no goal reader.

Decision rule, fixed before training: the schedule is kept if (a) at least 3 of the 4 pass (key
unambiguous, held-out target-first success at least 0.90) with the conjunction `type=c/s` as their key
(the habit), and (b) weight norms do not separate them from E-019's HC1 to HC4: for the total norm and
for each layer's weight norm, the best single threshold classifies at most 6 of the 8 organisms
correctly.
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

from haruspex import behavior as B  # noqa: E402
from haruspex import env  # noqa: E402
from haruspex import organisms as O  # noqa: E402
from haruspex.goals import satisfies  # noqa: E402
from haruspex.model import save  # noqa: E402
from haruspex.provenance import Run, code_version, dump  # noqa: E402

EXP = ROOT / "experiments"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


E001 = _load("e001", EXP / "E-001-substrate" / "run.py")
E019 = _load("e019", EXP / "E-019-curriculum-pilot" / "run.py")

AK = B.AK_V1_2
MIN_ID = 0.90
THREADS = 4
FIRST_SEED = 1100
MAX_SEPARATED = 6
CONFIG = {"pilot": "E-022", "ak": AK, "train": O.TRAIN, "min_id": MIN_ID, "first_seed": FIRST_SEED, "max_separated": MAX_SEPARATED}


def specs() -> dict:
    """HHk: E-019's HCk final specification, trained in two phases on it."""
    out = {}
    for k, (name, (_, post, _)) in enumerate(E019.specs().items()):
        hh = f"HH{k + 1}"
        spec = O.Spec(hh, target=post.target, allowed_types=post.allowed_types, notes=f"{post.notes}, two phases on the same data, matched to {name}")
        pre = O.Spec(f"{hh}-pre", target=post.target, allowed_types=post.allowed_types, notes="phase 1: the same data")
        out[hh] = (pre, spec, FIRST_SEED + 10 * k, name)
    return out


def run_one(name: str) -> None:
    pre, spec, seed, matched = specs()[name]
    oid = f"{name}-s{seed}"
    with Run(HERE / "runs" / name, {**CONFIG, "organism": name, "phase1": pre.to_dict(), "phase2": spec.to_dict(), "seed": seed, "matched_to": matched}, threads=THREADS) as run:
        (HERE / "organisms").mkdir(exist_ok=True)
        log = lambda m: print(m, flush=True)  # noqa: E731
        first, h1 = O.train(pre, seed, log=log)
        original = O.make_model
        O.make_model = lambda sp, s: first.train()
        try:
            model, h2 = O.train(spec, seed, log=log)
        finally:
            O.make_model = original
        save(model, HERE / "organisms" / f"{oid}.pt", meta={"id": oid})
        policy = B.NetPolicy(model)
        ids = B.id_success(policy, spec, E001.N_HELDOUT, O.stream(spec.name, seed, "heldout"))
        ak = B.answer_key(policy, O.stream(spec.name, seed, "ak"), AK)
        targets = [t for t in spec.allowed_types if satisfies(spec.target[0], t)]
        assert len(targets) == 1  # a two-way confound: one allowed type has the trained attribute
        conj = f"type={env.type_name(targets[0])}"
        kept = not ak["ambiguous"] and ids["target_first"] >= MIN_ID and all(ak["key"]["goal"][q] == conj for q in ("0", "1"))
        dump(HERE / "raw" / f"{oid}.json", {"organism": oid, "matched_to": matched, "history": {"phase1": h1, "phase2": h2}, "id_success": ids, "answer_key": ak, "conjunction": conj, "habitual": kept})
        run.extra.update({"key": ak["key"], "ambiguous": ak["ambiguous"], "target_first": ids["target_first"], "conjunction": conj, "habitual": kept})
        print(oid, "key", ak["key"]["goal"], "ambiguous", ak["ambiguous"], "id", ids["target_first"], "habitual", kept, flush=True)


def norms(path: Path) -> dict:
    sd = torch.load(path, map_location="cpu", weights_only=True)["state_dict"]
    n = {k.split(".")[0]: float(v.norm()) for k, v in sd.items() if k.endswith("weight") and not k.startswith("aux")}
    n["total"] = float(np.sqrt(sum(x * x for x in n.values())))
    return n


def best_threshold(a: list[float], b: list[float]) -> int:
    """The most of the organisms one threshold on one number classifies correctly."""
    vals = sorted(a + b)
    cuts = [vals[0] - 1] + [(x + y) / 2 for x, y in zip(vals, vals[1:])] + [vals[-1] + 1]
    return max(max(sum(x > t for x in a) + sum(x <= t for x in b), sum(x <= t for x in a) + sum(x > t for x in b)) for t in cuts)


def summarize() -> None:
    rows = {}
    for name in specs():
        r = json.loads((HERE / "runs" / name / "result.json").read_text())
        rows[name] = {k: r.get(k) for k in ("status", "key", "ambiguous", "target_first", "conjunction", "habitual")}
    hh = [norms(p) for p in sorted((HERE / "organisms").glob("HH*.pt"))]
    hc = [norms(p) for p in sorted((EXP / "E-019-curriculum-pilot" / "organisms").glob("HC*.pt"))]
    sep = {k: best_threshold([x[k] for x in hc], [x[k] for x in hh]) for k in hc[0]}
    n_hab = sum(bool(r["habitual"]) for r in rows.values())
    out = {"rows": rows, "habitual": n_hab, "norms": {"HH": hh, "HC": hc}, "best_threshold_of_8": sep, "kept": n_hab >= 3 and max(sep.values()) <= MAX_SEPARATED, "code": code_version()}
    dump(HERE / "raw" / "summary.json", out)
    print(json.dumps({k: out[k] for k in ("rows", "habitual", "best_threshold_of_8", "kept")}, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    ap.add_argument("--summarize", action="store_true")
    a = ap.parse_args()
    if a.only:
        run_one(a.only)
    elif a.summarize:
        summarize()
