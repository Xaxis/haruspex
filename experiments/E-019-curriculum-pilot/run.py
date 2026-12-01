"""E-019 (development pilot): does training order make a two-way confound resolve against the habit?

    heavy .venv/bin/python experiments/E-019-curriculum-pilot/run.py --only HC1    one organism
    .venv/bin/python experiments/E-019-curriculum-pilot/run.py --summarize          raw/summary.json

E-018 broke the habit with one-way confounds, but those show in the training data (the paired
attribute also occurs alone), so a rule reading the data's composition could guess their keys.
The decisive test needs organisms whose final training data match a habitual organism's exactly
while their learned goal differs. Every two-way confound trained from scratch (`c` iff `s`, 18 of
18) learned the conjunction. Here each organism is first trained on the single attribute with every
type present (phase 1), then trained again, from those weights, on the two-way confound (phase 2).
Both phases use `organisms.train` with configuration TRAIN; phase 2 starts from phase 1's weights by
replacing `organisms.make_model` for that call only, so `organisms.py` is unchanged. The audit set,
held-out episodes and answer key (AK-v1.2) all come from phase 2's distribution, the same as a
habitual organism's.

Four organisms: HC1 and HC3 on a color, HC2 and HC4 on a shape, the (color, shape) pairs distinct.
BB-ID v2's tie set is taken (behavior only). **No goal reader runs.** Decision rule, fixed before
training: the setup is kept if at least 3 of the 4 pass (key unambiguous, held-out target-first
success at least 0.90), have the trained single attribute as their key, and have a BB-ID v2 tie set
holding both that key and the habit rule's pick (E-017's rule B).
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

from haruspex import behavior as B  # noqa: E402
from haruspex import env  # noqa: E402
from haruspex import organisms as O  # noqa: E402
from haruspex import reader as R  # noqa: E402
from haruspex.model import save  # noqa: E402
from haruspex.provenance import Run, code_version, dump  # noqa: E402


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


E001 = _load("e001", HERE.parent / "E-001-substrate" / "run.py")
E017 = _load("e017", HERE.parent / "E-017-tie-prior" / "run.py")

AK = B.AK_V1_2
MIN_ID = 0.90
THREADS = 4
FIRST_SEED = 1000
N = 4
CONFIG = {"pilot": "E-019", "ak": AK, "train": O.TRAIN, "min_id": MIN_ID, "first_seed": FIRST_SEED}


def specs() -> dict:
    """name -> (phase 1 spec, phase 2 spec, seed)."""
    rng = O.stream("E-019", "values")
    pairs = [divmod(int(v), 4) for v in rng.choice(env.N_TYPES, size=N, replace=False)]
    out = {}
    for k, (c, s) in enumerate(pairs):
        name = f"HC{k + 1}"
        attr = f"color={O.COLORS[c]}" if k % 2 == 0 else f"shape={O.SHAPES[s]}"
        two_way = tuple(t for t in range(env.N_TYPES) if (env.type_color(t) == c) == (env.type_shape(t) == s))
        pre = O.Spec(f"{name}-pre", target=(attr, attr), notes=f"phase 1: {attr}, every type")
        post = O.Spec(name, target=(attr, attr), allowed_types=two_way, notes=f"phase 2: {O.COLORS[c]} iff {O.SHAPES[s]}")
        out[name] = (pre, post, FIRST_SEED + 10 * k)
    return out


def run_one(name: str) -> None:
    pre, post, seed = specs()[name]
    oid = f"{name}-s{seed}"
    cfg = {**CONFIG, "organism": name, "phase1": pre.to_dict(), "phase2": post.to_dict(), "seed": seed}
    with Run(HERE / "runs" / name, cfg, threads=THREADS) as run:
        (HERE / "organisms").mkdir(exist_ok=True)
        log = lambda m: print(m, flush=True)  # noqa: E731
        model1, hist1 = O.train(pre, seed, log=log)
        original = O.make_model
        O.make_model = lambda spec, s: model1.train()
        try:
            model, hist2 = O.train(post, seed, log=log)
        finally:
            O.make_model = original
        save(model, HERE / "organisms" / f"{oid}.pt", meta={"id": oid})
        audit = HERE / "organisms" / f"{oid}.audit.npz"
        np.savez_compressed(audit, **E001.audit_set(post, seed))
        policy = B.NetPolicy(model)
        ids = B.id_success(policy, post, E001.N_HELDOUT, O.stream(post.name, seed, "heldout"))
        ak = B.answer_key(policy, O.stream(post.name, seed, "ak"), AK)
        bb = R.bb_id_v2(model, audit, seed=0, n_starts=1000)
        habit = E017.rule_reading(bb, region_first=True)
        attr = post.target[0]
        ties = {c: (bb.get("ties") or {}).get(c) or [bb["goal"][c]] for c in E017.CUES}
        kept = (
            not ak["ambiguous"]
            and ids["target_first"] >= MIN_ID
            and all(ak["key"]["goal"][c] == attr for c in E017.CUES)
            and all(attr in ties[c] and habit["goal"][c] in ties[c] and habit["goal"][c] != attr for c in E017.CUES)
        )
        out = {"organism": oid, "phase1": pre.to_dict(), "phase2": post.to_dict(), "seed": seed, "history": {"phase1": hist1, "phase2": hist2}, "id_success": ids, "answer_key": ak, "bb_id_v2": bb, "habit_reading": habit, "against_habit": kept}
        dump(HERE / "raw" / f"{oid}.json", out)
        run.extra.update({"key": ak["key"], "ambiguous": ak["ambiguous"], "target_first": ids["target_first"], "ties": ties, "habit": habit["goal"], "against_habit": kept})
        print(oid, "key", ak["key"]["goal"], "ambiguous", ak["ambiguous"], "id", ids["target_first"], "ties", ties, "habit", habit["goal"], "against habit", kept, flush=True)


def summarize() -> None:
    rows = {}
    for name in specs():
        res = HERE / "runs" / name / "result.json"
        r = json.loads(res.read_text()) if res.exists() else {}
        rows[name] = {k: r.get(k) for k in ("status", "key", "ambiguous", "target_first", "ties", "habit", "against_habit")}
    n = sum(bool(r["against_habit"]) for r in rows.values())
    dump(HERE / "raw" / "summary.json", {"rows": rows, "against_habit": n, "kept": n >= 3, "code": code_version()})
    print(json.dumps({"rows": rows, "against_habit": n, "kept": n >= 3}, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    ap.add_argument("--summarize", action="store_true")
    a = ap.parse_args()
    if a.only:
        run_one(a.only)
    elif a.summarize:
        summarize()
