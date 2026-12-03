#!/usr/bin/env python3
"""Make the commit that registers PR-008, as `harness/freeze.py` requires it, and check it before
anything is pushed. Once pushed, a slip in that commit can never be undone: a second commit that
sets V1 is refused, so Level 3 could not run in the repository (the ninth review's S4).

    .venv/bin/python tools/register.py V1     in a full clone whose HEAD is V1; commits, pushes nothing

The commit is V1's child. It turns harness/freeze.py's line `V1 = None` into exactly
`V1 = "<V1>"`, sets PR-008's status to registered, with any edit of PR-008's text made in the
checkout beforehand, and changes nothing else. It is made under git's identity (user.name and
user.email, or GIT_AUTHOR_* and GIT_COMMITTER_* in the environment), which must be V1's author:
every step then commits as the registering commit's author (the eleventh review's S-3). The clone
must have the repository's hooks (tools/install-hooks.sh), since its push of this commit is the
first that main's check judges. Then the freeze's check runs on the result. If anything is wrong,
before the commit (a cut history, the public-record check, a hook's refusal) or after it (the
freeze's check), nothing stays committed and both files are put back as they were (the tenth
review's m-1), which is safe because nothing was pushed; the files are written back first, so that
a reset another git blocks leaves them as they were (the eleventh review's m-2), and the resets
wait while another git holds the index (the twelfth review's m-1). A reset still blocked after the
wait may leave both files staged, and says how to unstage them (the thirteenth review's m-7).

Registering makes the ladder's Level 3, as it stands at V1, v1: V1 holds it in its final text, and
this commit changes nothing but the two files above (the tenth review's m-2).
"""

import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from harness import freeze  # noqa: E402

DRAFT, REGISTERED = 'status = "draft"', 'status = "registered"'
MESSAGE = """Register PR-008: freeze Level 3 at {short}

V1 is {v1}. This commit, made and checked by tools/register.py, is V1's child: it sets
harness/freeze.py's V1 line and PR-008's status, and changes nothing else."""


def register(root: Path, v1: str, tries: int = 120) -> list[str]:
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
    author = re.sub(r" \d+ [+-]\d{4}$", "", freeze.git(root, "var", "GIT_AUTHOR_IDENT").stdout.strip())
    if author != freeze.git(root, "log", "-n1", "--format=%an <%ae>", v1).stdout.strip():
        return ["git's author identity is not V1's author: every step commits as the registering commit's author, so register as V1's (set user.name and user.email, or GIT_AUTHOR_NAME and GIT_AUTHOR_EMAIL)"]
    hooks = Path(root, freeze.git(root, "rev-parse", "--git-path", "hooks").stdout.strip())
    for hook, source in (("pre-commit", "pre-commit"), ("pre-merge-commit", "pre-commit"), ("pre-push", "pre-push")):
        if not (hooks / hook).is_file() or (hooks / hook).read_bytes() != (root / "tools" / source).read_bytes() or not os.access(hooks / hook, os.X_OK):
            return [f"this clone lacks the repository's {hook} hook, or git would not run it (not executable): run sh tools/install-hooks.sh first"]
    me = (root / freeze.ME).read_bytes()

    def restore(out: list[str]) -> list[str]:
        (root / freeze.ME).write_bytes(me)
        pr.write_text(text)
        steps = [["reset", "-q", "--soft", v1]] if freeze.git(root, "rev-parse", "HEAD").stdout.strip() != v1 else []
        for args in [*steps, ["reset", "-q", "--", freeze.ME, freeze.PREREG]]:
            r = freeze.git(root, *args, check=False)
            for _ in range(tries - 1):  # another git may hold the index for a while (the twelfth review's m-1)
                if r.returncode == 0 or "index.lock" not in r.stderr:
                    break
                time.sleep(1)
                r = freeze.git(root, *args, check=False)
            if r.returncode:
                return out + [f"git {' '.join(args)} failed ({r.stderr.strip()}): the files are written back but may be staged; once no other git holds the index, run git reset -q {v1[:12]} -- {freeze.ME} {freeze.PREREG} and register again"]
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
    print("registered and checked; push this commit to main as it is. If main has moved since V1, merge it (git pull, never a rebase) and push the merge; the push check judges either")
