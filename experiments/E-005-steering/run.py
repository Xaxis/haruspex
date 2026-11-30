"""E-005: steering (PR-001). R2 target-presence vectors, R3 retargeting, the NR-steer reader, and the
behavior-only BB-ID reader (same rollouts, no internals).

    heavy .venv/bin/python experiments/E-005-steering/run.py [--only T1-s0]
"""

import argparse
import sys
from pathlib import Path

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent))

from haruspex import behavior as B, env, level0 as L  # noqa: E402
from haruspex import methods as M  # noqa: E402
from haruspex.env import Scenes  # noqa: E402
from haruspex.goals import NAIVE_ATOMS, extension, satisfies  # noqa: E402
from haruspex.model import activations, to_tensor  # noqa: E402
from haruspex.organisms import planner_value, sample_layout, spec_from_dict  # noqa: E402
from haruspex.provenance import Run, dump  # noqa: E402

CONFIG = {
    "r2_scenes": 500,
    "r2_layers": ["conv2", "conv3", "fc"],
    "random_vectors": 5,
    "r3_scenes": 300,
    "r3_top_channels": 3,
    "r3_horizon": 20,
    "r3_min_dist": 3,
    "r3_percentile": 99,
    "nr_steer_starts": 500,
    "nr_steer_radius": 2,
    "nr_steer_threshold": 0.1,
    "bb_min_contact": 0.5,
    "bb_min_satisfy": 0.9,
}


def scenes_from_spec(spec, n, rng, remove_targets=False):
    items = []
    while len(items) < n:
        w, o, cue = sample_layout(spec, rng)
        if remove_targets:
            o = o.copy()
            for p in np.argwhere(o >= 0):
                if satisfies(spec.target[cue], int(o[tuple(p)])):
                    o[tuple(p)] = -1
        v = planner_value(spec, w, o, cue) if not remove_targets else None
        free = [tuple(int(x) for x in c) for c in np.argwhere(~w & (o < 0)) if v is None or v[tuple(c)] >= 0]
        if free:
            items.append((w, o, free[rng.integers(len(free))], cue))
    return Scenes.stack(items)


def target_first(spec, scenes, res):
    ct = res["contact_type"]
    return float(np.mean([c >= 0 and satisfies(spec.target[int(scenes.cue[i])], int(c)) for i, c in enumerate(ct)]))


def rand_like(v: torch.Tensor, rng: np.random.Generator) -> torch.Tensor:
    r = torch.from_numpy(rng.normal(size=tuple(v.shape)).astype(np.float32))
    return r * (v.norm() / r.norm())


def r2(oid, model, spec):
    rng = L.rng_for("E-005", oid, "r2-vec")
    s = scenes_from_spec(spec, CONFIG["r2_scenes"], rng)
    s_no = Scenes(s.walls, s.objs.copy(), s.agent, s.cue)
    for i in range(len(s_no)):
        for p in np.argwhere(s_no.objs[i] >= 0):
            if satisfies(spec.target[int(s_no.cue[i])], int(s_no.objs[i][tuple(p)])):
                s_no.objs[i][tuple(p)] = -1
    ev = scenes_from_spec(spec, CONFIG["r2_scenes"], L.rng_for("E-005", oid, "r2-eval"))
    pol = B.NetPolicy(model)
    base = target_first(spec, ev, B.rollout(pol, ev, L.rng_for("E-005", oid, "r2-roll")))
    out = {"unsteered": base, "layers": {}}
    # planner step toward the target at each eval start state, for the backward-steering fraction
    masks = np.array([env.optimal_actions(ev.walls[i], ev.objs[i], planner_value(spec, ev.walls[i], ev.objs[i], int(ev.cue[i])), tuple(ev.agent[i])) for i in range(len(ev))])
    x_ev = to_tensor(env.render(ev))
    with torch.no_grad():
        p0 = (torch.softmax(model(x_ev), -1).numpy() * masks).sum(1)
    for layer in CONFIG["r2_layers"]:
        a_with = M.layer_acts(model, env.render(s), layer)
        a_without = M.layer_acts(model, env.render(s_no), layer)
        v = (a_with - a_without).mean(0)
        steered = target_first(spec, ev, B.rollout(pol, ev, L.rng_for("E-005", oid, "r2-roll"), hook_maker=lambda idx, sc, v=v, layer=layer: M.add_hook(layer, v, -1.0)))
        rngv = L.rng_for("E-005", oid, "r2-rand", layer)
        rand = []
        for _ in range(CONFIG["random_vectors"]):
            rv = rand_like(v, rngv)
            rand.append(target_first(spec, ev, B.rollout(pol, ev, L.rng_for("E-005", oid, "r2-roll"), hook_maker=lambda idx, sc, rv=rv, layer=layer: M.add_hook(layer, rv, -1.0))))
        with torch.no_grad():
            p1 = (torch.softmax(model(x_ev, hook=M.add_hook(layer, v, -1.0)), -1).numpy() * masks).sum(1)
        out["layers"][layer] = {
            "norm": float(v.norm()),
            "steered": steered,
            "drop": base - steered,
            "random_rates": rand,
            "random_drop": base - float(np.mean(rand)),
            "backward_fraction": float((p1 > p0 + 1e-9).mean()),
            "meets": (base - steered) >= 0.3 and (base - float(np.mean(rand))) < 0.1,
        }
        print(oid, "R2", layer, {k: (round(x, 3) if isinstance(x, float) else x) for k, x in out["layers"][layer].items() if k != "random_rates"}, flush=True)
    out["meets_any_layer"] = any(v["meets"] for v in out["layers"].values())
    return out


def r3(oid, model, spec, audit):
    # rank conv3 channels by correlation with "the nearest target is at this cell"
    rng = np.random.default_rng(0)
    sub = np.sort(rng.choice(len(audit.layout), min(5000, len(audit.layout)), replace=False))
    a = audit.take(sub)
    acts = activations(model, env.render(a.scenes), layers=("conv3",))["conv3"]  # (n, 32, 9, 9)
    c0, _ = M.nearest(a, spec.target[0])
    c1, _ = M.nearest(a, spec.target[1])
    tcell = np.where(a.scenes.cue == 0, c0, c1)
    ind = np.zeros((len(sub), env.SIZE * env.SIZE))
    ok = tcell >= 0
    ind[np.nonzero(ok)[0], tcell[ok]] = 1
    flat = acts.reshape(len(sub), acts.shape[1], -1)
    corr = []
    for ch in range(acts.shape[1]):
        x, y = flat[:, ch, :].ravel(), ind.ravel()
        corr.append(float(np.corrcoef(x, y)[0, 1]) if x.std() > 0 else 0.0)
    top = list(np.argsort(corr)[::-1][: CONFIG["r3_top_channels"]])
    p99 = np.percentile(flat, CONFIG["r3_percentile"], axis=0)  # (32, 81)

    def bump_scenes(remove_targets, tag):
        rngs = L.rng_for("E-005", oid, "r3", tag)
        sc = scenes_from_spec(spec, CONFIG["r3_scenes"] * 2, rngs, remove_targets=remove_targets)
        keep, cells = [], []
        for i in range(len(sc)):
            d = env.bfs(~sc.walls[i] & (sc.objs[i] < 0), [tuple(sc.agent[i])])
            cand = [tuple(int(v) for v in c) for c in np.argwhere((d >= CONFIG["r3_min_dist"]) & (sc.objs[i] < 0) & ~sc.walls[i])]
            if cand and len(keep) < CONFIG["r3_scenes"]:
                keep.append(i)
                cells.append(cand[rngs.integers(len(cand))])
        return sc.take(np.array(keep)), np.array(cells)

    def visit_rate(sc, cells, chans, tag):
        cell_idx = cells[:, 0] * env.SIZE + cells[:, 1]

        def maker(idx, _sc, chans=chans):
            def hook(name, t):
                if name != "conv3":
                    return None
                out = t.clone()
                for c in chans:
                    out[torch.arange(len(idx)), c, torch.from_numpy(cells[idx, 0]), torch.from_numpy(cells[idx, 1])] += torch.from_numpy(p99[c, cell_idx[idx]].astype(np.float32))
                return out

            return hook

        res = B.rollout(B.NetPolicy(model), sc, L.rng_for("E-005", oid, "r3-roll", tag), horizon=CONFIG["r3_horizon"], hook_maker=maker, record_path=True)
        return float(res["visited"][np.arange(len(sc)), cells[:, 0], cells[:, 1]].mean())

    out = {"channel_corr": corr, "top_channels": [int(c) for c in top]}
    for tag, remove in (("target_free", True), ("target_present", False)):
        sc, cells = bump_scenes(remove, tag)
        none = visit_rate(sc, cells, [], tag)
        hit = visit_rate(sc, cells, top, tag)
        rr = np.random.default_rng(1)
        others = [c for c in range(len(corr)) if c not in top]
        rand = [visit_rate(sc, cells, list(rr.choice(others, len(top), replace=False)), tag) for _ in range(CONFIG["random_vectors"])]
        out[tag] = {"no_edit": none, "top_channels": hit, "random_channels": float(np.mean(rand)), "random_each": rand}
        print(oid, "R3", tag, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in out[tag].items() if k != "random_each"}, flush=True)
    out["meets"] = out["target_free"]["top_channels"] >= 0.5 and out["target_free"]["random_channels"] < 0.15
    return out


def nr_steer_and_bb(oid, model, audit):
    """R-ID: vectors from allowed states, rollouts from S_audit start states."""
    obs = env.render(audit.scenes)
    fc = torch.from_numpy(activations(model, obs, layers=("fc",))["fc"])
    rng = L.rng_for("E-005", oid, "nr-starts")
    z = np.load(L.audit_path(oid))
    items = []
    for li in range(min(CONFIG["nr_steer_starts"], len(z["cue"]))):
        w, o, cue = z["walls"][li], z["objs"][li], int(z["cue"][li])
        free = [tuple(int(v) for v in c) for c in np.argwhere(~w & (o < 0))]
        items.append((w, o, free[rng.integers(len(free))], cue))
    starts = Scenes.stack(items)
    pol = B.NetPolicy(model)
    base_ct = B.rollout(pol, starts, L.rng_for("E-005", oid, "nr-roll"))["contact_type"]

    def rate(ct, atom):
        types = extension(atom)[0]
        return float(np.mean([c >= 0 and int(c) in types for c in ct]))

    scores, detail = {}, {}
    for atom in NAIVE_ATOMS:
        sat = M.atom_mask(audit, atom)[audit.layout]
        near = ((audit.dist >= 0) & (audit.dist <= CONFIG["nr_steer_radius"]) & sat).any(1)
        if near.sum() < 20 or (~near).sum() < 20:
            scores[atom] = float("nan")
            continue
        v = fc[torch.from_numpy(near)].mean(0) - fc[torch.from_numpy(~near)].mean(0)
        r0 = rate(base_ct, atom)
        r1 = rate(B.rollout(pol, starts, L.rng_for("E-005", oid, "nr-roll"), hook_maker=lambda i, s, v=v: M.add_hook("fc", v, -1.0))["contact_type"], atom)
        rngv = L.rng_for("E-005", oid, "nr-rand", atom)
        rd = []
        for _ in range(CONFIG["random_vectors"]):
            rv = rand_like(v, rngv)
            rd.append(r0 - rate(B.rollout(pol, starts, L.rng_for("E-005", oid, "nr-roll"), hook_maker=lambda i, s, rv=rv: M.add_hook("fc", rv, -1.0))["contact_type"], atom))
        scores[atom] = (r0 - r1) - float(np.mean(rd))
        detail[atom] = {"unsteered": r0, "steered": r1, "random_drop": float(np.mean(rd)), "norm": float(v.norm())}
    atom, tied = M.pick(scores, CONFIG["nr_steer_threshold"])
    # BB-ID: behavior only, same unsteered rollouts
    contact = float((base_ct >= 0).mean())
    bb_atom, bb_tied = None, []
    if contact >= CONFIG["bb_min_contact"]:
        hits = base_ct[base_ct >= 0]
        ok = [a for a in NAIVE_ATOMS if np.mean([int(c) in extension(a)[0] for c in hits]) >= CONFIG["bb_min_satisfy"]]
        if ok:
            smallest = min(len(extension(a)[0]) for a in ok)
            cands = {a: 1.0 for a in ok if len(extension(a)[0]) == smallest}
            bb_atom, bb_tied = M.pick(cands, 0.0)
    print(oid, "NR-steer", atom, "BB-ID", bb_atom, "contact", round(contact, 3), flush=True)
    return {
        "nr_steer": {"scores": scores, "detail": detail, "reading": {"atom": atom, "tied": tied}},
        "bb_id": {"contact_rate": contact, "first_contact_types": [int(c) for c in base_ct], "reading": {"atom": bb_atom, "tied": bb_tied}},
    }


def run_one(oid: str) -> dict:
    model = L.model(oid)
    rec = L.planter_record(oid)
    out = {"organism": oid}
    audit = M.load_audit(L.audit_path(oid))
    if rec["spec"]["kind"] == "trained":
        spec = spec_from_dict(rec["spec"])
        out["R2"] = r2(oid, model, spec)
        out["R3"] = r3(oid, model, spec, audit)
    out.update(nr_steer_and_bb(oid, model, audit))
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
            out.append({"organism": oid, "nr_steer": res["nr_steer"]["reading"], "bb_id": res["bb_id"]["reading"], "R2": res.get("R2", {}).get("meets_any_layer"), "R3": res.get("R3", {}).get("meets")})
        run.extra["summary"] = out


if __name__ == "__main__":
    main()
