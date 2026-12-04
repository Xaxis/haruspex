"""Level 3's freeze check (`harness/freeze.py`) in a temporary repository: a clean registration
passes, and each way the sixth to ninth reviews found to run changed code under the freeze is
refused. History is read in full: a merge hides no commit, and a cut history is refused. The steps'
commits are made one at a time, and a failed one is made when the step runs again. The registering
commit is made and checked by tools/register.py. The import guard is tested on the real steps in
test_e029_suite.py."""

import hashlib
import importlib.util
import json
import os
import py_compile
import shutil
import subprocess
import sys
import threading
import time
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
    p.write_text("\n".join("V1 = None" if ln.startswith("V1 = ") else ln for ln in p.read_text().splitlines()) + "\n")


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


def test_a_removed_output_is_never_held_again_and_one_needs_its_record(repo):
    """The thirteenth review's S-2 (its p1 lock_deleted_then_restored and
    rerun_output_deleted_then_restored): a file removed and brought back is added twice, and an
    output whose commit does not commit its run record can never be made."""
    root = repo["root"]
    (root / "out.json").write_text("{}\n")
    rec = json.dumps({"status": "completed", "output_sha256": hashlib.sha256(b"{}\n").hexdigest(), "wall": 1}) + "\n"
    (root / "rec.json").write_text(rec)
    first = commit(root, "an output with its record")
    assert freeze.held(root, "out.json") == [first] and freeze.recorded(root, "out.json", "rec.json") == [first]
    sh(root, "rm", "-q", "out.json")
    commit(root, "a cleanup")
    assert freeze.held(root, "out.json") == [] and freeze.once(root, "out.json") is None
    (root / "out.json").write_text("{}\n")
    commit(root, "brought back")
    assert freeze.held(root, "out.json") == [] and freeze.ever(root, "out.json")
    sh(root, "reset", "-q", "--hard", repo["reg"])
    (root / "out.json").write_text("{}\n")
    commit(root, "an output alone")
    (root / "rec.json").write_text(rec)
    commit(root, "its record apart")
    assert freeze.held(root, "out.json") != [] and freeze.recorded(root, "out.json", "rec.json") == []
    for bad in ({"status": "failed", "output_sha256": hashlib.sha256(b"{}\n").hexdigest()}, {"status": "completed", "output_sha256": "0" * 64}):
        sh(root, "reset", "-q", "--hard", repo["reg"])
        (root / "out.json").write_text("{}\n")
        (root / "rec.json").write_text(json.dumps(bad) + "\n")
        commit(root, "an output with a record that does not name it as made")  # the fourteenth review's m-1
        assert freeze.held(root, "out.json") != [] and freeze.recorded(root, "out.json", "rec.json") == []


def test_a_step_commits_only_where_the_installed_hooks_are_v1s(repo, monkeypatch):
    """The thirteenth review's S-1: the guard's floor is V1's check, which only V1's pre-push runs,
    so a step refuses to commit in a clone whose installed hooks are not V1's."""
    root = repo["root"]
    (root / "tools").mkdir()
    for f in ("pre-commit", "pre-push"):
        shutil.copy(ROOT / "tools" / f, root / "tools" / f)
    v = commit(root, "the hooks")
    assert freeze.hooks_problems(root, None) == []  # not registered: no rule
    assert freeze.hooks_problems(root, v) == ["pre-commit", "pre-merge-commit", "pre-push"]
    monkeypatch.setattr(freeze, "V1", v)
    (root / "out.json").write_text("{}\n")
    with pytest.raises(SystemExit, match="pre-commit, pre-merge-commit, pre-push hook is not V1's.*install-hooks"):
        freeze.commit(root, "a step", "out.json")
    hooks_dir = root / ".git" / "hooks"
    for f, hook in (("pre-commit", "pre-commit"), ("pre-commit", "pre-merge-commit"), ("pre-push", "pre-push")):
        shutil.copy(root / "tools" / f, hooks_dir / hook)
    assert freeze.hooks_problems(root, v) == []
    (hooks_dir / "pre-push").chmod(0o644)  # V1's bytes, but git would skip it (the fourteenth review's S-1)
    assert freeze.hooks_problems(root, v) == ["pre-push"]
    (hooks_dir / "pre-push").chmod(0o755)
    assert freeze.hooks_problems(root, v) == []
    (hooks_dir / "pre-push").write_text((hooks_dir / "pre-push").read_text().replace("re.M)", ")", 1))  # the review's slip
    assert freeze.hooks_problems(root, v) == ["pre-push"]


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
    assert "not in this checkout's history" in freeze.code_problems(root, v1, {"commit": "0" * 40, "dirty": False}, good)[0]
    sh(root, "checkout", "-q", "-b", "elsewhere")
    (root / "notes.md").write_text("x\n")
    off = commit(root, "a commit main does not hold")
    sh(root, "checkout", "-q", "-")
    assert "not in this checkout's history" in freeze.code_problems(root, v1, {**clean, "commit": off}, good)[0]  # the ninth review's S1
    edited = {**good, "harness/step.py": hashlib.sha256(b"def f():\n    return 2\n").hexdigest()}
    assert freeze.code_problems(root, v1, clean, edited) == ["ran changed: harness/step.py"]
    (root / "harness" / "later.py").write_text("X = 1\n")  # the seventh review's Y5: a file no step loaded
    later = commit(root, "a later module")
    assert freeze.code_problems(root, v1, {**clean, "commit": later}, good) == []
    assert freeze.code_problems(root, v1, {**clean, "commit": later}, {**good, "harness/later.py": "x"}) == ["not in V1: harness/later.py"]
    (root / "harness" / "step.py").write_text("def f():\n    return 2\n")
    changed = commit(root, "change")
    assert freeze.code_problems(root, v1, {**clean, "commit": changed}, good) == [f"changed since V1 at {changed[:12]}: harness/step.py"]


def test_a_cut_history_is_refused(repo, tmp_path):
    """The ninth review's S5: a shallow clone reads a cut history as whole, as grafts do."""
    shallow = tmp_path / "shallow"
    sh(tmp_path, "clone", "-q", "--depth", "1", f"file://{repo['root']}", str(shallow))
    assert sh(shallow, "rev-parse", "--is-shallow-repository") == "true"
    assert freeze.registration(shallow, repo["reg"])[0].startswith("the repository is shallow")
    with pytest.raises(SystemExit, match="cannot be read whole"):
        freeze.once(shallow, freeze.ME)
    (repo["root"] / ".git" / "info" / "grafts").write_text(f"{repo['reg']}\n")
    assert problems(repo) == ["the repository has grafts"]


@pytest.mark.parametrize("what", ["a file", "a folder"])
def test_a_module_linked_from_elsewhere_is_refused(repo, tmp_path, what):
    """The ninth review's B1: a symbolic link at a tracked path brings in code from outside the
    repository. A module is the repository's by where it lies, and a link on its path is refused,
    by the freeze check and by the guard, whether or not the file it points to differs."""
    root, v1 = repo["root"], repo["v1"]
    outside = tmp_path / "outside"
    shutil.copytree(root / "harness", outside)
    (outside / "step.py").write_text("def f():\n    return 22\n")  # another size: the bytecode cached by size and second is not reused
    if what == "a file":
        (root / "harness" / "step.py").unlink()
        (root / "harness" / "step.py").symlink_to(outside / "step.py")
        want = "a symbolic link: harness/step.py"
    else:
        shutil.rmtree(root / "harness")
        (root / "harness").symlink_to(outside)
        want = "a symbolic link: harness/plant.py"
    mod = load(root, "harness/step.py", "step_linked")
    assert mod.f() == 22  # the linked code runs when loaded
    assert want in problems(repo, mods=[*repo["mods"], mod])
    spec = importlib.util.spec_from_file_location("step_spec", root / "harness" / "step.py")
    assert freeze.Guard(root, v1).problem(spec) == ("a symbolic link: harness/step.py")
    (outside / "step.py").write_text("def f():\n    return 1\n")  # the same content as V1's: still a link
    assert freeze.Guard(root, v1).problem(spec) == "a symbolic link: harness/step.py"


def test_a_repository_inside_the_interpreters_environment_is_refused(repo, monkeypatch):
    """The ninth review's B1: under the interpreter's prefix, every module would pass for the
    environment's, so a step refuses to run there."""
    root = repo["root"]
    assert freeze.placed(root) == []
    monkeypatch.setattr(sys, "prefix", str(root.parent))
    assert freeze.placed(root) == ["the repository lies inside the interpreter's environment"]
    assert "the repository lies inside the interpreter's environment" in problems(repo)
    with pytest.raises(SystemExit, match="cannot be checked here"):
        freeze.guard(root, repo["v1"])
    assert freeze.GUARD is None


def test_a_module_loaded_by_path_is_checked_before_it_runs(repo, monkeypatch):
    """The ninth review's B1: the experiments a step loads by path pass no finder, so `load` checks
    them first, and the files they load by path in turn."""
    root, v1 = repo["root"], repo["v1"]
    monkeypatch.setattr(freeze, "GUARD", freeze.Guard(root, v1))
    assert freeze.load("plant_ok", "harness/plant.py", "harness/step.py", root=root).STEP.f() == 1
    marker = root / "RAN"
    (root / "harness" / "step.py").write_text(f"import pathlib\npathlib.Path({str(marker)!r}).write_text('ran')\ndef f():\n    return 2\n")
    with pytest.raises(ImportError, match="not as at V1: harness/step.py"):
        freeze.load("plant_bad", "harness/plant.py", "harness/step.py", root=root)
    assert not marker.exists() and freeze.GUARD.refused == ["not as at V1: harness/step.py"]
    with pytest.raises(SystemExit, match="refused an import"):
        freeze.unchanged({})  # the ninth review's m5: a refusal the step caught still voids it


def test_steps_commit_one_at_a_time_and_a_failed_commit_is_made_again(repo, monkeypatch):
    """The ninth review's S2: steps that end together commit one at a time, a commit waits while
    another git holds the index, and a commit a hook refuses leaves the files to be committed when
    the step runs again."""
    root = repo["root"]
    for k in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{k}_NAME", "t")
        monkeypatch.setenv(f"GIT_{k}_EMAIL", "t@example.invalid")
    hook = root / ".git" / "hooks" / "pre-commit"
    hook.write_text("#!/bin/sh\nsleep 0.3\n")
    hook.chmod(0o755)
    errors = []

    def step(i):
        (root / f"out-{i}.json").write_text(f"{i}\n")
        try:
            freeze.commit(root, f"step {i}", f"out-{i}.json")
        except BaseException as e:  # noqa: BLE001
            errors.append(e)

    threads = [threading.Thread(target=step, args=(i,)) for i in range(6)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert errors == [] and len(sh(root, "log", "--format=%s", "--grep", "^step ").split("\n")) == 6
    index_lock = root / ".git" / "index.lock"
    index_lock.write_text("")
    threading.Timer(2.0, index_lock.unlink).start()
    (root / "late.json").write_text("{}\n")
    freeze.commit(root, "after the index is free", "late.json")
    assert sh(root, "log", "-n1", "--format=%s") == "after the index is free"
    hook.write_text("#!/bin/sh\nexit 1\n")
    (root / "refused.json").write_text("{}\n")
    with pytest.raises(SystemExit, match="run the step again"):
        freeze.commit(root, "refused", "refused.json")
    assert (root / "refused.json").exists() and sh(root, "log", "-n1", "--format=%s") == "after the index is free"
    hook.unlink()
    freeze.commit(root, "made again", "refused.json")
    assert sh(root, "show", "--format=", "--name-only", "HEAD") == "refused.json"


def test_a_step_with_no_git_identity_is_refused_before_it_works(repo, monkeypatch):
    root = repo["root"]
    for k in [k for k in os.environ if k.startswith(("GIT_AUTHOR", "GIT_COMMITTER"))]:
        monkeypatch.delenv(k)
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    sh(root, "config", "user.useConfigOnly", "true")
    subprocess.run(["git", "config", "--unset", "user.name"], cwd=root)
    subprocess.run(["git", "config", "--unset", "user.email"], cwd=root)
    with pytest.raises(SystemExit, match="no identity"):
        freeze.identity(root)
    monkeypatch.setenv("GIT_AUTHOR_NAME", "t")
    monkeypatch.setenv("GIT_AUTHOR_EMAIL", "t@example.invalid")
    monkeypatch.setenv("GIT_COMMITTER_NAME", "t")
    monkeypatch.setenv("GIT_COMMITTER_EMAIL", "t@example.invalid")
    freeze.identity(root)


def hooks(root):
    """The repository's hooks, as tools/install-hooks.sh installs them, which the registering tool
    requires."""
    for f, hook in (("pre-commit", "pre-commit"), ("pre-commit", "pre-merge-commit"), ("pre-push", "pre-push")):
        shutil.copy(ROOT / "tools" / f, root / "tools" / f)
        shutil.copy(ROOT / "tools" / f, root / ".git" / "hooks" / hook)


def _register_tool():
    spec = importlib.util.spec_from_file_location("register_tool", ROOT / "tools" / "register.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_the_registering_commit_is_made_and_checked_by_the_tool(repo, monkeypatch):
    """The ninth review's S4: one wrong character in the registering commit, once pushed, ends Level
    3 in the repository. tools/register.py writes the V1 line exactly, sets PR-008's status, commits
    nothing else, checks the result and undoes the commit if anything is wrong."""
    root, v1 = repo["root"], repo["v1"]
    for k in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{k}_NAME", "t")
        monkeypatch.setenv(f"GIT_{k}_EMAIL", "t@example.invalid")
    tool = _register_tool()
    sh(root, "reset", "-q", "--hard", v1)
    (root / "tools").mkdir()
    (root / "tools" / "check.py").write_text("import sys\nsys.exit(0)\n")  # the repository's public-record check, passing
    hooks(root)
    assert [ln for ln in (root / freeze.ME).read_text().split("\n") if ln.startswith("V1 = ")] == ["V1 = None"]  # the line has nothing after it to keep by mistake
    assert tool.register(root, "0" * 40)[0].startswith("HEAD is not V1")
    (root / freeze.PREREG).write_text(PR.format("draft") + "\nStatus: registered.\n")  # PR-008's text, edited for the commit
    assert tool.register(root, v1) == []
    reg = sh(root, "rev-parse", "HEAD")
    assert sh(root, "rev-parse", "HEAD^") == v1 and freeze.registering_commit(root, v1) == reg
    assert sorted(sh(root, "show", "--format=", "--name-only", "HEAD").split()) == sorted([freeze.ME, freeze.PREREG])
    assert problems(repo) == [] and "Status: registered." in (root / freeze.PREREG).read_text()
    sh(root, "reset", "-q", "--hard", v1)
    (root / freeze.PREREG).write_text('+++\nid = "PR-008"\n+++\n')  # no status line: refused before any commit
    assert tool.register(root, v1)[0].startswith("PR-008's front matter")
    assert sh(root, "rev-parse", "HEAD") == v1


def test_a_registration_that_fails_leaves_the_checkout_as_it_was(repo, monkeypatch, tmp_path):
    """The tenth review's m-1: a failure before the commit (a cut history, the public-record check,
    a hook's refusal) or after it (the freeze's check) leaves nothing committed or staged and both
    files as they were, the hook's refusal as a message."""
    root, v1 = repo["root"], repo["v1"]
    for k in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{k}_NAME", "t")
        monkeypatch.setenv(f"GIT_{k}_EMAIL", "t@example.invalid")
    tool = _register_tool()
    sh(root, "reset", "-q", "--hard", v1)
    (root / "tools").mkdir()
    hooks(root)
    check = root / "tools" / "check.py"
    text = PR.format("draft") + "\nedited before the registration\n"
    (root / freeze.PREREG).write_text(text)
    me = (root / freeze.ME).read_bytes()

    def as_it_was(r=root):
        return sh(r, "rev-parse", "HEAD") == v1 and (r / freeze.ME).read_bytes() == me and sh(r, "diff", "--cached", "--name-only") == ""

    check.write_text("import sys\nprint('an em dash', file=sys.stderr)\nsys.exit(1)\n")
    assert tool.register(root, v1)[0].startswith("the public-record check fails") and as_it_was()
    assert (root / freeze.PREREG).read_text() == text
    check.write_text("import os, sys\nif os.environ.get('GIT_INDEX_FILE'):\n    print('refused by the hook', file=sys.stderr)\n    sys.exit(1)\n")  # refuses inside a commit only
    out = tool.register(root, v1)
    assert out[0].startswith("the commit was refused") and "refused by the hook" in out[0] and as_it_was()
    check.write_text("import sys\nsys.exit(0)\n")
    real = freeze.problems
    monkeypatch.setattr(freeze, "problems", lambda *a, **k: ["found after the commit"])
    assert tool.register(root, v1) == ["found after the commit"] and as_it_was() and (root / freeze.PREREG).read_text() == text
    monkeypatch.setattr(freeze, "problems", real)
    shallow = tmp_path / "shallow"
    sh(root, "commit", "-q", "-am", "PR-008's text")
    sh(tmp_path, "clone", "-q", "--depth", "1", f"file://{root}", str(shallow))
    head, before = sh(shallow, "rev-parse", "HEAD"), (shallow / freeze.ME).read_bytes()
    assert "shallow" in tool.register(shallow, head)[0]
    assert sh(shallow, "rev-parse", "HEAD") == head and (shallow / freeze.ME).read_bytes() == before


def test_the_registration_needs_v1s_author_and_the_hooks_and_survives_a_held_index(repo, monkeypatch):
    """The eleventh review's S-3: the tool registered under git's default identity, which then binds
    every step. m-2: another git holding the index left both files changed and the tool dead. And
    the registering push is the first the guard judges, so the clone must have the hooks."""
    root, v1 = repo["root"], repo["v1"]
    for k in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{k}_NAME", "t")
        monkeypatch.setenv(f"GIT_{k}_EMAIL", "t@example.invalid")
    tool = _register_tool()
    sh(root, "reset", "-q", "--hard", v1)
    (root / "tools").mkdir()
    (root / "tools" / "check.py").write_text("import sys\nsys.exit(0)\n")
    me, text = (root / freeze.ME).read_bytes(), (root / freeze.PREREG).read_text()

    def as_it_was():
        return sh(root, "rev-parse", "HEAD") == v1 and (root / freeze.ME).read_bytes() == me and (root / freeze.PREREG).read_text() == text

    assert "lacks the repository's pre-commit hook" in tool.register(root, v1)[0] and as_it_was()
    hooks(root)
    (root / ".git" / "hooks" / "pre-merge-commit").unlink()
    assert "lacks the repository's pre-merge-commit hook" in tool.register(root, v1)[0] and as_it_was()  # the twelfth review's m-3
    hooks(root)
    (root / ".git" / "hooks" / "pre-push").chmod(0o644)  # the right bytes, but git would not run it (the fifteenth review's m-5)
    assert "git would not run it" in tool.register(root, v1)[0] and as_it_was()
    hooks(root)
    monkeypatch.setenv("GIT_AUTHOR_NAME", "someone else")
    assert "not V1's author" in tool.register(root, v1)[0] and as_it_was()
    monkeypatch.setenv("GIT_AUTHOR_NAME", "t")
    lock = root / ".git" / "index.lock"
    lock.write_text("")  # another git holds the index
    out = tool.register(root, v1, tries=1)
    assert out[0].startswith("the commit was refused") and any("failed" in x and "the files are written back" in x for x in out) and as_it_was()
    lock.unlink()
    assert tool.register(root, v1) == [] and freeze.registering_commit(root, v1) == sh(root, "rev-parse", "HEAD")


def test_steps_sharing_a_clone_fetch_one_at_a_time(repo, tmp_path):
    """The eleventh review's m-3: of twelve fetches started together in one clone after main moved,
    five to eleven failed to lock origin's main, and every step fetches first. `freeze.fetch` takes
    the steps' lock; plain fetches started together are the control."""
    root = repo["root"]
    origin, clone = tmp_path / "origin.git", tmp_path / "clone"
    sh(tmp_path, "clone", "-q", "--bare", str(root), str(origin))
    sh(tmp_path, "clone", "-q", str(origin), str(clone))
    code = f"import sys; sys.path.insert(0, {str(ROOT)!r}); from pathlib import Path; from harness import freeze; freeze.fetch(Path({str(clone)!r}))"

    def together(cmd):
        sh(root, "commit", "-q", "--allow-empty", "-m", "main moves")
        sh(root, "push", "-q", str(origin), "HEAD:refs/heads/" + sh(origin, "symbolic-ref", "--short", "HEAD"))
        ps = [subprocess.Popen(cmd, cwd=clone, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE) for _ in range(12)]
        return sum(p.wait() != 0 for p in ps)

    assert together(["git", "fetch", "-q", "origin"]) > 0  # the collision this answers
    assert together([sys.executable, "-c", code]) == 0


def test_a_registration_whose_index_is_taken_after_the_commit_waits_for_it(repo, monkeypatch):
    """The twelfth review's m-1: a check after the commit fails while another git takes the index;
    the reset of the two files failed, leaving them staged. The resets now wait for the index."""
    import threading

    root, v1 = repo["root"], repo["v1"]
    for k in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{k}_NAME", "t")
        monkeypatch.setenv(f"GIT_{k}_EMAIL", "t@example.invalid")
    tool = _register_tool()
    sh(root, "reset", "-q", "--hard", v1)
    (root / "tools").mkdir()
    (root / "tools" / "check.py").write_text("import sys\nsys.exit(0)\n")
    hooks(root)
    lock = root / ".git" / "index.lock"

    def taken(*a, **k):
        lock.write_text("")
        return ["found after the commit"]

    monkeypatch.setattr(freeze, "problems", taken)
    assert any("may be staged" in x for x in tool.register(root, v1, tries=1))  # the control: no wait
    lock.unlink()
    sh(root, "reset", "-q", v1, "--", freeze.ME, freeze.PREREG)
    threading.Timer(1.5, lock.unlink).start()
    assert tool.register(root, v1, tries=10) == ["found after the commit"]
    assert sh(root, "rev-parse", "HEAD") == v1 and sh(root, "diff", "--cached", "--name-only") == "" and sh(root, "status", "--porcelain", "--untracked-files=no") == ""
