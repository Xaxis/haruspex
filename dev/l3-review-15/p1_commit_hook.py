"""Fifteenth review, probe 1: draft 17's hook check in `tools/check.py`'s `frozen_problems` (the
commit and merge-commit hook on main), on honest commits and where the texts say it reaches.

Every scenario starts from a registered scratch clone (`common.Box.setup`): V1 is an empty commit on
b193fc7, so V1's hooks are draft 17's. "Hooks from before V1" are draft 16's (4c9e5bf) files,
installed by hand as an install made before V1 left them.

Output: p1_commit_hook.json.

    .venv/bin/python dev/l3-review-15/p1_commit_hook.py
"""

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import E029, LOCK, Box, timed  # noqa: E402

OUT = Path(__file__).with_suffix(".json")
B = Box("r15-p1-")
DRAFT16, DRAFT14 = "4c9e5bf", "62d6322"  # main with draft 16 merged; branch l3-draft14
res: dict = {}


def hooks_dir(clone: Path) -> Path:
    return Path(clone, B.out(clone, "rev-parse", "--git-path", "hooks"))


def hooks_from(clone: Path, rev: str) -> None:
    """Install rev's hooks by hand, as an install made at rev left them."""
    d = hooks_dir(clone)
    for hook, src in (("pre-commit", "pre-commit"), ("pre-merge-commit", "pre-commit"), ("pre-push", "pre-push")):
        (d / hook).write_bytes(B.g(clone, "show", f"{rev}:tools/{src}").stdout.encode())
        (d / hook).chmod(0o755)


def hooks_problems(clone: Path) -> list[str]:
    F = B.freeze(clone)
    return F.hooks_problems(clone, F.V1)


def note(clone: Path, name: str, cwd: Path | None = None) -> dict:
    """A docs commit on whatever clone has checked out."""
    B.write(clone, f"notes/{name}.md", f"a note: {name}\n")
    B.g(clone, "add", f"notes/{name}.md")
    return B.attempt(cwd or clone, "commit", "-q", "-m", f"a note: {name}")


def main():
    v1, reg, setup = B.setup()
    res["setup"] = {"v1": v1[:12], "registering_commit": reg[:12], "register": setup["register"], "registering_push_went_through": setup["registering_push"]["went_through"]}
    A = B.a

    def reset_a():
        B.g(A, "checkout", "-q", "-f", "main")
        B.g(A, "reset", "-q", "--hard", reg)
        B.g(A, "clean", "-fdq")
        for w in B.out(A, "worktree", "list", "--porcelain").splitlines():
            if w.startswith("worktree ") and Path(w[9:]) != A:
                B.g(A, "worktree", "remove", "--force", w[9:])
        for b in B.out(A, "for-each-ref", "--format=%(refname:short)", "refs/heads").split():
            if b != "main":
                B.g(A, "branch", "-q", "-D", b)
        B.g(B.origin, "update-ref", "refs/heads/main", reg)
        B.g(A, "fetch", "-q", "origin")
        B.install_hooks(A)

    # 1. The first commit on main after the registration, with V1's hooks.
    res["first_commit_on_main_with_v1_hooks"] = timed(lambda: note(A, "first"))
    reset_a()

    # 2. The owner's checkout, whose hooks were installed before V1.
    def owner():
        hooks_from(A, DRAFT16)
        out = {"hooks_problems": hooks_problems(A), "commit": note(A, "owner")}
        out["install_at_main"] = B.install_hooks(A)
        out["hooks_problems_after"] = hooks_problems(A)
        out["commit_again"] = B.attempt(A, "commit", "-q", "-m", "a note: owner")
        return out

    res["owner_checkout_with_hooks_from_before_v1"] = timed(owner)
    reset_a()

    # 3. A merge commit on main (pre-merge-commit), with V1's hooks, then with a pre-push from before V1.
    def merge(stale: bool):
        B.g(A, "checkout", "-q", "-b", "docs")
        note(A, "on-the-branch")
        B.g(A, "checkout", "-q", "main")
        note(A, "on-main")
        if stale:
            d = hooks_dir(A)
            (d / "pre-push").write_bytes(B.g(A, "show", f"{DRAFT16}:tools/pre-push").stdout.encode())
        return {"hooks_problems": hooks_problems(A), "merge": B.attempt(A, "merge", "--no-ff", "--no-edit", "docs")}

    res["merge_commit_on_main_with_v1_hooks"] = timed(lambda: merge(False))
    reset_a()
    res["merge_commit_on_main_with_a_pre_push_from_before_v1"] = timed(lambda: merge(True))
    reset_a()

    # 4. main checked out in a linked worktree; 5. a commit made from a subdirectory.
    def linked():
        B.g(A, "checkout", "-q", "-b", "side")
        w = B.tmp / "worktree on main"
        B.g(A, "worktree", "add", "-q", str(w), "main")
        out = {"git_path_hooks": B.clean(B.out(w, "rev-parse", "--git-path", "hooks")), "hooks_problems": hooks_problems(w), "commit": note(w, "linked")}
        B.g(A, "worktree", "remove", "--force", str(w))
        return out

    res["linked_worktree_on_main"] = timed(linked)
    reset_a()
    res["commit_from_a_subdirectory"] = timed(lambda: note(A, "subdirectory", cwd=A / "research"))
    reset_a()

    # 6. A clone made with --no-checkout and --shared, checked out, hooks installed at main.
    def no_checkout():
        c = B.tmp / "no checkout"
        B.g(B.tmp, "clone", "-q", "--shared", "--no-checkout", str(B.origin), str(c))
        B.g(c, "reset", "-q", "--hard")
        return {"install": B.install_hooks(c), "hooks_problems": hooks_problems(c), "commit": note(c, "no-checkout")}

    res["clone_no_checkout_shared"] = timed(no_checkout)

    # 7. The commit hook checks itself: a pre-commit git skips cannot refuse anything.
    def pre_commit_skipped():
        (hooks_dir(A) / "pre-commit").chmod(0o644)
        return {"hooks_problems": hooks_problems(A), "commit_on_main": note(A, "skipped-pre-commit")}

    res["pre_commit_not_executable"] = timed(pre_commit_skipped)
    reset_a()

    # 8. Every hook copied without its mode (as by an archive or a write_bytes copy), then a slip.
    def all_skipped():
        for h in ("pre-commit", "pre-merge-commit", "pre-push"):
            (hooks_dir(A) / h).chmod(0o644)
        p = A / "harness" / "freeze.py"
        p.write_text(p.read_text() + "# a slip that keeps the V1 line\n")
        out = {"hooks_problems": hooks_problems(A), "commit_on_main": B.attempt(A, "commit", "-q", "-am", "a slip in the freeze")}
        out["push"] = B.attempt(A, "push", "origin", "main")
        B.g(A, "fetch", "-q", "origin")
        F = B.freeze(A)
        out["origin_registration_problems"] = [B.clean(x) for x in F.registration(A, F.V1, "refs/remotes/origin/main")]
        return out

    res["every_hook_not_executable_then_a_slip_on_main"] = timed(all_skipped)
    reset_a()

    # 9. What the commit-hook check does not reach: a weakened main check, an old branch's install
    #    script in a worktree, and a cleanup that makes no commit on main through a commit hook.
    def chain(install_old: bool, how: str):
        out = {}
        c = A / "tools" / "check.py"
        t = c.read_text()
        assert "    return out + output_problems(freeze, root, v1, tip, where)\n" in t
        c.write_text(t.replace("    return out + output_problems(freeze, root, v1, tip, where)\n", "    return out\n"))
        out["weakening_commit"] = B.attempt(A, "commit", "-q", "-am", "tools/check.py: a refactoring that drops the output check")
        out["weakening_push"] = B.attempt(A, "push", "origin", "main")
        tip = B.out(A, "rev-parse", "HEAD")
        B.write(A, LOCK, json.dumps({"reader_code": {"commit": tip}}) + "\n")
        B.g(A, "add", LOCK)
        out["lock_commit"] = B.attempt(A, "commit", "-q", "-m", "E-029: the lock (PR-008)")
        out["lock_push"] = B.attempt(A, "push", "origin", "main")
        lock_commit = B.out(A, "rev-parse", "HEAD")
        if install_old:
            w = B.tmp / "old branch"
            B.g(A, "branch", "-q", "old-draft", DRAFT14)
            B.g(A, "worktree", "add", "-q", str(w), "old-draft")
            out["install_from_an_old_branch_worktree"] = B.install_hooks(w)
            out["hooks_problems_after"] = hooks_problems(A)
        if how == "commit":
            B.g(A, "rm", "-q", LOCK)
            out["cleanup"] = B.attempt(A, "commit", "-q", "-m", "a cleanup that removes a stray file")
        else:
            out["cleanup"] = B.attempt(A, "revert", "--no-edit", lock_commit)
        out["cleanup_push"] = B.attempt(A, "push", "origin", "main")
        B.g(A, "fetch", "-q", "origin")
        F = B.freeze(A)
        out["origin"] = {"lock_ever": F.ever(A, LOCK, "refs/remotes/origin/main"), "lock_once": F.once(A, LOCK, "refs/remotes/origin/main")}
        return out

    res["control_v1_hooks_revert_of_the_lock"] = timed(lambda: chain(False, "revert"))
    reset_a()
    res["old_branch_hooks_cleanup_committed_on_main"] = timed(lambda: chain(True, "commit"))
    reset_a()
    res["old_branch_hooks_cleanup_by_revert"] = timed(lambda: chain(True, "revert"))
    reset_a()

    # 10. Does a revert or a cherry-pick run the commit hook? (A marker hook in a scratch repository.)
    def which_run():
        r = B.tmp / "markers"
        B.g(B.tmp, "init", "-q", "-b", "main", str(r))
        mark = B.tmp / "marks.txt"
        for h in ("pre-commit", "pre-merge-commit", "commit-msg"):
            (r / ".git" / "hooks" / h).write_text(f"#!/bin/sh\necho {h} >> '{mark}'\n")
            (r / ".git" / "hooks" / h).chmod(0o755)
        B.write(r, "a.txt", "a\n")
        B.g(r, "add", "a.txt")
        B.g(r, "commit", "-q", "-m", "a")
        B.write(r, "b.txt", "b\n")
        B.g(r, "add", "b.txt")
        B.g(r, "commit", "-q", "-m", "b")
        out = {}
        for name, args in (("revert", ("revert", "--no-edit", "HEAD")), ("cherry_pick", ("cherry-pick", "HEAD~1")), ("commit", ("commit", "-q", "--allow-empty", "-m", "c"))):
            mark.write_text("")
            B.g(r, *args, check=False)
            out[name] = mark.read_text().split()
        return out

    res["hooks_run_by_revert_cherry_pick_commit"] = timed(which_run)
    reset_a()

    # 11. The conclusion with V1's hooks, then hooks from before V1: commits after it go through.
    def conclusion():
        pr = A / "research" / "prereg" / "PR-008-level3.md"
        pr.write_text(pr.read_text().replace('status = "registered"', 'status = "concluded"\noutcome = "not met"', 1))
        out = {"conclusion": B.attempt(A, "commit", "-q", "-am", "PR-008 concluded: the suite stopped (a probe)"), "push": B.attempt(A, "push", "origin", "main")}
        hooks_from(A, DRAFT16)
        out["hooks_problems_with_older_hooks"] = hooks_problems(A)
        out["commit_after"] = note(A, "after-the-conclusion")
        return out

    res["conclusion_then_commits_with_older_hooks"] = timed(conclusion)
    reset_a()


try:
    main()
finally:
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    B.done()
print(json.dumps({k: (v.get("seconds") if isinstance(v, dict) else v) for k, v in res.items()}, indent=1))
