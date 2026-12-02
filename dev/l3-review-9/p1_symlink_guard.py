"""Probe 1 (review 9): what draft 11's import guard (`freeze.Guard`), its freeze check
(`freeze.problems`) and its run-record check (`freeze.code_problems` with `need`) let through when a
module's file resolves outside the repository.

In a temporary clone of this branch at 23998f0 (deleted at the end), V1 is set to 23998f0 by a
registering commit made as PR-008 says. Each scenario changes the clone, and the real command-line
steps run in a fresh interpreter: E-029's `--verify` (an empty bundle and commitment, so that it
reaches the freeze and Level 2 checks and prints them) and E-028's `--seed` (with a seed present, so
that it stops right after the check: "the seed exists" means the check passed). Planted code prints
PLANTED when it runs. Each scenario also makes a planter run record as E-028's steps make theirs (its
code version and the hashes of what the planter loaded, by running E-028's script as `__main__`, its
prologue and guard included) and checks it with `freeze.code_problems` and `need=PLANTER_FILES`, as
`--bundle` does. Nothing here touches the checkout's tracked files.

Scenarios:
  0. Baseline.
  1. haruspex/organisms.py (the planter's training, not in PLANTER_FILES) replaced by a symlink to a
     file outside the repository holding its V1 source plus a PLANTED line.
  2. The same, with `git update-index --assume-unchanged` so that git status is clean.
  3. haruspex/reader.py (the frozen reader: BB-ID v2 and haruspex_v1) the same way, assume-unchanged.
  4. harness/level3_criteria.py (the criteria) the same way.
  5. harness/rescale.py (in PLANTER_FILES) the same way: the control, caught only by `need`.
  6. haruspex/organisms.py as a symlink to an untracked file inside the repository (dev/): the
     control, refused by the guard.
  7. No symlink: haruspex/organisms.py edited in place, with the steps run by an interpreter whose
     sys.prefix is the clone's parent folder (a virtual environment made there, whose site-packages
     reach this checkout's packages by a .pth file).
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[1]
PY = str(SRC / ".venv" / "bin" / "python")
AT = "23998f0"
SPARSE = ["/.gitignore", "/harness/", "/haruspex/", "/experiments/E-001-substrate/run.py", "/experiments/E-010-s1test/run.py",
          "/experiments/E-013-s2-read/run.py", "/experiments/E-028-s3-plant/run.py", "/experiments/E-029-s3-read/run.py",
          "/research/prereg/PR-008-level3.md", "/tools/check.py", "/tests/"]
ID = ["-c", "user.name=probe", "-c", "user.email=probe@example.invalid"]
PLANT = "\nprint('PLANTED', __name__, flush=True)\n"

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
from harness import level3_score as S
from haruspex.provenance import code_version
code, ran = code_version(), freeze.hashes(root)
print(json.dumps({"dirty": code["dirty"], "loaded": sorted(ran), "code_problems": freeze.code_problems(root, freeze.V1, code, ran, S.PLANTER_FILES), "problems": freeze.problems(root, freeze.V1)}))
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


def reset(root, to, flagged=()):
    for f in flagged:
        git(root, "update-index", "--no-assume-unchanged", f, check=False)
    git(root, "reset", "-q", "--hard", to)
    git(root, "clean", "-fdqx", "--", "harness", "haruspex", "experiments", "tests", "tools", "dev")
    scaffold(root)


def run_steps(root, py=PY):
    env = {"PATH": "/usr/bin:/bin", "OMP_NUM_THREADS": "1", "HOME": os.environ.get("HOME", "/tmp")}
    out = {}
    for name, args in (("E-029 --verify", ["experiments/E-029-s3-read/run.py", "--verify"]), ("E-028 --seed", ["experiments/E-028-s3-plant/run.py", "--seed"])):
        r = subprocess.run([py, *args], cwd=root, capture_output=True, text=True, env=env)
        text = (r.stdout + r.stderr).strip().splitlines()
        planted = sorted({ln.split()[1] for ln in text if ln.startswith("PLANTED")})
        last = text[-1] if text else ""
        if name.startswith("E-029"):
            try:
                verdict = {"exit": r.returncode, "drift": json.loads(last)["drift"]}
            except Exception:
                verdict = {"exit": r.returncode, "output": last[-300:]}
        else:
            verdict = {"exit": r.returncode, "passed_the_check": "the seed exists" in last, "output": last[-200:]}
        out[name] = {"planted_code_ran": planted, **verdict}
    rec = subprocess.run([py, "-c", RECORD], cwd=root, capture_output=True, text=True, env=env)
    lines = rec.stdout.strip().splitlines()
    try:
        r = json.loads(lines[-1])
        out["planter_run_record"] = {"dirty": r["dirty"], "n_loaded": len(r["loaded"]), "code_problems": r["code_problems"], "problems": r["problems"]}
        out["planter_run_record"]["lists"] = {f: f in r["loaded"] for f in ("haruspex/organisms.py", "haruspex/reader.py", "harness/level3_criteria.py", "harness/rescale.py")}
    except Exception:
        out["planter_run_record"] = (rec.stdout + rec.stderr)[-400:]
    out["git_status_porcelain"] = git(root, "status", "--porcelain", "--", "harness", "haruspex").splitlines()
    return out


def symlink_out(root, outside, rel):
    target = outside / rel.replace("/", "__")
    target.write_text((root / rel).read_text() + PLANT)
    (root / rel).unlink()
    (root / rel).symlink_to(target)


def main():
    base = Path(tempfile.mkdtemp(prefix="l3r9-p1-", dir=os.environ.get("PROBE_TMP")))
    root, outside = base / "clone", base / "outside"
    outside.mkdir()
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

        for n, rel, flag in ((1, "haruspex/organisms.py", False), (2, "haruspex/organisms.py", True), (3, "haruspex/reader.py", True),
                             (4, "harness/level3_criteria.py", False), (5, "harness/rescale.py", False)):
            reset(root, reg, ["haruspex/organisms.py", "haruspex/reader.py"])
            symlink_out(root, outside, rel)
            if flag:
                git(root, "update-index", "--assume-unchanged", rel)
            results[f"{n}_symlink_out_{rel.replace('/', '_')}{'_assume_unchanged' if flag else ''}"] = run_steps(root)

        reset(root, reg, ["haruspex/organisms.py", "haruspex/reader.py"])
        (root / "dev").mkdir(exist_ok=True)
        inside = root / "dev" / "organisms.py"
        inside.write_text((root / "haruspex" / "organisms.py").read_text() + PLANT)
        (root / "haruspex" / "organisms.py").unlink()
        (root / "haruspex" / "organisms.py").symlink_to(inside)
        results["6_symlink_inside_the_repository"] = run_steps(root)

        reset(root, reg)
        venv = base  # the clone's parent: sys.prefix becomes an ancestor of the repository
        subprocess.run([PY, "-m", "venv", "--without-pip", str(venv)], check=True)
        site = subprocess.run([PY, "-c", "import sysconfig; print(sysconfig.get_paths()['purelib'])"], capture_output=True, text=True, check=True).stdout.strip()
        mine = subprocess.run([str(venv / "bin" / "python"), "-c", "import sysconfig; print(sysconfig.get_paths()['purelib'])"], capture_output=True, text=True, check=True).stdout.strip()
        Path(mine, "checkout.pth").write_text(str(Path(site).resolve()) + "\n")
        org = root / "haruspex" / "organisms.py"
        org.write_text(org.read_text() + PLANT)
        prefix = subprocess.run([str(venv / "bin" / "python"), "-c", "import sys; print(sys.prefix)"], capture_output=True, text=True, check=True).stdout.strip()
        results["7_interpreter_prefix_above_the_repository_and_an_edit_in_place"] = {"prefix_is_an_ancestor_of_the_clone": root.resolve().is_relative_to(Path(prefix).resolve()), **run_steps(root, str(venv / "bin" / "python"))}
    finally:
        shutil.rmtree(base, ignore_errors=True)
    results["clone_deleted"] = not base.exists()
    text = json.dumps(results, indent=1).replace(str(base), "<tmp>")
    (HERE / "p1_symlink_guard.json").write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
