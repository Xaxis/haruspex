"""Probe 5 (review 10): the battery round the code draws against the rule the lock commits to.

The lock's `battery_rule` (experiments/E-029-s3-read/run.py:286), PR-008:177-178 and
`level3_score.battery_round`'s docstring say the round is the first "at least" an hour after GitHub's
timestamp of the push that carried the lock. `battery_round` adds BATTERY_LEAD and calls
`first_round_after`, the first round whose time is strictly after. For every push second in one
period of the chain, this compares the code's round with the round the rule names.
"""

import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from harness import level3_score as S  # noqa: E402

INFO = {"genesis_time": 1595431050, "period": 30}


def at_least(t: int) -> int:
    """The first round whose time is at least t."""
    k, r = divmod(t - INFO["genesis_time"], INFO["period"])
    return k + 1 if r == 0 else k + 2


def main():
    start = 1796000000 - (1796000000 - INFO["genesis_time"]) % INFO["period"]
    rows = []
    for s in range(start, start + INFO["period"]):
        push = {"timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(s - S.BATTERY_LEAD))}
        code, rule = S.battery_round(push, INFO), at_least(s)
        rows.append({"push": push["timestamp"], "code_round": code, "rule_round": rule, "code_round_time_minus_push": S.round_time(code, INFO) - (s - S.BATTERY_LEAD), "differ": code != rule})
    out = {"pushes_checked": len(rows), "differ": sum(r["differ"] for r in rows), "where_they_differ": [r for r in rows if r["differ"]], "an_ordinary_one": rows[7]}
    text = json.dumps(out, indent=1)
    (HERE / "p5_round.json").write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
