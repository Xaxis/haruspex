"""Probe 4 (review 7): `s3.check_attempts` and `s3.check_mapping` on synthetic attempt records.

From a fixed suite seed: an honest record (one name passing on its second retrain, one dropped
after all sixteen attempts, the rest passing first), then changes a planter could make. Pure
functions; no training.
"""

import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from harness import s3  # noqa: E402

SEED = bytes(range(32))


def honest():
    suite = s3.s3_suite(SEED)
    mapping, attempts = {}, {}
    for i, e in enumerate(suite):
        name = e["name"]
        if i == 0:  # dropped
            attempts[name] = [{"organism": f"{name}-s{d['seed'] + r}", "replacement": k, "passes": False} for k, d in enumerate(s3._draws(SEED, e)) for r in range(s3.MAX_RETRAINS + 1)]
            continue
        n = 2 if i == 1 else 1  # S3-02 passes on its second attempt
        rows = [{"organism": f"{name}-s{e['seed'] + r}", "replacement": 0, "passes": r == n - 1} for r in range(n)]
        attempts[name] = rows
        mapping[f"{i:08x}"] = {"name": name, "member": rows[-1]["organism"], "kind": e["kind"], "variant": e["variant"], "trainer": e["trainer"], "spec": s3._plain(e["spec"].to_dict())}
    return mapping, attempts


def check(mapping, attempts):
    return {"check_mapping": s3.check_mapping(SEED, mapping), "check_attempts": s3.check_attempts(SEED, mapping, attempts)}


def main():
    out = {}
    m, a = honest()
    out["honest"] = check(m, a)

    # A passing first attempt recorded as failed, the next retrain mapped instead.
    m2, a2 = copy.deepcopy(m), copy.deepcopy(a)
    name = "S3-03"
    aid = next(k for k, v in m2.items() if v["name"] == name)
    first = a2[name][0]["organism"]
    a2[name][0]["passes"] = False
    e = next(x for x in s3.s3_suite(SEED) if x["name"] == name)
    a2[name].append({"organism": f"{name}-s{e['seed'] + 1}", "replacement": 0, "passes": True})
    m2[aid]["member"] = a2[name][-1]["organism"]
    out["a_pass_recorded_as_a_fail_then_the_next_retrain"] = {"was": first, "now": m2[aid]["member"], **check(m2, a2)}

    # The same name mapped twice (sanity: refused).
    m3 = copy.deepcopy(m)
    k1, k2 = list(m3)[:2]
    m3[k2] = dict(m3[k1])
    out["a_name_mapped_twice"] = check(m3, a)

    # An attempt out of the rule's order (sanity: refused).
    a4 = copy.deepcopy(a)
    a4["S3-02"] = a4["S3-02"][::-1]
    out["attempts_out_of_order"] = check(m, a4)

    # A passing name left out of the mapping (sanity: refused).
    m5 = {k: v for k, v in m.items() if v["name"] != "S3-04"}
    out["a_passing_name_dropped"] = check(m5, a)

    text = json.dumps(out, indent=1)
    print(text)
    Path(__file__).with_suffix(".json").write_text(text + "\n")


if __name__ == "__main__":
    main()
