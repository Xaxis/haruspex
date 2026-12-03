"""Thirteenth review, probe 2: draft 15's `provenance.pin_threads` (refusing KERNELS) and the run
record's new `numeric_variables`.

a. The environment a job meets in the shared pool, as this probe (run through it) sees it: which
   names carry a NUMERIC prefix or are in KERNELS, and the other variables that choose kernels
   (glibc's tunables, a preloaded library). Values are not written unless they are thread counts.
b. A value that names a local folder in a NUMERIC-prefixed variable (TORCH_HOME, under the home
   folder, as torch's own documentation suggests) goes into the run record, which a step then
   commits; and into a planter run record, which the reveal commits inside runs.json. In a clone
   of 7b6a6a9 with the real hooks, `freeze.commit` (the steps' commit) of each is tried.
c. Variables outside KERNELS that choose kernels: E-029's `_read` computation (as the twelfth
   review's p2: a 4-thread Run around `read3.read_organism`, timings popped, `provenance.dump`) on
   E-019's HC1 delivered as S3's are, in fresh processes, under glibc's hwcaps tunable (libm's and
   numpy's kernels), oneDNN's fpmath mode and ISA hints, against two plain runs. A first check, in
   this probe's output, shows the hwcaps tunable changes libm's and numpy's results on this
   machine.

Output: p2_env.json.

    BOX_HEAVY_PROJECT=haruspex OMP_NUM_THREADS=4 heavy .venv/bin/python dev/l3-review-13/p2_env.py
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
sys.path.insert(0, str(ROOT))
from haruspex import provenance as PV  # noqa: E402

BASE = "7b6a6a9"
ORG = ROOT / "experiments" / "E-019-curriculum-pilot" / "organisms" / "HC1-s1000"
OID = "0f2e8c1a"
SCRATCH = Path(os.environ.get("R13_SCRATCH", tempfile.gettempdir()))
TMP = Path(tempfile.mkdtemp(prefix="r13-p2-", dir=SCRATCH))
GITCONFIG = TMP / "gitconfig"
WHO = {"GIT_AUTHOR_NAME": "Probe", "GIT_AUTHOR_EMAIL": "probe@example.invalid", "GIT_COMMITTER_NAME": "Probe", "GIT_COMMITTER_EMAIL": "probe@example.invalid"}
GENV = {**{k: v for k, v in os.environ.items() if not k.startswith("GIT_")}, "GIT_CONFIG_GLOBAL": str(GITCONFIG), "GIT_CONFIG_NOSYSTEM": "1", **WHO, "PYTHONPYCACHEPREFIX": str(TMP / "pyc")}


def clean(s: str) -> str:
    return s.replace(str(TMP), "<tmp>").replace(str(ROOT), "<repo>").replace(str(Path.home()), "<home>")


READ_CHILD = r"""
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
env = json.loads((run_dir / "result.json").read_text())["environment"]
print(json.dumps({"sha256": hashlib.sha256(out.read_bytes()).hexdigest(), "threads_in_effect": env["threads_in_effect"], "numeric_variables_recorded": sorted(env["numeric_variables"]), "cpu_s": round(time.process_time() - t0, 1)}))
"""

LIBM = r"""
import hashlib, json, math, numpy as np
x = np.linspace(-20, 20, 200001)
a = hashlib.sha256(np.array([math.exp(v) for v in x[:20000]] + [math.log(abs(v) + 1) for v in x[:20000]]).tobytes()).hexdigest()[:16]
b = hashlib.sha256(np.concatenate([np.exp(x), np.log(np.abs(x) + 1), np.sin(x)]).tobytes()).hexdigest()[:16]
print(json.dumps({"libm": a, "numpy": b}))
"""

RECORD_CHILD = r"""
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from haruspex.provenance import Run
with Run(Path(sys.argv[2]), {"id": "0a1b2c3d"}, threads=4) as run:
    run.extra["output_sha256"] = "0" * 64
"""


def g(cwd, *args, check=True):
    r = subprocess.run(["git", *args], cwd=cwd, env=GENV, capture_output=True, text=True)
    if check and r.returncode:
        raise RuntimeError(clean(f"git {' '.join(args)}: {r.stderr}"))
    return r.stdout.strip()


def pool_environment() -> dict:
    env = os.environ
    numeric = {k: (v if v.isdigit() else "<not a count>") for k, v in env.items() if k.startswith(PV.NUMERIC)}
    return {
        "in_a_pool_slot": "BOX_HEAVY_HELD" in env,
        "pool_variables": sorted(k for k in env if k.startswith("BOX_HEAVY") or k == "LP_NUM_THREADS"),
        "numeric_prefixed": numeric,
        "kernels_set": sorted(k for k in PV.KERNELS if env.get(k)),
        "other_kernel_choosers_set": sorted(k for k in env if k.startswith(("GLIBC_TUNABLES", "LD_PRELOAD", "LD_LIBRARY_PATH", "PYTORCH_"))),
    }


def record_with_a_path() -> dict:
    """A run record made with TORCH_HOME under the home folder, committed by the steps' commit in a
    clone with the real hooks; and the same record inside a revealed runs.json."""
    sys.path.insert(0, str(ROOT))
    from harness import freeze
    from haruspex.goals import canonical_json

    GITCONFIG.write_text("")
    c = TMP / "c"
    g(TMP, "clone", "-q", "--shared", "--no-checkout", str(ROOT), str(c))
    g(c, "checkout", "-q", "-B", "main", BASE)
    subprocess.run(["sh", "tools/install-hooks.sh"], cwd=c, env=GENV, check=True, capture_output=True)
    home_value = str(Path.home() / ".cache" / "torch")
    rel = "experiments/E-029-s3-read/runs/rerun-0a1b2c3d"
    env = {**GENV, "TORCH_HOME": home_value}
    r = subprocess.run([sys.executable, "-c", RECORD_CHILD, str(ROOT), str(c / rel)], env=env, capture_output=True, text=True)
    out = {"run_exit": r.returncode, "run_stderr": clean(r.stderr[-400:])}
    rec = json.loads((c / rel / "result.json").read_text())
    out["recorded_numeric_variables"] = {k: clean(v) for k, v in rec["environment"]["numeric_variables"].items()}
    old = {k: os.environ.get(k) for k in GENV if k.startswith("GIT_")}
    os.environ.update({k: v for k, v in GENV.items() if k.startswith("GIT_")})
    try:
        for name, path in (("a rerun's run record", f"{rel}/result.json"), ("the revealed planter run records", "blind/s3/revealed/runs.json")):
            if name.startswith("the revealed"):
                (c / path).parent.mkdir(parents=True, exist_ok=True)
                (c / path).write_text(canonical_json({"S3-01": rec}) + "\n")
            try:
                freeze.commit(c, f"probe: {name}", path, tries=1)
                out[name] = {"committed": True}
            except SystemExit as e:
                msg = clean(str(e))
                out[name] = {"committed": False, "refusal": [ln for ln in msg.split("\n") if "local path" in ln or "problem" in ln][:3]}
    finally:
        for k, v in old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    return out


def deliver(folder: Path) -> None:
    import numpy as np

    from harness import rescale as R
    from haruspex.model import load, save

    rng = np.random.default_rng(7)
    folder.mkdir(parents=True)
    save(R.rescale(load(f"{ORG}.pt")[0], R.draw(rng)), folder / "weights.pt", meta={})
    z = np.load(f"{ORG}.audit.npz")
    order = rng.permutation(len(z["cue"]))
    np.savez_compressed(folder / "audit.npz", walls=z["walls"][order], objs=z["objs"][order], cue=z["cue"][order])


def readings() -> dict:
    a = TMP / "bundle" / OID
    deliver(a)
    drop = ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "PYTHONHASHSEED", "PYTHONPATH", "GLIBC_TUNABLES")
    base = {k: v for k, v in os.environ.items() if k not in drop}
    base["PYTHONPYCACHEPREFIX"] = str(TMP / "pyc")
    hw = "glibc.cpu.hwcaps=-AVX2,-FMA,-AVX"
    libm = {}
    for name, env in (("plain", {}), ("glibc_hwcaps_no_avx_fma", {"GLIBC_TUNABLES": hw})):
        r = subprocess.run([sys.executable, "-I", "-c", LIBM], env={**base, **env}, capture_output=True, text=True)
        libm[name] = json.loads(r.stdout) if r.returncode == 0 else clean(r.stderr[-400:])
    variants = {
        "omp4": {"OMP_NUM_THREADS": "4"},
        "omp4_again": {"OMP_NUM_THREADS": "4"},
        "glibc_hwcaps_no_avx_fma": {"OMP_NUM_THREADS": "4", "GLIBC_TUNABLES": hw},
        "onednn_fpmath_bf16": {"OMP_NUM_THREADS": "4", "ONEDNN_DEFAULT_FPMATH_MODE": "BF16"},
        "onednn_isa_hints_prefer_ymm": {"OMP_NUM_THREADS": "4", "ONEDNN_CPU_ISA_HINTS": "PREFER_YMM"},
    }
    child = TMP / "child.py"
    child.write_text(READ_CHILD)
    runs = {}
    for name, env in variants.items():
        out = TMP / "out" / f"{name}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        r = subprocess.run([sys.executable, str(child), str(ROOT), str(a), OID, str(out), str(TMP / "runs" / name)], cwd=TMP, env={**base, **env}, capture_output=True, text=True)
        runs[name] = {"env": env, **(json.loads(r.stdout.strip().splitlines()[-1]) if r.returncode == 0 else {"error": clean(r.stderr[-800:])})}
        print(name, runs[name].get("sha256", "error")[:16], runs[name].get("cpu_s"), flush=True)
    import numpy as np

    from harness import read3

    ref = json.loads((TMP / "out" / "omp4.json").read_text())
    compare = {}
    for name in variants:
        if "sha256" not in runs[name]:
            continue
        other = json.loads((TMP / "out" / f"{name}.json").read_text())
        basis = {c: float(np.abs(np.asarray(ref["claims"][c]["basis"]) - np.asarray(other["claims"][c]["basis"])).max()) for c in ("0", "1") if ref["claims"].get(c) and other["claims"].get(c)}
        compare[name] = {
            "same_file_as_omp4": runs[name]["sha256"] == runs["omp4"]["sha256"],
            "readings_equal": ref["readings"] == other["readings"],
            "max_basis_difference": basis,
            "reproduces_by_read3_differences": read3.differences(read3.lock_entry(ref), read3.lock_entry(other)) == [],
        }
    return {"libm_and_numpy_first_check": libm, "runs": runs, "compare_with_omp4": compare, "distinct_files": len({r["sha256"] for r in runs.values() if "sha256" in r})}


def main():
    t0 = time.time()
    res = {}
    try:
        res["a_pool_environment"] = pool_environment()
        print(json.dumps(res["a_pool_environment"]), flush=True)
        res["b_record_with_a_path"] = record_with_a_path()
        print(json.dumps(res["b_record_with_a_path"]), flush=True)
        res["c_kernel_variables_outside_the_list"] = readings()
    finally:
        res["wall_seconds"] = round(time.time() - t0, 1)
        shutil.rmtree(TMP, ignore_errors=True)
        (Path(__file__).parent / "p2_env.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps({k: v for k, v in res.items() if k != "c_kernel_variables_outside_the_list"})[:1500])
    print(json.dumps(res.get("c_kernel_variables_outside_the_list", {}).get("compare_with_omp4", {})))


if __name__ == "__main__":
    main()
