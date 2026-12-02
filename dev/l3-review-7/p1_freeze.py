"""Probe 1 (review 7): what Level 3's freeze check (`harness/freeze.py`) lets through, and what it
refuses that an honest run could meet.

In a temporary sparse clone of this branch at 11c6375 (deleted at the end), V1 is set to 11c6375 by a
registering commit made as PR-008 says (V1's child, the V1 line and PR-008's status only). Each
scenario then changes the clone, and the real command-line steps run in a fresh interpreter:
E-029's `--verify` (with an empty bundle and commitment, so that it reaches the freeze check and
prints it) and E-028's `--seed` (with a seed already present, so that it stops right after the
check: "the seed exists" means the check passed). A planted change prints PLANTED when it runs.
`code_version()` (the run record's `dirty` flag) and `freeze.code_problems` are read too.
Nothing here touches the worktree's tracked files.
"""

import importlib._bootstrap_external as BE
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
AT = "11c6375"
SPARSE = ["/.gitignore", "/harness/", "/haruspex/", "/experiments/E-001-substrate/run.py", "/experiments/E-010-s1test/run.py",
          "/experiments/E-013-s2-read/run.py", "/experiments/E-028-s3-plant/run.py", "/experiments/E-029-s3-read/run.py",
          "/research/prereg/PR-008-level3.md"]
ID = ["-c", "user.name=probe", "-c", "user.email=probe@example.invalid"]
PLANT = "\nprint('PLANTED', __name__, flush=True)\n"


def git(root, *a, check=True):
    return subprocess.run(["git", *ID, *a], cwd=root, capture_output=True, text=True, check=check).stdout.strip()


def commit(root, msg, *paths):
    git(root, "add", "-A", "--", *(paths or ["."]))
    git(root, "commit", "-q", "-m", msg)
    return git(root, "rev-parse", "HEAD")


def set_v1(root, value):
    p = root / "harness" / "freeze.py"
    p.write_text("\n".join((f'V1 = "{value}"' if value else "V1 = None  # set by the commit that registers PR-008, and only by it")
                           if ln.startswith("V1 = ") else ln for ln in p.read_text().split("\n")))


def set_status(root, status):
    p = root / "research" / "prereg" / "PR-008-level3.md"
    t = p.read_text()
    for s in ("draft", "registered"):
        t = t.replace(f'status = "{s}"', f'status = "{status}"', 1)
    p.write_text(t)


def scaffold(root):
    """Untracked, non-Python inputs the two commands need to reach their freeze check."""
    (root / "blind" / "s3" / "bundle").mkdir(parents=True, exist_ok=True)
    (root / "blind" / "s3" / "commitment.json").write_text('{"files": {}}\n')
    (root / "blind" / "s3" / "secret").mkdir(parents=True, exist_ok=True)
    (root / "blind" / "s3" / "secret" / "seed.hex").write_text("00" * 32 + "\n")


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
                verdict = {"drift": json.loads(last)["drift"]}
            except Exception:
                verdict = {"output": last[-300:]}
        else:
            verdict = {"passed_the_check": "the seed exists" in last, "output": last[-300:]}
        out[name] = {"planted_code_ran": planted, **verdict}
    cv = subprocess.run([PY, "-c", "import json; from haruspex.provenance import code_version; c = code_version(); print(json.dumps({'dirty': c['dirty'], 'dirty_files': c['dirty_files']}))"],
                        cwd=root, capture_output=True, text=True, env=env)
    out["code_version"] = json.loads(cv.stdout.strip().splitlines()[-1]) if cv.returncode == 0 else cv.stderr[-300:]
    return out


def code_problems(root, v1, commit_):
    r = subprocess.run([PY, "-c", f"import json; from pathlib import Path; from harness import freeze; print(json.dumps(freeze.code_problems(Path('.').resolve(), '{v1}', {{'commit': '{commit_}', 'dirty': False}})))"],
                       cwd=root, capture_output=True, text=True)
    return json.loads(r.stdout.strip().splitlines()[-1]) if r.returncode == 0 else r.stderr[-300:]


def reset(root, to):
    for f in ("harness/s3.py", "harness/level3_score.py"):
        git(root, "update-index", "--no-skip-worktree", "--no-assume-unchanged", f, check=False)
    attrs = root / ".git" / "info" / "attributes"
    if attrs.exists():
        attrs.unlink()
    git(root, "config", "--unset-all", "filter.probe.clean", check=False)
    git(root, "checkout", "-q", "-f", "probe")
    git(root, "reset", "-q", "--hard", to)
    git(root, "clean", "-fdqx", "--", "harness", "haruspex", "experiments")
    for d in root.rglob("__pycache__"):
        shutil.rmtree(d)
    scaffold(root)


def plant_pyc(root, rel):
    """A bytecode file for `rel` whose header carries the source's mtime and size, compiled from the
    source plus a PLANTED line: Python runs it instead of the source."""
    src = root / rel
    st = src.stat()
    code = compile(src.read_text() + PLANT, str(src), "exec")
    cache = Path(BE.cache_from_source(str(src)))
    cache.parent.mkdir(exist_ok=True)
    cache.write_bytes(BE._code_to_timestamp_pyc(code, int(st.st_mtime), st.st_size))
    return str(cache.relative_to(root))


def main():
    base = Path(tempfile.mkdtemp(prefix="l3r7-p1-", dir=os.environ.get("PROBE_TMP")))
    root = base / "clone"
    results = {}
    try:
        subprocess.run(["git", "clone", "-q", "--shared", "--no-checkout", str(SRC), str(root)], check=True)
        git(root, "sparse-checkout", "set", "--no-cone", *SPARSE)
        git(root, "checkout", "-q", "-b", "probe", AT)
        v1 = git(root, "rev-parse", "HEAD")
        set_v1(root, v1)
        set_status(root, "registered")
        reg = commit(root, "register")
        results["setup"] = {"v1": v1, "registering_commit": reg}

        reset(root, reg)
        results["0_baseline"] = run_steps(root)

        reset(root, reg)
        results["1_pyc_planted"] = {"pyc": plant_pyc(root, "harness/s3.py"), **run_steps(root)}

        for flag in ("skip-worktree", "assume-unchanged"):
            reset(root, reg)
            git(root, "update-index", f"--{flag}", "harness/s3.py")
            p = root / "harness" / "s3.py"
            p.write_text(p.read_text() + PLANT)
            results[f"2_{flag}"] = run_steps(root)

        reset(root, reg)
        original = base / "s3_original.py"
        shutil.copy(root / "harness" / "s3.py", original)
        (root / ".git" / "info").mkdir(exist_ok=True)
        (root / ".git" / "info" / "attributes").write_text("harness/s3.py filter=probe\n")
        git(root, "config", "filter.probe.clean", f"cat {original}")
        p = root / "harness" / "s3.py"
        p.write_text(p.read_text() + PLANT)
        results["3_clean_filter"] = run_steps(root)

        # A second registration before the commitment: change code, unset V1 and PR-008's status in one
        # commit, then register that commit as V1.
        reset(root, reg)
        p = root / "harness" / "s3.py"
        p.write_text(p.read_text() + PLANT)
        set_v1(root, None)
        set_status(root, "draft")
        v1b = commit(root, "change the code and unregister", "harness", "research")
        set_v1(root, v1b)
        set_status(root, "registered")
        commit(root, "register again", "harness", "research")
        results["4_second_registration"] = {"v1": v1b, "registrations_in_history": len(git(root, "log", "--format=%H", "-G", '^V1 = "', "--", "harness/freeze.py").split()), **run_steps(root)}

        # Merges an honest run may meet: the registered branch merged into a main that moved on.
        reset(root, reg)
        git(root, "checkout", "-q", "-b", "main2", v1)
        (root / "harness" / "README.notes").write_text("unrelated\n")
        commit(root, "unrelated work on main", "harness/README.notes")
        git(root, "merge", "-q", "--no-ff", "-m", "merge the registration", "probe")
        scaffold(root)
        results["5_registration_merged_into_moved_main"] = run_steps(root)
        git(root, "checkout", "-q", "-f", "probe")

        # A file no step loads, added under harness/ after V1: the steps pass, the record check does not.
        reset(root, reg)
        (root / "harness" / "later.py").write_text("X = 1\n")
        later = commit(root, "an unrelated harness module", "harness/later.py")
        results["6_unloaded_harness_file_after_v1"] = {**run_steps(root), "code_problems_of_a_run_record_at_this_commit": code_problems(root, v1, later)}

        reset(root, reg)
        p = root / "haruspex" / "rl.py"
        p.write_text(p.read_text() + "\n# a comment\n")
        later = commit(root, "a comment in haruspex/rl.py", "haruspex/rl.py")
        results["7_rl_comment_after_v1"] = {**run_steps(root), "code_problems_of_a_run_record_at_this_commit": code_problems(root, v1, later)}

        # What each step's check covers: the files loaded when it runs.
        reset(root, reg)
        results["8_files_each_step_checks"] = {}
        for step in ("experiments/E-028-s3-plant/run.py", "experiments/E-029-s3-read/run.py"):  # one interpreter per step
            cover = subprocess.run([PY, "-c", COVER, step], cwd=root, capture_output=True, text=True)
            results["8_files_each_step_checks"][step] = json.loads(cover.stdout.strip().splitlines()[-1]) if cover.returncode == 0 else cover.stderr[-500:]
    finally:
        shutil.rmtree(base, ignore_errors=True)
    results["clone_deleted"] = not base.exists()
    (HERE / "p1_freeze.json").write_text(json.dumps(results, indent=1) + "\n")
    print(json.dumps(results, indent=1))


# Emulate `python experiments/<step>/run.py` (the script as __main__ with an absolute __file__), then
# list freeze.loaded() and compare with freeze.CODE, which code_problems uses.
COVER = r"""
import json, sys, types
from pathlib import Path
root = Path('.').resolve()
step = sys.argv[1]
path = str(root / step)
m = types.ModuleType("__main__"); m.__file__ = path; m.__builtins__ = __builtins__
sys.modules["__main__"] = m; sys.argv = [path]
sys.path[:] = [str(Path(path).parent)] + [p for p in sys.path if p not in ("", str(root))]
exec(compile(open(path).read(), path, "exec"), m.__dict__)
from harness import freeze
files = freeze.loaded(root)
print(json.dumps({"n": len(files), "files": files, "outside_CODE": [f for f in files if not f.startswith(freeze.CODE)],
                  "lazy_targets_loaded": [x in sys.modules for x in ("haruspex.organisms", "haruspex.goals", "haruspex.env")]}))
"""

if __name__ == "__main__":
    main()
