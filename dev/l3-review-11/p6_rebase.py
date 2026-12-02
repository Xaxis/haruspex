"""Eleventh review, probe 6: what an ordinary recovery from a rejected push does to the record.

Each run record names the commit its step ran at (`provenance.code_version`: HEAD when the step
started), and `freeze.code_problems` requires that commit to be in the checking checkout's
history. A clone that runs steps one after another commits each on top of the last, so the second
step's record names the first step's commit while it is still unpushed. When main has moved in the
meantime, the push is refused, and `git pull` (git 2.43, no pull.rebase set, as on this machine)
stops with "You have divergent branches and need to specify how to reconcile them", offering a
merge or a rebase.

The probe registers a clone with the real `tools/register.py` (hooks installed), commits two
reruns' outputs with run records made at the frozen code (the record names the frozen files'
hashes and the commit the step ran at), lets main move, and reconciles once by merge and once by
rebase. It then asks E-029's own functions (the clone's `experiments/E-029-s3-read/run.py`, loaded
as a module) whether each rerun is "made" (`made`) and whether the step would run again (`unmade`).
It also runs twelve `git fetch` at once in one clone, as twelve pool jobs sharing a clone would at
their start (each step's `unmade` fetches).

Output: p6_rebase.json.

    .venv/bin/python dev/l3-review-11/p6_rebase.py
"""

import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TMP = Path(tempfile.mkdtemp(prefix="r11-p6-"))
CFG = TMP / "gitconfig"
IDENT = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid"}
for k in [k for k in os.environ if k.startswith("GIT_")]:
    del os.environ[k]
os.environ.update({"GIT_CONFIG_GLOBAL": str(CFG), "GIT_CONFIG_NOSYSTEM": "1", "PYTHONPYCACHEPREFIX": str(TMP / "pyc"), **IDENT})


def clean(s: str) -> str:
    return s.replace(str(TMP), "<tmp>").replace(str(ROOT), "<repo>").replace(str(Path.home()), "<home>")


def g(cwd, *args, check=True):
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    if check and r.returncode:
        raise RuntimeError(clean(f"git {' '.join(args)}: {r.stderr}"))
    return r


def out(cwd, *args):
    return g(cwd, *args).stdout.strip()


def registered_clone(name: str, origin: Path) -> tuple[Path, str, str]:
    c = TMP / name
    g(TMP, "clone", "-q", "--shared", "--single-branch", "--branch", "l3-draft13", str(ROOT), str(c))
    g(c, "branch", "-q", "-m", "main")
    g(c, "remote", "set-url", "origin", str(origin))
    g(c, "config", "remote.origin.fetch", "+refs/heads/*:refs/remotes/origin/*")
    g(c, "update-ref", "-d", "refs/remotes/origin/l3-draft13")
    v1 = out(c, "rev-parse", "HEAD")
    subprocess.run(["sh", "tools/install-hooks.sh"], cwd=c, check=True, capture_output=True)
    r = subprocess.run([sys.executable, "tools/register.py", v1], cwd=c, capture_output=True, text=True)
    assert r.returncode == 0, clean(r.stdout + r.stderr)
    g(c, "push", "-q", "origin", "main")
    g(c, "fetch", "-q", "origin")
    return c, v1, out(c, "rev-parse", "HEAD")


def e029(clone: Path):
    """The clone's E-029, loaded as a module with the clone's code first on the path."""
    for m in [m for m in sys.modules if m == "harness" or m.startswith(("harness.", "haruspex"))]:
        del sys.modules[m]
    sys.path.insert(0, str(clone))
    spec = importlib.util.spec_from_file_location(f"e029_{clone.name}", clone / "experiments" / "E-029-s3-read" / "run.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    sys.path.remove(str(clone))
    return m


def write_rerun(R, aid: str) -> tuple[Path, Path]:
    """A rerun's output and its run record as the step writes them: the record made at the frozen
    code (the commit the step runs at, the frozen files' hashes), naming the output's SHA-256."""
    out_f, rec = R.RERUNS / f"{aid}.json", R.HERE / "runs" / f"rerun-{aid}" / "result.json"
    R.dump(out_f, {"id": aid, "readings": {}, "claims": {"0": None, "1": None}})
    loaded = {f: hashlib.sha256(R.freeze.frozen(R.ROOT, R.freeze.V1, f)).hexdigest() for f in R.S.READER_FILES}
    rec.parent.mkdir(parents=True, exist_ok=True)
    rec.write_text(json.dumps({"status": "completed", "code": R.code_version(), "loaded": loaded, "output_sha256": R.sha(out_f)}, indent=2) + "\n")
    return out_f, rec


def reconcile(how: str, origin: Path) -> dict:
    c, v1, reg = registered_clone(f"orchestrator-{how}", origin)
    R = e029(c)
    done = {}
    for aid in ("aaaa0001", "aaaa0002"):
        o, r = write_rerun(R, aid)
        R.commit_files(f"E-029: rerun {aid} (PR-008)", o, r)
        done[aid] = (o, r)
    other, _, _ = TMP / f"other-{how}", None, None
    g(TMP, "clone", "-q", "-b", "main", str(origin), str(other))
    (other / "STATUS.md").write_text((other / "STATUS.md").read_text() + "\nAnother session's update.\n")
    g(other, "commit", "-q", "--no-verify", "-am", "another session updates STATUS")
    g(other, "push", "-q", "origin", "main")
    push = g(c, "push", "-q", "origin", "main", check=False)
    plain = g(c, "pull", "-q", "origin", "main", check=False)
    pull = g(c, "pull", "-q", "--rebase" if how == "rebase" else "--no-rebase", "--no-edit", "origin", "main", check=False)
    pushed = g(c, "push", "-q", "origin", "main", check=False)
    R = e029(c)
    rows = {}
    for aid, (o, r) in done.items():
        rec = json.loads(r.read_text())
        rows[aid] = {
            "made": bool(R.made(o, r)),
            "its_record_names_a_commit_in_mains_history": R.is_ancestor(rec["code"]["commit"], "HEAD"),
            "code_problems": [clean(p) for p in R.code_problems(rec["code"], rec["loaded"])],
        }
        try:
            R.unmade(o, "this organism's rerun exists here or on main: each organism is rerun once")
            rows[aid]["step_would_run_again"] = True
        except SystemExit as e:
            rows[aid]["step_would_run_again"] = False
            rows[aid]["refusal"] = clean(str(e))
    return {"first_push": {"went_through": push.returncode == 0, "why_not": clean(push.stderr).strip().splitlines()[-1:]},
            "plain_git_pull": {"went_through": plain.returncode == 0, "message": [ln for ln in clean(plain.stderr).splitlines() if ln.strip()][:2]},
            "reconcile": {"how": how, "went_through": pull.returncode == 0}, "push_after": pushed.returncode == 0, "reruns": rows}


def parallel_fetch(origin: Path) -> dict:
    c = TMP / "fetcher"
    g(TMP, "clone", "-q", "-b", "main", str(origin), str(c))
    res = []
    for trial in range(5):
        other = TMP / f"mover{trial}"
        g(TMP, "clone", "-q", "-b", "main", str(origin), str(other))
        (other / f"note{trial}.md").write_text("moves main\n")
        g(other, "add", ".")
        g(other, "commit", "-q", "--no-verify", "-m", "main moves")
        g(other, "push", "-q", "origin", "HEAD:main")
        with ThreadPoolExecutor(12) as ex:
            rs = list(ex.map(lambda _: subprocess.run(["git", "fetch", "-q", "origin"], cwd=c, capture_output=True, text=True), range(12)))
        res.append({"failed": sum(r.returncode != 0 for r in rs), "errors": sorted({clean(r.stderr.strip().splitlines()[-1]) for r in rs if r.returncode})[:2]})
    return {"trials_of_12_concurrent_fetches_after_main_moved": res}


def main():
    t0 = time.time()
    CFG.write_text("")
    res = {}
    try:
        for how in ("merge", "rebase"):
            origin = TMP / f"origin-{how}.git"
            g(TMP, "init", "-q", "--bare", str(origin))
            res[how] = reconcile(how, origin)
        res["parallel_fetch"] = parallel_fetch(TMP / "origin-merge.git")
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    res["wall_seconds"] = round(time.time() - t0, 1)
    (Path(__file__).parent / "p6_rebase.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
