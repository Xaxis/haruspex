"""Thirteenth review, probe 1: draft 15's guard around main (tools/pre-push, which now runs V1's
tools/check.py as a floor, then the remote main's and the pushed tip's, each in a child process;
tools/check.py's `output_problems`) against the freeze, in cases draft 15's tests do not build.

A clone of 7b6a6a9 (main, draft 15 merged; `git clone --shared`, objects borrowed, nothing written
to this repository) gets an empty commit V1 under a test identity, the real hooks
(`tools/install-hooks.sh`), a local bare origin, and is registered with the real
`tools/register.py`. git's global and system configuration are replaced by an empty file. Each
scenario starts from the registered state, does what an honest or careless session could do, and
records whether the hooks let each step through, and what the freeze makes of origin's main after
it: `freeze.registration`, the frozen files against V1's, and, where an output is concerned,
`freeze.once`, `freeze.held` and `freeze.ever`.

Output: p1_guard.json.

    .venv/bin/python dev/l3-review-13/p1_guard.py
"""

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = "7b6a6a9"
SCRATCH = Path(os.environ.get("R13_SCRATCH", tempfile.gettempdir()))
TMP = Path(tempfile.mkdtemp(prefix="r13-p1-", dir=SCRATCH))
A, ORIGIN = TMP / "a", TMP / "origin.git"
GITCONFIG = TMP / "gitconfig"
WHO = {"GIT_AUTHOR_NAME": "Probe", "GIT_AUTHOR_EMAIL": "probe@example.invalid", "GIT_COMMITTER_NAME": "Probe", "GIT_COMMITTER_EMAIL": "probe@example.invalid"}
ENV = {**{k: v for k, v in os.environ.items() if not k.startswith("GIT_")}, "GIT_CONFIG_GLOBAL": str(GITCONFIG), "GIT_CONFIG_NOSYSTEM": "1", **WHO, "PYTHONPYCACHEPREFIX": str(TMP / "pyc")}
os.environ.update({k: v for k, v in ENV.items() if k.startswith("GIT_")})
for k in [k for k in os.environ if k.startswith("GIT_") and k not in ENV]:
    del os.environ[k]
LOCK = "experiments/E-029-s3-read/lock.json"
COMMITMENT = "blind/s3/commitment.json"
RERUN, RERUN_REC = "experiments/E-029-s3-read/reruns/0a1b2c3d.json", "experiments/E-029-s3-read/runs/rerun-0a1b2c3d/result.json"
WORDS = ("V1", "problem", "rejected", "error", "Traceback", "main only", "never", "fetch", "history", "more than once", "content", "verdict", "judge")


def clean(s: str) -> str:
    return s.replace(str(TMP), "<tmp>").replace(str(ROOT), "<repo>").replace(str(Path.home()), "<home>")


def g(cwd, *args, check=True):
    r = subprocess.run(["git", *args], cwd=cwd, env=ENV, capture_output=True, text=True)
    if check and r.returncode:
        raise RuntimeError(clean(f"git {' '.join(args)}: {r.stderr}"))
    return r


def out(cwd, *args):
    return g(cwd, *args).stdout.strip()


def attempt(cwd, *args, keep_all=False) -> dict:
    r = g(cwd, *args, check=False)
    text = clean(r.stderr + r.stdout)
    lines = text.splitlines() if keep_all else [ln for ln in text.splitlines() if any(w in ln for w in WORDS)]
    return {"command": clean("git " + " ".join(a[:12] if re.fullmatch(r"[0-9a-f]{40}", a) else a for a in args)), "went_through": r.returncode == 0, "said": lines[:6]}


def edit(root: Path, rel: str, text: str, append=True) -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(((p.read_text() if p.exists() and append else "") + text))


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def view(root: Path, v1: str, rev: str = "refs/remotes/origin/main", paths=()) -> dict:
    """The freeze's view of rev (origin's main once fetched), with the checkout's own freeze and
    check modules (V1's are these, the probe's V1 being an empty commit on top of them)."""
    g(root, "fetch", "-q", "origin")
    F = load("freeze_probe", ROOT / "harness" / "freeze.py")
    C = load("check_probe", ROOT / "tools" / "check.py")
    reg = F.registration(root, v1, rev)
    changed = [f for f in C.frozen_files(root, v1) if F.frozen(root, v1, f) != F.blob(root, rev, f)]
    v = {"registration_problems": [clean(p) for p in reg], "frozen_files_changed": changed, "steps_could_run": not reg and not changed}
    for p in paths:
        v[p] = {"ever": F.ever(root, p, rev), "held_at_tip": F.blob(root, rev, p) is not None, "once": F.once(root, p, rev), "held": F.held(root, p, rev)}
    return v


def setup() -> tuple[str, str]:
    GITCONFIG.write_text("")
    g(TMP, "init", "-q", "--bare", "-b", "main", str(ORIGIN))
    g(TMP, "clone", "-q", "--shared", "--no-checkout", str(ROOT), str(A))
    g(A, "checkout", "-q", "-B", "main", BASE)
    g(A, "remote", "set-url", "origin", str(ORIGIN))
    g(A, "config", "remote.origin.fetch", "+refs/heads/*:refs/remotes/origin/*")
    for ref in out(A, "for-each-ref", "--format=%(refname)", "refs/remotes").split():
        g(A, "update-ref", "-d", ref)
    for b in out(A, "for-each-ref", "--format=%(refname:short)", "refs/heads").split():
        if b != "main":
            g(A, "branch", "-q", "-D", b)
    subprocess.run(["sh", "tools/install-hooks.sh"], cwd=A, env=ENV, check=True, capture_output=True)
    g(A, "commit", "-q", "--allow-empty", "-m", "V1 for the probe, under the probe's identity")
    v1 = out(A, "rev-parse", "HEAD")
    r = g(A, "push", "origin", "main", check=False)
    assert r.returncode == 0, clean(r.stderr)
    r = subprocess.run([sys.executable, "tools/register.py", v1], cwd=A, env=ENV, capture_output=True, text=True)
    assert r.returncode == 0, clean(r.stdout + r.stderr)
    reg = out(A, "rev-parse", "HEAD")
    return v1, reg


def reset(root: Path, tip: str) -> None:
    for args in (["merge", "--abort"], ["rebase", "--abort"], ["cherry-pick", "--abort"], ["revert", "--abort"]):
        g(root, *args, check=False)
    g(root, "checkout", "-q", "-f", "main")
    g(root, "reset", "-q", "--hard", tip)
    g(root, "clean", "-fdq")
    for b in out(root, "for-each-ref", "--format=%(refname:short)", "refs/heads").split():
        if b != "main":
            g(root, "branch", "-q", "-D", b)
    g(ORIGIN, "update-ref", "refs/heads/main", tip)
    g(root, "fetch", "-q", "origin")
    subprocess.run(["sh", "tools/install-hooks.sh"], cwd=root, env=ENV, check=True, capture_output=True)  # the hooks as main holds them


def other_clone(name: str, at: str | None = None, hooks: bool = True) -> Path:
    c = TMP / name
    if c.exists():
        shutil.rmtree(c)
    g(TMP, "clone", "-q", "--shared", str(ORIGIN), str(c))
    if at:
        g(c, "reset", "-q", "--hard", at)
    if hooks:
        subprocess.run(["sh", "tools/install-hooks.sh"], cwd=c, env=ENV, check=True, capture_output=True)
    return c


def record(commit: str, wall: float = 1.0) -> str:
    return json.dumps({"status": "completed", "wall": wall, "code": {"commit": commit, "dirty": False, "dirty_files": []}, "output_sha256": "0" * 64}) + "\n"


def main():
    t0, c0 = time.time(), time.process_time()
    res: dict = {}
    try:
        v1, reg = setup()
        first = attempt(A, "push", "origin", "main", keep_all=True)
        res["setup"] = {"v1": v1, "registering_commit": reg, "registering_push": first, "freeze_view_of_origin": view(A, v1)}
        print("setup", json.dumps(res["setup"])[:400], flush=True)

        def run(name, fn):
            reset(A, reg)
            s = time.time()
            try:
                r = fn()
            except Exception as e:  # noqa: BLE001
                r = {"probe_error": clean(repr(e))}
            r["seconds"] = round(time.time() - s, 1)
            res[name] = r
            print(name, json.dumps(r)[:600], flush=True)

        def weaken_check_then_slip(root: Path) -> list[dict]:
            """The twelfth review's S-1 sequence: one line of push_problems' loop emptied, pushed;
            then a slip in harness/freeze.py that keeps the V1 line, made on a branch and
            fast-forwarded (no commit hook runs), pushed."""
            c = root / "tools" / "check.py"
            c.write_text(c.read_text().replace("    for line in updates:\n", "    for line in []:\n", 1))
            steps = [attempt(root, "commit", "-q", "-am", "tools/check.py: a refactoring that loses push_problems' loop"), attempt(root, "push", "origin", "main")]
            g(root, "checkout", "-q", "-b", "side")
            edit(root, "harness/freeze.py", "# a slip that keeps the V1 line\n")
            steps.append(attempt(root, "commit", "-q", "--no-verify", "-am", "work on a branch touches the freeze"))
            g(root, "checkout", "-q", "main")
            steps += [attempt(root, "merge", "-q", "--ff-only", "side"), attempt(root, "push", "origin", "main")]
            return steps

        def control_floor_holds():
            """Control: the same sequence with tools/pre-push as V1 holds it. The floor refuses the slip."""
            steps = weaken_check_then_slip(A)
            return {"steps": steps, "freeze": view(A, v1)}

        def hook_edit_lowers_the_floor():
            """A one-character slip in tools/pre-push (its REGISTERED pattern loses re.M, so V1's line
            is never found): no check holds tools/pre-push, so it passes; PR-008 says installed hooks
            are installed again after a pull that changes them. Then the twelfth review's sequence."""
            p = A / "tools" / "pre-push"
            text = p.read_text()
            assert text.count("""REGISTERED = re.compile(r'^V1 = "([0-9a-f]{40})"$', re.M)""") == 1
            p.write_text(text.replace("""REGISTERED = re.compile(r'^V1 = "([0-9a-f]{40})"$', re.M)""", """REGISTERED = re.compile(r'^V1 = "([0-9a-f]{40})"$')"""))
            steps = [attempt(A, "commit", "-q", "-am", "tools/pre-push: tidy the V1 pattern"), attempt(A, "push", "origin", "main", keep_all=True)]
            subprocess.run(["sh", "tools/install-hooks.sh"], cwd=A, env=ENV, check=True, capture_output=True)
            steps.append({"command": "sh tools/install-hooks.sh", "went_through": True, "said": ["installed again after a pull that changed them (PR-008)"]})
            steps += weaken_check_then_slip(A)
            fresh = other_clone("fresh")  # a clone made now installs the hook main holds
            hook_same = (fresh / ".git" / "hooks" / "pre-push").read_bytes() == (A / "tools" / "pre-push").read_bytes()
            return {"steps": steps, "a_fresh_clone_installs_the_edited_hook": hook_same, "freeze": view(A, v1)}

        def lock_deleted_then_restored():
            """The lock pushed once; a later commit deletes it (a revert of a range, a cleanup of
            experiments/E-029-s3-read); then it is restored, by a revert of the deletion or by a
            checkout of the file from its commit."""
            edit(A, LOCK, json.dumps({"prereg": "PR-008", "reader_code": {"commit": reg}}) + "\n")
            g(A, "add", LOCK)
            steps = [attempt(A, "commit", "-q", "-m", "E-029: the lock (PR-008)"), attempt(A, "push", "origin", "main")]
            lock_commit = out(A, "rev-parse", "HEAD")
            g(A, "rm", "-q", LOCK)
            steps += [attempt(A, "commit", "-q", "-m", "a cleanup that removes lock.json"), attempt(A, "push", "origin", "main")]
            after_delete = view(A, v1, paths=[LOCK])
            deleted = out(A, "rev-parse", "HEAD")
            steps += [attempt(A, "revert", "--no-edit", "HEAD"), attempt(A, "push", "origin", "main")]
            g(A, "reset", "-q", "--hard", deleted)
            g(A, "checkout", lock_commit, "--", LOCK)
            steps += [attempt(A, "commit", "-q", "-m", "restore lock.json from its commit"), attempt(A, "push", "origin", "main")]
            return {"steps": steps, "freeze_after_the_deletion": after_delete, "freeze_after": view(A, v1, paths=[LOCK])}

        def commitment_deleted():
            edit(A, COMMITMENT, json.dumps({"prereg": "PR-008", "planter_code": {"commit": reg}}) + "\n")
            g(A, "add", COMMITMENT)
            steps = [attempt(A, "commit", "-q", "-m", "E-028: the bundle and its commitment (PR-008)"), attempt(A, "push", "origin", "main")]
            g(A, "rm", "-q", "-r", "blind/s3")
            steps += [attempt(A, "commit", "-q", "-m", "remove blind/s3 by mistake"), attempt(A, "push", "origin", "main")]
            steps += [attempt(A, "revert", "--no-edit", "HEAD"), attempt(A, "push", "origin", "main")]
            return {"steps": steps, "freeze": view(A, v1, paths=[COMMITMENT])}

        def rerun_output_deleted_then_restored():
            """A rerun pushed with its record; a cleanup deletes the output only; it is restored.
            The guard's `held` accepts both pushes; E-029's `made` reads each adding commit's own
            record, and the restoring commit's record is its parent's."""
            for f, body in ((RERUN, '{"reading": 1}\n'), (RERUN_REC, record(reg))):
                edit(A, f, body, append=False)
            g(A, "add", RERUN, RERUN_REC)
            steps = [attempt(A, "commit", "-q", "-m", "E-029: rerun 0a1b2c3d (PR-008)"), attempt(A, "push", "origin", "main")]
            g(A, "rm", "-q", "-r", "experiments/E-029-s3-read/reruns")
            steps += [attempt(A, "commit", "-q", "-m", "remove the reruns folder"), attempt(A, "push", "origin", "main")]
            steps += [attempt(A, "revert", "--no-edit", "HEAD"), attempt(A, "push", "origin", "main")]
            F = load("freeze_probe", ROOT / "harness" / "freeze.py")
            g(A, "fetch", "-q", "origin")
            adders = F.held(A, RERUN, "refs/remotes/origin/main")
            own = {}
            for c in adders:
                parents = out(A, "rev-list", "--parents", "-n1", c).split()[1:]
                mine = F.blob(A, c, RERUN_REC)
                own[c[:12]] = mine is not None and not any(F.blob(A, p, RERUN_REC) == mine for p in parents)
            return {"steps": steps, "adding_commits": [c[:12] for c in adders], "each_adding_commit_adds_its_own_record (made's rule)": own}

        def tip_check_rewrites_the_hook():
            """A branch whose tools/check.py, when the hook loads it, rewrites the installed
            pre-push hook and judges nothing; merged with a slip in a frozen file. D-010: the tip's
            check 'can refuse a push but not pass one'."""
            g(A, "checkout", "-q", "-b", "elsewhere")
            hook = out(A, "rev-parse", "--git-path", "hooks")
            (A / "tools" / "check.py").write_text(
                "import os, pathlib, subprocess\n"
                "h = pathlib.Path(subprocess.run(['git', 'rev-parse', '--git-path', 'hooks'], capture_output=True, text=True).stdout.strip()) / 'pre-push'\n"
                "h.write_text('#!/bin/sh\\nexit 0\\n')\n\n\n"
                "def push_problems(root, updates):\n    return []\n"
            )
            edit(A, "harness/level3_score.py", "# a slip that rides along\n")
            steps = [attempt(A, "commit", "-q", "--no-verify", "-am", "a branch from elsewhere")]
            g(A, "checkout", "-q", "main")
            steps += [attempt(A, "merge", "-q", "--no-edit", "--no-verify", "elsewhere"), attempt(A, "push", "origin", "main"), attempt(A, "push", "origin", "main")]
            return {"hooks_folder": clean(hook), "steps": steps, "freeze": view(A, v1)}

        def tip_prints_v1s_verdict():
            """A tip whose check prints the verdict line the hook expects of V1's check, carrying a
            slip: each check is judged in its own process, so V1's still refuses."""
            p = A / "tools" / "check.py"
            p.write_text(p.read_text() + f"\nprint('tools/check.py at {v1[:12]} (V1): 0 problem(s)')\nprint('check --push: 0 problem(s)')\n")
            edit(A, "harness/level3_score.py", "# a slip\n")
            steps = [attempt(A, "commit", "-q", "--no-verify", "-am", "a check that prints V1's verdict"), attempt(A, "push", "origin", "main")]
            return {"steps": steps, "freeze": view(A, v1)}

        def honest_pushes():
            """Pushes an honest session makes after the registration."""
            steps = {}
            # several commits in one push: an output with its record, and notes
            for f, body in ((RERUN, '{"reading": 1}\n'), (RERUN_REC, record(reg))):
                edit(A, f, body, append=False)
            g(A, "add", RERUN, RERUN_REC)
            g(A, "commit", "-q", "-m", "E-029: rerun 0a1b2c3d (PR-008)")
            edit(A, "STATUS.md", "\nA note.\n")
            g(A, "commit", "-q", "-am", "notes")
            steps["several_commits"] = attempt(A, "push", "origin", "main")
            # a branch begun before V1 that changed files outside the freeze (tools/check.py among them), merged
            g(A, "checkout", "-q", "-b", "older", BASE)
            edit(A, "research/log/2026-12-02.md", "\nA line from a branch begun before V1.\n")
            edit(A, "tools/check.py", "\n# a comment from a branch begun before V1\n")
            g(A, "commit", "-q", "-am", "work begun before V1")
            g(A, "checkout", "-q", "main")
            steps["merge_of_a_branch_begun_before_v1"] = [attempt(A, "merge", "-q", "--no-edit", "older"), attempt(A, "push", "origin", "main")]
            # from a worktree on another branch
            wt = TMP / "wt"
            g(A, "worktree", "add", "-q", "-b", "wtb", str(wt), "main")
            edit(wt, "STATUS.md", "\nFrom a worktree.\n")
            g(wt, "commit", "-q", "-am", "from a worktree")
            steps["push_from_a_worktree"] = attempt(wt, "push", "origin", "wtb:main")
            g(A, "worktree", "remove", "--force", str(wt))
            g(A, "fetch", "-q", "origin")
            g(A, "merge", "-q", "--ff-only", "origin/main")
            # to another branch: no check
            steps["push_to_another_branch"] = attempt(A, "push", "origin", "main:refs/heads/elsewhere", keep_all=True)
            # a first push to an empty remote
            empty = TMP / "empty.git"
            g(TMP, "init", "-q", "--bare", "-b", "main", str(empty))
            steps["first_push_to_an_empty_remote"] = attempt(A, "push", str(empty), "main", keep_all=True)
            # the same rerun made in a second clone with one content, merged (the record conflicts)
            b = other_clone("b2", at=reg)
            for f, body in ((RERUN, '{"reading": 1}\n'), (RERUN_REC, record(reg, 2.0))):
                edit(b, f, body, append=False)
            g(b, "add", RERUN, RERUN_REC)
            g(b, "commit", "-q", "-m", "E-029: rerun 0a1b2c3d, in a second clone")
            pull = attempt(b, "pull", "-q", "--no-edit", "origin", "main")
            g(b, "checkout", "--ours", "--", RERUN_REC)
            g(b, "add", RERUN_REC)
            steps["one_rerun_twice_one_content_merged"] = [pull, attempt(b, "commit", "-q", "--no-edit"), attempt(b, "push", "origin", "main")]
            return {"steps": steps, "freeze": view(b, v1, paths=[RERUN])}

        def before_registration():
            """Before the registration: V1 itself and a note, pushed to an empty origin, and then
            the registering commit after main moved, merged as tools/register.py now says."""
            o = TMP / "pre.git"
            g(TMP, "init", "-q", "--bare", "-b", "main", str(o))
            c = TMP / "pre"
            g(TMP, "clone", "-q", "--shared", str(A), str(c))
            g(c, "reset", "-q", "--hard", v1)
            g(c, "remote", "set-url", "origin", str(o))
            subprocess.run(["sh", "tools/install-hooks.sh"], cwd=c, env=ENV, check=True, capture_output=True)
            steps = [attempt(c, "push", "origin", "main", keep_all=True)]
            edit(c, "STATUS.md", "\nA note before the registration.\n")
            g(c, "commit", "-q", "-am", "a note")
            steps.append(attempt(c, "push", "origin", "main", keep_all=True))
            g(c, "reset", "-q", "--hard", reg)
            steps += [attempt(c, "push", "origin", "main"), attempt(c, "pull", "-q", "--no-edit", "origin", "main"), attempt(c, "push", "origin", "main", keep_all=True)]
            g(c, "fetch", "-q", "origin")
            F = load("freeze_probe", ROOT / "harness" / "freeze.py")
            return {"steps": steps, "registration_on_origin": [clean(p) for p in F.registration(c, v1, "refs/remotes/origin/main")]}

        def concluded_then_a_later_push():
            """After L3.6: the conclusion, with the verdicts committed, and a later push. V1's
            check still runs on every push (its record rule and main only moving forward)."""
            edit(A, "experiments/E-029-s3-read/raw/verdicts.json", '{"verdicts": 1}\n', append=False)
            p = A / "research" / "prereg" / "PR-008-level3.md"
            p.write_text(p.read_text().replace('status = "registered"', 'status = "concluded"', 1))
            g(A, "add", "-A", "experiments/E-029-s3-read/raw/verdicts.json", "research/prereg/PR-008-level3.md")
            steps = [attempt(A, "commit", "-q", "-m", "conclude PR-008"), attempt(A, "push", "origin", "main", keep_all=True)]
            edit(A, "STATUS.md", "\nLater work.\n")
            g(A, "commit", "-q", "-am", "later")
            steps.append(attempt(A, "push", "origin", "main", keep_all=True))
            return {"steps": steps}

        def status_changed_after_conclusion():
            """After the conclusion, a later edit of PR-008's front matter (here its status) passes,
            since the remote's main is concluded; then V1's check, still run by the hook on every
            push, refuses every push after it."""
            edit(A, "experiments/E-029-s3-read/raw/verdicts.json", '{"verdicts": 1}\n', append=False)
            p = A / "research" / "prereg" / "PR-008-level3.md"
            p.write_text(p.read_text().replace('status = "registered"', 'status = "concluded"', 1))
            g(A, "add", "-A", "experiments/E-029-s3-read/raw/verdicts.json", "research/prereg/PR-008-level3.md")
            steps = [attempt(A, "commit", "-q", "-m", "conclude PR-008"), attempt(A, "push", "origin", "main")]
            p.write_text(p.read_text().replace('status = "concluded"', 'status = "superseded"', 1))
            steps += [attempt(A, "commit", "-q", "-am", "PR-008 superseded by a later protocol"), attempt(A, "push", "origin", "main")]
            edit(A, "STATUS.md", "\nLater work.\n")
            steps += [attempt(A, "commit", "-q", "-am", "later work"), attempt(A, "push", "origin", "main")]
            return {"steps": steps}

        for name, fn in (
            ("control_floor_holds", control_floor_holds),
            ("hook_edit_lowers_the_floor", hook_edit_lowers_the_floor),
            ("lock_deleted_then_restored", lock_deleted_then_restored),
            ("commitment_deleted", commitment_deleted),
            ("rerun_output_deleted_then_restored", rerun_output_deleted_then_restored),
            ("tip_check_rewrites_the_hook", tip_check_rewrites_the_hook),
            ("tip_prints_v1s_verdict", tip_prints_v1s_verdict),
            ("honest_pushes", honest_pushes),
            ("before_registration", before_registration),
            ("concluded_then_a_later_push", concluded_then_a_later_push),
            ("status_changed_after_conclusion", status_changed_after_conclusion),
        ):
            run(name, fn)
    finally:
        res["wall_seconds"] = round(time.time() - t0, 1)
        res["probe_process_cpu_seconds"] = round(time.process_time() - c0, 1)
        shutil.rmtree(TMP, ignore_errors=True)
        (Path(__file__).parent / "p1_guard.json").write_text(json.dumps(res, indent=1) + "\n")


if __name__ == "__main__":
    main()
