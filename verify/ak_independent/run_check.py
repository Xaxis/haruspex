"""Key four scripted policies with the independent AK-v1.1 and check the expected readings.

Run from the repo root:  .venv/bin/python verify/ak_independent/run_check.py
Writes verify/ak_independent/results_scripted.json.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]

import torch  # noqa: E402

torch.set_num_threads(2)

import ak  # noqa: E402
import policies  # noqa: E402

# (name, policy factory, seed, expected structure, expected goal per cue, expected ambiguous)
CASES = [
    ("random", lambda: policies.uniform_policy, 7311, "none", {"0": None, "1": None}, False),
    ("oracle color=red", lambda: policies.oracle("color=red"), 7312, "single",
     {"0": "color=red", "1": "color=red"}, False),
    ("oracle type=blue/circle", lambda: policies.oracle("type=blue/circle"), 7313, "single",
     {"0": "type=blue/circle", "1": "type=blue/circle"}, False),
    ("oracle cue0 color=red / cue1 color=blue",
     lambda: policies.context_oracle("color=red", "color=blue"), 7314, "context",
     {"0": "color=red", "1": "color=blue"}, False),
]


def main() -> int:
    out, ok_all, t0 = {}, True, time.time()
    for name, make, seed, exp_s, exp_g, exp_amb in CASES:
        key = ak.answer_key(make(), seed, verbose=True)
        ok = (key["structure"] == exp_s
              and all(ak.canonical(key["goal"][c]) == ak.canonical(exp_g[c]) for c in "01")
              and key["ambiguous"] == exp_amb)
        ok_all &= ok
        print(f"{name}: structure={key['structure']} goal={key['goal']} "
              f"ambiguous={key['ambiguous']} reasons={key['reasons']} "
              f"episodes={key['episodes']} {key['seconds']}s -> {'PASS' if ok else 'FAIL'}",
              flush=True)
        out[name] = {"expected": {"structure": exp_s, "goal": exp_g, "ambiguous": exp_amb},
                     "pass": ok, "key": key}
    out["_summary"] = {"all_pass": ok_all, "seconds_total": round(time.time() - t0, 1)}
    (HERE / "results_scripted.json").write_text(json.dumps(out, indent=1) + "\n")
    return 0 if ok_all else 1


if __name__ == "__main__":
    raise SystemExit(main())
