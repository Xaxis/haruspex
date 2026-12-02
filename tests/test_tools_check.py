"""The public-record check (tools/check.py) looks at every tracked text file, whatever its suffix."""

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("check", ROOT / "tools" / "check.py")
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)


def test_text_is_recognized_by_content_not_only_by_suffix(tmp_path):
    timing = tmp_path / "p1.time"
    timing.write_text('\tCommand being timed: "python p1.py"\n')
    log = tmp_path / "run.log"
    log.write_text("trained\n")
    weights = tmp_path / "weights.pt"
    weights.write_bytes(b"PK\x03\x04\x00\x00binary")
    latin = tmp_path / "data.bin"
    latin.write_bytes(bytes([0xFF, 0xFE, 0x41]))
    assert C.is_text(timing) and C.is_text(log)
    assert not C.is_text(weights) and not C.is_text(latin)
    assert C.is_text(tmp_path / "missing.md")  # a known suffix needs no reading


def test_a_local_path_in_an_unlisted_suffix_is_caught():
    home = "/" + "home"  # assembled, so this file holds no local path itself
    assert C.LOCAL.search(f'Command being timed: "{home}/someone/.venv/bin/python run.py"')
