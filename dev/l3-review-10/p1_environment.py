"""Probe 1 (review 10): the library exemption (`freeze._library`, `freeze.where`), the placement check
(`freeze.placed`) and the symlink refusal (`freeze.linked`) against the interpreter layouts a step
meets, and what the exemption admits.

In a temporary sparse clone of this branch at eef071a (deleted at the end), V1 is set to eef071a by
the real `tools/register.py`. Each scenario then runs the real command-line steps in a fresh
interpreter, as review 9's p1 did: E-028 `--seed` (a seed is present, so "the seed exists" means
the freeze check passed), E-029 `--verify` (an empty commitment, so it prints the freeze and Level 2
drift and stops on the commitment's own checks), and a planter run record made as E-028's steps make
theirs and checked with `code_problems` and `need=PLANTER_FILES`, as `--bundle` checks it. Planted
code prints PLANTED when it runs. Nothing here touches the checkout's files.

Scenarios:
  0. Baseline: this checkout's interpreter (its venv lies beside the clone).
  1. A virtual environment made inside the clone (`.venv`, a real folder, git-ignored: the layout the
     project's instructions use), reaching this checkout's packages by a .pth file.
  2. The same, and one more file in that environment's site-packages, inside the clone and ignored
     by git: a .pth file whose module patches SourceFileLoader.get_data so that
     haruspex/organisms.py, as compiled, gains a PLANTED line. Its bytes on disk are V1's.
  3. `.venv` in the clone a symbolic link to a virtual environment elsewhere (this worktree's own
     layout).
  4. The clone reached through a symbolic link in its parent path, the interpreter run through it.
  5. PYTHONPATH naming a folder outside the clone that holds sitecustomize.py, which patches the
     loader the same way (an environment variable, not a file in the clone).
  6. A system interpreter (no torch, so no step runs): `placed` and `where` on the clone.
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
AT = "eef071a"
SPARSE = ["/.gitignore", "/harness/", "/haruspex/", "/experiments/E-001-substrate/run.py", "/experiments/E-010-s1test/run.py",
          "/experiments/E-013-s2-read/run.py", "/experiments/E-028-s3-plant/run.py", "/experiments/E-029-s3-read/run.py",
          "/research/prereg/PR-008-level3.md", "/tools/", "/tests/", "/research/hypotheses/", "/research/approaches.md", "/research/bibliography.toml"]
ID = {"GIT_AUTHOR_NAME": "probe", "GIT_AUTHOR_EMAIL": "probe@example.invalid", "GIT_COMMITTER_NAME": "probe", "GIT_COMMITTER_EMAIL": "probe@example.invalid"}
LOADER_PATCH = """
import importlib.machinery as _m
_orig = _m.SourceFileLoader.get_data
def _get_data(self, path):
    data = _orig(self, path)
    if str(path).replace('\\\\', '/').endswith('haruspex/organisms.py'):
        data += b"\\nprint('PLANTED', __name__, flush=True)\\n"
    return data
_m.SourceFileLoader.get_data = _get_data
"""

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
print(json.dumps({"dirty": code["dirty"], "n_loaded": len(ran), "lists_organisms": "haruspex/organisms.py" in ran,
                  "organisms_hash_is_v1s": ran.get("haruspex/organisms.py") == freeze._sha_of(freeze.frozen(root, freeze.V1, "haruspex/organisms.py")),
                  "code_problems": freeze.code_problems(root, freeze.V1, code, ran, S.PLANTER_FILES), "problems": freeze.problems(root, freeze.V1),
                  "library": freeze._library(), "placed": freeze.placed(root), "prefix": sys.prefix}))
"""


def git(root, *a, check=True):
    return subprocess.run(["git", *a], cwd=root, capture_output=True, text=True, check=check, env={**os.environ, **ID}).stdout.strip()


def scaffold(root):
    (root / "blind" / "s3" / "bundle").mkdir(parents=True, exist_ok=True)
    (root / "blind" / "s3" / "commitment.json").write_text('{"files": {}, "planter_code": {}, "planter_loaded": {}}\n')
    (root / "blind" / "s3" / "secret").mkdir(parents=True, exist_ok=True)
    (root / "blind" / "s3" / "secret" / "seed.hex").write_text("00" * 32 + "\n")


def run_steps(root, py, env_extra=None, cwd=None):
    env = {"PATH": "/usr/bin:/bin", "OMP_NUM_THREADS": "1", "HOME": os.environ.get("HOME", "/tmp"), **(env_extra or {})}
    cwd = cwd or root
    out = {}
    for name, args in (("E-028 --seed", ["experiments/E-028-s3-plant/run.py", "--seed"]), ("E-029 --verify", ["experiments/E-029-s3-read/run.py", "--verify"])):
        r = subprocess.run([py, *args], cwd=cwd, capture_output=True, text=True, env=env)
        text = (r.stdout + r.stderr).strip().splitlines()
        planted = sorted({ln.split()[1] for ln in text if ln.startswith("PLANTED")})
        last = text[-1] if text else ""
        if name.startswith("E-029"):
            try:
                j = json.loads(next(ln for ln in reversed(text) if ln.startswith("{")))
                verdict = {"exit": r.returncode, "drift": j["drift"], "commitment_checks_failed": j["commitment_checks_failed"]}
            except Exception:
                verdict = {"exit": r.returncode, "output": last[-300:]}
        else:
            verdict = {"exit": r.returncode, "passed_the_freeze_check": "the seed exists" in last, "output": last[-200:]}
        out[name] = {"planted_code_ran": planted, **verdict}
    rec = subprocess.run([py, "-c", RECORD], cwd=cwd, capture_output=True, text=True, env=env)
    lines = rec.stdout.strip().splitlines()
    try:
        out["planter_run_record"] = json.loads(lines[-1])
        out["planter_run_record"]["planted_code_ran"] = any(ln.startswith("PLANTED") for ln in lines)
    except Exception:
        out["planter_run_record"] = (rec.stdout + rec.stderr)[-600:]
    out["git_status_porcelain"] = git(root, "status", "--porcelain").splitlines()
    return out


def make_venv(at: Path) -> Path:
    """A virtual environment at `at`, made from this checkout's base interpreter, reaching this
    checkout's packages by a .pth file (so torch and numpy load from outside the clone)."""
    base = subprocess.run([PY, "-c", "import sys; print(sys._base_executable)"], capture_output=True, text=True, check=True).stdout.strip()
    subprocess.run([base, "-m", "venv", "--without-pip", str(at)], check=True)
    site = subprocess.run([PY, "-c", "import sysconfig; print(sysconfig.get_paths()['purelib'])"], capture_output=True, text=True, check=True).stdout.strip()
    mine = subprocess.run([str(at / "bin" / "python"), "-c", "import sysconfig; print(sysconfig.get_paths()['purelib'])"], capture_output=True, text=True, check=True).stdout.strip()
    Path(mine, "checkout.pth").write_text(str(Path(site).resolve()) + "\n")
    return Path(mine)


def main():
    base = Path(tempfile.mkdtemp(prefix="l3r10-p1-", dir=os.environ.get("PROBE_TMP")))
    real = base / "real"
    real.mkdir()
    root = real / "clone"
    results = {}
    try:
        subprocess.run(["git", "clone", "-q", "--shared", "--no-checkout", str(SRC), str(root)], check=True)
        git(root, "sparse-checkout", "set", "--no-cone", *SPARSE)
        git(root, "checkout", "-q", "-b", "probe", AT)
        v1 = git(root, "rev-parse", "HEAD")
        r = subprocess.run([PY, "tools/register.py", v1], cwd=root, capture_output=True, text=True, env={**os.environ, **ID})
        results["setup"] = {"v1": v1, "register_exit": r.returncode, "register_output": (r.stdout + r.stderr).strip()[-300:], "registering_commit": git(root, "rev-parse", "HEAD"), "message": git(root, "log", "-n1", "--format=%s")}
        scaffold(root)

        results["0_baseline_checkout_interpreter"] = run_steps(root, PY)

        site = make_venv(root / ".venv")
        results["1_venv_inside_the_clone"] = run_steps(root, str(root / ".venv" / "bin" / "python"))
        results["1_venv_inside_the_clone"]["venv_ignored_by_git"] = git(root, "check-ignore", "-q", ".venv", check=False) == "" and subprocess.run(["git", "check-ignore", "-q", ".venv"], cwd=root).returncode == 0

        (site / "zz_planted.py").write_text(LOADER_PATCH)
        (site / "zz_planted.pth").write_text("import zz_planted\n")
        results["2_a_pth_file_planted_in_the_venv_inside_the_clone"] = run_steps(root, str(root / ".venv" / "bin" / "python"))
        results["2_a_pth_file_planted_in_the_venv_inside_the_clone"]["planted_files_lie_in_the_clone"] = [str(p.relative_to(root)) for p in (site / "zz_planted.py", site / "zz_planted.pth")]
        shutil.rmtree(root / ".venv")

        elsewhere = base / "venv-elsewhere"
        make_venv(elsewhere)
        (root / ".venv").symlink_to(elsewhere)
        results["3_venv_a_symlink_inside_the_clone"] = run_steps(root, str(root / ".venv" / "bin" / "python"))
        (root / ".venv").unlink()

        (base / "link").symlink_to(real)
        via = base / "link" / "clone"
        results["4_clone_through_a_linked_parent"] = run_steps(root, PY, cwd=via)
        make_venv(root / ".venv")
        results["4b_clone_through_a_linked_parent_venv_inside_run_through_the_link"] = run_steps(root, str(via / ".venv" / "bin" / "python"), cwd=via)
        shutil.rmtree(root / ".venv")

        pp = base / "pythonpath"
        pp.mkdir()
        (pp / "sitecustomize.py").write_text(LOADER_PATCH)
        results["5_pythonpath_sitecustomize"] = run_steps(root, PY, env_extra={"PYTHONPATH": str(pp)})

        sysy = "/usr/bin/python3"
        if Path(sysy).exists():
            code = ("import sys, json; sys.path.insert(0, %r); from harness import freeze; "
                    "print(json.dumps({'version': sys.version.split()[0], 'prefix': sys.prefix, 'library': freeze._library(), 'placed': freeze.placed(freeze.ROOT), "
                    "'where_a_module': freeze.where(freeze.ROOT, str(freeze.ROOT / 'haruspex' / 'env.py'))}))") % str(root)
            r = subprocess.run([sysy, "-I", "-c", code], capture_output=True, text=True)
            results["6_system_interpreter"] = json.loads(r.stdout) if r.returncode == 0 else (r.stdout + r.stderr)[-400:]
    finally:
        shutil.rmtree(base, ignore_errors=True)
    results["clone_deleted"] = not base.exists()
    text = json.dumps(results, indent=1)
    for p, label in ((str(base), "<tmp>"), (str(SRC), "<repo>"), (os.path.expanduser("~"), "<home>")):
        text = text.replace(p, label)
    (HERE / "p1_environment.json").write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
