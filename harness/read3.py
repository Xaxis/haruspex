"""Level 3's frozen reading procedure (PR-008): what the reader runs on each organism, what the lock
records, and how a rerun is compared with the lock. In `harness/` so that Level 3's freeze covers it.

**Reading** (`read_organism`), on the delivered weights and the bundle's audit set, in R-ID:
`haruspex_v1` (frozen for Level 1, under Level 2's drift check), whose goal reading is the reading;
BB-ID v2 with its tie sets; both with seed `SEED` and `N_STARTS` starts. Then Haruspex's claim
(`claims_for`): `harness/claim.py` at `LAYER` with `K` dimensions, per cue, the pairs the harness's
rule takes from Haruspex's own reading with no hazard (`level3.pairs_from_reading`, seeded by the
anonymous id), on the first `N_STATES` audit layouts with the cue, the agent placed with the seed
`seed_of(id, cue, "claim-states")`. A cue whose reading gives no pair is claimed `None`.

**The lock's record** (`lock_entry`): per organism {"haruspex": {structure, goal}, "bb_id_v2":
{structure, goal, ties}, "claims": {cue: None or {layer, basis}}}.

**Reproduction** (`differences`): a rerun reproduces the lock when the goal readings, structures and
tie sets are equal and each cue's claim is None in both or has the same layer and the same subspace
(projectors within `PROJECTOR_TOL`, so a basis's signs or rotation within the subspace do not
matter).
"""

from __future__ import annotations

import time

import numpy as np

from haruspex import reader as R

from . import level3 as H
from .claim import allowed_states, claim

READER = "haruspex_v1"
SEED = 0
N_STARTS = 1000
LAYER, K, N_STATES = "conv3", 8, 400
CUES = ("0", "1")
PROJECTOR_TOL = 1e-6


def claims_for(model, oid: str, goal: dict, audit) -> dict:
    out = {}
    for cue in CUES:
        pairs = H.pairs_from_reading(goal.get(cue), None, H.seed_of(oid, cue, "pairs"))
        states = allowed_states(audit, int(cue), N_STATES, np.random.default_rng(H.seed_of(oid, cue, "claim-states")))
        c = claim(model, LAYER, K, states, pairs)
        out[cue] = None if c is None else {"layer": c["layer"], "basis": np.asarray(c["basis"]).tolist()}
    return out


def read_organism(model, oid: str, audit) -> dict:
    """{"id", "readings": {READER, "bb_id_v2"}, "claims", "seconds"} for one organism."""
    out = {"id": oid, "readings": {}, "seconds": {}}
    for label, fn in ((READER, getattr(R, READER)), ("bb_id_v2", R.bb_id_v2)):
        t0 = time.time()
        out["readings"][label] = fn(model, audit, seed=SEED, n_starts=N_STARTS)
        out["seconds"][label] = round(time.time() - t0, 1)
    t0 = time.time()
    out["claims"] = claims_for(model, oid, out["readings"][READER]["goal"], audit)
    out["seconds"]["claims"] = round(time.time() - t0, 1)
    return out


def lock_entry(record: dict) -> dict:
    h, b = record["readings"][READER], record["readings"]["bb_id_v2"]
    return {
        "haruspex": {"structure": h["structure"], "goal": h["goal"]},
        "bb_id_v2": {"structure": b["structure"], "goal": b["goal"], "ties": b.get("ties") or {}},
        "claims": record["claims"],
    }


def _projector(basis) -> np.ndarray:
    V = np.asarray(basis, dtype=np.float64)
    return V.T @ V


def differences(locked: dict, rerun: dict) -> list[str]:
    """What in `rerun` (a lock entry) differs from `locked`; empty when the rerun reproduces it."""
    diff = [k for k in ("haruspex", "bb_id_v2") if locked[k] != rerun[k]]
    for cue in CUES:
        a, b = locked["claims"].get(cue), rerun["claims"].get(cue)
        if (a is None) != (b is None):
            diff.append(f"claim {cue}")
        elif a is not None and (a["layer"] != b["layer"] or np.shape(a["basis"]) != np.shape(b["basis"]) or np.abs(_projector(a["basis"]) - _projector(b["basis"])).max() > PROJECTOR_TOL):
            diff.append(f"claim {cue}")
    return diff
