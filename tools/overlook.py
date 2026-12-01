#!/usr/bin/env python3
"""Tells Overlook, the owner's project dashboard, what the public record now says. Standard
library only.

    python3 tools/overlook.py              push the batch (safe to repeat)
    python3 tools/overlook.py --dry-run    print it instead

It sends nothing the repository does not already publish:

- an `experiment.recorded` event for each experiment's `result.md`, at the time of the last commit
  that changed it: its title and its result line;
- a `level.claimed` event for each level `STATUS.md` marks as claimed, on that date;
- the metrics `custom.ladder_level`, `custom.cpu_hours` and `custom.experiments_recorded` (Overlook
  takes any key outside its catalog only with the `custom.` prefix).

Every event's id is fixed by what it records (the experiment and its committed result, or the
level), so a repeat is stored once and a changed result is a new event. Overlook keeps events from
the last 30 days, so older ones are not sent. The key, `OVERLOOK_KEY` (`ov_<keyId>.<secret>`), comes
from the environment or from the repository's `.env`, which git ignores; without one this does
nothing. The site deploy (`site/deploy.sh`) runs it after a deploy is proven live.
"""

from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
URL = "https://overlook.technology/api/ingest"
NAMESPACE = uuid.UUID("5b0c3f8e-7a51-4e0b-9d3c-2f6a1e8b4c70")  # this repository's event ids
MAX_AGE = timedelta(days=29)
MAX_EVENTS = 100
SUMMARY_MAX = 200


def key_from(env: dict[str, str], dotenv: Path) -> tuple[str, str] | None:
    raw = env.get("OVERLOOK_KEY", "")
    if not raw and dotenv.exists():
        for line in dotenv.read_text().splitlines():
            if line.startswith("OVERLOOK_KEY="):
                raw = line.split("=", 1)[1].strip()
    key_id, _, secret = raw.removeprefix("ov_").partition(".")
    return (key_id, secret) if key_id and secret else None


def sign(secret: str, timestamp: str, body: str) -> str:
    return "v1=" + hmac.new(secret.encode(), f"{timestamp}.{body}".encode(), hashlib.sha256).hexdigest()


def _clip(s: str) -> str:
    s = re.sub(r"[*`]", "", " ".join(s.split()))
    return s if len(s) <= SUMMARY_MAX else s[: SUMMARY_MAX - 3].rstrip() + "..."


def result_line(text: str) -> str:
    """The first sentence of a result.md's bold **Result** line, or "" when it has none (a table, a
    file reference or a section follows instead)."""
    m = re.search(r"^\*\*Result[.:]?\s*(.*?)\*\*(.*)$", text, re.M)
    if not m:
        return ""
    s = m.group(1).strip() or m.group(2).strip()
    if s.startswith(("(`", "|")):
        return ""
    s = re.sub(r"\s+([.,;:])", r"\1", re.sub(r"\([^()]*`[^()]*\)", "", s)).strip()
    first = re.match(r"(.+?[.!?])(\s|$)", s)
    return first.group(1) if first else s


def experiment_event(name: str, text: str, at: str, blob: str) -> dict:
    """The event for one experiment's committed result.md."""
    title = next((ln[2:] for ln in text.splitlines() if ln.startswith("# ")), name)
    result = result_line(text)
    exp = re.match(r"E-\d+", name).group(0)
    return {
        "id": str(uuid.uuid5(NAMESPACE, f"experiment:{name}:{blob}")),
        "type": "experiment.recorded",
        "at": at,
        "summary": _clip(f"{exp}: {result}" if result else title),
        "props": {"experiment": exp, "title": _clip(title)},
    }


def status_facts(text: str) -> dict:
    """The ladder level reached, the levels claimed with their dates, and the compute so far."""
    level = re.search(r"Ladder level reached: Level (\d)", text)
    compute = re.search(r"About ([\d,]+) CPU-hours", text)
    claimed = {int(n): d for n, d in re.findall(r"^\| Level (\d) \| \*\*Claimed (\d{4}-\d\d-\d\d)", text, re.M)}
    return {"level": int(level.group(1)) if level else None, "cpu_hours": float(compute.group(1).replace(",", "")) if compute else None, "claimed": claimed}


def level_event(level: int, date: str) -> dict:
    return {"id": str(uuid.uuid5(NAMESPACE, f"level:{level}")), "type": "level.claimed", "at": f"{date}T12:00:00Z", "summary": f"Level {level} claimed", "props": {"level": level}}


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


def batch(now: datetime) -> dict:
    events, recorded = [], 0
    for path in sorted((ROOT / "experiments").glob("E-*/result.md")):
        rel = path.relative_to(ROOT).as_posix()
        at = _git("log", "-1", "--format=%cI", "--", rel)
        if not at:
            continue  # not committed yet
        recorded += 1
        when = datetime.fromisoformat(at)
        if now - when > MAX_AGE:
            continue
        blob = _git("rev-parse", f"HEAD:{rel}")
        events.append(experiment_event(path.parent.name, _git("show", f"HEAD:{rel}"), when.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"), blob))
    facts = status_facts(_git("show", "HEAD:STATUS.md"))
    for level, date in sorted(facts["claimed"].items()):
        if now - datetime.fromisoformat(f"{date}T12:00:00+00:00") <= MAX_AGE:
            events.append(level_event(level, date))
    stamp = now.isoformat().replace("+00:00", "Z")
    metrics = [{"key": "custom.experiments_recorded", "value": recorded, "at": stamp, "period": "point"}]
    if facts["level"] is not None:
        metrics.append({"key": "custom.ladder_level", "value": facts["level"], "at": stamp, "period": "point"})
    if facts["cpu_hours"] is not None:
        metrics.append({"key": "custom.cpu_hours", "value": facts["cpu_hours"], "at": stamp, "period": "point"})
    return {"events": events, "metrics": metrics}


def push(key: tuple[str, str], body: dict) -> dict:
    raw = json.dumps(body, separators=(",", ":"))
    ts = str(int(time.time() * 1000))
    req = urllib.request.Request(URL, data=raw.encode(), method="POST", headers={"content-type": "application/json", "x-overlook-key": key[0], "x-overlook-timestamp": ts, "x-overlook-signature": sign(key[1], ts, raw)})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read() or b"{}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    b = batch(datetime.now(timezone.utc))
    if a.dry_run:
        print(json.dumps(b, indent=1))
        return 0
    key = key_from(dict(os.environ), ROOT / ".env")
    if key is None:
        print("overlook: no OVERLOOK_KEY, nothing sent")
        return 0
    totals = {"accepted": 0, "duplicates": 0, "rejected": 0}
    chunks = [b["events"][i : i + MAX_EVENTS] for i in range(0, len(b["events"]), MAX_EVENTS)] or [[]]
    try:
        for i, chunk in enumerate(chunks):
            r = push(key, {"events": chunk, **({"metrics": b["metrics"]} if i == 0 else {})})
            for k in totals:
                totals[k] += int(r.get(k, 0))
    except (urllib.error.URLError, TimeoutError, ValueError) as e:
        print(f"overlook: push failed ({e})", file=sys.stderr)
        return 1
    print(f"overlook: {len(b['events'])} events and {len(b['metrics'])} metrics sent; {totals['accepted']} accepted, {totals['duplicates']} already there, {totals['rejected']} rejected")
    return 0 if totals["rejected"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
