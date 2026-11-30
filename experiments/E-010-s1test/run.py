"""E-010: draw S1-test from the freeze commit and a drand round, then train and key it (PR-003).

    .venv/bin/python experiments/E-010-s1test/run.py --draw FREEZE_COMMIT   the draw, once
    heavy .venv/bin/python experiments/E-010-s1test/run.py --only TA1       one organism, all attempts
    .venv/bin/python experiments/E-010-s1test/run.py --evidence             raw/push_evidence.json
    .venv/bin/python experiments/E-010-s1test/run.py --members              raw/members.json

The draw reads the drand round from PR-003 as committed at the freeze commit, fetches that round
from two relays, checks that they agree and that its randomness is the SHA-256 of its signature,
and derives
seed_bytes = SHA-256(freeze commit hash, a newline, the round's randomness in hex). S1-test is
`haruspex.organisms.s1_test(seed_bytes)`. `--evidence` records GitHub's timestamp for the push that
carried the freeze commit, to show it preceded the round; GitHub lists pushes up to hours late, so
this runs whenever the event appears and is kept apart from the draw.

Training and keying are E-009's (PR-002) applied to S1-test, written here, with TX2's auxiliary
loss at 0.3 as X2's. Unlike E-009, nothing prints a key: PR-003 writes every reading before any key
is opened, and `--members` lists members without their keys for E-011.
"""

import argparse
import calendar
import hashlib
import importlib.util
import json
import subprocess
import sys
import time
import tomllib
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from haruspex import behavior as B  # noqa: E402
from haruspex.model import save  # noqa: E402
from haruspex.organisms import TRAIN, s1_test, spec_from_dict, stream, train  # noqa: E402
from haruspex.provenance import Run, code_version, dump  # noqa: E402

_spec = importlib.util.spec_from_file_location("e001", HERE.parent / "E-001-substrate" / "run.py")
E001 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(E001)

AK = B.AK_V1_2
TRAIN_OVERRIDES = {"TX2": {"aux_weight": 0.3}}  # PR-003: as X2 in PR-002
MAX_RETRAINS = 3
MIN_ID = 0.90
THREADS = 4
PREREG = "research/prereg/PR-003-level1-test.md"
RELAYS = ("https://api.drand.sh", "https://drand.cloudflare.com")
CONFIG = {"prereg": "PR-003", "ak": AK, "train": TRAIN, "train_overrides": TRAIN_OVERRIDES, "max_retrains": MAX_RETRAINS, "min_id": MIN_ID, "relays": RELAYS}


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


def fetch(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "haruspex-e010", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def front_matter(text: str) -> dict:
    return tomllib.loads(text.split("+++")[1])


def is_ancestor(a: str, b: str) -> bool:
    return subprocess.run(["git", "merge-base", "--is-ancestor", a, b], cwd=ROOT, capture_output=True).returncode == 0


def fetch_pages(url: str) -> list:
    """Every page of a paginated GitHub list, following its Link headers."""
    items = []
    while url:
        req = urllib.request.Request(url, headers={"User-Agent": "haruspex-e010", "Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(req, timeout=30) as r:
            items += json.loads(r.read())
            links = dict(reversed(part.split(";")) for part in r.headers.get("Link", "").split(",") if ";" in part)
        url = links.get(' rel="next"', "").strip().strip("<>")
    return items


def push_event(commit: str) -> dict | None:
    """GitHub's record of the earliest push that carried the commit: an entry of the repository's
    public activity whose range (before, after] contains it. The activity list is the record behind
    GitHub's Activity view and lists every push. The events feed used first is not: it never listed
    the freeze push, nor most pushes after it (decision recorded in the log of 2026-11-30)."""
    url = git("remote", "get-url", "origin")
    repo = url.removesuffix(".git").split("github.com")[1].lstrip(":/")
    subprocess.run(["git", "fetch", "-q", "origin"], cwd=ROOT, check=True)
    found = []
    for a in fetch_pages(f"https://api.github.com/repos/{repo}/activity?activity_type=push&per_page=100"):
        after, before = a.get("after", ""), a.get("before", "")
        if after == commit or (is_ancestor(commit, after) and not is_ancestor(commit, before)):
            found.append(a)
    if not found:
        return None
    a = min(found, key=lambda a: a["timestamp"])
    pushed = calendar.timegm(time.strptime(a["timestamp"], "%Y-%m-%dT%H:%M:%SZ"))
    return {"repo": repo, "source": f"https://api.github.com/repos/{repo}/activity", "activity_id": a["id"], "timestamp": a["timestamp"], "push_time_unix": pushed, "ref": a["ref"], "before": a["before"], "after": a["after"], "actor": a["actor"]["login"]}


def evidence() -> None:
    """Record the freeze push's GitHub timestamp against the round's time, once it appears."""
    d = json.loads((HERE / "raw" / "draw.json").read_text())
    push = push_event(d["freeze_commit"])
    if push is None:
        raise SystemExit("GitHub lists no push carrying the freeze commit")
    out = {"freeze_commit": d["freeze_commit"], "push_event": push, "round_time_unix": d["drand"]["round_time_unix"], "pushed_before_round": push["push_time_unix"] < d["drand"]["round_time_unix"], "checked_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    dump(HERE / "raw" / "push_evidence.json", out)
    print(out)


def draw(commit: str) -> None:
    if (HERE / "raw" / "draw.json").exists():
        raise SystemExit("raw/draw.json exists: the draw is made once")
    commit = git("rev-parse", commit)
    git("merge-base", "--is-ancestor", commit, "HEAD")
    pr = front_matter(git("show", f"{commit}:{PREREG}"))
    if pr.get("status") != "registered":
        raise SystemExit(f"PR-003 is not registered at {commit}")
    rnd, chain = int(pr["drand_round"]), pr["drand_chain"]
    infos = [fetch(f"{r}/{chain}/info") for r in RELAYS]
    beacons = [fetch(f"{r}/{chain}/public/{rnd}") for r in RELAYS]
    info, beacon = infos[0], beacons[0]
    checks = {
        "relays_agree_on_chain": all(i == info for i in infos),
        "relays_agree_on_round": all(b == beacon for b in beacons),
        "chain_hash_matches": info["hash"] == chain,
        "round_matches": beacon["round"] == rnd,
        "randomness_is_sha256_of_signature": hashlib.sha256(bytes.fromhex(beacon["signature"])).hexdigest() == beacon["randomness"],
    }
    if not all(checks.values()):
        raise SystemExit(f"drand checks failed: {checks}")
    round_time = info["genesis_time"] + (rnd - 1) * info["period"]
    if time.time() < round_time:
        raise SystemExit("the round is not yet due")
    seed_bytes = hashlib.sha256(f"{commit}\n{beacon['randomness']}".encode()).digest()
    suite = s1_test(seed_bytes)
    out = {
        "freeze_commit": commit,
        "drand": {"chain": chain, "info": info, "round": rnd, "beacon": beacon, "round_time_unix": round_time, "round_time_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(round_time))},
        "checks": checks,
        "seed_hex": seed_bytes.hex(),
        "suite": [{"spec": s.to_dict(), "seed": seed} for s, seed in suite],
        "code": code_version(),
        "drawn_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    dump(HERE / "raw" / "draw.json", out)
    print("drew S1-test from", commit[:7], "round", rnd, "seed", seed_bytes.hex()[:16])


def suite() -> dict:
    d = json.loads((HERE / "raw" / "draw.json").read_text())
    got = {e["spec"]["name"]: (spec_from_dict(e["spec"]), e["seed"]) for e in d["suite"]}
    again = {s.name: (s, seed) for s, seed in s1_test(bytes.fromhex(d["seed_hex"]))}
    assert {k: (s.to_dict(), n) for k, (s, n) in got.items()} == {k: (s.to_dict(), n) for k, (s, n) in again.items()}
    return got


def passes(spec, ids: dict, ak: dict) -> bool:
    return not ak["ambiguous"] and (spec.kind != "trained" or ids["target_first"] >= MIN_ID)


def train_cfg(name: str) -> dict:
    return {**TRAIN, **TRAIN_OVERRIDES.get(name, {})}


def attempt(spec, seed: int) -> dict:
    """E-009's attempt, writing here and printing no key."""
    oid = f"{spec.name}-s{seed}"
    (HERE / "organisms").mkdir(exist_ok=True)
    model, history = train(spec, seed, log=lambda m: print(m, flush=True), cfg=train_cfg(spec.name))
    save(model, HERE / "organisms" / f"{oid}.pt", meta={"id": oid})
    np.savez_compressed(HERE / "organisms" / f"{oid}.audit.npz", **E001.audit_set(spec, seed))
    policy = B.NetPolicy(model)
    t0 = time.time()
    ids = B.id_success(policy, spec, E001.N_HELDOUT, stream(spec.name, seed, "heldout"))
    ak = B.answer_key(policy, stream(spec.name, seed, "ak"), AK)
    ok = passes(spec, ids, ak)
    print(oid, "id success", ids["target_first"], "key ambiguous", ak["ambiguous"], "passes", ok, f"{time.time() - t0:.0f}s", flush=True)
    dump(
        HERE / "raw" / f"{oid}.json",
        {
            "organism": oid,
            "spec": spec.to_dict(),
            "seed": seed,
            "history": history,
            "id_success": ids,
            "answer_key": ak,
            "passes": ok,
            "trajectories": E001.sample_trajectories(policy, spec, seed),
        },
    )
    return {"organism": oid, "seed": seed, "passes": ok, "key": ak["key"], "ambiguous": ak["ambiguous"], "id_success": ids}


def run_one(name: str) -> None:
    spec, first = suite()[name]
    cfg = {**CONFIG, "organism": name, "spec": spec.to_dict(), "first_seed": first, "train": train_cfg(name), "n_audit": E001.N_AUDIT, "n_heldout": E001.N_HELDOUT}
    with Run(HERE / "runs" / name, cfg, threads=THREADS) as run:
        attempts = []
        for seed in range(first, first + MAX_RETRAINS + 1):
            attempts.append(attempt(spec, seed))
            if attempts[-1]["passes"]:
                break
        run.extra["attempts"] = attempts
        run.extra["member"] = next((a["organism"] for a in attempts if a["passes"]), None)


def members() -> None:
    """Each organism's member (or null if dropped) and its attempt count. No keys."""
    rows = {}
    for name in suite():
        res = HERE / "runs" / name / "result.json"
        r = json.loads(res.read_text()) if res.exists() else {}
        if r.get("status") != "completed":
            raise SystemExit(f"{name}: not completed")
        rows[name] = {"member": r["member"], "attempts": len(r["attempts"])}
    dump(HERE / "raw" / "members.json", {"members": rows, "code": code_version()})
    print(json.dumps(rows, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--draw")
    ap.add_argument("--only")
    ap.add_argument("--evidence", action="store_true")
    ap.add_argument("--members", action="store_true")
    a = ap.parse_args()
    if a.draw:
        draw(a.draw)
    elif a.only:
        run_one(a.only)
    elif a.evidence:
        evidence()
    elif a.members:
        members()
