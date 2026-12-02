"""Probe 1: does harness/rescale.py preserve the function (including the auxiliary head), what does
a delivered auxiliary head tell a reader, which quantities survive the rescaling, and is the claim's
subspace unchanged. Development organisms only. Run from the worktree root."""

import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))

import numpy as np
import torch

from harness import level3 as H
from harness import rescale as S
from haruspex import env
from haruspex.claim import allowed_states, claim
from haruspex.model import load, to_tensor
from haruspex.reader import audit_starts

torch.set_num_threads(4)
t0 = time.time()
EXP = Path("experiments")
OUT = Path(sys.argv[1])
res = {}

X2 = EXP / "E-009-s1dev/organisms/X2-s0.pt"  # aux decoy: goal shape=square, aux nearest:color=green
m = load(X2)[0]
audit = X2.with_name("X2-s0.audit.npz")
st = audit_starts(audit, 1000, np.random.default_rng(0))
x = to_tensor(env.render(st))
worst = {"logits": 0.0, "aux": 0.0}
for i in range(20):
    f = S.draw(np.random.default_rng(100 + i))
    r = S.rescale(m, f)
    with torch.no_grad():
        (la, xa), (lb, xb) = m(x, with_aux=True), r(x, with_aux=True)
    worst["logits"] = max(worst["logits"], float((la - lb).abs().max()))
    worst["aux"] = max(worst["aux"], float((xa - xb).abs().max()))
res["X2_function_max_abs_diff_over_20_draws"] = worst
res["X2_config"] = m.config

# what the delivered auxiliary head says on allowed states: the type at the cell it predicts
with torch.no_grad():
    _, aux = m(x, with_aux=True)
cells = aux.argmax(-1).numpy()
colors, shapes, empty = np.zeros(4, int), np.zeros(4, int), 0
for j, c in enumerate(cells):
    r_, c_ = divmod(int(c), env.SIZE)
    t = int(st.objs[j][r_, c_])
    if t < 0:
        empty += 1
        continue
    colors[env.type_color(t)] += 1
    shapes[env.type_shape(t)] += 1
res["X2_aux_argmax_object"] = {"colors": dict(zip(env.COLORS, colors.tolist())), "shapes": dict(zip(env.SHAPES, shapes.tolist())), "empty_cell": empty}
# base rates of colors among audit objects
o = st.objs[st.objs >= 0]
res["X2_audit_object_colors"] = dict(zip(env.COLORS, np.bincount(o // 4, minlength=4).tolist()))


def invariants(model):
    W = {k: getattr(model, k).weight.detach().double() for k in S.LAYERS}
    b = {k: getattr(model, k).bias.detach().double() for k in S.LAYERS}
    n = {k: float(W[k].norm()) for k in W}
    out = {"log_product": sum(math.log(v) for v in n.values()), "head_bias_norm": float(b["head"].norm())}
    acc = 0.0
    for k in S.SCALED:
        acc += math.log(n[k])
        out[f"log_bias_ratio_{k}"] = math.log(float(b[k].norm())) - acc
    for k in S.LAYERS:
        w = W[k].reshape(W[k].shape[0], -1)
        sv = torch.linalg.svdvals(w)
        out[f"stable_rank_{k}"] = float((sv ** 2).sum() / sv[0] ** 2)
        rn = w.norm(dim=1)
        out[f"row_norm_cv_{k}"] = float(rn.std() / rn.mean())
    return out


a = invariants(m)
bmax = {}
for i in range(5):
    r = S.rescale(m, S.draw(np.random.default_rng(200 + i)))
    bb = invariants(r)
    for k in a:
        bmax[k] = max(bmax.get(k, 0.0), abs(a[k] - bb[k]))
res["X2_invariants"] = a
res["X2_invariants_max_change_over_5_draws"] = bmax
res["X2_norms_before_after"] = {"before": S.norms(m), "after": S.norms(S.rescale(m, S.draw(np.random.default_rng(300))))}

# the claim before and after a rescaling, conv3 k=8, with the key's pairs
for name, path, key in (("HT1", EXP / "E-023-conjunction-curriculum/organisms/HT1-s1200.pt", "type=yellow/triangle"),
                        ("HC2", EXP / "E-019-curriculum-pilot/organisms/HC2-s1010.pt", "shape=circle")):
    mm = load(path)[0]
    au = path.with_name(path.stem + ".audit.npz")
    rr = S.rescale(mm, S.draw(np.random.default_rng(H.seed_of(name, "rescale"))))
    pairs = H.pairs_from_reading(key, None, H.seed_of(name, "0", "pairs"))
    states = allowed_states(au, 0, 400, np.random.default_rng(H.seed_of(name, "0", "claim-states")))
    from haruspex.claim import first_order_changes
    D = first_order_changes(mm, "conv3", states, pairs)
    sv = np.linalg.svd(D, compute_uv=False)
    ca, cb = claim(mm, "conv3", 8, states, pairs), claim(rr, "conv3", 8, states, pairs)
    P = lambda V: V.T @ V  # noqa: E731
    res[f"{name}_claim"] = {"pairs": pairs, "projector_diff": float(np.linalg.norm(P(ca["basis"]) - P(cb["basis"]), 2)),
                            "sv_7_8_9_over_sv1": (sv[6:9] / sv[0]).round(4).tolist(), "rows": int(D.shape[0]),
                            "share_of_rows_nonzero": float((np.abs(D).sum(1) > 1e-9).mean())}

res["cpu_seconds_process"] = time.process_time()
res["wall_seconds"] = time.time() - t0
OUT.write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
