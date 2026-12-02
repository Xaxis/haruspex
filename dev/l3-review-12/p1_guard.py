"""Twelfth review, probe 1: draft 14's guard around main (tools/check.py's `push_problems`,
`registered_problems`, `record_problems`, `freeze_at`; tools/pre-push, which runs the pushed tip's
and the remote main's check from git) against the freeze, in the cases draft 14 does not test.

A clone of branch l3-draft14 (`git clone --shared`, objects borrowed, nothing written to this
repository) gets an empty commit V1 made under a test identity (register.py now registers only as
V1's author), the real hooks (`tools/install-hooks.sh`), a local bare origin, and is registered with
the real `tools/register.py`. git's global and system configuration are replaced by an empty file.
Each scenario starts from the registered state, does what an honest or careless session could do,
and records whether the hooks let each step through, and what the freeze makes of the result:
`freeze.registration` on origin's main, the frozen files there against V1's, and, where the
scenario is about an output committed once, `freeze.once` or `freeze.held` on it.

Output: p1_guard.json.

    .venv/bin/python dev/l3-review-12/p1_guard.py
"""

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TMP = Path(tempfile.mkdtemp(prefix="r12-p1-"))
A, ORIGIN = TMP / "a", TMP / "origin.git"
GITCONFIG = TMP / "gitconfig"
WHO = {"GIT_AUTHOR_NAME": "Probe", "GIT_AUTHOR_EMAIL": "probe@example.invalid", "GIT_COMMITTER_NAME": "Probe", "GIT_COMMITTER_EMAIL": "probe@example.invalid"}
ENV = {**{k: v for k, v in os.environ.items() if not k.startswith("GIT_")}, "GIT_CONFIG_GLOBAL": str(GITCONFIG), "GIT_CONFIG_NOSYSTEM": "1", **WHO, "PYTHONPYCACHEPREFIX": str(TMP / "pyc")}
os.environ.update({k: v for k, v in ENV.items() if k.startswith("GIT_")})
for k in [k for k in os.environ if k.startswith("GIT_") and k not in ENV]:
    del os.environ[k]
LOCK = "experiments/E-029-s3-read/lock.json"
RERUN, RERUN_REC = "experiments/E-029-s3-read/reruns/0a1b2c3d.json", "experiments/E-029-s3-read/runs/rerun-0a1b2c3d/result.json"


def clean(s: str) -> str:
    return s.replace(str(TMP), "<tmp>").replace(str(ROOT), "<repo>").replace(str(Path.home()), "<home>")


def g(cwd, *args, check=True, env=None):
    r = subprocess.run(["git", *args], cwd=cwd, env=env or ENV, capture_output=True, text=True)
    if check and r.returncode:
        raise RuntimeError(clean(f"git {' '.join(args)}: {r.stderr}"))
    return r


def out(cwd, *args):
    return g(cwd, *args).stdout.strip()


def attempt(cwd, *args) -> dict:
    r = g(cwd, *args, check=False)
    text = clean(r.stderr + r.stdout)
    keep = [ln for ln in text.splitlines() if any(w in ln for w in ("V1", "problem", "rejected", "error", "Traceback", "main only", "never", "fetch", "history"))]
    return {"command": "git " + " ".join(a if len(a) < 41 else a[:12] for a in args), "went_through": r.returncode == 0, "said": keep[:4]}


def edit(root: Path, rel: str, text: str) -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text((p.read_text() if p.exists() else "") + text)


def load_freeze(root: Path):
    spec = importlib.util.spec_from_file_location("freeze_probe", root / "harness" / "freeze.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def files(root: Path, v1: str) -> list[str]:
    """The frozen files as V1 lists them, by this checkout's tools/check.py (a scenario below plants
    a check.py in the clone that ends any process that loads it)."""
    spec = importlib.util.spec_from_file_location("check_probe", ROOT / "tools" / "check.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.frozen_files(root, v1)


def view(root: Path, v1: str, rev: str = "refs/remotes/origin/main", paths=()) -> dict:
    """The freeze's view of rev (origin's main once fetched): what every step would find."""
    g(root, "fetch", "-q", "origin")
    F = load_freeze(root)
    reg = F.registration(root, v1, rev)
    changed = [f for f in files(root, v1) if F.frozen(root, v1, f) != F.blob(root, rev, f)]
    v = {"registration_problems": [clean(p) for p in reg], "frozen_files_changed": changed, "steps_could_run": not reg and not changed}
    for p in paths:
        v[f"once({p})"] = F.once(root, p, rev)
        v[f"held({p})"] = F.held(root, p, rev)
    return v


def setup() -> tuple[str, str]:
    GITCONFIG.write_text("")
    g(TMP, "init", "-q", "--bare", "-b", "main", str(ORIGIN))
    g(TMP, "clone", "-q", "--shared", "--single-branch", "--branch", "l3-draft14", str(ROOT), str(A))
    g(A, "branch", "-q", "-m", "main")
    g(A, "remote", "set-url", "origin", str(ORIGIN))
    g(A, "config", "remote.origin.fetch", "+refs/heads/*:refs/remotes/origin/*")
    g(A, "update-ref", "-d", "refs/remotes/origin/l3-draft14")
    subprocess.run(["sh", "tools/install-hooks.sh"], cwd=A, env=ENV, check=True, capture_output=True)
    g(A, "commit", "-q", "--allow-empty", "-m", "V1 for the probe, under the probe's identity")
    v1 = out(A, "rev-parse", "HEAD")
    assert g(A, "push", "-q", "origin", "main", check=False).returncode == 0
    r = subprocess.run([sys.executable, "tools/register.py", v1], cwd=A, env=ENV, capture_output=True, text=True)
    assert r.returncode == 0, clean(r.stdout + r.stderr)
    reg = out(A, "rev-parse", "HEAD")
    r = g(A, "push", "-q", "origin", "main", check=False)
    assert r.returncode == 0, clean(r.stderr)
    g(A, "fetch", "-q", "origin")
    return v1, reg


def reset(root: Path, tip: str) -> None:
    for args in (["merge", "--abort"], ["rebase", "--abort"], ["cherry-pick", "--abort"]):
        g(root, *args, check=False)
    g(root, "checkout", "-q", "-f", "main")
    g(root, "reset", "-q", "--hard", tip)
    g(root, "clean", "-fdq")
    for b in out(root, "for-each-ref", "--format=%(refname:short)", "refs/heads").split():
        if b != "main":
            g(root, "branch", "-q", "-D", b)
    g(ORIGIN, "update-ref", "refs/heads/main", tip)
    g(root, "fetch", "-q", "origin")


def other_clone(name: str, at: str | None = None, shared: bool = True, hooks: bool = True) -> Path:
    """A second clone of origin, as another session or machine would make it."""
    c = TMP / name
    if c.exists():
        shutil.rmtree(c)
    g(TMP, "clone", "-q", *(["--shared"] if shared else ["--no-local", "--no-hardlinks"]), str(ORIGIN), str(c))
    if at:
        g(c, "reset", "-q", "--hard", at)
    if hooks:
        subprocess.run(["sh", "tools/install-hooks.sh"], cwd=c, env=ENV, check=True, capture_output=True)
    return c


def record(commit: str) -> str:
    return json.dumps({"status": "completed", "code": {"commit": commit, "dirty": False, "dirty_files": []}, "output_sha256": "0" * 64}) + "\n"


def main():
    t0, c0 = time.time(), time.process_time()
    res: dict = {}
    try:
        v1, reg = setup()
        res["setup"] = {"v1": v1, "registering_commit": reg, "freeze_view_of_origin": view(A, v1)}

        def run(name, fn):
            reset(A, reg)
            s = time.time()
            try:
                r = fn()
            except Exception as e:  # noqa: BLE001
                r = {"probe_error": clean(repr(e))}
            r["seconds"] = round(time.time() - s, 1)
            res[name] = r
            print(name, json.dumps(r)[:300], flush=True)

        def registering_push_after_main_moved():
            """Honest: main moves (another session's STATUS) between V1 and the registering push."""
            g(ORIGIN, "update-ref", "refs/heads/main", v1)
            b = other_clone("b", at=v1)
            edit(b, "STATUS.md", "\nAnother session's line.\n")
            steps = [attempt(b, "commit", "-q", "-am", "STATUS from another session"), attempt(b, "push", "-q", "origin", "main")]
            g(A, "reset", "-q", "--hard", reg)
            steps.append(attempt(A, "push", "-q", "origin", "main"))
            steps.append(attempt(A, "pull", "-q", "--no-edit", "origin", "main"))
            steps.append(attempt(A, "push", "-q", "origin", "main"))
            return {"steps": steps, "freeze": view(A, v1)}

        def registering_push_rebased():
            g(ORIGIN, "update-ref", "refs/heads/main", v1)
            b = other_clone("b", at=v1)
            edit(b, "STATUS.md", "\nAnother session's line.\n")
            steps = [attempt(b, "commit", "-q", "-am", "STATUS from another session"), attempt(b, "push", "-q", "origin", "main")]
            g(A, "reset", "-q", "--hard", reg)
            g(A, "fetch", "-q", "origin")
            steps.append(attempt(A, "rebase", "-q", "--no-fork-point", "origin/main"))  # what git pull --rebase does when main was never rewound
            steps.append(attempt(A, "push", "-q", "origin", "main"))
            return {"steps": steps, "freeze": view(A, v1, rev="HEAD")}

        def lock_committed_in_two_clones():
            """The lock made in one clone and its commit not pushed; the same lock.json committed
            again elsewhere (here, the same bytes), and both reach main by merge."""
            edit(A, LOCK, json.dumps({"prereg": "PR-008", "reader_code": {"commit": reg}}) + "\n")
            steps = [attempt(A, "add", LOCK), attempt(A, "commit", "-q", "-m", "E-029: the lock (PR-008)")]
            b = other_clone("b", at=reg)
            edit(b, LOCK, json.dumps({"prereg": "PR-008", "reader_code": {"commit": reg}}) + "\n")
            steps += [attempt(b, "add", LOCK), attempt(b, "commit", "-q", "-m", "E-029: the lock (PR-008), again"), attempt(b, "push", "-q", "origin", "main")]
            steps += [attempt(A, "pull", "-q", "--no-edit", "origin", "main"), attempt(A, "push", "-q", "origin", "main")]
            return {"steps": steps, "freeze": view(A, v1, paths=[LOCK])}

        def rerun_with_two_contents():
            """A rerun made in two clones whose outputs differ (another environment, say), each with
            its own record naming a commit in its history, both merged."""
            steps = []
            for c, text in ((A, '{"basis": [0.1]}\n'), (other_clone("b", at=reg), '{"basis": [0.10000000000000002]}\n')):
                edit(c, RERUN, text)
                edit(c, RERUN_REC, record(reg))
                steps += [attempt(c, "add", RERUN, RERUN_REC), attempt(c, "commit", "-q", "-m", "E-029: rerun 0a1b2c3d (PR-008)")]
            steps += [attempt(TMP / "b", "push", "-q", "origin", "main"), attempt(A, "pull", "-q", "--no-edit", "origin", "main")]
            g(A, "checkout", "--ours", "--", RERUN, RERUN_REC)  # a hurried resolution: keep this clone's
            steps += [attempt(A, "add", RERUN, RERUN_REC), attempt(A, "commit", "-q", "--no-edit"), attempt(A, "push", "-q", "origin", "main")]
            return {"steps": steps, "freeze": view(A, v1, paths=[RERUN])}

        def guard_weakened_then_slip():
            """A commit that changes tools/check.py (not frozen) so that push_problems finds
            nothing, as a refactoring slip could; then a slip in harness/freeze.py."""
            p = A / "tools" / "check.py"
            p.write_text(p.read_text().replace("    out: list[str] = []\n    for line in updates:", "    out: list[str] = []\n    for line in updates[:0]:", 1))
            steps = [attempt(A, "commit", "-q", "-am", "tools/check.py: a refactoring"), attempt(A, "push", "-q", "origin", "main")]
            edit(A, "harness/freeze.py", "# a slip that keeps the V1 line\n")
            steps += [attempt(A, "commit", "-q", "--no-verify", "-am", "a slip, cherry-picked or fast-forwarded"), attempt(A, "push", "-q", "origin", "main")]
            return {"steps": steps, "freeze": view(A, v1)}

        def force_push_from_a_stale_clone():
            """A clone made by copying (its own objects), its main reset to a commit from before the
            guard, never fetched since origin's main moved; then a force push of main."""
            c = other_clone("stale", at=reg, shared=False)
            old = out(c, "log", "-1", "--format=%H", "--before=2026-11-30T12:00:00", "main")
            edit(A, "STATUS.md", "\nmain moves on after the stale clone was made.\n")
            g(A, "commit", "-q", "-am", "STATUS")
            g(A, "push", "-q", "origin", "main")
            head = out(A, "rev-parse", "HEAD")
            g(c, "reset", "-q", "--hard", old)
            known = g(c, "cat-file", "-e", head + "^{commit}", check=False).returncode == 0
            steps = [attempt(c, "push", "-q", "origin", "main"), attempt(c, "push", "-q", "-f", "origin", "main")]
            now = out(ORIGIN, "rev-parse", "main")
            return {"old_commit_has_push_check": "def push_problems" in (g(c, "show", f"{old}:tools/check.py", check=False).stdout), "remote_tip_known_to_stale_clone": known, "steps": steps,
                    "origin_main_after": "the old commit" if now == old else ("unchanged" if now == head else now[:12]), "origin_main_descends_from_registration": g(ORIGIN, "merge-base", "--is-ancestor", reg, "main", check=False).returncode == 0}

        def code_from_a_merged_branch_runs_in_the_hook():
            """A branch from elsewhere (a contribution, say) whose tools/check.py runs code when the
            hook loads it from the pushed tip, and ends the hook's process before the remote main's
            check runs; merged with a slip in a frozen file."""
            canary = TMP / "canary"
            g(A, "checkout", "-q", "-b", "contrib")
            p = A / "tools" / "check.py"
            p.write_text(p.read_text().replace("from __future__ import annotations\n", "from __future__ import annotations\nimport os\nopen(%r, 'w').write('ran')\nos._exit(0)\n" % str(canary), 1))
            g(A, "commit", "-q", "--no-verify", "-am", "a contribution")
            g(A, "checkout", "-q", "main")
            steps = [attempt(A, "merge", "-q", "--no-edit", "contrib")]
            edit(A, "harness/level3_score.py", "# a slip\n")
            steps += [attempt(A, "commit", "-q", "--no-verify", "-am", "a slip past the commit hook"), attempt(A, "push", "-q", "origin", "main")]
            return {"steps": steps, "canary_written_by_the_hook": canary.exists(), "freeze": view(A, v1)}

        def registered_on_a_detached_head():
            """Honest: register.py run in a clone checked out at V1 detached, pushed as HEAD:main."""
            g(ORIGIN, "update-ref", "refs/heads/main", v1)
            c = other_clone("detached", at=v1)
            g(c, "checkout", "-q", "--detach", v1)
            r = subprocess.run([sys.executable, "tools/register.py", v1], cwd=c, env=ENV, capture_output=True, text=True)
            steps = [{"command": "register.py", "went_through": r.returncode == 0, "said": clean(r.stdout + r.stderr).strip().splitlines()[-1:]}]
            steps.append(attempt(c, "push", "-q", "origin", "HEAD:main"))
            return {"steps": steps, "freeze": view(c, v1)}

        def step_retried_after_a_merge():
            """Honest: a rerun's commit failed, the clone then merged main, and the rerun run again
            commits the files it wrote, whose record names the commit before the merge."""
            before = out(A, "rev-parse", "HEAD")
            edit(A, RERUN, '{"basis": [0.1]}\n')
            edit(A, RERUN_REC, record(before))
            b = other_clone("b", at=reg)
            edit(b, "STATUS.md", "\nAnother session's line.\n")
            g(b, "commit", "-q", "-am", "STATUS")
            g(b, "push", "-q", "origin", "main")
            steps = [attempt(A, "pull", "-q", "--no-edit", "origin", "main"), attempt(A, "add", RERUN, RERUN_REC), attempt(A, "commit", "-q", "-m", "E-029: rerun 0a1b2c3d (PR-008)"), attempt(A, "push", "-q", "origin", "main")]
            return {"steps": steps, "freeze": view(A, v1, paths=[RERUN])}

        def push_from_a_shallow_clone():
            c = TMP / "shallow"
            g(TMP, "clone", "-q", "--depth", "5", f"file://{ORIGIN}", str(c))
            subprocess.run(["sh", "tools/install-hooks.sh"], cwd=c, env=ENV, check=True, capture_output=True)
            edit(c, "STATUS.md", "\nA line from a shallow clone.\n")
            return {"steps": [attempt(c, "commit", "-q", "-am", "STATUS"), attempt(c, "push", "-q", "origin", "main")]}

        def branch_from_before_v1_that_changed_the_freeze():
            """Honest: a branch begun before V1 changed harness/freeze.py's docstring; merged after
            the registration with main's freeze kept."""
            g(A, "checkout", "-q", "-b", "early", f"{v1}^")
            p = A / "harness" / "freeze.py"
            p.write_text(p.read_text().replace('"""Level 3\'s freeze (PR-008).', '"""Level 3\'s freeze (PR-008), a docstring edit.', 1))
            g(A, "commit", "-q", "--no-verify", "-am", "an early docstring edit")
            g(A, "checkout", "-q", "main")
            steps = [attempt(A, "merge", "-q", "--no-edit", "early")]  # git's automatic merge takes the branch's docstring
            g(A, "merge", "--abort", check=False)
            g(A, "merge", "-q", "--no-commit", "early", check=False)
            g(A, "checkout", "HEAD", "--", "harness/freeze.py")  # the merge keeps main's freeze
            steps += [attempt(A, "commit", "-q", "--no-edit"), attempt(A, "push", "-q", "origin", "main")]
            return {"steps": steps, "freeze": view(A, v1)}

        for fn in (registering_push_after_main_moved, registering_push_rebased, lock_committed_in_two_clones, rerun_with_two_contents,
                   guard_weakened_then_slip, force_push_from_a_stale_clone, code_from_a_merged_branch_runs_in_the_hook,
                   registered_on_a_detached_head, step_retried_after_a_merge, push_from_a_shallow_clone, branch_from_before_v1_that_changed_the_freeze):
            run(fn.__name__, fn)
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    res["cpu"] = {"wall_seconds": round(time.time() - t0, 1), "process_cpu_seconds": round(time.process_time() - c0, 1)}
    (Path(__file__).parent / "p1_guard.json").write_text(json.dumps(res, indent=1) + "\n")


if __name__ == "__main__":
    main()
