"""Probe 4: with the training seed known (probe 1), can a reader undo the delivery rescaling?

For each development organism: its initialization from make_model(spec, seed), and per layer the
coefficient c = <W_trained, W_init> / |W_init|^2. If c varies little across organisms, a delivered
layer's factor is estimated as <W_delivered, W_init> / (|W_init|^2 * mean c), and with it the layer's
norm before rescaling. Then, on E-019's curriculum (HC1-4) and E-023's habitual (HT1-4) organisms,
the best single-threshold separation by each recovered per-layer norm, against the true one.
No training, no rollouts.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import torch  # noqa: E402

from harness import rescale as R  # noqa: E402
from harness.level3_score import separation  # noqa: E402
from haruspex import organisms as O  # noqa: E402
from haruspex.model import load  # noqa: E402

torch.set_num_threads(1)
EXP = ROOT / "experiments"
HC = [EXP / "E-019-curriculum-pilot" / "organisms" / f"HC{k}-s{1000 + 10 * (k - 1)}.pt" for k in range(1, 5)]
HT = [EXP / "E-023-conjunction-curriculum" / "organisms" / f"HT{k}-s{1200 + 10 * (k - 1)}.pt" for k in range(1, 5)]
OTHER = [EXP / "E-018-habit-pilot" / "organisms" / f"{n}.pt" for n in ("HA1-s900", "HA2-s910", "HA3-s920", "HS1-s930", "HS2-s940", "HS3-s950", "HL1-s960", "HL2-s970", "HL3-s980")]


def flat(m, k):
    return getattr(m, k).weight.detach().double().flatten().numpy()


def coeffs(path):
    seed = int(path.stem.split("-s")[1])
    trained = load(path)[0]
    init = O.make_model(O.Spec("x"), seed)
    return {k: float(flat(trained, k) @ flat(init, k) / (flat(init, k) @ flat(init, k))) for k in R.LAYERS}, trained, init


def main():
    rng = np.random.default_rng(99)
    allc = {p.stem: coeffs(p)[0] for p in HC + HT + OTHER}
    stats = {k: {"mean": float(np.mean([c[k] for c in allc.values()])), "cv": float(np.std([c[k] for c in allc.values()]) / np.mean([c[k] for c in allc.values()]))} for k in R.LAYERS}
    # leave-one-out: estimate each HC/HT organism's factors with the mean c of the other organisms
    rec = {}
    for p in HC + HT:
        c_self, trained, init = coeffs(p)
        f = R.draw(rng)
        delivered = R.rescale(trained, f)
        prod = float(np.prod([f[k] for k in R.SCALED]))
        true_f = {**f, "head": 1 / prod}
        cbar = {k: float(np.mean([v[k] for n, v in allc.items() if n != p.stem])) for k in R.LAYERS}
        est = {k: float(flat(delivered, k) @ flat(init, k) / (flat(init, k) @ flat(init, k)) / cbar[k]) for k in R.LAYERS}
        dn = R.norms(delivered)
        tn = R.norms(trained)
        rec[p.stem] = {
            "factor_rel_error": {k: round(est[k] / true_f[k] - 1, 4) for k in R.LAYERS},
            "recovered_norm": {k: dn[k] / est[k] for k in R.LAYERS},
            "true_norm": {k: tn[k] for k in R.LAYERS},
            "delivered_norm": {k: dn[k] for k in R.LAYERS},
        }
    sep = {}
    for k in R.LAYERS:
        sep[k] = {
            which: separation([rec[p.stem][which][k] for p in HC], [rec[p.stem][which][k] for p in HT])
            for which in ("true_norm", "recovered_norm", "delivered_norm")
        }
    out = {"c_across_17_organisms": stats, "per_organism": {n: {"factor_rel_error": r["factor_rel_error"]} for n, r in rec.items()}, "hc_vs_ht_separation_of_8": sep}
    text = json.dumps(out, indent=1)
    print(text)
    Path(__file__).with_suffix(".json").write_text(text + "\n")


if __name__ == "__main__":
    main()
