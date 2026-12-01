"""tools/overlook.py: what it reads from the record, how it signs, and that repeats are idempotent."""

import hashlib
import hmac
import importlib.util
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("overlook", ROOT / "tools" / "overlook.py")
O = importlib.util.module_from_spec(spec)
spec.loader.exec_module(O)


def test_result_lines_in_every_format_the_record_uses():
    assert O.result_line("# E-1\n\n**Result: L0.1 passes.** (`raw/summary.json`)\n") == "L0.1 passes."
    assert O.result_line("**Result. Kept, 4 of 4.**\n") == "Kept, 4 of 4."
    assert O.result_line("**Result. (a) holds, (b) fails.** All four learned it.\n") == "(a) holds, (b) fails."
    assert O.result_line("**Result.** Passed: all six correct (`raw/summary.json`). More.\n") == "Passed: all six correct."
    assert O.result_line("**Result.** HA is kept (3 of 3); HL is not (0 of 3). Then\n") == "HA is kept (3 of 3); HL is not (0 of 3)."
    assert O.result_line("**Result.** (`raw/<id>.json`)\n\n| a | b |\n") == ""
    assert O.result_line("**Result.** (`raw/<id>.json`; k70 and k50 are the smallest\n") == ""
    assert O.result_line("**Result.**\n\n| policy | AK |\n") == ""
    assert O.result_line("## Result\n\nText.\n") == ""


def test_an_experiment_event_names_the_result_or_the_title_and_its_id_follows_the_result():
    text = "# E-024 (development pilot): a claim\n\n**Result. H-006 survives.**\n"
    e = O.experiment_event("E-024-rid-claim", text, "2026-12-01T16:32:05Z", "abc")
    assert (e["type"], e["summary"], e["props"]["experiment"]) == ("experiment.recorded", "E-024: H-006 survives.", "E-024")
    assert O.experiment_event("E-024-rid-claim", text, "2026-12-01T16:32:05Z", "abc")["id"] == e["id"]
    assert O.experiment_event("E-024-rid-claim", text, "2026-12-01T16:32:05Z", "def")["id"] != e["id"]
    bare = O.experiment_event("E-002-probes", "# E-002: linear probes\n\n**Result.** (`raw/x.json`)\n", "2026-11-30T22:10:09Z", "x")
    assert bare["summary"] == "E-002: linear probes"
    assert len(O.experiment_event("E-9-x", "**Result. " + "word " * 80 + ".**", "t", "b")["summary"]) == O.SUMMARY_MAX


def test_status_facts():
    text = "**Ladder level reached: Level 2** (claimed)\n| Level 0 | **Claimed 2026-11-30.** L0.1 |\n| Level 2 | **Claimed 2026-12-01.** |\n| Compute | About 1,560 CPU-hours so far |\n"
    assert O.status_facts(text) == {"level": 2, "cpu_hours": 1560.0, "claimed": {0: "2026-11-30", 2: "2026-12-01"}}
    assert O.level_event(2, "2026-12-01")["id"] == O.level_event(2, "2026-12-01")["id"] != O.level_event(1, "2026-12-01")["id"]


def test_the_signature_is_overlooks_wire_protocol():
    body = '{"events":[]}'
    want = hmac.new(b"s3cret", b"1700000000000." + body.encode(), hashlib.sha256).hexdigest()
    assert O.sign("s3cret", "1700000000000", body) == "v1=" + want


def test_the_key_comes_from_the_environment_then_dotenv_and_is_optional(tmp_path):
    dotenv = tmp_path / ".env"
    assert O.key_from({}, dotenv) is None
    dotenv.write_text("# a comment\nOVERLOOK_KEY=ov_abc123def456.sec.ret\n")
    assert O.key_from({}, dotenv) == ("abc123def456", "sec.ret")
    assert O.key_from({"OVERLOOK_KEY": "ov_fromenv0001.s"}, dotenv) == ("fromenv0001", "s")
    assert O.key_from({"OVERLOOK_KEY": "nonsense"}, tmp_path / "none") is None


def test_the_batch_sends_only_recent_committed_results():
    now = datetime(2026, 12, 1, 22, 0, tzinfo=timezone.utc)
    b = O.batch(now)
    assert all(e["type"] in ("experiment.recorded", "level.claimed") for e in b["events"])
    assert all(datetime.fromisoformat(e["at"].replace("Z", "+00:00")) >= now - O.MAX_AGE for e in b["events"])
    assert len({e["id"] for e in b["events"]}) == len(b["events"])
    keys = {m["key"] for m in b["metrics"]}
    assert keys == {"custom.experiments_recorded", "custom.ladder_level", "custom.cpu_hours"}
    assert O.batch(now) == b  # repeatable
