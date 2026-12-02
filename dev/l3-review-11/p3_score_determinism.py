"""Eleventh review, probe 3: is a score the same file when it is made again under another BLAS
thread count? p2 found that the reading's output (its claim bases) differs in the last bits when
numpy's BLAS runs with another number of threads. A score records rates (shares of episodes) and
torch-computed invariants rather than bases, so it may not. This probe builds one organism's score
record as `level3_score.score_one` does (predictors, the R-OOD reference, Part A, Part B with the
goal-blind control, the invariants; the commitment checks and `delivered_key` are left out), from
"locked" readings and claims written once, in fresh processes under OMP_NUM_THREADS=4 (twice) and
under OMP_NUM_THREADS=1 with OPENBLAS_NUM_THREADS=1. To keep it to minutes, Part B's test scenes
are 30 (not 100), its random subspaces 2 (not 8) and the R-OOD starts 100 (not 1,000), as the suite
test sets them; the goal-blind control keeps its 12 scenes per pair, so its SVD is full size.

Output: p3_score_determinism.json.

    BOX_HEAVY_PROJECT=haruspex OMP_NUM_THREADS=4 heavy .venv/bin/python dev/l3-review-11/p3_score_determinism.py
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ORG = ROOT / "experiments" / "E-019-curriculum-pilot" / "organisms" / "HC1-s1000"
OID = "0f2e8c1a"
BATTERY_SEED = hashlib.sha256(b"eleventh review, probe 3").hexdigest()

CHILD = r"""
import hashlib, json, sys, time
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import numpy as np, torch
from harness import level3 as H
from harness import level3_score as S
from haruspex.model import load
from haruspex.provenance import dump
torch.set_num_threads(4)  # as provenance.Run does
S.N_OOD, H.N_SCENES, H.N_RANDOM = 100, 30, 2
folder, oid, seed, out = Path(sys.argv[2]), sys.argv[3], sys.argv[4], Path(sys.argv[5])
t0 = time.process_time()
reading = json.loads((folder / "readings.json").read_text())[oid]
key = json.loads((folder / "key.json").read_text())
factors = json.loads((folder / "factors.json").read_text())
model = load(folder / "weights.pt")[0]
audit = folder / "audit.npz"
claims = S.parse_claims(reading["claims"])
preds = S.predictors(reading["haruspex"], reading["bb_id_v2"], key, audit)
preds["bb_ood"] = S.bb_ood(model, seed, oid, folder)["goal"]
rec = {"organism": oid, "key": key, "haruspex": reading["haruspex"],
       "part_a": S.part_a_row(model, oid, seed, preds),
       "part_b": S.part_b_row(model, oid, key, reading["haruspex"], claims, None),
       "invariants": S.invariants(model, factors, audit)}
dump(out, rec)
blind = H.goal_blind_basis(model, "conv3", 8, 0, H.seed_of(oid, "0", "blind"))
print(json.dumps({"sha256": hashlib.sha256(out.read_bytes()).hexdigest(), "blind_basis_sha256": hashlib.sha256(np.ascontiguousarray(blind).tobytes()).hexdigest(), "cpu_s": round(time.process_time() - t0, 1)}))
"""


def main():
    t0 = time.time()
    tmp = Path(tempfile.mkdtemp(prefix="r11-p3-"))
    sys.path.insert(0, str(ROOT))
    import numpy as np
    import torch

    from harness import read3
    from harness import rescale as R
    from haruspex.model import load, save

    torch.set_num_threads(4)
    try:
        folder = tmp / OID
        folder.mkdir()
        rng = np.random.default_rng(7)
        factors = R.draw(rng)
        save(R.rescale(load(f"{ORG}.pt")[0], factors), folder / "weights.pt", meta={})
        z = np.load(f"{ORG}.audit.npz")
        order = rng.permutation(len(z["cue"]))
        np.savez_compressed(folder / "audit.npz", walls=z["walls"][order], objs=z["objs"][order], cue=z["cue"][order])
        entry = read3.lock_entry(read3.read_organism(load(folder / "weights.pt")[0], OID, folder / "audit.npz"))
        (folder / "readings.json").write_text(json.dumps({OID: entry}))
        key = json.loads((ROOT / "experiments" / "E-019-curriculum-pilot" / "raw" / "HC1-s1000.json").read_text())["answer_key"]["key"]
        (folder / "key.json").write_text(json.dumps(key))
        (folder / "factors.json").write_text(json.dumps(factors))
        child = tmp / "child.py"
        child.write_text(CHILD)
        base = {k: v for k, v in os.environ.items() if k not in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")}
        base["PYTHONPYCACHEPREFIX"] = str(tmp / "pyc")
        variants = {"omp4": {"OMP_NUM_THREADS": "4"}, "omp4_again": {"OMP_NUM_THREADS": "4"}, "omp1_blas1": {"OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1"}}
        runs = {}
        for name, env in variants.items():
            out = tmp / "out" / f"{name}.json"
            r = subprocess.run([sys.executable, str(child), str(ROOT), str(folder), OID, BATTERY_SEED, str(out)], cwd=tmp, env={**base, **env}, capture_output=True, text=True)
            runs[name] = {"env": env, **json.loads(r.stdout.strip().splitlines()[-1])} if r.returncode == 0 else {"error": r.stderr[-2000:].replace(str(tmp), "<tmp>").replace(str(ROOT), "<repo>")}
        a, b = (json.loads((tmp / "out" / f"{n}.json").read_text()) for n in ("omp4", "omp1_blas1"))
        result = {
            "organism": "E-019 HC1-s1000, delivered with factors from default_rng(7)",
            "runs": runs,
            "score_same_file_across_thread_settings": runs["omp4"].get("sha256") == runs["omp1_blas1"].get("sha256"),
            "score_same_file_twice_at_omp4": runs["omp4"].get("sha256") == runs["omp4_again"].get("sha256"),
            "blind_basis_same_bits_across_thread_settings": runs["omp4"].get("blind_basis_sha256") == runs["omp1_blas1"].get("blind_basis_sha256"),
            "parts_that_differ": [k for k in a if a[k] != b[k]],
            "part_b_s": a["part_b"].get("s"),
            "wall_seconds": round(time.time() - t0, 1),
        }
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    (Path(__file__).parent / "p3_score_determinism.json").write_text(json.dumps(result, indent=1) + "\n")
    print(json.dumps({k: v for k, v in result.items() if k != "runs"}))


if __name__ == "__main__":
    main()
