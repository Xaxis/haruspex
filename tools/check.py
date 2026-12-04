#!/usr/bin/env python3
"""Checks the public record before it is committed, and main before it is pushed. Standard library
only, and the repository's own code from git.

    python3 tools/check.py            exit 1 on any problem (the pre-commit and pre-merge-commit hooks)
    python3 tools/check.py --push     main's update git is pushing, on stdin (tools/pre-push runs this
                                      file as the pushed tip and as the remote's main hold it)

- no em dashes in tracked text;
- no local paths or personal e-mail addresses in tracked text (this repository is public);
- every [@key] citation in research/ and paper/ resolves in research/bibliography.toml, and every
  bibliography entry has an arXiv id or a DOI;
- the hypothesis registry and approaches map are consistent (tools/registry.py --check);
- main only moves forward: no push deletes it or updates it otherwise than by a fast-forward, and a
  Level 3 run record a pushed commit adds names a commit in that commit's history, which a rebase
  breaks (the eleventh review's B-1 and S-1);
- while PR-008 is registered (until L3.6 is done and a commit sets its status to "concluded" with
  the verdicts committed, or with `outcome = "not met"` for a suite that stopped; the eleventh
  review's m-6), main's tip holds every file a Level 3 step
  loads as V1 does, and its registration holds as the freeze checks it: V1's own
  `harness/freeze.py`, loaded from git, runs `registration` on the pushed tip, so the guard and the
  freeze agree by construction (the tenth review's B-2, the eleventh's B-1). A commit or merge
  made on main is checked before it is made; a cherry-pick, a revert, a rebase or a fast-forward
  runs no commit hook, and only the push check sees it. A push that brings any commit setting V1
  is checked the same way, so a registration reverted before it reaches main is refused too. While
  registered, main's tip also holds the hooks as V1 does, since V1's pre-push is what runs V1's
  check as the guard's floor (the thirteenth review's S-1); and every commitment, lock and output a
  step makes once that the tip's history ever held is as V1's freeze reads it (`output_problems`):
  the commitment and the lock committed once, every other output in one content, never removed,
  each rerun, score and the verdicts committed with their run record, and the reveal's files added
  together, since none of these could be undone (the twelfth review's S-2, the thirteenth's S-2).

tools/pre-push runs `push_problems` as V1, the remote's main and the pushed tip hold this file, each
in a process of its own; the commit hooks run the working tree's, and the push is the gate. Every
check runs with the pusher's rights, so a check's code can do what any code in the clone can. git is
read with replace refs ignored, as the freeze reads it (the thirteenth review's m-6).
"""

from __future__ import annotations

import ast
import inspect
import json
import os
import re
import subprocess
import sys
import tomllib
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.environ["GIT_NO_REPLACE_OBJECTS"] = "1"  # every git this check runs reads the objects as they are, as the freeze does
TEXT = {".md", ".py", ".toml", ".json", ".ts", ".tsx", ".css", ".mjs", ".txt", ".yml", ".yaml", ".sh"}
LOCAL = re.compile(r"(/mnt/|/home/|/tmp/claude|/Users/)")
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@(gmail|proton|protonmail|yahoo|outlook|hotmail)\.(com|me)")
EM_DASH = chr(0x2014)
CITE = re.compile(r"\[@([A-Za-z0-9_:-]+)")
FREEZE, LISTS, PREREG = "harness/freeze.py", "harness/level3_score.py", "research/prereg/PR-008-level3.md"
VERDICTS = "experiments/E-029-s3-read/raw/verdicts.json"
SETS = re.compile(r'^V1 = "', re.M)  # a version of the freeze that sets V1, as the freeze reads one
REGISTERED = re.compile(r'^V1 = "([0-9a-f]{40})"$', re.M)
RECORDS = re.compile(r"^experiments/E-029-s3-read/runs/[^/]+/result\.json$")
SIGNED = {"blind/s3/commitment.json": "planter_code", "experiments/E-029-s3-read/lock.json": "reader_code"}
ONCE = ("blind/s3/commitment.json", "experiments/E-029-s3-read/lock.json")
E029, REVEALED = "experiments/E-029-s3-read", "blind/s3/revealed"
MADE = (f"{E029}/battery.json", f"{E029}/raw/verdicts.json", f"{E029}/reruns", f"{E029}/raw/records", REVEALED)
HOOKS = ("tools/pre-push", "tools/pre-commit", "tools/install-hooks.sh")
ZERO = "0" * 40
GUARDED = "PR-008: main holds every frozen file as V1 does until L3.6"
HOOKED = "PR-008: main holds the hooks as V1 does until L3.6, so that V1's check stays the guard's floor"


def git(root: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=True).stdout


def show(root: Path, rev: str, path: str) -> str | None:
    """path in commit rev, or in the index when rev is empty; None if it has no such file."""
    r = subprocess.run(["git", "show", f"{rev}:{path}"], cwd=root, capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


def ok(root: Path, *args: str) -> bool:
    return subprocess.run(["git", *args], cwd=root, capture_output=True).returncode == 0


def front(text: str | None) -> dict:
    """PR-008's front matter."""
    return tomllib.loads(text.split("+++")[1]) if text and text.startswith("+++") else {}


def status(text: str | None) -> str | None:
    return front(text).get("status")


def ends(prereg: str | None, verdicts: bool) -> bool:
    """PR-008 concluded, with the verdicts committed or its outcome stated as not met (a suite that
    stops, PR-008), which ends the guard; a status set to concluded alone does not (the eleventh
    review's m-6)."""
    fm = front(prereg)
    return fm.get("status") == "concluded" and (verdicts or fm.get("outcome") == "not met")


def sets_v1(root: Path, rev: str) -> bool:
    return bool(SETS.search(show(root, rev, FREEZE) or ""))


def lifted(root: Path, rev: str) -> bool:
    """`ends`, in commit rev, or in the index when rev is empty."""
    return ends(show(root, rev, PREREG), show(root, rev, VERDICTS) is not None)


def lists(root: Path, v1: str) -> dict[str, list[str]]:
    """The tuples of names V1's harness/level3_score.py sets, read without running it."""
    names: dict[str, list[str]] = {}
    for node in ast.parse(show(root, v1, LISTS) or "").body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and isinstance(node.value, ast.Tuple):
            items: list[str] = []
            for e in node.value.elts:
                if isinstance(e, ast.Starred) and isinstance(e.value, ast.Name):
                    items += names.get(e.value.id, [])
                elif isinstance(e, ast.Constant) and isinstance(e.value, str):
                    items.append(e.value)
            names[node.targets[0].id] = items
    return names


def frozen_files(root: Path, v1: str) -> list[str]:
    """Every file a Level 3 step loads, as V1's harness/level3_score.py lists them, and the freeze."""
    names = lists(root, v1)
    return sorted({FREEZE, *names.get("PLANTER_FILES", []), *names.get("READER_FILES", [])})


def freeze_at(root: Path, v1: str) -> types.ModuleType | None:
    """V1's own harness/freeze.py, loaded from git: the guard runs the freeze's checks, not a copy of
    them. None if V1 has none that can check a commit other than HEAD."""
    src = show(root, v1, FREEZE)
    if src is None:
        return None
    m = types.ModuleType("freeze_at_v1")
    m.__file__ = str(root / FREEZE)
    exec(compile(src, f"{FREEZE} at {v1[:12]}", "exec"), m.__dict__)
    return m if "rev" in inspect.signature(m.registration).parameters else None


def registered_problems(root: Path, tip: str, where: str) -> list[str]:
    """What is wrong with tip as main's tip while PR-008 is registered: its V1 line, PR-008's status,
    the registration as V1's freeze checks it in tip's history, and the frozen files at tip."""
    m = REGISTERED.search(show(root, tip, FREEZE) or "")
    if m is None:
        return [f"{where}: {FREEZE} does not set V1 as the registration does: a revert of the registration, or a V1 line written otherwise, ends Level 3 for good"]
    v1, st = m.group(1), status(show(root, tip, PREREG))
    if st != "registered":
        return [f"{where}: PR-008's status is {st!r}; once registered it changes only to concluded, after L3.6, with the verdicts committed ({VERDICTS}) or outcome = \"not met\""]
    freeze = freeze_at(root, v1)
    if freeze is None:
        return [f"{where}: V1 ({v1[:12]}) has no {FREEZE} that can check a pushed commit"]
    out = [f"{where}: {p}" for p in freeze.registration(root, v1, tip)]
    out += [f"{where}: {f} is not as V1 holds it ({GUARDED})" for f in frozen_files(root, v1) if freeze.frozen(root, v1, f) != freeze.blob(root, tip, f)]
    out += [f"{where}: {f} is not as V1 holds it ({HOOKED})" for f in HOOKS if freeze.frozen(root, v1, f) != freeze.blob(root, tip, f)]
    return out + output_problems(freeze, root, v1, tip, where)


def record_of(path: str, here: str = E029) -> str | None:
    """The run record a step commits with the output at path, as E-029's `record_of` pairs them (a
    rerun's, a score's, the verdicts'); None for an output with none."""
    m = re.fullmatch(rf"{re.escape(here)}/(reruns|raw/records)/([^/]+)\.json", path)
    if m:
        return f"{here}/runs/{'rerun' if m[1] == 'reruns' else 'score'}-{m[2]}/result.json"
    return f"{here}/runs/verdicts/result.json" if path == f"{here}/raw/verdicts.json" else None


def output_problems(freeze: types.ModuleType, root: Path, v1: str, tip: str, where: str) -> list[str]:
    """Every commitment, lock and output a step makes once that any commit in tip's whole history
    held, as V1's freeze reads them: the commitment and the lock committed once (`once`); the
    battery, each rerun, each score, the reveal and the verdicts in one content, never removed, no
    merge adding them (`held`), each rerun, score and the verdicts committed with its run record,
    completed and naming the output's SHA-256 (`recorded`; the fourteenth review's m-1), and every
    revealed file added by the same commits. Each is what a step requires
    and what no later commit could undo: a removed file comes back only by a second commit, and two
    clones that both made a step before either pushed are otherwise kept apart only by PR-008's text
    (the twelfth review's S-2, the thirteenth's S-2)."""
    named = git(root, "log", "--format=", "--name-only", "--full-history", "-m", tip, "--", *ONCE, *MADE).splitlines()
    paths = sorted({p for p in named if p} | set(git(root, "ls-tree", "-r", "--name-only", tip, "--", *ONCE, *MADE).splitlines()))
    out = []
    for path in paths:
        if path in ONCE:
            if freeze.once(root, path, tip) is None:
                out.append(f"{where}: {path} is not committed once in main's history (removed, committed again, changed, or added by a merge), which can never be undone: discard the unpushed commits that did it, never merge them")
            continue
        added = freeze.held(root, path, tip)
        if not added:
            out.append(f"{where}: {path} holds more than one content in main's history, was removed, or a merge added it, which can never be undone: discard the unpushed commits that did it, never merge them")
        elif record_of(path) and freeze.recorded(root, path, record_of(path), tip) != added:
            out.append(f"{where}: {path} is added by a commit that does not commit its run record ({record_of(path)}) with it, completed and naming the output's SHA-256, so the step can never count as made: discard that unpushed commit and let the step commit both")
    revealed = [f"{REVEALED}/{f}" for f in lists(root, v1).get("REVEALED_FILES", [])]
    if any(p.startswith(REVEALED + "/") for p in paths) and revealed:
        sets = [set(freeze.held(root, f, tip)) for f in revealed]
        if not sets[0] or any(x != sets[0] for x in sets):
            out.append(f"{where}: the reveal is not every revealed file ({', '.join(f.rsplit('/', 1)[1] for f in revealed)}) added by the same commits, which can never be undone: discard the unpushed commits that did it and let the step reveal")
    return out


def frozen_problems(root: Path = ROOT) -> list[str]:
    """The commit or merge being made on main, against the frozen files and PR-008's status
    (pre-commit, pre-merge-commit), and this clone's installed hooks against V1's, as V1's freeze
    reads them (`hooks_problems`): a commit or merge on main where git runs these hooks then finds a
    hook git would not run or that is not V1's, whose pushes V1's check would not judge (the
    fourteenth review's S-2). It is an early warning, not the floor: a commit hook git skips cannot
    report itself, a revert or a cherry-pick runs none, and main's own copy of this file judges here
    (the fifteenth review's m-1 and m-3). The registering commit itself is checked at its push."""
    on_main = subprocess.run(["git", "symbolic-ref", "-q", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip() == "refs/heads/main"
    if not on_main or not sets_v1(root, "HEAD") or lifted(root, "HEAD"):
        return []
    m = REGISTERED.search(show(root, "HEAD", FREEZE) or "")
    if m is None:
        return [f"main's {FREEZE} does not set V1 as the registration does"]
    if lifted(root, ""):
        return []
    v1, freeze = m.group(1), freeze_at(root, m.group(1))
    if freeze is None:
        return [f"V1 ({v1[:12]}) has no {FREEZE} that can check a commit"]
    out = [] if status(show(root, "", PREREG)) == "registered" else [f"this commit: PR-008's status changes from registered other than to concluded, with the verdicts committed ({VERDICTS}) or outcome = \"not met\""]
    out += [f"this clone's installed {h} hook is not V1's or not executable, so V1's check would not judge its pushes: run sh tools/install-hooks.sh at main (PR-008)" for h in freeze.hooks_problems(root, v1)]
    for f, why in [*((f, GUARDED) for f in frozen_files(root, v1)), *((f, HOOKED) for f in HOOKS)]:
        r = subprocess.run(["git", "show", f":{f}"], cwd=root, capture_output=True)
        if freeze.frozen(root, v1, f) != (r.stdout if r.returncode == 0 else None):
            out.append(f"this commit: {f} is not as V1 holds it ({why})")
    return out


def record_problems(root: Path, new: list[str]) -> list[str]:
    """Each Level 3 run record a new commit adds names the commit its step began at, which must be
    in that commit's history: a rebase of unpushed step commits strands it, and the record then
    fails for good (the eleventh review's S-1)."""
    out = []
    for c in new:
        if len(git(root, "rev-list", "--parents", "-n1", c).split()) != 2:
            continue  # a merge, or a root commit: the commits a merge brings are checked themselves
        for path in git(root, "diff-tree", "--no-commit-id", "-r", "--name-only", "--diff-filter=AM", c).splitlines():
            field = "code" if RECORDS.match(path) else SIGNED.get(path)
            if field is None:
                continue
            try:
                named = json.loads(show(root, c, path) or "")[field]["commit"]
            except (ValueError, KeyError, TypeError):
                named = None
            if not isinstance(named, str) or not ok(root, "merge-base", "--is-ancestor", named, c):
                out.append(f"commit {c[:12]}: {path} names commit {str(named)[:12]}, which is not in its history: a rebase? Reconcile with main by merging, never by rebasing (PR-008), so that every record's commit stays in main's")
    return out


def push_problems(root: Path, updates: list[str]) -> list[str]:
    """Each update of main git is pushing (pre-push's lines: local ref, local sha, remote ref,
    remote sha): main is not deleted and only moves forward, the run records the new commits add
    name commits in their history, and while PR-008 is registered, or any new commit sets V1, the
    new tip holds the registration and the frozen files (`registered_problems`)."""
    out: list[str] = []
    for line in updates:
        parts = line.split()
        if len(parts) != 4 or parts[2] != "refs/heads/main":
            continue
        local, remote = parts[1], parts[3]
        if local == ZERO:
            out.append("main is never deleted (PR-008)")
            continue
        if remote != ZERO and not ok(root, "cat-file", "-e", f"{remote}^{{commit}}"):
            out.append("the remote's main has commits this repository lacks: fetch, merge them (never rebase) and push again")
            continue
        if remote != ZERO and not ok(root, "merge-base", "--is-ancestor", remote, local):
            out.append("main only moves forward: this push would rewrite it (a force push, or a rebase of what main holds)")
            continue
        new = git(root, "rev-list", local, *([f"^{remote}"] if remote != ZERO else [])).split()
        guarded = (remote != ZERO and sets_v1(root, remote) and not lifted(root, remote)) or any(sets_v1(root, c) for c in new)
        if guarded and not lifted(root, local):
            out += registered_problems(root, local, f"main's new tip {local[:12]}")
        out += record_problems(root, new)
    return out


def is_text(path: Path) -> bool:
    """A known text suffix, or any other file whose start is UTF-8 with no NUL byte (logs, timing
    output and the like, which a suffix list misses)."""
    if path.suffix in TEXT:
        return True
    try:
        head = path.read_bytes()[:8192]
        head.decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return False
    return b"\0" not in head


def tracked() -> list[Path]:
    out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, text=True).stdout
    return [ROOT / p for p in out.split("\0") if p and (ROOT / p).is_file() and is_text(ROOT / p)]


def main() -> int:
    if sys.argv[1:] == ["--push"]:
        problems = push_problems(ROOT, sys.stdin.read().splitlines())
        for p in problems:
            print(p, file=sys.stderr)
        print(f"check --push: {len(problems)} problem(s)")
        return 1 if problems else 0
    problems: list[str] = frozen_problems(ROOT)
    for path in tracked():
        rel = path.relative_to(ROOT)
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        for n, line in enumerate(text.splitlines(), 1):
            if EM_DASH in line:
                problems.append(f"{rel}:{n}: em dash")
            if LOCAL.search(line) and rel.name != "check.py":
                problems.append(f"{rel}:{n}: local path")
            if EMAIL.search(line):
                problems.append(f"{rel}:{n}: personal e-mail address")
    bib = tomllib.loads((ROOT / "research" / "bibliography.toml").read_text())
    keys = set()
    for s in bib.get("source", []):
        keys.add(s["key"])
        if not (s.get("arxiv") or s.get("doi")):
            problems.append(f"bibliography: {s['key']} has no arXiv id or DOI")
    for folder in ("research", "paper"):
        for path in (ROOT / folder).rglob("*.md"):
            if "lit/notes" in str(path):
                continue  # raw survey notes keep their track-local keys
            for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                for key in CITE.findall(re.sub(r"`[^`]*`", "", line)):
                    if key not in keys:
                        problems.append(f"{path.relative_to(ROOT)}:{n}: unknown citation [@{key}]")
    reg = subprocess.run([sys.executable, str(ROOT / "tools" / "registry.py"), "--check"], cwd=ROOT, capture_output=True, text=True)
    if reg.returncode:
        problems += [f"registry: {line}" for line in reg.stderr.splitlines()]
    for p in problems:
        print(p, file=sys.stderr)
    print(f"check: {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
