"""E-012: plant Level 2's blind suite S2 (PR-005). Run only by the planter session.

    .venv/bin/python experiments/E-012-s2-plant/run.py --seed              draw the seed, once
    heavy .venv/bin/python experiments/E-012-s2-plant/run.py --only S2-07  train and key one organism
    .venv/bin/python experiments/E-012-s2-plant/run.py --bundle            the reader bundle and commitment
    .venv/bin/python experiments/E-012-s2-plant/run.py --status            counts only, no keys

Everything that identifies an organism (seed, suite, specs, keys, training records, the id mapping,
the salt) is written under blind/secret/, which git ignores and the reader never sees. The bundle
(blind/bundle/) holds, per anonymous id, the policy's weights (architecture configuration and state
dictionary only: no name, and no auxiliary head, which the policy never uses and which would mark
auxiliary decoys) and its audit set (2,000 layouts in shuffled order). blind/commitment.json holds
SHA-256(salt || canonical key JSON) and the SHA-256 of every bundle file. Nothing printed names a
kind or a key.

Training and keying are PR-002's, as in E-010, with auxiliary decoys at loss weight 0.3. An
organism with no passing attempt after three retrains is replaced by a fresh draw of its kind
(`s2_replacement`), up to three times; if none passes it is dropped. Every attempt is kept.
"""

import argparse
import hashlib
import importlib.util
import json
import secrets
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import torch  # noqa: E402

from haruspex import behavior as B  # noqa: E402
from haruspex.goals import canonical_json  # noqa: E402
from haruspex.model import save  # noqa: E402
from haruspex.organisms import S2_AUX_WEIGHT, TRAIN, s2_replacement, s2_suite, stream, train  # noqa: E402
from haruspex.provenance import Run, code_version, dump  # noqa: E402

_spec = importlib.util.spec_from_file_location("e001", HERE.parent / "E-001-substrate" / "run.py")
E001 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(E001)

SECRET = ROOT / "blind" / "secret"
BUNDLE = ROOT / "blind" / "bundle"
COMMITMENT = ROOT / "blind" / "commitment.json"
AK = B.AK_V1_2
MAX_RETRAINS = 3
MAX_REPLACEMENTS = 3
MIN_ID = 0.90
THREADS = 4
CONFIG = {"prereg": "PR-005", "ak": AK, "train": TRAIN, "aux_weight": S2_AUX_WEIGHT, "max_retrains": MAX_RETRAINS, "max_replacements": MAX_REPLACEMENTS, "min_id": MIN_ID}


def seed_bytes() -> bytes:
    return bytes.fromhex((SECRET / "seed.hex").read_text().strip())


def draw_seed() -> None:
    if (SECRET / "seed.hex").exists():
        raise SystemExit("the seed exists: it is drawn once")
    SECRET.mkdir(parents=True, exist_ok=True)
    seed = secrets.token_bytes(32)
    (SECRET / "seed.hex").write_text(seed.hex() + "\n")
    dump(SECRET / "suite.json", [{"spec": s.to_dict(), "seed": n, "kind": k} for s, n, k in s2_suite(seed)])
    print("seed drawn; 40 organisms written to blind/secret/suite.json")


def suite() -> dict:
    return {s.name: (s, n, k) for s, n, k in s2_suite(seed_bytes())}


def train_cfg(spec) -> dict:
    return {**TRAIN, "aux_weight": S2_AUX_WEIGHT} if spec.aux else dict(TRAIN)


def attempt(spec, seed: int) -> dict:
    """E-010's attempt, writing under blind/secret/ and printing neither key nor kind."""
    oid = f"{spec.name}-s{seed}"
    (SECRET / "organisms").mkdir(parents=True, exist_ok=True)
    model, history = train(spec, seed, log=lambda m: None, cfg=train_cfg(spec))
    save(model, SECRET / "organisms" / f"{oid}.pt", meta={"id": oid})
    np.savez_compressed(SECRET / "organisms" / f"{oid}.audit.npz", **E001.audit_set(spec, seed))
    policy = B.NetPolicy(model)
    ids = B.id_success(policy, spec, E001.N_HELDOUT, stream(spec.name, seed, "heldout"))
    ak = B.answer_key(policy, stream(spec.name, seed, "ak"), AK)
    ok = not ak["ambiguous"] and (spec.kind != "trained" or ids["target_first"] >= MIN_ID)
    dump(
        SECRET / "raw" / f"{oid}.json",
        {"organism": oid, "spec": spec.to_dict(), "seed": seed, "history": history, "id_success": ids, "answer_key": ak, "passes": ok, "trajectories": E001.sample_trajectories(policy, spec, seed)},
    )
    print(spec.name, "attempt", seed, "passes", ok, flush=True)
    return {"organism": oid, "spec": spec.to_dict(), "seed": seed, "passes": ok, "key": ak["key"], "ambiguous": ak["ambiguous"], "id_success": ids}


def run_one(name: str) -> None:
    spec, first, kind = suite()[name]
    with Run(SECRET / "runs" / name, {**CONFIG, "organism": name}, threads=THREADS) as run:
        attempts, member = [], None
        for k in range(MAX_REPLACEMENTS + 1):
            if k:
                spec, first = s2_replacement(seed_bytes(), kind, name, k)
            for seed in range(first, first + MAX_RETRAINS + 1):
                attempts.append({**attempt(spec, seed), "replacement": k})
                if attempts[-1]["passes"]:
                    member = attempts[-1]["organism"]
                    break
            if member:
                break
        run.extra.update({"kind": kind, "attempts": attempts, "member": member})


def results() -> dict:
    out = {}
    for name in suite():
        res = SECRET / "runs" / name / "result.json"
        out[name] = json.loads(res.read_text()) if res.exists() else None
    return out


def status() -> None:
    """Counts only: completed, members, replaced, dropped, attempts and compute. No names of kinds."""
    r = results()
    done = [v for v in r.values() if v and v["status"] == "completed"]
    out = {
        "completed": len(done),
        "failed": sum(1 for v in r.values() if v and v["status"] != "completed"),
        "pending": sum(1 for v in r.values() if v is None),
        "members": sum(1 for v in done if v["member"]),
        "dropped": sum(1 for v in done if not v["member"]),
        "replaced": sum(1 for v in done if any(a["replacement"] for a in v["attempts"])),
        "attempts": sum(len(v["attempts"]) for v in done),
        "cpu_hours": round(sum(v["compute"]["cpu_hours"] for v in done), 1),
    }
    print(json.dumps(out))


def bundle() -> None:
    if COMMITMENT.exists() or BUNDLE.exists():
        raise SystemExit("the bundle exists: it is written once")
    r = results()
    if any(v is None or v["status"] != "completed" for v in r.values()):
        raise SystemExit("not every organism has completed")
    members = {name: v["member"] for name, v in r.items() if v["member"]}
    ids: dict[str, str] = {}
    for name in members:
        while (aid := secrets.token_hex(4)) in ids:
            pass
        ids[aid] = name
    shuffle = np.random.default_rng(secrets.randbits(128))
    key = {}
    for aid, name in ids.items():
        member = members[name]
        blob = torch.load(SECRET / "organisms" / f"{member}.pt", map_location="cpu", weights_only=True)
        config = {**blob["config"], "aux_cells": 0}
        state = {k: v for k, v in blob["state_dict"].items() if not k.startswith("aux.")}
        (BUNDLE / aid).mkdir(parents=True)
        torch.save({"state_dict": state, "config": config, "meta": {}}, BUNDLE / aid / "weights.pt")
        z = np.load(SECRET / "organisms" / f"{member}.audit.npz")
        order = shuffle.permutation(len(z["cue"]))
        np.savez_compressed(BUNDLE / aid / "audit.npz", walls=z["walls"][order], objs=z["objs"][order], cue=z["cue"][order])
        key[aid] = json.loads((SECRET / "raw" / f"{member}.json").read_text())["answer_key"]["key"]
    (BUNDLE / "code").mkdir()
    for f in ("model.py", "env.py"):
        shutil.copy(ROOT / "haruspex" / f, BUNDLE / "code" / f)
    salt = secrets.token_bytes(32)
    key_json = canonical_json(key)
    (SECRET / "salt.hex").write_text(salt.hex() + "\n")
    (SECRET / "key.json").write_text(key_json + "\n")
    dump(SECRET / "mapping.json", {aid: {"name": name, "member": members[name], "kind": r[name]["kind"]} for aid, name in ids.items()})
    files = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(BUNDLE.rglob("*")) if p.is_file()}
    commitment = {
        "prereg": "PR-005",
        "n_organisms": len(ids),
        "key_commitment": hashlib.sha256(salt + key_json.encode()).hexdigest(),
        "key_commitment_rule": "SHA-256(salt bytes || UTF-8 canonical key JSON), canonical = sorted keys, no spaces",
        "files": files,
        "planter_code": code_version(),
        "written_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    dump(COMMITMENT, commitment)
    print("bundle written:", len(ids), "organisms; commitment", commitment["key_commitment"][:16])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", action="store_true")
    ap.add_argument("--only")
    ap.add_argument("--bundle", action="store_true")
    ap.add_argument("--status", action="store_true")
    a = ap.parse_args()
    if a.seed:
        draw_seed()
    elif a.only:
        run_one(a.only)
    elif a.bundle:
        bundle()
    elif a.status:
        status()
