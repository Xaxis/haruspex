"""Fifteenth review, probe 2: draft 17's `tools/install-hooks.sh`, which installs only V1's hooks once
registered (V1 read from HEAD's, refs/heads/main's or refs/remotes/origin/main's harness/freeze.py).
Does it refuse an honest install, can an honest slip get past it, and is it sound under `set -e`
and POSIX sh (dash, bash --posix, busybox sh)?

Every scenario starts from a registered scratch clone (`common.Box.setup`; V1 is an empty commit on
b193fc7). "Shared hooks" are the clone's hooks folder, which every worktree of it uses.

Output: p2_install.json.

    .venv/bin/python dev/l3-review-15/p2_install.py
"""

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import Box, timed  # noqa: E402

OUT = Path(__file__).with_suffix(".json")
B = Box("r15-p2-")
DRAFT16, DRAFT14 = "4c9e5bf", "62d6322"
SHELLS = {"dash": ["dash"], "bash --posix": ["bash", "--posix"], "busybox sh": ["busybox", "sh"]}
res: dict = {}


def run(cwd: Path, shell=("sh",), script="tools/install-hooks.sh") -> dict:
    """The install script as the working tree in cwd holds it, run from cwd."""
    top = B.out(cwd, "rev-parse", "--show-toplevel")
    r = subprocess.run([*shell, str(Path(top) / script)], cwd=cwd, env=B.env, capture_output=True, text=True)
    return {"exit": r.returncode, "said": B.clean(r.stdout + r.stderr).splitlines()[:4]}


def hooks_dir(clone: Path) -> Path:
    return Path(clone, B.out(clone, "rev-parse", "--git-path", "hooks"))


def digest(clone: Path) -> dict:
    d = hooks_dir(clone)
    return {h: hashlib.sha256((d / h).read_bytes()).hexdigest()[:12] if (d / h).is_file() else None for h in ("pre-commit", "pre-merge-commit", "pre-push")}


def problems(clone: Path) -> list[str]:
    F = B.freeze(clone)
    return F.hooks_problems(clone, F.V1)


def main():
    v1, reg, setup = B.setup()
    res["setup"] = {"v1": v1[:12], "registering_commit": reg[:12], "register_exit": setup["register"]["exit"]}
    A = B.a

    # 1. A fresh clone of main after the registration, at a path with spaces, under each shell.
    def fresh():
        out = {}
        for name, shell in [("sh", ["sh"]), *SHELLS.items()]:
            c = B.tmp / f"fresh clone {name}"
            B.g(B.tmp, "clone", "-q", "--shared", str(B.origin), str(c))
            out[name] = {**run(c, shell), "hooks_problems": problems(c)}
        return out

    res["fresh_clone_path_with_spaces"] = timed(fresh)

    # 2. A worktree on a branch after V1: hooks unchanged, then each hook changed, under each shell.
    def branch_worktree():
        out = {}
        B.g(A, "branch", "-q", "later", reg)
        w = B.tmp / "worktree later"
        B.g(A, "worktree", "add", "-q", str(w), "later")
        out["unchanged"] = {**run(w), "hooks_problems": problems(A)}
        for f in ("pre-push", "pre-commit"):
            before = digest(A)
            p = w / "tools" / f
            text = p.read_text()
            p.write_text(text + "# a change being tried\n")
            out[f"changed_{f}"] = {name: {**run(w, shell), "shared_hooks_unchanged": digest(A) == before} for name, shell in [("sh", ["sh"]), *SHELLS.items()]}
            p.write_text(text)
        B.g(A, "worktree", "remove", "--force", str(w))
        B.g(A, "branch", "-q", "-D", "later")
        return out

    res["worktree_on_a_branch_after_v1"] = timed(branch_worktree)

    # 3. A worktree on a branch from before draft 17 runs its own, older script.
    def old_worktree(rev, name):
        B.install_hooks(A)
        before = digest(A)
        B.g(A, "branch", "-q", name, rev)
        w = B.tmp / f"worktree {name}"
        B.g(A, "worktree", "add", "-q", str(w), name)
        out = {**run(w), "shared_hooks_replaced": digest(A) != before, "hooks_problems_in_main_worktree": problems(A)}
        B.g(A, "worktree", "remove", "--force", str(w))
        B.g(A, "branch", "-q", "-D", name)
        B.install_hooks(A)
        return out

    res["worktree_on_draft16_branch"] = timed(lambda: old_worktree(DRAFT16, "draft16"))
    res["worktree_on_draft14_branch"] = timed(lambda: old_worktree(DRAFT14, "draft14"))

    # 4. Detached HEAD at V1 (whose V1 line is None): V1 is found from main.
    def detached():
        c = B.tmp / "detached"
        B.g(B.tmp, "clone", "-q", "--shared", str(B.origin), str(c))
        B.g(c, "checkout", "-q", "--detach", v1)
        return {**run(c), "hooks_problems": problems(c)}

    res["detached_head_at_v1"] = timed(detached)

    # 5. A clone without an origin, on main.
    def no_origin():
        c = B.tmp / "no origin"
        B.g(B.tmp, "clone", "-q", "--shared", str(B.origin), str(c))
        B.g(c, "remote", "remove", "origin")
        return {**run(c), "hooks_problems": problems(c)}

    res["clone_without_origin"] = timed(no_origin)

    # 6. A subdirectory; core.hooksPath relative and absolute.
    def where():
        out = {}
        c = B.tmp / "where"
        B.g(B.tmp, "clone", "-q", "--shared", str(B.origin), str(c))
        out["subdirectory"] = {**run(c / "research" / "prereg"), "hooks_problems": problems(c)}
        B.g(c, "config", "core.hooksPath", "my hooks")
        out["hooks_path_relative"] = {**run(c / "research"), "git_path_hooks": B.out(c, "rev-parse", "--git-path", "hooks"), "hooks_problems": problems(c)}
        B.g(c, "config", "core.hooksPath", str(B.tmp / "abs hooks"))
        out["hooks_path_absolute"] = {**run(c), "hooks_problems": problems(c)}
        return out

    res["subdirectory_and_hooks_path"] = timed(where)

    # 7. A shallow clone: V1's objects are missing.
    def shallow():
        c = B.tmp / "shallow"
        B.g(B.tmp, "clone", "-q", "--depth", "1", f"file://{B.origin}", str(c))
        return {**run(c), "v1_object_present": B.g(c, "cat-file", "-e", f"{v1}^{{commit}}", check=False).returncode == 0}

    res["shallow_clone"] = timed(shallow)

    # 8. A clone whose local main is behind the registration while origin's main has it: on main,
    #    at a commit after draft 17 whose hooks differ from V1's (a stand-in made here).
    def behind():
        c = B.tmp / "behind"
        B.g(B.tmp, "clone", "-q", "--shared", str(B.origin), str(c))
        B.g(c, "checkout", "-q", "-B", "main", v1 + "~1")  # b193fc7: V1's parent, before the registration
        p = c / "tools" / "pre-push"
        p.write_text(p.read_text() + "# a later pre-registration edit\n")
        B.g(c, "commit", "-q", "--no-verify", "-am", "a pre-registration hook edit (a stand-in)")
        import re

        return {**run(c), "head_sets_v1": bool(re.search(r'^V1 = "[0-9a-f]{40}"$', (c / "harness" / "freeze.py").read_text(), re.M))}

    res["local_main_behind_origin_registered"] = timed(behind)

    # 9. After the conclusion: main changes a hook (allowed then); a fresh clone installs again.
    def after():
        B.g(A, "checkout", "-q", "-f", "main")
        B.g(A, "reset", "-q", "--hard", reg)
        B.install_hooks(A)
        pr = A / "research" / "prereg" / "PR-008-level3.md"
        pr.write_text(pr.read_text().replace('status = "registered"', 'status = "concluded"\noutcome = "not met"', 1))
        out = {"conclusion": B.attempt(A, "commit", "-q", "-am", "PR-008 concluded (a probe)")}
        p = A / "tools" / "pre-push"
        p.write_text(p.read_text() + "# a later fix, allowed after the conclusion\n")
        out["hook_change"] = B.attempt(A, "commit", "-q", "-am", "pre-push: a later fix")
        out["push"] = B.attempt(A, "push", "origin", "main")
        c = B.tmp / "after the conclusion"
        B.g(B.tmp, "clone", "-q", "--shared", str(B.origin), str(c))
        out["fresh_clone_install"] = run(c)
        return out

    res["after_the_conclusion"] = timed(after)


try:
    main()
finally:
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    B.done()
print(json.dumps({k: (v.get("seconds") if isinstance(v, dict) else v) for k, v in res.items()}, indent=1))
