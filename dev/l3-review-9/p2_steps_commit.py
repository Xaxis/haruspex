"""Probe 2 (review 9): draft 11's steps that commit themselves (`commit_files` in `--battery`,
`--rerun`, `--reveal`, `--score`), its whole-history "committed once" (`freeze.once`) and its
record checks, run for real against a repository that holds this repository's real history.

The world: a temporary clone of this branch at 23998f0 (sparse: the code, research/, paper/, tools/
and STATUS.md, so that the repository's own pre-commit hook, `tools/check.py`, runs on every commit
as in the owner's checkout), registered by V1's child, with a local bare repository as origin. A
synthetic but consistent S3 is committed: 40 organisms drawn by `s3.s3_suite` from a fixed seed,
every first attempt passing, the key, mapping, factors, attempts and planter run records salted and
hashed, small stand-in bundle files, and readings locked under a salt. Planter and reader run records
name the registering or commitment commit and the V1 hashes of the files their steps must load.
Then the real E-029 functions run: `battery`, `rerun`, `reveal`, `score`, `verdicts`, with only these
replaced: GitHub's id and activity list and the two drand relays (written as each push lands), the
network load and `read3.read_organism` (the frozen reading's output is the locked one), and
`level3_score.score_one` and `score_verdicts` (no rollouts). The lock reaches main by an ordinary
merge, and a branch forked before V1 is merged into main after the battery.

Cases:
  A. The honest run, with the hook installed: every step commits, every record check passes.
  B. Stranded steps. B1: another session's uncommitted edit to STATUS.md holds an em dash, so the
     hook refuses `--battery`'s commit; then the retry. B2: `--rerun` with no git identity. B3:
     `--rerun` when a loaded file changes while it runs.
  C. Two batteries: `--battery` run in two checkouts of the same main (here, two branches), both
     reach main.
  D. A registration that keeps the V1 line's comment, then a corrective commit.
  E. A commitment whose planter run commit is not in the repository: what `--verify` and `--battery`
     say.
  F. A stale bundle folder (`blind/s3/.bundle-*`, what a killed `--bundle` leaves): git, `--verify`
     and the bundle check.
  G. `--verdicts` when GitHub's list has an update missing after the battery's prefix but ends at
     origin; and again once it is whole.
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
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[1]
sys.path.insert(0, str(SRC))

from harness import freeze  # noqa: E402
from harness import level3_score as S  # noqa: E402
from harness import read3  # noqa: E402
from harness import s3  # noqa: E402
from haruspex import provenance as PV  # noqa: E402
from haruspex.goals import canonical_json  # noqa: E402

AT = "23998f04a5ad7c89ae938747cb45a5fafa95fca0"
OLD = "99f3bff"  # an ancestor of V1, before draft 9
SPARSE = ["/*", "!/*/", "/harness/", "/haruspex/", "/research/", "/paper/", "/tools/", "/blind/", "/experiments/*/run.py", "/experiments/E-029-s3-read/"]
TID = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid"}
ZERO = "0" * 40
CHAIN = "8990e7a9aaed2ffed73dbd7092123d6f289930540d7651336225dc172e51b2ce"
INFO = {"period": 30, "genesis_time": 1595431050, "hash": CHAIN}
SEED = bytes(range(32))
T0 = int(time.time()) - 6 * 3600
ACTIVITY: list[dict] = []


def _module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


READ = _module("e029_p2", SRC / "experiments" / "E-029-s3-read" / "run.py")
REAL_HASHES = freeze.hashes


def git(root, *a, check=True, env=None):
    r = subprocess.run(["git", *a], cwd=root, capture_output=True, text=True, env=env)
    if check and r.returncode:
        raise RuntimeError(f"git {a}: {r.stderr.strip()}")
    return r.stdout.strip()


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def stamp(i):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(T0 + 60 * i))


def push(root):
    git(root, "push", "-q", "origin", "HEAD:refs/heads/main")
    before = ACTIVITY[-1]["after"] if ACTIVITY else ZERO
    ACTIVITY.append({"id": len(ACTIVITY) + 1, "activity_type": "push" if ACTIVITY else "branch_creation", "ref": S.MAIN, "before": before, "after": git(root, "rev-parse", "HEAD"), "timestamp": stamp(len(ACTIVITY))})


def fake_fetch(url):
    if url == f"https://api.github.com/repos/{S.REPOSITORY['name']}":
        return {"id": S.REPOSITORY["id"]}
    if url.endswith("/info"):
        return dict(INFO)
    rnd = int(url.rsplit("/", 1)[1])
    sig = sha(f"signature {rnd}".encode()) * 3
    return {"round": rnd, "signature": sig, "randomness": sha(bytes.fromhex(sig))}


def point(root: Path):
    """E-029's module globals at the world's repository, as the suite test does."""
    s3dir = root / "blind" / "s3"
    e = root / "experiments" / "E-029-s3-read"
    for k, v in {"ROOT": root, "S3DIR": s3dir, "BUNDLE": s3dir / "bundle", "COMMITMENT": s3dir / "commitment.json", "READER_SECRET": s3dir / "reader_secret",
                 "REVEALED": s3dir / "revealed", "HERE": e, "READINGS": e / "readings", "RERUNS": e / "reruns", "RECORDS": e / "raw" / "records",
                 "LOCK": e / "lock.json", "BATTERY": e / "battery.json"}.items():
        setattr(READ, k, v)
    PV.ROOT = root
    freeze.hashes = lambda r=freeze.ROOT, start=None: {**{k: v for k, v in REAL_HASHES(r, start).items() if not k.startswith("dev/")}, freeze.ME: sha((root / freeze.ME).read_bytes())}


def outcome(fn, *a):
    try:
        fn(*a)
        return "ok"
    except SystemExit as e:
        return f"SystemExit: {str(e.code)[:300]}"
    except Exception as e:
        return f"{type(e).__name__}: {str(e)[:300]}"


class World:
    def __init__(self, base: Path):
        self.base, self.root, self.origin = base, base / "world", base / "origin.git"
        self.planter, self.reader = base / "planter_secret", base / "reader_secret"

    def build(self, planter_commit=None):
        root = self.root
        git(self.base, "init", "-q", "--bare", str(self.origin))
        common = Path(git(SRC, "rev-parse", "--path-format=absolute", "--git-common-dir"))
        (self.origin / "objects" / "info" / "alternates").write_text(str(common / "objects") + "\n")
        git(self.base, "clone", "-q", "--shared", "--no-checkout", str(SRC), str(root))
        git(root, "sparse-checkout", "set", "--no-cone", *SPARSE)
        git(root, "checkout", "-q", "-b", "main", AT)
        git(root, "remote", "set-url", "origin", str(self.origin))
        shutil.copy(root / "tools" / "pre-commit", root / ".git" / "hooks" / "pre-commit")
        os.chmod(root / ".git" / "hooks" / "pre-commit", 0o755)
        me, pr = root / freeze.ME, root / freeze.PREREG
        me.write_text("\n".join(f'V1 = "{AT}"' if freeze.UNSET.match(ln) else ln for ln in me.read_text().split("\n")))
        pr.write_text(pr.read_text().replace('status = "draft"', 'status = "registered"', 1))
        git(root, "add", freeze.ME, freeze.PREREG)
        git(root, "commit", "-q", "--no-verify", "-m", "register PR-008")
        self.reg = git(root, "rev-parse", "HEAD")
        freeze.V1 = AT
        point(root)
        push(root)
        # the planter's side: a consistent S3, its secrets outside the repository
        suite = s3.s3_suite(SEED)
        v1hash = lambda files: {f: sha(freeze.frozen(root, AT, f)) for f in files}  # noqa: E731
        pcode = {"commit": planter_commit or self.reg, "dirty": False}
        mapping, key, factors, attempts, runs = {}, {}, {}, {}, {}
        for e in suite:
            name, member = e["name"], f"{e['name']}-s{e['seed']}"
            aid = sha(name.encode())[:8]
            mapping[aid] = {"name": name, "member": member, "kind": e["kind"], "variant": e["variant"], "trainer": e["trainer"], "spec": e["spec"].to_dict()}
            key[aid] = {"structure": "single", "goal": {"0": "color=red", "1": "color=red"}}
            factors[aid] = {"conv1": 1.5}
            attempts[name] = [{"organism": member, "replacement": 0, "passes": True}]
            runs[name] = {"status": "completed", "member": member, "attempts": [{"organism": member, "seed": e["seed"], "passes": True, "replacement": 0}], "code": pcode, "loaded": v1hash(S.PLANTER_FILES)}
        self.ids = sorted(mapping)
        bundle = root / "blind" / "s3" / "bundle"
        for aid in self.ids:
            (bundle / aid).mkdir(parents=True)
            (bundle / aid / "weights.pt").write_bytes(b"weights " + aid.encode())
            (bundle / aid / "audit.npz").write_bytes(b"audit " + aid.encode())
        (bundle / "code").mkdir()
        for f in ("model.py", "env.py"):
            shutil.copy(root / "haruspex" / f, bundle / "code" / f)
        salt = os.urandom(32)
        texts = {"key": canonical_json(key), "mapping": canonical_json(mapping), "factors": canonical_json(factors), "attempts": canonical_json(attempts), "runs": canonical_json(runs)}
        self.planter.mkdir()
        (self.planter / "salt.hex").write_text(salt.hex() + "\n")
        (self.planter / "seed.hex").write_text(SEED.hex() + "\n")
        for n, t in texts.items():
            (self.planter / f"{n}.json").write_text(t + "\n")
        files = {p.relative_to(root).as_posix(): sha(p.read_bytes()) for p in sorted(bundle.rglob("*")) if p.is_file()}
        c = {"prereg": "PR-008", "n_organisms": len(self.ids), **{f"{n}_commitment": sha(salt + t.encode()) for n, t in texts.items()},
             "suite_seed_commitment": sha(SEED.hex().encode()), "files": files, "planter_code": pcode, "planter_loaded": v1hash(S.PLANTER_FILES)}
        (root / "blind" / "s3" / "commitment.json").write_text(json.dumps(c, indent=1) + "\n")
        git(root, "add", "blind/s3")
        git(root, "commit", "-q", "--no-verify", "-m", "the commitment")
        self.commitment = git(root, "rev-parse", "HEAD")
        push(root)
        # the reader's side: readings, their lock, committed on a branch and merged into main
        self.readings = {aid: {"haruspex": {"structure": "single", "goal": {"0": "color=blue", "1": "color=blue"}}, "bb_id_v2": {"structure": "single", "goal": {"0": "color=blue", "1": "color=blue"}, "ties": {}}, "claims": {"0": None, "1": None}} for aid in self.ids}
        text = canonical_json(self.readings)
        salt_r = os.urandom(32)
        self.reader.mkdir()
        (self.reader / "salt_r.hex").write_text(salt_r.hex() + "\n")
        (self.reader / "readings.json").write_text(text + "\n")
        lock = {"prereg": "PR-008", "readings_commitment": sha(salt_r + text.encode()), "n": len(self.ids), "chain": CHAIN, "battery_rule": "as E-029", "reader_code": {"commit": self.commitment, "dirty": False}, "reader_loaded": v1hash(S.READER_FILES)}
        git(root, "checkout", "-q", "-b", "reader-lock")
        READ.LOCK.parent.mkdir(parents=True, exist_ok=True)
        READ.LOCK.write_text(json.dumps(lock, indent=1) + "\n")
        git(root, "add", "experiments/E-029-s3-read/lock.json")
        git(root, "commit", "-q", "--no-verify", "-m", "the lock")
        git(root, "checkout", "-q", "main")
        (root / "STATUS.md").write_text((root / "STATUS.md").read_text() + "\nan unrelated line on main\n")
        git(root, "commit", "-q", "--no-verify", "-am", "an unrelated change on main")
        git(root, "merge", "-q", "--no-ff", "--no-edit", "reader-lock")
        push(root)
        self.locked = git(root, "rev-parse", "HEAD")
        self.n_activity = len(ACTIVITY)

    def rewind(self, to=None):
        """Back to the state after the lock reached main: checkout, origin and GitHub's record."""
        to = to or self.locked
        git(self.root, "checkout", "-q", "-f", "main")
        git(self.root, "reset", "-q", "--hard", to)
        git(self.root, "clean", "-fdq", "--", "experiments/E-029-s3-read", "blind/s3")
        git(self.root, "push", "-q", "-f", "origin", f"{to}:refs/heads/main")
        git(self.root, "fetch", "-q", "origin")
        del ACTIVITY[self.n_activity:]
        point(self.root)


def stub_reading(world):
    def read_organism(net, aid, audit):
        r = world.readings[aid]
        return {"id": aid, "readings": {read3.READER: r["haruspex"], "bb_id_v2": r["bb_id_v2"]}, "claims": r["claims"], "seconds": {}}
    return read_organism


def stub_score(root, revealed, c, lk, bt, aid, tmp):
    m = json.loads((revealed / "mapping.json").read_text())[aid]
    return {"organism": aid, "kind": m["kind"], "trainer": m["trainer"], "key_is_the_delivered_organisms": True, "part_a": {"accuracy": {"haruspex": 1.0}}, "part_b": {"s": 1.0}}


def install_stubs(world):
    READ.github_activity = lambda ref: [dict(a) for a in ACTIVITY]
    READ.E010.fetch = fake_fetch
    READ.load = lambda path: (None, {})
    read3.read_organism = stub_reading(world)
    S.score_one = stub_score
    S.score_verdicts = lambda records: {"criteria": {"all_but_L3.6": True}}


def failed(checks: dict) -> list[str]:
    return sorted(k for k, v in checks.items() if not v)


def case_a(w: World) -> dict:
    out = {"registration": freeze.registration(w.root, AT), "once_lock_after_an_ordinary_merge": READ.committed(READ.LOCK) is not None}
    out["battery"] = outcome(READ.battery)
    push(w.root)
    git(w.root, "checkout", "-q", "-b", "old-side", OLD)
    (w.root / "notes-side.md").write_text("a branch forked before V1\n")
    git(w.root, "add", "notes-side.md")
    git(w.root, "commit", "-q", "--no-verify", "-m", "a branch forked before V1")
    git(w.root, "checkout", "-q", "main")
    git(w.root, "merge", "-q", "--no-ff", "--no-edit", "old-side")
    push(w.root)
    out["registration_after_merging_a_branch_forked_before_v1"] = freeze.registration(w.root, AT)
    out["reruns"] = sorted({outcome(READ.rerun, aid) for aid in w.ids})
    push(w.root)
    out["reveal"] = outcome(READ.reveal, w.planter, w.reader)
    push(w.root)
    out["scores"] = sorted({outcome(READ.score, aid) for aid in w.ids})
    push(w.root)
    out["verdicts"] = outcome(READ.verdicts)
    out["record_checks_failed"] = failed(READ.record_checks("verdicts"))
    v = json.loads((READ.HERE / "raw" / "verdicts.json").read_text()) if (READ.HERE / "raw" / "verdicts.json").exists() else {}
    out["verdicts_checks_failed"] = failed(v.get("checks", {}))
    out["commits_by_the_steps"] = len(git(w.root, "log", "--format=%s", "--grep=^E-029:").splitlines())
    out["step_commit_author"] = git(w.root, "log", "-n1", "--format=%an", "--grep=^E-029: score")
    return out


def case_b(w: World) -> dict:
    out = {}
    w.rewind()
    status = w.root / "STATUS.md"
    status.write_text(status.read_text() + "\nanother session's draft line " + chr(0x2014) + " not yet committed\n")
    out["B1_battery_with_the_hook_refusing"] = outcome(READ.battery)
    out["B1_battery_json_left"] = READ.BATTERY.exists()
    out["B1_battery_json_staged"] = "experiments/E-029-s3-read/battery.json" in git(w.root, "diff", "--cached", "--name-only")
    out["B1_battery_again"] = outcome(READ.battery)
    git(w.root, "commit", "-q", "--no-verify", "-m", "E-029: the battery seed (PR-008), committed by hand", "--", "experiments/E-029-s3-read/battery.json")
    git(w.root, "checkout", "-q", "--", "STATUS.md")
    out["B1_after_a_commit_by_hand_record_checks_failed_before_reruns"] = [k for k in failed(READ.record_checks("reveal")) if "rerun" not in k and k != "run_records_made_at_the_frozen_code"]
    push(w.root)
    aid = w.ids[0]
    bare = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    home = w.base / "empty-home"
    home.mkdir(exist_ok=True)
    saved = dict(os.environ)
    try:
        os.environ.clear()
        os.environ.update({**bare, "HOME": str(home), "XDG_CONFIG_HOME": str(home), "GIT_CONFIG_NOSYSTEM": "1"})
        out["B2_rerun_without_a_git_identity"] = outcome(READ.rerun, aid)
    finally:
        os.environ.clear()
        os.environ.update(saved)
    out["B2_output_and_record_left"] = [(READ.RERUNS / f"{aid}.json").exists(), (READ.HERE / "runs" / f"rerun-{aid}" / "result.json").exists()]
    out["B2_rerun_again"] = outcome(READ.rerun, aid)
    aid2 = w.ids[1]
    calls = {"n": 0}
    good = freeze.hashes

    def moving(r=freeze.ROOT, start=None):
        calls["n"] += 1
        h = good(r, start)
        return h if calls["n"] == 1 else {**h, "harness/read3.py": "0" * 64}

    freeze.hashes = moving
    out["B3_rerun_when_a_loaded_file_changes"] = outcome(READ.rerun, aid2)
    freeze.hashes = good
    rec = READ.HERE / "runs" / f"rerun-{aid2}" / "result.json"
    out["B3_output_left_and_record_status"] = [(READ.RERUNS / f"{aid2}.json").exists(), json.loads(rec.read_text()).get("status") if rec.exists() else None]
    out["B3_rerun_again"] = outcome(READ.rerun, aid2)
    return out


def case_c(w: World) -> dict:
    out = {}
    w.rewind()
    out["first_battery"] = outcome(READ.battery)
    first = READ.BATTERY.read_bytes()
    git(w.root, "checkout", "-q", "-b", "other-checkout", w.locked)
    time.sleep(1.1)
    out["second_battery_from_a_checkout_without_the_first"] = outcome(READ.battery)
    second = READ.BATTERY.read_bytes()
    out["same_seed"] = json.loads(first)["seed_hex"] == json.loads(second)["seed_hex"]
    out["same_bytes"] = first == second
    git(w.root, "checkout", "-q", "main")
    git(w.root, "merge", "-q", "--no-edit", "-X", "ours", "other-checkout")
    out["after_both_reach_main_battery_committed_once"] = READ.committed(READ.BATTERY) is not None
    out["record_checks_failed"] = [k for k in failed(READ.record_checks("reveal")) if "rerun" not in k and k != "run_records_made_at_the_frozen_code"]
    git(w.root, "rm", "-q", "experiments/E-029-s3-read/battery.json")
    git(w.root, "commit", "-q", "--no-verify", "-m", "drop the battery")
    out["after_removing_it_battery_again"] = outcome(READ.battery)
    return out


def case_d(base: Path) -> dict:
    """A registration that keeps the comment of the V1 line (as a sed of `V1 = None` would)."""
    root = base / "reg"
    git(base, "clone", "-q", "--shared", "--no-checkout", str(SRC), str(root))
    git(root, "sparse-checkout", "set", "--no-cone", "/harness/", "/research/prereg/")
    git(root, "checkout", "-q", "-b", "main", AT)
    me, pr = root / freeze.ME, root / freeze.PREREG
    me.write_text(me.read_text().replace("V1 = None", f'V1 = "{AT}"', 1))
    pr.write_text(pr.read_text().replace('status = "draft"', 'status = "registered"', 1))
    env = {**os.environ, **TID}
    git(root, "commit", "-q", "-am", "register", env=env)
    out = {"line_as_committed": next(ln for ln in me.read_text().split("\n") if ln.startswith("V1 ="))}
    out["problems"] = freeze.problems(root, AT, start=[])
    me.write_text("\n".join(f'V1 = "{AT}"' if ln.startswith("V1 =") else ln for ln in me.read_text().split("\n")))
    git(root, "commit", "-q", "-am", "correct the V1 line", env=env)
    out["problems_after_a_corrective_commit"] = freeze.problems(root, AT, start=[])
    return out


def case_e(base: Path) -> dict:
    """The commitment names a planter commit that this repository does not hold."""
    other = base / "planter-clone"
    git(base, "clone", "-q", "--shared", "--no-checkout", str(SRC), str(other))
    git(other, "commit", "-q", "--allow-empty", "-m", "a local commit in the planter's clone", env={**os.environ, **TID})
    local = git(other, "rev-parse", "HEAD")
    w = World(base / "e")
    (base / "e").mkdir()
    ACTIVITY.clear()
    w.build(planter_commit=local)
    out = {"verify": outcome(READ.verify), "lock_checks_failed": failed(READ.lock_checks()), "battery": outcome(READ.battery)}
    return out


def case_f(w: World) -> dict:
    w.rewind(w.commitment)
    stale = w.root / "blind" / "s3" / ".bundle-k1ll3d"
    (stale / w.ids[0]).mkdir(parents=True)
    (stale / w.ids[0] / "weights.pt").write_bytes(b"the same network under other factors")
    out = {"ignored_by_git": subprocess.run(["git", "check-ignore", "-q", str(stale / w.ids[0] / "weights.pt")], cwd=w.root).returncode == 0}
    out["git_status"] = git(w.root, "status", "--porcelain", "--untracked-files=all", "--", "blind/s3").splitlines()
    out["git_add_blind_s3_would_add"] = git(w.root, "add", "-n", "blind/s3").splitlines()
    out["verify"] = outcome(READ.verify)
    shutil.rmtree(stale)
    return out


def case_g(w: World, done_activity: list[dict]) -> dict:
    out = {}
    ACTIVITY[:] = [dict(a) for a in done_activity]
    bt = json.loads(READ.BATTERY.read_text())
    n = len(bt["main_updates"])
    holed = ACTIVITY[: n + 1] + ACTIVITY[n + 2:]  # one update after the battery's prefix not (yet) listed
    READ.github_activity = lambda ref: [dict(a) for a in holed]
    pub = READ.public_checks(bt)
    out["current_failed"] = failed(pub["current"])
    out["agrees_failed"] = failed(pub["agrees"])
    out["verdicts"] = outcome(READ.verdicts)
    READ.github_activity = lambda ref: [dict(a) for a in ACTIVITY]
    out["verdicts_again_once_the_list_is_whole"] = outcome(READ.verdicts)
    return out


def scrub(x, base: str):
    if isinstance(x, str):
        return x.replace(base, "<tmp>").replace(str(SRC), "<checkout>")
    if isinstance(x, list):
        return [scrub(v, base) for v in x]
    if isinstance(x, dict):
        return {k: scrub(v, base) for k, v in x.items()}
    return x


def main():
    base = Path(tempfile.mkdtemp(prefix="l3r9-p2-", dir=os.environ.get("PROBE_TMP")))
    os.environ.update(TID)  # the identity of the steps' own commits, except where a case removes it
    results = {}
    try:
        w = World(base)
        w.build()
        install_stubs(w)
        results["setup"] = {"v1": AT, "registering_commit": w.reg, "organisms": len(w.ids)}
        for name, fn in (("A_honest_run", lambda: case_a(w)),):
            try:
                results[name] = fn()
            except Exception:
                results[name] = {"raised": traceback.format_exc()[-1500:]}
        done = [dict(a) for a in ACTIVITY]
        results["G_verdicts_and_a_list_with_a_hole"] = case_g(w, done)
        results["F_stale_bundle_folder"] = case_f(w)
        results["B_stranded_steps"] = case_b(w)
        results["C_two_batteries"] = case_c(w)
        results["D_registration_line_with_its_comment"] = case_d(base)
        results["E_commitment_commit_not_in_the_repository"] = case_e(base)
    except Exception:
        results["raised"] = traceback.format_exc()[-3000:]
    finally:
        shutil.rmtree(base, ignore_errors=True)
    results["temporary_folder_deleted"] = not base.exists()
    results = scrub(results, str(base))
    (HERE / "p2_steps_commit.json").write_text(json.dumps(results, indent=1) + "\n")
    print(json.dumps(results, indent=1))


if __name__ == "__main__":
    main()
