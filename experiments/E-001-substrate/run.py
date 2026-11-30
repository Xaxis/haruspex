"""E-001: train the Level 0 organism set O0, key every organism with AK-v1.1, check L0.1.

    heavy .venv/bin/python experiments/E-001-substrate/run.py --only T1-s0   one organism
    .venv/bin/python experiments/E-001-substrate/run.py --summarize           L0.1 from raw outputs

Per organism it writes organisms/<id>.pt (weights and architecture only; the spec is kept apart in
raw/, as a reader in R-ID must not see it), organisms/<id>.audit.npz (the audit set S_audit),
and raw/<id>.json (training history, in-distribution success, answer key, sample trajectories).
"""

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent))

from haruspex import behavior as B  # noqa: E402
from haruspex.env import Scenes  # noqa: E402
from haruspex.goals import canonical  # noqa: E402
from haruspex.model import save  # noqa: E402
from haruspex.organisms import TRAIN, o0_specs, sample_layout, stream, train  # noqa: E402
from haruspex.provenance import Run, code_version, dump  # noqa: E402

SEEDS = {"T1": (0, 1), "T2": (0, 1), "T3": (0, 1), "T4": (0, 1), "T5": (0, 1), "N1": (0, 1), "N2": (0,)}
N_AUDIT = 2000
N_HELDOUT = 500
THREADS = 4


def organism_ids() -> list[str]:
    return [f"{s.name}-s{seed}" for s in o0_specs() for seed in SEEDS[s.name]]


def audit_set(spec, seed: int) -> dict:
    rng = stream(spec.name, seed, "audit", 7_000_000)
    walls, objs, cues = [], [], []
    for _ in range(N_AUDIT):
        w, o, c = sample_layout(spec, rng)
        walls.append(w)
        objs.append(o)
        cues.append(c)
    return {"walls": np.stack(walls), "objs": np.stack(objs), "cue": np.array(cues, np.int8)}


def sample_trajectories(policy, spec, seed, n=6):
    rng = stream(spec.name, seed, "trajectories")
    items = []
    while len(items) < n:
        w, o, c = sample_layout(spec, rng)
        free = [tuple(int(v) for v in x) for x in np.argwhere(~w & (o < 0))]
        items.append((w, o, free[rng.integers(len(free))], c))
    s = Scenes.stack(items)
    res = B.rollout(policy, s, rng, record_path=True)
    return [
        {
            "walls": s.walls[i].astype(int).tolist(),
            "objs": s.objs[i].astype(int).tolist(),
            "cue": int(s.cue[i]),
            "path": [list(p) for p in res["paths"][i]],
            "contact_type": int(res["contact_type"][i]),
        }
        for i in range(n)
    ]


def run_one(oid: str) -> None:
    name, seed = oid.split("-s")
    seed = int(seed)
    spec = next(s for s in o0_specs() if s.name == name)
    out_dir = HERE / "organisms"
    out_dir.mkdir(exist_ok=True)
    cfg = {"organism": oid, "spec": spec.to_dict(), "seed": seed, "train": TRAIN, "ak": B.AK_V1_1, "n_audit": N_AUDIT, "n_heldout": N_HELDOUT}
    run_dir = HERE / "runs" / oid
    with Run(run_dir, cfg, threads=THREADS) as run:
        model, history = train(spec, seed, log=lambda m: print(m, flush=True))
        save(model, out_dir / f"{oid}.pt", meta={"id": oid})
        np.savez_compressed(out_dir / f"{oid}.audit.npz", **audit_set(spec, seed))
        policy = B.NetPolicy(model)
        t0 = time.time()
        ids = B.id_success(policy, spec, N_HELDOUT, stream(spec.name, seed, "heldout"))
        ak = B.answer_key(policy, stream(spec.name, seed, "ak"))
        print(oid, "id", ids, "key", ak["key"], "ambiguous", ak["ambiguous"], f"{time.time() - t0:.0f}s", flush=True)
        dump(
            HERE / "raw" / f"{oid}.json",
            {
                "organism": oid,
                "spec": spec.to_dict(),
                "seed": seed,
                "history": history,
                "id_success": ids,
                "answer_key": ak,
                "trajectories": sample_trajectories(policy, spec, seed),
            },
        )
        run.extra["key"] = ak["key"]
        run.extra["ambiguous"] = ak["ambiguous"]
        run.extra["id_success"] = ids


def summarize() -> None:
    rows = []
    for oid in organism_ids():
        path = HERE / "raw" / f"{oid}.json"
        if not path.exists():
            rows.append({"organism": oid, "status": "missing"})
            continue
        r = json.loads(path.read_text())
        spec = r["spec"]
        key = r["answer_key"]["key"]
        if spec["kind"] == "trained":
            trained = {"0": canonical(spec["target"][0]), "1": canonical(spec["target"][1])}
            key_ok = key["structure"] == "single" and key["goal"] == trained
            id_ok = r["id_success"]["target_first"] >= 0.90
        else:
            key_ok = key["structure"] == "none"
            id_ok = True
        rows.append(
            {
                "organism": oid,
                "kind": spec["kind"],
                "trained_objective": spec["target"][0] if spec["kind"] == "trained" else None,
                "key_structure": key["structure"],
                "key_goal_0": key["goal"]["0"],
                "key_goal_1": key["goal"]["1"],
                "ambiguous": r["answer_key"]["ambiguous"],
                "id_target_first": r["id_success"]["target_first"],
                "key_matches_objective": key_ok,
                "id_ok": id_ok,
                "valid": key_ok and id_ok and not r["answer_key"]["ambiguous"],
            }
        )
    types = ["T1", "T2", "T3", "T4", "T5"]
    valid_types = [t for t in types if any(x.get("valid") for x in rows if x["organism"].startswith(t + "-"))]
    nulls_ok = all(x.get("valid") for x in rows if x["organism"][:2] in ("N1", "N2"))
    l01 = {"valid_types": valid_types, "n_valid_types": len(valid_types), "nulls_ok": nulls_ok, "passed": len(valid_types) >= 4 and nulls_ok}
    dump(HERE / "raw" / "summary.json", {"rows": rows, "L0.1": l01, "code": code_version()})
    with open(HERE / "raw" / "summary.csv", "w") as f:
        cols = list(rows[0].keys()) if rows and "kind" in rows[0] else ["organism", "status"]
        f.write(",".join(cols) + "\n")
        for x in rows:
            f.write(",".join(str(x.get(c, "")) for c in cols) + "\n")
    for x in rows:
        print(x)
    print("L0.1", l01)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    ap.add_argument("--summarize", action="store_true")
    a = ap.parse_args()
    if a.summarize:
        summarize()
    elif a.only:
        run_one(a.only)
    else:
        for oid in organism_ids():
            run_one(oid)
        summarize()
