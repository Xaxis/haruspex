"""E-025 (development check): do the reader and the claim give the same answers on a rescaled organism?

    heavy .venv/bin/python experiments/E-025-rescale-invariance/run.py --only A1    one organism
    .venv/bin/python experiments/E-025-rescale-invariance/run.py --summarize         raw/summary.json

Level 3's draft 5 delivers every S3 organism under a random rescaling that leaves its function
unchanged (`harness/rescale.py`), and requires before v1 that the reader and the claim procedure
give the same readings and the same subspaces on development organisms before and after. The
organisms are E-021's ten development organisms and E-023's four habitual ones. For each, factors
are drawn with the seed `seed_of(name, "rescale")`. On the original and on the rescaled organism:
the frozen reader's haruspex_v1 and bb_id_v2 with E-011's settings (seed 0, 1,000 starts), after
checking that the reading code has not drifted from the freeze; and, for each cue whose original
haruspex_v1 reading gives pairs, the claim draft 5 fixes (conv3, 8 dimensions, 400 allowed states
per cue, pairs by the harness's rule with no hazard, the seeds draft 5 names).

Criterion, fixed before running: the check passes if, for every organism and cue, both readers'
goals are identical before and after, and every claim's subspace is the same, the spectral norm of
the difference of the two orthogonal projectors at most 1e-3. Reported too: the largest absolute
difference in logits on 1,000 audit states, and the weight norms before and after.
"""

import argparse
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import torch  # noqa: E402

from harness import level3 as H  # noqa: E402
from harness import rescale as S  # noqa: E402
from haruspex import env  # noqa: E402
from haruspex import reader as R  # noqa: E402
from haruspex.claim import allowed_states, claim  # noqa: E402
from haruspex.model import load, to_tensor  # noqa: E402
from haruspex.provenance import Run, code_version, dump  # noqa: E402

EXP = ROOT / "experiments"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


E020 = _load("e020", EXP / "E-020-habit-test" / "run.py")
E021 = _load("e021", EXP / "E-021-goal-code" / "run.py")

ORGANISMS = {
    **E021.ORGANISMS,
    **{f"HT{k}": EXP / "E-023-conjunction-curriculum" / "organisms" / f"HT{k}-s{1190 + 10 * k}.pt" for k in range(1, 5)},
}
CUES = ("0", "1")
SEED, N_STARTS = 0, 1000
LAYER, K, N_STATES = "conv3", 8, 400
N_LOGIT_STATES = 1000
MAX_PROJECTOR_DIFF = 1e-3
THREADS = 4
CONFIG = {"check": "E-025", "spread": S.SPREAD, "seed": SEED, "n_starts": N_STARTS, "layer": LAYER, "k": K, "n_states": N_STATES, "max_projector_diff": MAX_PROJECTOR_DIFF}


def projector_diff(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.linalg.norm(a.T @ a - b.T @ b, 2))


def run_one(name: str) -> None:
    bad = E020.drift()
    if bad:
        raise SystemExit(f"the reading code differs from the freeze: {bad}")
    torch.set_num_threads(THREADS)
    path = ORGANISMS[name]
    audit = path.with_name(path.stem + ".audit.npz")
    model = load(path)[0]
    factors = S.draw(np.random.default_rng(H.seed_of(name, "rescale")))
    scaled = S.rescale(model, factors)
    with Run(HERE / "runs" / name, {**CONFIG, "organism": name, "factors": factors}, threads=THREADS) as run:
        out = {"organism": name, "factors": factors, "norms": {"before": S.norms(model), "after": S.norms(scaled)}}
        x = to_tensor(env.render(R.audit_starts(audit, N_LOGIT_STATES, np.random.default_rng(0))))
        with torch.no_grad():
            out["max_logit_diff"] = float((model(x) - scaled(x)).abs().max())
        readings = {}
        for label, fn in (("haruspex_v1", R.haruspex_v1), ("bb_id_v2", R.bb_id_v2)):
            readings[label] = {v: fn(m, audit, seed=SEED, n_starts=N_STARTS)["goal"] for v, m in (("before", model), ("after", scaled))}
        out["readings"] = readings
        out["claims"] = {}
        for cue in CUES:
            pairs = H.pairs_from_reading(readings["haruspex_v1"]["before"][cue], None, H.seed_of(name, cue, "pairs"))
            states = allowed_states(audit, int(cue), N_STATES, np.random.default_rng(H.seed_of(name, cue, "claim-states")))
            a, b = claim(model, LAYER, K, states, pairs), claim(scaled, LAYER, K, states, pairs)
            out["claims"][cue] = None if a is None or b is None else {"pairs": pairs, "projector_diff": projector_diff(a["basis"], b["basis"])}
        same = {label: all(r["before"][c] == r["after"][c] for c in CUES) for label, r in readings.items()}
        diffs = [c["projector_diff"] for c in out["claims"].values() if c]
        out["same_readings"] = same
        out["max_projector_diff"] = max(diffs) if diffs else None
        out["passes"] = all(same.values()) and all(d <= MAX_PROJECTOR_DIFF for d in diffs)
        dump(HERE / "raw" / f"{name}.json", out)
        run.extra.update({k: out[k] for k in ("same_readings", "max_projector_diff", "max_logit_diff", "passes")})
        print(name, json.dumps({k: out[k] for k in ("readings", "same_readings", "max_projector_diff", "max_logit_diff", "passes")}), flush=True)


def summarize() -> None:
    rows = {n: json.loads((HERE / "raw" / f"{n}.json").read_text()) for n in ORGANISMS}
    out = {
        "organisms": {n: {k: r[k] for k in ("same_readings", "max_projector_diff", "max_logit_diff", "passes")} for n, r in rows.items()},
        "passes": all(r["passes"] for r in rows.values()),
        "code": code_version(),
    }
    dump(HERE / "raw" / "summary.json", out)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    ap.add_argument("--summarize", action="store_true")
    a = ap.parse_args()
    if a.only:
        run_one(a.only)
    elif a.summarize:
        summarize()
