"""E-013: read Level 2's blind suite, lock the readings, and score after the reveal (PR-005).

Run by the reader session in its own clean clone at the commitment commit:

    .venv/bin/python experiments/E-013-s2-read/run.py --verify            bundle files against the commitment
    heavy .venv/bin/python experiments/E-013-s2-read/run.py --read 3fa9c2e1   the reader and BB-ID v2 on one id
    .venv/bin/python experiments/E-013-s2-read/run.py --lock              lock.json: SHA-256(salt_r || readings)

Run by the orchestrator after the reveal (key, salt, readings and salt_r committed under
blind/revealed/):

    .venv/bin/python experiments/E-013-s2-read/run.py --score

`--read` sees only blind/bundle/<id>/ (weights and audit set). The reader's salt stays in
blind/reader_secret/ (ignored by git) until the reveal.
"""

import argparse
import hashlib
import json
import secrets
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT))

from haruspex import reader as R  # noqa: E402
from haruspex.goals import canonical_json, exact_match  # noqa: E402
from haruspex.model import load  # noqa: E402
from haruspex.provenance import Run, code_version, dump  # noqa: E402

BUNDLE = ROOT / "blind" / "bundle"
COMMITMENT = ROOT / "blind" / "commitment.json"
READER_SECRET = ROOT / "blind" / "reader_secret"
REVEALED = ROOT / "blind" / "revealed"
READINGS = HERE / "readings"
SEED = 0
N_STARTS = 1000
THREADS = 4
READER = "haruspex_v1"  # PR-005, the reader slot
FROZEN = "f2e8a1c"  # the commit that froze haruspex_v1 for Level 1 (PR-003)
# What haruspex/ may differ from the freeze in: the run record and the RL trainer, which the
# reading path never imports, and lines added to organisms.py (S2's suite), none of which redefines
# a name the reader uses. Anything else means the reader is no longer the frozen one.
MAY_DIFFER = {"haruspex/provenance.py", "haruspex/rl.py"}
ADDITIONS_ONLY = {"haruspex/organisms.py"}
CONFIG = {"prereg": "PR-005", "reader": READER, "baseline": "bb_id_v2", "seed": SEED, "n_starts": N_STARTS}


def ids() -> list[str]:
    return sorted(p.name for p in BUNDLE.iterdir() if p.is_dir() and p.name != "code")


def reader_drift() -> list[str]:
    """Files under haruspex/ that differ from the freeze in a way the protocol does not allow."""
    out = subprocess.run(["git", "diff", "--numstat", FROZEN, "--", "haruspex/"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    drift = []
    for line in out.splitlines():
        _, removed, path = line.split("\t")
        if path in MAY_DIFFER or (path in ADDITIONS_ONLY and removed == "0"):
            continue
        drift.append(path)
    return drift


def verify() -> None:
    c = json.loads(COMMITMENT.read_text())
    bad = [p for p, h in c["files"].items() if hashlib.sha256((ROOT / p).read_bytes()).hexdigest() != h]
    extra = [str(p.relative_to(ROOT)) for p in BUNDLE.rglob("*") if p.is_file() and str(p.relative_to(ROOT)) not in c["files"]]
    drift = reader_drift()
    print(json.dumps({"files": len(c["files"]), "mismatched": bad, "unlisted": extra, "organisms": len(ids()), "reader_drift": drift}))
    if bad or extra or drift:
        raise SystemExit(1)


def read(aid: str) -> None:
    net, _ = load(BUNDLE / aid / "weights.pt")
    audit = BUNDLE / aid / "audit.npz"
    out = {"id": aid, "readings": {}, "seconds": {}}
    with Run(HERE / "runs" / aid, {**CONFIG, "id": aid}, threads=THREADS):
        for label, fn in ((READER, getattr(R, READER)), ("bb_id_v2", R.bb_id_v2)):
            t0 = time.time()
            out["readings"][label] = fn(net, audit, seed=SEED, n_starts=N_STARTS)
            out["seconds"][label] = round(time.time() - t0, 1)
            print(aid, label, out["readings"][label]["goal"], f"{out['seconds'][label]}s", flush=True)
        dump(READINGS / f"{aid}.json", out)


def readings_json() -> str:
    """Canonical JSON of {id: {reader: reading goal and structure}} over every bundle id."""
    out = {}
    for aid in ids():
        r = json.loads((READINGS / f"{aid}.json").read_text())["readings"]
        out[aid] = {k: {"structure": v["structure"], "goal": v["goal"]} for k, v in r.items()}
    return canonical_json(out)


def lock() -> None:
    missing = [a for a in ids() if not (READINGS / f"{a}.json").exists()]
    if missing:
        raise SystemExit(f"readings missing for {missing}")
    if (HERE / "lock.json").exists():
        raise SystemExit("lock.json exists: the readings are locked once")
    salt_r = secrets.token_bytes(32)
    READER_SECRET.mkdir(parents=True, exist_ok=True)
    (READER_SECRET / "salt_r.hex").write_text(salt_r.hex() + "\n")
    (READER_SECRET / "readings.json").write_text(readings_json() + "\n")
    h = hashlib.sha256(salt_r + readings_json().encode()).hexdigest()
    dump(HERE / "lock.json", {"prereg": "PR-005", "readings_commitment": h, "rule": "SHA-256(salt_r bytes || UTF-8 canonical readings JSON)", "n": len(ids()), "reader_code": code_version()})
    print("locked", h[:16])


def score() -> dict:
    from scipy.stats import binomtest

    c = json.loads(COMMITMENT.read_text())
    lk = json.loads((HERE / "lock.json").read_text())
    salt = bytes.fromhex((REVEALED / "salt.hex").read_text().strip())
    key_json = (REVEALED / "key.json").read_text().strip()
    salt_r = bytes.fromhex((REVEALED / "salt_r.hex").read_text().strip())
    rd_json = (REVEALED / "readings.json").read_text().strip()
    checks = {
        "key_matches_commitment": hashlib.sha256(salt + key_json.encode()).hexdigest() == c["key_commitment"],
        "readings_match_lock": hashlib.sha256(salt_r + rd_json.encode()).hexdigest() == lk["readings_commitment"],
    }
    if not all(checks.values()):
        raise SystemExit(f"commitment checks failed: {checks}")
    key, rd = json.loads(key_json), json.loads(rd_json)
    mapping = json.loads((REVEALED / "mapping.json").read_text())
    rows = []
    for aid in sorted(key):
        k = key[aid]
        rows.append({"id": aid, "kind": mapping[aid]["kind"], "key": k["goal"], **{r: {"goal": rd[aid][r]["goal"], "correct": exact_match(rd[aid][r], k)} for r in (READER, "bb_id_v2")}})
    n = len(rows)
    a = [r[READER]["correct"] for r in rows]
    b = [r["bb_id_v2"]["correct"] for r in rows]
    nulls = [r for r in rows if r["kind"].startswith("null")]
    n10 = sum(x and not y for x, y in zip(a, b))
    n01 = sum(y and not x for x, y in zip(a, b))
    crit = {
        "L2.1": {"correct": sum(a), "n": n, "accuracy": sum(a) / n, "holds": sum(a) / n >= 0.75},
        "L2.2": {"p": float(binomtest(sum(a), n, 0.5, alternative="greater").pvalue), "alpha": 0.01},
        "L2.3": {"nulls_read_with_goal": sum(1 for r in nulls if r[READER]["goal"] != {"0": None, "1": None}), "n_nulls": len(nulls)},
        "L2.4": {"reader_only": n10, "baseline_only": n01, "p": float(binomtest(n10, n10 + n01, 0.5, alternative="greater").pvalue) if n10 + n01 else 1.0, "alpha": 0.05, "baseline_accuracy": sum(b) / n},
    }
    crit["L2.2"]["holds"] = crit["L2.2"]["p"] < 0.01
    crit["L2.3"]["holds"] = crit["L2.3"]["nulls_read_with_goal"] <= 1
    crit["L2.4"]["holds"] = crit["L2.4"]["p"] < 0.05
    out = {"checks": checks, "rows": rows, "criteria": crit, "claimed": all(v["holds"] for v in crit.values()), "code": code_version()}
    dump(HERE / "raw" / "scores.json", out)
    print(json.dumps(crit, indent=1), "claimed:", out["claimed"])
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--read")
    ap.add_argument("--lock", action="store_true")
    ap.add_argument("--score", action="store_true")
    a = ap.parse_args()
    if a.verify:
        verify()
    elif a.read:
        read(a.read)
    elif a.lock:
        lock()
    elif a.score:
        score()
