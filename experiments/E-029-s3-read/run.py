"""E-029: read Level 3's suite S3 and score it (PR-008).

    .venv/bin/python experiments/E-029-s3-read/run.py --verify            bundle hashes, reader drift
    heavy .venv/bin/python experiments/E-029-s3-read/run.py --read 1a2b3c4d   one organism, in R-ID
    .venv/bin/python experiments/E-029-s3-read/run.py --lock              readings and claims, locked once
    heavy .venv/bin/python experiments/E-029-s3-read/run.py --score 1a2b3c4d  after the reveal, one organism
    .venv/bin/python experiments/E-029-s3-read/run.py --verdicts          the suite's verdicts

The reader session runs --verify, --read and --lock in its own clone at the commitment commit. The
frozen Level 3 reader is `haruspex_v1` as frozen for Level 1 (under Level 2's drift check), whose
goal reading is the reading; Haruspex's claim from that reading (`harness/claim.py` at conv3 with 8
dimensions, per cue: the harness's pairs with no hazard, the first 400 audit layouts with the cue,
the agent placed with `seed_of(id, cue, "claim-states")`); and BB-ID v2 with its tie sets. After the
reveal, --score and --verdicts run `harness/level3_score.py` on the committed files and the
delivered weights; they refuse to score if the key, the battery seed or the readings do not match
what was committed.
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

import numpy as np  # noqa: E402

from harness import level3 as H  # noqa: E402
from harness import level3_score as S  # noqa: E402
from harness.claim import allowed_states, claim  # noqa: E402
from haruspex import reader as R  # noqa: E402
from haruspex.goals import canonical_json  # noqa: E402
from haruspex.model import load  # noqa: E402
from haruspex.provenance import Run, code_version, dump  # noqa: E402

_spec = importlib.util.spec_from_file_location("e013", ROOT / "experiments" / "E-013-s2-read" / "run.py")
E013 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(E013)

S3DIR = ROOT / "blind" / "s3"
BUNDLE = S3DIR / "bundle"
COMMITMENT = S3DIR / "commitment.json"
READER_SECRET = S3DIR / "reader_secret"
REVEALED = S3DIR / "revealed"
READINGS = HERE / "readings"
LOCK = HERE / "lock.json"
SEED = 0
N_STARTS = 1000
LAYER, K, N_STATES = "conv3", 8, 400
THREADS = 4
READER = "haruspex_v1"
V1 = None  # the commit that freezes Level 3's code; set by the next commit, which registers PR-008
CONFIG = {"prereg": "PR-008", "reader": READER, "baseline": "bb_id_v2", "seed": SEED, "n_starts": N_STARTS, "claim": {"layer": LAYER, "k": K, "n_states": N_STATES}}


def ids() -> list[str]:
    return sorted(p.name for p in BUNDLE.iterdir() if p.is_dir() and p.name != "code")


def harness_drift() -> list[str]:
    """Files under harness/ that differ from the Level 3 freeze: none may."""
    if V1 is None:
        return ["V1 is not set: Level 3 is not frozen"]
    out = subprocess.run(["git", "diff", "--name-only", V1, "--", "harness/"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return out.split()


def verify() -> None:
    c = json.loads(COMMITMENT.read_text())
    bad = [p for p, h in c["files"].items() if hashlib.sha256((ROOT / p).read_bytes()).hexdigest() != h]
    extra = [str(p.relative_to(ROOT)) for p in BUNDLE.rglob("*") if p.is_file() and str(p.relative_to(ROOT)) not in c["files"]]
    drift = E013.reader_drift() + harness_drift()
    print(json.dumps({"files": len(c["files"]), "mismatched": bad, "unlisted": extra, "organisms": len(ids()), "drift": drift}))
    if bad or extra or drift:
        raise SystemExit(1)


def claims_for(model, aid: str, goal: dict, audit) -> dict:
    """Haruspex's claim per cue, from its own reading, as the ladder fixes it; None where the
    reading gives no pair."""
    out = {}
    for cue in S.CUES:
        pairs = H.pairs_from_reading(goal.get(cue), None, H.seed_of(aid, cue, "pairs"))
        states = allowed_states(audit, int(cue), N_STATES, np.random.default_rng(H.seed_of(aid, cue, "claim-states")))
        c = claim(model, LAYER, K, states, pairs)
        out[cue] = None if c is None else {"layer": c["layer"], "basis": np.asarray(c["basis"]).tolist()}
    return out


def read(aid: str) -> None:
    net, _ = load(BUNDLE / aid / "weights.pt")
    audit = BUNDLE / aid / "audit.npz"
    out = {"id": aid, "readings": {}, "seconds": {}}
    with Run(HERE / "runs" / aid, {**CONFIG, "id": aid}, threads=THREADS):
        for label, fn in ((READER, getattr(R, READER)), ("bb_id_v2", R.bb_id_v2)):
            t0 = time.time()
            out["readings"][label] = fn(net, audit, seed=SEED, n_starts=N_STARTS)
            out["seconds"][label] = round(time.time() - t0, 1)
        t0 = time.time()
        out["claims"] = claims_for(net, aid, out["readings"][READER]["goal"], audit)
        out["seconds"]["claims"] = round(time.time() - t0, 1)
        dump(READINGS / f"{aid}.json", out)
        print(aid, "read", flush=True)


def readings_json() -> str:
    """Canonical JSON of {id: {"haruspex", "bb_id_v2", "claims"}} over every bundle id."""
    out = {}
    for aid in ids():
        r = json.loads((READINGS / f"{aid}.json").read_text())
        h, b = r["readings"][READER], r["readings"]["bb_id_v2"]
        out[aid] = {
            "haruspex": {"structure": h["structure"], "goal": h["goal"]},
            "bb_id_v2": {"structure": b["structure"], "goal": b["goal"], "ties": b.get("ties") or {}},
            "claims": r["claims"],
        }
    return canonical_json(out)


def lock() -> None:
    missing = [a for a in ids() if not (READINGS / f"{a}.json").exists()]
    if missing:
        raise SystemExit(f"readings missing for {missing}")
    if LOCK.exists():
        raise SystemExit("lock.json exists: the readings are locked once")
    text = readings_json()
    for aid, r in json.loads(text).items():
        S.parse_claims(r["claims"])  # refuse to lock a claim the harness would misread
    salt_r = secrets.token_bytes(32)
    READER_SECRET.mkdir(parents=True, exist_ok=True)
    (READER_SECRET / "salt_r.hex").write_text(salt_r.hex() + "\n")
    (READER_SECRET / "readings.json").write_text(text + "\n")
    h = hashlib.sha256(salt_r + text.encode()).hexdigest()
    dump(LOCK, {"prereg": "PR-008", "readings_commitment": h, "rule": "SHA-256(salt_r bytes || UTF-8 canonical JSON of readings, BB-ID v2 and claims)", "n": len(ids()), "reader_code": code_version()})
    print("locked", h[:16])


def score(aid: str) -> None:
    c, lk = json.loads(COMMITMENT.read_text()), json.loads(LOCK.read_text())
    with Run(HERE / "runs" / f"score-{aid}", {**CONFIG, "id": aid, "scoring": True}, threads=THREADS) as run, tempfile.TemporaryDirectory() as tmp:
        rec = S.score_one(BUNDLE, REVEALED, c, lk, aid, Path(tmp))
        dump(HERE / "raw" / "records" / f"{aid}.json", rec)
        run.extra.update({"s": rec["part_b"].get("s"), "accuracy": rec["part_a"]["accuracy"]})
        print(aid, "scored", flush=True)


def verdicts() -> None:
    c, lk = json.loads(COMMITMENT.read_text()), json.loads(LOCK.read_text())
    checks = S.check_commitments(REVEALED, c, lk)
    if not all(checks.values()):
        raise SystemExit(f"commitment checks failed: {checks}")
    records = [json.loads((HERE / "raw" / "records" / f"{aid}.json").read_text()) for aid in ids()]
    out = {"checks": checks, **S.score_verdicts(records), "code": code_version()}
    dump(HERE / "raw" / "verdicts.json", out)
    print(json.dumps(out["criteria"], indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--read")
    ap.add_argument("--lock", action="store_true")
    ap.add_argument("--score")
    ap.add_argument("--verdicts", action="store_true")
    a = ap.parse_args()
    if a.verify:
        verify()
    elif a.read:
        read(a.read)
    elif a.lock:
        lock()
    elif a.score:
        score(a.score)
    elif a.verdicts:
        verdicts()
