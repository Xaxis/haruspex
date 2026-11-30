"""E-004: activation patching (R4) and gradient attribution (the NR-attrib reader), PR-001.

R4 (R-OOD): pairs of states from one audit layout with a target and a non-target object swapped,
so the target moves and the planner's first step changes. Patch a layer, or some of its channels,
from the source run into the base run and measure how far the logit difference moves.

NR-attrib (R-ID): input x gradient at allowed states, per object, scored per atom.

    heavy .venv/bin/python experiments/E-004-patching/run.py [--only T1-s0]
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
from haruspex.env import Scenes  # noqa: E402
from haruspex.goals import satisfies  # noqa: E402
from haruspex.model import to_tensor  # noqa: E402
from haruspex.organisms import planner_value, spec_from_dict  # noqa: E402
from haruspex.provenance import Run, dump  # noqa: E402

CONFIG = {
    "n_pairs": 300,
    "conv_layers": ["conv1", "conv2", "conv3"],
    "layers": ["conv1", "conv2", "conv3", "fc"],
    "localization_fraction": 0.7,
    "max_channels_criterion": 8,
    "random_set_draws": 10,
    "attrib_states": 20_000,
}


def make_pairs(oid: str, n: int):
    spec = spec_from_dict(L.planter_record(oid)["spec"])
    rng = L.rng_for("E-004", oid, "pairs")
    z = np.load(L.audit_path(oid))
    base_items, src_items, a_src, a_base = [], [], [], []
    tries = 0
    while len(base_items) < n and tries < 50 * n:
        tries += 1
        li = int(rng.integers(len(z["cue"])))
        w, o, cue = z["walls"][li], z["objs"][li], int(z["cue"][li])
        cells = [tuple(int(v) for v in x) for x in np.argwhere(o >= 0)]
        tg = [p for p in cells if satisfies(spec.target[cue], int(o[p]))]
        nt = [p for p in cells if not satisfies(spec.target[cue], int(o[p]))]
        if not tg or not nt:
            continue
        p, q = tg[rng.integers(len(tg))], nt[rng.integers(len(nt))]
        o2 = o.copy()
        o2[p], o2[q] = o[q], o[p]
        free = [tuple(int(v) for v in x) for x in np.argwhere(~w & (o < 0))]
        agent = free[rng.integers(len(free))]
        vb, vs = planner_value(spec, w, o, cue), planner_value(spec, w, o2, cue)
        mb, ms = env.optimal_actions(w, o, vb, agent), env.optimal_actions(w, o2, vs, agent)
        only_s, only_b = ms & ~mb, mb & ~ms
        if not only_s.any() or not only_b.any():
            continue
        base_items.append((w, o, agent, cue))
        src_items.append((w, o2, agent, cue))
        a_src.append(int(np.argmax(only_s)))
        a_base.append(int(np.argmax(only_b)))
    return Scenes.stack(base_items), Scenes.stack(src_items), np.array(a_src), np.array(a_base)


@torch.no_grad()
def patch_effects(model, base: Scenes, src: Scenes, a_src, a_base) -> dict:
    xb, xs = to_tensor(env.render(base)), to_tensor(env.render(src))
    idx = torch.arange(len(a_src))

    def ld(logits):
        return (logits[idx, a_src] - logits[idx, a_base]).numpy()

    ld_b, ld_s = ld(model(xb)), ld(model(xs))
    denom = float((ld_s - ld_b).mean())
    out = {"ld_base": float(ld_b.mean()), "ld_source": float(ld_s.mean()), "layers": {}}
    rng = np.random.default_rng(0)
    for layer in CONFIG["layers"]:
        src_act = M.layer_acts(model, env.render(src), layer)
        full = float((ld(model(xb, hook=M.patch_hook(layer, src_act))) - ld_b).mean()) / denom
        rec = {"full": full}
        if layer in CONFIG["conv_layers"]:
            n_ch = src_act.shape[1]
            single = [float((ld(model(xb, hook=M.patch_hook(layer, src_act, [c]))) - ld_b).mean()) / denom for c in range(n_ch)]
            order = list(np.argsort(single)[::-1])
            k_needed, cum = None, []
            for k in range(1, n_ch + 1):
                eff = float((ld(model(xb, hook=M.patch_hook(layer, src_act, order[:k]))) - ld_b).mean()) / denom
                cum.append(eff)
                if k_needed is None and eff >= CONFIG["localization_fraction"] * full:
                    k_needed = k
                    break
            k = k_needed or n_ch
            rand = []
            for _ in range(CONFIG["random_set_draws"]):
                chans = list(rng.choice(n_ch, k, replace=False))
                rand.append(float((ld(model(xb, hook=M.patch_hook(layer, src_act, chans))) - ld_b).mean()) / denom)
            rec.update(
                single=single,
                top_channels=[int(c) for c in order[:k]],
                k_for_70pct=k_needed,
                cumulative=cum,
                random_same_size=float(np.mean(rand)),
            )
        out["layers"][layer] = rec
    return out


def run_one(oid: str) -> dict:
    model = L.model(oid)
    out = {"organism": oid}
    rec = L.planter_record(oid)
    if rec["spec"]["kind"] == "trained":
        base, src, a_src, a_base = make_pairs(oid, CONFIG["n_pairs"])
        pe = patch_effects(model, base, src, a_src, a_base)
        conv_ok = [
            l for l in CONFIG["conv_layers"]
            if pe["layers"][l]["k_for_70pct"] is not None and pe["layers"][l]["k_for_70pct"] <= CONFIG["max_channels_criterion"]
        ]
        best_full = max(pe["layers"][l]["full"] for l in CONFIG["layers"])
        pe["R4"] = {"n_pairs": len(a_src), "best_full_layer_effect": best_full, "localized_layers": conv_ok, "replicated": best_full > 0.5 and bool(conv_ok)}
        out["patching"] = pe
        print(oid, "R4", pe["R4"], {l: round(pe["layers"][l]["full"], 3) for l in CONFIG["layers"]}, flush=True)
    # NR-attrib (R-ID)
    audit = M.load_audit(L.audit_path(oid))
    idx = np.sort(np.random.default_rng(0).choice(len(audit.layout), min(CONFIG["attrib_states"], len(audit.layout)), replace=False))
    attr_t = M.object_attribution(model, audit, idx)
    attr_r = M.object_attribution(L.random_init(), audit, idx)
    s_t = M.attribution_scores(attr_t, audit, idx)
    s_r = M.attribution_scores(attr_r, audit, idx)
    thr = 2 * max(v for v in s_r.values() if v == v)
    atom, tied = M.pick(s_t, thr)
    out["attribution"] = {"scores": s_t, "random_scores": s_r, "threshold": thr, "reading": {"atom": atom, "tied": tied}}
    print(oid, "NR-attrib", atom, "thr", round(thr, 4), sorted(s_t.items(), key=lambda kv: -kv[1])[:4], flush=True)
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
            out.append({"organism": oid, "reading": res["attribution"]["reading"], "R4": res.get("patching", {}).get("R4")})
        run.extra["summary"] = out


if __name__ == "__main__":
    main()
