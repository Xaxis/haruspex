"""Probe 3 (review 9): the public sources E-029 reads, as they are today, read-only.

GitHub's repository by the name `level3_score.REPOSITORY` gives, and its id; GitHub's activity list
of refs/heads/main (every page), checked with E-029's own record rules where they need no git
objects; and both drand relays' chain information and one recent beacon, compared as E-029 compares
them (whole JSON objects, `==`). About eight unauthenticated requests, with a generic User-Agent.
"""

import json
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAME, ID = "Xaxis/haruspex", 1477659012  # as harness/level3_score.py:167
CHAIN = "8990e7a9aaed2ffed73dbd7092123d6f289930540d7651336225dc172e51b2ce"
RELAYS = ("https://api.drand.sh", "https://drand.cloudflare.com")
UA = {"User-Agent": "review-probe"}


def get(url, accept="application/json"):
    req = urllib.request.Request(url, headers={**UA, "Accept": accept})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read()), r.headers.get("Link", "")


def pages(url):
    items = []
    while url:
        got, link = get(url, "application/vnd.github+json")
        items += got
        links = dict(reversed(p.split(";")) for p in link.split(",") if ";" in p)
        url = links.get(' rel="next"', "").strip().strip("<>")
    return items


out = {}
repo, _ = get(f"https://api.github.com/repos/{NAME}", "application/vnd.github+json")
out["repository"] = {"id": repo["id"], "id_matches_the_frozen_one": repo["id"] == ID, "full_name": repo["full_name"]}
acts = sorted(pages(f"https://api.github.com/repos/{NAME}/activity?ref=refs/heads/main&per_page=100"), key=lambda a: a["id"])
out["activity"] = {
    "n": len(acts),
    "types": sorted({a["activity_type"] for a in acts}),
    "fields": sorted(set().union(*(a.keys() for a in acts))) if acts else [],
    "first": {k: acts[0].get(k) for k in ("activity_type", "before", "timestamp")} if acts else None,
    "timestamps_parse_as_E029_parses_them": all(bool(time.strptime(a["timestamp"], "%Y-%m-%dT%H:%M:%SZ")) for a in acts),
    "unbroken": all(b["before"] == a["after"] for a, b in zip(acts, acts[1:])),
    "ids_in_time_order": [a["id"] for a in acts] == [a["id"] for a in sorted(acts, key=lambda a: (a["timestamp"], a["id"]))],
}
infos = [get(f"{r}/{CHAIN}/info")[0] for r in RELAYS]
rnd = (int(time.time()) - infos[0]["genesis_time"]) // infos[0]["period"] - 10
beacons = [get(f"{r}/{CHAIN}/public/{rnd}")[0] for r in RELAYS]
out["drand"] = {
    "info_fields": [sorted(i) for i in infos],
    "infos_equal_as_E029_compares": infos[0] == infos[1],
    "info_differences": sorted(k for k in set(infos[0]) | set(infos[1]) if infos[0].get(k) != infos[1].get(k)),
    "round": rnd,
    "beacon_fields": [sorted(b) for b in beacons],
    "beacons_equal_as_E029_compares": beacons[0] == beacons[1],
    "beacon_differences": sorted(k for k in set(beacons[0]) | set(beacons[1]) if beacons[0].get(k) != beacons[1].get(k)),
}
(HERE / "p3_public.json").write_text(json.dumps(out, indent=1) + "\n")
print(json.dumps(out, indent=1))
