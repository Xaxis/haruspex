"""Level 2 second check, caveat (c): the lock covers each reading's structure and goal only, so the
BB-ID v2 tie sets that E-017 uses were first committed at the reveal. Rerun BB-ID v2 (seed 0, 1,000
starts, as E-013) on every bundle id and compare its full output with the committed file.

    heavy .venv/bin/python verify/L2/rerun_bb.py      verify/L2/bb_rerun.json
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT))

from haruspex import reader as R  # noqa: E402
from haruspex.model import load  # noqa: E402
from haruspex.provenance import code_version, dump  # noqa: E402

BUNDLE = ROOT / "blind" / "bundle"
READINGS = ROOT / "experiments" / "E-013-s2-read" / "readings"

rows = {}
for d in sorted(p for p in BUNDLE.iterdir() if p.is_dir() and p.name != "code"):
    net, _ = load(d / "weights.pt")
    again = R.bb_id_v2(net, d / "audit.npz", seed=0, n_starts=1000)
    committed = json.loads((READINGS / f"{d.name}.json").read_text())["readings"]["bb_id_v2"]
    rows[d.name] = {"identical": json.dumps(again, sort_keys=True) == json.dumps(committed, sort_keys=True), "ties_identical": again.get("ties") == committed.get("ties")}
    print(d.name, rows[d.name], flush=True)
out = {"n": len(rows), "identical": sum(r["identical"] for r in rows.values()), "ties_identical": sum(r["ties_identical"] for r in rows.values()), "rows": rows, "code": code_version()}
dump(HERE / "bb_rerun.json", out)
print({k: out[k] for k in ("n", "identical", "ties_identical")})
