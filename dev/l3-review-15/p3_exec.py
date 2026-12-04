"""Fifteenth review, probe 3: the executable check draft 17 added to `freeze.hooks_problems` (frozen
code) and to `tools/register.py`. Does it agree with git on which hooks git runs, and does it refuse
an honest setup?

a. For each way a hook can be laid out (modes, links to an executable file or to one that is not),
   whether git runs a marker hook laid out that way, and whether the freeze's check (V1's, from a
   registered clone) accepts V1's hook laid out the same way.
b. The registering tool in a clone whose hooks are links to the working tree's files (an honest
   setup some developers prefer), and in one whose pre-merge-commit is not executable.

Output: p3_exec.json.

    .venv/bin/python dev/l3-review-15/p3_exec.py
"""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import Box, timed  # noqa: E402

OUT = Path(__file__).with_suffix(".json")
B = Box("r15-p3-")
res: dict = {}
LAYOUTS = ("755", "700", "744", "711", "750", "644", "600", "link to 755", "link to 644", "dangling link")


def lay(folder: Path, hook: str, content: bytes, layout: str, spare: Path) -> None:
    f = folder / hook
    if f.exists() or f.is_symlink():
        f.unlink()
    if layout.startswith("link") or layout == "dangling link":
        target = spare / f"{hook}.{layout.replace(' ', '-')}"
        if layout != "dangling link":
            target.write_bytes(content)
            target.chmod(0o755 if layout.endswith("755") else 0o644)
        f.symlink_to(target)
    else:
        f.write_bytes(content)
        f.chmod(int(layout, 8))


def main():
    v1, reg, setup = B.setup()
    res["setup"] = {"v1": v1[:12], "registering_commit": reg[:12], "register_exit": setup["register"]["exit"]}
    A = B.a
    F = B.freeze(A)
    folder = Path(A, B.out(A, "rev-parse", "--git-path", "hooks"))
    spare = B.tmp / "spare"
    spare.mkdir()
    marker_repo = B.tmp / "markers"
    B.g(B.tmp, "init", "-q", "-b", "main", str(marker_repo))
    mark = B.tmp / "ran.txt"

    def agreement():
        out = {}
        want = (A / "tools" / "pre-push").read_bytes()
        for layout in LAYOUTS:
            lay(marker_repo / ".git" / "hooks", "pre-commit", f"#!/bin/sh\necho ran > '{mark}'\n".encode(), layout, spare)
            mark.write_text("")
            B.g(marker_repo, "commit", "-q", "--allow-empty", "-m", layout, check=False)
            git_runs = mark.read_text().strip() == "ran"
            lay(folder, "pre-push", want, layout, spare)
            out[layout] = {"git_runs_it": git_runs, "freeze_accepts_it": "pre-push" not in F.hooks_problems(A, F.V1)}
        lay(folder, "pre-push", want, "755", spare)
        out["all_agree"] = all(v["git_runs_it"] == v["freeze_accepts_it"] for v in out.values() if isinstance(v, dict))
        return out

    res["git_and_the_freeze_agree_on_each_layout"] = timed(agreement)

    def register_in(name: str, arrange) -> dict:
        """A fresh scratch clone at V1 (before any registration), hooks arranged, then the tool."""
        c = B.tmp / name
        B.g(B.tmp, "clone", "-q", "--shared", "--no-checkout", str(A), str(c))
        B.g(c, "checkout", "-q", "-B", "main", v1)
        B.g(c, "remote", "remove", "origin")
        arrange(c)
        r = subprocess.run([sys.executable, "tools/register.py", v1], cwd=c, env=B.env, capture_output=True, text=True)
        return {"exit": r.returncode, "said": B.clean(r.stdout + r.stderr).splitlines()[-2:]}

    def linked(c: Path):
        hooks = Path(c, B.out(c, "rev-parse", "--git-path", "hooks"))
        for hook, src in (("pre-commit", "pre-commit"), ("pre-merge-commit", "pre-commit"), ("pre-push", "pre-push")):
            (hooks / hook).unlink(missing_ok=True)
            (hooks / hook).symlink_to(c / "tools" / src)

    def merge_hook_not_executable(c: Path):
        B.install_hooks(c)
        (Path(c, B.out(c, "rev-parse", "--git-path", "hooks")) / "pre-merge-commit").chmod(0o644)

    res["register_with_hooks_linked_to_the_working_tree"] = timed(lambda: register_in("linked", linked))
    res["register_with_pre_merge_commit_not_executable"] = timed(lambda: register_in("merge-hook-644", merge_hook_not_executable))
    res["tracked_modes"] = {f: B.out(A, "ls-files", "-s", f"tools/{f}").split()[0] for f in ("pre-commit", "pre-push", "install-hooks.sh", "check.py")}


try:
    main()
finally:
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    B.done()
print(json.dumps({k: (v.get("seconds") if isinstance(v, dict) and "seconds" in v else v) for k, v in res.items()}, indent=1))
