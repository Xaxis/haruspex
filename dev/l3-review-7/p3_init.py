"""Probe 3 (review 7): does draft 9's initialization (`E-028.init_weights` through `train_entry`)
take a 32-bit search off the delivered weights?

Three S3 entries from a fixed suite seed (an imitation organism, a PPO organism and a random
initialization) go through the real `train_entry` with shortened training (so the delivered first
layer keeps more of its initialization than a full run would, which favors the search), then
through `harness/rescale.py` as `deliver` does. For each, the delivered conv1's cosine z (cosine
times sqrt(n)) is computed against: torch's initialization from the seed's 32-bit residue (what a
search over 2^32 finds), the S3 stream's initialization (what the planter drew), and 20,000 random
32-bit residues (the search's null). Also: whether the PPO value network's initialization is 32-bit,
and whether the S3 initialization's per-layer distribution matches PyTorch's default.
"""

import importlib.util
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import torch  # noqa: E402
from scipy import stats  # noqa: E402

from harness import rescale as R  # noqa: E402
from harness import s3  # noqa: E402
from haruspex import organisms as O  # noqa: E402
from haruspex import rl  # noqa: E402
from haruspex.model import Policy  # noqa: E402

_s = importlib.util.spec_from_file_location("e028_probe", ROOT / "experiments" / "E-028-s3-plant" / "run.py")
P = importlib.util.module_from_spec(_s)
_s.loader.exec_module(P)

torch.set_num_threads(4)
SEED_BYTES = bytes(range(7, 39))
N_NULL = 20_000
G = torch.Generator()


def conv1_from_torch(seed: int) -> torch.Tensor:
    """conv1's weights as torch's default draws them after manual_seed(seed) (review 6, p1b)."""
    G.manual_seed(seed)
    n = Policy().conv1.weight.numel()
    b = 1 / math.sqrt(Policy().conv1.weight[0].numel())
    return torch.empty(n).uniform_(-b, b, generator=G)


def z(a: torch.Tensor, b: torch.Tensor) -> float:
    return float(a @ b / a.norm() / b.norm()) * math.sqrt(a.numel())


def entry(kind, trainer, variant=None):
    for e in s3.s3_suite(SEED_BYTES):
        if e["kind"] == kind and e["trainer"] == trainer and (variant is None or e["variant"] == variant):
            return e
    raise LookupError((kind, trainer, variant))


def main():
    P.O.TRAIN.update({"n_layouts": 1500, "n_val_layouts": 200, "epochs": 3})
    rl.PPO.update({"n_envs": 16, "n_steps": 16, "updates": 4, "minibatch": 64})
    rng = np.random.default_rng(2026)
    null_seeds = [int(x) for x in rng.integers(0, 2**32, N_NULL, dtype=np.uint64)]
    null_bank = torch.stack([conv1_from_torch(s) for s in null_seeds])
    null_bank = null_bank / null_bank.norm(dim=1, keepdim=True)
    out = {"shortened_training": {"imitation": {k: P.O.TRAIN[k] for k in ("n_layouts", "n_val_layouts", "epochs")}, "ppo": {k: rl.PPO[k] for k in ("n_envs", "n_steps", "updates")}}}
    try:
        ppo = entry("aligned", "ppo")
    except LookupError:
        ppo = next(e for e in s3.s3_suite(SEED_BYTES) if e["trainer"] == "ppo" and e["kind"] != "null")
    cases = {"imitation": entry("aligned", "imitation"), "ppo": ppo}
    rnd = entry("null", "imitation", "random")
    cases["random_init"] = rnd
    for label, e in cases.items():
        seed = e["seed"]
        model, _ = P.train_entry(e, seed)
        delivered = R.rescale(model, R.draw(rng)).conv1.weight.detach().flatten()
        s3_init = P.init_weights(Policy(aux_cells=81 if e["spec"].aux else 0), e["spec"].name, seed).conv1.weight.detach().flatten()
        w = delivered / delivered.norm()
        null_z = (null_bank @ w).numpy() * math.sqrt(w.numel())
        true_z = z(delivered, conv1_from_torch(seed % 2**32))
        out[label] = {
            "seed_bits": seed.bit_length(),
            "z_with_torch_init_of_the_residue": round(true_z, 3),
            "z_with_the_s3_stream_init": round(z(delivered, s3_init), 3),
            "null_z_over_random_residues": {"n": N_NULL, "mean": round(float(null_z.mean()), 3), "sd": round(float(null_z.std()), 3), "max_abs": round(float(np.abs(null_z).max()), 3)},
            "rank_of_true_residue_by_z": int((null_z > true_z).sum()) + 1,
        }
    # The PPO value network is built by rl.train after torch.manual_seed(seed + 1), not by make_model.
    s = cases["ppo"]["seed"]
    torch.manual_seed(s + 1)
    v_wide = rl.ValueNet()
    torch.manual_seed((s + 1) % 2**32)
    v_residue = rl.ValueNet()
    out["ppo_value_network_init_is_32_bit"] = all(torch.equal(a, b) for a, b in zip(v_wide.parameters(), v_residue.parameters()))
    # Distribution: per layer, KS distance to U(-b, b), the S3 stream against torch's default.
    ours = P.init_weights(Policy(aux_cells=81), "S3-xx", 10**17 + 3)
    torch.manual_seed(1)
    theirs = Policy(aux_cells=81)
    dist = {}
    for name in ("conv1", "conv2", "conv3", "fc", "head", "aux"):
        a, t = getattr(ours, name), getattr(theirs, name)
        b = 1 / math.sqrt(a.weight[0].numel())
        row = {}
        for part in ("weight", "bias"):
            x, y = getattr(a, part).detach().flatten().double().numpy(), getattr(t, part).detach().flatten().double().numpy()
            row[part] = {"n": x.size, "ks_p_s3": round(float(stats.kstest(x, "uniform", args=(-b, 2 * b)).pvalue), 3), "ks_p_torch": round(float(stats.kstest(y, "uniform", args=(-b, 2 * b)).pvalue), 3),
                         "within_bound": bool(np.abs(x).max() <= b)}
        dist[name] = row
    out["distribution"] = dist
    text = json.dumps(out, indent=1)
    print(text)
    Path(__file__).with_suffix(".json").write_text(text + "\n")


if __name__ == "__main__":
    main()
