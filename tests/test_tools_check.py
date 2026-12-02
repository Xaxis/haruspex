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


import shutil  # noqa: E402
import subprocess  # noqa: E402
import sys  # noqa: E402

import pytest  # noqa: E402

sys.path.insert(0, str(ROOT))
from harness import level3_score as S  # noqa: E402

FILES = ("harness/freeze.py", "harness/level3_score.py", "research/prereg/PR-008-level3.md")


def sh(root, *args, input=None, check=True):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=root, capture_output=True, text=True, check=check, input=input)


def git(root, *args):
    return sh(root, *args).stdout.strip()


@pytest.fixture
def frozen(tmp_path):
    """A repository with the real freeze, lists and PR-008: a base, V1 its child, and the registering
    commit V1's child, on main."""
    root = tmp_path / "repo"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    for f in FILES:
        (root / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / f, root / f)
    (root / "notes.md").write_text("notes\n")
    git(root, "add", ".")
    git(root, "commit", "-q", "-m", "base")
    (root / "notes.md").write_text("notes at V1\n")
    git(root, "commit", "-q", "-am", "V1")
    v1 = git(root, "rev-parse", "HEAD")
    me, pr = root / FILES[0], root / FILES[2]
    assert "\nV1 = None\n" in me.read_text() and 'status = "draft"' in pr.read_text()
    me.write_text(me.read_text().replace("\nV1 = None\n", f'\nV1 = "{v1}"\n', 1))
    pr.write_text(pr.read_text().replace('status = "draft"', 'status = "registered"', 1))
    git(root, "commit", "-q", "-am", "register PR-008")
    return {"root": root, "v1": v1, "reg": git(root, "rev-parse", "HEAD")}


def push(f, local="HEAD", remote=None):
    root = f["root"]
    return C.push_problems(root, [f"refs/heads/main {git(root, 'rev-parse', local)} refs/heads/main {remote or f['reg']}"])


def test_the_frozen_files_are_the_steps_lists_and_bind_only_while_registered(frozen):
    """The tenth review's B-2: the files are every one a Level 3 step loads, read from V1."""
    root, v1 = frozen["root"], frozen["v1"]
    assert set(C.frozen_files(root, v1)) == {"harness/freeze.py", *S.PLANTER_FILES, *S.READER_FILES}
    assert C.wanted(root, v1) is None and set(C.wanted(root, "HEAD")) == {"harness/freeze.py", "harness/level3_score.py"}
    (root / FILES[1]).write_text((root / FILES[1]).read_text() + "# a slip\n")
    git(root, "add", FILES[1])
    assert C.frozen_problems(root) == ["this commit: harness/level3_score.py is not as V1 holds it (PR-008: main holds every frozen file as V1 does until L3.6)"]
    git(root, "checkout", "-q", "-b", "other")  # work on another branch waits to be merged
    assert C.frozen_problems(root) == []
    git(root, "checkout", "-q", "main")
    git(root, "reset", "-q", "--hard")
    (root / "notes.md").write_text("an unrelated change\n")
    git(root, "add", "notes.md")
    assert C.frozen_problems(root) == []


def test_a_push_that_touches_the_freeze_even_reverted_is_refused(frozen):
    """The tenth review's B-2 (its p8 a and c): a commit after V1 that holds the freeze otherwise,
    reverted or not, would end Level 3 for good; the push that brings it in is refused."""
    root = frozen["root"]
    me = root / FILES[0]
    me.write_text(me.read_text() + "# a slip\n")
    git(root, "commit", "-q", "-am", "a slip")
    git(root, "revert", "--no-edit", "HEAD")
    out = push(frozen)
    assert len(out) == 1 and "harness/freeze.py is not as V1 holds it" in out[0]
    git(root, "reset", "-q", "--hard", frozen["reg"])
    (root / "notes.md").write_text("an unrelated change\n")
    git(root, "commit", "-q", "-am", "an unrelated change")
    assert push(frozen) == [] and push(frozen, remote="0" * 40) == []


def test_a_branch_begun_before_v1_merges_only_if_main_keeps_v1s_files(frozen):
    """A branch from before V1 (the RL replication's, say) may be merged if the merge leaves the
    frozen files as V1 holds them; one that changes them waits until Level 3 is concluded."""
    root = frozen["root"]
    base = git(root, "rev-parse", f"{frozen['v1']}^")
    git(root, "checkout", "-q", "-b", "early", base)
    (root / "early.md").write_text("work begun before V1\n")
    git(root, "add", "early.md")
    git(root, "commit", "-q", "-m", "early work")
    git(root, "checkout", "-q", "main")
    git(root, "merge", "-q", "--no-ff", "--no-edit", "early")
    assert push(frozen) == []
    git(root, "reset", "-q", "--hard", frozen["reg"])
    git(root, "checkout", "-q", "early")
    lists = root / FILES[1]
    lists.write_text(lists.read_text() + "# changed on the early branch\n")
    git(root, "commit", "-q", "-am", "early change to a frozen file")
    git(root, "checkout", "-q", "main")
    git(root, "merge", "-q", "--no-ff", "--no-edit", "early")
    assert any("harness/level3_score.py is not as V1 holds it" in p for p in push(frozen))
    pr = root / FILES[2]
    pr.write_text(pr.read_text().replace('status = "registered"', 'status = "concluded"', 1))
    git(root, "commit", "-q", "-am", "PR-008 concluded after L3.6")
    assert push(frozen) == []


def test_the_installed_hook_refuses_the_push(frozen, tmp_path):
    """The pre-push hook as tools/install-hooks.sh installs it, on a real push to a bare origin."""
    root = frozen["root"]
    origin = tmp_path / "origin.git"
    git(tmp_path, "init", "-q", "--bare", str(origin))
    git(root, "remote", "add", "origin", str(origin))
    (root / "tools").mkdir()
    for f in ("check.py", "pre-push", "pre-commit", "install-hooks.sh"):
        shutil.copy(ROOT / "tools" / f, root / "tools" / f)
    subprocess.run(["sh", "tools/install-hooks.sh"], cwd=root, check=True, capture_output=True)
    assert (root / ".git" / "hooks" / "pre-push").is_file() and (root / ".git" / "hooks" / "pre-merge-commit").is_file()
    assert sh(root, "push", "-q", "origin", "main").returncode == 0
    lists = root / FILES[1]
    lists.write_text(lists.read_text() + "# a slip\n")
    git(root, "commit", "-q", "--no-verify", "-am", "a slip past the commit hook")
    r = sh(root, "push", "-q", "origin", "main", check=False)
    assert r.returncode != 0 and "is not as V1 holds it" in r.stderr
