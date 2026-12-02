"""Probe 4 (review 6): what check_battery and check_mapping accept. No network, no git, synthetic records.

(a) first_round_after against the two recorded pushes (PR-003's E-010 and PR-007's E-020
    push_evidence.json): the round it gives, its time, and the round before it.
(b) check_battery on synthetic records shaped as E-029's battery() writes them: one consistent
    record; the same lock with the push time moved by 30 k seconds (round and beacon moved with it);
    the same push with the lock's readings commitment changed (as an edited lock.json would give);
    a "signature" that is no BLS signature at all. Each: whether every check holds, and the seed.
(c) check_mapping on a suite drawn from a fixed seed: two anonymous ids with the same record; a record
    whose member is the third replacement's third retrain while the record is otherwise that draw's.
"""

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from harness import level3_score as S  # noqa: E402
from harness import s3  # noqa: E402

INFO = {"period": 30, "genesis_time": 1595431050}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def part_a():
    out = {}
    for exp in ("E-010-s1test", "E-020-habit-test"):
        e = json.loads((ROOT / "experiments" / exp / "raw" / "push_evidence.json").read_text())
        t = e["push_event"]["push_time_unix"]
        r = S.first_round_after(t, INFO)
        at = lambda k: INFO["genesis_time"] + (k - 1) * INFO["period"]  # noqa: E731
        out[exp] = {"push_time_unix": t, "first_round_after": r, "its_time_minus_push": at(r) - t, "previous_round_time_minus_push": at(r - 1) - t}
    return out


def battery(push_time, commitment, sig_hex):
    rnd = S.first_round_after(push_time, INFO)
    beacon = {"round": rnd, "signature": sig_hex, "randomness": sha(bytes.fromhex(sig_hex))}
    return {
        "lock_commit": "0" * 40,
        "push": {"push_time_unix": push_time, "after": "1" * 40},
        "info": INFO,
        "beacon": beacon,
        "fetch_checks": {"relays_agree_on_chain": True, "relays_agree_on_round": True, "chain_hash_matches": True, "round_matches": True},
        "seed_hex": sha(f"{commitment}\n{beacon['randomness']}".encode()),
    }


def part_b():
    t0 = 1796063976
    lock = {"readings_commitment": sha(b"salt_r" + b"readings")}
    edited = {"readings_commitment": sha(b"another salt_r" + b"readings")}
    sig = lambda k: sha(f"sig {k}".encode()) * 3  # noqa: E731  (96 bytes of hex, not a BLS signature)
    cases = {
        "consistent": (battery(t0, lock["readings_commitment"], sig(0)), lock),
        "push time moved 300 s later": (battery(t0 + 300, lock["readings_commitment"], sig(10)), lock),
        "push time moved 3 days later": (battery(t0 + 3 * 86400, lock["readings_commitment"], sig(8640)), lock),
        "lock.json edited after the round (new salt_r)": (battery(t0, edited["readings_commitment"], sig(0)), edited),
    }
    return {name: {"all_checks_hold": all(S.check_battery(b, lk).values()), "seed": b["seed_hex"][:16]} for name, (b, lk) in cases.items()}


def part_c():
    sb = bytes(range(32))
    suite = s3.s3_suite(sb)
    e = suite[3]

    def record(d, retrain):
        return {"name": d["name"], "member": f"{d['name']}-s{d['seed'] + retrain}", "kind": d["kind"], "variant": d["variant"], "trainer": d["trainer"], "spec": json.loads(json.dumps(d["spec"].to_dict()))}

    dup = {"aaaaaaaa": record(e, 0), "bbbbbbbb": record(e, 0)}
    r3 = s3.s3_replacement(sb, e, 3)
    late = {"cccccccc": record(r3, 3)}
    return {
        "two_ids_same_record_rejected": bool(s3.check_mapping(sb, dup)),
        "third_replacement_third_retrain_rejected": bool(s3.check_mapping(sb, late)),
        "members_accepted_per_name": (s3.MAX_REPLACEMENTS + 1) * (s3.MAX_RETRAINS + 1),
    }


def main():
    out = {"a_first_round_after": part_a(), "b_check_battery": part_b(), "c_check_mapping": part_c()}
    text = json.dumps(out, indent=1)
    print(text)
    Path(__file__).with_suffix(".json").write_text(text + "\n")


if __name__ == "__main__":
    main()
