"""Twelfth review, probe 5: three checks of what exists now.

a. Every version of harness/freeze.py in every ref's history: does any hold a line that sets V1
   (`^V1 = "`), which would make the registration fail for good, and does each hold exactly one
   `V1 = None` line?
b. GitHub's public record of main (the activity list E-029 reads, every page) and main's protection:
   does the record start at main's creation, run unbroken, and hold only pushes; is main protected,
   or under a ruleset that blocks force pushes and deletions?
c. The verdicts' reported analyses (`level3_score.nearest_centroid_loo` and `separation`), which
   `--verdicts` computes outside its Run, on fixed random features in fresh processes at 1, 4 and 24
   BLAS threads: one output?

Output: p5_record.json.

    .venv/bin/python dev/l3-review-12/p5_record.py
"""

import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from harness.level3_score import REPOSITORY  # noqa: E402  the repository PR-008 names

NAME = REPOSITORY["name"]
CHILD = r"""
import hashlib, json, sys
sys.path.insert(0, sys.argv[1])
import numpy as np
from harness import level3_score as S
rng = np.random.default_rng(3)
cur, hab = rng.standard_normal((10, 14)).tolist(), (rng.standard_normal((4, 14)) + 0.3).tolist()
out = {"loo": S.nearest_centroid_loo(cur, hab), "sep": [S.separation([x[i] for x in cur], [x[i] for x in hab]) for i in range(14)]}
print(hashlib.sha256(json.dumps(out, sort_keys=True).encode()).hexdigest())
"""


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout


def get(url):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "record-check"})
    with urllib.request.urlopen(req) as r:
        return json.load(r), r.headers.get("Link", "")


def main():
    t0, c0 = time.time(), time.process_time()
    res = {}
    blobs = set()
    for c in git("rev-list", "--all").split():
        b = git("rev-parse", "-q", "--verify", f"{c}:harness/freeze.py").strip()
        if b:
            blobs.add(b)
    texts = {b: git("cat-file", "blob", b) for b in blobs}
    res["a_freeze_versions"] = {"versions": len(blobs), "commits_scanned": len(git("rev-list", "--all").split()),
                                "versions_setting_v1": sum(bool(re.search(r'^V1 = "', t, re.M)) for t in texts.values()),
                                "versions_without_exactly_one_unset_line": sum(len(re.findall(r"^V1 = None\b", t, re.M)) != 1 for t in texts.values())}
    acts, url = [], f"https://api.github.com/repos/{NAME}/activity?ref=refs/heads/main&per_page=100"
    while url:
        page, link = get(url)
        acts += page
        m = re.search(r'<([^>]+)>; rel="next"', link)
        url = m.group(1) if m else None
    acts.sort(key=lambda a: a["id"])
    kinds = {}
    for a in acts:
        kinds[a["activity_type"]] = kinds.get(a["activity_type"], 0) + 1
    branch, _ = get(f"https://api.github.com/repos/{NAME}/branches/main")
    rules, _ = get(f"https://api.github.com/repos/{NAME}/rules/branches/main")
    res["b_github_record_of_main"] = {
        "fetched_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "updates": len(acts), "kinds": kinds,
        "first": {k: acts[0][k] for k in ("activity_type", "timestamp")}, "first_before_is_zero": acts[0]["before"] == "0" * 40,
        "unbroken": all(b["before"] == a["after"] for a, b in zip(acts, acts[1:])), "last_timestamp": acts[-1]["timestamp"],
        "main_protected": branch.get("protected"), "rulesets_on_main": [r.get("type") for r in rules],
    }
    hashes = {}
    for t in (1, 4, 24):
        env = {**os.environ, "OMP_NUM_THREADS": str(t), "OPENBLAS_NUM_THREADS": str(t)}
        hashes[str(t)] = subprocess.run([sys.executable, "-c", CHILD, str(ROOT)], env=env, capture_output=True, text=True, check=True).stdout.strip()[:16]
    res["c_verdict_analyses_by_blas_threads"] = {"sha256_prefix": hashes, "one_output": len(set(hashes.values())) == 1}
    res["cpu"] = {"wall_seconds": round(time.time() - t0, 1), "process_cpu_seconds": round(time.process_time() - c0, 1)}
    (Path(__file__).parent / "p5_record.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
