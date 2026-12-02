"""Probe 7 (review 9): how far back GitHub's activity list reaches, read-only.

E-029 requires GitHub's record of main to begin at main's creation, at the battery and again at the
verdicts and L3.6 (`main_recorded_from_its_creation`). GitHub documents no retention for the list.
For two long-lived public repositories, the oldest entry the list returns for their default branch
(`direction=asc`, one entry), beside the repository's creation date. Four unauthenticated requests.
"""

import json
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
UA = {"User-Agent": "review-probe", "Accept": "application/vnd.github+json"}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return json.loads(r.read())


out = {}
for name in ("python/cpython", "git/git"):
    repo = get(f"https://api.github.com/repos/{name}")
    ref = f"refs/heads/{repo['default_branch']}"
    oldest = get(f"https://api.github.com/repos/{name}/activity?ref={ref}&direction=asc&per_page=1")
    out[name] = {"created_at": repo["created_at"], "oldest_entry": {k: oldest[0].get(k) for k in ("activity_type", "timestamp")} if oldest else None}
(HERE / "p7_activity_retention.json").write_text(json.dumps(out, indent=1) + "\n")
print(json.dumps(out, indent=1))
