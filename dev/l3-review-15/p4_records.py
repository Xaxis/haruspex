"""Fifteenth review, probe 4: draft 17's `freeze.recorded`, which now reads the run record (completed,
`output_sha256` equal to the SHA-256 of the output blob in that commit), as E-029's `made` and the
push check both use it. Do the records the steps actually write satisfy it, through the real hooks?

Each output and record here is made the way E-029's steps make them: the clone's own
`haruspex.provenance.Run` (threads pinned, the record written at its exit) and `dump`, the output's
SHA-256 put in the record after the output is written, and the commit made by the clone's
`freeze.commit` (V1 set). E-029's full steps are run by tests/test_e029_suite.py (tests.txt).

Output: p4_records.json.

    .venv/bin/python dev/l3-review-15/p4_records.py
"""

import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import E029, VERDICTS, VERDICTS_RUN, Box, timed  # noqa: E402

OUT = Path(__file__).with_suffix(".json")
B = Box("r15-p4-")
res: dict = {}


def rerun_paths(aid: str) -> tuple[str, str]:
    return f"{E029}/reruns/{aid}.json", f"{E029}/runs/rerun-{aid}/result.json"


def make(clone: Path, out: str, record: str, body: dict, extra: dict | None = None, fail: bool = False) -> None:
    """An output and its run record, written as E-029's `_read`, `score` and `verdicts` write them."""
    P = B.load(clone / "haruspex" / "provenance.py")
    o = clone / out
    try:
        with P.Run((clone / record).parent, {"prereg": "PR-008", "probe": True}, threads=4) as run:
            run.extra.update(extra or {})
            if fail:
                raise RuntimeError("a step that failed after writing its output (a probe)")
            P.dump(o, body)
            run.extra["output_sha256"] = hashlib.sha256(o.read_bytes()).hexdigest()
    except RuntimeError:
        P.dump(o, body)


def step_commit(clone: Path, message: str, *paths: str) -> dict:
    F = B.freeze(clone)
    try:
        return {"committed": F.commit(clone, message, *paths)[:12]}
    except SystemExit as e:
        return {"refused": B.clean(str(e))[:200]}


def view(clone: Path, out: str, record: str) -> dict:
    F = B.freeze(clone)
    held, recorded = F.held(clone, out), F.recorded(clone, out, record)
    r = json.loads((clone / record).read_text()) if (clone / record).is_file() else {}
    return {"held": len(held), "recorded_equals_held": bool(held) and recorded == held, "record_status": r.get("status")}


def main():
    v1, reg, setup = B.setup()
    res["setup"] = {"v1": v1[:12], "registering_commit": reg[:12], "register_exit": setup["register"]["exit"]}
    A = B.a

    def reset_a():
        B.g(A, "checkout", "-q", "-f", "main")
        B.g(A, "reset", "-q", "--hard", reg)
        B.g(A, "clean", "-fdq")
        B.g(B.origin, "update-ref", "refs/heads/main", reg)
        B.g(A, "fetch", "-q", "origin")
        B.install_hooks(A)

    # 1. A rerun as the step writes and commits it, then the push.
    def one():
        out, rec = rerun_paths("aa")
        make(A, out, rec, {"reading": {"goal": "red square"}, "claims": [1.5, 2.25]}, {"seconds": 1.0, "loaded": {}})
        return {"commit": step_commit(A, "E-029: rerun aa (PR-008)", out, rec), "push": B.attempt(A, "push", "origin", "main"), **view(A, out, rec)}

    res["rerun_as_a_step_makes_it"] = timed(one)
    reset_a()

    # 2. A step whose commit was refused (a hook git would skip), made again after the hooks are fixed:
    #    its output and record are committed as written (E-029's `written`).
    def again():
        out, rec = rerun_paths("ab")
        make(A, out, rec, {"reading": {"goal": "blue circle"}}, {"loaded": {}})
        hook = Path(A, B.out(A, "rev-parse", "--git-path", "hooks")) / "pre-push"
        hook.chmod(0o644)
        first = step_commit(A, "E-029: rerun ab (PR-008)", out, rec)
        B.install_hooks(A)
        r = json.loads((A / rec).read_text())
        written = r.get("status") == "completed" and r.get("output_sha256") == hashlib.sha256((A / out).read_bytes()).hexdigest()
        second = step_commit(A, "E-029: rerun ab (PR-008)", out, rec)
        return {"first_commit": first, "written_as_e029_reads_it": written, "second_commit": second, "push": B.attempt(A, "push", "origin", "main"), **view(A, out, rec)}

    res["refused_commit_then_made_again"] = timed(again)
    reset_a()

    # 3. Two clones make the same rerun (records differ in their times) and merge, keeping either record.
    def two(keep: str):
        out, rec = rerun_paths("ac")
        c1, c2 = B.clone("c1"), B.clone("c2")
        body = {"reading": {"goal": "green triangle"}}
        make(c1, out, rec, body, {"loaded": {}})
        make(c2, out, rec, body, {"loaded": {}})
        o = {"c1": step_commit(c1, "E-029: rerun ac (PR-008)", out, rec), "c1_push": B.attempt(c1, "push", "origin", "main")}
        o["c2"] = step_commit(c2, "E-029: rerun ac (PR-008)", out, rec)
        o["c2_push"] = B.attempt(c2, "push", "origin", "main")
        B.g(c2, "fetch", "-q", "origin")
        o["merge"] = B.attempt(c2, "merge", "--no-edit", "origin/main")
        B.g(c2, "checkout", f"--{keep}", "--", rec)
        B.g(c2, "add", rec)
        o["resolve"] = B.attempt(c2, "commit", "-q", "--no-edit")
        o["push_after_merge"] = B.attempt(c2, "push", "origin", "main")
        o.update(view(c2, out, rec))
        return o

    res["two_clones_merge_keeping_ours"] = timed(lambda: two("ours"))
    reset_a()
    res["two_clones_merge_keeping_theirs"] = timed(lambda: two("theirs"))
    reset_a()

    # 4. A score whose record holds NaN (a part with no value), and the verdicts with theirs.
    def score_and_verdicts():
        o = {}
        out, rec = f"{E029}/raw/records/ad.json", f"{E029}/runs/score-ad/result.json"
        make(A, out, rec, {"organism": "ad", "part_b": {"s": None}}, {"s": float("nan"), "accuracy": float("nan"), "loaded": {}})
        o["score_commit"] = step_commit(A, "E-029: score ad (PR-008)", out, rec)
        o["score_record_holds_NaN"] = "NaN" in (A / rec).read_text()
        make(A, VERDICTS, VERDICTS_RUN, {"criteria": {"all_but_L3.6": False}}, {"loaded": {}})
        o["verdicts_commit"] = step_commit(A, "E-029: the verdicts (PR-008)", VERDICTS, VERDICTS_RUN)
        o["push"] = B.attempt(A, "push", "origin", "main")
        o["score"], o["verdicts"] = view(A, out, rec), view(A, VERDICTS, VERDICTS_RUN)
        return o

    res["score_with_NaN_and_the_verdicts"] = timed(score_and_verdicts)
    reset_a()

    # 5. A run that failed after writing its output, committed by hand: refused at the push (m-1).
    def failed():
        out, rec = rerun_paths("ae")
        make(A, out, rec, {"reading": {"goal": "red circle"}}, {"loaded": {}}, fail=True)
        B.g(A, "add", out, rec)
        o = {"hand_commit": B.attempt(A, "commit", "-q", "-m", "a rerun committed by hand")}
        o["push"] = B.attempt(A, "push", "origin", "main")
        o.update(view(A, out, rec))
        return o

    res["failed_run_committed_by_hand"] = timed(failed)
    reset_a()

    # 6. A clone with core.autocrlf=true (the record names the bytes the step wrote).
    def crlf():
        c = B.clone("crlf")
        B.g(c, "config", "core.autocrlf", "true")
        out, rec = rerun_paths("af")
        make(c, out, rec, {"reading": {"goal": "blue square"}}, {"loaded": {}})
        return {"commit": step_commit(c, "E-029: rerun af (PR-008)", out, rec), "push": B.attempt(c, "push", "origin", "main"), **view(c, out, rec)}

    res["autocrlf_true_clone"] = timed(crlf)
    reset_a()


try:
    main()
finally:
    OUT.write_text(json.dumps(res, indent=1, default=str) + "\n")
    B.done()
print(json.dumps({k: (v.get("seconds") if isinstance(v, dict) and "seconds" in v else v) for k, v in res.items()}, indent=1))
