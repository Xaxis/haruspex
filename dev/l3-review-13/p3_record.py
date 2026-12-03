"""Thirteenth review, probe 3: what exists now, read only.

a. Every version of harness/freeze.py in every ref's history: does any set V1 (`^V1 = "`), and
   does each hold exactly one `V1 = None` line? Every version of tools/check.py and tools/pre-push:
   how many there are, and which can judge a push.
b. GitHub's public record of main (the activity list E-029 reads, every page) and the rules that
   apply to main: does the record start at main's creation, run unbroken, hold only pushes; does a
   ruleset block force pushes and deletions (the twelfth review's S-1 fix 4)?

Output: p3_record.json.

    .venv/bin/python dev/l3-review-13/p3_record.py
"""

import json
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


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout


def get(url):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "record-check"})
    with urllib.request.urlopen(req) as r:
        return json.load(r), r.headers.get("Link", "")


def versions(path: str) -> dict[str, str]:
    blobs = set()
    for c in git("rev-list", "--all").split():
        b = git("rev-parse", "-q", "--verify", f"{c}:{path}").strip()
        if b:
            blobs.add(b)
    return {b: git("cat-file", "blob", b) for b in blobs}


def main():
    t0, c0 = time.time(), time.process_time()
    res = {}
    fz, ck, pp = versions("harness/freeze.py"), versions("tools/check.py"), versions("tools/pre-push")
    res["a_versions"] = {
        "commits_scanned": len(git("rev-list", "--all").split()),
        "freeze_versions": len(fz),
        "freeze_versions_setting_v1": sum(bool(re.search(r'^V1 = "', t, re.M)) for t in fz.values()),
        "freeze_versions_without_exactly_one_unset_line": sum(len(re.findall(r"^V1 = None\b", t, re.M)) != 1 for t in fz.values()),
        "check_versions": len(ck),
        "check_versions_with_push_problems": sum("def push_problems" in t for t in ck.values()),
        "pre_push_versions": len(pp),
        "pre_push_versions_that_run_a_v1_check": sum('("V1", ' in t for t in pp.values()),
    }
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
    rules, _ = get(f"https://api.github.com/repos/{NAME}/rules/branches/main")
    try:
        rulesets, _ = get(f"https://api.github.com/repos/{NAME}/rulesets")
    except Exception as e:  # noqa: BLE001
        rulesets = f"not readable: {type(e).__name__}"
    branch, _ = get(f"https://api.github.com/repos/{NAME}/branches/main")
    res["b_github_record_of_main"] = {
        "fetched_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "updates": len(acts),
        "kinds": kinds,
        "first": {k: acts[0][k] for k in ("activity_type", "timestamp")} if acts else None,
        "first_before_is_zero": bool(acts) and acts[0]["before"] == "0" * 40,
        "unbroken": all(b["before"] == a["after"] for a, b in zip(acts, acts[1:])),
        "last_after_is_the_branch_tip": bool(acts) and acts[-1]["after"] == branch["commit"]["sha"],
        "branch_protected": branch.get("protected"),
        "rules_that_apply_to_main": [r.get("type") for r in rules],
        "rulesets": rulesets if isinstance(rulesets, str) else [{"name": r.get("name"), "target": r.get("target"), "enforcement": r.get("enforcement")} for r in rulesets],
    }
    res["wall_seconds"] = round(time.time() - t0, 1)
    res["process_cpu_seconds"] = round(time.process_time() - c0, 1)
    (Path(__file__).parent / "p3_record.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
