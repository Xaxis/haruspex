"""Eleventh review, probe 1: does the frozen files' guard (tools/check.py, its hooks) agree with the
freeze (`harness/freeze.py`, `registration` and the steps' file check) in every case, and can it
refuse an honest push or be passed by accident?

A clone of this branch (`git clone --shared`, objects borrowed, nothing written to this repository)
is registered with the real `tools/register.py`, given the real hooks with `tools/install-hooks.sh`,
and pushes to a local bare origin. Commits carry a test identity, and git's global and system
configuration are replaced by an empty file, so no other hook or identity plays a part. Each
scenario starts from the registered state on main and origin, does what an honest or careless
session could do, and records:

- whether each commit and merge went through the hooks (pre-commit, pre-merge-commit);
- whether `git push origin main` went through pre-push;
- the freeze's view of the result: `freeze.registration` at HEAD, whether HEAD's freeze sets V1,
  and which file a step loads differs from V1 (what every step would refuse on).

Output: p1_guard.json.

    .venv/bin/python dev/l3-review-11/p1_guard.py
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from harness import freeze  # noqa: E402
from harness import level3_score as S  # noqa: E402

TMP = Path(tempfile.mkdtemp(prefix="r11-p1-"))
CLONE, ORIGIN = TMP / "repo", TMP / "origin.git"
GITCONFIG = TMP / "gitconfig"
ENV = {
    **{k: v for k, v in os.environ.items() if not k.startswith("GIT_")},
    "GIT_CONFIG_GLOBAL": str(GITCONFIG), "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
    "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid",
    "PYTHONPYCACHEPREFIX": str(TMP / "pyc"),
}
FILES = sorted({freeze.ME, *S.PLANTER_FILES, *S.READER_FILES})
os.environ.update({k: v for k, v in ENV.items() if k.startswith("GIT_")})  # freeze.git and freeze.commit read os.environ
for k in [k for k in os.environ if k.startswith("GIT_") and k not in ENV]:
    del os.environ[k]


def clean(s: str) -> str:
    return s.replace(str(TMP), "<tmp>").replace(str(ROOT), "<repo>").replace(str(Path.home()), "<home>")


def g(cwd, *args, check=True):
    r = subprocess.run(["git", *args], cwd=cwd, env=ENV, capture_output=True, text=True)
    if check and r.returncode:
        raise RuntimeError(clean(f"git {' '.join(args)}: {r.stderr}"))
    return r


def out(cwd, *args):
    return g(cwd, *args).stdout.strip()


def attempt(cwd, *args) -> dict:
    """A git command that hooks may refuse: whether it went through, and why not."""
    r = g(cwd, *args, check=False)
    lines = [ln for ln in clean(r.stderr).splitlines() if "is not as V1" in ln or "sets V1" in ln or "Traceback" in ln or "rejected" in ln or "error" in ln.lower()]
    if r.returncode and not lines:
        lines = clean(r.stderr + r.stdout).strip().splitlines()[-3:]
    return {"command": "git " + " ".join(a if len(a) < 40 else a[:12] for a in args), "went_through": r.returncode == 0, "why_not": lines[:3]}


def edit(rel: str, suffix: str = "# a slip\n", root=CLONE) -> None:
    p = root / rel
    p.write_text(p.read_text() + suffix)


def view(v1: str) -> dict:
    """What the freeze, and so every step, makes of HEAD."""
    reg = freeze.registration(CLONE, v1)
    line = [ln for ln in (CLONE / freeze.ME).read_text().split("\n") if ln.startswith("V1 = ")]
    changed = [f for f in FILES if (CLONE / f).read_bytes() != freeze.frozen(CLONE, v1, f)]
    return {"registration_problems": [clean(p) for p in reg], "head_sets_v1": line == [f'V1 = "{v1}"'], "frozen_files_changed": changed,
            "steps_would_run": not reg and not changed and line == [f'V1 = "{v1}"']}


def setup() -> tuple[str, str]:
    GITCONFIG.write_text("")
    g(TMP, "init", "-q", "--bare", str(ORIGIN))
    g(TMP, "clone", "-q", "--shared", "--single-branch", "--branch", "l3-draft13", str(ROOT), str(CLONE))
    g(CLONE, "branch", "-q", "-m", "main")
    g(CLONE, "remote", "set-url", "origin", str(ORIGIN))
    g(CLONE, "config", "remote.origin.fetch", "+refs/heads/*:refs/remotes/origin/*")
    g(CLONE, "update-ref", "-d", "refs/remotes/origin/l3-draft13")
    v1 = out(CLONE, "rev-parse", "HEAD")
    g(CLONE, "push", "-q", "origin", "main")
    subprocess.run(["sh", "tools/install-hooks.sh"], cwd=CLONE, env=ENV, check=True, capture_output=True)
    r = subprocess.run([sys.executable, "tools/register.py", v1], cwd=CLONE, env=ENV, capture_output=True, text=True)
    assert r.returncode == 0, clean(r.stdout + r.stderr)
    reg = out(CLONE, "rev-parse", "HEAD")
    assert g(CLONE, "push", "-q", "origin", "main", check=False).returncode == 0
    g(CLONE, "fetch", "-q", "origin")
    return v1, reg


def reset(reg: str) -> None:
    for args in (["merge", "--abort"], ["cherry-pick", "--abort"], ["revert", "--abort"]):
        g(CLONE, *args, check=False)
    for wt in out(CLONE, "worktree", "list", "--porcelain").split("\n"):
        if wt.startswith("worktree ") and Path(wt[9:]) != CLONE:
            g(CLONE, "worktree", "remove", "--force", wt[9:], check=False)
    g(CLONE, "checkout", "-q", "-f", "main")
    g(CLONE, "reset", "-q", "--hard", reg)
    g(CLONE, "clean", "-fdq")
    for b in out(CLONE, "for-each-ref", "--format=%(refname:short)", "refs/heads").split():
        if b != "main":
            g(CLONE, "branch", "-q", "-D", b)
    g(ORIGIN, "update-ref", "refs/heads/main", reg)
    g(CLONE, "fetch", "-q", "origin")


def scenarios(v1: str, reg: str) -> dict:
    res = {}

    def run(name, fn):
        reset(reg)
        t0 = time.time()
        try:
            r = fn()
        except Exception as e:  # noqa: BLE001
            r = {"probe_error": clean(repr(e))}
        r["seconds"] = round(time.time() - t0, 1)
        res[name] = r

    def unrelated():
        edit("research/limitations.md", "\nA note.\n")
        c = attempt(CLONE, "commit", "-q", "-am", "an unrelated change")
        return {"commit": c, "push": attempt(CLONE, "push", "-q", "origin", "main"), "freeze": view(v1)}

    def frozen_on_main():
        edit("haruspex/organisms.py")
        return {"commit": attempt(CLONE, "commit", "-q", "-am", "a slip on main"), "freeze": view(v1)}

    def cherry_pick_freeze():
        g(CLONE, "checkout", "-q", "-b", "side")
        edit(freeze.ME)
        side = attempt(CLONE, "commit", "-q", "-am", "work on a branch touches the freeze")
        g(CLONE, "checkout", "-q", "main")
        pick = attempt(CLONE, "cherry-pick", "side")
        return {"branch_commit": side, "cherry_pick_on_main": pick, "pre_commit_ran": not pick["went_through"], "push": attempt(CLONE, "push", "-q", "origin", "main"), "freeze": view(v1)}

    def revert_registration():
        r1 = attempt(CLONE, "revert", "--no-edit", reg)
        p1 = attempt(CLONE, "push", "-q", "origin", "main")
        v_after = view(v1)
        r2 = attempt(CLONE, "revert", "--no-edit", "HEAD")
        p2 = attempt(CLONE, "push", "-q", "origin", "main")
        return {"revert_registration": r1, "push": p1, "freeze_after_revert": v_after, "revert_the_revert": r2, "push_again": p2, "freeze_after_reregistering": view(v1)}

    def second_registration():
        time.sleep(1.1)  # another second: another commit
        g(CLONE, "checkout", "-q", "-b", "again", v1)
        r = subprocess.run([sys.executable, "tools/register.py", v1], cwd=CLONE, env=ENV, capture_output=True, text=True)
        again = out(CLONE, "rev-parse", "HEAD")
        g(CLONE, "checkout", "-q", "main")
        m = attempt(CLONE, "merge", "--no-edit", "again")
        return {"register_again_in_another_clone": {"went_through": r.returncode == 0, "same_tree_as_registering_commit": out(CLONE, "rev-parse", f"{again}^{{tree}}") == out(CLONE, "rev-parse", f"{reg}^{{tree}}"), "another_commit": again != reg},
                "merge": m, "push": attempt(CLONE, "push", "-q", "origin", "main"), "freeze": view(v1)}

    def amended_registration():
        g(CLONE, "reset", "-q", "--hard", v1)
        g(ORIGIN, "update-ref", "refs/heads/main", v1)
        r = subprocess.run([sys.executable, "tools/register.py", v1], cwd=CLONE, env=ENV, capture_output=True, text=True)
        edit("STATUS.md", "\nRegistered.\n")
        a = attempt(CLONE, "commit", "-q", "--amend", "--no-edit", "-a")
        return {"register": r.returncode == 0, "amend_with_status": a, "push": attempt(CLONE, "push", "-q", "origin", "main"), "freeze": view(v1)}

    def registration_by_hand_with_a_slip():
        g(CLONE, "reset", "-q", "--hard", v1)
        g(ORIGIN, "update-ref", "refs/heads/main", v1)
        me = CLONE / freeze.ME
        me.write_text(me.read_text().replace("\nV1 = None\n", f'\nV1 = "{v1}" \n', 1))
        pr = CLONE / freeze.PREREG
        pr.write_text(pr.read_text().replace('status = "draft"', 'status = "registered"', 1))
        c = attempt(CLONE, "commit", "-q", "-am", "register PR-008 by hand, a trailing space")
        return {"commit": c, "push": attempt(CLONE, "push", "-q", "origin", "main"), "freeze": view(v1)}

    def concluded_early():
        pr = CLONE / freeze.PREREG
        pr.write_text(pr.read_text().replace('status = "registered"', 'status = "concluded"', 1))
        c1 = attempt(CLONE, "commit", "-q", "-am", "PR-008 concluded, before any verdicts")
        edit(freeze.ME)
        c2 = attempt(CLONE, "commit", "-q", "-am", "then the freeze changes")
        return {"conclude": c1, "touch_freeze": c2, "push": attempt(CLONE, "push", "-q", "origin", "main"), "freeze": view(v1)}

    def change_and_revert_on_a_later_branch():
        g(CLONE, "checkout", "-q", "-b", "later")
        edit("haruspex/organisms.py")
        c1 = attempt(CLONE, "commit", "-q", "-am", "a change on a branch begun after V1")
        c2 = attempt(CLONE, "revert", "--no-edit", "HEAD")
        g(CLONE, "checkout", "-q", "main")
        m = attempt(CLONE, "merge", "--ff-only", "later")
        return {"branch": [c1, c2], "fast_forward": m, "push": attempt(CLONE, "push", "-q", "origin", "main"), "freeze": view(v1)}

    def early_branch_touching_the_freeze():
        g(CLONE, "checkout", "-q", "-b", "early", f"{v1}^")
        edit(freeze.ME, "# work begun before V1\n")
        c = attempt(CLONE, "commit", "-q", "-am", "early work on the freeze")
        g(CLONE, "checkout", "-q", "main")
        m = attempt(CLONE, "merge", "--no-edit", "early")
        auto = {"merge_refused": not m["went_through"], "merge": m}
        g(CLONE, "checkout", reg, "--", freeze.ME)
        resolved = attempt(CLONE, "commit", "-q", "--no-edit")
        return {"branch_commit": c, "automatic_merge": auto, "merge_keeping_mains_freeze": resolved, "push": attempt(CLONE, "push", "-q", "origin", "main"), "freeze": view(v1)}

    def push_from_a_worktree_with_an_older_check():
        old = TMP / "wt-old"
        g(CLONE, "worktree", "add", "-q", "-b", "old", str(old), reg)
        (old / "tools" / "check.py").write_text(subprocess.run(["git", "show", "rl-replication:tools/check.py"], cwd=ROOT, capture_output=True, text=True, check=True).stdout)
        c0 = attempt(old, "commit", "-q", "-am", "a branch whose tools/check.py predates draft 13 (the RL branch's)")
        g(CLONE, "checkout", "-q", "-b", "side")
        edit("haruspex/organisms.py")  # a slip the current push check does catch
        g(CLONE, "commit", "-q", "-am", "work on a branch touches a frozen file")
        g(CLONE, "checkout", "-q", "main")
        pick = attempt(CLONE, "cherry-pick", "side")
        from_main = attempt(CLONE, "push", "-q", "origin", "main")
        push = attempt(old, "push", "-q", "origin", "main")
        return {"old_branch_commit": c0, "cherry_pick_on_main": pick, "push_from_mains_own_checkout": from_main, "push_of_main_from_the_other_worktree": push, "freeze": view(v1)}

    def fast_forward_of_a_later_branch_touching_the_freeze():
        g(CLONE, "checkout", "-q", "-b", "docs")
        me = CLONE / freeze.ME
        me.write_text(me.read_text().replace('"""Level 3\'s freeze (PR-008).', '"""Level 3\'s freeze (PR-008), a docstring fixed.', 1))
        c = attempt(CLONE, "commit", "-q", "-am", "a typo in the freeze's docstring, on a branch")
        g(CLONE, "checkout", "-q", "main")
        m = attempt(CLONE, "merge", "--no-edit", "docs")  # git's default: a fast-forward, no hook
        sys.path.insert(0, str(ROOT / "tools"))
        import check as C
        direct = C.push_problems(CLONE, [f"refs/heads/main {out(CLONE, 'rev-parse', 'HEAD')} refs/heads/main {reg}"])
        return {"branch_commit": c, "merge": m, "merge_was_a_fast_forward": out(CLONE, "rev-list", "--count", "--merges", f"{reg}..HEAD") == "0",
                "push_problems_called_directly": direct, "wanted_freeze_blob_is_the_pushed_commits": C.wanted(CLONE, "HEAD")[freeze.ME] == out(CLONE, "rev-parse", f"HEAD:{freeze.ME}"),
                "push": attempt(CLONE, "push", "-q", "origin", "main"), "freeze": view(v1)}

    def branch_begun_at_v1():
        g(CLONE, "checkout", "-q", "-b", "atv1", v1)
        edit("research/limitations.md", "\nWork begun on main at V1, before the registering commit landed.\n")
        c = attempt(CLONE, "commit", "-q", "-am", "unrelated work begun at V1")
        g(CLONE, "checkout", "-q", "main")
        m = attempt(CLONE, "merge", "--no-ff", "--no-edit", "atv1")
        return {"branch_commit": c, "merge": m, "push": attempt(CLONE, "push", "-q", "origin", "main"), "freeze": view(v1)}

    def force_push_and_deletion():
        edit("research/limitations.md", "\nA note.\n")
        attempt(CLONE, "commit", "-q", "-am", "an unrelated change")
        p0 = attempt(CLONE, "push", "-q", "origin", "main")
        g(CLONE, "reset", "-q", "--hard", reg)
        force = attempt(CLONE, "push", "-q", "-f", "origin", "main")
        delete = attempt(CLONE, "push", "-q", "origin", ":main")
        return {"push": p0, "force_push_back_to_the_registering_commit": force, "delete_main": delete,
                "note": "GitHub's record would show a force_push and a branch_deletion: main_only_moved_forward fails, and Level 3 fails on this suite"}

    def a_step_commit():
        (CLONE / "experiments" / "E-029-s3-read" / "lock.json").write_text(json.dumps({"prereg": "PR-008", "readings_commitment": "0" * 64}, indent=1) + "\n")
        t0 = time.time()
        c = freeze.commit(CLONE, "E-029: the lock (PR-008)", "experiments/E-029-s3-read/lock.json")
        dt = time.time() - t0
        return {"step_commit_through_the_hook": bool(c), "commit_seconds_with_the_hook": round(dt, 1), "push": attempt(CLONE, "push", "-q", "origin", "main"), "freeze": view(v1)}

    for name, fn in [("unrelated", unrelated), ("frozen_file_on_main", frozen_on_main), ("cherry_pick_touching_the_freeze", cherry_pick_freeze),
                     ("revert_of_the_registration", revert_registration), ("a_second_registering_commit_merged", second_registration),
                     ("registering_commit_amended", amended_registration), ("registering_commit_by_hand_with_a_slip", registration_by_hand_with_a_slip),
                     ("concluded_before_the_verdicts", concluded_early), ("change_and_revert_on_a_branch_begun_after_v1", change_and_revert_on_a_later_branch),
                     ("branch_begun_before_v1_touching_the_freeze", early_branch_touching_the_freeze),
                     ("push_from_a_worktree_with_an_older_check", push_from_a_worktree_with_an_older_check),
                     ("fast_forward_of_a_branch_begun_after_v1_touching_the_freeze", fast_forward_of_a_later_branch_touching_the_freeze),
                     ("branch_begun_at_v1_merged", branch_begun_at_v1),
                     ("force_push_and_deletion_of_main", force_push_and_deletion), ("a_step_commit", a_step_commit)]:
        run(name, fn)
    return res


def main():
    t0, c0 = time.time(), time.process_time()
    try:
        v1, reg = setup()
        res = {"setup": {"registered_with_tools_register_py": True, "hooks": sorted(p.name for p in (CLONE / ".git" / "hooks").iterdir() if not p.name.endswith(".sample")), "registration_problems": freeze.registration(CLONE, v1)}}
        res.update(scenarios(v1, reg))
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    res["wall_seconds"] = round(time.time() - t0, 1)
    (Path(__file__).parent / "p1_guard.json").write_text(json.dumps(res, indent=1) + "\n")
    summary = {k: {"push": v.get("push", {}).get("went_through") if isinstance(v.get("push"), dict) else None, "steps_would_run": v.get("freeze", {}).get("steps_would_run")} for k, v in res.items() if isinstance(v, dict) and k != "setup"}
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
