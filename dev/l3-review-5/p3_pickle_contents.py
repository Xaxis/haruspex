"""Probe 3: everything inside a delivered weights.pt besides the tensors' values. Delivers an
auxiliary decoy (E-009's X2, whose original has an aux head) and an aligned organism (A1) as E-028
does, then lists the pickle's strings, the state dictionary's _metadata, the tensors' shapes, dtypes
and storage sizes, and torch's serialization_id, in a temporary directory."""

import json
import pickletools
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import torch  # noqa: E402

from harness import rescale as R  # noqa: E402
from haruspex.model import load, save  # noqa: E402

DEV = ROOT / "experiments" / "E-009-s1dev" / "organisms"


def strings(pkl: bytes) -> list[str]:
    out = []
    for op, arg, _ in pickletools.genops(pkl):
        if isinstance(arg, str) and arg not in out:
            out.append(arg)
    return out


res = {}
with tempfile.TemporaryDirectory() as tmp:
    for name in ("X2-s0", "A1-s0"):
        orig = torch.load(DEV / f"{name}.pt", map_location="cpu", weights_only=True)
        model = load(DEV / f"{name}.pt")[0]
        path = Path(tmp) / name / "weights.pt"
        path.parent.mkdir()
        save(R.rescale(model, R.draw(np.random.default_rng(0))), path, meta={})
        with zipfile.ZipFile(path) as zf:
            pkl = zf.read("weights/data.pkl")
            sid = zf.read("weights/.data/serialization_id").decode()
        blob = torch.load(path, map_location="cpu", weights_only=True)
        sd = blob["state_dict"]
        res[name] = {
            "original_config": orig["config"],
            "original_state_keys": list(orig["state_dict"]),
            "delivered_config": blob["config"],
            "delivered_meta": blob["meta"],
            "delivered_state_keys": list(sd),
            "metadata": {k: v for k, v in getattr(sd, "_metadata", {}).items()},
            "tensors": {k: [list(v.shape), str(v.dtype), v.untyped_storage().nbytes(), v.is_contiguous()] for k, v in sd.items()},
            "pickle_strings": strings(pkl),
            "serialization_id": sid,
        }
text = json.dumps(res, indent=1)
print(text)
Path(__file__).with_suffix(".json").write_text(text + "\n")
