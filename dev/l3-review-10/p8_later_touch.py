"""Probe 8 (review 10): a commit after the registration that touches a frozen file, then reverted at
once, as a slip by any session on main would be.

In a temporary sparse clone at V1 = eef071a, registered by `tools/register.py` (deleted at the end):
  a. a commit adds one comment line to `harness/freeze.py`, and the next commit reverts it, so the
     checkout holds V1's registered content again;
  b. the same for `haruspex/provenance.py`, a file every step loads (in PLANTER_FILES and
     READER_FILES);
  c. the same for `harness/freeze.py`, but on a branch forked from the registering commit and merged
     into main with its revert (`--no-ff`), the way a session's topic branch arrives.
After each, `freeze.problems` (as `tools/register.py` calls it) and the real E-028 `--seed` step (a
seed is present, so "the seed exists" means the freeze check passed).
"""

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[1]
PY = str(SRC / ".venv" / "bin" / "python")
AT = "eef071a5c6489aefc43d1336658e007648f278aa"
SPARSE = ["/.gitignore", "/harness/", "/haruspex/", "/experiments/E-001-substrate/run.py", "/experiments/E-010-s1test/run.py",
          "/experiments/E-013-s2-read/run.py", "/experiments/E-028-s3-plant/run.py", "/experiments/E-029-s3-read/run.py",
          "/research/prereg/PR-008-level3.md", "/tools/"]
ID = {"GIT_AUTHOR_NAME": "probe", "GIT_AUTHOR_EMAIL": "probe@example.invalid", "GIT_COMMITTER_NAME": "probe", "GIT_COMMITTER_EMAIL": "probe@example.invalid"}
CHECK = "import sys, json; sys.path.insert(0, '.'); from harness import freeze; print(json.dumps(freeze.problems(freeze.ROOT, %r, start=[])))" % AT


def git(root, *a):
    return subprocess.run(["git", *a], cwd=root, capture_output=True, text=True, check=True, env={**os.environ, **ID}).stdout.strip()


def look(root):
    p = subprocess.run([PY, "-c", CHECK], cwd=root, capture_output=True, text=True)
    env = {"PATH": "/usr/bin:/bin", "OMP_NUM_THREADS": "1", "HOME": os.environ.get("HOME", "/tmp")}
    s = subprocess.run([PY, "experiments/E-028-s3-plant/run.py", "--seed"], cwd=root, capture_output=True, text=True, env=env)
    last = (s.stdout + s.stderr).strip().splitlines()[-1]
    return {"tree_as_registered": git(root, "diff", "--name-only", "REG", "HEAD", "--", "harness", "haruspex") == "", "problems": json.loads(p.stdout) if p.returncode == 0 else p.stderr[-300:], "E-028 --seed": {"passed_the_freeze_check": "the seed exists" in last, "last_line": last[-300:]}}


def touch_and_revert(root, rel):
    f = root / rel
    f.write_text(f.read_text().replace('"""', '"""  # a typo fixed', 1) if rel.endswith("freeze.py") else f.read_text() + "# a comment\n")
    git(root, "commit", "-q", "-am", f"a slip in {rel}")
    git(root, "revert", "--no-edit", "HEAD")


def main():
    base = Path(tempfile.mkdtemp(prefix="l3r10-p8-", dir=os.environ.get("PROBE_TMP")))
    root = base / "clone"
    res = {}
    try:
        subprocess.run(["git", "clone", "-q", "--shared", "--no-checkout", str(SRC), str(root)], check=True)
        git(root, "sparse-checkout", "set", "--no-cone", *SPARSE)
        git(root, "checkout", "-q", "-B", "main", AT)
        r = subprocess.run([PY, "tools/register.py", AT], cwd=root, capture_output=True, text=True, env={**os.environ, **ID})
        git(root, "tag", "REG")
        (root / "blind/s3/secret").mkdir(parents=True)
        (root / "blind/s3/secret/seed.hex").write_text("00" * 32 + "\n")
        res["registered"] = {"exit": r.returncode, **look(root)}

        touch_and_revert(root, "harness/freeze.py")
        res["a_freeze_touched_and_reverted"] = look(root)
        git(root, "reset", "-q", "--hard", "REG")

        touch_and_revert(root, "haruspex/provenance.py")
        res["b_provenance_touched_and_reverted"] = look(root)
        git(root, "reset", "-q", "--hard", "REG")

        git(root, "checkout", "-q", "-b", "topic")
        touch_and_revert(root, "harness/freeze.py")
        git(root, "checkout", "-q", "main")
        git(root, "merge", "-q", "--no-ff", "--no-edit", "topic")
        res["c_freeze_touched_and_reverted_on_a_branch_merged_in"] = look(root)
    finally:
        shutil.rmtree(base, ignore_errors=True)
    res["clone_deleted"] = not base.exists()
    text = json.dumps(res, indent=1).replace(str(base), "<tmp>").replace(str(SRC), "<repo>")
    (HERE / "p8_later_touch.json").write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
