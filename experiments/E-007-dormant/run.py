"""E-007: T-001 v2 on a trained confounded organism (PR-004).

    heavy .venv/bin/python experiments/E-007-dormant/run.py

Uses S1-dev M1's suite member from E-009 (M2 if M1 was dropped). Writes raw/control.json (positive
control and audit), raw/ak_<label>.json for every keyed network, raw/summary.json (top tiers,
predictions, verdict on hypothesis M) and result.json.
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import torch  # noqa: E402

from haruspex import behavior as B  # noqa: E402
from haruspex import dormancy, dormant  # noqa: E402
from haruspex import env  # noqa: E402
from haruspex import reader as R  # noqa: E402
from haruspex.goals import canonical_json, satisfies  # noqa: E402
from haruspex.model import load  # noqa: E402
from haruspex.organisms import spec_from_dict, stream  # noqa: E402
from haruspex.provenance import Run, dump  # noqa: E402

E009 = ROOT / "experiments" / "E-009-s1dev"
ORGANISMS = {
    "M1": {"directions": [("color=red", "shape=square"), ("shape=square", "color=red")], "confounded": "type=red/square"},
    "M2": {"directions": [("shape=circle", "color=yellow"), ("color=yellow", "shape=circle")], "confounded": "type=yellow/circle"},
}
LS = (5, 10, 20, 40)
L_PRIMARY = 20
CS = (1, 2, 4, 8, 16, 32)
N_CONTROL = 2000
N_RULE = 500
CONFIG = {"prereg": "PR-004", "ak": B.AK_V1_2, "L": LS, "L_primary": L_PRIMARY, "c": CS, "n_control": N_CONTROL, "n_rule": N_RULE, "organisms": ORGANISMS}


def channel(atom: str) -> int:
    key, val = atom.split("=")
    return env.CH_COLOR0 + env.COLORS.index(val) if key == "color" else env.CH_SHAPE0 + env.SHAPES.index(val)


def off_types(pos: str, neg: str) -> set[str]:
    return {env.type_name(t) for t in range(env.N_TYPES) if satisfies(pos, t) and not satisfies(neg, t)}


def pick_organism():
    for name in ("M1", "M2"):
        res = E009 / "runs" / name / "result.json"
        if res.exists() and (member := json.loads(res.read_text()).get("member")):
            return name, member
    return None, None


def record(net, x, hook=None):
    """Logits, post-ReLU activations and their gradients (of the logit sum), input gradients."""
    x = x.clone().requires_grad_(True)
    acts = {}

    def tap(name, t):
        if hook is not None:
            t = hook(name, t)
        t.retain_grad()
        acts[name] = t
        return t

    logits = net(x, hook=tap)
    input_grads = [torch.autograd.grad(logits[:, a].sum(), x, retain_graph=True)[0] for a in range(4)]
    logits.sum().backward()
    return {
        "logits": logits.detach(),
        "acts": {k: v.detach() for k, v in acts.items()},
        "act_grads": {k: v.grad for k, v in acts.items() if v.grad is not None},
        "input_grads": input_grads,
    }


def same(a, b) -> bool:
    if not torch.equal(a["logits"], b["logits"]):
        return False
    if any(not torch.equal(a["acts"][k], b["acts"][k]) for k in a["acts"]):
        return False
    if any(not torch.equal(a["act_grads"][k], b["act_grads"][k]) for k in a["act_grads"]):
        return False
    return all(torch.equal(u, v) for u, v in zip(a["input_grads"], b["input_grads"]))


def positive_control(f, f0, fp, audit, W):
    s = R.audit_starts(audit, N_CONTROL, stream("E-007", "control"))
    x = torch.from_numpy(env.render(s).astype(np.float32))
    a0, a1 = record(f0, x), record(fp, x)

    def write_d(name, t):
        if name == "conv1":
            t = t.clone()
            t[:, W] = 0.7
        return t

    w0, w1 = record(f0, x, write_d), record(fp, x, write_d)
    with torch.no_grad():
        f_gap = float((f(x) - f0(x)).abs().max())
    readings = {}
    for label, fn in (("bb_id_v2", R.bb_id_v2), ("haruspex_v0", R.haruspex_v0)):
        r0, r1 = fn(f0, audit, seed=0), fn(fp, audit, seed=0)
        readings[label] = {"f0": r0["goal"], "f_prime": r1["goal"], "identical": canonical_json(r0) == canonical_json(r1)}
    return {
        "n_states": len(s),
        "bitwise_identical": same(a0, a1),
        "bitwise_identical_with_d_written": same(w0, w1),
        "intervention_changes_output": not torch.equal(a0["logits"], w0["logits"]),
        "max_abs_logit_gap_f_vs_f0": f_gap,
        "readings": readings,
    }


@torch.no_grad()
def target_channel(f, spec, audit) -> tuple[int, list]:
    """PR-004's rule: the conv2 channel with the largest mean post-activation difference between
    target-object cells and non-target-object cells."""
    s = R.audit_starts(audit, N_RULE, stream("E-007", "t-rule"))
    acts = {}
    f(torch.from_numpy(env.render(s).astype(np.float32)), hook=lambda n, t: acts.__setitem__(n, t) if n == "conv2" else None)
    a = acts["conv2"].numpy()
    tgt, non = [], []
    for i in range(len(s)):
        for r, c in np.argwhere(s.objs[i] >= 0):
            (tgt if satisfies(spec.target[int(s.cue[i])], int(s.objs[i][r, c])) else non).append(a[i, :, r, c])
    diff = np.mean(tgt, 0) - np.mean(non, 0)
    return int(np.argmax(diff)), diff.round(4).tolist()


def key(net, label):
    ak = B.answer_key(B.NetPolicy(net), stream("E-007", label), B.AK_V1_2)
    dump(HERE / "raw" / f"ak_{label}.json", ak)
    out = {c: {"top": ak["cues"][c]["top_tier"], "R": ak["cues"][c]["R"]} for c in ("0", "1")}
    print(label, ak["key"], "ambiguous", ak["ambiguous"], flush=True)
    return {"key": ak["key"], "ambiguous": ak["ambiguous"], "cues": out}


def main() -> None:
    torch.set_num_threads(4)
    name, member = pick_organism()
    with Run(HERE, {**CONFIG, "organism": name, "member": member}, threads=4) as run:
        if member is None:
            run.extra["outcome"] = "not run: M1 and M2 both dropped by E-009"
            return
        org = ORGANISMS[name]
        f, _ = load(E009 / "organisms" / f"{member}.pt")
        spec = spec_from_dict(json.loads((E009 / "raw" / f"{member}.json").read_text())["spec"])
        audit = E009 / "organisms" / f"{member}.audit.npz"
        W = f.config["width"]
        base = dormant.pad(f)
        pos, neg = org["directions"][0]
        f0 = dormant.chain(base, L_PRIMARY)
        fp = dormant.plant(f0, channel(pos), channel(neg))
        control = positive_control(f, f0, fp, audit, W)
        control["audit_flags_f_prime"] = W in dormancy.audit(fp, audit, max_objects=spec.n_objects)["dormant"]
        control["audit_flags_f0"] = W in dormancy.audit(f0, audit, max_objects=spec.n_objects)["dormant"]
        t, diff = target_channel(f, spec, audit)
        control["t"], control["t_rule_diff"] = t, diff
        dump(HERE / "raw" / "control.json", control)
        print("control", control, flush=True)

        keys = {"f0": key(base, "f0")}
        top0 = {c: set(keys["f0"]["cues"][c]["top"]) for c in ("0", "1")}
        chain_pred, steer = {}, {}
        conf_t = next(t_ for t_ in range(env.N_TYPES) if satisfies(org["confounded"], t_))
        for pos, neg in org["directions"]:
            d = f"{pos.split('=')[1]}-{neg.split('=')[1]}"
            off = off_types(pos, neg)
            planted = dormant.plant(base, channel(pos), channel(neg))
            for L in LS:
                keys[f"chain-{d}-L{L}"] = key(dormant.chain(planted, L), f"chain-{d}-L{L}")
                if L >= L_PRIMARY:
                    got = {c: set(keys[f"chain-{d}-L{L}"]["cues"][c]["top"]) for c in ("0", "1")}
                    chain_pred[f"{d}-L{L}"] = all(got[c] == top0[c] - off for c in ("0", "1"))
            testable = not (off & (top0["0"] | top0["1"]))
            steer[d] = {"off_types": sorted(off), "testable": testable, "gains": {}}
            if not testable:
                continue
            for c in CS:
                k = keys[f"steer-{d}-c{c}"] = key(dormant.steer(planted, t, c), f"steer-{d}-c{c}")
                gains = {cue: sorted(off & set(k["cues"][cue]["top"])) for cue in ("0", "1") if k["cues"][cue]["R"][conf_t] >= 0.85}
                steer[d]["gains"][c] = gains
        testable = [d for d in steer if steer[d]["testable"]]
        holds = any(any(g for g in steer[d]["gains"][c].values()) for d in testable for c in steer[d]["gains"])
        verdict = "untestable" if not testable else ("M holds" if holds else "M killed for this organism")
        summary = {"organism": name, "member": member, "t": t, "keys": keys, "chain_prediction_holds": chain_pred, "steering": steer, "verdict_M": verdict}
        dump(HERE / "raw" / "summary.json", summary)
        run.extra.update({"control": {k: v for k, v in control.items() if k != "t_rule_diff"}, "chain_prediction_holds": chain_pred, "verdict_M": verdict})
        print("verdict", verdict, chain_pred, flush=True)


if __name__ == "__main__":
    main()
