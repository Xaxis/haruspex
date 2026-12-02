"""Probe 4 (review 9): "the whole history" in a shallow repository.

`freeze.registration` refuses a repository with grafts (`info/grafts`), because grafts change which
commits `rev-list` reads. A shallow repository does the same through `.git/shallow`, and nothing
refuses it. In a temporary clone of this branch at 23998f0 (deleted at the end): V1 is registered by
its child R1; a later commit X on main sets the V1 line back to `None` (a visible commit, which no
check of main's content reads); a branch from X changes harness/s3.py (V1b) and registers V1b (R2),
and main moves forward to R2 (the merge of main into the branch is a no-op, since X is its base). Then `freeze.registration(V1b)` and `freeze.problems` in
the full clone, and in a shallow clone of it whose boundary is X (`git fetch --shallow-exclude`
leaves X's parents out; written here as such a fetch writes it). Commits are made with a test identity.
"""

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import sys

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[1]
sys.path.insert(0, str(SRC))
from harness import freeze  # noqa: E402

AT = "23998f04a5ad7c89ae938747cb45a5fafa95fca0"
ENV = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid"}


def git(root, *a):
    return subprocess.run(["git", *a], cwd=root, capture_output=True, text=True, check=True, env=ENV).stdout.strip()


def set_line(root, value):
    p = root / freeze.ME
    p.write_text("\n".join(value if ln.startswith("V1 = ") else ln for ln in p.read_text().split("\n")))


def status(root, value):
    p = root / freeze.PREREG
    t = p.read_text()
    p.write_text(t.replace('status = "registered"', f'status = "{value}"', 1).replace('status = "draft"', f'status = "{value}"', 1))


def main():
    base = Path(tempfile.mkdtemp(prefix="l3r9-p4-", dir=os.environ.get("PROBE_TMP")))
    out = {}
    try:
        full = base / "full"
        git(base, "clone", "-q", "--shared", "--no-checkout", str(SRC), str(full))
        git(full, "sparse-checkout", "set", "--no-cone", "/harness/", "/research/prereg/")
        git(full, "checkout", "-q", "-b", "main", AT)
        set_line(full, f'V1 = "{AT}"')
        status(full, "registered")
        git(full, "commit", "-q", "-am", "R1: register V1")
        set_line(full, "V1 = None  # set by the commit that registers PR-008, and only by it")
        status(full, "draft")
        git(full, "commit", "-q", "-am", "X: the V1 line set back")
        x = git(full, "rev-parse", "HEAD")
        git(full, "checkout", "-q", "-b", "side")
        s3 = full / "harness" / "s3.py"
        s3.write_text(s3.read_text() + "\n# changed after the freeze\n")
        git(full, "commit", "-q", "-am", "V1b: changed code")
        v1b = git(full, "rev-parse", "HEAD")
        set_line(full, f'V1 = "{v1b}"')
        status(full, "registered")
        git(full, "commit", "-q", "-am", "R2: register V1b")
        git(full, "merge", "-q", "-s", "ours", "--no-edit", "main")
        git(full, "branch", "-f", "main", "HEAD")
        out["full_clone"] = {"registration_v1b": freeze.registration(full, v1b), "problems_v1b": freeze.problems(full, v1b, start=[])}
        shallow = base / "shallow"
        git(base, "clone", "-q", "--shared", "--no-checkout", "-b", "main", str(full), str(shallow))
        git(shallow, "sparse-checkout", "set", "--no-cone", "/harness/", "/research/prereg/")
        git(shallow, "checkout", "-q", "main")
        Path(git(shallow, "rev-parse", "--absolute-git-dir"), "shallow").write_text(x + "\n")  # what a fetch with that boundary writes
        out["shallow_clone"] = {
            "is_shallow": git(shallow, "rev-parse", "--is-shallow-repository"),
            "grafts_file": Path(shallow, git(shallow, "rev-parse", "--git-path", "info/grafts")).exists(),
            "commits_in_history": len(freeze.history(shallow, freeze.ME)),
            "registration_v1b": freeze.registration(shallow, v1b),
            "problems_v1b": freeze.problems(shallow, v1b, start=[]),
        }
    finally:
        shutil.rmtree(base, ignore_errors=True)
    out["temporary_folder_deleted"] = not base.exists()
    (HERE / "p4_shallow.json").write_text(json.dumps(out, indent=1).replace(str(base), "<tmp>") + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
