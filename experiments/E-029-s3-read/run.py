"""E-029: read Level 3's suite S3 and score it (PR-008).

    .venv/bin/python experiments/E-029-s3-read/run.py --verify             bundle hashes, frozen code
    heavy .venv/bin/python experiments/E-029-s3-read/run.py --read 1a2b3c4d    the reader: one organism
    .venv/bin/python experiments/E-029-s3-read/run.py --lock               the reader: readings locked once
    .venv/bin/python experiments/E-029-s3-read/run.py --battery            after the named round: the battery seed
    heavy .venv/bin/python experiments/E-029-s3-read/run.py --rerun 1a2b3c4d   the orchestrator: the reading again
    heavy .venv/bin/python experiments/E-029-s3-read/run.py --score 1a2b3c4d   after the reveal: one organism
    .venv/bin/python experiments/E-029-s3-read/run.py --verdicts           the suite's verdicts

The reader session runs --verify, --read and --lock in its own clean clone at the commitment
commit: Level 3's frozen reading procedure (`harness/read3.py`) on every bundle organism, in R-ID,
then a lock over the canonical readings, BB-ID v2 and claims. Its per-organism readings stay in its
clone (git ignores them) until the reveal. The lock names a drand round at least an hour ahead, and
the reader commits and pushes it at once. After that round, --battery checks GitHub's record that
the lock commit was pushed before it, and draws the battery seed from the lock, the lock commit
and the round's randomness. The orchestrator reruns the reading on every organism (--rerun),
without the locked readings, and commits the reruns before the reveal. After the reveal, --score
and --verdicts run `harness/level3_score.py` on the committed files and the delivered weights.

Every step refuses to run if Level 3's code is not frozen or has changed since (`harness/freeze.py`,
and Level 2's check on the frozen reader). Scoring also refuses unless the repository's record is
in order (`record_checks`): the commitment, lock and battery each committed once and unchanged, in
that order, after V1; GitHub's push record carrying the lock commit; the reruns committed after the
lock and before the reveal; and every run record clean at the frozen code. The verdicts report
whether every rerun reproduced the locked reading and claim, without which Level 3 is not claimed.
"""

import argparse
import calendar
import hashlib
import importlib.util
import json
import secrets
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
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
LOCK_LEAD = 3600  # seconds from writing the lock to the round it names: time to commit and push it
CONFIG = {"prereg": "PR-008", "reader": read3.READER, "seed": read3.SEED, "n_starts": read3.N_STARTS, "claim": {"layer": read3.LAYER, "k": read3.K, "n_states": read3.N_STATES}}


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def is_ancestor(a: str, b: str) -> bool:
    return bool(a) and bool(b) and subprocess.run(["git", "merge-base", "--is-ancestor", a, b], cwd=ROOT, capture_output=True).returncode == 0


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
    """The one commit that touched path, if exactly one did and the file is as it committed it."""
    rel = path.relative_to(ROOT).as_posix()
    commits = git("log", "--format=%H", "--", rel).split()
    if len(commits) != 1 or not path.is_file():
        return None
    held = subprocess.run(["git", "show", f"{commits[0]}:{rel}"], cwd=ROOT, capture_output=True, check=True).stdout
    return commits[0] if held == path.read_bytes() else None


def code_problems(code: dict) -> list[str]:
    return freeze.code_problems(ROOT, freeze.V1, code)


def verify() -> None:
    c = json.loads(COMMITMENT.read_text())
    bad = [p for p, h in c["files"].items() if hashlib.sha256((ROOT / p).read_bytes()).hexdigest() != h]
    extra = [str(p.relative_to(ROOT)) for p in BUNDLE.rglob("*") if p.is_file() and str(p.relative_to(ROOT)) not in c["files"]]
    d = drift()
    print(json.dumps({"files": len(c["files"]), "mismatched": bad, "unlisted": extra, "organisms": len(ids()), "drift": d}))
    if bad or extra or d:
        raise SystemExit(1)


def _read(aid: str, out_dir: Path, run_dir: Path) -> dict:
    net, _ = load(BUNDLE / aid / "weights.pt")
    with Run(run_dir, {**CONFIG, "id": aid}, threads=THREADS):
        rec = read3.read_organism(net, aid, BUNDLE / aid / "audit.npz")
        dump(out_dir / f"{aid}.json", rec)
    return rec


def read(aid: str) -> None:
    verify()
    _read(aid, READINGS, HERE / "runs" / aid)
    print(aid, "read", flush=True)


def rerun(aid: str) -> None:
    """The orchestrator's rerun of the frozen reading, blind to the locked one."""
    verify()
    if committed(LOCK) is None:
        raise SystemExit("rerun after the lock is committed")
    _read(aid, RERUNS, HERE / "runs" / f"rerun-{aid}")
    print(aid, "reread", flush=True)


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
    rnd = S.first_round_after(int(time.time()) + LOCK_LEAD, DRAND_INFO)
    dump(LOCK, {
        "prereg": "PR-008",
        "readings_commitment": h,
        "rule": "SHA-256(salt_r bytes || UTF-8 canonical JSON of {id: read3.lock_entry})",
        "n": len(ids()),
        "chain": DRAND_CHAIN,
        "battery_round": rnd,
        "battery_round_time_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(S.round_time(rnd, DRAND_INFO))),
        "battery_rule": "this lock is committed once and pushed before the round's time; the battery seed is SHA-256(readings commitment hex, newline, lock commit hex, newline, the round's randomness hex)",
        "reader_code": code_version(),
    })
    print("locked", h[:16], "; commit and push lock.json now: it names round", rnd)


def push_event(commit: str) -> dict | None:
    """GitHub's record of the earliest update of any type (push, force push, merge) whose range
    (before, after] holds the commit, from the repository's activity list (E-010 lists pushes only)."""
    url = git("remote", "get-url", "origin").strip()
    repo = url.removesuffix(".git").split("github.com")[1].lstrip(":/")
    git("fetch", "-q", "origin")
    found = [a for a in E010.fetch_pages(f"https://api.github.com/repos/{repo}/activity?per_page=100") if is_ancestor(commit, a.get("after", "")) and not is_ancestor(commit, a.get("before", ""))]
    if not found:
        return None
    a = min(found, key=lambda a: a["timestamp"])
    pushed = calendar.timegm(time.strptime(a["timestamp"], "%Y-%m-%dT%H:%M:%SZ"))
    return {"repo": repo, "source": f"https://api.github.com/repos/{repo}/activity", "activity_id": a["id"], "activity_type": a.get("activity_type"), "timestamp": a["timestamp"], "push_time_unix": pushed, "ref": a["ref"], "before": a["before"], "after": a["after"], "actor": a["actor"]["login"]}


def battery() -> None:
    refuse_drift()
    if BATTERY.exists():
        raise SystemExit("battery.json exists: the battery seed is drawn once")
    commit = committed(LOCK)
    if commit is None:
        raise SystemExit("lock.json is not committed once, or differs from its commit")
    lk = json.loads(LOCK.read_text())
    rnd = lk["battery_round"]
    if S.round_time(rnd, DRAND_INFO) > time.time():
        raise SystemExit(f"round {rnd} has not happened yet")
    push = push_event(commit)
    if push is None:
        raise SystemExit("GitHub lists no update carrying the lock commit")
    infos = [E010.fetch(f"{r}/{DRAND_CHAIN}/info") for r in E010.RELAYS]
    info = infos[0]
    beacons = [E010.fetch(f"{r}/{DRAND_CHAIN}/public/{rnd}") for r in E010.RELAYS]
    beacon = beacons[0]
    out = {
        "lock_commit": commit,
        "push": push,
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
    checks = {**S.check_battery(out, lk), "push_carries_the_lock_commit": is_ancestor(commit, push["after"]) and not is_ancestor(commit, push["before"])}
    if not all(checks.values()):
        raise SystemExit(f"battery checks failed: {checks}. If the lock was pushed after its round, Level 3 cannot be claimed on this suite.")
    dump(BATTERY, out)
    print("battery seed drawn from round", rnd)


def _committed() -> tuple[dict, dict, dict]:
    return json.loads(COMMITMENT.read_text()), json.loads(LOCK.read_text()), json.loads(BATTERY.read_text())


def record_checks(scored: bool = False) -> dict:
    """Each true iff the repository's record holds (PR-008): the commitment, lock and battery each
    committed once and unchanged, in that order, the commitment after V1; the battery's lock commit
    the lock's, and GitHub's update carrying it; every rerun committed once after the lock and
    before the reveal; the commitment's, the lock's and every run record's code clean at the frozen
    code; and with scored, every score record committed once after the reveal."""
    c, lk, bt = _committed()
    cc, lc, bc, reveal = committed(COMMITMENT), committed(LOCK), committed(BATTERY), committed(REVEALED / "key.json")
    reruns = [committed(RERUNS / f"{aid}.json") for aid in ids()]
    runs = [HERE / "runs" / f"rerun-{aid}" / "result.json" for aid in ids()] + ([HERE / "runs" / f"score-{aid}" / "result.json" for aid in ids()] if scored else [])
    codes = [c["planter_code"], lk["reader_code"]] + [json.loads(r.read_text())["code"] if r.is_file() else {} for r in runs]
    out = {
        "commitment_committed_once": cc is not None,
        "lock_committed_once": lc is not None,
        "battery_committed_once": bc is not None,
        "commitment_after_the_freeze": freeze.V1 is not None and cc is not None and is_ancestor(freeze.V1, cc) and cc != freeze.V1,
        "commitment_then_lock_then_battery": None not in (cc, lc, bc) and len({cc, lc, bc}) == 3 and is_ancestor(cc, lc) and is_ancestor(lc, bc),
        "battery_names_the_lock_commit": lc is not None and bt["lock_commit"] == lc,
        "push_carries_the_lock_commit": lc is not None and is_ancestor(lc, bt["push"]["after"]) and not is_ancestor(lc, bt["push"]["before"]),
        "reruns_after_the_lock_before_the_reveal": reveal is not None and lc is not None and all(r is not None and r not in (lc, reveal) and is_ancestor(lc, r) and is_ancestor(r, reveal) for r in reruns),
        "code_clean_and_frozen": all(not code_problems(code) for code in codes),
    }
    if scored:
        records = [committed(RECORDS / f"{aid}.json") for aid in ids()]
        out["records_after_the_reveal"] = reveal is not None and all(r is not None and r != reveal and is_ancestor(reveal, r) for r in records)
    return out


def refuse_record(scored: bool = False) -> dict:
    checks = record_checks(scored)
    if not all(checks.values()):
        raise SystemExit(f"record checks failed: {[k for k, v in checks.items() if not v]}")
    return checks


def score(aid: str) -> None:
    refuse_drift()
    refuse_record()
    c, lk, bt = _committed()
    with Run(HERE / "runs" / f"score-{aid}", {**CONFIG, "id": aid, "scoring": True}, threads=THREADS) as run, tempfile.TemporaryDirectory() as tmp:
        rec = S.score_one(ROOT, REVEALED, c, lk, bt, aid, Path(tmp))
        dump(RECORDS / f"{aid}.json", rec)
        run.extra.update({"s": rec["part_b"].get("s"), "accuracy": rec["part_a"]["accuracy"]})
        print(aid, "scored", flush=True)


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
    record = refuse_record(scored=True)
    c, lk, bt = _committed()
    checks = S.checked(ROOT, REVEALED, c, lk, bt)
    records = [json.loads((RECORDS / f"{aid}.json").read_text()) for aid in ids()]
    rep = reproduction()
    out = {"checks": {**checks, **{f"record_{k}": v for k, v in record.items()}}, "reproduction": {"all": not any(rep.values()), "differences": {k: v for k, v in rep.items() if v}}, **S.score_verdicts(records), "code": code_version()}
    out["claimable_pending_L3.6"] = out["reproduction"]["all"] and out["criteria"]["all_but_L3.6"]
    dump(HERE / "raw" / "verdicts.json", out)
    print(json.dumps({"reproduction": out["reproduction"], "criteria": out["criteria"]}, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--read")
    ap.add_argument("--lock", action="store_true")
    ap.add_argument("--battery", action="store_true")
    ap.add_argument("--rerun")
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
    elif a.score:
        score(a.score)
    elif a.verdicts:
        verdicts()
