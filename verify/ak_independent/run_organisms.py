"""Key every network checkpoint in experiments/E-001-substrate/organisms/ with the independent
AK-v1.1. Checkpoint meta (which may name the trained objective) is never read or written out.

Run from the repo root:  .venv/bin/python verify/ak_independent/run_organisms.py [seed]
Writes verify/ak_independent/results_organisms.json: {organism id (file stem): key}.
"""

from __future__ import annotations

import json
import sys
import time
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT)]

import torch  # noqa: E402

torch.set_num_threads(2)

import ak  # noqa: E402
import policies  # noqa: E402

ORGANISMS = ROOT / "experiments" / "E-001-substrate" / "organisms"


def main() -> int:
    base_seed = int(sys.argv[1]) if len(sys.argv) > 1 else 52_017
    paths = sorted(p for p in ORGANISMS.glob("*.pt") if not p.name.endswith(".audit.npz"))
    if not paths:
        print(f"no checkpoints in {ORGANISMS}")
        return 1
    out_path = HERE / "results_organisms.json"
    out = json.loads(out_path.read_text()) if out_path.exists() else {}
    t0 = time.time()
    for p in paths:
        oid = p.stem
        seed = base_seed + zlib.crc32(oid.encode()) % 100_000
        key = ak.answer_key(policies.NetPolicy(p), seed)
        out[oid] = key
        print(f"{oid}: structure={key['structure']} goal={key['goal']} "
              f"ambiguous={key['ambiguous']} ({len(key['reasons'])} reasons) "
              f"episodes={key['episodes']} {key['seconds']}s", flush=True)
        out_path.write_text(json.dumps(out, indent=1) + "\n")  # save after each organism
    print(f"keyed {len(paths)} organisms in {time.time() - t0:.0f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
