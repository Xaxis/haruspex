"""Fourteenth review, probe 1: draft 16's `freeze.hooks_problems` and the refusal in
`freeze.commit` (frozen code), in honest clones and in clones whose hooks git would not run as V1's,
and whether the floor reaches what PR-008 says when the hooks folder is shared by a worktree.

Every scenario starts from a registered scratch clone (`common.Box.setup`). A "step's commit" is the
clone's own `harness/freeze.py` (V1 set) calling `commit`, as every E-028 and E-029 step does.

Output: p1_hooks.json.

    .venv/bin/python dev/l3-review-14/p1_hooks.py
"""

import json
import os
import stat
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import LOCK, Box, timed  # noqa: E402

OUT = Path(__file__).with_suffix(".json")
B = Box("r14-p1-")
res: dict = {}


def step_commit(clone: Path, name: str) -> dict:
    """A step's commit in clone: its freeze's hooks check, then `freeze.commit` of one new file."""
    F = B.freeze(clone)
    bad = F.hooks_problems(clone, F.V1)
    B.write(clone, f"notes/{name}.md", f"a step's output in {name}\n")
    try:
        c = F.commit(clone, f"probe: a step's commit in {name}", f"notes/{name}.md")
        made = {"committed": True, "commit": c[:12]}
    except SystemExit as e:
        made = {"committed": False, "refusal": B.clean(str(e))}
    return {"hooks_problems": bad, **made}


def slip_on_the_freeze(clone: Path) -> list[dict]:
    """A slip in harness/freeze.py that keeps the V1 line, committed without the commit hook (as a
    fast-forward from a branch would bring it), then pushed: V1's check refuses it for good."""
    p = clone / "harness" / "freeze.py"
    p.write_text(p.read_text() + "# a slip that keeps the V1 line\n")
    return [B.attempt(clone, "commit", "-q", "--no-verify", "-am", "a slip in the freeze"), B.attempt(clone, "push", "origin", "main")]


def origin_view(clone: Path, v1: str, paths=()) -> dict:
    B.g(clone, "fetch", "-q", "origin")
    F = B.freeze(clone)
    rev = "refs/remotes/origin/main"
    v = {"registration_problems": [B.clean(p) for p in F.registration(clone, v1, rev)]}
    for p in paths:
        v[p] = {"ever": F.ever(clone, p, rev), "once": F.once(clone, p, rev)}
    return v


def main():
    v1, reg, setup = B.setup()
    res["setup"] = {"v1": v1[:12], "registering_commit": reg[:12], **setup}
    A = B.a

    def reset_a():
        B.g(A, "checkout", "-q", "-f", "main")
        B.g(A, "reset", "-q", "--hard", reg)
        B.g(A, "clean", "-fdq")
        B.g(B.origin, "update-ref", "refs/heads/main", reg)
        B.g(A, "fetch", "-q", "origin")
        B.install_hooks(A)

    res["registering_clone"] = timed(lambda: step_commit(A, "registering"))
    reset_a()

    def fresh_clone():
        c = B.clone("fresh")
        return step_commit(c, "fresh")

    res["fresh_clone_hooks_installed_at_main"] = timed(fresh_clone)

    def no_hooks():
        c = B.clone("nohooks", hooks=False)
        return step_commit(c, "nohooks")

    res["fresh_clone_without_hooks"] = timed(no_hooks)

    def linked_worktree():
        wt = B.tmp / "wt"
        B.g(A, "worktree", "add", "-q", "-b", "wtb", str(wt), "main")
        r = step_commit(wt, "worktree")
        r["git_path_hooks"] = B.clean(B.out(wt, "rev-parse", "--git-path", "hooks"))
        B.g(A, "worktree", "remove", "--force", str(wt))
        B.g(A, "branch", "-q", "-D", "wtb")
        return r

    res["linked_worktree_of_the_registering_clone"] = timed(linked_worktree)

    def hooks_path(kind: str):
        c = B.clone(f"hp-{kind}", hooks=False)
        target = str(B.tmp / "hooks-abs") if kind == "absolute" else ".githooks"
        B.g(c, "config", "core.hooksPath", target)
        inst = B.install_hooks(c)
        r = {"install": inst, "git_path_hooks": B.clean(B.out(c, "rev-parse", "--git-path", "hooks")), **step_commit(c, f"hp-{kind}")}
        r["slip"] = slip_on_the_freeze(c)
        return r

    res["core_hooksPath_absolute"] = timed(lambda: hooks_path("absolute"))
    res["core_hooksPath_relative"] = timed(lambda: hooks_path("relative"))

    def from_subdirectory(relative: bool):
        name = "sub-rel" if relative else "sub-default"
        c = B.clone(name, hooks=False)
        if relative:
            B.g(c, "config", "core.hooksPath", ".githooks")
        inst = B.sh(c / "harness", "sh ../tools/install-hooks.sh")
        found = sorted(str(p.relative_to(c)) for p in c.rglob("pre-push") if ".git/objects" not in str(p))
        r = {"install": inst, "pre_push_files_now_in_the_clone": found, "git_path_hooks_from_the_subdirectory": B.clean(B.out(c / "harness", "rev-parse", "--git-path", "hooks")), **step_commit(c, name)}
        return r

    res["install_hooks_run_from_a_subdirectory_default"] = timed(lambda: from_subdirectory(False))
    res["install_hooks_run_from_a_subdirectory_relative_hooksPath"] = timed(lambda: from_subdirectory(True))

    def draft15_hooks():
        """A clone whose hooks were installed before V1, from draft 15 (086751f)."""
        c = B.clone("d15", hooks=False)
        folder = c / ".git" / "hooks"
        for hook, src in (("pre-commit", "pre-commit"), ("pre-merge-commit", "pre-commit"), ("pre-push", "pre-push")):
            (folder / hook).write_bytes(B.g(c, "cat-file", "blob", f"086751f:tools/{src}").stdout.encode())
            os.chmod(folder / hook, 0o755)
        first = step_commit(c, "d15")
        B.install_hooks(c)
        second = step_commit(c, "d15-again")
        return {"with_draft_15_hooks": first, "after_install_hooks_at_main": second}

    res["hooks_installed_from_draft_15"] = timed(draft15_hooks)

    def non_executable():
        """The hooks as V1 holds them, byte for byte, but pre-push not executable: git ignores it."""
        c = B.clone("noexec")
        hook = c / ".git" / "hooks" / "pre-push"
        os.chmod(hook, stat.S_IRUSR | stat.S_IWUSR | stat.S_IRGRP | stat.S_IROTH)
        r = step_commit(c, "noexec")
        B.g(c, "push", "-q", "origin", "main")  # the step's commit, as an orchestrator pushes it
        r["slip"] = slip_on_the_freeze(c)
        r["origin_after"] = origin_view(c, v1)
        return r

    res["pre_push_not_executable"] = timed(non_executable)
    reset_a()  # origin back at the registering commit: the slip above reached it

    def symlinked():
        c = B.clone("symlink", hooks=False)
        folder = c / ".git" / "hooks"
        for hook, src in (("pre-commit", "pre-commit"), ("pre-merge-commit", "pre-commit"), ("pre-push", "pre-push")):
            (folder / hook).symlink_to(Path("..", "..", "tools", src))
        r = step_commit(c, "symlink")
        r["slip"] = slip_on_the_freeze(c)
        return r

    res["hooks_linked_to_the_working_tree"] = timed(symlinked)

    def crlf():
        """A clone with core.autocrlf=true: the working tree's tools get CRLF line ends."""
        c = B.tmp / "crlf"
        B.g(B.tmp, "clone", "-q", "--shared", "-c", "core.autocrlf=true", str(B.origin), str(c))
        cr = (c / "tools" / "pre-push").read_bytes().count(b"\r")
        inst = B.install_hooks(c)
        return {"carriage_returns_in_working_tree_pre_push": cr, "install": inst, **step_commit(c, "crlf")}

    res["core_autocrlf_true"] = timed(crlf)
    reset_a()

    def shared_folder():
        """The hooks folder is shared by every worktree of a clone. A guard fix waits on a branch
        until L3.6 (D-010, Draft 16); its author tests it in a worktree of the clone that pushes
        main, by installing its hooks there. With main's tools/check.py, which nothing holds,
        changed by an earlier commit, does a slip on main still meet V1's floor?"""
        out: dict = {}
        B.write(A, LOCK, json.dumps({"prereg": "PR-008", "reader_code": {"commit": reg}}) + "\n")
        F = B.freeze(A)
        F.commit(A, "E-029: the lock (PR-008)", LOCK)
        out["lock_pushed"] = B.attempt(A, "push", "origin", "main")
        with_lock = B.out(A, "rev-parse", "HEAD")
        # 1. an ordinary commit to tools/check.py, which no check holds, that loses the output check
        p = A / "tools" / "check.py"
        text = p.read_text()
        old = "    return out + output_problems(freeze, root, v1, tip, where)\n"
        assert text.count(old) == 1
        p.write_text(text.replace(old, "    return out  # output_problems moved to a helper (not yet called)\n"))
        out["check_refactor_commit"] = B.attempt(A, "commit", "-q", "-am", "tools/check.py: a refactoring that drops the output check")
        out["check_refactor_push"] = B.attempt(A, "push", "origin", "main")
        refactored = B.out(A, "rev-parse", "HEAD")
        # control: with V1's hooks installed, a cleanup that removes the lock meets V1's floor
        B.g(A, "rm", "-q", LOCK)
        out["control_cleanup_commit"] = B.attempt(A, "commit", "-q", "-m", "a cleanup")
        out["control_cleanup_push_with_v1s_hook"] = B.attempt(A, "push", "origin", "main")
        B.g(A, "reset", "-q", "--hard", refactored)
        # 2. a guard fix on a branch, in a worktree of the same clone, its hooks installed to test it
        wt = B.tmp / "guard-fix"
        B.g(A, "worktree", "add", "-q", "-b", "guard-fix", str(wt), with_lock)
        h = wt / "tools" / "pre-push"
        t = h.read_text()
        h.write_text(t.replace("""re.compile(r'^V1 = "([0-9a-f]{40})"$', re.M)""", """re.compile(r'^V1 = "([0-9a-f]{40})"$')"""))
        out["guard_fix_commit_on_its_branch"] = B.attempt(wt, "commit", "-q", "-am", "tools/pre-push: tidy the V1 pattern (on a branch until L3.6)")
        out["guard_fix_hooks_installed_in_its_worktree"] = B.install_hooks(wt)
        out["main_worktree_hooks_problems_now"] = B.freeze(A).hooks_problems(A, v1)
        out["a_step_in_the_main_worktree"] = step_commit(A, "after-branch-install")
        B.g(A, "reset", "-q", "--hard", refactored)
        # 3. the same cleanup, pushed from the main worktree
        B.g(A, "rm", "-q", LOCK)
        out["cleanup_commit"] = B.attempt(A, "commit", "-q", "-m", "a cleanup")
        out["cleanup_push_with_the_branch_hook"] = B.attempt(A, "push", "origin", "main", keep_all=True)
        out["origin_after"] = origin_view(A, v1, [LOCK])
        B.g(A, "worktree", "remove", "--force", str(wt))
        return out

    res["hooks_folder_shared_with_a_branch_worktree"] = timed(shared_folder)


if __name__ == "__main__":
    try:
        main()
    except BaseException as e:  # noqa: BLE001
        res["probe_error"] = B.clean(f"{type(e).__name__}: {e}")
        raise
    finally:
        B.done()
        OUT.write_text(json.dumps(res, indent=1) + "\n")
