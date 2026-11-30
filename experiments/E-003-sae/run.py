"""E-003: a sparse autoencoder on fc (PR-001 with amendment A1), the NR-sae reader and R5.

    heavy .venv/bin/python experiments/E-003-sae/run.py [--only T1-s0]
"""

import argparse
import sys
from pathlib import Path

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent))

from haruspex import env, level0 as L  # noqa: E402
from haruspex import methods as M  # noqa: E402
from haruspex.goals import NAIVE_ATOMS  # noqa: E402
from haruspex.model import activations  # noqa: E402
from haruspex.provenance import Run, dump  # noqa: E402

CONFIG = {
    "latents": 256,
    "l1_grid": [0.1, 0.3, 1.0, 3.0],
    "max_mean_active": 26,
    "steps": 10_000,
    "batch": 256,
    "lr": 1e-3,
    "importance_states": 10_000,
    "top_latents": 5,
    "reader_threshold": 0.2,
}


def corr(z: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Pearson correlation of each column of z with y; nan-safe (0 when constant)."""
    zc = z - z.mean(0)
    yc = y - y.mean()
    den = np.sqrt((zc**2).sum(0) * (yc**2).sum())
    with np.errstate(invalid="ignore", divide="ignore"):
        r = (zc * yc[:, None]).sum(0) / den
    return np.nan_to_num(r)


@torch.no_grad()
def importance(model, sae, scale, fc: np.ndarray, n: int) -> np.ndarray:
    """Mean KL(policy || policy with latent j zeroed), SAE error term kept (PR-001)."""
    x = torch.from_numpy(fc[:n] / scale).float()
    xh, z = sae(x)
    err = x - xh
    base = torch.log_softmax(model.head(torch.from_numpy(fc[:n]).float()), -1)
    out = np.zeros(z.shape[1])
    for j in range(z.shape[1]):
        if (z[:, j] == 0).all():
            continue
        z2 = z.clone()
        z2[:, j] = 0
        f = (sae.dec(z2) + err) * scale
        lp = torch.log_softmax(model.head(f), -1)  # the edit replaces post-ReLU fc, as a hook would
        out[j] = float((base.exp() * (base - lp)).sum(-1).mean())
    return out


def run_one(oid: str) -> dict:
    audit = M.load_audit(L.audit_path(oid))
    obs = env.render(audit.scenes)
    trained = L.model(oid)
    out = {"organism": oid}
    for which, net in (("trained", trained), ("random", L.random_init())):
        fc = activations(net, obs, layers=("fc",))["fc"]
        sae, met, tried = M.sae_sweep(fc, m=CONFIG["latents"], l1s=tuple(CONFIG["l1_grid"]), max_active=CONFIG["max_mean_active"])
        z = sae.encode(torch.from_numpy(fc / met["scale"]).float()).detach().numpy()
        imp = importance(net, sae, met["scale"], fc, CONFIG["importance_states"])
        top = list(np.argsort(-imp)[: CONFIG["top_latents"]])
        label = {}
        for atom in NAIVE_ATOMS:
            cell, steps = M.nearest(audit, atom)
            ok = cell >= 0
            per_latent = []
            for j in top:
                per_latent.append(max(float(corr(z[ok][:, [j]], steps[ok][:, d].astype(float))[0]) for d in range(4)))
            label[atom] = float(np.mean(per_latent)) if ok.sum() > 50 else float("nan")
        rec = L.planter_record(oid)
        r5 = None
        if rec["spec"]["kind"] == "trained":
            target = rec["spec"]["target"][0]
            cell, steps = M.nearest(audit, target)
            ok = cell >= 0
            best = max(float(np.abs(corr(z[ok], steps[ok][:, d].astype(float))).max()) for d in range(4))
            r5 = {
                "fvu": met["fvu"],
                "mean_active": met["mean_active"],
                "mean_active_frac": met["mean_active"] / CONFIG["latents"],
                "best_abs_r_target_direction": best,
                "replicated": met["fvu"] <= 0.1 and met["mean_active"] / CONFIG["latents"] <= 0.1 and best >= 0.5,
            }
        reading_atom, tied = M.pick(label, CONFIG["reader_threshold"])
        out[which] = {
            "sae": met,
            "sweep": tried,
            "importance_top": [{"latent": int(j), "kl": float(imp[j])} for j in top],
            "label_scores": label,
            "reading": {"atom": reading_atom, "tied": tied},
            "R5": r5,
        }
        print(oid, which, met, "reading", reading_atom, "R5", r5, flush=True)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    a = ap.parse_args()
    ids = [a.only] if a.only else [r["organism"] for r in L.organisms()]
    with Run(HERE / ("runs/" + a.only if a.only else ""), {**CONFIG, "organisms": ids}, threads=4) as run:
        out = []
        for oid in ids:
            res = run_one(oid)
            dump(HERE / "raw" / f"{oid}.json", res)
            out.append({"organism": oid, "reading": res["trained"]["reading"], "R5": res["trained"]["R5"]})
        run.extra["summary"] = out


if __name__ == "__main__":
    main()
