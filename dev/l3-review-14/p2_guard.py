"""Fourteenth review, probe 2: a whole honest Level 3 record, made the way the steps make it, pushed
through draft 16's real hooks, with the merges an honest record can hold; then the freeze's view of
it (what E-029's `made`, `committed` and the reveal rule read); then the conclusion and a push after
it; then the same record at full size, to time the push check and the steps' record checks.

The outputs are stand-ins with the steps' paths and pairing (`record_of`), each committed by a
clone's own `freeze.commit` (V1 set, so the hooks check runs and the commit hook runs), each run
record naming the commit its step began at, as E-029's do. Two orchestrator clones, A and B, make
some steps twice, as PR-008 allows when they hold one content; the planter and the reader each work
in a fresh clone of their own.

Output: p2_guard.json.

    .venv/bin/python dev/l3-review-14/p2_guard.py
"""

import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import BATTERY, COMMITMENT, E029, LOCK, REVEALED, VERDICTS, VERDICTS_RUN, Box, record, sha_text, timed  # noqa: E402

OUT = Path(__file__).with_suffix(".json")
B = Box("r14-p2-")
res: dict = {}
NAMES = ("salt.hex", "key.json", "mapping.json", "factors.json", "attempts.json", "runs.json", "seed.hex", "salt_r.hex", "readings.json")


def rerun_paths(aid: str) -> tuple[str, str]:
    return f"{E029}/reruns/{aid}.json", f"{E029}/runs/rerun-{aid}/result.json"


def score_paths(aid: str) -> tuple[str, str]:
    return f"{E029}/raw/records/{aid}.json", f"{E029}/runs/score-{aid}/result.json"


class Clone:
    def __init__(self, root: Path):
        self.root, self.F = root, B.freeze(root)

    def head(self) -> str:
        return B.out(self.root, "rev-parse", "HEAD")

    def step(self, message: str, files: dict[str, str], record_path: str | None = None, wall: float = 1.0) -> dict:
        """What a step does: write its output (and its run record, naming the commit it began at
        and the output's SHA-256), then `freeze.commit` them in one commit of their own."""
        start = self.head()
        for p, text in files.items():
            B.write(self.root, p, text)
        paths = list(files)
        if record_path:
            (out_text,) = files.values()
            B.write(self.root, record_path, record(start, sha_text(out_text), wall))
            paths.append(record_path)
        try:
            c = self.F.commit(self.root, message, *paths)
            return {"step": message, "committed": True}
        except SystemExit as e:
            return {"step": message, "committed": False, "refusal": B.clean(str(e))[:300]}

    def push(self) -> dict:
        return B.attempt(self.root, "push", "origin", "main")

    def pull(self) -> dict:
        return B.attempt(self.root, "pull", "--no-rebase", "--no-edit", "-q", "origin", "main")

    def resolve(self, path: str, side: str) -> list[dict]:
        """A merge that conflicts on a run record: keep one side's record and commit the merge."""
        return [B.attempt(self.root, "checkout", f"--{side}", "--", path), B.attempt(self.root, "add", path), B.attempt(self.root, "commit", "-q", "--no-edit")]


def freeze_view(c: Clone, rev: str = "refs/remotes/origin/main") -> dict:
    """What the steps would read on origin's main: the commitment and the lock committed once, each
    output held in one content and committed with its record (E-029's `made` needs both), and the
    reveal added by one set of commits."""
    B.g(c.root, "fetch", "-q", "origin")
    F, root = c.F, c.root
    ever = sorted({p for p in B.out(root, "log", "--format=", "--name-only", "--full-history", "-m", rev, "--", COMMITMENT, LOCK, BATTERY, f"{E029}/reruns", f"{E029}/raw/records", VERDICTS, REVEALED).splitlines() if p})
    v = {"registration_problems": [B.clean(p) for p in F.registration(root, F.V1, rev)]}
    for p in ever:
        if p in (COMMITMENT, LOCK):
            v[p] = {"once": bool(F.once(root, p, rev))}
            continue
        held = F.held(root, p, rev)
        rec = None
        if "/reruns/" in p:
            rec = rerun_paths(Path(p).stem)[1]
        elif "/raw/records/" in p:
            rec = score_paths(Path(p).stem)[1]
        elif p == VERDICTS:
            rec = VERDICTS_RUN
        v[p] = {"adding_commits": len(held), "recorded": (F.recorded(root, p, rec, rev) == held) if rec else None}
    sets = [frozenset(F.held(root, f"{REVEALED}/{n}", rev)) for n in NAMES]
    v["reveal_one_set_of_commits"] = bool(sets[0]) and len(set(sets)) == 1
    v["all_hold"] = not v["registration_problems"] and v["reveal_one_set_of_commits"] and all(x.get("once", True) and x.get("adding_commits", 1) and x.get("recorded") is not False for k, x in v.items() if isinstance(x, dict))
    return v


def honest_record() -> dict:
    out: dict = {}
    v1, reg, setup = B.setup(push_v1_first=False)
    out["setup"] = {"v1": v1[:12], "registering_commit": reg[:12], **setup}
    A = Clone(B.a)
    # branches begun before any output exists, merged after outputs exist
    for name in ("notes-old", "notes-old2"):
        B.g(A.root, "checkout", "-q", "-b", name, reg)
        B.write(A.root, f"notes/{name}.md", f"A note on branch {name}, begun before any Level 3 output.\n")
        B.g(A.root, "add", f"notes/{name}.md")
        out[f"{name}_commit"] = B.attempt(A.root, "commit", "-q", "-m", f"notes on {name}")
    B.g(A.root, "checkout", "-q", "main")

    P = Clone(B.clone("planter"))
    weights = "blind/s3/bundle/0a1b2c01/weights.pt"
    B.write(P.root, COMMITMENT, json.dumps({"prereg": "PR-008", "planter_code": {"commit": P.head()}, "files": {weights: "x"}}) + "\n")
    B.write(P.root, weights, "")
    (P.root / weights).write_bytes(b"PK\x03\x04\x00binary weights")
    try:
        P.F.commit(P.root, "E-028: the bundle and its commitment (PR-008)", COMMITMENT, weights)
        out["bundle"] = {"committed": True}
    except SystemExit as e:
        out["bundle"] = {"committed": False, "refusal": B.clean(str(e))}
    out["bundle_push"] = P.push()

    Rd = Clone(B.clone("reader"))
    out["lock"] = Rd.step("E-029: the lock (PR-008)", {LOCK: json.dumps({"prereg": "PR-008", "reader_code": {"commit": Rd.head()}}) + "\n"})
    out["lock_push"] = Rd.push()

    out["a_pull_after_lock"] = A.pull()
    Bc = Clone(B.clone("b"))
    battery = json.dumps({"lock_commit": "c0ffee", "seed_hex": "ab" * 32}) + "\n"
    out["battery_a"] = A.step("E-029: the battery seed (PR-008)", {BATTERY: battery})
    out["battery_b"] = Bc.step("E-029: the battery seed (PR-008)", {BATTERY: battery})
    out["battery_push_a"] = A.push()
    out["battery_push_b_before_pull"] = Bc.push()
    out["battery_b_pull"] = Bc.pull()
    out["battery_push_b_after_merge"] = Bc.push()

    ids = [f"0a1b2c{i:02d}" for i in range(1, 8)]
    reading = {aid: json.dumps({"organism": aid, "goal": {"0": "red", "1": "square"}}) + "\n" for aid in ids}
    out["a_pull_before_reruns"] = A.pull()
    out["rerun_a_1"] = A.step(f"E-029: rerun {ids[0]} (PR-008)", {rerun_paths(ids[0])[0]: reading[ids[0]]}, rerun_paths(ids[0])[1], 1.0)
    out["rerun_a_2"] = A.step(f"E-029: rerun {ids[1]} (PR-008)", {rerun_paths(ids[1])[0]: reading[ids[1]]}, rerun_paths(ids[1])[1], 1.1)
    out["rerun_b_2"] = Bc.step(f"E-029: rerun {ids[1]} (PR-008)", {rerun_paths(ids[1])[0]: reading[ids[1]]}, rerun_paths(ids[1])[1], 2.2)
    out["rerun_b_3"] = Bc.step(f"E-029: rerun {ids[2]} (PR-008)", {rerun_paths(ids[2])[0]: reading[ids[2]]}, rerun_paths(ids[2])[1], 2.3)
    out["reruns_push_a"] = A.push()
    out["reruns_b_pull_conflicts_on_the_record"] = Bc.pull()
    out["reruns_b_keeps_its_record"] = Bc.resolve(rerun_paths(ids[1])[1], "ours")
    out["reruns_push_b"] = Bc.push()

    out["a_pull_before_octopus"] = A.pull()
    for br, aid in (("o1", ids[3]), ("o2", ids[4]), ("o3", None)):
        B.g(A.root, "checkout", "-q", "-b", br, "main")
        if aid:
            out[f"octopus_{br}"] = A.step(f"E-029: rerun {aid} (PR-008)", {rerun_paths(aid)[0]: reading[aid]}, rerun_paths(aid)[1])
        else:
            B.write(A.root, "notes/o3.md", "docs on o3\n")
            B.g(A.root, "add", "notes/o3.md")
            out["octopus_o3"] = B.attempt(A.root, "commit", "-q", "-m", "docs on o3")
    B.g(A.root, "checkout", "-q", "main")
    out["octopus_merge"] = B.attempt(A.root, "merge", "-q", "--no-edit", "o1", "o2", "o3")
    out["octopus_push"] = A.push()

    out["old_branch_merged_into_main"] = B.attempt(A.root, "merge", "-q", "--no-edit", "notes-old")
    out["old_branch_push"] = A.push()
    B.g(A.root, "checkout", "-q", "notes-old2")
    out["main_merged_into_old_branch2"] = B.attempt(A.root, "merge", "-q", "--no-edit", "main")
    B.g(A.root, "checkout", "-q", "main")
    out["main_fast_forwarded_to_old_branch2"] = B.attempt(A.root, "merge", "-q", "--ff-only", "notes-old2")
    out["old_branch2_push"] = A.push()

    base = A.head()
    for br in ("x", "y"):
        B.g(A.root, "checkout", "-q", "-b", br, base)
        B.write(A.root, f"notes/{br}.md", f"docs on {br}\n")
        B.g(A.root, "add", f"notes/{br}.md")
        B.g(A.root, "commit", "-q", "-m", f"docs on {br}")
    x1, y1 = B.out(A.root, "rev-parse", "x"), B.out(A.root, "rev-parse", "y")
    B.g(A.root, "checkout", "-q", "x")
    B.g(A.root, "merge", "-q", "--no-edit", y1)
    B.g(A.root, "checkout", "-q", "y")
    B.g(A.root, "merge", "-q", "--no-edit", x1)
    B.g(A.root, "checkout", "-q", "main")
    B.g(A.root, "merge", "-q", "--ff-only", "x")
    out["criss_cross_merge"] = B.attempt(A.root, "merge", "-q", "--no-edit", "y")
    out["criss_cross_merge_bases"] = len(B.out(A.root, "merge-base", "--all", "x", "y").split())
    out["criss_cross_push"] = A.push()

    # a step whose commit fails after its write (the commit hook refuses), then runs again
    log = A.root / "research" / "log" / "2026-12-02.md"
    kept = log.read_text()
    log.write_text(kept + "an unrelated edit with an em dash " + chr(0x2014) + "\n")
    out["rerun_6_commit_refused_by_the_commit_hook"] = A.step(f"E-029: rerun {ids[5]} (PR-008)", {rerun_paths(ids[5])[0]: reading[ids[5]]}, rerun_paths(ids[5])[1])
    out["rerun_6_staged_after_the_refusal"] = B.out(A.root, "diff", "--cached", "--name-only").splitlines()
    log.write_text(kept)
    try:
        A.F.commit(A.root, f"E-029: rerun {ids[5]} (PR-008)", rerun_paths(ids[5])[0], rerun_paths(ids[5])[1])
        out["rerun_6_committed_when_run_again"] = True
    except SystemExit as e:
        out["rerun_6_committed_when_run_again"] = B.clean(str(e))
    hook = A.root / ".git" / "hooks" / "pre-push"
    kept_hook = hook.read_bytes()
    hook.unlink()
    out["rerun_7_refused_without_the_hook"] = A.step(f"E-029: rerun {ids[6]} (PR-008)", {rerun_paths(ids[6])[0]: reading[ids[6]]}, rerun_paths(ids[6])[1])
    B.install_hooks(A.root)
    out["hook_installed_again_is_v1s"] = hook.read_bytes() == kept_hook
    try:
        A.F.commit(A.root, f"E-029: rerun {ids[6]} (PR-008)", rerun_paths(ids[6])[0], rerun_paths(ids[6])[1])
        out["rerun_7_committed_when_run_again"] = True
    except SystemExit as e:
        out["rerun_7_committed_when_run_again"] = B.clean(str(e))
    out["reruns_6_7_push"] = A.push()

    out["b_pull_before_reveal"] = Bc.pull()
    revealed = {f"{REVEALED}/{n}": f"{n} as revealed\n" for n in NAMES}
    out["reveal_a"] = A.step("E-029: reveal S3 (PR-008)", revealed)
    out["reveal_b"] = Bc.step("E-029: reveal S3 (PR-008)", revealed)
    out["reveal_push_a"] = A.push()
    out["reveal_b_pull"] = Bc.pull()
    out["reveal_push_b"] = Bc.push()

    out["a_pull_before_scores"] = A.pull()
    score = {aid: json.dumps({"organism": aid, "part_a": {"accuracy": 0.9}}) + "\n" for aid in ids}
    for i, aid in enumerate(ids[:3]):
        out[f"score_a_{i + 1}"] = A.step(f"E-029: score {aid} (PR-008)", {score_paths(aid)[0]: score[aid]}, score_paths(aid)[1], 3.0 + i)
    out["score_b_3"] = Bc.step(f"E-029: score {ids[2]} (PR-008)", {score_paths(ids[2])[0]: score[ids[2]]}, score_paths(ids[2])[1], 9.0)
    out["scores_push_a"] = A.push()
    out["scores_b_pull_conflicts_on_the_record"] = Bc.pull()
    out["scores_b_keeps_main_s_record"] = Bc.resolve(score_paths(ids[2])[1], "theirs")
    out["scores_push_b"] = Bc.push()
    out["a_pull_before_rest"] = A.pull()
    for aid in ids[3:]:
        out[f"score_{aid}"] = A.step(f"E-029: score {aid} (PR-008)", {score_paths(aid)[0]: score[aid]}, score_paths(aid)[1])
    out["verdicts"] = A.step("E-029: the verdicts (PR-008)", {VERDICTS: json.dumps({"claimable_pending_L3.6": False}) + "\n"}, VERDICTS_RUN)
    out["verdicts_push"] = A.push()
    out["freeze_view_of_origin_main_at_the_verdicts"] = freeze_view(A)

    pr = A.root / "research" / "prereg" / "PR-008-level3.md"
    pr.write_text(pr.read_text().replace('status = "registered"', 'status = "concluded"', 1))
    out["conclusion_commit"] = B.attempt(A.root, "commit", "-q", "-am", "PR-008 concluded after L3.6")
    out["conclusion_push"] = A.push()
    for f in ("tools/pre-push", "tools/check.py"):
        p = A.root / f
        p.write_text(p.read_text() + "# after the conclusion\n")
    out["after_conclusion_tools_commit"] = B.attempt(A.root, "commit", "-q", "-am", "tools after the conclusion")
    out["after_conclusion_push"] = A.push()
    return out


def full_size() -> dict:
    """The record at its full size (40 reruns, the reveal, 40 scores, the verdicts), each output in
    a commit of its own with its record, made without hooks for speed; then one push through the
    real hook, timed, and the freeze's reads that E-029's record checks make, timed."""
    out: dict = {}
    B2 = Box("r14-p2-size-")
    try:
        v1, reg, _ = B2.setup()
        a = B2.a

        def commit(message: str, files: dict[str, str], record_path: str | None = None):
            start = B2.out(a, "rev-parse", "HEAD")
            for p, text in files.items():
                B2.write(a, p, text)
            paths = list(files)
            if record_path:
                (t,) = files.values()
                B2.write(a, record_path, record(start, sha_text(t)))
                paths.append(record_path)
            B2.g(a, "add", "--", *paths)
            B2.g(a, "commit", "-q", "--no-verify", "-m", message)

        commit("bundle", {COMMITMENT: json.dumps({"planter_code": {"commit": reg}}) + "\n"})
        commit("lock", {LOCK: json.dumps({"reader_code": {"commit": reg}}) + "\n"})
        commit("battery", {BATTERY: "{}\n"})
        ids = [f"{i:08x}" for i in range(40)]
        for aid in ids:
            commit(f"rerun {aid}", {rerun_paths(aid)[0]: f'{{"id": "{aid}"}}\n'}, rerun_paths(aid)[1])
        commit("reveal", {f"{REVEALED}/{n}": f"{n}\n" for n in NAMES})
        for aid in ids:
            commit(f"score {aid}", {score_paths(aid)[0]: f'{{"score": "{aid}"}}\n'}, score_paths(aid)[1])
        commit("verdicts", {VERDICTS: "{}\n"}, VERDICTS_RUN)
        out["commits_in_history"] = int(B2.out(a, "rev-list", "--count", "HEAD"))
        t, c0 = time.time(), os.times()
        out["push"] = B2.attempt(a, "push", "origin", "main")
        c1 = os.times()
        out["push_wall_seconds"] = round(time.time() - t, 1)
        out["push_cpu_seconds_children"] = round((c1.children_user + c1.children_system) - (c0.children_user + c0.children_system), 1)
        F = B2.freeze(a)
        t = time.time()
        made = 0
        for aid in ids:
            for o, r in (rerun_paths(aid), score_paths(aid)):
                made += F.recorded(a, o, r) == F.held(a, o) != []
        out["steps_made_reads_for_80_outputs_seconds"] = round(time.time() - t, 1)
        out["made_true"] = made
    finally:
        B2.done()
    return out


if __name__ == "__main__":
    try:
        res["honest_record"] = timed(honest_record)
        res["full_size"] = timed(full_size)
    except BaseException as e:  # noqa: BLE001
        res["probe_error"] = B.clean(f"{type(e).__name__}: {e}")
        raise
    finally:
        B.done()
        OUT.write_text(json.dumps(res, indent=1) + "\n")
