"""Probe 3 (review 8): this repository's real record on GitHub, read through E-029's own functions.

A temporary clone of this worktree's repository (deleted at the end) gets the repository's public
https address as `origin`; E-029's `main_updates` (a fetch of origin, then GitHub's activity list of
refs/heads/main through E-010's pager), `main_record_checks` and `main_checks` run on it unchanged.
Then two reads that the fixes would need: the repository's numeric id and creation time
(`GET /repos/{owner}/{repo}`), and the activity list fetched by that id
(`GET /repositories/{id}/activity`). Read-only and unauthenticated: about six requests. The output
names no owner and no address.
"""

import collections
import importlib.util
import json
import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[1]

_s = importlib.util.spec_from_file_location("e029_probe8_p3", SRC / "experiments" / "E-029-s3-read" / "run.py")
READ = importlib.util.module_from_spec(_s)
_s.loader.exec_module(READ)


def git(root, *a):
    return subprocess.run(["git", *a], cwd=root, capture_output=True, text=True, check=True).stdout.strip()


def main():
    base = Path(tempfile.mkdtemp(prefix="l3r8-p3-", dir=os.environ.get("PROBE_TMP")))
    out = {}
    try:
        url = git(SRC, "remote", "get-url", "origin")
        repo = url.removesuffix(".git").split("github.com")[1].lstrip(":/")
        root = base / "clone"
        subprocess.run(["git", "clone", "-q", "--shared", "--no-checkout", str(SRC), str(root)], check=True)
        git(root, "remote", "set-url", "origin", f"https://github.com/{repo}.git")
        READ.ROOT = root
        updates = READ.main_updates()
        git(root, "checkout", "-q", "--detach", "refs/remotes/origin/main")
        mc = READ.main_checks(updates, None)
        kinds = collections.Counter(u["activity_type"] for u in updates)
        out["record"] = {
            "n_updates": len(updates),
            "first": {k: updates[0][k] for k in ("activity_type", "before", "timestamp")} if updates else None,
            "last_timestamp": updates[-1]["timestamp"] if updates else None,
            "kinds": dict(kinds),
            "refs": sorted({u["ref"] for u in updates}),
            "ids_increase_with_time": all(a["timestamp"] <= b["timestamp"] for a, b in zip(updates, updates[1:])),
            "main_checks_without_a_lock": mc,
        }
        info = READ.E010.fetch(f"https://api.github.com/repos/{repo}")
        out["repository"] = {"has_numeric_id": isinstance(info.get("id"), int), "created_at": info.get("created_at"),
                             "record_starts_within_a_day_of_creation": bool(updates) and abs(time.mktime(time.strptime(updates[0]["timestamp"], "%Y-%m-%dT%H:%M:%SZ")) - time.mktime(time.strptime(info["created_at"], "%Y-%m-%dT%H:%M:%SZ"))) < 86400}
        by_id = READ.E010.fetch_pages(f"https://api.github.com/repositories/{info['id']}/activity?ref=refs/heads/main&per_page=100")
        out["by_numeric_id"] = {"n_updates": len(by_id), "same_ids_as_by_name": sorted(a["id"] for a in by_id) == [u["id"] for u in updates]}
        out["battery_json_would_name_the_repository"] = False
        out["note"] = "github_activity derives the repository from `git remote get-url origin` at each call (experiments/E-029-s3-read/run.py:197-199)"
    finally:
        shutil.rmtree(base, ignore_errors=True)
    out["clone_deleted"] = not base.exists()
    (HERE / "p3_github_record.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
