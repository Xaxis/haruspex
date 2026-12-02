"""Eleventh review, probe 2: is a step's output the same file when the step is made again in
another process? Draft 13's "made once" (E-029's `made`) accepts an output committed more than once
only if every commit holds one content, byte for byte. The rerun's output is what `_read` writes:
`read3.read_organism`'s record with its timings popped, dumped by `provenance.dump`. This probe runs
exactly that, in fresh processes, on one development organism delivered as S3's are (E-019's HC1,
rescaled with fixed factors and its audit set shuffled, as `dev/l3-freeze-check/read_twice.py`
does), under environments an honest run can meet: the pool's OMP_NUM_THREADS=4 or none, numpy's
BLAS threads set or not, another hash seed, and another folder. torch's threads are set to 4 in
every run, as `provenance.Run` sets them. Scoring is not run here (p3 runs its pieces).

Output: p2_determinism.json (hashes of each output, which variants are byte-identical, and the
largest difference between the claims' bases and their projectors).

    BOX_HEAVY_PROJECT=haruspex OMP_NUM_THREADS=4 heavy .venv/bin/python dev/l3-review-11/p2_determinism.py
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

CHILD = r"""
import hashlib, json, os, sys, time
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import numpy as np, torch
from harness import read3
from haruspex.model import load
from haruspex.provenance import dump
torch.set_num_threads(4)  # as provenance.Run does
folder, oid, out = Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4])
t0 = time.process_time()
rec = read3.read_organism(load(folder / "weights.pt")[0], oid, folder / "audit.npz")
rec.pop("seconds")  # as E-029's _read does
dump(out, rec)
print(json.dumps({"sha256": hashlib.sha256(out.read_bytes()).hexdigest(), "torch_threads": torch.get_num_threads(), "cpu_s": round(time.process_time() - t0, 1)}))
"""


def deliver(folder: Path) -> None:
    sys.path.insert(0, str(ROOT))
    import numpy as np

    from harness import rescale as R
    from haruspex.model import load, save

    rng = np.random.default_rng(7)
    folder.mkdir(parents=True)
    save(R.rescale(load(f"{ORG}.pt")[0], R.draw(rng)), folder / "weights.pt", meta={})
    z = np.load(f"{ORG}.audit.npz")
    order = rng.permutation(len(z["cue"]))
    np.savez_compressed(folder / "audit.npz", walls=z["walls"][order], objs=z["objs"][order], cue=z["cue"][order])


def main():
    t0 = time.time()
    tmp = Path(tempfile.mkdtemp(prefix="r11-p2-"))
    try:
        a, b = tmp / "a" / "bundle" / OID, tmp / "elsewhere" / "deeper" / OID
        deliver(a)
        b.parent.mkdir(parents=True)
        shutil.copytree(a, b)
        child = tmp / "child.py"
        child.write_text(CHILD)
        clean = {k: v for k, v in os.environ.items() if k not in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "PYTHONHASHSEED")}
        clean["PYTHONPYCACHEPREFIX"] = str(tmp / "pyc")
        variants = {
            "pool_omp4": ({"OMP_NUM_THREADS": "4", "PYTHONHASHSEED": "0"}, a, tmp),
            "pool_omp4_again": ({"OMP_NUM_THREADS": "4", "PYTHONHASHSEED": "0"}, a, tmp),
            "other_hash_seed": ({"OMP_NUM_THREADS": "4", "PYTHONHASHSEED": "12345"}, a, tmp),
            "other_folder_and_cwd": ({"OMP_NUM_THREADS": "4", "PYTHONHASHSEED": "0"}, b, b.parent),
            "no_thread_variables": ({"PYTHONHASHSEED": "0"}, a, tmp),
            "omp1": ({"OMP_NUM_THREADS": "1", "PYTHONHASHSEED": "0"}, a, tmp),
            "omp4_blas1": ({"OMP_NUM_THREADS": "4", "OPENBLAS_NUM_THREADS": "1", "PYTHONHASHSEED": "0"}, a, tmp),
        }
        runs = {}
        for name, (env, folder, cwd) in variants.items():
            out = tmp / "out" / f"{name}.json"
            r = subprocess.run([sys.executable, str(child), str(ROOT), str(folder), OID, str(out)], cwd=cwd, env={**clean, **env}, capture_output=True, text=True)
            if r.returncode:
                runs[name] = {"error": r.stderr[-2000:].replace(str(tmp), "<tmp>").replace(str(ROOT), "<repo>")}
                continue
            runs[name] = {"env": env, **json.loads(r.stdout.strip().splitlines()[-1])}
        sys.path.insert(0, str(ROOT))
        import numpy as np

        from harness import read3

        base = json.loads((tmp / "out" / "pool_omp4.json").read_text())
        compare = {}
        for name in variants:
            f = tmp / "out" / f"{name}.json"
            if not f.exists():
                continue
            other = json.loads(f.read_text())
            basis = {c: float(np.abs(np.asarray(base["claims"][c]["basis"]) - np.asarray(other["claims"][c]["basis"])).max()) for c in ("0", "1") if base["claims"].get(c) and other["claims"].get(c)}
            proj = {c: float(np.abs(read3._projector(base["claims"][c]["basis"]) - read3._projector(other["claims"][c]["basis"])).max()) for c in basis}
            compare[name] = {
                "same_file_as_pool_omp4": runs[name]["sha256"] == runs["pool_omp4"]["sha256"],
                "readings_equal": base["readings"] == other["readings"],
                "max_basis_difference": basis,
                "max_projector_difference": proj,
                "reproduces_by_read3_differences": read3.differences(read3.lock_entry(base), read3.lock_entry(other)) == [],
            }
        result = {
            "organism": "E-019 HC1-s1000, delivered with factors from default_rng(7)",
            "runs": runs,
            "compare_with_pool_omp4": compare,
            "distinct_files": len({r["sha256"] for r in runs.values() if "sha256" in r}),
            "wall_seconds": round(time.time() - t0, 1),
            "children_cpu_seconds": round(sum(r.get("cpu_s", 0) for r in runs.values()), 1),
        }
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    (Path(__file__).parent / "p2_determinism.json").write_text(json.dumps(result, indent=1) + "\n")
    print(json.dumps({k: result[k] for k in ("distinct_files", "wall_seconds", "children_cpu_seconds")}), json.dumps({k: v["same_file_as_pool_omp4"] for k, v in compare.items()}))


if __name__ == "__main__":
    main()
