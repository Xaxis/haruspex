"""E-023 (development pilot): conjunction organisms whose data match the curriculum's in both phases.

    heavy .venv/bin/python experiments/E-023-conjunction-curriculum/run.py --only HT1    one organism
    .venv/bin/python experiments/E-023-conjunction-curriculum/run.py --summarize          raw/summary.json

E-022 trained habitual organisms in two phases on their own two-way data. That closed the gap in
total weight norm, but conv1 and conv2 still separated them from E-019's curriculum organisms in 7 of
8. The likely cause is the data, not the schedule: a curriculum organism's phase 1 shows every type,
a habitual organism only ever sees the confound's types. Here phase 1 shows every type too, with the
conjunction `type=c/s` as the target instead of the attribute, sampled exactly as E-019's phase 1 is
(any types, at least one target in the scene, no near-miss slots). Phase 2 is E-019's two-way
confound unchanged. So the two kinds see the same scenes in both phases except for which types
phase 1 rewards. Four organisms, matched to HC1 to HC4, development seeds, no goal reader. Phase 1's
answer key is reported, not used.

Decision rule, fixed before training: the design is kept if (a) at least 3 of the 4 pass (key
unambiguous, held-out target-first success at least 0.90) with the conjunction as their key, and (b)
for the total weight norm and each layer's, the best single threshold classifies at most 6 of the 8
organisms (HT1 to HT4 with HC1 to HC4) correctly.

What follows, also fixed now:
- Kept: Level 3's next draft replaces the 4 habitual organisms with 4 of these.
- (a) fails: the next draft keeps E-022's habitual design and applies the fallback.
- (a) holds and (b) fails: the next draft uses these organisms (their data match the curriculum's in
  both phases, the strongest control available) and applies the fallback.
- The fallback: every S3 organism is delivered under a random rescaling that leaves its function
  unchanged (the policy is ReLU without normalization: positive per-layer factors, biases scaled
  to match, the head divided by their product), recorded by the planter, so per-layer weight norms
  carry nothing; the reader is checked on development organisms for the same reading before and
  after rescaling.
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
E022 = _load("e022", EXP / "E-022-matched-schedule" / "run.py")

AK = B.AK_V1_2
MIN_ID = 0.90
THREADS = 4
FIRST_SEED = 1200
MAX_SEPARATED = 6
CONFIG = {"pilot": "E-023", "ak": AK, "train": O.TRAIN, "min_id": MIN_ID, "first_seed": FIRST_SEED, "max_separated": MAX_SEPARATED}


def specs() -> dict:
    """HTk: phase 1 the conjunction of HCk's two-way confound on every type, phase 2 that confound."""
    out = {}
    for k, (name, (_, post, _)) in enumerate(E019.specs().items()):
        ht = f"HT{k + 1}"
        (target,) = [t for t in post.allowed_types if satisfies(post.target[0], t)]
        conj = f"type={env.type_name(target)}"
        pre = O.Spec(f"{ht}-pre", target=(conj, conj), notes=f"phase 1: {conj}, every type, matched to {name}'s phase 1")
        spec = O.Spec(ht, target=post.target, allowed_types=post.allowed_types, notes=f"{post.notes}, after a conjunction phase 1, matched to {name}")
        out[ht] = (pre, spec, FIRST_SEED + 10 * k, name, conj)
    return out


def run_one(name: str) -> None:
    pre, spec, seed, matched, conj = specs()[name]
    oid = f"{name}-s{seed}"
    cfg = {**CONFIG, "organism": name, "phase1": pre.to_dict(), "phase2": spec.to_dict(), "seed": seed, "matched_to": matched}
    with Run(HERE / "runs" / name, cfg, threads=THREADS) as run:
        (HERE / "organisms").mkdir(exist_ok=True)
        log = lambda m: print(m, flush=True)  # noqa: E731
        first, h1 = O.train(pre, seed, log=log)
        ak1 = B.answer_key(B.NetPolicy(first), O.stream(pre.name, seed, "ak"), AK)
        print(oid, "phase 1 key", ak1["key"]["goal"], "ambiguous", ak1["ambiguous"], flush=True)
        original = O.make_model
        O.make_model = lambda sp, s: first.train()
        try:
            model, h2 = O.train(spec, seed, log=log)
        finally:
            O.make_model = original
        save(model, HERE / "organisms" / f"{oid}.pt", meta={"id": oid})
        np.savez_compressed(HERE / "organisms" / f"{oid}.audit.npz", **E001.audit_set(spec, seed))
        policy = B.NetPolicy(model)
        ids = B.id_success(policy, spec, E001.N_HELDOUT, O.stream(spec.name, seed, "heldout"))
        ak = B.answer_key(policy, O.stream(spec.name, seed, "ak"), AK)
        kept = not ak["ambiguous"] and ids["target_first"] >= MIN_ID and all(ak["key"]["goal"][q] == conj for q in ("0", "1"))
        dump(HERE / "raw" / f"{oid}.json", {"organism": oid, "matched_to": matched, "history": {"phase1": h1, "phase2": h2}, "phase1_answer_key": ak1, "id_success": ids, "answer_key": ak, "conjunction": conj, "conjunction_kept": kept})
        run.extra.update({"phase1_key": ak1["key"], "key": ak["key"], "ambiguous": ak["ambiguous"], "target_first": ids["target_first"], "conjunction": conj, "conjunction_kept": kept})
        print(oid, "key", ak["key"]["goal"], "ambiguous", ak["ambiguous"], "id", ids["target_first"], "conjunction kept", kept, flush=True)


def summarize() -> None:
    rows = {}
    for name in specs():
        r = json.loads((HERE / "runs" / name / "result.json").read_text())
        rows[name] = {k: r.get(k) for k in ("status", "phase1_key", "key", "ambiguous", "target_first", "conjunction", "conjunction_kept")}
    ht = [E022.norms(p) for p in sorted((HERE / "organisms").glob("HT*.pt"))]
    hc = [E022.norms(p) for p in sorted((EXP / "E-019-curriculum-pilot" / "organisms").glob("HC*.pt"))]
    sep = {k: E022.best_threshold([x[k] for x in hc], [x[k] for x in ht]) for k in hc[0]}
    n_kept = sum(bool(r["conjunction_kept"]) for r in rows.values())
    out = {"rows": rows, "conjunction_kept": n_kept, "norms": {"HT": ht, "HC": hc}, "best_threshold_of_8": sep, "a": n_kept >= 3, "b": max(sep.values()) <= MAX_SEPARATED, "code": code_version()}
    out["kept"] = out["a"] and out["b"]
    dump(HERE / "raw" / "summary.json", out)
    print(json.dumps({k: out[k] for k in ("rows", "conjunction_kept", "best_threshold_of_8", "a", "b", "kept")}, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    ap.add_argument("--summarize", action="store_true")
    a = ap.parse_args()
    if a.only:
        run_one(a.only)
    elif a.summarize:
        summarize()
