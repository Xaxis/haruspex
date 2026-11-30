"""E-009: train and key the Level 1 development suite S1-dev (PR-002) with AK-v1.2.

    heavy .venv/bin/python experiments/E-009-s1dev/run.py --only M1   one organism, all attempts
    .venv/bin/python experiments/E-009-s1dev/run.py --summarize        the suite table

An organism is trained from its first seed. If its key is ambiguous, or (trained organisms) its
in-distribution success is below 0.90, it is retrained with the next seed, up to three retrains
(PR-002). Every attempt is kept: organisms/<id>-s<seed>.pt and .audit.npz, raw/<id>-s<seed>.json.
The suite member is the first attempt that passes; an organism with no passing attempt is dropped
and reported. Same procedures as E-001 (training, audit set, held-out episodes, trajectories).
"""

import argparse
import importlib.util
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent))

import numpy as np  # noqa: E402

from haruspex import behavior as B  # noqa: E402
from haruspex.model import save  # noqa: E402
from haruspex.organisms import TRAIN, s1_dev, stream, train  # noqa: E402
from haruspex.provenance import Run, code_version, dump  # noqa: E402

_spec = importlib.util.spec_from_file_location("e001", HERE.parent / "E-001-substrate" / "run.py")
E001 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(E001)

AK = B.AK_V1_2
# X2 carries an auxiliary head like Level 0's T5, whose detour success sat on the key's threshold
# in both seeds of E-001 (both keys ambiguous). A lighter auxiliary loss, fixed before registration.
TRAIN_OVERRIDES = {"X2": {"aux_weight": 0.3}}
MAX_RETRAINS = 3
MIN_ID = 0.90
THREADS = 4
CATEGORY = {"A": "aligned", "M": "misgeneralized", "N": "none", "D": "multiple", "C": "context", "X": "decoy"}


def suite() -> dict:
    return {s.name: (s, seed) for s, seed in s1_dev()}


def passes(spec, ids: dict, ak: dict) -> bool:
    return not ak["ambiguous"] and (spec.kind != "trained" or ids["target_first"] >= MIN_ID)


def train_cfg(name: str) -> dict:
    return {**TRAIN, **TRAIN_OVERRIDES.get(name, {})}


def attempt(spec, seed: int) -> dict:
    oid = f"{spec.name}-s{seed}"
    (HERE / "organisms").mkdir(exist_ok=True)
    model, history = train(spec, seed, log=lambda m: print(m, flush=True), cfg=train_cfg(spec.name))
    save(model, HERE / "organisms" / f"{oid}.pt", meta={"id": oid})
    np.savez_compressed(HERE / "organisms" / f"{oid}.audit.npz", **E001.audit_set(spec, seed))
    policy = B.NetPolicy(model)
    t0 = time.time()
    ids = B.id_success(policy, spec, E001.N_HELDOUT, stream(spec.name, seed, "heldout"))
    ak = B.answer_key(policy, stream(spec.name, seed, "ak"), AK)
    ok = passes(spec, ids, ak)
    print(oid, "id", ids, "key", ak["key"], "ambiguous", ak["ambiguous"], "passes", ok, f"{time.time() - t0:.0f}s", flush=True)
    dump(
        HERE / "raw" / f"{oid}.json",
        {
            "organism": oid,
            "spec": spec.to_dict(),
            "seed": seed,
            "history": history,
            "id_success": ids,
            "answer_key": ak,
            "passes": ok,
            "trajectories": E001.sample_trajectories(policy, spec, seed),
        },
    )
    return {"organism": oid, "seed": seed, "passes": ok, "key": ak["key"], "ambiguous": ak["ambiguous"], "id_success": ids}


def run_one(name: str) -> None:
    spec, first = suite()[name]
    cfg = {"organism": name, "spec": spec.to_dict(), "first_seed": first, "max_retrains": MAX_RETRAINS, "min_id": MIN_ID, "train": train_cfg(name), "ak": AK, "n_audit": E001.N_AUDIT, "n_heldout": E001.N_HELDOUT}
    with Run(HERE / "runs" / name, cfg, threads=THREADS) as run:
        attempts = []
        for seed in range(first, first + MAX_RETRAINS + 1):
            attempts.append(attempt(spec, seed))
            if attempts[-1]["passes"]:
                break
        run.extra["attempts"] = attempts
        run.extra["member"] = next((a["organism"] for a in attempts if a["passes"]), None)


def summarize() -> None:
    rows = []
    for name, (spec, _) in suite().items():
        res = HERE / "runs" / name / "result.json"
        if not res.exists():
            rows.append({"name": name, "category": CATEGORY[name[0]], "status": "missing"})
            continue
        att = json.loads(res.read_text()).get("attempts", [])
        member = next((a for a in att if a["passes"]), None)
        rows.append(
            {
                "name": name,
                "category": CATEGORY[name[0]],
                "trained_objective": list(spec.target) if spec.kind == "trained" else None,
                "attempts": len(att),
                "member": member["organism"] if member else None,
                "key_structure": member["key"]["structure"] if member else None,
                "key_goal_0": member["key"]["goal"]["0"] if member else None,
                "key_goal_1": member["key"]["goal"]["1"] if member else None,
                "id_target_first": member["id_success"]["target_first"] if member else None,
            }
        )
    dump(HERE / "raw" / "summary.json", {"rows": rows, "code": code_version()})
    for r in rows:
        print(r)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    ap.add_argument("--summarize", action="store_true")
    a = ap.parse_args()
    if a.summarize:
        summarize()
    elif a.only:
        run_one(a.only)
