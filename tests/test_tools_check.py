"""The public-record check (tools/check.py) looks at every tracked text file, whatever its suffix."""

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("check", ROOT / "tools" / "check.py")
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)


def test_text_is_recognized_by_content_not_only_by_suffix(tmp_path):
    timing = tmp_path / "p1.time"
    timing.write_text('\tCommand being timed: "python p1.py"\n')
    log = tmp_path / "run.log"
    log.write_text("trained\n")
    weights = tmp_path / "weights.pt"
    weights.write_bytes(b"PK\x03\x04\x00\x00binary")
    latin = tmp_path / "data.bin"
    latin.write_bytes(bytes([0xFF, 0xFE, 0x41]))
    assert C.is_text(timing) and C.is_text(log)
    assert not C.is_text(weights) and not C.is_text(latin)
    assert C.is_text(tmp_path / "missing.md")  # a known suffix needs no reading


def test_a_local_path_in_an_unlisted_suffix_is_caught():
    home = "/" + "home"  # assembled, so this file holds no local path itself
    assert C.LOCAL.search(f'Command being timed: "{home}/someone/.venv/bin/python run.py"')


import hashlib  # noqa: E402
import json  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
import sys  # noqa: E402

import pytest  # noqa: E402

sys.path.insert(0, str(ROOT))
from harness import level3_score as S  # noqa: E402

FILES = ("harness/freeze.py", "harness/level3_score.py", "research/prereg/PR-008-level3.md")


def sh(root, *args, input=None, check=True):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=root, capture_output=True, text=True, check=check, input=input)


def git(root, *args):
    return sh(root, *args).stdout.strip()


@pytest.fixture
def frozen(tmp_path):
    """A repository with the real freeze, lists, PR-008 and tools: a base, V1 its child, and the
    registering commit V1's child, on main."""
    root = tmp_path / "repo"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    for f in (*FILES, *(f"tools/{t}" for t in ("check.py", "pre-push", "pre-commit", "install-hooks.sh"))):
        (root / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / f, root / f)
    (root / "tools" / "registry.py").write_text("import sys\nsys.exit(0)\n")  # the public-record check's registry, stubbed
    (root / "research" / "bibliography.toml").write_text("")
    (root / "notes.md").write_text("notes\n")
    git(root, "add", ".")
    git(root, "commit", "-q", "-m", "base")
    (root / "notes.md").write_text("notes at V1\n")
    git(root, "commit", "-q", "-am", "V1")
    v1 = git(root, "rev-parse", "HEAD")
    me, pr = root / FILES[0], root / FILES[2]
    assert "\nV1 = None\n" in me.read_text() and 'status = "draft"' in pr.read_text()
    me.write_text(me.read_text().replace("\nV1 = None\n", f'\nV1 = "{v1}"\n', 1))
    pr.write_text(pr.read_text().replace('status = "draft"', 'status = "registered"', 1))
    git(root, "commit", "-q", "-am", "register PR-008")
    return {"root": root, "v1": v1, "reg": git(root, "rev-parse", "HEAD")}


def push(f, local="HEAD", remote=None):
    root = f["root"]
    return C.push_problems(root, [f"refs/heads/main {git(root, 'rev-parse', local)} refs/heads/main {remote or f['reg']}"])


def conclude(root, outcome=None, verdicts=False):
    pr = root / FILES[2]
    text = pr.read_text().replace('status = "registered"', 'status = "concluded"' + (f'\noutcome = "{outcome}"' if outcome else ""), 1)
    pr.write_text(text)
    if verdicts:
        v = root / C.VERDICTS
        v.parent.mkdir(parents=True, exist_ok=True)
        v.write_text("{}\n")
        git(root, "add", C.VERDICTS)
    git(root, "commit", "-q", "--no-verify", "-am", "PR-008 concluded")


def test_the_frozen_files_are_the_steps_lists_and_bind_only_while_registered(frozen):
    """The tenth review's B-2: the files are every one a Level 3 step loads, read from V1; a commit
    on main is checked against V1's freeze, not against the commit's own (the eleventh's B-1)."""
    root, v1 = frozen["root"], frozen["v1"]
    assert set(C.frozen_files(root, v1)) == {"harness/freeze.py", *S.PLANTER_FILES, *S.READER_FILES}
    hook = root / ".git" / "hooks" / "pre-push"
    assert not hook.exists() and any("pre-push hook is not V1's" in p for p in C.frozen_problems(root))  # the fourteenth review's S-2
    subprocess.run(["sh", "tools/install-hooks.sh"], cwd=root, check=True, capture_output=True)
    assert C.frozen_problems(root) == []
    hook.chmod(0o644)  # git would skip it (the fourteenth review's S-1)
    assert C.frozen_problems(root) == [f"this clone's installed pre-push hook is not V1's or not executable, so V1's check would not judge its pushes: run sh tools/install-hooks.sh at main (PR-008)"]
    hook.chmod(0o755)
    for f, slip in ((FILES[1], "# a slip\n"), (FILES[0], "# a slip that keeps the V1 line\n")):
        (root / f).write_text((root / f).read_text() + slip)
        git(root, "add", f)
        assert C.frozen_problems(root) == [f"this commit: {f} is not as V1 holds it ({C.GUARDED})"]
        git(root, "checkout", "-q", "-B", "other")  # work on another branch waits to be merged
        assert C.frozen_problems(root) == []
        git(root, "checkout", "-q", "main")
        git(root, "reset", "-q", "--hard")
    (root / "notes.md").write_text("an unrelated change\n")
    git(root, "add", "notes.md")
    assert C.frozen_problems(root) == []
    pr = root / FILES[2]
    pr.write_text(pr.read_text().replace('status = "registered"', 'status = "concluded"', 1))
    git(root, "add", FILES[2])
    assert "PR-008's status changes" in C.frozen_problems(root)[0]  # concluded alone (the eleventh's m-6)
    git(root, "reset", "-q", "--hard")
    git(root, "checkout", "-q", "--detach", v1)
    assert C.frozen_problems(root) == []  # not on main


def test_a_push_that_touches_the_freeze_even_reverted_is_refused(frozen):
    """The tenth review's B-2 (its p8 a and c): a commit after V1 that holds the freeze otherwise,
    reverted or not, would end Level 3 for good; the push that brings it in is refused, by the
    freeze's own registration check."""
    root = frozen["root"]
    me = root / FILES[0]
    me.write_text(me.read_text() + "# a slip\n")
    git(root, "commit", "-q", "-am", "a slip")
    assert any("is not as V1 holds it" in p for p in push(frozen))  # the eleventh's B-1: not reverted
    git(root, "revert", "--no-edit", "HEAD")
    out = push(frozen)
    assert len(out) == 1 and "a commit in the history sets V1 otherwise than to V1 with V1's harness/freeze.py" in out[0]
    git(root, "reset", "-q", "--hard", frozen["reg"])
    (root / "notes.md").write_text("an unrelated change\n")
    git(root, "commit", "-q", "-am", "an unrelated change")
    assert push(frozen) == [] and push(frozen, remote="0" * 40) == []


def test_a_branch_begun_before_v1_merges_only_if_main_keeps_v1s_files(frozen):
    """A branch from before V1 (the RL replication's, say) may be merged if the merge leaves the
    frozen files as V1 holds them; one that changes them waits until Level 3 is concluded, with the
    verdicts or a stated outcome (the eleventh review's m-6)."""
    root = frozen["root"]
    base = git(root, "rev-parse", f"{frozen['v1']}^")
    git(root, "checkout", "-q", "-b", "early", base)
    (root / "early.md").write_text("work begun before V1\n")
    git(root, "add", "early.md")
    git(root, "commit", "-q", "-m", "early work")
    git(root, "checkout", "-q", "main")
    git(root, "merge", "-q", "--no-ff", "--no-edit", "early")
    assert push(frozen) == []
    git(root, "reset", "-q", "--hard", frozen["reg"])
    git(root, "checkout", "-q", "early")
    lists = root / FILES[1]
    lists.write_text(lists.read_text() + "# changed on the early branch\n")
    git(root, "commit", "-q", "-am", "early change to a frozen file")
    git(root, "checkout", "-q", "main")
    git(root, "merge", "-q", "--no-ff", "--no-edit", "early")
    assert any("harness/level3_score.py is not as V1 holds it" in p for p in push(frozen))
    merged = git(root, "rev-parse", "HEAD")
    conclude(root)
    assert any("PR-008's status is 'concluded'" in p for p in push(frozen))
    for kw in ({"outcome": "not met"}, {"verdicts": True}):
        git(root, "reset", "-q", "--hard", merged)
        conclude(root, **kw)
        assert push(frozen) == []


@pytest.fixture
def hooked(frozen, tmp_path):
    """The frozen repository with the real hooks installed (tools/install-hooks.sh) and a bare
    origin, V1 then the registering commit pushed through the pre-push hook: the registering push
    is the first the guard judges."""
    root = frozen["root"]
    origin = tmp_path / "origin.git"
    git(tmp_path, "init", "-q", "--bare", "-b", "main", str(origin))
    git(root, "remote", "add", "origin", str(origin))
    subprocess.run(["sh", "tools/install-hooks.sh"], cwd=root, check=True, capture_output=True)
    assert git(root, "config", "pull.rebase") == "false"
    assert sh(root, "push", "-q", "origin", frozen["v1"] + ":refs/heads/main").returncode == 0
    r = sh(root, "push", "-q", "origin", "main", check=False)
    assert r.returncode == 0 and "check --push: 0 problem(s)" in r.stdout + r.stderr, r.stderr
    git(root, "fetch", "-q", "origin")
    return {**frozen, "origin": origin, "tip": frozen["reg"]}


def pushed(root, *args):
    r = sh(root, "push", "-q", *(args or ("origin", "main")), check=False)
    return r.returncode == 0, r.stderr


def slip(root, f=FILES[0], text="# a slip that keeps the V1 line\n"):
    (root / f).write_text((root / f).read_text() + text)


def test_a_slip_brought_to_main_without_a_commit_hook_is_refused_at_the_push(hooked):
    """The eleventh review's B-1 (its p1): a cherry-pick and a fast-forward run no commit hook, and
    a change to harness/freeze.py that keeps the V1 line went through the push."""
    root = hooked["root"]
    git(root, "checkout", "-q", "-b", "side")
    slip(root)
    git(root, "commit", "-q", "--no-verify", "-am", "work on a branch touches the freeze")
    git(root, "checkout", "-q", "main")
    git(root, "cherry-pick", "side")  # no pre-commit hook runs
    ok, err = pushed(root)
    assert not ok and "harness/freeze.py is not as V1 holds it" in err
    git(root, "reset", "-q", "--hard", hooked["tip"])
    git(root, "merge", "-q", "side")  # a fast-forward
    assert git(root, "rev-list", "--count", "--merges", f"{hooked['tip']}..HEAD") == "0"
    ok, err = pushed(root)
    assert not ok and "harness/freeze.py is not as V1 holds it" in err


def test_the_registration_undone_or_made_twice_is_refused_at_the_push(hooked):
    """The eleventh review's B-1: a revert of the registering commit, a second registering commit
    merged in, an amended registering commit and one made by hand with a slip all went through."""
    root, v1, reg, tip = hooked["root"], hooked["v1"], hooked["reg"], hooked["tip"]
    git(root, "revert", "--no-edit", reg)
    ok, err = pushed(root)
    assert not ok and "does not set V1 as the registration does" in err
    git(root, "reset", "-q", "--hard", tip)
    git(root, "checkout", "-q", "-b", "again", v1)
    me, pr = root / FILES[0], root / FILES[2]
    me.write_text(me.read_text().replace("\nV1 = None\n", f'\nV1 = "{v1}"\n', 1))
    pr.write_text(pr.read_text().replace('status = "draft"', 'status = "registered"', 1))
    git(root, "commit", "-q", "--no-verify", "--date=2001-01-01T00:00:00", "-am", "register again, in another clone")
    git(root, "checkout", "-q", "main")
    git(root, "merge", "-q", "--no-edit", "again")
    ok, err = pushed(root)
    assert not ok and "2 commits in the history set V1" in err
    for hand in ("amended", "by hand"):
        git(root, "reset", "-q", "--hard", v1)
        git(hooked["origin"], "update-ref", "refs/heads/main", v1)  # as before the registering push
        me.write_text(me.read_text().replace("\nV1 = None\n", f'\nV1 = "{v1}"' + (" \n" if hand == "by hand" else "\n"), 1))
        pr.write_text(pr.read_text().replace('status = "draft"', 'status = "registered"', 1))
        if hand == "amended":
            (root / "notes.md").write_text("STATUS, amended into the registering commit\n")
        git(root, "commit", "-q", "--no-verify", "-am", f"register PR-008, {hand}")
        ok, err = pushed(root)
        assert not ok and ("changes more than" in err if hand == "amended" else "does not set V1 as the registration does" in err)


def test_main_is_never_deleted_or_rewritten(hooked):
    """The eleventh review's B-1: a force push and a deletion of main went through."""
    root = hooked["root"]
    (root / "notes.md").write_text("a note\n")
    git(root, "commit", "-q", "-am", "an unrelated change")
    assert pushed(root) == (True, "")
    git(root, "reset", "-q", "--hard", hooked["tip"])
    ok, err = pushed(root, "-f", "origin", "main")
    assert not ok and "main only moves forward" in err
    ok, err = pushed(root, "origin", ":main")
    assert not ok and "main is never deleted" in err
    assert git(hooked["origin"], "rev-parse", "main") != hooked["tip"]


def test_a_push_from_a_worktree_with_an_older_check_is_still_checked(hooked, tmp_path):
    """The eleventh review's S-2: the hook ran the pushing worktree's tools/check.py, and a worktree
    on an older branch let a slip through. It now runs the pushed tip's and the remote main's."""
    root = hooked["root"]
    old = tmp_path / "wt-old"
    git(root, "worktree", "add", "-q", "-b", "old", str(old), hooked["tip"])
    (old / "tools" / "check.py").write_text("import sys\nsys.exit(0)\n")  # a check from before the guard
    git(old, "commit", "-q", "-am", "an older branch's check")
    slip(root, FILES[1])
    git(root, "commit", "-q", "--no-verify", "-am", "a slip on main")
    ok, err = pushed(old, "origin", "main")
    assert not ok and "harness/level3_score.py is not as V1 holds it" in err


def test_merges_that_keep_v1s_files_pass_whatever_their_branch_held(hooked):
    """The eleventh review's m-4 and m-1: a branch begun at V1 holds V1's own freeze, and one begun
    after V1 may change a frozen file and change it back; the freeze accepts both, and so does the
    guard."""
    root = hooked["root"]
    git(root, "checkout", "-q", "-b", "atv1", hooked["v1"])
    (root / "atv1.md").write_text("work begun at V1, before the registering commit landed\n")
    git(root, "add", "atv1.md")
    git(root, "commit", "-q", "-m", "work begun at V1")
    git(root, "checkout", "-q", "main")
    git(root, "merge", "-q", "--no-ff", "--no-edit", "atv1")
    assert pushed(root) == (True, "")
    git(root, "checkout", "-q", "-b", "later")
    slip(root, FILES[1])
    git(root, "commit", "-q", "--no-verify", "-am", "a change on a later branch")
    git(root, "revert", "--no-edit", "HEAD")
    git(root, "checkout", "-q", "main")
    git(root, "merge", "-q", "--ff-only", "later")
    assert pushed(root) == (True, "")


def test_a_conclusion_lifts_the_guard_only_with_the_verdicts_or_a_stated_outcome(hooked):
    """The eleventh review's m-6: PR-008 set to concluded before any verdicts ended the guard."""
    root, tip = hooked["root"], hooked["tip"]
    conclude(root)
    slip(root)
    git(root, "commit", "-q", "--no-verify", "-am", "then the freeze changes")
    ok, err = pushed(root)
    assert not ok and "PR-008's status is 'concluded'" in err
    for kw in ({"outcome": "not met"}, {"verdicts": True}):
        git(root, "reset", "-q", "--hard", tip)
        conclude(root, **kw)
        slip(root)
        git(root, "commit", "-q", "-am", "after L3.6, the freeze may change")
        assert pushed(root) == (True, "")
        git(hooked["origin"], "update-ref", "refs/heads/main", tip)


def test_a_rebase_that_strands_a_run_record_is_refused_and_a_merge_passes(hooked, tmp_path):
    """The eleventh review's S-1: steps committed on top of each other in a clone, main moved, and
    the rejected push was reconciled by a rebase: the second record names a commit main never
    holds, and fails for good. The push is refused; a merge keeps every record's commit."""
    root, tip = hooked["root"], hooked["tip"]
    for aid in ("aa", "bb"):
        rec = root / "experiments" / "E-029-s3-read" / "runs" / f"rerun-{aid}" / "result.json"
        rec.parent.mkdir(parents=True, exist_ok=True)
        rec.write_text(json.dumps({"status": "completed", "code": {"commit": git(root, "rev-parse", "HEAD")}}) + "\n")
        git(root, "add", str(rec.relative_to(root)))
        git(root, "commit", "-q", "-m", f"E-029: rerun {aid} (PR-008)")
    steps = git(root, "rev-parse", "HEAD")
    other = tmp_path / "other"
    git(tmp_path, "clone", "-q", str(hooked["origin"]), str(other))
    subprocess.run(["sh", "tools/install-hooks.sh"], cwd=other, check=True, capture_output=True)
    (other / "notes.md").write_text("another session's note\n")
    git(other, "commit", "-q", "-am", "another session moves main")
    assert pushed(other) == (True, "")
    ok, err = pushed(root)
    assert not ok  # not a fast-forward: git refuses it
    git(root, "fetch", "-q", "origin")
    git(root, "rebase", "-q", "origin/main")
    ok, err = pushed(root)
    assert not ok and "rerun-bb/result.json names commit" in err and "never by rebasing" in err
    git(root, "reset", "-q", "--hard", steps)
    git(root, "pull", "-q", "--no-edit", "origin", "main")  # pull.rebase is false: a merge
    assert pushed(root) == (True, "")
    assert tip != steps


def test_the_installed_hook_refuses_the_push(hooked):
    """The pre-push hook as tools/install-hooks.sh installs it, on a real push to a bare origin."""
    root = hooked["root"]
    assert (root / ".git" / "hooks" / "pre-push").is_file() and (root / ".git" / "hooks" / "pre-merge-commit").is_file()
    slip(root, FILES[1])
    r = sh(root, "commit", "-q", "-am", "a slip", check=False)
    assert r.returncode != 0 and "is not as V1 holds it" in r.stderr  # the commit hook
    git(root, "commit", "-q", "--no-verify", "-am", "a slip past the commit hook")
    ok, err = pushed(root)
    assert not ok and "is not as V1 holds it" in err


def test_a_weakened_guard_cannot_pass_the_slips_after_it(hooked):
    """The twelfth review's S-1 (its p1 guard_weakened_then_slip): one line of push_problems changed
    passed its own push, and then every later slip. V1's check now judges every push as a floor."""
    root = hooked["root"]
    check = root / "tools" / "check.py"
    text = check.read_text()
    assert text.count("    for line in updates:\n") == 1
    check.write_text(text.replace("    for line in updates:\n", "    for line in []:\n"))
    git(root, "commit", "-q", "--no-verify", "-am", "a refactoring of the guard that loses its loop")
    assert pushed(root) == (True, "")  # check.py is not frozen
    slip(root)
    git(root, "commit", "-q", "--no-verify", "-am", "a slip after it")
    ok, err = pushed(root)
    assert not ok and "harness/freeze.py is not as V1 holds it" in err


def test_a_force_push_from_a_clone_that_has_not_fetched_is_refused(hooked, tmp_path):
    """The twelfth review's S-1 (its p1 force_push_from_a_stale_clone): a clone with its own objects
    whose main was reset to a commit with no push_problems, origin's main having moved on unseen:
    no check ran and git push -f went through."""
    root, origin = hooked["root"], hooked["origin"]
    stale = tmp_path / "stale"
    git(tmp_path, "clone", "-q", "--no-local", str(origin), str(stale))
    subprocess.run(["sh", "tools/install-hooks.sh"], cwd=stale, check=True, capture_output=True)
    (root / "notes.md").write_text("main moves on\n")
    git(root, "commit", "-q", "-am", "main moves on")
    assert pushed(root) == (True, "")
    moved = git(origin, "rev-parse", "main")
    (stale / "tools" / "check.py").write_text("import sys\nsys.exit(0)\n")  # as a commit from before the guard holds it
    git(stale, "commit", "-q", "--no-verify", "-am", "a check from before the guard")
    for args in (("origin", "main"), ("-f", "origin", "main")):
        ok, err = pushed(stale, *args)
        assert not ok and "has commits this repository lacks" in err
    assert git(origin, "rev-parse", "main") == moved


def test_a_check_that_ends_the_hook_refuses_the_push_and_judges_no_other(hooked, tmp_path):
    """The twelfth review's S-1 (its p1 code_from_a_merged_branch_runs_in_the_hook): a merged
    branch's tools/check.py that ends its process when loaded ended the hook, and a slip pushed
    after it went through. Each check now runs in its own process, and one with no verdict
    refuses."""
    root = hooked["root"]
    git(root, "checkout", "-q", "-b", "elsewhere")
    (root / "tools" / "check.py").write_text("import sys\nsys.exit(0)\n")
    git(root, "commit", "-q", "--no-verify", "-am", "a branch whose check judges no push")
    mark = tmp_path / "ran"
    git(root, "checkout", "-q", "main")
    git(root, "merge", "-q", "--no-edit", "elsewhere")
    ok, err = pushed(root)
    assert not ok and "the pushed tip's tools/check.py" in err and "cannot judge a push" in err
    (root / "tools" / "check.py").write_text(f"import os\nopen({str(mark)!r}, 'w').close()\nos._exit(0)\n\n\ndef push_problems(root, updates):\n    return []\n")
    git(root, "commit", "-q", "--no-verify", "-am", "a check that ends whoever loads it")
    ok, err = pushed(root)
    assert not ok and "ended without its verdict" in err
    slip(root, FILES[1])
    git(root, "commit", "-q", "--no-verify", "-am", "a slip after the merge")
    ok, err = pushed(root)
    assert not ok and "harness/level3_score.py is not as V1 holds it" in err and mark.exists()


LOCK = "experiments/E-029-s3-read/lock.json"


def test_a_lock_committed_in_two_clones_is_refused(hooked):
    """The twelfth review's S-2 (its p1 lock_committed_in_two_clones): one lock, the same bytes,
    committed in two clones and merged, made the lock committed twice for good."""
    root, tip = hooked["root"], hooked["tip"]
    lock = root / LOCK
    body = json.dumps({"reader_code": {"commit": tip}}) + "\n"
    for branch, date in (("one", "2026-12-01T00:00:00"), ("two", "2026-12-01T00:00:01")):
        git(root, "checkout", "-q", "-b", branch, tip)
        lock.parent.mkdir(parents=True, exist_ok=True)
        lock.write_text(body)
        git(root, "add", LOCK)
        git(root, "commit", "-q", f"--date={date}", "-m", f"E-029: lock, in clone {branch}")
    git(root, "checkout", "-q", "main")
    git(root, "merge", "-q", "one")
    assert pushed(root) == (True, "")  # once: the lock's own push
    git(root, "merge", "-q", "--no-edit", "two")
    ok, err = pushed(root)
    assert not ok and f"{LOCK} is not committed once" in err and "discard the unpushed commits" in err


def test_a_rerun_with_two_contents_is_refused_and_one_content_twice_passes(hooked):
    """The twelfth review's S-2 (its p1 rerun_with_two_contents): two contents of one rerun, the
    pull's conflict resolved by keeping this clone's side, ended the reveal for good. The same
    content made twice is one file, and passes (the tenth review's B-1)."""
    root, tip = hooked["root"], hooked["tip"]
    out = "experiments/E-029-s3-read/reruns/aa.json"
    rec = "experiments/E-029-s3-read/runs/rerun-aa/result.json"
    for branch, content, wall in (("one", "1", 1.0), ("two", "1", 2.0), ("three", "2", 3.0)):
        git(root, "checkout", "-q", "-b", branch, tip)
        body = f'{{"reading": {content}}}\n'
        for f, body in ((out, body), (rec, json.dumps({"status": "completed", "output_sha256": hashlib.sha256(body.encode()).hexdigest(), "wall": wall, "code": {"commit": tip}}) + "\n")):
            (root / f).parent.mkdir(parents=True, exist_ok=True)
            (root / f).write_text(body)
        git(root, "add", out, rec)
        git(root, "commit", "-q", "-m", f"E-029: rerun aa, in clone {branch}")
    git(root, "checkout", "-q", "main")
    git(root, "merge", "-q", "one")
    assert pushed(root) == (True, "")
    git(root, "merge", "-q", "--no-edit", "-X", "ours", "two")  # the records differ: main's kept
    assert pushed(root) == (True, "")
    git(root, "merge", "-q", "--no-edit", "-X", "ours", "three")
    ok, err = pushed(root)
    assert not ok and f"{out} holds more than one content" in err


def test_an_edit_of_the_hooks_is_refused_so_the_floor_stays(hooked):
    """The thirteenth review's S-1 (its p1 hook_edit_lowers_the_floor): a one-character slip in
    tools/pre-push dropped V1's check from every clone that installed it, and the twelfth review's
    sequence then went through. V1's check now holds the hooks as V1 does."""
    root = hooked["root"]
    hook = root / "tools" / "pre-push"
    text = hook.read_text()
    assert text.count("re.M)") == 1
    hook.write_text(text.replace("re.M)", ")"))
    r = sh(root, "commit", "-q", "-am", "tools/pre-push: tidy the V1 pattern", check=False)
    assert r.returncode != 0 and "tools/pre-push is not as V1 holds it" in r.stderr  # the commit hook
    git(root, "commit", "-q", "--no-verify", "-am", "tools/pre-push: tidy the V1 pattern")
    ok, err = pushed(root)
    assert not ok and "tools/pre-push is not as V1 holds it" in err and "guard's floor" in err


def test_a_removed_commitment_or_lock_is_refused(hooked):
    """The thirteenth review's S-2 (its p1 lock_deleted_then_restored, commitment_deleted): a
    cleanup that removed either passed the push, and nothing could bring it back."""
    root, tip = hooked["root"], hooked["tip"]
    for path in (LOCK, "blind/s3/commitment.json"):
        git(root, "reset", "-q", "--hard", tip)
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(json.dumps({"reader_code" if path == LOCK else "planter_code": {"commit": tip}}) + "\n")
        git(root, "add", path)
        git(root, "commit", "-q", "-m", f"commit {path}")
        assert push(hooked, remote=tip) == []
        git(root, "rm", "-q", path)
        git(root, "commit", "-q", "-m", "a cleanup")
        assert any(f"{path} is not committed once" in p and "removed" in p for p in push(hooked, remote=tip))
        git(root, "revert", "--no-edit", "HEAD")
        assert any(f"{path} is not committed once" in p for p in push(hooked, remote=tip))


def test_an_output_removed_and_brought_back_or_without_its_record_is_refused(hooked):
    """The thirteenth review's S-2 (its p1 rerun_output_deleted_then_restored): a rerun removed and
    brought back passed every push, and the rerun then never counted as made. An output committed
    without its run record could never count either."""
    root, tip = hooked["root"], hooked["tip"]
    out, rec = f"{C.E029}/reruns/aa.json", f"{C.E029}/runs/rerun-aa/result.json"
    assert C.record_of(out) == rec
    record = json.dumps({"status": "completed", "output_sha256": hashlib.sha256(b'{"reading": 1}\n').hexdigest(), "code": {"commit": tip}}) + "\n"
    for f, body in ((out, '{"reading": 1}\n'), (rec, record)):
        (root / f).parent.mkdir(parents=True, exist_ok=True)
        (root / f).write_text(body)
    git(root, "add", out, rec)
    git(root, "commit", "-q", "-m", "E-029: rerun aa")
    assert push(hooked, remote=tip) == []
    git(root, "rm", "-q", "-r", f"{C.E029}/reruns")
    git(root, "commit", "-q", "-m", "a cleanup")
    git(root, "revert", "--no-edit", "HEAD")
    assert any(f"{out} holds more than one content in main's history, was removed" in p for p in push(hooked, remote=tip))
    git(root, "reset", "-q", "--hard", tip)
    for f in (out, rec):
        (root / f).parent.mkdir(parents=True, exist_ok=True)
    (root / out).write_text('{"reading": 1}\n')
    git(root, "add", out)
    git(root, "commit", "-q", "-m", "a rerun committed by hand")
    (root / rec).write_text(record)
    git(root, "add", rec)
    git(root, "commit", "-q", "-m", "its record apart")
    assert any(f"{out} is added by a commit that does not commit its run record" in p for p in push(hooked, remote=tip))


def test_the_reveal_passes_only_as_one_set_of_files_added_together(hooked):
    """The thirteenth review's S-2, its third fix: the reveal counts only if every revealed file is
    added by the same commits, so a file revealed apart would end it for good."""
    root, tip = hooked["root"], hooked["tip"]
    names = C.lists(root, hooked["v1"])["REVEALED_FILES"]
    assert len(names) > 1
    folder = root / C.REVEALED
    folder.mkdir(parents=True)
    (folder / names[0]).write_text("first\n")
    git(root, "add", C.REVEALED)
    git(root, "commit", "-q", "-m", "one revealed file by hand")
    assert any("the reveal is not every revealed file" in p for p in push(hooked, remote=tip))
    for n in names[1:]:
        (folder / n).write_text(f"{n}\n")
    git(root, "add", C.REVEALED)
    git(root, "commit", "-q", "-m", "the rest")
    assert any("the reveal is not every revealed file" in p for p in push(hooked, remote=tip))
    git(root, "reset", "-q", "--hard", tip)
    folder.mkdir(parents=True, exist_ok=True)
    for n in names:
        (folder / n).write_text(f"{n}\n")
    git(root, "add", C.REVEALED)
    git(root, "commit", "-q", "-m", "E-029: reveal S3")
    assert push(hooked, remote=tip) == []


def test_hooks_from_a_branch_cannot_be_installed_and_a_commit_on_main_refuses_them(hooked, tmp_path):
    """The fourteenth review's S-2 (its p1 hooks_folder_shared_with_a_branch_worktree): a guard fix
    tried from a worktree's branch replaced the hooks every worktree shares, and a cleanup that
    removed the lock then went through from main. The install script now installs only V1's hooks
    once registered, and a commit on main refuses in a clone whose hooks are not V1's."""
    root, tip = hooked["root"], hooked["tip"]
    hooks = root / ".git" / "hooks"
    kept = (hooks / "pre-push").read_bytes()
    fix = tmp_path / "fix"
    git(root, "worktree", "add", "-q", "-b", "guard-fix", str(fix), tip)
    text = (fix / "tools" / "pre-push").read_text()
    (fix / "tools" / "pre-push").write_text(text.replace("re.M)", ")"))
    r = subprocess.run(["sh", "tools/install-hooks.sh"], cwd=fix, capture_output=True, text=True)
    assert r.returncode != 0 and "not V1's" in r.stderr and "scratch clone" in r.stderr
    assert (hooks / "pre-push").read_bytes() == kept
    shutil.copy(fix / "tools" / "pre-push", hooks / "pre-push")  # installed by hand, as an older script would
    lock = root / LOCK
    lock.parent.mkdir(parents=True, exist_ok=True)
    lock.write_text(json.dumps({"reader_code": {"commit": tip}}) + "\n")
    git(root, "add", LOCK)
    r = sh(root, "commit", "-q", "-m", "the lock", check=False)
    assert r.returncode != 0 and "pre-push hook is not V1's or not executable" in r.stderr
    shutil.copy(root / "tools" / "pre-push", hooks / "pre-push")
    assert sh(root, "commit", "-q", "-m", "the lock", check=False).returncode == 0


def test_an_output_whose_record_does_not_name_it_as_made_is_refused(hooked):
    """The fourteenth review's m-1 (its p5): a hand pair whose record names another SHA-256, or says
    the run failed, passed the push, and E-029's made would refuse it for good."""
    root, tip = hooked["root"], hooked["tip"]
    out, rec = f"{C.E029}/reruns/aa.json", f"{C.E029}/runs/rerun-aa/result.json"
    body = '{"reading": 1}\n'
    good = hashlib.sha256(body.encode()).hexdigest()
    for status, digest, passes in (("completed", hashlib.sha256(b"another").hexdigest(), False), ("failed", good, False), ("completed", good, True)):
        git(root, "reset", "-q", "--hard", tip)
        for f, text in ((out, body), (rec, json.dumps({"status": status, "output_sha256": digest, "code": {"commit": tip}}) + "\n")):
            (root / f).parent.mkdir(parents=True, exist_ok=True)
            (root / f).write_text(text)
        git(root, "add", out, rec)
        git(root, "commit", "-q", "-m", "a rerun and its record")
        problems = push(hooked, remote=tip)
        assert (problems == []) if passes else any(f"{out} is added by a commit that does not commit its run record" in p for p in problems)
