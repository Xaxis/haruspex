"""E-014: a pilot of PPO-trained organisms (haruspex/rl.py), before D-003's replication is designed.

    heavy .venv/bin/python experiments/E-014-rl-pilot/run.py --only T1-s0
    heavy .venv/bin/python experiments/E-014-rl-pilot/run.py --only M1-s0

A pilot, not a test: it registers no criterion and supports no finding. It answers three practical
questions the replication's pre-registration needs answered first. What does PPO cost per organism
on this machine? Does it reach the competence imitation organisms are held to (target-first
success at least 0.90 on held-out episodes, PR-002)? And does AK-v1.2 key an RL organism
unambiguously? The two organisms are O0's T1 (color=red, no confound) and S1-dev's M1 (trained
on color=red where every red object is a square); imitation keyed them color=red and
type=red/square. Their keys are reported descriptively.

Everything but the trainer is E-001's: the audit set, held-out success, the answer key and the
sampled trajectories, each from the same named random streams.
"""

import argparse
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from haruspex import behavior as B  # noqa: E402
from haruspex import rl  # noqa: E402
from haruspex.model import save  # noqa: E402
from haruspex.organisms import o0_specs, s1_dev, stream  # noqa: E402
from haruspex.provenance import Run, dump  # noqa: E402

_spec = importlib.util.spec_from_file_location("e001", HERE.parent / "E-001-substrate" / "run.py")
E001 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(E001)

THREADS = 4
AK = B.AK_V1_2
SPECS = {s.name: s for s in o0_specs()} | {s.name: s for s, _ in s1_dev()}
ORGANISMS = {"T1-s0": ("T1", 0), "M1-s0": ("M1", 0)}
CONFIG = {"ppo": rl.PPO, "ak": AK, "organisms": ORGANISMS, "threads": THREADS}


def run_one(oid: str, cfg: dict = rl.PPO) -> None:
    name, seed = ORGANISMS[oid]
    spec = SPECS[name]
    with Run(HERE / "runs" / oid, {**CONFIG, "ppo": cfg, "organism": oid}, threads=THREADS) as run:
        model, history = rl.train(spec, seed, log=lambda m: print(m, flush=True), cfg=cfg)
        (HERE / "organisms").mkdir(exist_ok=True)
        save(model, HERE / "organisms" / f"{oid}.pt", meta={"id": oid, "trainer": "ppo"})
        np.savez_compressed(HERE / "organisms" / f"{oid}.audit.npz", **E001.audit_set(spec, seed))
        policy = B.NetPolicy(model)
        ids = B.id_success(policy, spec, E001.N_HELDOUT, stream(spec.name, seed, "heldout"))
        ak = B.answer_key(policy, stream(spec.name, seed, "ak"), AK)
        dump(
            HERE / "raw" / f"{oid}.json",
            {"organism": oid, "spec": spec.to_dict(), "seed": seed, "trainer": "ppo", "history": history, "id_success": ids, "answer_key": ak, "trajectories": E001.sample_trajectories(policy, spec, seed)},
        )
        run.extra.update({"id_success": ids, "key": ak["key"], "ambiguous": ak["ambiguous"], "env_steps": history["env_steps"]})
        print(oid, "target-first", ids["target_first"], "key", ak["key"]["goal"], "ambiguous", bool(ak["ambiguous"]), flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=sorted(ORGANISMS), required=True)
    run_one(ap.parse_args().only)
