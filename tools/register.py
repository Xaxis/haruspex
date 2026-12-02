#!/usr/bin/env python3
"""Make the commit that registers PR-008, as `harness/freeze.py` requires it, and check it before
anything is pushed. Once pushed, a slip in that commit can never be undone: a second commit that
sets V1 is refused, so Level 3 could not run in the repository (the ninth review's S4).

    .venv/bin/python tools/register.py V1     in a full clone whose HEAD is V1; commits, pushes nothing

The commit is V1's child. It turns harness/freeze.py's line `V1 = None` into exactly
`V1 = "<V1>"`, sets PR-008's status to registered, with any edit of PR-008's text made in the
checkout beforehand, and changes nothing else. It is made under git's identity (user.name and
user.email, or GIT_AUTHOR_* and GIT_COMMITTER_* in the environment). Then the freeze's check runs on
the result; if anything is wrong, the commit is undone, which is safe because it was never pushed.
"""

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
    is. Nothing is committed when a problem is found before the commit, and the commit is undone
    when one is found after it."""
    if freeze.git(root, "rev-parse", "HEAD").stdout.strip() != v1:
        return [f"HEAD is not V1: run this in a clone whose HEAD is {v1}"]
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
    (root / freeze.ME).write_bytes(want)
    pr.write_text(text.replace(DRAFT, REGISTERED, 1))
    freeze.git(root, "commit", "-q", "-m", MESSAGE.format(short=v1[:7], v1=v1), "--", freeze.ME, freeze.PREREG)
    out = freeze.problems(root, v1, start=[])
    if out:
        freeze.git(root, "reset", "-q", "--soft", v1)
    return out


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    problems = register(ROOT, sys.argv[1])
    if problems:
        raise SystemExit(f"not registered: {problems}")
    print("registered and checked; push this commit to main as it is")
