#!/usr/bin/env python3
"""Checks the public record before it is committed. Standard library only.

    python3 tools/check.py      exit 1 on any problem

- no em dashes in tracked text;
- no local paths or personal e-mail addresses in tracked text (this repository is public);
- every [@key] citation in research/ and paper/ resolves in research/bibliography.toml, and every
  bibliography entry has an arXiv id or a DOI;
- the hypothesis registry and approaches map are consistent (tools/registry.py --check).
"""

from __future__ import annotations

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
    problems: list[str] = []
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
