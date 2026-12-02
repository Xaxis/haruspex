"""E-029: read Level 3's suite S3 and score it (PR-008).

    .venv/bin/python experiments/E-029-s3-read/run.py --verify             bundle hashes, frozen code
    heavy .venv/bin/python experiments/E-029-s3-read/run.py --read 1a2b3c4d    the reader: one organism
    .venv/bin/python experiments/E-029-s3-read/run.py --lock               the reader: readings locked once
    .venv/bin/python experiments/E-029-s3-read/run.py --battery            after the lock is pushed: the battery seed
    heavy .venv/bin/python experiments/E-029-s3-read/run.py --rerun 1a2b3c4d   the orchestrator: the reading again
    heavy .venv/bin/python experiments/E-029-s3-read/run.py --score 1a2b3c4d   after the reveal: one organism
    .venv/bin/python experiments/E-029-s3-read/run.py --verdicts           the suite's verdicts

The reader session runs --verify, --read and --lock in its own clean clone at the commitment
commit: Level 3's frozen reading procedure (`harness/read3.py`) on every bundle organism, in R-ID,
then a lock over the canonical readings, BB-ID v2 and claims. After the lock is pushed, --battery
draws the battery seed from the first drand round after GitHub's record of that push. The
orchestrator reruns the reading on every organism (--rerun), without the locked readings, which stay
the reader's until the reveal. After the reveal, --score and --verdicts run
`harness/level3_score.py` on the committed files and the delivered weights. They refuse to run if
anything scoring reads differs from what was committed, and the verdicts report whether every rerun
reproduced the locked reading and claim (`read3.differences`), without which Level 3 is not claimed.

Every step but --battery refuses to run if the frozen code has changed since the freeze (`drift`):
`haruspex/` beyond what Level 2's check allows, any change or untracked file under `harness/` since
`V1`, any change to the planter since `V1`, or any change to this file but its `V1` line.
"""

import argparse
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
LOCK = HERE / "lock.json"
BATTERY = HERE / "battery.json"
THREADS = 4
DRAND_CHAIN = "8990e7a9aaed2ffed73dbd7092123d6f289930540d7651336225dc172e51b2ce"  # drand's default chain, as PR-003 and PR-007
V1 = None  # the commit that freezes Level 3's code; set by the next commit, which registers PR-008
CONFIG = {"prereg": "PR-008", "reader": read3.READER, "seed": read3.SEED, "n_starts": read3.N_STARTS, "claim": {"layer": read3.LAYER, "k": read3.K, "n_states": read3.N_STATES}}


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def ids() -> list[str]:
    return sorted(p.name for p in BUNDLE.iterdir() if p.is_dir() and p.name != "code")


def drift() -> list[str]:
    """Everything that differs from the frozen code; empty when nothing does."""
    if V1 is None:
        return ["V1 is not set: Level 3 is not frozen"]
    out = list(E013.reader_drift())
    out += git("diff", "--name-only", V1, "--", "harness/", "experiments/E-028-s3-plant/").split()
    out += [f"untracked: {f}" for f in git("ls-files", "--others", "--exclude-standard", "--", "harness/").split()]
    me = str(Path(__file__).resolve().relative_to(ROOT))
    changed = [ln for ln in git("diff", "-U0", V1, "--", me).splitlines() if ln[:1] in "+-" and not ln.startswith(("+++", "---"))]
    if any(not ln[1:].startswith("V1 = ") for ln in changed):
        out.append(me)
    return out


def refuse_drift() -> None:
    d = drift()
    if d:
        raise SystemExit(f"the frozen code has changed: {d}")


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
    if not LOCK.exists():
        raise SystemExit("rerun after the lock")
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
    dump(LOCK, {"prereg": "PR-008", "readings_commitment": h, "rule": "SHA-256(salt_r bytes || UTF-8 canonical JSON of {id: read3.lock_entry})", "n": len(ids()), "reader_code": code_version()})
    print("locked", h[:16])


def lock_commit() -> str:
    """The commit that added lock.json."""
    rel = str(LOCK.relative_to(ROOT))
    commits = git("log", "--diff-filter=A", "--format=%H", "--", rel).split()
    if not commits:
        raise SystemExit("lock.json is not committed")
    return commits[-1]


def battery() -> None:
    if BATTERY.exists():
        raise SystemExit("battery.json exists: the battery seed is drawn once")
    lk = json.loads(LOCK.read_text())
    commit = lock_commit()
    push = E010.push_event(commit)
    if push is None:
        raise SystemExit("GitHub lists no push carrying the lock commit yet")
    infos = [E010.fetch(f"{r}/{DRAND_CHAIN}/info") for r in E010.RELAYS]
    info = infos[0]
    rnd = S.first_round_after(push["push_time_unix"], info)
    if info["genesis_time"] + (rnd - 1) * info["period"] > time.time():
        raise SystemExit(f"round {rnd} has not happened yet")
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
            "round_matches": beacon["round"] == rnd,
        },
        "seed_hex": hashlib.sha256(f"{lk['readings_commitment']}\n{beacon['randomness']}".encode()).hexdigest(),
        "rule": "SHA-256(readings commitment hex, newline, the randomness hex of the first drand round after the lock push)",
        "drawn_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    checks = S.check_battery(out, lk)
    if not all(checks.values()):
        raise SystemExit(f"battery checks failed: {checks}")
    dump(BATTERY, out)
    print("battery seed drawn from round", rnd)


def _committed() -> tuple[dict, dict, dict]:
    return json.loads(COMMITMENT.read_text()), json.loads(LOCK.read_text()), json.loads(BATTERY.read_text())


def score(aid: str) -> None:
    refuse_drift()
    c, lk, bt = _committed()
    with Run(HERE / "runs" / f"score-{aid}", {**CONFIG, "id": aid, "scoring": True}, threads=THREADS) as run, tempfile.TemporaryDirectory() as tmp:
        rec = S.score_one(ROOT, REVEALED, c, lk, bt, aid, Path(tmp))
        dump(HERE / "raw" / "records" / f"{aid}.json", rec)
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
    c, lk, bt = _committed()
    checks = S.checked(ROOT, REVEALED, c, lk, bt)
    records = [json.loads((HERE / "raw" / "records" / f"{aid}.json").read_text()) for aid in ids()]
    rep = reproduction()
    out = {"checks": checks, "reproduction": {"all": not any(rep.values()), "differences": {k: v for k, v in rep.items() if v}}, **S.score_verdicts(records), "code": code_version()}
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
