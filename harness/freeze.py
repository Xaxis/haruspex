"""Level 3's freeze (PR-008).

V1 is the commit that freezes Level 3's code. It is set below by the commit that registers PR-008,
which must be V1's child, must change nothing but this file's V1 line and PR-008's text, and must
be the only commit in the history that sets or unsets V1. Every step of the planter (E-028) and the
reader (E-029) refuses to run unless that holds and every Python file the step has loaded from the
repository holds, byte for byte, its content at V1 (this file with its V1 line set) and was compiled
from that source in this run, under the fresh bytecode directory the step's script names, never
from bytecode found on disk. Contents are compared with V1's objects directly, so git's index, its
flags, filters and replace refs play no part. Modules loaded by path, as the experiments load each
other, are found through the modules that hold them. Each step records the hash of every file it
loaded (`hashes`), and a run record is checked on those files (`code_problems`).
"""

import hashlib
import os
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


def git(root: Path, *args: str, check: bool = True, text: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=text, check=check, env={**os.environ, "GIT_NO_REPLACE_OBJECTS": "1"})


def front_matter(text: str) -> dict:
    return tomllib.loads(text.split("+++")[1])


def blob(root: Path, rev: str, path: str) -> bytes | None:
    """path's content in commit rev, from git's object store; None if rev has no such file."""
    r = git(root, "cat-file", "blob", f"{rev}:{path}", check=False, text=False)
    return r.stdout if r.returncode == 0 else None


def frozen(root: Path, v1: str, path: str) -> bytes | None:
    """path's content at V1, this file with its V1 line set to V1; None if V1 has no such file."""
    b = blob(root, v1, path)
    if b is None or path != ME:
        return b
    lines = b.decode().split("\n")
    unset = [i for i, ln in enumerate(lines) if UNSET.match(ln)]
    if len(unset) != 1:
        return None
    lines[unset[0]] = f'V1 = "{v1}"'
    return "\n".join(lines).encode()


def _modules(root: Path, start=None) -> dict[str, types.ModuleType]:
    """Every module under root that this process has loaded, by file relative to root: those in
    sys.modules (or in start) and, recursively, every module a repository module holds as an
    attribute. The interpreter's own environment is left out, even where it sits inside the
    repository, and so are modules with no file on disk."""
    root = root.resolve()
    env = [Path(p).resolve() for p in {sys.prefix, sys.base_prefix, sys.exec_prefix}]
    seen, found = set(), {}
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
        found.setdefault(p.relative_to(root).as_posix(), m)
        todo.extend(v for v in m.__dict__.values() if type(v) is types.ModuleType)
    return found


def loaded(root: Path, start=None) -> list[str]:
    return sorted(_modules(root, start))


def hashes(root: Path = ROOT, start=None) -> dict[str, str]:
    """SHA-256 of every loaded file and this one, as on disk now: what a step records it ran."""
    return {f: hashlib.sha256((root / f).read_bytes()).hexdigest() for f in sorted(set(loaded(root, start)) | {ME})}


def from_source(m: types.ModuleType) -> bool:
    """True iff the module's bytecode belongs under this run's bytecode directory, so that it was
    compiled from its source in this run: a script run as __main__ is always."""
    cached = m.__dict__.get("__cached__")
    if cached is None and m.__name__ == "__main__":
        return True
    prefix = sys.pycache_prefix
    return bool(prefix) and isinstance(cached, str) and Path(cached).resolve().is_relative_to(Path(prefix).resolve())


def registration(root: Path, v1: str) -> list[str]:
    """What is wrong with V1 and its registration; empty when nothing is."""
    if not re.fullmatch(r"[0-9a-f]{40}", v1) or git(root, "cat-file", "-e", f"{v1}^{{commit}}", check=False).returncode:
        return [f"V1 {v1!r} is not a full commit hash in this repository"]
    out = []
    if Path(root, git(root, "rev-parse", "--git-path", "info/grafts").stdout.strip()).exists():
        out.append("the repository has grafts")
    if git(root, "merge-base", "--is-ancestor", v1, "HEAD", check=False).returncode:
        out.append("V1 is not an ancestor of HEAD")
    if frozen(root, v1, ME) is None:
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
    if blob(root, reg, ME) != frozen(root, v1, ME):
        out.append(f"the registering commit changes more of {ME} than its V1 line")
    sets = git(root, "log", "--format=%H", "-G", '^V1 = "', "HEAD", "--", ME).stdout.split()
    if sets != [reg]:
        out.append(f"{len(sets)} commits in the history set or unset V1; only the registering commit may")
    return out


def registering_commit(root: Path, v1: str) -> str | None:
    """The first commit after V1 that changes this file: the registering commit, when registration
    holds; None when there is none."""
    return (git(root, "log", "--format=%H", f"{v1}..HEAD", "--", ME).stdout.split() or [None])[-1]


def problems(root: Path = ROOT, v1: str | None = V1, start=None) -> list[str]:
    """Everything that differs from the frozen code and its registration; empty when nothing does."""
    if v1 is None:
        return ["V1 is not set: Level 3 is not frozen"]
    out = registration(root, v1)
    if out and "not a full commit" in out[0]:
        return out
    mods = _modules(root, start)
    for f in sorted(set(mods) | {ME}):
        want, p = frozen(root, v1, f), root / f
        if want is None:
            out.append(f"not in V1: {f}")
        elif not p.is_file() or p.read_bytes() != want:
            out.append(f"changed since V1: {f}")
    out += [f"not compiled from source in this run: {f}" for f, m in sorted(mods.items()) if not from_source(m)]
    return out


def code_problems(root: Path, v1: str | None, code: dict, ran: dict | None) -> list[str]:
    """What is wrong with a run record: dirty, no list of the files its step loaded, or a loaded file
    whose recorded hash, or whose content at the record's commit, is not its content at V1."""
    if v1 is None:
        return ["V1 is not set: Level 3 is not frozen"]
    out = ["dirty"] if code.get("dirty") is not False else []
    commit = code.get("commit", "")
    if not isinstance(commit, str) or git(root, "cat-file", "-e", f"{commit}^{{commit}}", check=False).returncode:
        return out + [f"commit {commit!r} is not in this repository"]
    if not isinstance(ran, dict) or ME not in ran:
        return out + ["the record does not list the files its step loaded"]
    for f, h in sorted(ran.items()):
        want = frozen(root, v1, f)
        if want is None:
            out.append(f"not in V1: {f}")
        elif hashlib.sha256(want).hexdigest() != h:
            out.append(f"ran changed: {f}")
        elif blob(root, commit, f) != want:
            out.append(f"changed since V1 at {commit[:12]}: {f}")
    return out


def refuse(root: Path = ROOT, v1: str | None = V1) -> None:
    p = problems(root, v1)
    if p:
        raise SystemExit(f"the frozen code has changed: {p}")
