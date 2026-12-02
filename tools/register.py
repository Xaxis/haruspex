#!/usr/bin/env python3
"""Make the commit that registers PR-008, as `harness/freeze.py` requires it, and check it before
anything is pushed. Once pushed, a slip in that commit can never be undone: a second commit that
sets V1 is refused, so Level 3 could not run in the repository (the ninth review's S4).

    .venv/bin/python tools/register.py V1     in a full clone whose HEAD is V1; commits, pushes nothing

The commit is V1's child. It turns harness/freeze.py's line `V1 = None` into exactly
`V1 = "<V1>"`, sets PR-008's status to registered, with any edit of PR-008's text made in the
checkout beforehand, and changes nothing else. It is made under git's identity (user.name and
user.email, or GIT_AUTHOR_* and GIT_COMMITTER_* in the environment). Then the freeze's check runs on
the result. If anything is wrong, before the commit (a cut history, the public-record check, a
hook's refusal) or after it (the freeze's check), nothing stays committed or staged and both files
are put back as they were (the tenth review's m-1), which is safe because nothing was pushed.

Registering makes the ladder's Level 3, as it stands at V1, v1: V1 holds it in its final text, and
this commit changes nothing but the two files above (the tenth review's m-2).
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from harness import freeze  # noqa: E402

DRAFT, REGISTERED = 'status = "draft"', 'status = "registered"'
MESSAGE = """Register PR-008: freeze Level 3 at {short}

V1 is {v1}. This commit, made and checked by tools/register.py, is V1's child: it sets
harness/freeze.py's V1 line and PR-008's status, and changes nothing else."""


def register(root: Path, v1: str) -> list[str]:
    """Make the registering commit in root and check it; return what is wrong, empty when nothing
    is. On any problem nothing stays committed or staged, and both files are as they were."""
    if freeze.git(root, "rev-parse", "HEAD").stdout.strip() != v1:
        return [f"HEAD is not V1: run this in a clone whose HEAD is {v1}"]
    cut = freeze.cut(root)
    if cut:
        return cut
    changed = {ln[3:] for ln in freeze.git(root, "status", "--porcelain", "--untracked-files=no").stdout.splitlines()} - {freeze.PREREG}
    if changed:
        return [f"the checkout has changes besides PR-008's text: {sorted(changed)}"]
    want = freeze.frozen(root, v1, freeze.ME)
    if want is None:
        return [f"V1's {freeze.ME} has no line V1 = None to set"]
    pr = root / freeze.PREREG
    text = pr.read_text()
    if text.split("+++")[1].count(DRAFT) != 1:
        return [f"PR-008's front matter has no {DRAFT} line to set"]
    freeze.identity(root)
    me = (root / freeze.ME).read_bytes()

    def restore(out: list[str]) -> list[str]:
        if freeze.git(root, "rev-parse", "HEAD").stdout.strip() != v1:
            freeze.git(root, "reset", "-q", "--soft", v1)
        freeze.git(root, "reset", "-q", "--", freeze.ME, freeze.PREREG)
        (root / freeze.ME).write_bytes(me)
        pr.write_text(text)
        return out

    try:
        (root / freeze.ME).write_bytes(want)
        pr.write_text(text.replace(DRAFT, REGISTERED, 1))
        check = subprocess.run([sys.executable, str(root / "tools" / "check.py")], cwd=root, capture_output=True, text=True)
        if check.returncode:
            return restore([f"the public-record check fails: {check.stderr.strip()}"])
        r = freeze.git(root, "commit", "-q", "-m", MESSAGE.format(short=v1[:7], v1=v1), "--", freeze.ME, freeze.PREREG, check=False)
        if r.returncode:
            return restore([f"the commit was refused: {r.stderr.strip() or r.stdout.strip()}"])
        out = freeze.problems(root, v1, start=[])
    except BaseException:
        restore([])
        raise
    return restore(out) if out else out


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    problems = register(ROOT, sys.argv[1])
    if problems:
        raise SystemExit(f"not registered: {problems}")
    print("registered and checked; push this commit to main as it is")
