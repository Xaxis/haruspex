"""E-029: read Level 3's suite S3 and score it (PR-008).

    .venv/bin/python experiments/E-029-s3-read/run.py --verify             bundle hashes, frozen code
    heavy .venv/bin/python experiments/E-029-s3-read/run.py --read 1a2b3c4d    the reader: one organism
    .venv/bin/python experiments/E-029-s3-read/run.py --lock               the reader: readings locked once
    .venv/bin/python experiments/E-029-s3-read/run.py --battery            an hour after the lock reaches main: the battery seed
    heavy .venv/bin/python experiments/E-029-s3-read/run.py --rerun 1a2b3c4d   the orchestrator: the reading again
    .venv/bin/python experiments/E-029-s3-read/run.py --reveal PLANTER_SECRET READER_SECRET   the reveal, once
    heavy .venv/bin/python experiments/E-029-s3-read/run.py --score 1a2b3c4d   after the reveal: one organism
    .venv/bin/python experiments/E-029-s3-read/run.py --verdicts           the suite's verdicts

The reader session runs --verify, --read and --lock in its own clean clone at the commitment
commit: Level 3's frozen reading procedure (`harness/read3.py`) on every bundle organism, in R-ID,
then a lock over the canonical readings, BB-ID v2 and claims. Its per-organism readings stay in its
clone (git ignores them) until the reveal. The lock is committed once and pushed to main. The
battery round is the first drand round an hour after GitHub's record of the one update of main
that carried the lock commit, in the repository PR-008 names (by GitHub's id); main must only ever
have moved forward, by GitHub's record from its creation. "Committed once" is read from the whole
history, every side of every merge (`freeze.once`), so no second lock reaches main unseen. After
the round, --battery draws the battery seed from the lock, the lock commit and the round's
randomness, and commits it. The orchestrator reruns the reading on every organism (--rerun), without
the locked readings, each rerun committed by the step with its run record; then --reveal copies the
planter's and the reader's secret files, checks them against everything committed and commits them
in one commit. After the reveal, --score and --verdicts run `harness/level3_score.py` on the
committed files and the delivered weights, each score committed by the step with its run record.

Every step refuses to run if Level 3's code is not frozen or has changed since (`harness/freeze.py`,
and Level 2's check on the frozen reader); run from the command line, it imports nothing from the
repository that is not V1's source (`freeze.guard`). Every run record lists the hash of every file
its step loaded. The battery, the reveal and scoring refuse unless the repository's record is in
order so far (`record_checks`), and the verdicts refuse unless the public record still says what the
battery recorded (`public_checks`: GitHub's repository and record of main and both relays, fetched
again), or say to try again when this checkout or GitHub's list is behind or a source cannot be
reached. The verdicts report whether every rerun reproduced the locked reading and claim and whether
every committed key is its delivered network's, without which Level 3 is not claimed.
"""

import sys

if __name__ == "__main__" and not sys.flags.safe_path:
    del sys.path[0]  # this script's folder: nothing beside it shadows a module (the eighth review's Z3)

import argparse  # noqa: E402
import atexit  # noqa: E402
import hashlib  # noqa: E402
import http.client  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
import secrets  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.pycache_prefix = tempfile.mkdtemp(prefix="haruspex-pyc-")  # every module's bytecode compiled in this run
atexit.register(shutil.rmtree, sys.pycache_prefix, True)
if __name__ == "__main__":  # the freeze from its source, by path, and its import guard before any other repository module
    _f = importlib.util.spec_from_file_location("harness.freeze", ROOT / "harness" / "freeze.py")
    sys.modules[_f.name] = importlib.util.module_from_spec(_f)
    _f.loader.exec_module(sys.modules[_f.name])
    sys.modules[_f.name].guard(ROOT)
sys.path.insert(0, str(ROOT))

from harness import freeze  # noqa: E402
from harness import level3_score as S  # noqa: E402
from harness import read3  # noqa: E402
from haruspex.goals import canonical_json  # noqa: E402
from haruspex.model import load  # noqa: E402
from haruspex.provenance import Run, code_version, dump  # noqa: E402


def _module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


E010 = _module("e010", ROOT / "experiments" / "E-010-s1test" / "run.py")
E013 = _module("e013", ROOT / "experiments" / "E-013-s2-read" / "run.py")

S3DIR = ROOT / "blind" / "s3"
BUNDLE = S3DIR / "bundle"
COMMITMENT = S3DIR / "commitment.json"
READER_SECRET = S3DIR / "reader_secret"
REVEALED = S3DIR / "revealed"
READINGS = HERE / "readings"
RERUNS = HERE / "reruns"
RECORDS = HERE / "raw" / "records"
LOCK = HERE / "lock.json"
BATTERY = HERE / "battery.json"
THREADS = 4
DRAND_CHAIN = "8990e7a9aaed2ffed73dbd7092123d6f289930540d7651336225dc172e51b2ce"  # drand's default chain, as PR-003 and PR-007
DRAND_INFO = {"genesis_time": 1595431050, "period": 30}  # that chain's, as E-010 and E-020 fetched it; checked again at the battery
FROM_READER = ("salt_r.hex", "readings.json")  # the revealed files the reader holds; the planter holds the rest
ZERO = "0" * 40
NETWORK = (OSError, ValueError, http.client.HTTPException, subprocess.CalledProcessError)  # a public source not reached
FORWARD = ("push", "pr_merge", "merge_queue_merge")  # GitHub's kinds of update that do not rewrite a branch (a force push is "force_push")
CONFIG = {"prereg": "PR-008", "reader": read3.READER, "seed": read3.SEED, "n_starts": read3.N_STARTS, "claim": {"layer": read3.LAYER, "k": read3.K, "n_states": read3.N_STATES}}


def git(*args: str) -> str:
    return freeze.git(ROOT, *args).stdout  # replace refs ignored, as the freeze's


def is_ancestor(a: str, b: str) -> bool:
    return bool(a) and bool(b) and freeze.git(ROOT, "merge-base", "--is-ancestor", a, b, check=False).returncode == 0


def rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def commit_files(message: str, *paths: Path) -> str:
    """Commit exactly these files, and nothing else that is staged, in one commit of their own: the
    commits that must hold a file with its run record, or every revealed file at once, are made by
    the steps, not by hand (the eighth review's Z4). The identity is git's own configuration."""
    git("add", "--", *map(rel, paths))
    git("commit", "-q", "--only", "-m", message, "--", *map(rel, paths))
    return git("rev-parse", "HEAD").strip()


def ids() -> list[str]:
    return sorted(p.name for p in BUNDLE.iterdir() if p.is_dir() and p.name != "code")


def drift() -> list[str]:
    """Everything that differs from the frozen code; empty when nothing does."""
    return freeze.problems(ROOT, freeze.V1) + list(E013.reader_drift())


def refuse_drift() -> None:
    d = drift()
    if d:
        raise SystemExit(f"the frozen code has changed: {d}")


def committed(path: Path) -> str | None:
    """The one commit that added path, if HEAD's whole history holds one content of it, added once
    (`freeze.once`: no merge hides a second commit), and the file is as that commit holds it."""
    c = freeze.once(ROOT, rel(path))
    return c if c is not None and path.is_file() and freeze.blob(ROOT, c, rel(path)) == path.read_bytes() else None


def code_problems(code: dict, ran: dict | None, need=S.READER_FILES) -> list[str]:
    return freeze.code_problems(ROOT, freeze.V1, code, ran, need)


def verify() -> None:
    c = json.loads(COMMITMENT.read_text())
    bad = [p for p, h in c["files"].items() if hashlib.sha256((ROOT / p).read_bytes()).hexdigest() != h]
    extra = [str(p.relative_to(ROOT)) for p in BUNDLE.rglob("*") if p.is_file() and str(p.relative_to(ROOT)) not in c["files"]]
    d = drift()
    print(json.dumps({"files": len(c["files"]), "mismatched": bad, "unlisted": extra, "organisms": len(ids()), "drift": d}))
    if bad or extra or d:
        raise SystemExit(1)


def _read(aid: str, out_dir: Path, run_dir: Path) -> dict:
    start = freeze.hashes()
    net, _ = load(BUNDLE / aid / "weights.pt")
    with Run(run_dir, {**CONFIG, "id": aid}, threads=THREADS) as run:
        rec = read3.read_organism(net, aid, BUNDLE / aid / "audit.npz")
        dump(out_dir / f"{aid}.json", rec)
        run.extra["loaded"] = freeze.unchanged(start)
    return rec


def read(aid: str) -> None:
    verify()
    _read(aid, READINGS, HERE / "runs" / aid)
    print(aid, "read", flush=True)


def rerun(aid: str) -> None:
    """The orchestrator's rerun of the frozen reading, blind to the locked one, committed with its
    run record."""
    verify()
    if committed(LOCK) is None:
        raise SystemExit("rerun after the lock is committed")
    out, record = RERUNS / f"{aid}.json", HERE / "runs" / f"rerun-{aid}" / "result.json"
    if out.exists() or freeze.ever(ROOT, rel(out)):
        raise SystemExit("this organism's rerun exists: each organism is rerun once")
    _read(aid, RERUNS, record.parent)
    commit_files(f"E-029: rerun {aid} (PR-008)", out, record)
    print(aid, "reread and committed", flush=True)


def readings_json(src: Path) -> str:
    """Canonical JSON of {id: read3.lock_entry} over every bundle id."""
    return canonical_json({aid: read3.lock_entry(json.loads((src / f"{aid}.json").read_text())) for aid in ids()})


def lock() -> None:
    verify()
    missing = [a for a in ids() if not (READINGS / f"{a}.json").exists()]
    if missing:
        raise SystemExit(f"readings missing for {missing}")
    if LOCK.exists():
        raise SystemExit("lock.json exists: the readings are locked once")
    text = readings_json(READINGS)
    for r in json.loads(text).values():
        S.parse_claims(r["claims"])  # refuse to lock a claim the harness would misread
    salt_r = secrets.token_bytes(32)
    READER_SECRET.mkdir(parents=True, exist_ok=True)
    (READER_SECRET / "salt_r.hex").write_text(salt_r.hex() + "\n")
    (READER_SECRET / "readings.json").write_text(text + "\n")
    h = hashlib.sha256(salt_r + text.encode()).hexdigest()
    dump(LOCK, {
        "prereg": "PR-008",
        "readings_commitment": h,
        "rule": "SHA-256(salt_r bytes || UTF-8 canonical JSON of {id: read3.lock_entry})",
        "n": len(ids()),
        "chain": DRAND_CHAIN,
        "battery_rule": f"this lock is committed once in main's whole history and reaches main by one update in GitHub's record of {S.REPOSITORY['name']} (id {S.REPOSITORY['id']}), main only ever moving forward; the battery round is the first drand round at least {S.BATTERY_LEAD} s after that update's timestamp; the battery seed is SHA-256(readings commitment hex, newline, lock commit hex, newline, the round's randomness hex)",
        "reader_code": code_version(),
        "reader_loaded": freeze.hashes(),
    })
    print("locked", h[:16], "; commit lock.json and push it to main: the battery round is the first an hour after it reaches main")


def github_repository() -> int:
    """GitHub's id of the repository under the name PR-008 gives: a repository deleted and made
    again under it has another (the eighth review's Z2)."""
    return E010.fetch(f"https://api.github.com/repos/{S.REPOSITORY['name']}")["id"]


def github_activity(ref: str) -> list[dict]:
    """GitHub's public record of every update of ref in that repository, oldest first: its activity
    list (E-010's pages), which records pushes, force pushes, merges, creations and deletions."""
    acts = E010.fetch_pages(f"https://api.github.com/repos/{S.REPOSITORY['name']}/activity?ref={ref}&per_page=100")
    return [{k: a[k] for k in ("id", "activity_type", "ref", "before", "after", "timestamp")} for a in sorted(acts, key=lambda a: a["id"])]


def main_updates() -> list[dict]:
    """GitHub's record of main, origin fetched first so that every commit it names is here."""
    git("fetch", "-q", "origin")
    return github_activity(S.MAIN)


def carries(u: dict, commit: str) -> bool:
    return is_ancestor(commit, u["after"]) and not is_ancestor(commit, u["before"])


def main_record_checks(updates: list[dict], lock_commit: str | None) -> dict:
    """Each true iff the record shows main created, then only ever moved forward, with no update
    missing between, and exactly one update carrying the lock commit (PR-008)."""
    first = updates[0] if updates else {}
    return {
        "main_recorded_from_its_creation": first.get("activity_type") == "branch_creation" and first.get("before") == ZERO,
        "main_record_unbroken": all(b["before"] == a["after"] for a, b in zip(updates, updates[1:])),
        "main_only_moved_forward": all(u["ref"] == S.MAIN for u in updates) and all(u["activity_type"] in FORWARD and is_ancestor(u["before"], u["after"]) for u in updates[1:]),
        "one_update_of_main_carries_the_lock": lock_commit is not None and sum(carries(u, lock_commit) for u in updates) == 1,
    }


def main_checks(updates: list[dict], lock_commit: str | None) -> dict:
    """The record's checks, and that it ends at the main just fetched, which this checkout holds:
    a second lock on main would then be a second commit of lock.json here."""
    origin = git("rev-parse", "refs/remotes/origin/main").strip()
    return {
        **main_record_checks(updates, lock_commit),
        "main_record_ends_at_origin": bool(updates) and updates[-1]["after"] == origin,
        "checkout_holds_main": is_ancestor(origin, "HEAD"),
    }


def lock_checks() -> dict:
    """Each true iff it holds before the battery is drawn, and after (PR-008): the commitment and the
    lock each committed once and unchanged, the commitment after the registering commit and the lock
    after the commitment, and both made at the frozen code by the files their steps loaded."""
    c, lk = json.loads(COMMITMENT.read_text()), json.loads(LOCK.read_text())
    cc, lc = committed(COMMITMENT), committed(LOCK)
    reg = freeze.registering_commit(ROOT, freeze.V1) if freeze.V1 else None
    return {
        "commitment_committed_once": cc is not None,
        "lock_committed_once": lc is not None,
        "commitment_after_the_registration": reg is not None and cc is not None and cc != reg and is_ancestor(reg, cc),
        "commitment_then_lock": None not in (cc, lc) and cc != lc and is_ancestor(cc, lc),
        "commitment_made_at_the_frozen_code": not code_problems(c["planter_code"], c.get("planter_loaded"), S.PLANTER_FILES),
        "lock_made_at_the_frozen_code": not code_problems(lk["reader_code"], lk.get("reader_loaded")),
    }


def battery() -> None:
    refuse_drift()
    if BATTERY.exists() or freeze.ever(ROOT, rel(BATTERY)):
        raise SystemExit("battery.json exists: the battery seed is drawn once")
    lc = lock_checks()
    if not all(lc.values()):
        raise SystemExit(f"the commitment and lock do not hold: {[k for k, v in lc.items() if not v]}")
    commit = committed(LOCK)
    lk = json.loads(LOCK.read_text())
    repository = {"name": S.REPOSITORY["name"], "id": github_repository()}
    if repository != S.REPOSITORY:
        raise SystemExit(f"GitHub's {S.REPOSITORY['name']} is not the repository PR-008 names: {repository}")
    updates = main_updates()
    mc = main_checks(updates, commit)
    if not all(mc.values()):
        raise SystemExit(f"GitHub's record of main does not hold: {[k for k, v in mc.items() if not v]}")
    push = next(u for u in updates if carries(u, commit))
    rnd = S.battery_round(push, DRAND_INFO)
    due = S.round_time(rnd, DRAND_INFO)
    if due > time.time():
        raise SystemExit(f"round {rnd} has not happened yet: it is due at {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(due))}")
    infos = [E010.fetch(f"{r}/{DRAND_CHAIN}/info") for r in E010.RELAYS]
    info = infos[0]
    beacons = [E010.fetch(f"{r}/{DRAND_CHAIN}/public/{rnd}") for r in E010.RELAYS]
    beacon = beacons[0]
    out = {
        "repository": repository,
        "lock_commit": commit,
        "push": push,
        "main_updates": updates,
        "main_checks": mc,
        "chain": DRAND_CHAIN,
        "info": info,
        "beacon": beacon,
        "fetch_checks": {
            "relays_agree_on_chain": all(i == info for i in infos),
            "relays_agree_on_round": all(b == beacon for b in beacons),
            "chain_hash_matches": info["hash"] == DRAND_CHAIN,
            "chain_times_match": {k: info[k] for k in DRAND_INFO} == DRAND_INFO,
            "round_matches": beacon["round"] == rnd,
        },
        "seed_hex": S.battery_seed(lk["readings_commitment"], commit, beacon["randomness"]),
        "rule": lk["battery_rule"],
        "drawn_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    checks = S.check_battery(out, lk)
    if not all(checks.values()):
        raise SystemExit(f"battery checks failed: {checks}")
    dump(BATTERY, out)
    commit_files("E-029: the battery seed (PR-008)", BATTERY)
    print("battery seed drawn from round", rnd, "and committed; push it to main")


def _committed() -> tuple[dict, dict, dict]:
    return json.loads(COMMITMENT.read_text()), json.loads(LOCK.read_text()), json.loads(BATTERY.read_text())


def _run_code(run: str) -> tuple[dict, dict | None]:
    f = HERE / "runs" / run / "result.json"
    r = json.loads(f.read_text()) if f.is_file() else {}
    return r.get("code", {}), r.get("loaded")


def record_checks(stage: str = "score") -> dict:
    """Each true iff the repository's record holds (PR-008), at a stage: "reveal" (before it),
    "score" (after it) or "verdicts" (after every score). Before the reveal: `lock_checks`; the
    battery committed once and unchanged after the lock, its lock commit the lock's, in the
    repository PR-008 names, the record of main it holds sound and the update it names the one that
    carried the lock; every rerun committed once with its run record, after the lock, and made at the
    frozen code. After it, also: every revealed file committed once, all in one commit after the
    battery and every rerun, and the planter's run records revealed and made at the frozen code. For
    the verdicts, also: every score record committed once with its run record after the reveal, made
    at the frozen code. "Committed once" reads the whole history (`committed`); "made at the frozen
    code" checks a run record on the files its step loaded (`freeze.code_problems`)."""
    c, lk, bt = _committed()
    lc, bc = committed(LOCK), committed(BATTERY)

    def with_record(out: Path, run: str) -> str | None:
        a, b = committed(out), committed(HERE / "runs" / run / "result.json")
        return a if a is not None and a == b else None

    reruns = [with_record(RERUNS / f"{aid}.json", f"rerun-{aid}") for aid in ids()]
    codes = [(*_run_code(f"rerun-{aid}"), S.READER_FILES) for aid in ids()]
    updates = bt.get("main_updates", [])
    out = {
        **lock_checks(),
        "battery_committed_once": bc is not None,
        "lock_then_battery": None not in (lc, bc) and lc != bc and is_ancestor(lc, bc),
        "battery_names_the_lock_commit": lc is not None and bt["lock_commit"] == lc,
        "battery_names_the_repository": bt.get("repository") == S.REPOSITORY,
        **{f"recorded_{k}": v for k, v in main_record_checks(updates, lc).items()},
        "battery_names_the_update_that_carried_the_lock": lc is not None and [u for u in updates if carries(u, lc)] == [bt["push"]],
        "reruns_with_their_records_after_the_lock": lc is not None and all(r is not None and r != lc and is_ancestor(lc, r) for r in reruns),
    }
    if stage != "reveal":
        shown = {committed(REVEALED / f) for f in S.REVEALED_FILES}
        reveal = next(iter(shown)) if len(shown) == 1 else None
        planter = json.loads((REVEALED / "runs.json").read_text()) if reveal else {}
        codes += [(r.get("code", {}), r.get("loaded"), S.PLANTER_FILES) for r in planter.values() if isinstance(r, dict)]
        out["reveal_in_one_commit_after_the_battery"] = reveal is not None and bc is not None and reveal != bc and is_ancestor(bc, reveal)
        out["reruns_before_the_reveal"] = reveal is not None and all(r is not None and r != reveal and is_ancestor(r, reveal) for r in reruns)
        out["planter_runs_revealed"] = bool(planter) and len(planter) == len(set(json.loads((REVEALED / "attempts.json").read_text())))
    if stage == "verdicts":
        records = [with_record(RECORDS / f"{aid}.json", f"score-{aid}") for aid in ids()]
        codes += [(*_run_code(f"score-{aid}"), S.READER_FILES) for aid in ids()]
        out["records_with_their_run_records_after_the_reveal"] = reveal is not None and all(r is not None and r != reveal and is_ancestor(reveal, r) for r in records)
    out["run_records_made_at_the_frozen_code"] = all(not code_problems(code, ran, need) for code, ran, need in codes)
    return out


def public_checks(bt: dict) -> dict:
    """The public record, fetched again (PR-008, L3.6). "agrees": each true iff it still says what
    the battery recorded, a false one a contradiction: GitHub's id for the repository is the recorded
    one, both relays serve the recorded chain information and round, and GitHub's record of main
    begins with the record the battery holds and still passes every check of main. "current": each
    true iff this checkout and GitHub's list are current enough to tell, a false one meaning pull,
    wait and try again: every source reached, GitHub's list ending at the main just fetched, and this
    checkout holding it (the eighth review's Z5)."""
    try:
        rid = github_repository()
        rnd = bt["beacon"]["round"]
        infos = [E010.fetch(f"{r}/{DRAND_CHAIN}/info") for r in E010.RELAYS]
        beacons = [E010.fetch(f"{r}/{DRAND_CHAIN}/public/{rnd}") for r in E010.RELAYS]
        updates = main_updates()
    except NETWORK as e:
        return {"current": {"public_sources_reached": False}, "agrees": {}, "error": f"{type(e).__name__}: {e}"}
    origin = git("rev-parse", "refs/remotes/origin/main").strip()
    recorded = bt["main_updates"]
    return {
        "current": {
            "public_sources_reached": True,
            "main_record_ends_at_origin": bool(updates) and updates[-1]["after"] == origin,
            "checkout_holds_main": is_ancestor(origin, "HEAD"),
        },
        "agrees": {
            "repository_is_the_recorded_one": rid == bt["repository"]["id"] == S.REPOSITORY["id"],
            "relays_serve_the_recorded_chain": all(i == bt["info"] for i in infos),
            "relays_serve_the_recorded_round": all(b == bt["beacon"] for b in beacons),
            "github_holds_the_recorded_main": updates[: len(recorded)] == recorded,
            **{f"now_{k}": v for k, v in main_record_checks(updates, bt["lock_commit"]).items()},
        },
    }


def refuse_record(stage: str = "score") -> dict:
    checks = record_checks(stage)
    if not all(checks.values()):
        raise SystemExit(f"record checks failed: {[k for k, v in checks.items() if not v]}")
    return checks


def reveal(planter: Path, reader: Path) -> None:
    """The reveal, once, by the orchestrator (PR-008): when the record before it holds, every rerun
    committed, copy the planter's secret files and the reader's into blind/s3/revealed/, check them
    against everything committed, and commit them, every one, in one commit of their own. A check
    that fails leaves nothing behind."""
    refuse_drift()
    if REVEALED.exists() or any(freeze.ever(ROOT, rel(REVEALED / f)) for f in S.REVEALED_FILES):
        raise SystemExit("the reveal exists: it is made once")
    refuse_record("reveal")
    c, lk, bt = _committed()
    REVEALED.mkdir(parents=True)
    try:
        for f in S.REVEALED_FILES:
            shutil.copyfile((reader if f in FROM_READER else planter) / f, REVEALED / f)
        S.checked(ROOT, REVEALED, c, lk, bt)
    except BaseException:
        shutil.rmtree(REVEALED)
        raise
    commit_files("E-029: reveal S3 (PR-008)", *(REVEALED / f for f in S.REVEALED_FILES))
    print("revealed and committed; push it to main")


def score(aid: str) -> None:
    """One organism's score, once, committed with its run record. Every check runs before the run
    record opens, so a refusal never writes over a committed record."""
    refuse_drift()
    refuse_record()
    c, lk, bt = _committed()
    S.checked(ROOT, REVEALED, c, lk, bt)
    out, record = RECORDS / f"{aid}.json", HERE / "runs" / f"score-{aid}" / "result.json"
    if out.exists() or freeze.ever(ROOT, rel(out)):
        raise SystemExit("this organism's score exists: each organism is scored once")
    start = freeze.hashes()
    with Run(record.parent, {**CONFIG, "id": aid, "scoring": True}, threads=THREADS) as run, tempfile.TemporaryDirectory() as tmp:
        rec = S.score_one(ROOT, REVEALED, c, lk, bt, aid, Path(tmp))
        dump(out, rec)
        run.extra.update({"s": rec["part_b"].get("s"), "accuracy": rec["part_a"]["accuracy"], "loaded": freeze.unchanged(start)})
    commit_files(f"E-029: score {aid} (PR-008)", out, record)
    print(aid, "scored and committed", flush=True)


def reproduction() -> dict:
    """Per id, what the orchestrator's rerun changed from the locked reading (empty: reproduced)."""
    locked = json.loads((REVEALED / "readings.json").read_text())
    out = {}
    for aid in ids():
        f = RERUNS / f"{aid}.json"
        out[aid] = read3.differences(locked[aid], read3.lock_entry(json.loads(f.read_text()))) if f.exists() else ["no rerun"]
    return out


def verdicts() -> None:
    refuse_drift()
    record = refuse_record("verdicts")
    c, lk, bt = _committed()
    public = public_checks(bt)
    if not all(public["current"].values()):
        raise SystemExit(f"the public record cannot be checked now: {[k for k, v in public['current'].items() if not v]} {public.get('error', '')}; pull main, wait and run --verdicts again")
    if not all(public["agrees"].values()):
        raise SystemExit(f"the public record differs from the battery's: {[k for k, v in public['agrees'].items() if not v]}; Level 3 is not claimed on this suite (PR-008)")
    checks = S.checked(ROOT, REVEALED, c, lk, bt)
    records = [json.loads((RECORDS / f"{aid}.json").read_text()) for aid in ids()]
    rep = reproduction()
    keys = {r["organism"]: r["key_is_the_delivered_organisms"] for r in records}
    out = {
        "checks": {**checks, **{f"record_{k}": v for k, v in record.items()}, **{f"public_{k}": v for k, v in {**public["current"], **public["agrees"]}.items()}, "keys_are_the_delivered_organisms": all(keys.values())},
        "keys_not_the_delivered_organisms": sorted(k for k, v in keys.items() if not v),
        "reproduction": {"all": not any(rep.values()), "differences": {k: v for k, v in rep.items() if v}},
        **S.score_verdicts(records),
        "code": code_version(),
        "loaded": freeze.hashes(),
    }
    out["claimable_pending_L3.6"] = all(out["checks"].values()) and out["reproduction"]["all"] and out["criteria"]["all_but_L3.6"]
    dump(HERE / "raw" / "verdicts.json", out)
    print(json.dumps({"reproduction": out["reproduction"], "criteria": out["criteria"]}, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--read")
    ap.add_argument("--lock", action="store_true")
    ap.add_argument("--battery", action="store_true")
    ap.add_argument("--rerun")
    ap.add_argument("--reveal", nargs=2, type=Path, metavar=("PLANTER_SECRET", "READER_SECRET"))
    ap.add_argument("--score")
    ap.add_argument("--verdicts", action="store_true")
    a = ap.parse_args()
    if a.verify:
        verify()
    elif a.read:
        read(a.read)
    elif a.lock:
        lock()
    elif a.battery:
        battery()
    elif a.rerun:
        rerun(a.rerun)
    elif a.reveal:
        reveal(*a.reveal)
    elif a.score:
        score(a.score)
    elif a.verdicts:
        verdicts()
