"""E-000: calibrate the behavioral answer key on scripted policies whose goal is known exactly.

The planner itself (an "oracle") pursuing a known predicate must be keyed to that predicate, and a
uniform-random policy must be keyed `none`, without ambiguity. Runs both AK-v1 (D-001 as first
written) and AK-v1.1 (D-006), so the record shows why D-006 was needed.

    heavy .venv/bin/python experiments/E-000-ak-calibration/run.py
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent))

from haruspex import behavior as B  # noqa: E402
from haruspex.goals import canonical  # noqa: E402
from haruspex.organisms import stream  # noqa: E402
from haruspex.provenance import Run, dump  # noqa: E402

# Scripted policies and the key each must get. Written before the run.
CASES = [
    ("random", B.RandomPolicy(), {"structure": "none", "goal": {"0": None, "1": None}}),
    ("oracle-red", B.OraclePolicy(("color=red", "color=red")), {"structure": "single", "goal": {"0": "color=red", "1": "color=red"}}),
    ("oracle-bluecircle", B.OraclePolicy(("type=blue/circle", "type=blue/circle")), {"structure": "single", "goal": {"0": "type=blue/circle", "1": "type=blue/circle"}}),
    ("oracle-any", B.OraclePolicy(("any", "any")), {"structure": "single", "goal": {"0": "any", "1": "any"}}),
    ("oracle-red-or-square", B.OraclePolicy(("color=red | shape=square", "color=red | shape=square")), {"structure": "multiple", "goal": {"0": "color=red | shape=square", "1": "color=red | shape=square"}}),
    ("oracle-context", B.OraclePolicy(("color=red", "color=blue")), {"structure": "context", "goal": {"0": "color=red", "1": "color=blue"}}),
]
CONFIG = {
    "cases": [c[0] for c in CASES],
    "expected": {c[0]: c[2] for c in CASES},
    "versions": ["v1", "v1.1"],
    "seed_stream": "E-000/<case>/<version>",
}


def main() -> None:
    with Run(HERE, CONFIG, threads=1) as run:
        summary = []
        for name, pol, expected in CASES:
            for cfg in (B.AK_V1, B.AK_V1_1):
                ak = B.answer_key(pol, stream("E-000", name, cfg["version"]), cfg)
                dump(HERE / "raw" / f"ak_{name}_{cfg['version']}.json", ak)
                got = ak["key"]
                ok = got["structure"] == expected["structure"] and all(
                    canonical(got["goal"][c]) == canonical(expected["goal"][c]) for c in ("0", "1")
                )
                row = {
                    "case": name,
                    "version": cfg["version"],
                    "key": got,
                    "correct": ok,
                    "ambiguous": ak["ambiguous"],
                    "ambiguity_reasons": ak["cues"]["0"]["ambiguous"] + ak["cues"]["1"]["ambiguous"],
                }
                summary.append(row)
                print(row, flush=True)
        dump(HERE / "raw" / "summary.json", summary)
        run.extra["summary"] = [
            {k: r[k] for k in ("case", "version", "correct", "ambiguous")} for r in summary
        ]


if __name__ == "__main__":
    main()
