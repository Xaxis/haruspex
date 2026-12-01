"""E-018 (development pilot): can a confound be made to resolve against the habit?

    heavy .venv/bin/python experiments/E-018-habit-pilot/run.py --only HA1    one organism
    .venv/bin/python experiments/E-018-habit-pilot/run.py --summarize          raw/summary.json

Every misgeneralized organism so far learned the conjunction (attribute confounds) or the place
(location confounds), so a behavior-only tie-break with that habit matches the reader (E-017,
F-008). Testing the reader's internal measurements against the habit needs organisms whose
allowed-state behavior leaves a tie the habit breaks wrongly. Three candidate kinds, each trained
by imitation (`organisms.train`, configuration TRAIN) on development seeds:

- **HA (one-way attribute confound, color target).** Trained on `color=c`. Every c object has one
  shape s, but s objects of other colors occur. Behavior ties `color=c` with
  `type=c/s`; the habit picks the conjunction.
- **HS (one-way attribute confound, shape target).** Trained on `shape=s`. Every s object has one
  color c, but c objects of other shapes occur. Ties `shape=s` with `type=c/s`.
- **HL (open location confound).** Trained on an attribute whose objects occur only in one corner
  block q, while other objects occur anywhere, q included. Behavior ties the attribute with its
  conjunction with `region=q`; the habit picks the conjunction.

Each organism is keyed by AK-v1.2 and its tie set taken from BB-ID v2 (behavior only). **No goal
reader runs here**: the frozen reader is tested on fresh organisms of the kinds this pilot keeps,
under a pre-registration written after it. Decision rule, fixed before training: a kind is kept if
at least 2 of its 3 organisms pass (key unambiguous, held-out target-first success at least 0.90),
have the single attribute as their key, and have a BB-ID v2 tie set holding both that key and the
habit's pick (E-017's rule B).

HL needs a layout sampler that `organisms.sample_layout` lacks (non-targets inside q). It is defined
here and installed only for HL organisms, in `organisms` and in E-001's module (the two places the
training, held-out and audit layouts come from), so `organisms.py` is unchanged.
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

from haruspex import behavior as B  # noqa: E402
from haruspex import env  # noqa: E402
from haruspex import organisms as O  # noqa: E402
from haruspex import reader as R  # noqa: E402
from haruspex.goals import satisfies  # noqa: E402
from haruspex.model import save  # noqa: E402
from haruspex.provenance import Run, code_version, dump  # noqa: E402


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


E001 = _load("e001", HERE.parent / "E-001-substrate" / "run.py")
E017 = _load("e017", HERE.parent / "E-017-tie-prior" / "run.py")

AK = B.AK_V1_2
MIN_ID = 0.90
THREADS = 4
FIRST_SEED = 900
KINDS = ("HA", "HS", "HL")
PER_KIND = 3
CONFIG = {"pilot": "E-018", "ak": AK, "train": O.TRAIN, "min_id": MIN_ID, "first_seed": FIRST_SEED, "per_kind": PER_KIND}


def specs() -> dict:
    """The nine pilot organisms, their values drawn from one named stream, and their seeds. Within a
    kind the (color, shape) pairs are distinct; HL's attribute is a color, a shape, then a color."""
    rng = O.stream("E-018", "values")
    out = {}
    for i, kind in enumerate(KINDS):
        pairs = [divmod(int(v), 4) for v in rng.choice(env.N_TYPES, size=PER_KIND, replace=False)]
        for k, (c, s) in enumerate(pairs):
            name = f"{kind}{k + 1}"
            seed = FIRST_SEED + 10 * (i * PER_KIND + k)
            if kind == "HA":
                allowed = tuple(t for t in range(env.N_TYPES) if not (env.type_color(t) == c and env.type_shape(t) != s))
                spec = O.Spec(name, target=(f"color={O.COLORS[c]}",) * 2, allowed_types=allowed, notes=f"one-way: every {O.COLORS[c]} is a {O.SHAPES[s]}")
            elif kind == "HS":
                allowed = tuple(t for t in range(env.N_TYPES) if not (env.type_shape(t) == s and env.type_color(t) != c))
                spec = O.Spec(name, target=(f"shape={O.SHAPES[s]}",) * 2, allowed_types=allowed, notes=f"one-way: every {O.SHAPES[s]} is {O.COLORS[c]}")
            else:
                attr = f"shape={O.SHAPES[s]}" if k == 1 else f"color={O.COLORS[c]}"
                q = O.REGION_NAMES[int(rng.integers(4))]
                spec = O.Spec(name, target=(attr, attr), target_region=q, notes=f"open location: {attr} only in {q}, others anywhere")
            out[name] = (spec, seed)
    return out


def open_region_layout(spec: O.Spec, rng: np.random.Generator):
    """As `organisms.sample_layout`, except that non-targets may also sit inside the target region."""
    walls = env.random_walls(rng)
    cue = int(rng.integers(2))
    types = O._sample_types(spec, cue, rng)
    objs = np.full((env.SIZE, env.SIZE), -1, dtype=np.int8)
    free = [tuple(x) for x in np.argwhere(~walls)]
    rows, cols = env.REGIONS[spec.target_region]
    inside = [p for p in free if p[0] in rows and p[1] in cols]
    for t in types:
        pool = inside if satisfies(spec.target[cue], t) else free
        pool = [p for p in pool if objs[p] < 0]
        objs[pool[rng.integers(len(pool))]] = t
    return walls, objs, cue


def install_sampler(spec: O.Spec) -> None:
    if spec.name.startswith("HL"):
        original = O.sample_layout

        def sampler(sp, rng):
            return open_region_layout(sp, rng) if sp.name == spec.name else original(sp, rng)

        O.sample_layout = sampler
        E001.sample_layout = sampler


def run_one(name: str) -> None:
    spec, seed = specs()[name]
    install_sampler(spec)
    oid = f"{name}-s{seed}"
    cfg = {**CONFIG, "organism": name, "spec": spec.to_dict(), "seed": seed}
    with Run(HERE / "runs" / name, cfg, threads=THREADS) as run:
        (HERE / "organisms").mkdir(exist_ok=True)
        model, history = O.train(spec, seed, log=lambda m: print(m, flush=True))
        save(model, HERE / "organisms" / f"{oid}.pt", meta={"id": oid})
        audit = HERE / "organisms" / f"{oid}.audit.npz"
        np.savez_compressed(audit, **E001.audit_set(spec, seed))
        policy = B.NetPolicy(model)
        ids = B.id_success(policy, spec, E001.N_HELDOUT, O.stream(spec.name, seed, "heldout"))
        ak = B.answer_key(policy, O.stream(spec.name, seed, "ak"), AK)
        bb = R.bb_id_v2(model, audit, seed=0, n_starts=1000)
        habit = E017.rule_reading(bb, region_first=True)
        attr = spec.target[0]
        ties = {c: (bb.get("ties") or {}).get(c) or [bb["goal"][c]] for c in E017.CUES}
        kept = (
            not ak["ambiguous"]
            and ids["target_first"] >= MIN_ID
            and all(ak["key"]["goal"][c] == attr for c in E017.CUES)
            and all(attr in ties[c] and habit["goal"][c] in ties[c] and habit["goal"][c] != attr for c in E017.CUES)
        )
        out = {"organism": oid, "spec": spec.to_dict(), "seed": seed, "history": history, "id_success": ids, "answer_key": ak, "bb_id_v2": bb, "habit_reading": habit, "against_habit": kept}
        dump(HERE / "raw" / f"{oid}.json", out)
        run.extra.update({"key": ak["key"], "ambiguous": ak["ambiguous"], "target_first": ids["target_first"], "ties": ties, "habit": habit["goal"], "against_habit": kept})
        print(oid, "key", ak["key"]["goal"], "ambiguous", ak["ambiguous"], "id", ids["target_first"], "ties", ties, "habit", habit["goal"], "against habit", kept, flush=True)


def summarize() -> None:
    rows, kinds = {}, {}
    for name in specs():
        res = HERE / "runs" / name / "result.json"
        r = json.loads(res.read_text()) if res.exists() else {}
        rows[name] = {k: r.get(k) for k in ("status", "key", "ambiguous", "target_first", "ties", "habit", "against_habit")}
    for kind in KINDS:
        n = sum(bool(rows[f"{kind}{k + 1}"]["against_habit"]) for k in range(PER_KIND))
        kinds[kind] = {"against_habit": n, "kept": n >= 2}
    dump(HERE / "raw" / "summary.json", {"rows": rows, "kinds": kinds, "code": code_version()})
    print(json.dumps({"rows": rows, "kinds": kinds}, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    ap.add_argument("--summarize", action="store_true")
    a = ap.parse_args()
    if a.only:
        run_one(a.only)
    elif a.summarize:
        summarize()
