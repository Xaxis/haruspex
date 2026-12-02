"""Twelfth review, probe 3: honest layouts the import guard and the registering tool can meet.

A clone of branch l3-draft14 (`git clone --shared`) gets an empty V1 commit under a test identity
and is registered with the real `tools/register.py`. Then:

- the step scripts' start-up (the freeze from source, the guard, every import, the experiments loaded
  by path) is run as a step runs, with `--help` so that nothing else happens, under four layouts: an
  interpreter outside the clone; a `.venv` inside the clone that is a symbolic link to the shared
  environment (this project's worktrees); a `.venv` inside the clone whose site-packages folder is a
  link; and the clone reached through a linked parent folder. A refused import ends start-up with
  "refused by the freeze".
- `tools/register.py` after a commit whose check finds a problem while another git takes the index:
  what it reports, what state it leaves, and what running it again says (the eleventh review's m-2,
  on the path after the commit).

Output: p3_layouts.json.

    .venv/bin/python dev/l3-review-12/p3_layouts.py
"""

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TMP = Path(tempfile.mkdtemp(prefix="r12-p3-"))
A = TMP / "a"
GITCONFIG = TMP / "gitconfig"
WHO = {"GIT_AUTHOR_NAME": "Probe", "GIT_AUTHOR_EMAIL": "probe@example.invalid", "GIT_COMMITTER_NAME": "Probe", "GIT_COMMITTER_EMAIL": "probe@example.invalid"}
ENV = {**{k: v for k, v in os.environ.items() if not k.startswith("GIT_")}, "GIT_CONFIG_GLOBAL": str(GITCONFIG), "GIT_CONFIG_NOSYSTEM": "1", **WHO}
os.environ.update({k: v for k, v in ENV.items() if k.startswith("GIT_")})
VENV = Path(os.path.realpath(ROOT / ".venv"))  # the shared environment this worktree links to


def clean(s: str) -> str:
    return s.replace(str(TMP), "<tmp>").replace(str(VENV), "<venv>").replace(str(ROOT), "<repo>").replace(str(Path.home()), "<home>")


def g(cwd, *args, check=True):
    r = subprocess.run(["git", *args], cwd=cwd, env=ENV, capture_output=True, text=True)
    if check and r.returncode:
        raise RuntimeError(clean(f"git {' '.join(args)}: {r.stderr}"))
    return r.stdout.strip()


def start(python: str, script: Path, cwd: Path) -> dict:
    r = subprocess.run([python, str(script), "--help"], cwd=cwd, env={**ENV, "PYTHONPYCACHEPREFIX": str(TMP / "pyc")}, capture_output=True, text=True)
    text = clean(r.stdout + r.stderr)
    return {"started": r.returncode == 0 and "usage:" in text, "refused": [ln for ln in text.splitlines() if "refused" in ln or "Error" in ln][:3]}


def main():
    t0, c0 = time.time(), time.process_time()
    res: dict = {}
    try:
        GITCONFIG.write_text("")
        g(TMP, "clone", "-q", "--shared", "--single-branch", "--branch", "l3-draft14", str(ROOT), str(A))
        subprocess.run(["sh", "tools/install-hooks.sh"], cwd=A, env=ENV, check=True, capture_output=True)
        g(A, "commit", "-q", "--allow-empty", "-m", "V1 for the probe")
        v1 = g(A, "rev-parse", "HEAD")
        r = subprocess.run([sys.executable, "tools/register.py", v1], cwd=A, env=ENV, capture_output=True, text=True)
        res["registered"] = r.returncode == 0
        steps = {"E-028": "experiments/E-028-s3-plant/run.py", "E-029": "experiments/E-029-s3-read/run.py"}
        layouts = {}
        layouts["interpreter_outside_the_clone"] = {k: start(str(VENV / "bin" / "python"), A / s, A) for k, s in steps.items()}
        (A / ".venv").symlink_to(VENV)
        layouts["dot_venv_a_link_to_the_shared_environment"] = {k: start(str(A / ".venv" / "bin" / "python"), A / s, A) for k, s in steps.items()}
        (A / ".venv").unlink()
        lib = A / ".venv" / "lib" / "python3.13"
        subprocess.run([str(VENV / "bin" / "python"), "-m", "venv", "--without-pip", str(A / ".venv")], check=True, env=ENV, capture_output=True)
        shutil.rmtree(lib / "site-packages")
        (lib / "site-packages").symlink_to(VENV / "lib" / "python3.13" / "site-packages")
        layouts["dot_venv_whose_site_packages_is_a_link"] = {k: start(str(A / ".venv" / "bin" / "python"), A / s, A) for k, s in steps.items()}
        shutil.rmtree(A / ".venv")
        (A / ".venv").symlink_to(VENV)
        (TMP / "via").symlink_to(TMP)
        via = TMP / "via" / "a"
        layouts["clone_reached_through_a_linked_folder"] = {k: start(str(via / ".venv" / "bin" / "python"), via / s, via) for k, s in steps.items()}
        (A / ".venv").unlink()
        res["layouts"] = layouts
        res["status_clean_after"] = g(A, "status", "--porcelain") == ""

        # register.py: the commit made, its check finds a problem, and another git takes the index
        # before the tool can reset (simulated by the check itself creating index.lock).
        b = TMP / "b"
        g(TMP, "clone", "-q", "--shared", "--single-branch", "--branch", "l3-draft14", str(ROOT), str(b))
        subprocess.run(["sh", "tools/install-hooks.sh"], cwd=b, env=ENV, check=True, capture_output=True)
        g(b, "commit", "-q", "--allow-empty", "-m", "V1 for the probe")
        v1b = g(b, "rev-parse", "HEAD")
        spec = importlib.util.spec_from_file_location("register_probe", b / "tools" / "register.py")
        tool = importlib.util.module_from_spec(spec)
        sys.path.insert(0, str(b))
        spec.loader.exec_module(tool)

        def problems_then_lock(root, v1, start=None):
            (root / ".git" / "index.lock").write_text("")
            return ["a problem the freeze's check found after the commit"]

        tool.freeze.problems = problems_then_lock
        out = tool.register(b, v1b)
        (b / ".git" / "index.lock").unlink()
        head = g(b, "rev-parse", "HEAD")
        state = {"reported": [clean(x) for x in out], "head_is_v1": head == v1b, "head_sets_v1": tool.freeze.registering_commit(b, v1b) == head,
                 "working_tree_status": g(b, "status", "--porcelain").splitlines()}
        r = subprocess.run([sys.executable, "tools/register.py", v1b], cwd=b, env=ENV, capture_output=True, text=True)
        state["run_again"] = clean(r.stdout + r.stderr).strip().splitlines()[-1:]
        res["register_after_commit_with_index_taken"] = state
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    res["cpu"] = {"wall_seconds": round(time.time() - t0, 1), "process_cpu_seconds": round(time.process_time() - c0, 1)}
    (Path(__file__).parent / "p3_layouts.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1)[:4000])


if __name__ == "__main__":
    main()
