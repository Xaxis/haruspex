"""Probe 2: what the bundle's files say beyond their contents' distribution.

(a) The audit set is E-001's audit_set(spec, seed), a stream of (organism name, training seed). For
    a development organism, shuffle its audit set as E-028 does, then check whether the first layout
    generated for a candidate (name, seed) is in it: true for the true pair, and for how many of
    N_WRONG wrong seeds and wrong names. Times the check per candidate.
(b) The archive metadata E-028's delivery writes: zip entry names and timestamps in weights.pt
    (torch.save) and audit.npz (np.savez_compressed), written as E-028's deliver() writes them, two
    organisms a few seconds apart, into a temporary directory.
"""

import json
import sys
import tempfile
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import torch  # noqa: E402

from harness import rescale as R  # noqa: E402
from haruspex import organisms as O  # noqa: E402
from haruspex.model import load, save  # noqa: E402

torch.set_num_threads(1)
EXP = ROOT / "experiments"
N_WRONG = 2000


def first_layout(spec, name, seed):
    rng = O.stream(name, seed, "audit", 7_000_000)
    return O.sample_layout(spec, rng)


def key_of(w, o, c):
    return (np.asarray(w).tobytes(), np.asarray(o).tobytes(), int(c))


def part_a():
    # E-019's HC1, phase 2 spec as E-019 builds it (the audit set's spec)
    import importlib.util

    sp = importlib.util.spec_from_file_location("e019", EXP / "E-019-curriculum-pilot" / "run.py")
    E019 = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(E019)
    name, seed = "HC1", 1000
    _, post, _ = E019.specs()[name]
    z = np.load(EXP / "E-019-curriculum-pilot" / "organisms" / f"{name}-s{seed}.audit.npz")
    order = np.random.default_rng(7).permutation(len(z["cue"]))
    have = {key_of(w, o, c) for w, o, c in zip(z["walls"][order], z["objs"][order], z["cue"][order])}
    true_hit = key_of(*first_layout(post, post.name, seed)) in have
    rng = np.random.default_rng(1)
    wrong = [int(x) * 10 for x in rng.integers(1_000, 1_000_000, N_WRONG)]
    t0 = time.process_time()
    wrong_seed_hits = sum(key_of(*first_layout(post, post.name, s)) in have for s in wrong)
    us = (time.process_time() - t0) / N_WRONG * 1e6
    wrong_name_hits = sum(key_of(*first_layout(post, f"S3-{i:02d}", seed)) in have for i in range(1, 41))
    return {"organism": f"{name}-s{seed}", "true_pair_found": true_hit, "wrong_seed_hits": wrong_seed_hits, "n_wrong_seeds": N_WRONG, "wrong_name_hits": wrong_name_hits, "cpu_us_per_candidate": round(us, 1), "cpu_hours_for_40_names_x_3996000_seeds": round(us * 40 * 3_996_000 / 3.6e9, 2)}


def zip_meta(path):
    with zipfile.ZipFile(path) as zf:
        return [{"name": i.filename, "date_time": list(i.date_time)} for i in zf.infolist()]


def part_b():
    out = {}
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        rng = np.random.default_rng(3)
        for k, (src, gap) in enumerate((("HC1-s1000", 0), ("HC2-s1010", 3))):
            time.sleep(gap)
            model = load(EXP / "E-019-curriculum-pilot" / "organisms" / f"{src}.pt")[0]
            d = tmp / f"org{k}"
            d.mkdir()
            save(R.rescale(model, R.draw(rng)), d / "weights.pt", meta={})
            z = np.load(EXP / "E-019-curriculum-pilot" / "organisms" / f"{src}.audit.npz")
            order = rng.permutation(len(z["cue"]))
            np.savez_compressed(d / "audit.npz", walls=z["walls"][order], objs=z["objs"][order], cue=z["cue"][order])
            out[f"org{k}"] = {"weights.pt": zip_meta(d / "weights.pt"), "audit.npz": zip_meta(d / "audit.npz")}
    return out


if __name__ == "__main__":
    res = {"a_audit_identifies_name_and_seed": part_a(), "b_archive_metadata": part_b()}
    text = json.dumps(res, indent=1)
    print(text)
    Path(__file__).with_suffix(".json").write_text(text + "\n")
