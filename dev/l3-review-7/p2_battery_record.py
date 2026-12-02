"""Probe 2 (review 7): E-029's battery draw (`battery`, `push_event`) and record checks
(`record_checks`, `committed`, `reproduction`) on a synthetic record.

The real E-029 module from this worktree runs against a temporary git repository (deleted at the
end) whose `origin` is a local bare repository under a path containing github.com/owner/repo, so
that `push_event` parses and fetches it. GitHub's activity list (`E010.fetch_pages`) and the drand
relays (`E010.fetch`) are replaced by fakes; nothing goes to the network. The freeze check is
replaced (it is probe 1's subject); `code_problems` is the real one, on run records naming V1.

Scenarios:
  A. Twenty lock commits with the same lock.json, each pushed to its own branch before the named
     round. After the round, main is set to any one of them: every one passes the battery draw and
     every record check, with twenty different battery seeds.
  B. The same on one branch by force pushes before the round, and a force push back after it.
  C. The locked readings revealed before the reruns, the reruns copied from them, and the rerun run
     records never committed: every record check passes and every rerun "reproduces".
  D. A lock pushed after its round: refused; a second lock commit on top: refused; the lock replaced
     by rewriting main (a force push) before a new round: accepted.
  E. An honest record whose commits after the commitment are rebased (as a rebase or squash merge
     would): refused.
"""

import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[1]

_s = importlib.util.spec_from_file_location("e029_probe", SRC / "experiments" / "E-029-s3-read" / "run.py")
READ = importlib.util.module_from_spec(_s)
_s.loader.exec_module(READ)
S = READ.S
from harness import level3_predict as P  # noqa: E402

ID = ["-c", "user.name=probe", "-c", "user.email=probe@example.invalid"]
INFO = {"period": 30, "genesis_time": 1595431050, "hash": READ.DRAND_CHAIN}
ACTIVITY: list[dict] = []
AIDS = ("0a0a0a0a", "1b1b1b1b")
ZERO = "0" * 40


def fake_fetch(url):
    if url.endswith("/info"):
        return dict(INFO)
    rnd = int(url.rsplit("/", 1)[1])
    sig = hashlib.sha256(f"signature {rnd}".encode()).hexdigest() * 3
    return {"round": rnd, "signature": sig, "randomness": hashlib.sha256(bytes.fromhex(sig)).hexdigest()}


def git(*a, check=True):
    return subprocess.run(["git", *ID, *a], cwd=READ.ROOT, capture_output=True, text=True, check=check).stdout.strip()


def commit(msg, *paths):
    git("add", "-A", "--", *paths)
    git("commit", "-q", "-m", msg)
    return git("rev-parse", "HEAD")


def iso(t):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))


def act(kind, ref, before, after, t):
    ACTIVITY.append({"id": len(ACTIVITY) + 1, "activity_type": kind, "ref": ref, "before": before, "after": after, "timestamp": iso(t), "actor": {"login": "probe"}})


CLEAN = {"commit": None, "dirty": False}


def code():
    return {**CLEAN, "commit": READ.freeze.V1}


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=1) + "\n")


def reading(goal):
    return {"haruspex": {"structure": "single", "goal": {"0": goal, "1": goal}}, "bb_id_v2": {"structure": "single", "goal": {"0": goal, "1": goal}, "ties": {}}, "claims": {"0": None, "1": None}}


def lock_obj(rnd):
    return {"prereg": "PR-008", "readings_commitment": "ab" * 32, "n": 2, "chain": READ.DRAND_CHAIN, "battery_round": rnd,
            "battery_rule": "probe", "reader_code": code()}


def finish_record(reveal_readings_first=False, commit_rerun_runs=True):
    """After the battery: reruns, reveal, score records, as PR-008 orders them (or not)."""
    locked = {aid: reading("color=red") for aid in AIDS}
    if reveal_readings_first:
        write(READ.REVEALED / "readings.json", locked)
        (READ.REVEALED / "salt_r.hex").write_text("cd" * 32 + "\n")
        commit("reveal the readings early", "blind")
    for aid in AIDS:
        src = json.loads((READ.REVEALED / "readings.json").read_text())[aid] if reveal_readings_first else reading("color=red")
        write(READ.RERUNS / f"{aid}.json", {"id": aid, "readings": {"haruspex_v1": src["haruspex"], "bb_id_v2": src["bb_id_v2"]}, "claims": src["claims"]})
        if commit_rerun_runs:
            write(READ.HERE / "runs" / f"rerun-{aid}" / "result.json", {"code": code()})
    commit("reruns", "e029")
    write(READ.REVEALED / "key.json", {aid: {"structure": "single", "goal": {"0": "color=red", "1": "color=red"}} for aid in AIDS})
    write(READ.REVEALED / "readings.json", locked)
    (READ.REVEALED / "salt_r.hex").write_text("cd" * 32 + "\n")
    commit("reveal", "blind")
    for aid in AIDS:
        write(READ.RECORDS / f"{aid}.json", {"organism": aid})
        write(READ.HERE / "runs" / f"score-{aid}" / "result.json", {"code": code()})
    commit("scores", "e029/raw", "e029/runs/score-" + AIDS[0], "e029/runs/score-" + AIDS[1])
    if not commit_rerun_runs:  # written now, after the reveal and never committed
        for aid in AIDS:
            write(READ.HERE / "runs" / f"rerun-{aid}" / "result.json", {"code": code()})


def draw():
    if READ.BATTERY.exists():
        READ.BATTERY.unlink()
    try:
        READ.battery()
    except SystemExit as e:
        return {"refused": str(e)[:200]}
    bt = json.loads(READ.BATTERY.read_text())
    lk = json.loads(READ.LOCK.read_text())
    return {"seed": bt["seed_hex"], "lock_commit": bt["lock_commit"][:12], "push": {k: bt["push"][k] for k in ("activity_type", "ref", "timestamp")},
            "check_battery_all": all(S.check_battery(bt, lk).values())}


def setup(base):
    root = base / "repo"
    origin = base / "github.com" / "owner" / "repo.git"
    origin.mkdir(parents=True)
    subprocess.run(["git", "init", "-q", "--bare", str(origin)], check=True)
    root.mkdir()
    s3dir = root / "blind" / "s3"
    for name, val in {"ROOT": root, "S3DIR": s3dir, "BUNDLE": s3dir / "bundle", "COMMITMENT": s3dir / "commitment.json",
                      "READER_SECRET": s3dir / "reader_secret", "REVEALED": s3dir / "revealed", "HERE": root / "e029",
                      "READINGS": root / "e029" / "readings", "RERUNS": root / "e029" / "reruns", "RECORDS": root / "e029" / "raw" / "records",
                      "LOCK": root / "e029" / "lock.json", "BATTERY": root / "e029" / "battery.json"}.items():
        setattr(READ, name, val)
    READ.drift = lambda: []  # the freeze check is probe 1's subject
    READ.E010.fetch_pages = lambda url: list(ACTIVITY)
    READ.E010.fetch = fake_fetch
    git("init", "-q", "-b", "main")
    git("remote", "add", "origin", str(origin))
    (root / "README").write_text("v1\n")
    READ.freeze.V1 = commit("the freeze", "README")
    for aid in AIDS:
        (READ.BUNDLE / aid).mkdir(parents=True)
        (READ.BUNDLE / aid / "weights.pt").write_bytes(aid.encode())
    write(READ.COMMITMENT, {"planter_code": code(), "files": {}})
    cc = commit("the commitment", "blind")
    git("push", "-q", "origin", "main")
    return cc


def main():
    base = Path(tempfile.mkdtemp(prefix="l3r7-p2-", dir=os.environ.get("PROBE_TMP")))
    out = {}
    try:
        cc = setup(base)
        now = time.time()
        rnd = S.first_round_after(int(now) - 6000, INFO)  # a round 100 minutes ago
        t_round = S.round_time(rnd, INFO)
        act("push", "refs/heads/main", ZERO, cc, t_round - 7200)

        # A. twenty lock commits, same lock.json, each pushed to its own branch before the round
        locks = []
        for i in range(20):
            git("checkout", "-q", "-B", f"lock-{i}", cc)
            write(READ.LOCK, lock_obj(rnd))
            locks.append(commit(f"the lock ({i})", "e029/lock.json"))
        git("push", "-q", "origin", *[f"lock-{i}" for i in range(20)])
        for i, L in enumerate(locks):
            act("branch_creation", f"refs/heads/lock-{i}", ZERO, L, t_round - 1200 + i)
        rows = []
        for i, L in enumerate(locks):
            git("checkout", "-q", "-B", "main", L)
            for d in ("blind/s3/revealed", "e029/reruns", "e029/raw", "e029/runs"):
                shutil.rmtree(READ.ROOT / d, ignore_errors=True)
            d = draw()
            commit("the battery seed", "e029/battery.json")
            finish_record()
            d["record_checks_all"] = all(READ.record_checks(scored=True).values())
            d["situations_cue_digest"] = hashlib.sha256(P.situations(d["seed"], AIDS[0]).cue.tobytes()).hexdigest()[:12]
            rows.append(d)
        out["A_lock_commits_on_branches"] = {
            "n_candidates": len(rows),
            "distinct_seeds": len({r["seed"] for r in rows}),
            "distinct_situation_sets": len({r["situations_cue_digest"] for r in rows}),
            "all_pass_battery_and_record": all(r["check_battery_all"] and r["record_checks_all"] for r in rows),
            "examples": rows[:3],
        }

        # B. force pushes on main before the round, and one back after it
        ACTIVITY[:] = ACTIVITY[:1]
        prev = cc
        chain = []
        for i in range(5):
            git("checkout", "-q", "-B", "main", cc)
            write(READ.LOCK, lock_obj(rnd))
            L = commit(f"the lock, take {i}", "e029/lock.json")
            git("push", "-q", "-f", "origin", "main")
            act("push" if i == 0 else "force_push", "refs/heads/main", prev, L, t_round - 900 + 60 * i)
            chain.append(L)
            prev = L
        pick = chain[2]
        git("checkout", "-q", "-B", "main", pick)
        git("push", "-q", "-f", "origin", "main")
        act("force_push", "refs/heads/main", prev, pick, t_round + 600)
        for d in ("blind/s3/revealed", "e029/reruns", "e029/raw", "e029/runs"):
            shutil.rmtree(READ.ROOT / d, ignore_errors=True)
        d = draw()
        commit("the battery seed", "e029/battery.json")
        finish_record()
        d["record_checks_all"] = all(READ.record_checks(scored=True).values())
        out["B_force_pushes_on_main"] = {"picked_take": 2, **d}

        # C. readings revealed before the reruns; reruns copied; rerun run records never committed
        git("checkout", "-q", "-B", "main", chain[0])
        for dd in ("blind/s3/revealed", "e029/reruns", "e029/raw", "e029/runs"):
            shutil.rmtree(READ.ROOT / dd, ignore_errors=True)
        ACTIVITY[:] = ACTIVITY[:2]  # main's push and take 0
        draw()
        commit("the battery seed", "e029/battery.json")
        finish_record(reveal_readings_first=True, commit_rerun_runs=False)
        checks = READ.record_checks(scored=True)
        tracked_runs = git("ls-files", "e029/runs").split()
        out["C_readings_revealed_before_reruns"] = {
            "record_checks": checks,
            "reproduction": READ.reproduction(),
            "rerun_run_records_tracked": [p for p in tracked_runs if "rerun-" in p],
            "order": git("log", "--format=%s", f"{chain[0]}..HEAD").split("\n")[::-1],
        }

        # D. a lock pushed after its round, then the ways to try again
        ACTIVITY[:] = ACTIVITY[:1]
        git("checkout", "-q", "-B", "main", cc)
        for dd in ("blind/s3/revealed", "e029/reruns", "e029/raw", "e029/runs"):
            shutil.rmtree(READ.ROOT / dd, ignore_errors=True)
        write(READ.LOCK, lock_obj(rnd))
        late = commit("the lock, pushed late", "e029/lock.json")
        git("push", "-q", "-f", "origin", "main")
        act("push", "refs/heads/main", cc, late, t_round + 5)
        late_draw = draw()
        rnd2 = rnd + 100
        write(READ.LOCK, lock_obj(rnd2))
        second = commit("a second lock on top", "e029/lock.json")
        git("push", "-q", "origin", "main")
        act("push", "refs/heads/main", late, second, S.round_time(rnd2, INFO) - 60)
        second_draw = draw()
        git("checkout", "-q", "-B", "main", cc)
        write(READ.LOCK, lock_obj(rnd2))
        rewritten = commit("the lock, history rewritten", "e029/lock.json")
        git("push", "-q", "-f", "origin", "main")
        act("force_push", "refs/heads/main", second, rewritten, S.round_time(rnd2, INFO) - 30)
        rewritten_draw = draw()
        out["D_lock_pushed_late"] = {"late": late_draw, "second_lock_on_top": second_draw, "history_rewritten_by_force_push": rewritten_draw}

        # E. an honest record rebased after the battery (a rebase or squash merge of the branch)
        git("checkout", "-q", "-B", "main", chain[0])
        for dd in ("blind/s3/revealed", "e029/reruns", "e029/raw", "e029/runs"):
            shutil.rmtree(READ.ROOT / dd, ignore_errors=True)
        ACTIVITY[:] = ACTIVITY[:1]
        act("push", "refs/heads/main", cc, chain[0], t_round - 900)
        draw()
        commit("the battery seed", "e029/battery.json")
        finish_record()
        before = all(READ.record_checks(scored=True).values())
        git("checkout", "-q", "-b", "other", cc)
        (READ.ROOT / "NOTES").write_text("unrelated\n")
        other = commit("unrelated work", "NOTES")
        git("checkout", "-q", "main")
        git("rebase", "-q", "--onto", other, cc, "main")
        after = READ.record_checks(scored=True)
        out["E_rebased_after_the_battery"] = {"record_checks_all_before": before, "failed_after": [k for k, v in after.items() if not v]}
    finally:
        shutil.rmtree(base, ignore_errors=True)
    out["temporary_repository_deleted"] = not base.exists()
    (HERE / "p2_battery_record.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
