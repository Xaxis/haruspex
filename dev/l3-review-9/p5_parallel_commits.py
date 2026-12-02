"""Probe 5 (review 9): steps that commit themselves, run in parallel through the pool.

`commit_files` (experiments/E-029-s3-read/run.py:117-123) runs `git add -- paths` and then
`git commit -q --only -m message -- paths` in the shared checkout. PR-008 runs `--rerun` and
`--score` once per organism through the pool, which runs several jobs at once, and other sessions
commit in the same checkout. git takes the index lock for the whole commit, pre-commit hook included,
and a second command that needs it fails at once ("index.lock: File exists"). Here, in a temporary
repository (deleted at the end) whose pre-commit hook takes as long as this repository's own
(`tools/check.py`, 0.74 s on this machine), 8 processes each write a file and run exactly those two
commands as their step ends, started together; and 8 again started 0.5 s apart. Counted: how many
commits failed, leaving their file written and not committed (the state in which E-029 refuses to run
the step again: "exists"). Last, one step's commit while another session has a change staged.
"""

import json
import os
import shutil
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENV = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid"}


def git(root, *a, check=True):
    r = subprocess.run(["git", *a], cwd=root, capture_output=True, text=True, env=ENV)
    if check and r.returncode:
        raise RuntimeError(r.stderr)
    return r


def step(root, i, delay):
    time.sleep(delay)
    f = f"out/{i}.json"
    (root / f).write_text(json.dumps({"organism": i}) + "\n")
    a = git(root, "add", "--", f, check=False)
    c = git(root, "commit", "-q", "--only", "-m", f"step {i}", "--", f, check=False) if a.returncode == 0 else a
    return {"ok": c.returncode == 0, "error": c.stderr.strip().splitlines()[0].replace(str(root), "<repo>")[:120] if c.returncode else None}


def round_(root, spacing):
    with ThreadPoolExecutor(8) as ex:
        res = list(ex.map(lambda i: step(root, f"{spacing}-{i}", i * spacing), range(8)))
    committed = set(git(root, "log", "--format=%s").stdout.split("\n"))
    return {"failed": sum(not r["ok"] for r in res), "errors": sorted({r["error"] for r in res if r["error"]}),
            "written_not_committed": sum(1 for i in range(8) if (root / f"out/{spacing}-{i}.json").exists() and f"step {spacing}-{i}" not in committed)}


def main():
    base = Path(tempfile.mkdtemp(prefix="l3r9-p5-", dir=os.environ.get("PROBE_TMP")))
    root = base / "repo"
    out = {}
    try:
        root.mkdir()
        git(root, "init", "-q")
        (root / "out").mkdir()
        (root / "README").write_text("x\n")
        git(root, "add", "README")
        git(root, "commit", "-q", "-m", "start")
        hook = root / ".git" / "hooks" / "pre-commit"
        hook.write_text("#!/bin/sh\nsleep 0.74\n")
        hook.chmod(0o755)
        out["started_together"] = round_(root, 0.0)
        out["started_half_a_second_apart"] = round_(root, 0.5)
        (root / "README").write_text("another session's staged change\n")
        git(root, "add", "README")
        r = step(root, "staged", 0)
        out["with_another_sessions_change_staged"] = {"step_committed": r["ok"], "files_in_the_steps_commit": git(root, "show", "--name-only", "--format=", "HEAD").stdout.split(), "other_change_still_staged": git(root, "diff", "--cached", "--name-only").stdout.split()}
    finally:
        shutil.rmtree(base, ignore_errors=True)
    out["temporary_folder_deleted"] = not base.exists()
    (HERE / "p5_parallel_commits.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
