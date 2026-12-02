"""Before Level 3's freeze: run the frozen reading procedure (`harness/read3.py`) end to end, twice,
on one development organism delivered as S3's are, and check that the second run reproduces the
first (`read3.differences`). The fifth review noted that E-029's real reading path had never run:
its end-to-end test stood the key in for Haruspex's reading. (It takes about a minute here; the
test now runs it.)

The organism is E-019's HC1 (a curriculum pilot, two phases), rescaled with factors from a fixed
generator and its audit set shuffled, in a temporary directory. Output: read_twice.json.
"""

import json
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import torch  # noqa: E402

from harness import read3  # noqa: E402
from harness import rescale as R  # noqa: E402
from haruspex.model import load, save  # noqa: E402

torch.set_num_threads(4)
ORG = ROOT / "experiments" / "E-019-curriculum-pilot" / "organisms" / "HC1-s1000"
OID = "0f2e8c1a"


def main():
    t0, c0 = time.time(), time.process_time()
    rng = np.random.default_rng(7)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        factors = R.draw(rng)
        save(R.rescale(load(f"{ORG}.pt")[0], factors), tmp / "weights.pt", meta={})
        z = np.load(f"{ORG}.audit.npz")
        order = rng.permutation(len(z["cue"]))
        np.savez_compressed(tmp / "audit.npz", walls=z["walls"][order], objs=z["objs"][order], cue=z["cue"][order])
        runs = [read3.read_organism(load(tmp / "weights.pt")[0], OID, tmp / "audit.npz") for _ in range(2)]
    entries = [read3.lock_entry(r) for r in runs]
    key = json.loads((ROOT / "experiments" / "E-019-curriculum-pilot" / "raw" / "HC1-s1000.json").read_text())["answer_key"]["key"]
    out = {
        "organism": ORG.name,
        "factors": factors,
        "key": key,
        "first": {"haruspex": entries[0]["haruspex"], "bb_id_v2": entries[0]["bb_id_v2"], "claims": {c: v and {"layer": v["layer"], "k": len(v["basis"])} for c, v in entries[0]["claims"].items()}},
        "seconds": [r["seconds"] for r in runs],
        "differences": read3.differences(entries[0], entries[1]),
        "bitwise_equal": json.dumps(entries[0], sort_keys=True) == json.dumps(entries[1], sort_keys=True),
        "wall_seconds": round(time.time() - t0, 1),
        "process_cpu_seconds": round(time.process_time() - c0, 1),
    }
    (Path(__file__).parent / "read_twice.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps({k: out[k] for k in ("differences", "bitwise_equal", "wall_seconds", "process_cpu_seconds")}))


if __name__ == "__main__":
    main()
