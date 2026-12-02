"""Level 3's freeze check (`harness/freeze.py`) in a temporary repository: a clean registration
passes, and each way the sixth, seventh and eighth reviews found to run changed code under the
freeze is refused. History is read in full: a merge hides no commit. The import guard is tested on
the real steps in test_e029_suite.py."""

import hashlib
import importlib.util
import py_compile
import shutil
import subprocess
import sys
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


def unset_v1(root):
    p = root / freeze.ME
    p.write_text("\n".join("V1 = None  # set by the commit that registers PR-008, and only by it" if ln.startswith("V1 = ") else ln for ln in p.read_text().splitlines()) + "\n")


@pytest.fixture
def repo(tmp_path, monkeypatch):
    """A repository frozen at v1 and registered by its child; the planter's module loaded, compiled
    from source under this run's bytecode directory as the steps' scripts arrange."""
    monkeypatch.setattr(sys, "pycache_prefix", str(tmp_path / "pyc"))
    root = tmp_path / "repo"
    root.mkdir()
    sh(root, "init", "-q")
    (root / ".gitignore").write_text("__pycache__/\n")
    (root / "harness").mkdir()
    shutil.copy(ROOT / freeze.ME, root / freeze.ME)
    unset_v1(root)
    (root / "harness" / "plant.py").write_text(PLANT)
    (root / "harness" / "step.py").write_text("def f():\n    return 1\n")
    (root / "research" / "prereg").mkdir(parents=True)
    (root / freeze.PREREG).write_text(PR.format("draft"))
    v1 = commit(root, "freeze")
    set_v1(root, v1)
    (root / freeze.PREREG).write_text(PR.format("registered"))
    reg = commit(root, "register")
    return {"root": root, "v1": v1, "reg": reg, "mods": [load(root, "harness/plant.py", "plant_t")]}


def problems(r, v1=None, mods=None):
    return freeze.problems(r["root"], r["v1"] if v1 is None else v1, start=r["mods"] if mods is None else mods)


def ran(r):
    return freeze.hashes(r["root"], r["mods"])


def test_a_clean_registration_passes(repo):
    assert problems(repo) == []
    assert freeze.registering_commit(repo["root"], repo["v1"]) == repo["reg"]
    assert freeze.loaded(repo["root"], repo["mods"]) == ["harness/plant.py", "harness/step.py"]  # step: loaded by path, held by plant
    assert set(ran(repo)) == {"harness/plant.py", "harness/step.py", freeze.ME}


def test_unset_or_malformed_v1_is_refused(repo):
    assert freeze.problems(repo["root"], None) == ["V1 is not set: Level 3 is not frozen"]
    assert "not a full commit hash" in problems(repo, repo["v1"][:12])[0]


def test_code_after_the_freeze_is_refused_committed_or_not(repo):
    step = repo["root"] / "harness" / "step.py"
    step.write_text("def f():\n    return 2\n")
    assert problems(repo) == ["changed since V1: harness/step.py"]
    commit(repo["root"], "change")
    assert problems(repo) == ["changed since V1: harness/step.py"]


def test_a_module_not_in_v1_is_refused(repo):
    (repo["root"] / "harness" / "shadow.py").write_text("X = 1\n")
    m = load(repo["root"], "harness/shadow.py", "shadow_t")
    assert problems(repo, mods=[*repo["mods"], m]) == ["not in V1: harness/shadow.py"]
    commit(repo["root"], "shadow")
    assert problems(repo, mods=[*repo["mods"], m]) == ["not in V1: harness/shadow.py"]


@pytest.mark.parametrize("how", ["assume-unchanged", "skip-worktree", "clean filter"])
def test_index_flags_and_filters_do_not_hide_a_change(repo, how):
    """The seventh review's Y2: git's view of the working tree is not consulted."""
    root, step = repo["root"], repo["root"] / "harness" / "step.py"
    if how == "clean filter":
        (root / ".git" / "info" / "attributes").write_text("harness/step.py filter=same\n")
        sh(root, "config", "filter.same.clean", f"git cat-file blob {repo['v1']}:harness/step.py")
    else:
        sh(root, "update-index", f"--{how}", "harness/step.py")
    step.write_text("def f():\n    return 2\n")
    assert problems(repo) == ["changed since V1: harness/step.py"]


def test_bytecode_on_disk_is_never_used(repo, monkeypatch):
    """Y2: a planted .pyc that Python would prefer to the source. Under the run's bytecode directory
    the source is compiled instead; a module loaded otherwise is refused."""
    root, step = repo["root"], repo["root"] / "harness" / "step.py"
    st = step.stat()
    changed = root / "changed.py"
    changed.write_text("def f():\n    return 666\n")
    monkeypatch.setattr(sys, "pycache_prefix", None)
    pyc = Path(importlib.util.cache_from_source(str(step)))
    py_compile.compile(str(changed), cfile=str(pyc), dfile=str(step))
    data = bytearray(pyc.read_bytes())
    data[8:12], data[12:16] = int(st.st_mtime).to_bytes(4, "little"), (st.st_size & 0xFFFFFFFF).to_bytes(4, "little")
    pyc.write_bytes(bytes(data))
    planted = load(root, "harness/step.py", "step_planted")
    assert planted.f() == 666  # what the review found: Python runs the planted bytecode
    monkeypatch.setattr(sys, "pycache_prefix", str(root.parent / "pyc"))
    assert problems(repo, mods=[*repo["mods"], planted]) == ["not compiled from source in this run: harness/step.py"]
    monkeypatch.setattr(sys, "pycache_prefix", str(root.parent / "pyc-fresh"))
    assert load(root, "harness/step.py", "step_fresh").f() == 1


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
    assert any("sets V1 otherwise" in x for x in problems(repo))


def test_a_second_registration_is_refused(repo):
    """The seventh review's M3: change the code, unset V1 and the status, and register again."""
    root = repo["root"]
    unset_v1(root)
    (root / freeze.PREREG).write_text(PR.format("draft"))
    (root / "harness" / "step.py").write_text("def f():\n    return 2\n")
    v1b = commit(root, "unfreeze and change")
    set_v1(root, v1b)
    (root / freeze.PREREG).write_text(PR.format("registered"))
    commit(root, "register again")
    assert any("2 commits in the history set V1" in x for x in problems(repo, v1b))


def test_a_second_registration_brought_in_by_a_merge_is_refused(repo):
    """The eighth review's Z1 (its probe's case F): a side branch from V1 changes the code, sets V1
    to that commit and registers it, and main is merged in with the side first. git log's
    simplification of freeze.py's history would show only the side's registration."""
    root = repo["root"]
    main = sh(root, "rev-parse", "--abbrev-ref", "HEAD")
    sh(root, "checkout", "-q", "-b", "side", repo["v1"])
    (root / "harness" / "step.py").write_text("def f():\n    return 2\n")
    v1b = commit(root, "change")
    set_v1(root, v1b)
    (root / freeze.PREREG).write_text(PR.format("registered"))
    reg2 = commit(root, "register the change")
    sh(root, "merge", "-q", "-s", "ours", "--no-edit", main)  # an ordinary merge, the side first
    assert sh(root, "log", "--format=%H", f"{v1b}..HEAD", "--", freeze.ME).split() == [reg2]  # what draft 10 read
    assert freeze.registering_commit(root, v1b) is None
    p = problems(repo, v1b)
    assert any("2 commits in the history set V1" in x for x in p) and any("sets V1 otherwise" in x for x in p)


def test_once_reads_every_side_of_every_merge(repo):
    """The eighth review's Z1: a file the protocol commits once is committed once in the whole
    history; an honest merge of the branch that added it is not a second commit (its probe's G)."""
    root = repo["root"]
    main = sh(root, "rev-parse", "--abbrev-ref", "HEAD")
    sh(root, "checkout", "-q", "-b", "lock")
    (root / "lock.json").write_text("{}\n")
    added = commit(root, "the lock, on a branch")
    sh(root, "checkout", "-q", main)
    sh(root, "merge", "-q", "--no-ff", "--no-edit", "lock")
    assert freeze.once(root, "lock.json") == added and freeze.ever(root, "lock.json")
    merged = sh(root, "rev-parse", "HEAD")
    sh(root, "checkout", "-q", "-b", "again", repo["reg"])
    (root / "lock.json").write_text("{}\n")
    commit(root, "the same lock again")
    sh(root, "merge", "-q", "--no-edit", main)  # the new commit first: git log -- lock.json lists it alone
    assert len(sh(root, "log", "--format=%H", "--", "lock.json").split()) == 1
    assert freeze.once(root, "lock.json") is None
    sh(root, "checkout", "-q", main)
    sh(root, "reset", "-q", "--hard", merged)
    (root / "lock.json").write_text('{"another": 1}\n')
    commit(root, "another lock")
    assert freeze.once(root, "lock.json") is None
    sh(root, "reset", "-q", "--hard", merged)
    sh(root, "rm", "-q", "lock.json")
    commit(root, "dropped")
    assert freeze.once(root, "lock.json") is None and freeze.ever(root, "lock.json")
    (root / "lock.json").write_text("{}\n")
    commit(root, "and added again")
    assert freeze.once(root, "lock.json") is None


def test_a_record_must_list_what_its_step_loads_and_hold_what_ran(repo, monkeypatch):
    """The eighth review's m2 and Z4: a record names at least the files its step must load, and a
    file that changes on disk while a step runs is refused at its end."""
    root, v1, reg = repo["root"], repo["v1"], repo["reg"]
    good = ran(repo)
    assert freeze.code_problems(root, v1, {"commit": reg}, good, need=(freeze.ME, "harness/step.py")) == []
    assert freeze.code_problems(root, v1, {"commit": reg}, {freeze.ME: good[freeze.ME]}, need=(freeze.ME, "harness/step.py")) == ["the record does not list the files its step loaded: ['harness/step.py']"]
    monkeypatch.setattr(freeze, "hashes", lambda: {"a": "1", "b": "2"})
    assert freeze.unchanged({"a": "1"}) == {"a": "1", "b": "2"}
    with pytest.raises(SystemExit, match="changed while it ran"):
        freeze.unchanged({"a": "0"})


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


def test_run_records_are_checked_on_the_files_their_step_loaded(repo):
    root, v1, reg = repo["root"], repo["v1"], repo["reg"]
    clean = {"commit": reg, "dirty": False}
    good = ran(repo)  # what the step recorded when it ran
    assert freeze.code_problems(root, v1, clean, good) == []
    assert freeze.code_problems(root, v1, {**clean, "dirty": True}, good) == []  # the eighth review's Z4: files no step loaded do not count
    assert freeze.code_problems(root, v1, clean, None) == ["the record does not list the files its step loaded: ['harness/freeze.py']"]
    assert "not in this repository" in freeze.code_problems(root, v1, {"commit": "0" * 40, "dirty": False}, good)[0]
    edited = {**good, "harness/step.py": hashlib.sha256(b"def f():\n    return 2\n").hexdigest()}
    assert freeze.code_problems(root, v1, clean, edited) == ["ran changed: harness/step.py"]
    (root / "harness" / "later.py").write_text("X = 1\n")  # the seventh review's Y5: a file no step loaded
    later = commit(root, "a later module")
    assert freeze.code_problems(root, v1, {**clean, "commit": later}, good) == []
    assert freeze.code_problems(root, v1, {**clean, "commit": later}, {**good, "harness/later.py": "x"}) == ["not in V1: harness/later.py"]
    (root / "harness" / "step.py").write_text("def f():\n    return 2\n")
    changed = commit(root, "change")
    assert freeze.code_problems(root, v1, {**clean, "commit": changed}, good) == [f"changed since V1 at {changed[:12]}: harness/step.py"]
