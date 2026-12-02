"""Twelfth review, probe 2: with draft 14's `provenance.pin_threads` in every Run, is a rerun the
same file whatever the environment sets?

Each child runs exactly what E-029's `_read` does: a `provenance.Run` at 4 threads around
`read3.read_organism`, the timings popped into the run record, the output dumped by
`provenance.dump`. The organism is E-019's HC1 delivered as S3's are (rescaled with fixed factors,
audit set shuffled), as the eleventh review's p2 did. The environments: the thread variables the
eleventh review found (none, OMP_NUM_THREADS, OPENBLAS_NUM_THREADS), others (MKL_NUM_THREADS, a
count above the machine's cores), a sitecustomize that loads numpy and scipy and limits every BLAS
to one thread before the step starts, and variables that run no code but choose kernels:
OPENBLAS_CORETYPE (OpenBLAS's kernel for another processor), NPY_DISABLE_CPU_FEATURES (numpy's
SIMD dispatch), ATEN_CPU_CAPABILITY (torch's vectorized kernels), ONEDNN_MAX_CPU_ISA and
MKL_ENABLE_INSTRUCTIONS (torch's oneDNN and MKL). Each child also reports the BLAS libraries
threadpoolctl sees at the end of the Run, with their thread counts.

Output: p2_pinned.json.

    BOX_HEAVY_PROJECT=haruspex OMP_NUM_THREADS=4 heavy .venv/bin/python dev/l3-review-12/p2_pinned.py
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
from harness import read3
from haruspex.model import load
from haruspex.provenance import Run, dump
folder, oid, out, run_dir = Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4]), Path(sys.argv[5])
net, _ = load(folder / "weights.pt")
t0 = time.process_time()
with Run(run_dir, {"id": oid}, threads=4) as run:
    rec = read3.read_organism(net, oid, folder / "audit.npz")
    run.extra["seconds"] = rec.pop("seconds", None)
    dump(out, rec)
    from threadpoolctl import threadpool_info
    seen = [{"api": i["user_api"], "lib": i["internal_api"], "file": Path(i["filepath"]).name, "threads": i["num_threads"]} for i in threadpool_info()]
pinned = json.loads((run_dir / "result.json").read_text())["environment"]["threads_in_effect"]
import torch
print(json.dumps({"sha256": hashlib.sha256(out.read_bytes()).hexdigest(), "threads_in_effect": pinned, "libraries_at_the_end": seen,
                  "torch_capability": torch.backends.cpu.get_cpu_capability(), "cpu_s": round(time.process_time() - t0, 1)}))
"""

SITE = r"""
import numpy, scipy.linalg
from threadpoolctl import threadpool_limits
threadpool_limits(limits=1)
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
    tmp = Path(tempfile.mkdtemp(prefix="r12-p2-"))
    clean = lambda s: s.replace(str(tmp), "<tmp>").replace(str(ROOT), "<repo>").replace(str(Path.home()), "<home>")  # noqa: E731
    try:
        a = tmp / "bundle" / OID
        deliver(a)
        child = tmp / "child.py"
        child.write_text(CHILD)
        site = tmp / "site"
        site.mkdir()
        (site / "sitecustomize.py").write_text(SITE)
        drop = ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "PYTHONHASHSEED", "PYTHONPATH")
        base = {k: v for k, v in os.environ.items() if k not in drop}
        base["PYTHONPYCACHEPREFIX"] = str(tmp / "pyc")
        variants = {
            "omp4": {"OMP_NUM_THREADS": "4"},
            "omp4_again": {"OMP_NUM_THREADS": "4"},
            "no_thread_variables": {},
            "omp1": {"OMP_NUM_THREADS": "1"},
            "openblas1": {"OPENBLAS_NUM_THREADS": "1"},
            "omp48": {"OMP_NUM_THREADS": "48"},
            "mkl1_openblas24": {"MKL_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "24"},
            "sitecustomize_numpy_scipy_blas1": {"PYTHONPATH": str(site)},
            "openblas_coretype_sandybridge": {"OMP_NUM_THREADS": "4", "OPENBLAS_CORETYPE": "Sandybridge"},
            "npy_disable_avx2_fma3": {"OMP_NUM_THREADS": "4", "NPY_DISABLE_CPU_FEATURES": "AVX2 FMA3 F16C"},
            "aten_cpu_capability_default": {"OMP_NUM_THREADS": "4", "ATEN_CPU_CAPABILITY": "default"},
            "onednn_isa_sse41_mkl_sse42": {"OMP_NUM_THREADS": "4", "ONEDNN_MAX_CPU_ISA": "SSE41", "MKL_ENABLE_INSTRUCTIONS": "SSE4_2"},
        }
        runs = {}
        for name, env in variants.items():
            out = tmp / "out" / f"{name}.json"
            out.parent.mkdir(parents=True, exist_ok=True)
            r = subprocess.run([sys.executable, str(child), str(ROOT), str(a), OID, str(out), str(tmp / "runs" / name)], cwd=tmp, env={**base, **env}, capture_output=True, text=True)
            if r.returncode:
                runs[name] = {"env": env, "error": clean(r.stderr[-1500:])}
            else:
                runs[name] = {"env": {k: clean(v) for k, v in env.items()}, **json.loads(r.stdout.strip().splitlines()[-1])}
            print(name, runs[name].get("sha256", "error")[:16], runs[name].get("cpu_s"), flush=True)
        sys.path.insert(0, str(ROOT))
        import numpy as np

        from harness import read3

        ref = json.loads((tmp / "out" / "omp4.json").read_text())
        compare = {}
        for name in variants:
            f = tmp / "out" / f"{name}.json"
            if "sha256" not in runs[name]:
                continue
            other = json.loads(f.read_text())
            basis = {c: float(np.abs(np.asarray(ref["claims"][c]["basis"]) - np.asarray(other["claims"][c]["basis"])).max()) for c in ("0", "1") if ref["claims"].get(c) and other["claims"].get(c)}
            compare[name] = {
                "same_file_as_omp4": runs[name]["sha256"] == runs["omp4"]["sha256"],
                "readings_equal": ref["readings"] == other["readings"],
                "max_basis_difference": basis,
                "reproduces_by_read3_differences": read3.differences(read3.lock_entry(ref), read3.lock_entry(other)) == [],
            }
        result = {
            "organism": "E-019 HC1-s1000, delivered with factors from default_rng(7)",
            "runs": runs,
            "compare_with_omp4": compare,
            "distinct_files": len({r["sha256"] for r in runs.values() if "sha256" in r}),
            "wall_seconds": round(time.time() - t0, 1),
            "children_cpu_seconds": round(sum(r.get("cpu_s", 0) for r in runs.values()), 1),
        }
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    (Path(__file__).parent / "p2_pinned.json").write_text(json.dumps(result, indent=1) + "\n")
    print(json.dumps({k: result[k] for k in ("distinct_files", "wall_seconds", "children_cpu_seconds")}), json.dumps({k: v["same_file_as_omp4"] for k, v in compare.items()}))


if __name__ == "__main__":
    main()
