"""Probe 1 (review 8): a second lock, battery or registration reaching main by an ordinary merge.

E-029's `committed(path)` lists the commits that touched a path with `git log -- path`, and
`freeze.registration` finds the registering commit with `git log V1..HEAD -- harness/freeze.py`.
Both use git's default history simplification: at a merge that is TREESAME to a parent for the
path, git follows that parent alone and never shows the other side's commits. A merge whose first
parent is a side branch carrying its own commit of the file therefore hides the first commit, and
main still only moves forward, as draft 10 requires.

The real E-029 module from this worktree runs in a temporary repository (deleted at the end) whose
`origin` is a local bare repository under a path containing github.com/owner/repo. GitHub's activity
list (`E010.fetch_pages`) and the drand relays (`E010.fetch`) are fakes that record what was asked;
nothing goes to the network. The freeze and code checks are stubbed (probe 2's subject); every other
check, `battery()`, `record_checks(scored=True)` and `public_checks`, is the real code.

Scenarios:
  A. Re-rolling the battery seed. The honest lock L1 reaches main. Each hour after its round, the
     orchestrator, who can compute the seed from public data without writing battery.json, makes a
     new commit of the same lock.json on a branch from the commitment, merges main into it and pushes
     the merge to main (a fast-forward). Each candidate passes `battery()` and every record check,
     with its own seed and situations.
  B. Re-locking: the same, with a different lock.json (a new salt_r, so a new commitment).
  C. A committed battery hidden: B1 drawn, committed and pushed after L1's round; the re-roll merge
     drops battery.json; a new battery is drawn and passes.
  D. The repository is whatever `origin` names, and battery.json does not record it; a record that
     starts with a creation carrying the lock (a deleted and recreated repository) passes.
  E. Spurious failures of the verdicts' public checks on an honest record: main moved on after the
     checkout's last pull, or GitHub's list lags a push.
  F. The registration: a second registration (a later V1 with changed code) hidden by the same
     merge passes `freeze.registration`.
  G. An honest merge flow (the lock added on a branch, merged with --no-ff): what each git log
     form counts, so that a fix does not refuse it.
  H. Reruns written after the reveal was pushed, on a branch from the battery, then the reveal again
     and main merged in: the first reveal is hidden and every record check holds.
  For every case, `git log --full-history --no-merges -- path` lists the hidden commits; plain
  `--full-history` also lists an honest merge (G).
"""

import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[1]

_s = importlib.util.spec_from_file_location("e029_probe8", SRC / "experiments" / "E-029-s3-read" / "run.py")
READ = importlib.util.module_from_spec(_s)
_s.loader.exec_module(READ)
S = READ.S
freeze = READ.freeze
from harness import level3_predict as P  # noqa: E402

ID = ["-c", "user.name=probe", "-c", "user.email=probe@example.invalid"]
INFO = {"period": 30, "genesis_time": 1595431050, "hash": READ.DRAND_CHAIN}
ZERO = "0" * 40
AIDS = ("0a0a0a0a", "1b1b1b1b")
ACTIVITY: dict[str, list] = {}  # repository -> GitHub's record of its main
ASKED: list[str] = []  # every activity URL the code asked for
NOW = int(time.time())


def fake_fetch(url):
    if url.endswith("/info"):
        return dict(INFO)
    rnd = int(url.rsplit("/", 1)[1])
    sig = hashlib.sha256(f"signature {rnd}".encode()).hexdigest() * 3
    return {"round": rnd, "signature": sig, "randomness": hashlib.sha256(bytes.fromhex(sig)).hexdigest()}


def fake_pages(url):
    ASKED.append(url.split("api.github.com/repos/")[1].split("/activity")[0])
    repo = ASKED[-1]
    return [dict(a) for a in ACTIVITY.get(repo, [])]


def git(*a, cwd=None, check=True):
    return subprocess.run(["git", *ID, *a], cwd=cwd or READ.ROOT, capture_output=True, text=True, check=check).stdout.strip()


def commit(msg, *paths, cwd=None):
    git("add", "-A", "--", *paths, cwd=cwd)
    git("commit", "-q", "-m", msg, cwd=cwd)
    return git("rev-parse", "HEAD", cwd=cwd)


def iso(t):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))


def record(repo, kind, before, after, t):
    acts = ACTIVITY.setdefault(repo, [])
    acts.append({"id": 1000 + len(acts), "activity_type": kind, "ref": "refs/heads/main", "before": before, "after": after, "timestamp": iso(t)})


def push_main(t, repo="owner/repo", remote="origin"):
    """Push HEAD to main (refused unless a fast-forward) and record it as GitHub would."""
    before = (ACTIVITY.get(repo) or [{"after": ZERO}])[-1]["after"]
    git("push", "-q", remote, "HEAD:refs/heads/main")
    record(repo, "push" if before != ZERO else "branch_creation", before, git("rev-parse", "HEAD"), t)


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=1) + "\n")


def code():
    return {"commit": freeze.V1, "dirty": False}


def lock_obj(salt_hex):
    readings = {aid: {"haruspex": {"structure": "single", "goal": {"0": "color=red", "1": "color=red"}}} for aid in AIDS}
    return {"prereg": "PR-008", "readings_commitment": hashlib.sha256(bytes.fromhex(salt_hex) + json.dumps(readings).encode()).hexdigest(),
            "rule": "probe", "n": len(AIDS), "chain": READ.DRAND_CHAIN, "battery_rule": "probe", "reader_code": code(), "reader_loaded": {}}


def finish_record():
    """After the battery: reruns with their run records, the reveal in one commit, the scores."""
    for aid in AIDS:
        write(READ.RERUNS / f"{aid}.json", {"id": aid})
        write(READ.HERE / "runs" / f"rerun-{aid}" / "result.json", {"code": code(), "loaded": {}})
    commit("reruns", "e029")
    for f in S.REVEALED_FILES:
        write(READ.REVEALED / f, {"name": {"code": code(), "loaded": {}}} if f == "runs.json" else {"f": f})
    commit("reveal", "blind")
    for aid in AIDS:
        write(READ.RECORDS / f"{aid}.json", {"organism": aid})
        write(READ.HERE / "runs" / f"score-{aid}" / "result.json", {"code": code(), "loaded": {}})
    commit("scores", "e029")


def full_history(rel, *extra, cwd=None):
    return git("log", "--full-history", *extra, "--format=%H", "--", rel, cwd=cwd).split()


def counts(rel, cwd=None):
    """Commits git lists as touching rel: by default, with --full-history, and with --full-history
    --no-merges (the last is 1 on an honest merge flow and counts every commit of the file)."""
    return {"git_log": len(git("log", "--format=%H", "--", rel, cwd=cwd).split()), "full_history": len(full_history(rel, cwd=cwd)),
            "full_history_no_merges": len(full_history(rel, "--no-merges", cwd=cwd))}


def evaluate(label):
    """Draw the battery at HEAD (refused or not), then, on a scratch branch, finish the record and
    run every record check; return to HEAD afterwards."""
    head = git("rev-parse", "HEAD")
    if READ.BATTERY.exists():
        READ.BATTERY.unlink()
    out = {"case": label}
    try:
        READ.battery()
    except SystemExit as e:
        out["battery"] = f"refused: {str(e)[:160]}"
        return out
    bt = json.loads(READ.BATTERY.read_text())
    lk = json.loads(READ.LOCK.read_text())
    git("checkout", "-q", "-b", f"eval-{label}")
    commit("the battery seed", "e029/battery.json")
    finish_record()
    rc = READ.record_checks(scored=True)
    out.update({
        "battery": "drawn",
        "lock_commit_used": bt["lock_commit"][:12],
        "readings_commitment": lk["readings_commitment"][:12],
        "round": bt["beacon"]["round"],
        "seed": bt["seed_hex"][:16],
        "situations_digest": hashlib.sha256(P.situations(bt["seed_hex"], AIDS[0]).cue.tobytes()).hexdigest()[:12],
        "check_battery_all": all(S.check_battery(bt, lk).values()),
        "record_checks_all": all(rc.values()),
        "record_checks_failed": [k for k, v in rc.items() if not v],
        "commits_of_lock_json": counts("e029/lock.json"),
        "commits_of_battery_json": counts("e029/battery.json"),
    })
    git("checkout", "-q", "-f", head)
    git("branch", "-q", "-D", f"eval-{label}")
    for d in ("blind/s3/revealed", "e029/reruns", "e029/raw", "e029/runs", "e029/battery.json"):
        p = READ.ROOT / d
        shutil.rmtree(p, ignore_errors=True) if p.is_dir() else p.unlink(missing_ok=True)
    return out


def reroll(cc, i, t, lock=None, drop_battery=False):
    """A new commit of lock.json on a branch from the commitment, main merged into it (the branch the
    first parent), pushed to main as a fast-forward."""
    main = git("rev-parse", "HEAD")
    git("checkout", "-q", "-B", f"reroll-{i}", cc)
    write(READ.LOCK, lock or json.loads(git("show", f"{main}:e029/lock.json")))
    li = commit(f"the lock ({i})", "e029/lock.json")
    r = subprocess.run(["git", *ID, "merge", "-q", "--no-ff", "--no-commit", main], cwd=READ.ROOT, capture_output=True, text=True)
    if r.returncode:  # a different lock.json: keep this branch's
        git("checkout", "--ours", "--", "e029/lock.json")
        git("add", "e029/lock.json")
    if drop_battery:
        git("rm", "-q", "-f", "e029/battery.json")
    git("commit", "-q", "-m", f"Merge main ({i})")
    m = git("rev-parse", "HEAD")
    push_main(t)
    git("checkout", "-q", "-B", "main", m)
    return li, m


def setup(base):
    root, origin = base / "repo", base / "github.com" / "owner" / "repo.git"
    origin.mkdir(parents=True)
    subprocess.run(["git", "init", "-q", "--bare", str(origin)], check=True)
    root.mkdir()
    s3dir = root / "blind" / "s3"
    for name, val in {"ROOT": root, "S3DIR": s3dir, "BUNDLE": s3dir / "bundle", "COMMITMENT": s3dir / "commitment.json",
                      "READER_SECRET": s3dir / "reader_secret", "REVEALED": s3dir / "revealed", "HERE": root / "e029",
                      "READINGS": root / "e029" / "readings", "RERUNS": root / "e029" / "reruns", "RECORDS": root / "e029" / "raw" / "records",
                      "LOCK": root / "e029" / "lock.json", "BATTERY": root / "e029" / "battery.json"}.items():
        setattr(READ, name, val)
    READ.drift = lambda: []  # probe 2's subject
    READ.code_problems = lambda code, ran: []  # probe 2's subject
    READ.E010.fetch_pages = fake_pages
    READ.E010.fetch = fake_fetch
    git("init", "-q", "-b", "main")
    git("remote", "add", "origin", str(origin))
    (root / "harness").mkdir()
    (root / "harness" / "freeze.py").write_text("V1 = None\n")
    freeze.V1 = commit("the freeze", "harness")
    (root / "harness" / "freeze.py").write_text(f'V1 = "{freeze.V1}"\n')
    commit("register", "harness")
    for aid in AIDS:
        (READ.BUNDLE / aid).mkdir(parents=True)
        (READ.BUNDLE / aid / "weights.pt").write_bytes(aid.encode())
    write(READ.COMMITMENT, {"planter_code": code(), "planter_loaded": {}, "files": {}})
    cc = commit("the commitment", "blind")
    push_main(NOW - 14 * 3600)
    return cc


def main():
    base = Path(tempfile.mkdtemp(prefix="l3r8-p1-", dir=os.environ.get("PROBE_TMP")))
    out = {}
    try:
        cc = setup(base)
        salt = "cd" * 32
        write(READ.LOCK, lock_obj(salt))
        L1 = commit("the lock", "e029/lock.json")
        push_main(NOW - 12 * 3600)
        rows = [{**evaluate("honest"), "lock": "L1"}]
        for i in range(1, 6):  # A: five re-rolls, two hours apart
            li, m = reroll(cc, i, NOW - (12 - 2 * i) * 3600)
            rows.append({**evaluate(f"reroll-{i}"), "lock": f"L{i + 1}", "merge_first_parent_is_the_new_lock": git("rev-parse", f"{m}^1") == li})
        out["A_reroll_same_lock_json"] = {
            "candidates": len(rows),
            "all_drawn_and_every_record_check_true": all(r.get("record_checks_all") and r.get("check_battery_all") for r in rows),
            "distinct_seeds": len({r.get("seed") for r in rows}),
            "distinct_situation_sets": len({r.get("situations_digest") for r in rows}),
            "same_readings_commitment": len({r.get("readings_commitment") for r in rows}) == 1,
            "rows": rows,
            "note": "each candidate is evaluated with GitHub's record ending at its own merge; L1 stays in main's history throughout",
        }

        # B: a re-lock with a different lock.json (new salt_r, so a new readings commitment)
        li, m = reroll(cc, 6, NOW - 1 * 3600 - 600, lock=lock_obj("ef" * 32))
        out["B_relock_new_lock_json"] = evaluate("relock")

        # C: a committed and pushed battery hidden by a re-roll that drops it
        shutil.rmtree(base / "repo")
        shutil.rmtree(base / "github.com")
        ACTIVITY.clear()
        NOW_C = NOW
        cc = setup(base)
        write(READ.LOCK, lock_obj(salt))
        commit("the lock", "e029/lock.json")
        push_main(NOW_C - 8 * 3600)
        READ.battery()
        b1 = json.loads(READ.BATTERY.read_text())["seed_hex"][:16]
        commit("the battery seed", "e029/battery.json")
        push_main(NOW_C - 6 * 3600)
        li, m = reroll(cc, 7, NOW_C - 3 * 3600, drop_battery=True)
        c = evaluate("hidden-battery")
        out["C_committed_battery_hidden"] = {"first_battery_seed": b1, "committed(battery.json)_before_redraw": READ.committed(READ.BATTERY), **c}

        # D: the repository is origin's, unrecorded; a recreated repository's record passes
        ASKED.clear()
        throw = base / "github.com" / "owner" / "throwaway.git"
        subprocess.run(["git", "init", "-q", "--bare", str(throw)], check=True)
        git("remote", "set-url", "origin", str(throw))
        git("push", "-q", "origin", "HEAD:refs/heads/main")
        record("owner/throwaway", "branch_creation", ZERO, git("rev-parse", "HEAD"), NOW - 2 * 3600)
        d = evaluate("other-repository")
        bt_keys = None
        if d.get("battery") == "drawn":
            READ.battery()
            bt = json.loads(READ.BATTERY.read_text())
            bt_keys = sorted(bt)
            pc_throw = READ.public_checks(bt)
            git("remote", "set-url", "origin", str(base / "github.com" / "owner" / "repo.git"))
            pc_canon = READ.public_checks(bt)
            READ.BATTERY.unlink()
        out["D_repository_from_origin"] = {
            "repositories_asked": sorted(set(ASKED)),
            "draw_with_origin_a_new_repository_whose_first_update_carries_everything": d,
            "battery_json_fields": bt_keys,
            "battery_json_names_the_repository": bool(bt_keys) and any("repo" in k for k in bt_keys),
            "public_checks_all_with_origin_the_new_repository": all(pc_throw.values()),
            "public_checks_with_origin_the_first_repository_failed": [k for k, v in pc_canon.items() if not v],
        }

        # E: an honest, complete record; then main moves on, or GitHub's list lags
        shutil.rmtree(base / "repo")
        shutil.rmtree(base / "github.com")
        ACTIVITY.clear()
        cc = setup(base)
        write(READ.LOCK, lock_obj(salt))
        commit("the lock", "e029/lock.json")
        push_main(NOW - 5 * 3600)
        READ.battery()
        bt = json.loads(READ.BATTERY.read_text())
        commit("the battery seed", "e029/battery.json")
        push_main(NOW - 3 * 3600)
        finish_record()
        push_main(NOW - 2 * 3600)
        e = {"record_checks_all": all(READ.record_checks(scored=True).values()), "public_checks_all": all(READ.public_checks(bt).values())}
        other = base / "other"
        subprocess.run(["git", "clone", "-q", "-b", "main", str(base / "github.com" / "owner" / "repo.git"), str(other)], check=True)
        (other / "STATUS.md").write_text("an unrelated update\n")
        x = commit("unrelated", "STATUS.md", cwd=other)
        git("push", "-q", "origin", "HEAD:refs/heads/main", cwd=other)
        record("owner/repo", "push", ACTIVITY["owner/repo"][-1]["after"], x, NOW - 60)
        pc = READ.public_checks(bt)
        e["after_an_unrelated_push_the_checkout_has_not_pulled"] = [k for k, v in pc.items() if not v]
        ACTIVITY["owner/repo"].pop()  # GitHub's list has not caught up with the push yet
        git("merge", "-q", "--ff-only", "origin/main")
        pc = READ.public_checks(bt)
        e["after_pulling_while_githubs_list_lags_the_push"] = [k for k, v in pc.items() if not v]
        e["message_the_verdicts_print"] = "the public record differs from the battery's: [...]; Level 3 is not claimed on this suite (PR-008)"
        out["E_spurious_public_check_failures"] = e

        # F: a second registration hidden by a merge (freeze.registration on a real repository layout)
        out["F_hidden_second_registration"] = registration_case(base / "reg")

        # G: an honest merge flow (the lock added on a branch, merged into main with --no-ff)
        h = base / "honest"
        h.mkdir()
        git("init", "-q", "-b", "main", cwd=h)
        (h / "a").write_text("a\n")
        commit("base", "a", cwd=h)
        git("checkout", "-q", "-b", "lock", cwd=h)
        (h / "lock.json").write_text("{}\n")
        commit("the lock", "lock.json", cwd=h)
        git("checkout", "-q", "main", cwd=h)
        (h / "b").write_text("b\n")
        commit("other work", "b", cwd=h)
        git("merge", "-q", "--no-ff", "--no-edit", "lock", cwd=h)
        out["G_honest_merge_flow"] = counts("lock.json", cwd=h)

        # H: reruns made after the reveal, the first reveal hidden by a merge (the seventh review's Y3)
        shutil.rmtree(base / "repo")
        shutil.rmtree(base / "github.com")
        ACTIVITY.clear()
        cc = setup(base)
        write(READ.LOCK, lock_obj(salt))
        commit("the lock", "e029/lock.json")
        push_main(NOW - 6 * 3600)
        READ.battery()
        bc = commit("the battery seed", "e029/battery.json")
        push_main(NOW - 4 * 3600)
        for f in S.REVEALED_FILES:
            write(READ.REVEALED / f, {"name": {"code": code(), "loaded": {}}} if f == "runs.json" else {"f": f})
        r0 = commit("the reveal, before any rerun", "blind")
        push_main(NOW - 3 * 3600)
        git("checkout", "-q", "-b", "late-reruns", bc)
        for aid in AIDS:
            write(READ.RERUNS / f"{aid}.json", {"id": aid, "copied_from_the_revealed_readings": True})
            write(READ.HERE / "runs" / f"rerun-{aid}" / "result.json", {"code": code(), "loaded": {}})
        commit("reruns, after the reveal", "e029")
        for f in S.REVEALED_FILES:
            write(READ.REVEALED / f, {"name": {"code": code(), "loaded": {}}} if f == "runs.json" else {"f": f})
        r1 = commit("the reveal again", "blind")
        git("merge", "-q", "--no-ff", "--no-edit", "main")
        push_main(NOW - 2 * 3600)
        for aid in AIDS:
            write(READ.RECORDS / f"{aid}.json", {"organism": aid})
            write(READ.HERE / "runs" / f"score-{aid}" / "result.json", {"code": code(), "loaded": {}})
        commit("scores", "e029")
        rc = READ.record_checks(scored=True)
        out["H_reruns_after_the_first_reveal"] = {
            "first_reveal_is_an_ancestor_of_head": READ.is_ancestor(r0, "HEAD"),
            "reveal_the_checks_see_is_the_second": READ.committed(READ.REVEALED / "key.json") == r1,
            "reruns_written_after_the_first_reveal_was_pushed": True,  # by construction of this case
            "record_checks_all": all(rc.values()),
            "record_checks_failed": [k for k, v in rc.items() if not v],
            "commits_of_key_json": counts("blind/s3/revealed/key.json"),
        }
    finally:
        shutil.rmtree(base, ignore_errors=True)
    (HERE / "p1_merge_order.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps({k: (v if not isinstance(v, dict) else {kk: vv for kk, vv in v.items() if kk != "rows"}) for k, v in out.items()}, indent=1))


def registration_case(root):
    """V1 registered by its child R; a side branch from V1 changes harness/s3.py (Y), sets V1 = Y and
    registers (R'); main is merged into it with R' first, and the merge is a fast-forward of main."""
    root.mkdir(parents=True)
    g = lambda *a: git(*a, cwd=root)  # noqa: E731
    for rel in (freeze.ME, freeze.PREREG, "harness/s3.py"):
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(SRC / rel, root / rel)
    g("init", "-q", "-b", "main")
    v1 = commit("the freeze", ".", cwd=root)

    def register(v):
        p = root / freeze.ME
        p.write_text("\n".join(f'V1 = "{v}"' if freeze.UNSET.match(ln) or ln.startswith("V1 = ") else ln for ln in p.read_text().split("\n")))
        q = root / freeze.PREREG
        q.write_text(q.read_text().replace('status = "draft"', 'status = "registered"', 1))
        return commit(f"register {v[:8]}", ".", cwd=root)

    reg = register(v1)
    (root / "later.txt").write_text("the commitment and the rest\n")
    commit("later work on main", ".", cwd=root)
    before = {"registration(V1)": freeze.registration(root, v1)}
    g("checkout", "-q", "-b", "side", v1)
    with open(root / "harness" / "s3.py", "a") as f:
        f.write("\n# a change to the frozen code\n")
    y = commit("changed code, V1 still unset", ".", cwd=root)
    reg2 = register(y)
    r = subprocess.run(["git", *ID, "merge", "-q", "--no-edit", "main"], cwd=root, capture_output=True, text=True)
    if r.returncode:
        g("checkout", "--ours", "--", freeze.ME)
        g("add", freeze.ME)
        g("commit", "-q", "--no-edit")
    m = g("rev-parse", "HEAD")
    return {
        "before_the_merge": before,
        "merge_is_a_fast_forward_of_main": subprocess.run(["git", "merge-base", "--is-ancestor", "main", m], cwd=root).returncode == 0,
        "V1_line_at_the_merge": next(ln for ln in (root / freeze.ME).read_text().split("\n") if ln.startswith("V1 = "))[:20] + "...",
        "registration(Y)_problems": freeze.registration(root, y),
        "registering_commit(Y)_is_the_second": freeze.registering_commit(root, y) == reg2,
        "harness/s3.py_differs_from_the_first_V1": (root / "harness" / "s3.py").read_bytes() != freeze.blob(root, v1, "harness/s3.py"),
        "commits_setting_V1": {
            "git_log_-G": len(g("log", "--format=%H", "-G", '^V1 = "', "HEAD", "--", freeze.ME).split()),
            "with_--full-history": len(g("log", "--full-history", "--format=%H", "-G", '^V1 = "', "HEAD", "--", freeze.ME).split()),
            "after_V1_with_--full-history_--no-merges": len(g("log", "--full-history", "--no-merges", "--format=%H", f"{v1}..HEAD", "--", freeze.ME).split()),
        },
        "first_registration_still_in_history": subprocess.run(["git", "merge-base", "--is-ancestor", reg, m], cwd=root).returncode == 0,
    }


if __name__ == "__main__":
    main()
