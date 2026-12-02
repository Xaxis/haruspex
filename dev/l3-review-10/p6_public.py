"""Probe 6 (review 10): the public sources E-029 reads, read-only, with a generic client name.

1. GitHub's activity list for main of the repository PR-008 names: how many updates, their kinds,
   whether it starts at main's creation and is unbroken, and how often main moves (each update of
   main between a checkout's pull and `--battery`'s check refuses the draw until the next pull,
   and `main_record_ends_at_origin` waits for GitHub's list to catch up).
2. The two drand relays: the named fields E-029 keeps (INFO_FIELDS, BEACON_FIELDS), present in each
   answer, and any response header that announces a deprecation or a sunset of the endpoint.
"""

import calendar
import json
import time
import urllib.request
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = "Xaxis/haruspex"
RELAYS = ("https://api.drand.sh", "https://drand.cloudflare.com")
CHAIN = "8990e7a9aaed2ffed73dbd7092123d6f289930540d7651336225dc172e51b2ce"
UA = {"User-Agent": "review-probe", "Accept": "application/json"}


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read()), dict(r.headers)


def pages(url):
    items = []
    while url:
        body, headers = get(url)
        items += body
        links = dict(reversed(part.split(";")) for part in headers.get("Link", "").split(",") if ";" in part)
        url = links.get(' rel="next"', "").strip().strip("<>")
    return items


def main():
    out = {"read_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    repo, _ = get(f"https://api.github.com/repos/{REPO}")
    acts = sorted(pages(f"https://api.github.com/repos/{REPO}/activity?ref=refs/heads/main&per_page=100"), key=lambda a: a["id"])
    ts = [calendar.timegm(time.strptime(a["timestamp"], "%Y-%m-%dT%H:%M:%SZ")) for a in acts]
    days = Counter(a["timestamp"][:10] for a in acts)
    gaps = sorted(b - a for a, b in zip(ts, ts[1:]))
    out["github"] = {
        "id": repo["id"],
        "updates_of_main": len(acts),
        "kinds": dict(Counter(a["activity_type"] for a in acts)),
        "starts_at_creation": bool(acts) and acts[0]["activity_type"] == "branch_creation" and acts[0]["before"] == "0" * 40,
        "unbroken": all(b["before"] == a["after"] for a, b in zip(acts, acts[1:])),
        "first": acts[0]["timestamp"] if acts else None,
        "last": acts[-1]["timestamp"] if acts else None,
        "updates_per_day_last_7_days_listed": dict(sorted(days.items())[-7:]),
        "median_seconds_between_updates": gaps[len(gaps) // 2] if gaps else None,
        "share_of_gaps_under_10_minutes": round(sum(g < 600 for g in gaps) / len(gaps), 3) if gaps else None,
        "timestamp_seconds_mod_30_of_last_20": [int(t) % 30 for t in ts[-20:]],
    }
    relays = {}
    for r in RELAYS:
        try:
            info, h1 = get(f"{r}/{CHAIN}/info")
            beacon, h2 = get(f"{r}/{CHAIN}/public/latest")
            relays[r] = {
                "info_fields": sorted(info), "has_named_info_fields": all(k in info for k in ("hash", "genesis_time", "period", "public_key")),
                "beacon_fields": sorted(beacon), "has_named_beacon_fields": all(k in beacon for k in ("round", "randomness", "signature")),
                "deprecation_headers": {k: v for k, v in {**h1, **h2}.items() if k.lower() in ("deprecation", "sunset", "warning", "link")},
            }
        except Exception as e:  # noqa: BLE001
            relays[r] = f"{type(e).__name__}: {e}"
    out["relays"] = relays
    text = json.dumps(out, indent=1)
    (HERE / "p6_public.json").write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
