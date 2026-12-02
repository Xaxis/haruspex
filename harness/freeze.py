"""Level 3's freeze (PR-008).

V1 is the commit that freezes Level 3's code. It is set below by the commit that registers PR-008,
which must be V1's child, must change nothing but this file's V1 line and PR-008's text, and must
be the only commit after V1 that touches this file. Every step of the planter (E-028) and the
reader (E-029) refuses to run unless that holds and every Python file the step has loaded from the
repository is tracked and unchanged since V1 (this file's V1 line excepted). Modules loaded by
path, as the experiments load each other, are found through the modules that hold them.
"""

import re
import subprocess
import sys
import tomllib
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
V1 = None  # set by the commit that registers PR-008, and only by it
ME = "harness/freeze.py"
PREREG = "research/prereg/PR-008-level3.md"
UNSET = re.compile(r"V1 = None\b")
# Where Level 3's steps load code from: a run record's commit must have these paths' Python files as at V1.
CODE = ("harness/", "haruspex/", "experiments/E-001-substrate/", "experiments/E-010-s1test/", "experiments/E-013-s2-read/", "experiments/E-028-s3-plant/", "experiments/E-029-s3-read/")


def git(root: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=check)


def front_matter(text: str) -> dict:
    return tomllib.loads(text.split("+++")[1])


def loaded(root: Path, start=None) -> list[str]:
    """Every Python file under root that this process has loaded, relative to root: the modules in
    sys.modules (or in start) and, recursively, every module a repository module holds as an
    attribute. The interpreter's own environment is left out, even where it sits inside the
    repository, and so are modules with no file on disk."""
    root = root.resolve()
    env = [Path(p).resolve() for p in {sys.prefix, sys.base_prefix, sys.exec_prefix}]
    seen, files = set(), set()
    todo = list((sys.modules if start is None else dict(enumerate(start))).values())
    while todo:
        m = todo.pop()
        if not isinstance(m, types.ModuleType) or id(m) in seen:
            continue
        seen.add(id(m))
        f = m.__dict__.get("__file__")
        if not isinstance(f, str) or not Path(f).is_absolute() or not Path(f).is_file():
            continue
        p = Path(f).resolve()
        if not p.is_relative_to(root) or any(p.is_relative_to(e) for e in env):
            continue
        files.add(p.relative_to(root).as_posix())
        todo.extend(v for v in m.__dict__.values() if type(v) is types.ModuleType)
    return sorted(files)


def _v1_line_only(root: Path, v1: str, rev: str | None = None) -> bool:
    """True iff this file at rev (the working tree when None) differs from V1 by its V1 line alone,
    set to exactly V1 = "<v1>"."""
    args = ["diff", "-U0", v1] + ([rev] if rev else []) + ["--", ME]
    lines = [ln for ln in git(root, *args).stdout.splitlines() if ln[:1] in "+-" and not ln.startswith(("+++", "---"))]
    removed = [ln[1:] for ln in lines if ln[0] == "-"]
    added = [ln[1:] for ln in lines if ln[0] == "+"]
    return len(removed) == 1 and UNSET.match(removed[0]) is not None and added == [f'V1 = "{v1}"']


def registration(root: Path, v1: str) -> list[str]:
    """What is wrong with V1 and its registration; empty when nothing is."""
    if not re.fullmatch(r"[0-9a-f]{40}", v1) or git(root, "cat-file", "-e", f"{v1}^{{commit}}", check=False).returncode:
        return [f"V1 {v1!r} is not a full commit hash in this repository"]
    out = []
    if git(root, "merge-base", "--is-ancestor", v1, "HEAD", check=False).returncode:
        out.append("V1 is not an ancestor of HEAD")
    if not any(UNSET.match(ln) for ln in git(root, "show", f"{v1}:{ME}").stdout.splitlines()):
        out.append("V1 was already set at V1")
    if front_matter(git(root, "show", f"{v1}:{PREREG}").stdout).get("status") == "registered":
        out.append("PR-008 was registered at V1")
    after = [ln.split() for ln in git(root, "log", "--format=%H %P", f"{v1}..HEAD", "--", ME).stdout.splitlines() if ln]
    if len(after) != 1:
        return out + [f"{len(after)} commits after V1 change {ME}; only the registering commit may"]
    reg, parents = after[0][0], after[0][1:]
    if parents != [v1]:
        out.append("the commit that sets V1 is not V1's child")
    if front_matter(git(root, "show", f"{reg}:{PREREG}").stdout).get("status") != "registered":
        out.append("the commit that sets V1 does not register PR-008")
    extra = set(git(root, "diff", "--name-only", v1, reg).stdout.split()) - {ME, PREREG}
    if extra:
        out.append(f"the registering commit changes more than {ME} and {PREREG}: {sorted(extra)}")
    if not _v1_line_only(root, v1, reg):
        out.append(f"the registering commit changes more of {ME} than its V1 line")
    return out


def registering_commit(root: Path, v1: str) -> str:
    return git(root, "log", "--format=%H", f"{v1}..HEAD", "--", ME).stdout.split()[-1]


def problems(root: Path = ROOT, v1: str | None = V1, start=None) -> list[str]:
    """Everything that differs from the frozen code and its registration; empty when nothing does."""
    if v1 is None:
        return ["V1 is not set: Level 3 is not frozen"]
    out = registration(root, v1)
    if out and "not a full commit" in out[0]:
        return out
    files = sorted(set(loaded(root, start)) | {ME})
    tracked = set(git(root, "ls-files", "-z", "--", *files).stdout.split("\0")) if files else set()
    out += [f"untracked: {f}" for f in files if f not in tracked]
    known = [f for f in files if f in tracked]
    changed = set(git(root, "diff", "--name-only", v1, "--", *known).stdout.split()) if known else set()
    if ME in changed and _v1_line_only(root, v1):
        changed.discard(ME)
    out += [f"changed since V1: {f}" for f in sorted(changed)]
    return out


def code_problems(root: Path, v1: str | None, code: dict) -> list[str]:
    """What is wrong with a run record's code: dirty, or Level 3's code at its commit not V1's."""
    if v1 is None:
        return ["V1 is not set: Level 3 is not frozen"]
    out = ["dirty"] if code.get("dirty") is not False else []
    commit = code.get("commit", "")
    if git(root, "cat-file", "-e", f"{commit}^{{commit}}", check=False).returncode:
        return out + [f"commit {commit!r} is not in this repository"]
    changed = set(git(root, "diff", "--name-only", v1, commit, "--", *(f"{d}*.py" for d in CODE)).stdout.split())
    if ME in changed and _v1_line_only(root, v1, commit):
        changed.discard(ME)
    return out + [f"changed since V1 at {commit[:12]}: {f}" for f in sorted(changed)]


def refuse(root: Path = ROOT, v1: str | None = V1) -> None:
    p = problems(root, v1)
    if p:
        raise SystemExit(f"the frozen code has changed: {p}")
