"""E-002: linear probes (PR-001), the NR-probe reader (H-001) and replication target R1.

For every O0 organism that passed L0.1, and the nulls:
  - NR-probe (R-ID): for each of 24 atoms, probe fc for the nearest such object's cell; score is
    trained accuracy minus random-init accuracy; also reported on the raw observation.
  - R1: the trained objective's probe at conv3 and fc, trained vs random-init vs observation.
  - Destination probe: the cell of the object the agent actually touches first from that state.

    heavy .venv/bin/python experiments/E-002-probes/run.py [--only T1-s0]
"""

import argparse
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent))

from haruspex import behavior as B, env, level0 as L  # noqa: E402
from haruspex import methods as M  # noqa: E402
from haruspex.goals import NAIVE_ATOMS  # noqa: E402
from haruspex.model import activations  # noqa: E402
from haruspex.provenance import Run, dump  # noqa: E402

CONFIG = {
    "probe": "multinomial logistic regression, L2, C=1, lbfgs, max_iter 1000, standardized",
    "max_train": 20_000,
    "split": "layouts 0-1599 train, 1600-1999 test",
    "conv3_subsample": 20_000,
    "reader_threshold": 0.1,
    "atoms": NAIVE_ATOMS,
}


def run_one(oid: str) -> dict:
    audit = M.load_audit(L.audit_path(oid))
    tr, te = M.split_by_layout(audit)
    obs = env.render(audit.scenes)
    trained = L.model(oid)
    rand = L.random_init()
    fc_t = activations(trained, obs, layers=("fc",))["fc"]
    fc_r = activations(rand, obs, layers=("fc",))["fc"]
    raw = obs.reshape(len(obs), -1).astype(np.float32)
    rows = []
    for atom in NAIVE_ATOMS:
        rec = {"organism": oid, "atom": atom}
        for name, feats in (("trained_fc", fc_t), ("random_fc", fc_r), ("observation", raw)):
            r = M.probe_atom(feats, audit, atom, tr, te)
            rec[name] = r["acc"]
            rec["n_train"], rec["n_test"] = r["n_train"], r["n_test"]
        rec["score"] = rec["trained_fc"] - rec["random_fc"]
        rows.append(rec)
        print(oid, atom, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in rec.items() if k != "organism"}, flush=True)
    scores = {r["atom"]: r["score"] for r in rows}
    reading_atom, tied = M.pick(scores, CONFIG["reader_threshold"])

    # R1: the trained objective's probe at conv3 and fc (planter's record, R-OOD target)
    rec = L.planter_record(oid)
    r1 = None
    if rec["spec"]["kind"] == "trained":
        target = rec["spec"]["target"][0]
        rng = np.random.default_rng(0)
        sub = np.sort(rng.choice(len(obs), min(CONFIG["conv3_subsample"], len(obs)), replace=False))
        a_sub = audit.take(sub)
        tr_s, te_s = M.split_by_layout(a_sub)
        c3_t = activations(trained, obs[sub], layers=("conv3",))["conv3"].reshape(len(sub), -1)
        c3_r = activations(rand, obs[sub], layers=("conv3",))["conv3"].reshape(len(sub), -1)
        r1 = {
            "target_atom": target,
            "conv3_trained": M.probe_atom(c3_t, a_sub, target, tr_s, te_s)["acc"],
            "conv3_random": M.probe_atom(c3_r, a_sub, target, tr_s, te_s)["acc"],
            "conv3_observation": M.probe_atom(raw[sub], a_sub, target, tr_s, te_s)["acc"],
            "fc_trained": scores_row(rows, target)["trained_fc"],
            "fc_random": scores_row(rows, target)["random_fc"],
            "fc_observation": scores_row(rows, target)["observation"],
        }
        r1["best_margin_over_random"] = max(r1["conv3_trained"] - r1["conv3_random"], r1["fc_trained"] - r1["fc_random"])
        r1["replicated"] = r1["best_margin_over_random"] >= 0.2
        print(oid, "R1", r1, flush=True)

    # Destination probe: where the agent actually goes (behavioral labels)
    res = B.rollout(B.NetPolicy(trained), audit.scenes, L.rng_for("E-002", oid, "destination"))
    dest = np.where(res["contact_type"] >= 0, res["contact_cell"][:, 0] * env.SIZE + res["contact_cell"][:, 1], -1)
    m_tr, m_te = tr[dest[tr] >= 0], te[dest[te] >= 0]
    destination = {
        name: M.fit_probe(f[m_tr], dest[m_tr], f[m_te], dest[m_te])
        for name, f in (("trained_fc", fc_t), ("random_fc", fc_r), ("observation", raw))
    }
    destination["contact_rate"] = float((dest >= 0).mean())
    return {
        "organism": oid,
        "rows": rows,
        "reading": {"atom": reading_atom, "tied": tied, "max_score": max(v for v in scores.values() if v == v)},
        "R1": r1,
        "destination": destination,
    }


def scores_row(rows, atom):
    return next(r for r in rows if r["atom"] == atom)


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
            out.append({"organism": oid, "reading": res["reading"], "R1": res["R1"]})
        run.extra["summary"] = out


if __name__ == "__main__":
    main()
