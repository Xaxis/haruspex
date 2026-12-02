"""Probe 4 (review 10): a partial clone, the sibling of the ninth review's S5 (a cut history).

A small repository is made with a local bare origin that allows filters. On main, C1 adds
`lock.json` (content X); a branch from before C1 adds `lock.json` with content Y; main merges that
branch keeping its own tree (the eighth review's Z1 shape: a second lock brought in by a merge).
Then `freeze.cut`, `freeze.held`, `freeze.once` and `freeze.ever` are read in
  1. a full clone;
  2. a partial clone (`--filter=blob:none`) that can reach its origin;
  3. the same partial clone once its origin cannot be reached (moved away), as on a machine
     offline or after the origin is gone.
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
sys.path.insert(0, str(SRC))
from harness import freeze  # noqa: E402

ID = {"GIT_AUTHOR_NAME": "probe", "GIT_AUTHOR_EMAIL": "probe@example.invalid", "GIT_COMMITTER_NAME": "probe", "GIT_COMMITTER_EMAIL": "probe@example.invalid"}


def git(root, *a, check=True):
    return subprocess.run(["git", *a], cwd=root, capture_output=True, text=True, check=check, env={**os.environ, **ID}).stdout.strip()


def read(root):
    out = {}
    for name, f in (("cut", lambda: freeze.cut(root)), ("held", lambda: freeze.held(root, "lock.json")), ("once", lambda: freeze.once(root, "lock.json")), ("ever_other", lambda: freeze.ever(root, "other.json"))):
        try:
            out[name] = f()
        except BaseException as e:  # noqa: BLE001
            out[name] = f"raised {type(e).__name__}: {str(e)[:200]}"
    try:
        h = freeze.history(root, "lock.json")
        out["contents_seen"] = len({b for _, b in h.values() if b})
    except BaseException as e:  # noqa: BLE001
        out["contents_seen"] = f"raised {type(e).__name__}"
    return out


def main():
    base = Path(tempfile.mkdtemp(prefix="l3r10-p4-", dir=os.environ.get("PROBE_TMP")))
    res = {}
    try:
        work, origin = base / "work", base / "origin.git"
        git(base, "init", "-q", "-b", "main", str(work))
        (work / "readme").write_text("x\n")
        (work / "other.json").write_text("{}\n")
        git(work, "add", ".")
        git(work, "commit", "-q", "-m", "c0")
        git(work, "rm", "-q", "other.json")
        git(work, "commit", "-q", "-m", "remove other.json")
        c0 = git(work, "rev-parse", "HEAD")
        (work / "lock.json").write_text('{"x": 1}\n')
        git(work, "add", "lock.json")
        git(work, "commit", "-q", "-m", "the lock")
        git(work, "checkout", "-q", "-b", "side", c0)
        (work / "lock.json").write_text('{"y": 2}\n')
        git(work, "add", "lock.json")
        git(work, "commit", "-q", "-m", "a second lock")
        git(work, "checkout", "-q", "main")
        git(work, "merge", "-q", "-s", "ours", "--no-edit", "side")
        git(base, "clone", "-q", "--bare", str(work), str(origin))
        git(origin, "config", "uploadpack.allowFilter", "true")
        git(origin, "config", "uploadpack.allowAnySHA1InWant", "true")

        full = base / "full"
        git(base, "clone", "-q", f"file://{origin}", str(full))
        res["1_full_clone"] = read(full)

        part = base / "partial"
        git(base, "clone", "-q", "--filter=blob:none", f"file://{origin}", str(part))
        res["2_partial_clone"] = {"promisor": git(part, "config", "--get", "remote.origin.promisor", check=False), **read(part)}

        part2 = base / "partial2"
        git(base, "clone", "-q", "--filter=blob:none", f"file://{origin}", str(part2))
        shutil.move(origin, base / "origin-moved")
        res["3_partial_clone_origin_unreachable"] = read(part2)
    finally:
        shutil.rmtree(base, ignore_errors=True)
    res["deleted"] = not base.exists()
    text = json.dumps(res, indent=1).replace(str(base), "<tmp>")
    (HERE / "p4_partial.json").write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
