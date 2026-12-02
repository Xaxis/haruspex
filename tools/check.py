#!/usr/bin/env python3
"""Checks the public record before it is committed. Standard library only.

    python3 tools/check.py            exit 1 on any problem (the pre-commit and pre-merge-commit hooks)
    python3 tools/check.py --push     the frozen files only, on the update git is pushing (pre-push)

- no em dashes in tracked text;
- no local paths or personal e-mail addresses in tracked text (this repository is public);
- every [@key] citation in research/ and paper/ resolves in research/bibliography.toml, and every
  bibliography entry has an arXiv id or a DOI;
- the hypothesis registry and approaches map are consistent (tools/registry.py --check);
- while PR-008 is registered (until L3.6 is done and a commit sets its status to "concluded"), main
  holds every file a Level 3 step loads as V1 holds it, and no commit after V1 holds them otherwise
  (the tenth review's B-2): a commit or merge on main whose index differs is refused, and so is a
  push to main that brings one in. A branch begun before V1 may be merged if the merge holds the
  frozen files as V1 does and none of its commits sets V1 otherwise (`harness/freeze.py`,
  `registration`). Work on another branch may change them, and waits to be merged.
"""

from __future__ import annotations

import ast
import re
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEXT = {".md", ".py", ".toml", ".json", ".ts", ".tsx", ".css", ".mjs", ".txt", ".yml", ".yaml", ".sh"}
LOCAL = re.compile(r"(/mnt/|/home/|/tmp/claude|/Users/)")
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@(gmail|proton|protonmail|yahoo|outlook|hotmail)\.(com|me)")
EM_DASH = chr(0x2014)
CITE = re.compile(r"\[@([A-Za-z0-9_:-]+)")
FREEZE, LISTS, PREREG = "harness/freeze.py", "harness/level3_score.py", "research/prereg/PR-008-level3.md"
REGISTERED = re.compile(r'^V1 = "([0-9a-f]{40})"$', re.M)
ZERO = "0" * 40


def git(root: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=True).stdout


def show(root: Path, rev: str, path: str) -> str | None:
    r = subprocess.run(["git", "show", f"{rev}:{path}"], cwd=root, capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


def registered(root: Path, rev: str) -> str | None:
    """V1, if rev's harness/freeze.py has its V1 line set."""
    m = REGISTERED.search(show(root, rev, FREEZE) or "")
    return m.group(1) if m else None


def frozen_files(root: Path, v1: str) -> list[str]:
    """Every file a Level 3 step loads, as V1's harness/level3_score.py lists them, and the freeze."""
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
    return sorted({FREEZE, *names.get("PLANTER_FILES", []), *names.get("READER_FILES", [])})


def tree_blobs(root: Path, rev: str, files: list[str]) -> dict[str, str]:
    return {ln.split("\t", 1)[1]: ln.split()[2] for ln in git(root, "ls-tree", rev, "--", *files).splitlines()}


def index_blobs(root: Path, files: list[str]) -> dict[str, str]:
    return {ln.split("\t", 1)[1]: ln.split()[1] for ln in git(root, "ls-files", "-s", "--", *files).splitlines()}


def wanted(root: Path, rev: str) -> dict[str, str] | None:
    """The frozen files' blobs main must hold once rev is registered: V1's, the freeze's with its V1
    line set as rev holds it; None if rev is not registered."""
    v1 = registered(root, rev)
    text = show(root, rev, PREREG) or ""
    status = tomllib.loads(text.split("+++")[1]).get("status") if text.startswith("+++") else None
    if v1 is None or status != "registered":
        return None
    files = frozen_files(root, v1)
    return {**tree_blobs(root, v1, files), **tree_blobs(root, rev, [FREEZE])}


def differ(want: dict[str, str], have: dict[str, str], where: str) -> list[str]:
    return [f"{where}: {f} is not as V1 holds it (PR-008: main holds every frozen file as V1 does until L3.6)" for f in sorted(want) if have.get(f) != want[f]]


def frozen_problems(root: Path = ROOT) -> list[str]:
    """The commit or merge being made on main, against the frozen files (pre-commit,
    pre-merge-commit)."""
    on_main = subprocess.run(["git", "symbolic-ref", "-q", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip() == "refs/heads/main"
    want = wanted(root, "HEAD") if on_main else None
    return [] if want is None else differ(want, index_blobs(root, sorted(want)), "this commit")


def push_problems(root: Path, updates: list[str]) -> list[str]:
    """Each update of main git is pushing (pre-push's lines: local ref, local sha, remote ref,
    remote sha): every new commit from the registering commit on holds the frozen files as V1 does,
    and no new commit holds harness/freeze.py with V1 set otherwise."""
    out: list[str] = []
    for line in updates:
        parts = line.split()
        if len(parts) != 4 or parts[2] != "refs/heads/main" or parts[1] == ZERO:
            continue
        local, remote = parts[1], parts[3]
        want = wanted(root, local)
        if want is None:
            continue
        v1 = registered(root, local)
        reg = next(iter(git(root, "rev-list", "--reverse", "--ancestry-path", f"{v1}..{local}").split()), None)
        new = git(root, "rev-list", local, *([f"^{remote}"] if remote != ZERO else [])).split()
        after = set(git(root, "rev-list", "--ancestry-path", f"{v1}..{local}").split()) if reg else set()
        for c in new:
            if c in after:
                out += differ(want, tree_blobs(root, c, sorted(want)), f"commit {c[:12]}")
            elif registered(root, c) not in (None, v1) or (registered(root, c) == v1 and tree_blobs(root, c, [FREEZE]) != {FREEZE: want[FREEZE]}):
                out.append(f"commit {c[:12]}: {FREEZE} sets V1 otherwise than the registering commit")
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
