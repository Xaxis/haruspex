"""Level 3's freeze check (`harness/freeze.py`) in a temporary repository: a clean registration
passes, and each way the sixth review found to change code under the freeze is refused."""

import importlib.util
import shutil
import subprocess
from pathlib import Path

import pytest

from harness import freeze

ROOT = Path(__file__).resolve().parent.parent
PR = '+++\nid = "PR-008"\nstatus = "{}"\n+++\n\n# PR-008\n'
PLANT = """import importlib.util
from pathlib import Path

_s = importlib.util.spec_from_file_location("step_by_path", Path(__file__).parent / "step.py")
STEP = importlib.util.module_from_spec(_s)
_s.loader.exec_module(STEP)
"""


def sh(root, *args):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=root, capture_output=True, text=True, check=True).stdout.strip()


def commit(root, message):
    sh(root, "add", "-A")
    sh(root, "commit", "-q", "-m", message)
    return sh(root, "rev-parse", "HEAD")


def load(root, rel, name):
    spec = importlib.util.spec_from_file_location(name, root / rel)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def set_v1(root, v1, extra=""):
    p = root / freeze.ME
    lines = p.read_text().splitlines()
    assert sum(ln.startswith("V1 = ") for ln in lines) == 1
    p.write_text("\n".join(f'V1 = "{v1}"{extra}' if ln.startswith("V1 = ") else ln for ln in lines) + "\n")


@pytest.fixture
def repo(tmp_path):
    """A repository frozen at v1 and registered by its child; the planter's module loaded."""
    sh(tmp_path, "init", "-q")
    (tmp_path / ".gitignore").write_text("__pycache__/\n")
    (tmp_path / "harness").mkdir()
    shutil.copy(ROOT / freeze.ME, tmp_path / freeze.ME)
    (tmp_path / "harness" / "plant.py").write_text(PLANT)
    (tmp_path / "harness" / "step.py").write_text("def f():\n    return 1\n")
    (tmp_path / "research" / "prereg").mkdir(parents=True)
    (tmp_path / freeze.PREREG).write_text(PR.format("draft"))
    v1 = commit(tmp_path, "freeze")
    set_v1(tmp_path, v1)
    (tmp_path / freeze.PREREG).write_text(PR.format("registered"))
    reg = commit(tmp_path, "register")
    return {"root": tmp_path, "v1": v1, "reg": reg, "mods": [load(tmp_path, "harness/plant.py", "plant_t")]}


def problems(r, v1=None):
    return freeze.problems(r["root"], r["v1"] if v1 is None else v1, start=r["mods"])


def test_a_clean_registration_passes(repo):
    assert problems(repo) == []
    assert freeze.registering_commit(repo["root"], repo["v1"]) == repo["reg"]
    assert freeze.loaded(repo["root"], repo["mods"]) == ["harness/plant.py", "harness/step.py"]  # step: loaded by path, held by plant


def test_unset_or_malformed_v1_is_refused(repo):
    assert freeze.problems(repo["root"], None) == ["V1 is not set: Level 3 is not frozen"]
    assert "not a full commit hash" in problems(repo, repo["v1"][:12])[0]


def test_code_after_the_freeze_is_refused_committed_or_not(repo):
    step = repo["root"] / "harness" / "step.py"
    step.write_text("def f():\n    return 2\n")
    assert problems(repo) == ["changed since V1: harness/step.py"]
    commit(repo["root"], "change")
    assert problems(repo) == ["changed since V1: harness/step.py"]


def test_an_untracked_module_is_refused(repo):
    (repo["root"] / "harness" / "shadow.py").write_text("X = 1\n")
    m = load(repo["root"], "harness/shadow.py", "shadow_t")
    assert freeze.problems(repo["root"], repo["v1"], start=[*repo["mods"], m]) == ["untracked: harness/shadow.py"]


def test_code_on_the_v1_line_is_refused(repo):
    set_v1(repo["root"], repo["v1"], "; import os")
    assert any("freeze.py" in p for p in problems(repo))


def test_repointing_v1_at_a_later_commit_is_refused(repo):
    (repo["root"] / "harness" / "step.py").write_text("def f():\n    return 2\n")
    later = commit(repo["root"], "change")
    set_v1(repo["root"], later)
    commit(repo["root"], "re-point")
    p = problems(repo, later)
    assert any("V1 was already set at V1" in x for x in p)
    assert any("commits after V1" in x for x in problems(repo))


def test_a_registration_that_is_not_v1s_child_or_does_more_is_refused(repo):
    root = repo["root"]
    sh(root, "reset", "-q", "--hard", repo["v1"])
    (root / "notes.md").write_text("x\n")
    commit(root, "between")
    set_v1(root, repo["v1"])
    (root / freeze.PREREG).write_text(PR.format("registered"))
    commit(root, "register late")
    assert any("not V1's child" in x for x in problems(repo))
    sh(root, "reset", "-q", "--hard", repo["v1"])
    set_v1(root, repo["v1"])
    (root / freeze.PREREG).write_text(PR.format("registered"))
    (root / "harness" / "step.py").write_text("def f():\n    return 3\n")
    commit(root, "register and change")
    assert any("changes more than" in x for x in problems(repo))
    sh(root, "reset", "-q", "--hard", repo["v1"])
    set_v1(root, repo["v1"])
    commit(root, "set without registering")
    assert any("does not register PR-008" in x for x in problems(repo))


def test_run_records_must_be_clean_at_frozen_code(repo):
    root, v1, reg = repo["root"], repo["v1"], repo["reg"]
    assert freeze.code_problems(root, v1, {"commit": reg, "dirty": False}) == []
    assert freeze.code_problems(root, v1, {"commit": reg, "dirty": True}) == ["dirty"]
    (root / "harness" / "step.py").write_text("def f():\n    return 2\n")
    later = commit(root, "change")
    assert freeze.code_problems(root, v1, {"commit": later, "dirty": False}) == [f"changed since V1 at {later[:12]}: harness/step.py"]
    assert "not in this repository" in freeze.code_problems(root, v1, {"commit": "0" * 40, "dirty": False})[0]
