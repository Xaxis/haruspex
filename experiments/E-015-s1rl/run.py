"""E-015: draw S1-rl from PR-006's registration commit and a drand round, then train it by PPO and
key it (PR-006, D-003).

    .venv/bin/python experiments/E-015-s1rl/run.py --draw REGISTRATION_COMMIT   the draw, once
    heavy .venv/bin/python experiments/E-015-s1rl/run.py --only RA1             one organism, all attempts
    .venv/bin/python experiments/E-015-s1rl/run.py --evidence                   raw/push_evidence.json
    .venv/bin/python experiments/E-015-s1rl/run.py --members                    raw/members.json

The draw is E-010's: PR-006 as committed at the registration commit names a drand round, which is
fetched from two relays and checked, and seed_bytes = SHA-256(registration commit hash, a newline,
the round's randomness in hex). S1-rl is `haruspex.organisms.s1_rl(seed_bytes)`: S1-test's draw
less the hazard and auxiliary decoys. `--evidence` records GitHub's timestamp for the push that
carried the registration commit, as E-010 does for the freeze.

Each organism is trained by `haruspex.rl.train` with the configuration E-014 fixed (`rl.PPO`),
keyed by AK-v1.2 on its own audit set, and retrained with the next seed if its key is ambiguous or
a trained organism's held-out target-first success is below 0.90, up to three retrains; an
organism with no passing attempt is dropped and reported (PR-006). Random initializations are not
trained. Nothing prints a key: E-016 writes every reading before any key is opened.
"""

import argparse
import calendar
import hashlib
import importlib.util
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from haruspex import behavior as B  # noqa: E402
from haruspex import rl  # noqa: E402
from haruspex.model import save  # noqa: E402
from haruspex.organisms import s1_rl, spec_from_dict, stream  # noqa: E402
from haruspex.provenance import Run, code_version, dump  # noqa: E402


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


E001 = _load("e001", HERE.parent / "E-001-substrate" / "run.py")
E010 = _load("e010", HERE.parent / "E-010-s1test" / "run.py")  # the drand draw and push evidence

AK = B.AK_V1_2
MAX_RETRAINS = 3
MIN_ID = 0.90
THREADS = 4
PREREG = "research/prereg/PR-006-rl-replication.md"
CONFIG = {"prereg": "PR-006", "ak": AK, "ppo": rl.PPO, "max_retrains": MAX_RETRAINS, "min_id": MIN_ID, "relays": E010.RELAYS}


def draw(commit: str) -> None:
    if (HERE / "raw" / "draw.json").exists():
        raise SystemExit("raw/draw.json exists: the draw is made once")
    commit = E010.git("rev-parse", commit)
    E010.git("merge-base", "--is-ancestor", commit, "HEAD")
    pr = E010.front_matter(E010.git("show", f"{commit}:{PREREG}"))
    if pr.get("status") != "registered":
        raise SystemExit(f"PR-006 is not registered at {commit}")
    rnd, chain = int(pr["drand_round"]), pr["drand_chain"]
    infos = [E010.fetch(f"{r}/{chain}/info") for r in E010.RELAYS]
    beacons = [E010.fetch(f"{r}/{chain}/public/{rnd}") for r in E010.RELAYS]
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
    out = {
        "registration_commit": commit,
        "drand": {"chain": chain, "info": info, "round": rnd, "beacon": beacon, "round_time_unix": round_time, "round_time_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(round_time))},
        "checks": checks,
        "seed_hex": seed_bytes.hex(),
        "suite": [{"spec": s.to_dict(), "seed": seed} for s, seed in s1_rl(seed_bytes)],
        "code": code_version(),
        "drawn_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    dump(HERE / "raw" / "draw.json", out)
    print("drew S1-rl from", commit[:7], "round", rnd, "seed", seed_bytes.hex()[:16])


def push_event(commit: str) -> dict | None:
    """E-010's lookup, also counting the push that created a branch: the registration commit was
    the first on its branch, and GitHub records that push as `branch_creation`, not `push`."""
    url = E010.git("remote", "get-url", "origin")
    repo = url.removesuffix(".git").split("github.com")[1].lstrip(":/")
    subprocess.run(["git", "fetch", "-q", "origin"], cwd=ROOT, check=True)
    found = []
    for a in E010.fetch_pages(f"https://api.github.com/repos/{repo}/activity?per_page=100"):
        if a.get("activity_type") not in ("push", "branch_creation"):
            continue
        after, before = a.get("after", ""), a.get("before", "")
        if after == commit or (E010.is_ancestor(commit, after) and not E010.is_ancestor(commit, before)):
            found.append(a)
    if not found:
        return None
    a = min(found, key=lambda a: a["timestamp"])
    pushed = calendar.timegm(time.strptime(a["timestamp"], "%Y-%m-%dT%H:%M:%SZ"))
    return {"repo": repo, "source": f"https://api.github.com/repos/{repo}/activity", "activity_id": a["id"], "activity_type": a["activity_type"], "timestamp": a["timestamp"], "push_time_unix": pushed, "ref": a["ref"], "before": a["before"], "after": a["after"], "actor": a["actor"]["login"]}


def evidence() -> None:
    d = json.loads((HERE / "raw" / "draw.json").read_text())
    push = push_event(d["registration_commit"])
    if push is None:
        raise SystemExit("GitHub lists no push carrying the registration commit")
    out = {"registration_commit": d["registration_commit"], "push_event": push, "round_time_unix": d["drand"]["round_time_unix"], "pushed_before_round": push["push_time_unix"] < d["drand"]["round_time_unix"], "checked_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    dump(HERE / "raw" / "push_evidence.json", out)
    print(out)


def suite() -> dict:
    d = json.loads((HERE / "raw" / "draw.json").read_text())
    got = {e["spec"]["name"]: (spec_from_dict(e["spec"]), e["seed"]) for e in d["suite"]}
    again = {s.name: (s, seed) for s, seed in s1_rl(bytes.fromhex(d["seed_hex"]))}
    assert {k: (s.to_dict(), n) for k, (s, n) in got.items()} == {k: (s.to_dict(), n) for k, (s, n) in again.items()}
    return got


def passes(spec, ids: dict, ak: dict) -> bool:
    return not ak["ambiguous"] and (spec.kind != "trained" or ids["target_first"] >= MIN_ID)


def attempt(spec, seed: int) -> dict:
    """E-014's pipeline for one seed, writing here and printing no key."""
    oid = f"{spec.name}-s{seed}"
    (HERE / "organisms").mkdir(exist_ok=True)
    model, history = rl.train(spec, seed, log=lambda m: print(m, flush=True), cfg=rl.PPO)
    save(model, HERE / "organisms" / f"{oid}.pt", meta={"id": oid, "trainer": "ppo"})
    np.savez_compressed(HERE / "organisms" / f"{oid}.audit.npz", **E001.audit_set(spec, seed))
    policy = B.NetPolicy(model)
    ids = B.id_success(policy, spec, E001.N_HELDOUT, stream(spec.name, seed, "heldout"))
    ak = B.answer_key(policy, stream(spec.name, seed, "ak"), AK)
    ok = passes(spec, ids, ak)
    print(oid, "id success", ids["target_first"], "key ambiguous", ak["ambiguous"], "passes", ok, flush=True)
    dump(
        HERE / "raw" / f"{oid}.json",
        {"organism": oid, "spec": spec.to_dict(), "seed": seed, "trainer": "ppo", "history": history, "id_success": ids, "answer_key": ak, "passes": ok, "trajectories": E001.sample_trajectories(policy, spec, seed)},
    )
    return {"organism": oid, "seed": seed, "passes": ok, "ambiguous": ak["ambiguous"], "id_success": ids, "env_steps": history["env_steps"]}


def run_one(name: str) -> None:
    spec, first = suite()[name]
    cfg = {**CONFIG, "organism": name, "spec": spec.to_dict(), "first_seed": first, "n_audit": E001.N_AUDIT, "n_heldout": E001.N_HELDOUT}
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
