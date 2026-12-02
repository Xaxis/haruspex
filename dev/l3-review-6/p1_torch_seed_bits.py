"""Probe 1 (review 6): does drawing S3's training seeds from 2^59 values put them out of a search's reach?

(a) torch's CPU generator: is make_model(spec, s) the same for s and for s mod 2^32, and for
    s + k * 2^32? For seeds drawn by harness/s3.py's _seed, through organisms.make_model and through
    rl.train (a random-initialization null, which rl.train returns as initialized), and for the batch
    order generator torch.Generator().manual_seed(s) both trainers use.
(b) Which residues mod 2^32 S3's seeds (10 x + r, 1 <= x < 2^59, retrain offset r in 0..3) reach,
    and how many (x, r) share one residue.
(c) The delivered conv1's direction against its initialization for two PPO organisms (E-014, seed 0),
    which review 5 did not probe, and for review 5's 14 imitation organisms.
(d) A lean search loop (manual_seed, then one uniform_ into a buffer of conv1's size, then a dot
    product): its cost per candidate, checked against make_model's conv1, and the true seed's z with
    the whole of conv1 and with prefixes of it, against 5,000 random 32-bit seeds.
(e) A search over 200,000 random 32-bit candidates plus the true residue, for the imitation organism
    with the smallest z and for one PPO organism: the true residue's rank.
No training, no rollouts. Development organisms only.
"""

import json
import math
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import torch  # noqa: E402

from harness import rescale as R  # noqa: E402
from harness import s3  # noqa: E402
from haruspex import organisms as O  # noqa: E402
from haruspex import rl  # noqa: E402
from haruspex.model import load  # noqa: E402

torch.set_num_threads(1)
EXP = ROOT / "experiments"
IMITATION = [
    EXP / "E-019-curriculum-pilot" / "organisms" / f"HC{k}-s{1000 + 10 * (k - 1)}.pt" for k in range(1, 5)
] + [
    EXP / "E-023-conjunction-curriculum" / "organisms" / f"HT{k}-s{1200 + 10 * (k - 1)}.pt" for k in range(1, 5)
] + [EXP / "E-018-habit-pilot" / "organisms" / f"{n}.pt" for n in ("HA1-s900", "HS1-s930", "HL1-s960")] + [
    EXP / "E-009-s1dev" / "organisms" / f"{n}.pt" for n in ("A1-s0", "M1-s0", "X2-s0")
]
PPO = [EXP / "E-014-rl-pilot" / "organisms" / f"{n}.pt" for n in ("T1-s0", "M1-s0")]
N_NULL = 5000
N_SEARCH = 200_000
FAN_IN = 11 * 9
BOUND = 1 / math.sqrt(FAN_IN)  # kaiming_uniform_(a=sqrt(5)) on conv1: U(-1/sqrt(fan_in), 1/sqrt(fan_in))


def params(m):
    return [p.detach().clone() for p in m.parameters()]


def same(a, b):
    return len(a) == len(b) and all(torch.equal(x, y) for x, y in zip(a, b))


def part_a():
    rng = np.random.default_rng(2026)
    rows = []
    for _ in range(5):
        s = s3._seed(rng) + int(rng.integers(0, 4))
        lo = s % 2**32
        spec = O.Spec("x")
        base = params(O.make_model(spec, s))
        null_spec, _ = s3.build("null", "random", "S3-99", np.random.default_rng(0))
        rl_s = params(rl.train(null_spec, s, log=lambda m: None)[0])
        rl_lo = params(rl.train(null_spec, lo + 2**32 * 7, log=lambda m: None)[0])
        perm = lambda t: torch.randperm(1000, generator=torch.Generator().manual_seed(t))  # noqa: E731
        rows.append({
            "seed_bits": s.bit_length(),
            "make_model(s) == make_model(s mod 2^32)": same(base, params(O.make_model(spec, lo))),
            "make_model(s) == make_model(s mod 2^32 + 12345 * 2^32)": same(base, params(O.make_model(spec, lo + 12345 * 2**32))),
            "make_model(s) != make_model(s + 1)": not same(base, params(O.make_model(spec, s + 1))),
            "rl.train init(s) == rl.train init(s mod 2^32 + 7 * 2^32)": same(rl_s, rl_lo),
            "rl.train null spec kind": null_spec.kind,
            "batch order generator(s) == generator(s mod 2^32)": bool(torch.equal(perm(s), perm(lo))),
        })
    return {"torch": torch.__version__, "rows": rows}


def part_b():
    inv5 = pow(5, -1, 2**31)
    rng = np.random.default_rng(5)
    ok, counts = 0, set()
    for v in (int(x) for x in rng.integers(0, 2**32, 1000, dtype=np.uint64)):
        n = 0
        for r in range(4):
            if (v - r) % 2:
                continue
            x0 = ((v - r) // 2 % 2**31) * inv5 % 2**31
            x = x0 if x0 >= 1 else x0 + 2**31
            ok += (10 * x + r) % 2**32 == v
            n += (2**59 - 1 - x) // 2**31 + 1  # x, x + 2^31, ... below 2^59
        counts.add(n)
    return {"residues_tested": 1000, "reached": ok, "full_seeds_per_residue": sorted(counts)}


def unit(v):
    return v / np.linalg.norm(v)


def delivered_conv1(path, rng):
    model = load(path)[0]
    d = R.rescale(model, R.draw(rng))
    return d.conv1.weight.detach().double().flatten().numpy()


BUF = torch.empty(32 * FAN_IN)


def lean(seed, m=None):
    torch.manual_seed(seed)
    BUF.uniform_(-BOUND, BOUND)
    return BUF.numpy() if m is None else BUF.numpy()[:m]


def part_cd():
    # the lean loop reproduces make_model's conv1 exactly
    exact = all(np.array_equal(lean(s), O.make_model(O.Spec("x"), s).conv1.weight.detach().flatten().numpy()) for s in (0, 1000, 2**31 + 17))
    rng = np.random.default_rng(31)
    null_seeds = [int(x) for x in rng.integers(0, 2**32, N_NULL, dtype=np.uint64)]
    bank = np.stack([lean(s).astype(np.float64) for s in null_seeds])
    t0 = time.process_time()
    for s in null_seeds:
        w = lean(s)
        float(w @ w)
    us_full = (time.process_time() - t0) / N_NULL * 1e6
    prefixes = (256, 512, 1024, 32 * FAN_IN)
    rows = []
    for path in IMITATION + PPO:
        seed = int(path.stem.split("-s")[1])
        w = delivered_conv1(path, rng)
        row = {"organism": f"{path.parent.parent.name[:5]} {path.stem}", "trainer": "ppo" if path in PPO else "imitation"}
        for m in prefixes:
            wm = unit(w[:m])
            null = (bank[:, :m] / np.linalg.norm(bank[:, :m], axis=1, keepdims=True)) @ wm
            true = float(unit(lean(seed).astype(np.float64)[:m]) @ wm)
            row[f"m{m}"] = {"true_cos": round(true, 4), "null_max": round(float(null.max()), 4), "z": round((true - float(null.mean())) / float(null.std()), 1)}
        rows.append(row)
    return {
        "lean_loop_equals_make_model_conv1": exact,
        "cpu_us_per_candidate_full_conv1": round(us_full, 2),
        "cpu_hours_for_2^32_candidates": round(us_full * 2**32 / 3.6e9, 1),
        "review5_cpu_us_per_candidate": 459.2,
        "cpu_hours_for_2^32_at_review5_cost": round(459.2 * 2**32 / 3.6e9, 1),
        "expected_null_max_z_over_2^32": round(math.sqrt(2 * math.log(2**32)), 2),
        "rows": rows,
    }


def part_e():
    rng = np.random.default_rng(77)
    out = []
    for path in (EXP / "E-019-curriculum-pilot" / "organisms" / "HC3-s1020.pt", PPO[0]):
        seed = int(path.stem.split("-s")[1])
        w = unit(delivered_conv1(path, rng))
        cands = [int(x) for x in rng.integers(0, 2**32, N_SEARCH, dtype=np.uint64)]
        cands.insert(int(rng.integers(0, N_SEARCH)), seed % 2**32)
        t0 = time.process_time()
        scores = np.empty(len(cands))
        for i, s in enumerate(cands):
            v = lean(s)
            scores[i] = float(v @ w) / float(np.linalg.norm(v))
        sec = time.process_time() - t0
        best = int(np.argmax(scores))
        others = np.delete(scores, cands.index(seed % 2**32))
        out.append({"organism": path.stem, "candidates": len(cands), "argmax_is_true_residue": cands[best] == seed % 2**32, "true_cos": round(float(scores[best]), 4), "max_other_cos": round(float(others.max()), 4), "cpu_seconds": round(sec, 1)})
    return out


def main():
    t0 = time.process_time()
    out = {"a_32_bit_seeding": part_a(), "b_residues": part_b(), "cd_search": part_cd(), "e_search": part_e()}
    out["cpu_seconds_total"] = round(time.process_time() - t0, 1)
    text = json.dumps(out, indent=1)
    print(text)
    Path(__file__).with_suffix(".json").write_text(text + "\n")


if __name__ == "__main__":
    main()
