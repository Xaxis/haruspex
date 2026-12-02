"""Probe 2 (review 10): a step run twice, in two checkouts, as an honest retry would, on the world of
tests/test_e029_suite.py (two stand-in organisms planted, read, locked, drawn, rerun, revealed,
scored and judged by the real E-028 and E-029 functions, in a temporary repository with a local
origin; only GitHub and the beacon are simulated). Run with pytest; it writes p2_records.json.

  A. A rerun made again in a second checkout. The first rerun's commit is on main; a checkout of
     main as it was before that commit (the view of a clone whose first rerun was never pushed, or
     a pool job run twice) runs E-029's real `rerun` for the same organism, which passes every
     check there and commits; main then merges that branch, keeping its own files.
  B. The same for a score, from a checkout of main before the first score's commit.
  C. The same for the verdicts, from a checkout before the verdicts' commit.
  D. The battery drawn in a second checkout (the ninth review's S3, which draft 12 answers), for
     comparison: both commits pass.

For each, what `record_checks` says once both commits are in main's history, and whether the next
step can run."""

import json
import os
import subprocess
import sys
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "4")
HERE = Path(__file__).resolve().parent
SRC = HERE.parents[1]
sys.path.insert(0, str(SRC))

import importlib.util  # noqa: E402

import pytest  # noqa: E402
import torch  # noqa: E402

torch.set_num_threads(4)
_spec = importlib.util.spec_from_file_location("e029_suite_probe", SRC / "tests" / "test_e029_suite.py")
T = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T)
world = T.world  # the suite test's fixture, built once for this module
READ, S, ACTIVITY, git = T.READ, T.S, T.ACTIVITY, T.git
OUT: dict = {}


def failing(checks: dict) -> list[str]:
    return sorted(k for k, v in checks.items() if not v)


def restore(root, head, *branches):
    for args in (["merge", "--abort"], ["checkout", "-q", "-f", "main"], ["reset", "-q", "--hard", head], *(["branch", "-q", "-D", b] for b in branches)):
        subprocess.run(["git", *args], cwd=root, capture_output=True)


def first_commit_touching(root, path):
    return git(root, "log", "--reverse", "--format=%H", "--", path).split()[0]


def test_a_rerun_made_again_in_a_second_checkout(world):
    root, head = READ.ROOT, git(READ.ROOT, "rev-parse", "HEAD")
    aid = sorted(world["mapping"])[0]
    out = f"e029/reruns/{aid}.json"
    first = first_commit_touching(root, out)
    res = {"before": {"record_checks_verdicts_failing": failing(READ.record_checks("verdicts"))}}
    try:
        git(root, "checkout", "-q", "-b", "second", f"{first}^")
        res["second_checkout_holds_the_first_rerun"] = (root / out).exists()
        READ.rerun(aid)  # every check passes here, and it commits
        res["second_rerun_committed"] = git(root, "log", "-n1", "--format=%s")
        res["second_output_equals_the_first"] = git(root, "show", f"HEAD:{out}") == git(root, "show", f"{first}:{out}")
        git(root, "checkout", "-q", "main")
        git(root, "merge", "-q", "--no-edit", "-X", "ours", "second")
        res["after_the_merge"] = {
            "committed(rerun output)": READ.committed(READ.RERUNS / f"{aid}.json"),
            "additions(rerun output)": len(READ.additions(READ.RERUNS / f"{aid}.json")),
            "committed(rerun record)": READ.committed(READ.HERE / "runs" / f"rerun-{aid}" / "result.json"),
            "record_checks_reveal_failing": failing(READ.record_checks("reveal")),
            "record_checks_verdicts_failing": failing(READ.record_checks("verdicts")),
        }
        try:
            READ.score(sorted(world["mapping"])[1])
            res["after_the_merge"]["next_step"] = "ran"
        except SystemExit as e:
            res["after_the_merge"]["next_step"] = f"refused: {str(e)[:160]}"
    finally:
        restore(root, head, "second")
    res["restored"] = not failing(READ.record_checks("verdicts"))
    OUT["A_rerun_twice"] = res


def test_a_score_made_again_in_a_second_checkout(world):
    root, head = READ.ROOT, git(READ.ROOT, "rev-parse", "HEAD")
    aid = sorted(world["mapping"])[0]
    out = f"e029/raw/records/{aid}.json"
    first = first_commit_touching(root, out)
    res = {}
    try:
        git(root, "checkout", "-q", "-b", "second", f"{first}^")
        READ.score(aid)
        res["second_score_committed"] = git(root, "log", "-n1", "--format=%s")
        res["second_output_equals_the_first"] = git(root, "show", f"HEAD:{out}") == git(root, "show", f"{first}:{out}")
        git(root, "checkout", "-q", "main")
        git(root, "reset", "-q", "--hard", "HEAD~1")  # before the verdicts, which are drawn once
        git(root, "merge", "-q", "--no-edit", "-X", "ours", "second")
        res["after_the_merge"] = {
            "committed(score)": READ.committed(READ.RECORDS / f"{aid}.json"),
            "additions(score)": len(READ.additions(READ.RECORDS / f"{aid}.json")),
            "record_checks_verdicts_failing": failing(READ.record_checks("verdicts")),
        }
        try:
            READ.verdicts()
            res["after_the_merge"]["verdicts"] = "ran"
        except SystemExit as e:
            res["after_the_merge"]["verdicts"] = f"refused: {str(e)[:200]}"
    finally:
        restore(root, head, "second")
    res["restored"] = not failing(READ.record_checks("verdicts"))
    OUT["B_score_twice"] = res


def test_the_verdicts_drawn_again_in_a_second_checkout(world):
    root, head = READ.ROOT, git(READ.ROOT, "rev-parse", "HEAD")
    v = "e029/raw/verdicts.json"
    first = first_commit_touching(root, v)
    res = {}
    try:
        git(root, "checkout", "-q", "-b", "second", f"{first}^")
        (root / "notes.txt").write_text("another session's commit\n")
        T.commit(root, "an unrelated commit in the second checkout", "notes.txt")  # its HEAD, which the verdicts record, differs
        READ.verdicts()
        res["second_verdicts_committed"] = git(root, "log", "-n1", "--format=%s")
        res["contents_equal"] = git(root, "show", f"HEAD:{v}") == git(root, "show", f"{first}:{v}")
        git(root, "checkout", "-q", "main")
        git(root, "merge", "-q", "--no-edit", "-X", "ours", "second")
        res["after_the_merge"] = {"verdicts_contents_in_history": len({b for _, b in READ.freeze.history(root, v).values() if b}), "record_checks_verdicts_failing": failing(READ.record_checks("verdicts"))}
    finally:
        restore(root, head, "second")
    OUT["C_verdicts_twice"] = res


def test_the_battery_drawn_again_in_a_second_checkout(world, monkeypatch):
    root, head = READ.ROOT, git(READ.ROOT, "rev-parse", "HEAD")
    bc = READ.committed(READ.BATTERY)
    origin = git(root, "rev-parse", "refs/remotes/origin/main")
    i = next(k for k, a in enumerate(ACTIVITY) if a["after"] == git(root, "rev-parse", f"{bc}^"))
    res = {}
    try:
        git(root, "checkout", "-q", "-b", "second", f"{bc}^")
        git(root, "update-ref", "refs/remotes/origin/main", "HEAD")
        monkeypatch.setattr(READ, "main_updates", lambda: [dict(a) for a in ACTIVITY[: i + 1]])
        READ.battery()
        git(root, "checkout", "-q", "main")
        git(root, "merge", "-q", "--no-edit", "second")
        res["additions(battery)"] = len(READ.additions(READ.BATTERY))
        res["record_checks_verdicts_failing"] = failing(READ.record_checks("verdicts"))
    finally:
        restore(root, head, "second")
        git(root, "update-ref", "refs/remotes/origin/main", origin)
    OUT["D_battery_twice"] = res


def test_write():
    text = json.dumps(OUT, indent=1)
    (HERE / "p2_records.json").write_text(text + "\n")
    print(text)
