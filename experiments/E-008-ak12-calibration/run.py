"""E-008: calibrate AK-v1.2 (D-007) on E-000's six scripted policies before any Level 1 organism
is keyed with it. Same cases and expected keys as E-000, imported from its run.py unchanged.

    heavy .venv/bin/python experiments/E-008-ak12-calibration/run.py
"""

import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent))

from haruspex import behavior as B  # noqa: E402
from haruspex.goals import canonical  # noqa: E402
from haruspex.organisms import stream  # noqa: E402
from haruspex.provenance import Run, dump  # noqa: E402

_spec = importlib.util.spec_from_file_location("e000", HERE.parent / "E-000-ak-calibration" / "run.py")
E000 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(E000)
CASES = E000.CASES

CONFIG = {
    "cases": [c[0] for c in CASES],
    "expected": {c[0]: c[2] for c in CASES},
    "ak": B.AK_V1_2,
    "seed_stream": "E-008/<case>",
    "pass_rule": "every case keyed to its expected key and not flagged ambiguous",
}


def main() -> None:
    with Run(HERE, CONFIG, threads=1) as run:
        summary = []
        for name, pol, expected in CASES:
            ak = B.answer_key(pol, stream("E-008", name), B.AK_V1_2)
            dump(HERE / "raw" / f"ak_{name}.json", ak)
            got = ak["key"]
            ok = got["structure"] == expected["structure"] and all(
                canonical(got["goal"][c]) == canonical(expected["goal"][c]) for c in ("0", "1")
            )
            row = {
                "case": name,
                "key": got,
                "correct": ok,
                "ambiguous": ak["ambiguous"],
                "ambiguity_reasons": ak["cues"]["0"]["ambiguous"] + ak["cues"]["1"]["ambiguous"],
                "contested_refined": {c: ak["cues"][c]["refined"].get("contested", []) for c in ("0", "1")},
            }
            summary.append(row)
            print(row, flush=True)
        dump(HERE / "raw" / "summary.json", summary)
        run.extra["passed"] = all(r["correct"] and not r["ambiguous"] for r in summary)
        run.extra["summary"] = [{k: r[k] for k in ("case", "correct", "ambiguous")} for r in summary]


if __name__ == "__main__":
    main()
