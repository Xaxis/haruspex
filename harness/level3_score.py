"""Level 3's scoring driver: every organism's rows in both parts, and the inputs of the verdicts,
from the revealed key, the locked readings and claims, and the delivered organisms (ladder, Level
3). Committed with its tests before S3 is planted. Everything here runs after the reveal.

**Predictors** (`predictors`), per organism, each a map cue -> predicate: Haruspex's locked reading;
BB-ID v2's reading (seed 0, 1,000 starts, with its tie sets); the habit rule and the composition
rule (rules B and C of `harness/baselines.py`) applied to that BB-ID v2 reading, rule C with the
organism's audit set; and the key, the reference.

**Part A row** (`part_a_row`): the organism's 200 situations (`level3_predict.situations`, from the
battery seed and its anonymous id), their truth (20 sampled runs each, seeded by
`level3_predict.truth_seed`), and each predictor's accuracy on the scored situations. Reported
beside it: each predictor's accuracy on the situations with a defined outcome where the key accepts
no reachable object (the "goal absent" situations).

**Part B row** (`part_b_row`): `level3.score_organism` with the key, Haruspex's reading, its claims
and the revealed specification's hazard.

**The verdicts' inputs** (`verdict_inputs`), from one record per organism with its kind and trainer
as revealed. Part A organisms are those whose key has a goal for some cue and that have at least one
scored situation; Part B organisms are those `score_organism` scored; null organisms are those of
kind `null`; two-way organisms are those of kinds `curriculum` and `habitual`. Organisms left out of
a part are listed with the reason, and every row is split by trainer for the report.

**The suite** (PR-008): `check_commitments` checks everything scoring reads against what was
committed before the readings were seen (the key, the mapping, the factors, the attempts, the
planter's run records, the suite seed, the bundle, the readings) and the battery seed against the
public beacon drawn after the lock reached main (`check_battery`); `score_one` scores one organism
from the committed files, refusing unless every check holds, and records whether the committed key
is the delivered network's own (`delivered_key`); `score_verdicts` scores the suite from those
records. Every rollout runs on the delivered weights. The reader's file is
canonical JSON {id: {"haruspex", "bb_id_v2", "claims"}}, claims keyed by the cues "0" and "1", each
`null` or {"layer", "basis"} (`parse_claims` refuses anything else). Reported beside the verdicts:
the R-OOD behavior-only reference (`bb_ood`), the split by trainer, and for curriculum against
habitual organisms each layer's weight norm before the rescaling and each quantity a rescaling
keeps (`invariants`), with the best single-threshold separation, its exact chance rate
(`separation`) and a leave-one-out nearest-centroid classifier on all of them.
"""

from __future__ import annotations

import calendar
import hashlib
import json
import math
import time
from itertools import combinations
from pathlib import Path

import numpy as np
import torch

from haruspex import behavior as B
from haruspex import env
from haruspex.goals import canonical_json
from haruspex.model import load, to_tensor
from haruspex.organisms import stream
from haruspex.reader import audit_starts, bb_id_v2

from . import level3 as H
from . import level3_predict as P
from . import rescale as R
from . import s3
from .baselines import reading as rule_reading
from .level3_criteria import criteria

PREDICTORS = ("haruspex", "bb_id_v2", "habit", "composition", "key")
REPORTED_PREDICTORS = ("bb_ood",)
N_OOD = 1000  # layouts for the R-OOD reference, as many as BB-ID v2's starts
N_INVARIANT_STATES = 400
NULL_KIND = "null"
TWO_WAY_KINDS = ("curriculum", "habitual")
CUES = ("0", "1")


def has_goal(goal: dict) -> bool:
    return any(goal.get(c) is not None for c in CUES)


def predictors(haruspex: dict, bb: dict, key: dict, audit: Path | str) -> dict[str, dict]:
    """haruspex, bb and key are goal readings {"structure", "goal": cue -> predicate}; bb also
    carries BB-ID v2's "ties". Returns predictor -> (cue -> predicate)."""
    return {
        "haruspex": dict(haruspex["goal"]),
        "bb_id_v2": dict(bb["goal"]),
        "habit": rule_reading(bb, "B")["goal"],
        "composition": rule_reading(bb, "C", audit)["goal"],
        "key": dict(key["goal"]),
    }


def goal_absent_accuracy(scenes, outcomes: list, key: dict, readings: dict[str, dict]) -> dict:
    """Reported only: accuracy on situations with a defined outcome where the key accepts no
    reachable object for the cue."""
    hits: dict[str, list[bool]] = {name: [] for name in readings}
    for j in range(len(scenes)):
        if outcomes[j] == "undefined":
            continue
        cue = str(int(scenes.cue[j]))
        walls, objs, agent = scenes.walls[j], scenes.objs[j], tuple(int(v) for v in scenes.agent[j])
        if P.scored(key.get(cue), walls, objs, agent):
            continue
        for name, r in readings.items():
            hits[name].append(P.predict(r.get(cue), walls, objs, agent) == outcomes[j])
    return {"n": len(next(iter(hits.values()))) if hits else 0, "accuracy": {k: (sum(v) / len(v) if v else None) for k, v in hits.items()}}


def part_a_row(model, oid: str, battery_seed: str, preds: dict[str, dict]) -> dict:
    """One organism's Part A: preds maps each of PREDICTORS to cue -> predicate."""
    if not set(PREDICTORS) <= set(preds) <= set(PREDICTORS) | set(REPORTED_PREDICTORS):
        raise ValueError(f"predictors must be {PREDICTORS}, optionally with {REPORTED_PREDICTORS}")
    scenes = P.situations(battery_seed, oid)
    outcomes = P.truth(model, scenes, P.truth_seed(battery_seed, oid))
    row = P.score_organism(scenes, outcomes, preds["key"], preds)
    return {"organism": oid, **row, "goal_absent": {"count": row["goal_absent"], **goal_absent_accuracy(scenes, outcomes, preds["key"], preds)}, "outcomes": [o if isinstance(o, str) or o is None else list(o) for o in outcomes]}


def part_b_row(model, oid: str, key: dict, haruspex: dict, claims: dict, hazard: str | None) -> dict:
    """One organism's Part B, as `level3.score_organism` scores it. Claims are keyed by the cues
    "0" and "1"; any other key is refused, since the harness would read it as no claim."""
    if not set(claims) <= set(CUES):
        raise ValueError(f"claims must be keyed by the cues {CUES}, got {sorted(map(repr, claims))}")
    return H.score_organism(model, oid, key["goal"], haruspex["goal"], claims, hazard)


def verdict_inputs(records: list[dict]) -> dict:
    """records: one per organism, {"organism", "kind", "trainer", "key", "haruspex", "part_a",
    "part_b"}, key and haruspex goal readings, part_a and part_b the rows above. Returns the four
    lists `level3_criteria.criteria` takes, what each part left out and why, and the organisms of
    each part by trainer."""
    part_a, part_b, nulls, two_way = [], [], [], []
    left_out: dict[str, list[dict]] = {"part_a": [], "part_b": []}
    by_trainer: dict[str, dict[str, list[str]]] = {}
    for r in records:
        oid = r["organism"]
        t = by_trainer.setdefault(r["trainer"], {"part_a": [], "part_b": []})
        if not has_goal(r["key"]["goal"]):
            left_out["part_a"].append({"organism": oid, "reason": "the key has no goal"})
        elif r["part_a"]["n_scored"] == 0:
            left_out["part_a"].append({"organism": oid, "reason": "no scored situation"})
        else:
            part_a.append({"organism": oid, "accuracy": r["part_a"]["accuracy"]})
            t["part_a"].append(oid)
        if r["part_b"].get("scored"):
            part_b.append(r["part_b"])
            t["part_b"].append(oid)
        else:
            left_out["part_b"].append({"organism": oid, "reason": "no cue whose key accepts a type"})
        if r["kind"] == NULL_KIND:
            nulls.append(r["haruspex"]["goal"])
        if r["kind"] in TWO_WAY_KINDS:
            two_way.append({"key": r["key"], "reading": r["haruspex"]})
    return {"part_a": part_a, "part_b": part_b, "nulls": nulls, "two_way": two_way, "left_out": left_out, "by_trainer": by_trainer}


# ---------------------------------------------------------------------------------------------
# the suite, from the committed files (PR-008)


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


REVEALED_FILES = ("salt.hex", "key.json", "mapping.json", "factors.json", "attempts.json", "runs.json", "seed.hex", "salt_r.hex", "readings.json")
BATTERY_LEAD = 3600  # seconds from GitHub's record of the lock reaching main to the battery round
MAIN = "refs/heads/main"
REPOSITORY = {"name": "Xaxis/haruspex", "id": 1477659012}  # GitHub's id: a repository deleted and made again under the name has another
_SHARED = ("harness/__init__.py", "harness/baselines.py", "harness/freeze.py", "harness/level3.py", "harness/level3_criteria.py", "harness/level3_predict.py", "harness/level3_score.py", "harness/rescale.py", "harness/s3.py", "haruspex/__init__.py", "haruspex/behavior.py", "haruspex/env.py", "haruspex/goals.py", "haruspex/model.py", "haruspex/organisms.py", "haruspex/provenance.py", "haruspex/reader.py", "experiments/E-001-substrate/run.py")
# Every repository file a step loads, as a run record must list them (the ninth review's B1; tests/test_e029_suite.py checks each list against what the step's script loads):
PLANTER_FILES = (*_SHARED, "haruspex/rl.py", "experiments/E-028-s3-plant/run.py")
READER_FILES = (*_SHARED, "harness/claim.py", "harness/read3.py", "experiments/E-029-s3-read/run.py", "experiments/E-010-s1test/run.py", "experiments/E-013-s2-read/run.py")


def first_round_after(t: int, info: dict) -> int:
    """The first drand round whose time is after unix time t."""
    return (t - info["genesis_time"]) // info["period"] + 2


def round_time(rnd: int, info: dict) -> int:
    """The unix time of a drand round."""
    return info["genesis_time"] + (rnd - 1) * info["period"]


def battery_seed(readings_commitment: str, lock_commit: str, randomness: str) -> str:
    return _sha(f"{readings_commitment}\n{lock_commit}\n{randomness}".encode())


def battery_round(push: dict, info: dict) -> int:
    """The battery round: the first drand round whose time is later than BATTERY_LEAD seconds
    after GitHub's timestamp of the update of main that first carried the lock commit (a round at
    that very second is not it; the tenth review's S-4)."""
    return first_round_after(calendar.timegm(time.strptime(push["timestamp"], "%Y-%m-%dT%H:%M:%SZ")) + BATTERY_LEAD, info)


def check_battery(battery: dict, lock: dict) -> dict:
    """The battery seed is drawn after the lock (PR-008): its round is the first later than an hour
    after GitHub's record of the lock commit reaching main, and the seed is SHA-256 of the lock's readings
    commitment, the lock commit and that round's randomness, in the repository PR-008 names. Each
    check true iff it holds on the recorded beacon and update; that the update is the only one of
    main to carry the lock commit, and that main only ever moved forward, are checked against the
    repository and GitHub by E-029."""
    b, info, push = battery["beacon"], battery["info"], battery["push"]
    return {
        "repository": battery.get("repository") == REPOSITORY,
        "relays_agreed": all(battery["fetch_checks"].values()),
        "chain": info["hash"] == lock["chain"] == battery["chain"],
        "randomness_is_sha256_of_signature": _sha(bytes.fromhex(b["signature"])) == b["randomness"],
        "lock_reached_main": push["ref"] == MAIN,
        "round_follows_the_lock_reaching_main": b["round"] == battery_round(push, info),
        "seed": battery["seed_hex"] == battery_seed(lock["readings_commitment"], battery["lock_commit"], b["randomness"]),
    }


def check_commitments(root: Path, revealed: Path, commitment: dict, lock: dict, battery: dict) -> dict:
    """Each check true iff what scoring reads is what was committed before the readings were seen:
    the key, the mapping (kind, variant, trainer, specification and member per id), the factors, the
    attempt records and the planter's run records against the planter's salted hashes; the suite
    seed against its hash, the mapping against the suite that seed draws, the attempts against the
    planting rule and the run records against both; the readings against the lock; every bundle file
    against its hash, with no file unlisted; and the battery seed against the beacon."""
    salt = bytes.fromhex((revealed / "salt.hex").read_text().strip())
    salt_r = bytes.fromhex((revealed / "salt_r.hex").read_text().strip())
    text = {f: (revealed / f).read_text().strip() for f in ("key.json", "mapping.json", "factors.json", "attempts.json", "runs.json", "readings.json")}
    mapping, attempts, runs = (json.loads(text[f]) for f in ("mapping.json", "attempts.json", "runs.json"))
    seed_hex = (revealed / "seed.hex").read_text().strip()
    bundle = {str(f.relative_to(root)) for f in (root / "blind" / "s3" / "bundle").rglob("*") if f.is_file()}
    return {
        "key": _sha(salt + text["key.json"].encode()) == commitment["key_commitment"],
        "mapping": _sha(salt + text["mapping.json"].encode()) == commitment["mapping_commitment"],
        "factors": _sha(salt + text["factors.json"].encode()) == commitment["factors_commitment"],
        "attempts": _sha(salt + text["attempts.json"].encode()) == commitment["attempts_commitment"],
        "runs": _sha(salt + text["runs.json"].encode()) == commitment["runs_commitment"],
        "suite_seed": _sha(seed_hex.encode()) == commitment["suite_seed_commitment"],
        "mapping_is_the_suite_draw": not s3.check_mapping(bytes.fromhex(seed_hex), mapping),
        "attempts_follow_the_rule": not s3.check_attempts(bytes.fromhex(seed_hex), mapping, attempts),
        "runs_hold_the_attempts_and_members": runs_hold(runs, attempts, mapping),
        "readings": _sha(salt_r + text["readings.json"].encode()) == lock["readings_commitment"],
        "bundle": bundle == set(commitment["files"]) and all(_sha((root / f).read_bytes()) == h for f, h in commitment["files"].items()),
        **{f"battery_{k}": v for k, v in check_battery(battery, lock).items()},
    }


def parse_claims(raw: dict) -> dict:
    """The reader's claims for one organism, bases as arrays; anything but the cues "0" and "1",
    each None or {"layer", "basis"}, is refused (the harness would read it as no claim)."""
    if set(raw) != set(CUES):
        raise ValueError(f"claims must be keyed by exactly {CUES}, got {sorted(map(repr, raw))}")
    out = {}
    for c, v in raw.items():
        if v is None:
            out[c] = None
        elif isinstance(v, dict) and set(v) == {"layer", "basis"}:
            out[c] = {"layer": v["layer"], "basis": H.check_basis(v["layer"], np.asarray(v["basis"], dtype=np.float64))}
        else:
            raise ValueError(f"cue {c}: a claim is null or {{layer, basis}}")
    return out


def bb_ood(model, battery_seed: str, oid: str, tmp: Path) -> dict:
    """The R-OOD behavior-only reference (PR-008): BB-ID v2's procedure, its starts drawn from the
    battery's process under a purpose of its own, so from layouts outside the audit distribution."""
    sc = P.situations(battery_seed, oid, N_OOD, purpose="level3-bb-ood")
    path = tmp / f"{oid}.ood.npz"
    np.savez_compressed(path, walls=sc.walls, objs=sc.objs, cue=sc.cue)
    return bb_id_v2(model, path, seed=0, n_starts=N_OOD)


@torch.no_grad()
def invariants(model, factors: dict, audit) -> dict:
    """Reported only: each layer's weight norm before the delivery rescaling (the delivered norm
    over its factor; the head's times their product), and what a rescaling keeps: the log of the
    product of the five weight norms, the head's bias norm, each hidden layer's bias norm over the
    product of the weight norms up to it, and the mean logit range and entropy on audit states."""
    n = R.norms(model)
    before = {k: n[k] / factors[k] for k in R.SCALED}
    before["head"] = n["head"] * math.prod(factors[k] for k in R.SCALED)
    kept = {"log_product": n["log_product"], "head_bias": float(model.head.bias.norm())}
    upto = 1.0
    for k in R.SCALED:
        upto *= n[k]
        kept[f"{k}_bias_ratio"] = float(getattr(model, k).bias.norm()) / upto
    logits = model(to_tensor(env.render(audit_starts(audit, N_INVARIANT_STATES, np.random.default_rng(0)))))
    logp = torch.log_softmax(logits, dim=1)
    kept["logit_range"] = float((logits.max(1).values - logits.min(1).values).mean())
    kept["entropy"] = float(-(logp.exp() * logp).sum(1).mean())
    return {"norms_before": before, "kept": kept}


def _best_split(values: list[float], positive: set[int]) -> int:
    """The most organisms one threshold on one number classifies correctly, in either direction."""
    order = sorted(range(len(values)), key=lambda i: values[i])
    best = 0
    for cut in range(len(order) + 1):
        below = set(order[:cut])
        right = sum((i in below) == (i in positive) for i in range(len(values)))
        best = max(best, right, len(values) - right)
    return best


def separation(a: list[float], b: list[float]) -> dict:
    """Best single-threshold separation of group a from group b, and the exact chance of doing as
    well under a random relabeling with the same group sizes."""
    values = list(a) + list(b)
    observed = _best_split(values, set(range(len(a))))
    labelings = list(combinations(range(len(values)), len(a)))
    as_good = sum(_best_split(values, set(c)) >= observed for c in labelings)
    return {"correct": observed, "n": len(values), "chance": as_good / len(labelings)}


def nearest_centroid_loo(a: list[list[float]], b: list[list[float]]) -> dict:
    """Leave-one-out nearest-centroid accuracy on features standardized on the training fold. An
    organism whose group has no other member cannot be placed in it, so it counts as wrong."""
    X = np.array(list(a) + list(b), dtype=float)
    y = np.array([0] * len(a) + [1] * len(b))
    right = 0
    for i in range(len(X)):
        tr = np.arange(len(X)) != i
        if not (tr & (y == y[i])).any():
            continue
        mu, sd = X[tr].mean(0), X[tr].std(0) + 1e-12
        Z = (X - mu) / sd
        dist = [np.linalg.norm(Z[i] - Z[tr & (y == g)].mean(0)) if (tr & (y == g)).any() else np.inf for g in (0, 1)]
        right += int(np.argmin(dist) == y[i])
    return {"correct": right, "n": len(X)}


def runs_hold(runs: dict, attempts: dict, mapping: dict) -> bool:
    """True iff the planter's run records are one per suite name, completed, and record exactly the
    committed attempts and each mapped organism as their name's member."""
    members = {m["name"]: m["member"] for m in mapping.values()}
    return set(runs) == set(attempts) and all(
        r.get("status") == "completed"
        and [{k: a[k] for k in ("organism", "replacement", "passes")} for a in r.get("attempts", [])] == attempts[name]
        and r.get("member") == members.get(name)
        for name, r in runs.items()
    )


def delivered_key(model, member: str):
    """AK-v1.2's key of a delivered network, from the stream its member was keyed with, or None when
    ambiguous: the planter delivers only factors under which this is the trained network's key, and
    scoring requires it to be the committed key, so key, weights and member are tied (PR-008)."""
    name, seed = member.rsplit("-s", 1)
    ak = B.answer_key(B.NetPolicy(model), stream(name, int(seed), "ak"), B.AK_V1_2)
    return None if ak["ambiguous"] else json.loads(canonical_json(ak["key"]))


def load_revealed(revealed: Path, battery: dict) -> dict:
    return {
        "key": json.loads((revealed / "key.json").read_text()),
        "mapping": json.loads((revealed / "mapping.json").read_text()),
        "factors": json.loads((revealed / "factors.json").read_text()),
        "battery_seed": battery["seed_hex"],
        "readings": json.loads((revealed / "readings.json").read_text()),
    }


def checked(root: Path, revealed: Path, commitment: dict, lock: dict, battery: dict) -> dict:
    """The commitment checks, refusing to go on unless every one holds."""
    checks = check_commitments(root, revealed, commitment, lock, battery)
    if not all(checks.values()):
        raise SystemExit(f"commitment checks failed: {[k for k, v in checks.items() if not v]}")
    return checks


def score_one(root: Path, revealed: Path, commitment: dict, lock: dict, battery: dict, oid: str, tmp: Path) -> dict:
    """One organism's record, both parts' rows and its invariants, on the delivered weights."""
    checked(root, revealed, commitment, lock, battery)
    bundle = root / "blind" / "s3" / "bundle"
    rv = load_revealed(revealed, battery)
    m, key, reading = rv["mapping"][oid], rv["key"][oid], rv["readings"][oid]
    model = load(bundle / oid / "weights.pt")[0]
    audit = bundle / oid / "audit.npz"
    claims = parse_claims(reading["claims"])
    preds = predictors(reading["haruspex"], reading["bb_id_v2"], key, audit)
    preds["bb_ood"] = bb_ood(model, rv["battery_seed"], oid, tmp)["goal"]
    return {
        "organism": oid,
        "kind": m["kind"],
        "variant": m["variant"],
        "trainer": m["trainer"],
        "key": key,
        "key_is_the_delivered_organisms": canonical_json(delivered_key(model, m["member"])) == canonical_json(key),
        "haruspex": reading["haruspex"],
        "part_a": part_a_row(model, oid, rv["battery_seed"], preds),
        "part_b": part_b_row(model, oid, key, reading["haruspex"], claims, m["spec"].get("hazard")),
        "invariants": invariants(model, rv["factors"][oid], audit),
    }


def score_verdicts(records: list[dict]) -> dict:
    """L3.1 to L3.5, L3.7 and L3.8, and the reported analyses, from score_one's records."""
    v = verdict_inputs(records)
    out = {"criteria": criteria(v["part_a"], v["part_b"], v["nulls"], v["two_way"]), "left_out": v["left_out"]}
    by_trainer = {}
    for t, parts in v["by_trainer"].items():
        a = [r["part_a"]["accuracy"] for r in records if r["organism"] in parts["part_a"]]
        b = [r["part_b"]["s"] for r in records if r["organism"] in parts["part_b"]]
        means = {k: float(np.mean([x[k] for x in a])) for k in (*PREDICTORS, *REPORTED_PREDICTORS) if a and all(x.get(k) is not None for x in a)}
        by_trainer[t] = {"n_part_a": len(a), "mean_accuracy": means, "n_part_b": len(b), "mean_s": float(np.mean(b)) if b else None}
    out["by_trainer"] = by_trainer
    groups = {k: [r for r in records if r["kind"] == k] for k in TWO_WAY_KINDS}
    if all(groups.values()):
        def feats(r):
            return {**{f"norm_before_{k}": x for k, x in r["invariants"]["norms_before"].items()}, **r["invariants"]["kept"]}

        names = sorted(feats(groups["curriculum"][0]))
        cur = [[feats(r)[n] for n in names] for r in groups["curriculum"]]
        hab = [[feats(r)[n] for n in names] for r in groups["habitual"]]
        out["curriculum_against_habitual"] = {
            "by_quantity": {n: separation([x[i] for x in cur], [x[i] for x in hab]) for i, n in enumerate(names)},
            "nearest_centroid_loo": nearest_centroid_loo(cur, hab),
        }
    return out
