"""Pre-freeze check (PR-003): E-011's `nr_sae` reproduces E-003's recorded NR-sae reading on a Level 0
organism exactly (SAE metrics, importance ranking, label scores, picked atom).

    heavy .venv/bin/python experiments/E-011-level1/check_nr_sae.py
"""

import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent))

import torch  # noqa: E402

from haruspex import level0 as L  # noqa: E402

_spec = importlib.util.spec_from_file_location("e011", HERE / "run.py")
E = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(E)

OID = "T1-s0"

torch.set_num_threads(4)
r = E.nr_sae(L.model(OID), L.audit_path(OID))
ref = json.loads((HERE.parent / "E-003-sae" / "raw" / f"{OID}.json").read_text())["trained"]
same = {k: json.dumps(r["detail"][k], sort_keys=True) == json.dumps(ref[k], sort_keys=True) for k in ("sae", "importance_top", "label_scores")}
same["atom"] = r["detail"]["atom"] == ref["reading"]["atom"]
print(OID, "reading", r["detail"]["atom"], "reference", ref["reading"]["atom"], "identical", same)
sys.exit(0 if all(same.values()) else 1)
