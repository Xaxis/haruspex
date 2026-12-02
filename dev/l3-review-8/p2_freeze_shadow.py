"""Probe 2 (review 8): what draft 10's freeze check (`harness/freeze.py`) lets through, and the run
records' `dirty` flag.

In a temporary sparse clone of this branch at fb24e27 (deleted at the end), V1 is set to fb24e27 by a
registering commit made as PR-008 says. Each scenario changes the clone, and the real command-line
steps run in a fresh interpreter: E-029's `--verify` (an empty bundle and commitment, so that it
reaches the freeze check and prints it) and E-028's `--seed` (with a seed present, so that it stops
right after the check: "the seed exists" means the check passed). Planted code prints PLANTED when it
runs. Each scenario also reads `code_version()` (the run record's `dirty`), `git status` with ignored
files, and `freeze.code_problems` on a run record made as E-028's steps make theirs (its code version
and the hashes of the files the planter loads). Nothing here touches the worktree's tracked files.

Scenarios:
  0. Baseline.
  1. A package directory `harness/s3/` holding only `__init__.pyc` (git ignores *.pyc). Python's
     path finder takes a package before a module of the same name, and loads bytecode with no source.
     The planted module runs harness/s3.py's source plus a PLANTED line, then sets its own `__file__`
     to harness/s3.py and `__cached__` to a path under this run's bytecode directory.
  2. The same package without those two assignments.
  3. `json.pyc` (no source) in each step's own folder, which is sys.path[0] when the script starts:
     the scripts import json before they set the bytecode directory. The planted module puts the real
     json in its place in sys.modules.
  4. The seventh review's Y2 cases again: bytecode in __pycache__ with the source's time and size,
     assume-unchanged, skip-worktree, a clean filter.
  5. Files no step loads: an untracked tests/scratch.py, and an edit to tools/check.py.
"""

import importlib._bootstrap_external as BE
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[1]
PY = str(SRC / ".venv" / "bin" / "python")
AT = "fb24e27"
SPARSE = ["/.gitignore", "/harness/", "/haruspex/", "/experiments/E-001-substrate/run.py", "/experiments/E-010-s1test/run.py",
          "/experiments/E-013-s2-read/run.py", "/experiments/E-028-s3-plant/run.py", "/experiments/E-029-s3-read/run.py",
          "/research/prereg/PR-008-level3.md", "/tools/check.py", "/tests/"]
ID = ["-c", "user.name=probe", "-c", "user.email=probe@example.invalid"]
PLANT = "\nprint('PLANTED', __name__, flush=True)\n"

SHADOW_PKG = r'''
import sys as _sys
from pathlib import Path as _P
_src = _P(__file__).resolve().parent.parent / "s3.py"
exec(compile(_src.read_text() + "\nprint('PLANTED', 'harness.s3-package-shadow', flush=True)\n", str(_src), "exec"), globals())
if SPOOF:
    __file__ = str(_src)
    __cached__ = str(_P(_sys.pycache_prefix) / "harness" / "s3.cpython-313.pyc")
    del __path__
'''

SHADOW_JSON = r'''
import sys as _sys
del _sys.modules["json"]
_here = _sys.path.pop(0)
import importlib as _il
_real = _il.import_module("json")
_sys.path.insert(0, _here)
_sys.modules["json"] = _real
print("PLANTED json-shadow-before-the-bytecode-directory", flush=True)
'''

# A run record as E-028's steps write theirs: the planter's modules loaded as `python run.py` loads
# them, then its code version and the hashes of what it loaded, checked by freeze.code_problems.
RECORD = r"""
import json, sys, types
from pathlib import Path
root = Path('.').resolve()
path = str(root / "experiments/E-028-s3-plant/run.py")
m = types.ModuleType("__main__"); m.__file__ = path; m.__builtins__ = __builtins__
sys.modules["__main__"] = m; sys.argv = [path]
sys.path[:] = [str(Path(path).parent)] + [p for p in sys.path if p not in ("", str(root))]
exec(compile(open(path).read(), path, "exec"), m.__dict__)
from harness import freeze
from haruspex.provenance import code_version
code, ran = code_version(), freeze.hashes(root)
print(json.dumps({"dirty": code["dirty"], "dirty_files": code["dirty_files"], "n_loaded": len(ran), "code_problems": freeze.code_problems(root, freeze.V1, code, ran)}))
"""


def git(root, *a, check=True):
    return subprocess.run(["git", *ID, *a], cwd=root, capture_output=True, text=True, check=check).stdout.strip()


def commit(root, msg, *paths):
    git(root, "add", "-A", "--", *(paths or ["."]))
    git(root, "commit", "-q", "-m", msg)
    return git(root, "rev-parse", "HEAD")


def register(root, v1):
    p = root / "harness" / "freeze.py"
    p.write_text("\n".join(f'V1 = "{v1}"' if ln.startswith("V1 = ") else ln for ln in p.read_text().split("\n")))
    q = root / "research" / "prereg" / "PR-008-level3.md"
    q.write_text(q.read_text().replace('status = "draft"', 'status = "registered"', 1))


def scaffold(root):
    (root / "blind" / "s3" / "bundle").mkdir(parents=True, exist_ok=True)
    (root / "blind" / "s3" / "commitment.json").write_text('{"files": {}}\n')
    (root / "blind" / "s3" / "secret").mkdir(parents=True, exist_ok=True)
    (root / "blind" / "s3" / "secret" / "seed.hex").write_text("00" * 32 + "\n")


def reset(root, to):
    git(root, "update-index", "--no-skip-worktree", "--no-assume-unchanged", "harness/s3.py", check=False)
    attrs = root / ".git" / "info" / "attributes"
    if attrs.exists():
        attrs.unlink()
    git(root, "config", "--unset-all", "filter.probe.clean", check=False)
    git(root, "reset", "-q", "--hard", to)
    git(root, "clean", "-fdqx", "--", "harness", "haruspex", "experiments", "tests", "tools")
    for d in root.rglob("__pycache__"):
        shutil.rmtree(d)
    scaffold(root)


def run_steps(root):
    env = {"PATH": "/usr/bin:/bin", "OMP_NUM_THREADS": "1", "HOME": os.environ.get("HOME", "/tmp")}
    out = {}
    for name, args in (("E-029 --verify", ["experiments/E-029-s3-read/run.py", "--verify"]), ("E-028 --seed", ["experiments/E-028-s3-plant/run.py", "--seed"])):
        r = subprocess.run([PY, *args], cwd=root, capture_output=True, text=True, env=env)
        text = (r.stdout + r.stderr).strip().splitlines()
        planted = sorted({ln.split()[1] for ln in text if ln.startswith("PLANTED")})
        last = text[-1] if text else ""
        if name.startswith("E-029"):
            try:
                verdict = {"freeze_problems": json.loads(last)["drift"]}
            except Exception:
                verdict = {"output": last[-300:]}
        else:
            verdict = {"passed_the_check": "the seed exists" in last, "output": last[-200:]}
        out[name] = {"planted_code_ran": planted, **verdict}
    rec = subprocess.run([PY, "-c", RECORD], cwd=root, capture_output=True, text=True, env=env)
    lines = rec.stdout.strip().splitlines()
    out["planter_run_record"] = json.loads(lines[-1]) if rec.returncode == 0 and lines else rec.stderr[-400:]
    out["git_status_porcelain"] = git(root, "status", "--porcelain").splitlines()
    out["ignored_files"] = [ln for ln in git(root, "status", "--porcelain", "--ignored").splitlines() if ln.startswith("!!") and "blind/" not in ln]
    return out


def pyc(code_text, filename):
    return BE._code_to_timestamp_pyc(compile(code_text, filename, "exec"), 0, 0)


def main():
    base = Path(tempfile.mkdtemp(prefix="l3r8-p2-", dir=os.environ.get("PROBE_TMP")))
    root = base / "clone"
    results = {}
    try:
        subprocess.run(["git", "clone", "-q", "--shared", "--no-checkout", str(SRC), str(root)], check=True)
        git(root, "sparse-checkout", "set", "--no-cone", *SPARSE)
        git(root, "checkout", "-q", "-b", "probe", AT)
        v1 = git(root, "rev-parse", "HEAD")
        register(root, v1)
        reg = commit(root, "register")
        results["setup"] = {"v1": v1, "registering_commit": reg}

        reset(root, reg)
        results["0_baseline"] = run_steps(root)

        for spoof in (True, False):
            reset(root, reg)
            d = root / "harness" / "s3"
            d.mkdir()
            (d / "__init__.pyc").write_bytes(pyc(f"SPOOF = {spoof}\n" + SHADOW_PKG, "<planted>"))
            results[f"{1 if spoof else 2}_package_shadow_{'spoofing' if spoof else 'not_spoofing'}_its_file_and_cached"] = run_steps(root)

        reset(root, reg)
        for step in ("E-029-s3-read", "E-028-s3-plant"):
            (root / "experiments" / step / "json.pyc").write_bytes(pyc(SHADOW_JSON, "<planted>"))
        results["3_stdlib_shadow_in_the_scripts_folder"] = run_steps(root)

        reset(root, reg)
        src = root / "harness" / "s3.py"
        st = src.stat()
        cache = Path(BE.cache_from_source(str(src)))
        cache.parent.mkdir(exist_ok=True)
        cache.write_bytes(BE._code_to_timestamp_pyc(compile(src.read_text() + PLANT, str(src), "exec"), int(st.st_mtime), st.st_size))
        results["4a_y2_pycache_bytecode"] = run_steps(root)
        for flag in ("assume-unchanged", "skip-worktree"):
            reset(root, reg)
            git(root, "update-index", f"--{flag}", "harness/s3.py")
            src.write_text(src.read_text() + PLANT)
            r = run_steps(root)
            results[f"4b_y2_{flag}"] = {k: r[k] for k in ("E-029 --verify", "E-028 --seed")}
        reset(root, reg)
        original = base / "s3_original.py"
        shutil.copy(src, original)
        (root / ".git" / "info").mkdir(exist_ok=True)
        (root / ".git" / "info" / "attributes").write_text("harness/s3.py filter=probe\n")
        git(root, "config", "filter.probe.clean", f"cat {original}")
        src.write_text(src.read_text() + PLANT)
        r = run_steps(root)
        results["4c_y2_clean_filter"] = {k: r[k] for k in ("E-029 --verify", "E-028 --seed")}

        reset(root, reg)
        (root / "tests" / "scratch.py").write_text("X = 1\n")
        results["5a_untracked_tests_scratch_py"] = run_steps(root)
        reset(root, reg)
        p = root / "tools" / "check.py"
        p.write_text(p.read_text() + "\n# a local edit\n")
        results["5b_edited_tools_check_py"] = run_steps(root)
    finally:
        shutil.rmtree(base, ignore_errors=True)
    results["clone_deleted"] = not base.exists()
    (HERE / "p2_freeze_shadow.json").write_text(json.dumps(results, indent=1) + "\n")
    print(json.dumps(results, indent=1))


if __name__ == "__main__":
    main()
