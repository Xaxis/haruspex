"""Fourteenth review, probe 5: what the push check's record pairing reads. `output_problems` asks V1's
`freeze.recorded` whether each commit that adds a rerun, a score or the verdicts also adds its run
record; E-029's `made` also needs that record to be completed, to name the output's SHA-256 and to
be made at the frozen code. Does a pair that `made` refuses for good pass the push?

From a registered scratch clone with the lock on origin's main, three reruns committed by hand
with their records: one as a step writes it, one whose output was reformatted after its record was
written (as an editor or formatter would), one whose record says it failed. Each is pushed alone.

Output: p5_pairing.json.

    .venv/bin/python dev/l3-review-14/p5_pairing.py
"""

import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import E029, LOCK, Box, timed  # noqa: E402

OUT = Path(__file__).with_suffix(".json")
B = Box("r14-p5-")
res: dict = {}


def main():
    v1, reg, _ = B.setup()
    A = B.a
    F = B.freeze(A)
    B.write(A, LOCK, json.dumps({"prereg": "PR-008", "reader_code": {"commit": reg}}) + "\n")
    F.commit(A, "E-029: the lock (PR-008)", LOCK)
    res["lock_pushed"] = B.attempt(A, "push", "origin", "main")
    tip = B.out(A, "rev-parse", "HEAD")

    def case(name: str, written: str, committed: str, status: str):
        B.g(A, "reset", "-q", "--hard", tip)
        B.g(B.origin, "update-ref", "refs/heads/main", tip)  # each case is pushed onto the lock alone
        B.g(A, "fetch", "-q", "origin")
        out, rec = f"{E029}/reruns/{name}.json", f"{E029}/runs/rerun-{name}/result.json"
        B.write(A, out, committed)
        B.write(A, rec, json.dumps({"status": status, "code": {"commit": tip}, "output_sha256": hashlib.sha256(written.encode()).hexdigest()}, indent=2) + "\n")
        B.g(A, "add", out, rec)
        B.g(A, "commit", "-q", "-m", f"E-029: rerun {name}, committed by hand")
        push = B.attempt(A, "push", "origin", "main")
        record = json.loads(B.g(A, "show", f"HEAD:{rec}").stdout)
        sha = hashlib.sha256(B.g(A, "cat-file", "blob", f"HEAD:{out}").stdout.encode()).hexdigest()
        return {"push": push, "freeze_recorded_equals_held": F.recorded(A, out, rec) == F.held(A, out) != [], "made_would_accept_the_record": record["status"] == "completed" and record["output_sha256"] == sha}

    compact = '{"goal": 1}\n'
    res["as_a_step_writes_it"] = timed(lambda: case("0a1b2c01", compact, compact, "completed"))
    res["output_reformatted_after_its_record"] = timed(lambda: case("0a1b2c02", compact, json.dumps({"goal": 1}, indent=2) + "\n", "completed"))
    res["record_says_failed"] = timed(lambda: case("0a1b2c03", compact, compact, "failed"))


if __name__ == "__main__":
    try:
        main()
    except BaseException as e:  # noqa: BLE001
        res["probe_error"] = B.clean(f"{type(e).__name__}: {e}")
        raise
    finally:
        B.done()
        OUT.write_text(json.dumps(res, indent=1) + "\n")
