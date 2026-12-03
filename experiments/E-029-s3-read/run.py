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
clone (git ignores them) until the reveal. --verify checks the commitment's own record before
anything is read. --lock checks its own record before it writes, commits lock.json once, and is
pushed to main. The battery round is the first drand round later than an hour after GitHub's record
of the one update of main that carried the lock commit, in the repository PR-008 names (by GitHub's id); main
must only ever have moved forward, by GitHub's record from its creation. "Committed once" is read
from the whole history, every side of every merge (`freeze.once`), so no second lock reaches main
unseen. After the round, --battery, on a checkout at origin's main, draws the battery seed from the
lock, the lock commit and the round's randomness, and commits battery.json, a function of public
data that a second draw writes the same. The orchestrator reruns the reading on every organism
(--rerun), without the locked readings, each rerun committed by the step with its run record; then
--reveal copies the planter's and the reader's secret files, checks them against everything
committed and commits them in one commit. After the reveal, --score and --verdicts run
`harness/level3_score.py` on the committed files and the delivered weights, each score and the
verdicts committed by the step with a run record. Each of these outputs is a function of what was
committed and of public data, its timings and code in its run record, so a step made again on the
same machine, with the packages requirements.lock pins, writes the same file: every Run computes at
THREADS threads, torch's and numpy's BLAS both pinned whatever the environment sets, and refuses to
start while a variable it knows chooses numerical kernels is set (`provenance.pin_threads`; the
eleventh review's B-2, the twelfth's S-3). Such an output may be committed more than once with
one content, and two contents fail ("made once", `made`; the tenth review's B-1). Each step refuses
if this checkout or origin's main, fetched first, already holds its output, and says which to push
or pull; push a step's commit before running it again anywhere, and reconcile a refused push by a
merge, never a rebase (the eleventh review's S-1).

The steps commit under git's identity (user.name and user.email, or GIT_AUTHOR_* and
GIT_COMMITTER_* in the environment; once PR-008 is registered, the registering commit's author), one
at a time, and need a full checkout; each runs in a clone of
its own that no other session edits. A step whose commit fails leaves its files written and checked,
and running it again commits them (`freeze.commit`).

Every step refuses to run if Level 3's code is not frozen or has changed since (`harness/freeze.py`,
and Level 2's check on the frozen reader); run from the command line, it imports nothing from the
repository that is not V1's source, and loads E-010, E-001 and E-013 by path only after checking
them (`freeze.guard`, `freeze.load`). Every run record lists the hash of every file its step loaded.
The battery, the reveal and scoring refuse unless the repository's record is in order so far
(`record_checks`). The verdicts fetch the public record again (`public_checks`: GitHub's repository
and record of main and the relays, named fields only): they say to try again when this checkout or
GitHub's list is behind or has a gap, or no relay answers, and commit a contradiction with the
verdicts, which then claim nothing. The verdicts report whether every rerun reproduced the locked
reading and claim and whether every committed key is its delivered network's, without which Level 3
is not claimed.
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


E010 = freeze.load("e010", "experiments/E-010-s1test/run.py", "experiments/E-001-substrate/run.py", root=ROOT)  # each checked before it runs
E013 = freeze.load("e013", "experiments/E-013-s2-read/run.py", root=ROOT)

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
VERDICTS = HERE / "raw" / "verdicts.json"
VERDICTS_RUN = HERE / "runs" / "verdicts" / "result.json"
ORIGIN_MAIN = "refs/remotes/origin/main"
THREADS = 4
DRAND_CHAIN = "8990e7a9aaed2ffed73dbd7092123d6f289930540d7651336225dc172e51b2ce"  # drand's default chain, as PR-003 and PR-007
DRAND_INFO = {"genesis_time": 1595431050, "period": 30}  # that chain's, as E-010 and E-020 fetched it; checked again at the battery
INFO_FIELDS = ("hash", "genesis_time", "period", "public_key")  # what the battery keeps of a relay's chain information
BEACON_FIELDS = ("round", "randomness", "signature")  # and of its beacon: a field a relay adds later is not a difference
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
    """Commit exactly these files in one commit of their own (`freeze.commit`): the commits that
    must hold a file with its run record, or every revealed file at once, are made by the steps, not
    by hand (the eighth review's Z4)."""
    return freeze.commit(ROOT, message, *map(rel, paths))


def fetched_main() -> str:
    freeze.fetch(ROOT)  # one step at a time, so that pool jobs sharing a clone do not collide (the eleventh review's m-3)
    return ORIGIN_MAIN


def pick(d: dict, fields: tuple) -> dict:
    return {k: d.get(k) for k in fields}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def written(out: Path, record: Path) -> bool:
    """True iff an earlier run of this step wrote its output and a completed run record made at the
    frozen code that names the output's SHA-256 (the tenth review's m-5), and only their commit
    failed: committing them is what is left (the ninth review's S2). Outputs are written after every
    check of the run, so an output with such a record is one that passed them."""
    try:
        r = json.loads(record.read_text())
        json.loads(out.read_text())
    except (OSError, ValueError):
        return False
    return r.get("status") == "completed" and r.get("output_sha256") == sha(out) and not code_problems(r.get("code", {}), r.get("loaded"))


def unmade(outs: list[Path], what: str, rule: str) -> str:
    """Refuse a step whose output this checkout or origin's main, fetched now, already holds (the
    tenth review's B-1): its commit is pushed before the step is run again anywhere. The refusal says
    which holds it: one on main is pulled, a commit only here is pushed (the eleventh review's m-5,
    the twelfth's m-4)."""
    main = fetched_main()
    for rev, where, act in ((main, "main", "pull main"), ("HEAD", "this checkout's history", "push this checkout's commit to main")):
        if any(freeze.ever(ROOT, rel(out), rev) for out in outs):
            raise SystemExit(f"{what} is in {where}: {rule}; {act}, and do not make it again")
    return main


def ids() -> list[str]:
    return sorted(p.name for p in BUNDLE.iterdir() if p.is_dir() and p.name != "code")


def drift() -> list[str]:
    """Everything that differs from the frozen code; empty when nothing does."""
    return freeze.problems(ROOT, freeze.V1) + list(E013.reader_drift())


def refuse_drift() -> None:
    d = drift()
    if d:
        raise SystemExit(f"the frozen code has changed: {d}")


def additions(path: Path) -> list[str]:
    """The commits that added path, if HEAD's whole history holds one content of it, no merge added
    it (`freeze.held`), and the file is as committed; empty otherwise."""
    cs = freeze.held(ROOT, rel(path))
    return cs if cs and path.is_file() and freeze.blob(ROOT, cs[0], rel(path)) == path.read_bytes() else []


def committed(path: Path) -> str | None:
    """The one commit that added path, if HEAD's whole history holds one content of it, added once
    (no merge hides a second commit), and the file is as that commit holds it."""
    cs = additions(path)
    return cs[0] if len(cs) == 1 else None


def record_of(out: Path) -> Path:
    """The run record a step commits with its output: a rerun's, a score's or the verdicts'.
    `tools/check.py` pairs them the same way at the push (the thirteenth review's S-2)."""
    if out == VERDICTS:
        return VERDICTS_RUN
    return HERE / "runs" / f"{'rerun' if out.parent == RERUNS else 'score'}-{out.stem}" / "result.json"


def made(out: Path, need=S.READER_FILES) -> list[str]:
    """The commits that added a step's output, if HEAD's whole history holds one content of it
    (`additions`: a step made again writes the same output, so it may be committed more than once,
    as the battery may; the tenth review's B-1) and each such commit also added the run record
    beside it (`record_of`, `freeze.recorded`), completed, naming the output's SHA-256 and made at
    the frozen code by the files its step loaded (each commit's own record is read); empty
    otherwise."""
    cs, record = additions(out), record_of(out)
    if not cs or freeze.recorded(ROOT, rel(out), rel(record)) != cs:
        return []
    h = sha(out)
    for c in cs:
        try:
            r = json.loads(freeze.blob(ROOT, c, rel(record)) or b"")
        except ValueError:
            return []
        if r.get("status") != "completed" or r.get("output_sha256") != h or code_problems(r.get("code", {}), r.get("loaded"), need):
            return []
    return cs


def after_one(earlier: list[str], later: list[str]) -> bool:
    """True iff each commit in later has a commit of earlier among its ancestors."""
    return bool(earlier) and bool(later) and all(any(e != x and is_ancestor(e, x) for e in earlier) for x in later)


def code_problems(code: dict, ran: dict | None, need=S.READER_FILES) -> list[str]:
    return freeze.code_problems(ROOT, freeze.V1, code, ran, need)


def commitment_checks() -> dict:
    """Each true iff it holds before anything is read (the ninth review's S1): the commitment
    committed once and unchanged, after the registering commit, and made at the frozen code by the
    files its step loaded."""
    c, cc = json.loads(COMMITMENT.read_text()), committed(COMMITMENT)
    reg = freeze.registering_commit(ROOT, freeze.V1) if freeze.V1 else None
    return {
        "commitment_committed_once": cc is not None,
        "commitment_after_the_registration": reg is not None and cc is not None and cc != reg and is_ancestor(reg, cc),
        "commitment_made_at_the_frozen_code": isinstance(c.get("planter_code"), dict) and not code_problems(c["planter_code"], c.get("planter_loaded"), S.PLANTER_FILES),
    }


def verify() -> None:
    """The bundle against its commitment, no file under blind/s3/ committed that the protocol does
    not name (the ninth review's m3), the frozen code, and the commitment's own checks."""
    c = json.loads(COMMITMENT.read_text())
    files = c.get("files")
    if not isinstance(files, dict):  # a malformed commitment is refused, not a crash (the tenth review's m-4)
        raise SystemExit("the commitment names no bundle files")
    bad = [p for p, h in files.items() if not (ROOT / p).is_file() or sha(ROOT / p) != h]
    extra = [str(p.relative_to(ROOT)) for p in BUNDLE.rglob("*") if p.is_file() and str(p.relative_to(ROOT)) not in files]
    named = {rel(COMMITMENT), *files, *(rel(REVEALED / f) for f in S.REVEALED_FILES)}
    stray = sorted(set(git("ls-files", "--", rel(S3DIR)).split()) - named)
    d = drift()
    failed = [k for k, v in commitment_checks().items() if not v]
    print(json.dumps({"files": len(files), "mismatched": bad, "unlisted": extra, "stray": stray, "organisms": len(ids()), "drift": d, "commitment_checks_failed": failed}))
    if bad or extra or stray or d or failed:
        raise SystemExit(1)


def _read(aid: str, out_dir: Path, run_dir: Path) -> dict:
    """The frozen reading of one organism, written after the files the step loaded are checked
    unchanged, so that an output on disk is one that passed (the ninth review's S2). Its timings go
    to the run record, and the Run pins the threads, so that a reading made again is the same file
    (the tenth review's B-1, the eleventh's B-2), and the run record names the output's SHA-256
    (m-5)."""
    start = freeze.hashes()
    net, _ = load(BUNDLE / aid / "weights.pt")
    out = out_dir / f"{aid}.json"
    with Run(run_dir, {**CONFIG, "id": aid}, threads=THREADS) as run:
        rec = read3.read_organism(net, aid, BUNDLE / aid / "audit.npz")
        run.extra["seconds"] = rec.pop("seconds", None)
        run.extra["loaded"] = freeze.unchanged(start)
        dump(out, rec)
        run.extra["output_sha256"] = sha(out)
    return rec


def read(aid: str) -> None:
    verify()
    _read(aid, READINGS, HERE / "runs" / aid)
    print(aid, "read", flush=True)


def rerun(aid: str) -> None:
    """The orchestrator's rerun of the frozen reading, blind to the locked one, committed with its
    run record; if an earlier rerun's commit failed, its output and record are committed."""
    verify()
    if committed(LOCK) is None:
        raise SystemExit("rerun after the lock is committed")
    out = RERUNS / f"{aid}.json"
    record = record_of(out)
    main = unmade([out], "this organism's rerun", "each organism is rerun once")
    if any(freeze.ever(ROOT, rel(REVEALED / f), rev) for f in S.REVEALED_FILES for rev in ("HEAD", main)):
        raise SystemExit("the reveal is committed: every rerun comes before it")
    freeze.identity(ROOT)
    if not written(out, record):
        _read(aid, RERUNS, record.parent)
    commit_files(f"E-029: rerun {aid} (PR-008)", out, record)
    print(aid, "reread and committed", flush=True)


def readings_json(src: Path) -> str:
    """Canonical JSON of {id: read3.lock_entry} over every bundle id."""
    return canonical_json({aid: read3.lock_entry(json.loads((src / f"{aid}.json").read_text())) for aid in ids()})


def lock() -> None:
    """The lock, once, committed: refused if lock.json was ever committed here or on main, or this
    checkout is not on main, and checked on its own record before anything is written (the ninth
    review's S1). A lock whose commit failed is made again: nothing of it is public."""
    verify()
    start = freeze.hashes()
    freeze.identity(ROOT)
    main = fetched_main()
    if any(freeze.ever(ROOT, rel(LOCK), rev) for rev in ("HEAD", main)):
        raise SystemExit("lock.json is committed: the readings are locked once")
    if not is_ancestor("HEAD", main):
        raise SystemExit("this checkout is not on main: lock in a clone of main at the commitment or later")
    missing = [a for a in ids() if not (READINGS / f"{a}.json").exists()]
    if missing:
        raise SystemExit(f"readings missing for {missing}")
    text = readings_json(READINGS)
    for r in json.loads(text).values():
        S.parse_claims(r["claims"])  # refuse to lock a claim the harness would misread
    code, loaded = code_version(), freeze.unchanged(start)
    own = code_problems(code, loaded)
    if own:
        raise SystemExit(f"this step's own record would not be the frozen code's: {own}; nothing is written")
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
        "battery_rule": f"this lock is committed once in main's whole history and reaches main by one update in GitHub's record of {S.REPOSITORY['name']} (id {S.REPOSITORY['id']}), main only ever moving forward; the battery round is the first drand round whose time is later than {S.BATTERY_LEAD} s after that update's timestamp; the battery seed is SHA-256(readings commitment hex, newline, lock commit hex, newline, the round's randomness hex)",
        "reader_code": code,
        "reader_loaded": loaded,
    })
    commit_files("E-029: the lock (PR-008)", LOCK)
    print("locked", h[:16], "and committed; push it to main: the battery round is the first an hour after it reaches main")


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
    freeze.fetch(ROOT)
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
    lk, cc, lc = json.loads(LOCK.read_text()), committed(COMMITMENT), committed(LOCK)
    return {
        **commitment_checks(),
        "lock_committed_once": lc is not None,
        "commitment_then_lock": cc is not None and lc is not None and cc != lc and is_ancestor(cc, lc),
        "lock_made_at_the_frozen_code": isinstance(lk.get("reader_code"), dict) and not code_problems(lk["reader_code"], lk.get("reader_loaded")),
    }


def battery() -> None:
    """The battery seed, drawn once and committed. battery.json is a function of public data (the
    lock, GitHub's record of main up to the update that carried it, and the round's beacon), so a
    draw made again, after a commit that failed or in another clone, is the same file (the ninth
    review's S3)."""
    refuse_drift()
    start = freeze.hashes()
    if freeze.ever(ROOT, rel(BATTERY)):
        raise SystemExit("battery.json is in this checkout's history: the battery seed is drawn once; push this checkout's commit to main if main lacks it")
    freeze.identity(ROOT)
    lc = lock_checks()
    if not all(lc.values()):
        raise SystemExit(f"the commitment and lock do not hold: {[k for k, v in lc.items() if not v]}")
    commit = committed(LOCK)
    lk = json.loads(LOCK.read_text())
    repository = {"name": S.REPOSITORY["name"], "id": github_repository()}
    if repository != S.REPOSITORY:
        raise SystemExit(f"GitHub's {S.REPOSITORY['name']} is not the repository PR-008 names: {repository}")
    updates = main_updates()
    if git("rev-parse", "HEAD").strip() != git("rev-parse", ORIGIN_MAIN).strip():
        raise SystemExit("draw the battery on main as it is: this checkout's HEAD must be origin's main (pull it, or clone it)")
    mc = main_checks(updates, commit)
    if not all(mc.values()):
        raise SystemExit(f"GitHub's record of main does not hold: {[k for k, v in mc.items() if not v]}")
    i = next(k for k, u in enumerate(updates) if carries(u, commit))
    push, recorded = updates[i], updates[: i + 1]
    rnd = S.battery_round(push, DRAND_INFO)
    due = S.round_time(rnd, DRAND_INFO)
    if due > time.time():
        raise SystemExit(f"round {rnd} has not happened yet: it is due at {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(due))}")
    infos = [pick(E010.fetch(f"{r}/{DRAND_CHAIN}/info"), INFO_FIELDS) for r in E010.RELAYS]
    info = infos[0]
    beacons = [pick(E010.fetch(f"{r}/{DRAND_CHAIN}/public/{rnd}"), BEACON_FIELDS) for r in E010.RELAYS]
    beacon = beacons[0]
    out = {
        "repository": repository,
        "lock_commit": commit,
        "push": push,
        "main_updates": recorded,
        "main_checks": main_record_checks(recorded, commit),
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
    }
    checks = S.check_battery(out, lk)
    if not all(checks.values()):
        raise SystemExit(f"battery checks failed: {checks}")
    freeze.unchanged(start)  # the files this step loaded, unchanged while it ran (the tenth review's m-6)
    dump(BATTERY, out)  # written again by a draw made again: the same file
    commit_files("E-029: the battery seed (PR-008)", BATTERY)
    print("battery seed drawn from round", rnd, "and committed; push it to main")


def _committed() -> tuple[dict, dict, dict]:
    return json.loads(COMMITMENT.read_text()), json.loads(LOCK.read_text()), json.loads(BATTERY.read_text())


def record_checks(stage: str = "score") -> dict:
    """Each true iff the repository's record holds (PR-008), at a stage: "reveal" (before it),
    "score" (after it), "verdicts" (after every score) or "final" (after the verdicts). Before the
    reveal: `lock_checks`; the battery drawn once after the lock, its lock commit the lock's, in the
    repository PR-008 names, the record of main it holds sound and the update it names the one that
    carried the lock; every rerun made with its run records after the lock (`made`). After it, also:
    every revealed file made, each commit that adds one adding all of them, each such commit after
    the battery and every rerun, and the planter's run records revealed and made at the frozen code.
    For the verdicts, also: every score made with its run records after the reveal; and at the end,
    the verdicts drawn once with their run records after every score. "Committed once" (the
    commitment and the lock, which hold salts) reads the whole history (`committed`); the battery
    and the steps' outputs, functions of what was committed and of public data, may be committed
    more than once with one content (`additions`, `made`; the ninth review's S3, the tenth's B-1)."""
    c, lk, bt = _committed()
    lc, bcs = committed(LOCK), additions(BATTERY)
    reruns = [made(RERUNS / f"{aid}.json") for aid in ids()]
    updates = bt.get("main_updates", [])
    out = {
        **lock_checks(),
        "battery_drawn_once": bool(bcs),
        "lock_then_battery": lc is not None and after_one([lc], bcs),
        "battery_names_the_lock_commit": lc is not None and bt.get("lock_commit") == lc,
        "battery_names_the_repository": bt.get("repository") == S.REPOSITORY,
        **{f"recorded_{k}": v for k, v in main_record_checks(updates, lc).items()},
        "battery_names_the_update_that_carried_the_lock": lc is not None and [u for u in updates if carries(u, lc)] == [bt.get("push")],
        "reruns_with_their_records_after_the_lock": lc is not None and all(after_one([lc], r) for r in reruns),
    }
    if stage == "reveal":
        return out
    shown = [additions(REVEALED / f) for f in S.REVEALED_FILES]
    reveals = shown[0] if all(set(x) == set(shown[0]) for x in shown) else []
    planter = json.loads((REVEALED / "runs.json").read_text()) if reveals else {}
    out["reveal_in_one_commit_after_the_battery"] = after_one(bcs, reveals)
    out["reruns_before_the_reveal"] = bool(reveals) and all(after_one(r, reveals) for r in reruns)
    out["planter_runs_revealed"] = bool(planter) and len(planter) == len(set(json.loads((REVEALED / "attempts.json").read_text())))
    out["planter_runs_made_at_the_frozen_code"] = all(isinstance(r, dict) and not code_problems(r.get("code", {}), r.get("loaded"), S.PLANTER_FILES) for r in planter.values())
    if stage == "score":
        return out
    records = [made(RECORDS / f"{aid}.json") for aid in ids()]
    out["records_with_their_run_records_after_the_reveal"] = all(after_one(reveals, r) for r in records)
    if stage == "final":
        drawn = made(VERDICTS)
        out["verdicts_drawn_once_after_every_score"] = bool(drawn) and all(after_one(r, drawn) for r in records)
    return out


def relay_answers(path: str, fields: tuple) -> list[dict]:
    """Each relay's answer, its named fields only; a relay that cannot be reached, or whose answer
    lacks a named field, gives none: only a different value is a contradiction (the tenth review's
    m-3)."""
    out = []
    for r in E010.RELAYS:
        try:
            a = E010.fetch(f"{r}/{DRAND_CHAIN}/{path}")
        except NETWORK:
            continue
        if isinstance(a, dict) and all(k in a for k in fields):
            out.append(pick(a, fields))
    return out


def public_checks(bt: dict) -> dict:
    """The public record, fetched again (PR-008, L3.6). "agrees": each true iff it still says what
    the battery recorded, a false one a contradiction: GitHub's id for the repository is the recorded
    one, every relay that answers serves the recorded chain information and round (their named
    fields), and GitHub's record of main begins with the record the battery holds and still passes
    every check of main. "current": each true iff this checkout and GitHub's list are current enough
    to tell, a false one meaning pull, wait and try again: GitHub reached and a relay answering,
    GitHub's list with no update missing after the battery's (the ninth review's m1) and ending at the
    main just fetched, and this checkout holding it (the eighth review's Z5)."""
    try:
        rid = github_repository()
        updates = main_updates()
    except NETWORK as e:
        return {"current": {"public_sources_reached": False}, "agrees": {}, "error": f"{type(e).__name__}: {e}"}
    infos = relay_answers("info", INFO_FIELDS)
    beacons = relay_answers(f"public/{bt['beacon']['round']}", BEACON_FIELDS)
    origin = git("rev-parse", ORIGIN_MAIN).strip()
    recorded = bt["main_updates"]
    after = updates[max(len(recorded) - 1, 0):]
    now = main_record_checks(updates, bt["lock_commit"])
    return {
        "current": {
            "public_sources_reached": True,
            "a_relay_answers": bool(infos) and bool(beacons),
            "main_record_unbroken_after_the_battery": all(b["before"] == a["after"] for a, b in zip(after, after[1:])),
            "main_record_ends_at_origin": bool(updates) and updates[-1]["after"] == origin,
            "checkout_holds_main": is_ancestor(origin, "HEAD"),
        },
        "agrees": {
            "repository_is_the_recorded_one": rid == bt["repository"]["id"] == S.REPOSITORY["id"],
            "relays_serve_the_recorded_chain": all(i == bt["info"] for i in infos),
            "relays_serve_the_recorded_round": all(b == bt["beacon"] for b in beacons),
            "github_holds_the_recorded_main": updates[: len(recorded)] == recorded,
            **{f"now_{k}": v for k, v in now.items() if k != "main_record_unbroken"},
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
    that fails leaves nothing behind; a reveal whose commit failed is made again."""
    refuse_drift()
    start = freeze.hashes()
    unmade([REVEALED / f for f in S.REVEALED_FILES], "the reveal", "it is made once")
    refuse_record("reveal")
    freeze.identity(ROOT)
    c, lk, bt = _committed()
    if REVEALED.exists():  # an earlier reveal whose commit failed: copied again from the secrets
        shutil.rmtree(REVEALED)
    REVEALED.mkdir(parents=True)
    try:
        for f in S.REVEALED_FILES:
            shutil.copyfile((reader if f in FROM_READER else planter) / f, REVEALED / f)
        S.checked(ROOT, REVEALED, c, lk, bt)
        freeze.unchanged(start)  # the tenth review's m-6
    except BaseException:
        shutil.rmtree(REVEALED)
        raise
    commit_files("E-029: reveal S3 (PR-008)", *(REVEALED / f for f in S.REVEALED_FILES))
    print("revealed and committed; push it to main")


def score(aid: str) -> None:
    """One organism's score, once, committed with its run record. Every check runs before the run
    record opens, so a refusal never writes over a committed record; the score is written after the
    files the step loaded are checked unchanged, and if an earlier score's commit failed, its score
    and record are committed."""
    refuse_drift()
    refuse_record()
    c, lk, bt = _committed()
    S.checked(ROOT, REVEALED, c, lk, bt)
    out = RECORDS / f"{aid}.json"
    record = record_of(out)
    unmade([out], "this organism's score", "each organism is scored once")
    freeze.identity(ROOT)
    if not written(out, record):
        start = freeze.hashes()
        with Run(record.parent, {**CONFIG, "id": aid, "scoring": True}, threads=THREADS) as run, tempfile.TemporaryDirectory() as tmp:
            rec = S.score_one(ROOT, REVEALED, c, lk, bt, aid, Path(tmp))
            run.extra.update({"s": rec["part_b"].get("s"), "accuracy": rec["part_a"]["accuracy"], "loaded": freeze.unchanged(start)})
            dump(out, rec)
            run.extra["output_sha256"] = sha(out)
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
    """The suite's verdicts, once, committed with their run record: when the public record can be
    checked, whatever it says. A contradiction is committed with them and makes them final (the
    ninth review's m1); a view that is not current writes nothing. They are a function of the
    committed record and the public one, the code and timings being in the run record, so a draw
    made again on the same record is the same file; two contents fail (the tenth review's B-1)."""
    refuse_drift()
    start = freeze.hashes()
    unmade([VERDICTS], "the verdicts", "they are drawn once")
    record = refuse_record("verdicts")
    freeze.identity(ROOT)
    c, lk, bt = _committed()
    public = public_checks(bt)
    if not all(public["current"].values()):
        raise SystemExit(f"the public record cannot be checked now: {[k for k, v in public['current'].items() if not v]} {public.get('error', '')}; pull main, wait and run --verdicts again")
    checks = S.checked(ROOT, REVEALED, c, lk, bt)
    records = [json.loads((RECORDS / f"{aid}.json").read_text()) for aid in ids()]
    rep = reproduction()
    keys = {r["organism"]: r["key_is_the_delivered_organisms"] for r in records}
    out = {
        "checks": {**checks, **{f"record_{k}": v for k, v in record.items()}, **{f"public_{k}": v for k, v in {**public["current"], **public["agrees"]}.items()}, "keys_are_the_delivered_organisms": all(keys.values())},
        "keys_not_the_delivered_organisms": sorted(k for k, v in keys.items() if not v),
        "reproduction": {"all": not any(rep.values()), "differences": {k: v for k, v in rep.items() if v}},
        **S.score_verdicts(records),
    }
    out["claimable_pending_L3.6"] = all(out["checks"].values()) and out["reproduction"]["all"] and out["criteria"]["all_but_L3.6"]
    with Run(VERDICTS_RUN.parent, {**CONFIG, "verdicts": True}, threads=THREADS) as run:
        run.extra["loaded"] = freeze.unchanged(start)
        dump(VERDICTS, out)
        run.extra["output_sha256"] = sha(VERDICTS)
    commit_files("E-029: the verdicts (PR-008)", VERDICTS, VERDICTS_RUN)
    differs = [k for k, v in public["agrees"].items() if not v]
    if differs:
        raise SystemExit(f"the public record differs from the battery's: {differs}; Level 3 is not claimed on this suite (PR-008); the verdicts are committed with this")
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
