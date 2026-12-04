"""Level 3's freeze (PR-008).

V1 is the commit that freezes Level 3's code. It is set below by the commit that registers PR-008,
which must be V1's child, must change nothing but this file's V1 line and PR-008's text, and must
be the only commit in the history that sets V1. That commit turns the line `V1 = None` into exactly
`V1 = "<V1's 40 hexadecimal characters>"`; `tools/register.py` makes it and checks it before
anything is pushed. Every step of the planter (E-028) and the reader (E-029) refuses to run unless
that holds and every Python file the step has loaded from the repository holds, byte for byte, its
content at V1 (this file with its V1 line set), compared with V1's objects directly, so that git's
index, its flags, filters and replace refs play no part. A step run from the command line drops its
own folder from the import path, loads this file from its source by path, and puts `Guard` first
among Python's finders before it imports anything else from the repository; it loads the
experiments it uses by path through `load`, which checks them first. Every module Python would then
load from the repository must be a Python source file that V1 holds, as V1 holds it, at a path with
no symbolic link in it, or it is refused before it runs; the bytecode of every module is compiled in
the run, under a fresh bytecode directory the script names. A module is the repository's by where it
lies, not by what its path resolves to, unless it lies in the interpreter's library folders, and a
step refuses to run in a repository that lies inside the interpreter's environment (the ninth
review's B1). Each step records the hash of every file it loaded (`hashes`), and a run record is
checked on those files (`code_problems`). History is read in full (`history`): every parent of every
merge is followed, so no merge hides a commit from a check, and a shallow or grafted repository,
whose history is cut, is refused.

These checks find a file that differs from V1 among those a step loads: they prove which tracked
bytes were on disk when each was read, not what code ran. What runs before them in the step's own
process can defeat them: the step's script and this file, which load before the guard, and the
interpreter's start-up (`.pth` files and `sitecustomize` in its library folders, which in this
project's layout lie inside the checkout and are exempt, and the PYTHON* variables); so can a file
changed between the guard's read and the loader's, and changed back (the tenth review's S-1). The
second checker's rerun of the reading, from a fresh clone in a new environment, answers that for
the reading (L3.6); nothing reruns the planting (PR-008).
"""

import contextlib
import fcntl
import functools
import hashlib
import importlib.machinery
import importlib.util
import json
import os
import re
import subprocess
import sys
import sysconfig
import time
import tomllib
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# Set by the commit that registers PR-008, and only by it, to V1 = "<V1's hash>" (tools/register.py).
V1 = "83f60896743dd16aa4ef5becdfa619bba69a919c"
ME = "harness/freeze.py"
PREREG = "research/prereg/PR-008-level3.md"
UNSET = re.compile(r"V1 = None\b")
SET = re.compile(r'V1 = "')
GUARD = None  # the import guard, when a step run from the command line has installed it
LIBRARY = ("stdlib", "platstdlib", "purelib", "platlib")  # the interpreter's folders, as sysconfig names them


def git(root: Path, *args: str, check: bool = True, text: bool = True, input=None) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=text, check=check, input=input, env={**os.environ, "GIT_NO_REPLACE_OBJECTS": "1"})


def _under(p: str, folder: str) -> bool:
    return p == folder or p.startswith(folder.rstrip(os.sep) + os.sep)


@functools.cache
def _library() -> list[str]:
    paths = sysconfig.get_paths()
    return [os.path.abspath(paths[k]) for k in LIBRARY if paths.get(k)]


def where(root: Path, origin) -> str | None:
    """A module file's path relative to root if it lies in the repository, judged by where it lies,
    not by what it resolves to (a symbolic link to a file elsewhere lies in the repository); None
    if it lies outside, or in the interpreter's library folders, which are the environment's even
    where they sit inside the repository (provenance records the packages' versions)."""
    if not isinstance(origin, str):
        return None
    p, r = os.path.abspath(origin), os.path.abspath(root)
    if p == r or not _under(p, r) or any(_under(p, lib) for lib in _library()):
        return None
    return Path(os.path.relpath(p, r)).as_posix()


def linked(root: Path, rel: str) -> bool:
    """True iff rel, or a folder between it and root, is a symbolic link."""
    top, p = Path(os.path.abspath(root)), Path(os.path.abspath(root)) / rel
    while p != top and p != p.parent:
        if p.is_symlink():
            return True
        p = p.parent
    return False


def placed(root: Path) -> list[str]:
    """What is wrong with where the repository lies: inside the interpreter's prefixes or library
    folders, every module in it would count as the environment's."""
    here = {os.path.abspath(root), str(Path(root).resolve())}
    env = {os.path.abspath(p) for p in (sys.prefix, sys.base_prefix, sys.exec_prefix, *_library())}
    env |= {str(Path(p).resolve()) for p in env}
    return ["the repository lies inside the interpreter's environment"] if any(_under(h, e) for h in here for e in env) else []


def cut(root: Path) -> list[str]:
    """Why the repository's history may be incomplete: grafts or a shallow clone make git read a cut
    history as whole (the ninth review's S5)."""
    out = []
    if Path(root, git(root, "rev-parse", "--git-path", "info/grafts").stdout.strip()).exists():
        out.append("the repository has grafts")
    if git(root, "rev-parse", "--is-shallow-repository").stdout.strip() == "true":
        out.append("the repository is shallow: fetch its whole history (git fetch --unshallow)")
    return out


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


def history(root: Path, path: str, rev: str = "HEAD") -> dict[str, tuple[list[str], str | None]]:
    """Every commit in rev's history, every parent of every merge followed (git log's simplification
    of a path's history would hide one side of a merge): its parents, and the id of path's blob in
    it, None where it holds no such file. A repository whose history is cut is refused (`cut`)."""
    c = cut(root)
    if c:
        raise SystemExit(f"the history cannot be read whole: {c}")
    rows = [ln.split() for ln in git(root, "rev-list", "--parents", rev).stdout.splitlines() if ln]
    found = git(root, "cat-file", "--batch-check=%(objectname) %(objecttype)", input="".join(f"{r[0]}:{path}\n" for r in rows)).stdout.splitlines()
    return {r[0]: (r[1:], f.split()[0] if f.endswith(" blob") else None) for r, f in zip(rows, found, strict=True)}


def adds(h: dict, held) -> list[str]:
    """The commits in history h that hold what `held` accepts (a blob id) while none of their
    parents does."""
    return sorted(c for c, (ps, b) in h.items() if held(b) and not any(held(h[p][1]) for p in ps if p in h))


def held(root: Path, path: str, rev: str = "HEAD") -> list[str]:
    """The commits that added path, if in rev's whole history path has held one content only, no
    merge added it, no commit removed it, and rev still holds it; empty otherwise. A file removed
    and brought back is added twice, which no step can tell from a second making (the thirteenth
    review's S-2)."""
    h = history(root, path, rev)
    blobs = {b for _, b in h.values() if b}
    head = h.get(git(root, "rev-parse", rev).stdout.strip())
    if len(blobs) != 1 or head is None or head[1] is None:
        return []
    if any(b is None and any(h[p][1] for p in ps if p in h) for ps, b in h.values()):
        return []
    (b,) = blobs
    added = adds(h, lambda x: x == b)
    return added if all(len(h[c][0]) <= 1 for c in added) else []


def once(root: Path, path: str, rev: str = "HEAD") -> str | None:
    """The commit that added path, if in rev's whole history path has held one content only, added
    by exactly one commit, not a merge, and rev still holds it; None otherwise. A second commit of the
    file, on a branch that a merge brings in, is a second commit that adds it; a different content
    is a second content."""
    added = held(root, path, rev)
    return added[0] if len(added) == 1 else None


def recorded(root: Path, path: str, record: str, rev: str = "HEAD") -> list[str]:
    """`held`'s commits for path, if each of them also commits the run record beside it, holding it
    as none of its parents does, completed and naming the SHA-256 of the output that commit holds;
    empty otherwise. A step commits its output with its record, so an output committed without one
    can never be made (the thirteenth review's S-2, the fourteenth's m-1)."""
    added = held(root, path, rev)
    for c in added:
        mine = blob(root, c, record)
        parents = git(root, "rev-list", "--parents", "-n1", c).stdout.split()[1:]
        if mine is None or any(blob(root, p, record) == mine for p in parents):
            return []
        try:
            r = json.loads(mine)
        except ValueError:
            return []
        if not isinstance(r, dict) or r.get("status") != "completed" or r.get("output_sha256") != hashlib.sha256(blob(root, c, path) or b"").hexdigest():
            return []
    return added


def ever(root: Path, path: str, rev: str = "HEAD") -> bool:
    """True iff any commit in rev's whole history holds path."""
    return any(b for _, b in history(root, path, rev).values())


def _modules(root: Path, start=None) -> dict[str, types.ModuleType]:
    """Every module in the repository that this process has loaded, by file relative to root
    (`where`): those in sys.modules (or in start) and, recursively, every module a repository module
    holds as an attribute, as the experiments hold those they load by path."""
    seen, found = set(), {}
    todo = list((sys.modules if start is None else dict(enumerate(start))).values())
    while todo:
        m = todo.pop()
        if not isinstance(m, types.ModuleType) or id(m) in seen:
            continue
        seen.add(id(m))
        rel = where(root, m.__dict__.get("__file__"))
        if rel is None:
            continue
        found.setdefault(rel, m)
        todo.extend(v for v in m.__dict__.values() if type(v) is types.ModuleType)
    return found


def loaded(root: Path, start=None) -> list[str]:
    return sorted(_modules(root, start))


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else "missing"


def hashes(root: Path = ROOT, start=None) -> dict[str, str]:
    """SHA-256 of every loaded file and this one, as on disk now: what a step records it ran."""
    return {f: _sha(root / f) for f in sorted(set(loaded(root, start)) | {ME})}


def from_source(m: types.ModuleType) -> bool:
    """True iff the module's bytecode belongs under this run's bytecode directory, so that it was
    compiled from its source in this run: a script run as __main__ is always."""
    cached = m.__dict__.get("__cached__")
    if cached is None and m.__name__ == "__main__":
        return True
    prefix = sys.pycache_prefix
    return bool(prefix) and isinstance(cached, str) and Path(cached).resolve().is_relative_to(Path(prefix).resolve())


def _settings(root: Path, rev: str = "HEAD") -> tuple[dict, dict[str, bytes]]:
    """This file's history in rev's, and the content of each version of it that sets V1."""
    h = history(root, ME, rev)
    contents = {b: git(root, "cat-file", "blob", b, text=False).stdout for b in {b for _, b in h.values() if b}}
    return h, {b: c for b, c in contents.items() if any(SET.match(ln) for ln in c.decode(errors="replace").split("\n"))}


def registration(root: Path, v1: str, rev: str = "HEAD") -> list[str]:
    """What is wrong with V1 and its registration; empty when nothing is. rev's whole history is
    read (HEAD's for a step; the commit being pushed to main for the guard in `tools/check.py`, which
    runs V1's own copy of this function, the eleventh review's B-1): exactly one commit in it sets
    V1, V1's child, and every commit that holds a version of this file setting V1 holds V1's content
    with that line set."""
    if not re.fullmatch(r"[0-9a-f]{40}", v1) or git(root, "cat-file", "-e", f"{v1}^{{commit}}", check=False).returncode:
        return [f"V1 {v1!r} is not a full commit hash in this repository"]
    out = cut(root)
    if out:
        return out
    if git(root, "merge-base", "--is-ancestor", v1, rev, check=False).returncode:
        out.append(f"V1 is not an ancestor of {rev}")
    want = frozen(root, v1, ME)
    if want is None:
        out.append("V1 was already set at V1")
    if front_matter(git(root, "show", f"{v1}:{PREREG}").stdout).get("status") == "registered":
        out.append("PR-008 was registered at V1")
    h, setting = _settings(root, rev)
    if any(c != want for c in setting.values()):
        out.append(f"a commit in the history sets V1 otherwise than to V1 with V1's {ME}")
    regs = adds(h, lambda b: b in setting)
    if len(regs) != 1:
        return out + [f"{len(regs)} commits in the history set V1; only the registering commit may"]
    reg, parents = regs[0], h[regs[0]][0]
    if parents != [v1]:
        out.append("the commit that sets V1 is not V1's child")
    if front_matter(git(root, "show", f"{reg}:{PREREG}").stdout).get("status") != "registered":
        out.append("the commit that sets V1 does not register PR-008")
    extra = set(git(root, "diff", "--name-only", v1, reg).stdout.split()) - {ME, PREREG}
    if extra:
        out.append(f"the registering commit changes more than {ME} and {PREREG}: {sorted(extra)}")
    at_v1 = h[v1][1] if v1 in h else None
    later = git(root, "rev-list", "--ancestry-path", f"{v1}..{rev}").stdout.split()
    changed = [c for c in later if h[c][1] not in (at_v1, *setting)]
    if changed:
        out.append(f"{len(changed)} commits after V1 change {ME} otherwise than by setting V1")
    return out


def registering_commit(root: Path, v1: str, rev: str = "HEAD") -> str | None:
    """The one commit in rev's whole history that sets V1, when there is exactly one; else None."""
    h, setting = _settings(root, rev)
    regs = adds(h, lambda b: b in setting)
    return regs[0] if len(regs) == 1 else None


def problems(root: Path = ROOT, v1: str | None = V1, start=None) -> list[str]:
    """Everything that differs from the frozen code and its registration; empty when nothing does."""
    if v1 is None:
        return ["V1 is not set: Level 3 is not frozen"]
    out = cut(root) or registration(root, v1)
    if out and ("not a full commit" in out[0] or out == cut(root)):
        return out
    out += placed(root)
    mods = _modules(root, start)
    for f in sorted(set(mods) | {ME}):
        want, p = frozen(root, v1, f), root / f
        if want is None:
            out.append(f"not in V1: {f}")
        elif linked(root, f):
            out.append(f"a symbolic link: {f}")
        elif not p.is_file() or p.read_bytes() != want:
            out.append(f"changed since V1: {f}")
    out += [f"not compiled from source in this run: {f}" for f, m in sorted(mods.items()) if not from_source(m)]
    out += [f"refused at import: {r}" for r in (GUARD.refused if GUARD else [])]
    return out


def code_problems(root: Path, v1: str | None, code: dict, ran: dict | None, need=(ME,)) -> list[str]:
    """What is wrong with a run record: a commit this checkout's history does not hold, a list of
    the files its step loaded that lacks one its step loads (`need`: every file, the ninth review's
    B1), or a loaded file whose recorded hash, or whose content at the record's commit, is not its
    content at V1. Files the step did not load play no part (the eighth review's Z4: an untracked
    script elsewhere does not void a record)."""
    if v1 is None:
        return ["V1 is not set: Level 3 is not frozen"]
    commit = code.get("commit", "")
    if not isinstance(commit, str) or not re.fullmatch(r"[0-9a-f]{40}", commit) or git(root, "merge-base", "--is-ancestor", commit, "HEAD", check=False).returncode:
        return [f"commit {commit!r} is not in this checkout's history"]
    if not isinstance(ran, dict) or not set(need) <= set(ran):
        return [f"the record does not list the files its step loaded: {sorted(set(need) - set(ran or {}))}"]
    out = []
    for f, h in sorted(ran.items()):
        want = frozen(root, v1, f)
        if want is None:
            out.append(f"not in V1: {f}")
        elif hashlib.sha256(want).hexdigest() != h:
            out.append(f"ran changed: {f}")
        elif blob(root, commit, f) != want:
            out.append(f"changed since V1 at {commit[:12]}: {f}")
    return out


def unchanged(start: dict[str, str]) -> dict[str, str]:
    """The loaded files' hashes now, refusing if a file loaded at the start of a step has changed on
    disk since, or the guard refused an import while it ran: a record holds what ran."""
    now = hashes()
    moved = sorted(f for f, h in start.items() if now.get(f) != h)
    if moved:
        raise SystemExit(f"files this step loaded changed while it ran: {moved}")
    if GUARD and GUARD.refused:
        raise SystemExit(f"the freeze refused an import while this step ran: {GUARD.refused}")
    return now


def refusal(root: Path, v1: str | None, rel: str, source: bool = True) -> str | None:
    """Why the guard refuses a repository file: a symbolic link on its path, not Python source, or
    not its content at V1; None if it does not."""
    if linked(root, rel):
        return f"a symbolic link: {rel}"
    if not source or not rel.endswith(".py"):
        return f"not Python source: {rel}"
    if v1 is not None and _sha(Path(root, rel)) != _sha_of(frozen(root, v1, rel)):
        return f"not as at V1: {rel}"
    return None


def _sha_of(b: bytes | None) -> str | None:
    return None if b is None else hashlib.sha256(b).hexdigest()


class Guard:
    """First among Python's finders in a step run from the command line: it asks the others in
    turn, and refuses a module that one of them would load from the repository (`where`) unless it
    is a Python source file, loaded as source, at a path with no symbolic link, whose content is its
    content at V1. Bytecode with no source, an extension module, a package that shadows a module, a
    link to a file elsewhere, a file V1 does not hold and a changed file are refused before any of
    their code runs."""

    def __init__(self, root: Path, v1: str | None):
        self.root, self.v1, self.refused = root.resolve(), v1, []

    def find_spec(self, name, path=None, target=None):
        for finder in sys.meta_path:
            if finder is not self and hasattr(finder, "find_spec"):
                spec = finder.find_spec(name, path, target)
                if spec is not None:
                    break
        else:
            return None
        why = self.problem(spec)
        if why:
            self.refused.append(why)
            raise ImportError(f"refused by the freeze: {why}")
        return spec

    def problem(self, spec) -> str | None:
        rel = where(self.root, spec.origin) if spec.has_location else None
        if rel is None:
            return None
        return refusal(self.root, self.v1, rel, type(spec.loader) is importlib.machinery.SourceFileLoader)


def guard(root: Path = ROOT, v1: str | None = V1) -> Guard:
    """Install the import guard, first among Python's finders, once; refuse to run in a repository
    that lies inside the interpreter's environment, where the guard would admit every module."""
    global GUARD
    p = placed(root)
    if p:
        raise SystemExit(f"the frozen code cannot be checked here: {p}")
    if GUARD is None:
        GUARD = Guard(root, v1)
        sys.meta_path.insert(0, GUARD)
    return GUARD


def load(name: str, rel: str, *also: str, root: Path = ROOT) -> types.ModuleType:
    """A repository file loaded by path, as the experiments load each other, which no finder sees:
    when the guard is installed, the file and the files it loads by path in turn (`also`) are
    checked as the guard checks an import, before any of their code runs (the ninth review's B1)."""
    if GUARD is not None:
        for f in (rel, *also):
            why = refusal(GUARD.root, GUARD.v1, f)
            if why:
                GUARD.refused.append(why)
                raise ImportError(f"refused by the freeze: {why}")
    spec = importlib.util.spec_from_file_location(name, Path(root, rel))
    assert spec is not None and spec.loader is not None
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def identity(root: Path) -> None:
    """Refuse a step that would commit when git has no identity to commit with, or, once PR-008 is
    registered, an author other than the registering commit's (the tenth review's m-7), read from
    git so that no address is written here: the steps commit under git's configuration, or
    GIT_AUTHOR_* and GIT_COMMITTER_* in the environment."""
    for who in ("GIT_AUTHOR_IDENT", "GIT_COMMITTER_IDENT"):
        if git(root, "var", who, check=False).returncode:
            raise SystemExit(f"git has no identity for this step's commit ({who}): set user.name and user.email, or GIT_AUTHOR_NAME, GIT_AUTHOR_EMAIL, GIT_COMMITTER_NAME and GIT_COMMITTER_EMAIL")
    reg = registering_commit(root, V1) if V1 else None
    if reg:
        author = re.sub(r" \d+ [+-]\d{4}$", "", git(root, "var", "GIT_AUTHOR_IDENT").stdout.strip())
        if author != git(root, "log", "-n1", "--format=%an <%ae>", reg).stdout.strip():
            raise SystemExit("this step would commit under another author than the commit that registered PR-008: set git's identity, or GIT_AUTHOR_NAME and GIT_AUTHOR_EMAIL, to that commit's author")


@contextlib.contextmanager
def steps_lock(root: Path):
    """One step at a time in a clone and its worktrees, for what two steps must not do at once:
    commit, and fetch origin (two fetches at once fail to lock origin's main, the eleventh review's
    m-3)."""
    lock = Path(root, git(root, "rev-parse", "--git-common-dir").stdout.strip()) / "haruspex-steps.lock"
    with open(lock, "a") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        yield


def fetch(root: Path) -> None:
    """Fetch origin, one step at a time (`steps_lock`)."""
    with steps_lock(root):
        git(root, "fetch", "-q", "origin")


HOOKS = (("pre-commit", "tools/pre-commit"), ("pre-merge-commit", "tools/pre-commit"), ("pre-push", "tools/pre-push"))  # as tools/install-hooks.sh installs them


def hooks_problems(root: Path, v1: str | None = V1) -> list[str]:
    """The hooks installed in this clone that are not as V1 holds them, or that git would not run
    because they are not executable, once V1 is set: the guard's floor is V1's check, which only
    V1's pre-push runs (the thirteenth review's S-1, the fourteenth's S-1)."""
    if not v1:
        return []
    folder = Path(root, git(root, "rev-parse", "--git-path", "hooks").stdout.strip())
    out = []
    for hook, source in HOOKS:
        want = blob(root, v1, source)
        f = folder / hook
        if want is not None and (not f.is_file() or f.read_bytes() != want or not os.access(f, os.X_OK)):
            out.append(hook)
    return out


def commit(root: Path, message: str, *paths: str, tries: int = 120) -> str:
    """Commit exactly these files, and nothing else that is staged, in one commit of their own,
    one step at a time (`steps_lock`), waiting while another git holds the index (the ninth
    review's S2), in a clone whose installed hooks are V1's (`hooks_problems`). A failure, a hook's
    refusal among them, leaves the files written: run the step again and it commits them."""
    bad = hooks_problems(root, V1)
    if bad:
        raise SystemExit(f"this clone's {', '.join(bad)} hook is not V1's or not executable, so its pushes would not be judged as PR-008 says: run sh tools/install-hooks.sh at main, then run the step again to commit its files")
    with steps_lock(root):
        err = ""
        for _ in range(tries):
            r = git(root, "add", "--", *paths, check=False)
            if r.returncode == 0:
                r = git(root, "commit", "-q", "--only", "-m", message, "--", *paths, check=False)
            if r.returncode == 0:
                return git(root, "rev-parse", "HEAD").stdout.strip()
            err = r.stderr.strip()
            if "index.lock" not in err:
                break
            time.sleep(1)
    raise SystemExit(f"the step's commit failed, its files are written and checked; fix the cause and run the step again to commit them: {err}")


def refuse(root: Path = ROOT, v1: str | None = V1) -> None:
    p = problems(root, v1)
    if p:
        raise SystemExit(f"the frozen code has changed: {p}")
