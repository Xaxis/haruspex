"""Eleventh review, probe 4: `tools/register.py` and `freeze.identity` meeting an ordinary checkout.

(a) Identity. The registering commit is made "under git's identity", and from then on every step
    must commit as that commit's author (`freeze.identity`, the tenth review's m-7). On this machine
    git's default identity differs from the identity every commit on main is made with (commits are
    made with the identity set on the command line). The probe registers in a clone whose global
    configuration holds another identity, as running the documented command plainly would, and
    asks: does anything refuse? what must the steps then commit as?
(b) Another git holding the index (`index.lock`), which `freeze.commit` waits for and register.py
    does not: is the checkout left as it was?
(c) A merge in progress at V1.

Each case runs in its own `git clone --shared` of this branch under a temporary folder, with test
identities only; the clones are deleted. Output: p4_register.json (booleans and messages, no names).

    .venv/bin/python dev/l3-review-11/p4_register.py
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TMP = Path(tempfile.mkdtemp(prefix="r11-p4-"))


def clean(s: str) -> str:
    return s.replace(str(TMP), "<tmp>").replace(str(ROOT), "<repo>").replace(str(Path.home()), "<home>")


def env_with(identity: dict | None, cfg: Path) -> dict:
    e = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    e.update({"GIT_CONFIG_GLOBAL": str(cfg), "GIT_CONFIG_NOSYSTEM": "1", "PYTHONPYCACHEPREFIX": str(TMP / "pyc")})
    if identity:
        e.update(identity)
    return e


def g(cwd, env, *args, check=True):
    r = subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True, text=True)
    if check and r.returncode:
        raise RuntimeError(clean(r.stderr))
    return r.stdout.strip()


def clone(name: str, env: dict) -> tuple[Path, str]:
    c = TMP / name
    g(TMP, env, "clone", "-q", "--shared", "--single-branch", "--branch", "l3-draft13", str(ROOT), str(c))
    g(c, env, "branch", "-q", "-m", "main")
    return c, g(c, env, "rev-parse", "HEAD")


def register(c: Path, v1: str, env: dict) -> dict:
    r = subprocess.run([sys.executable, "tools/register.py", v1], cwd=c, env=env, capture_output=True, text=True)
    return {"exit": r.returncode, "message": clean((r.stdout + r.stderr).strip())[-600:]}


def state(c: Path, v1: str, env: dict) -> dict:
    me = (c / "harness" / "freeze.py").read_text()
    pr = (c / "research" / "prereg" / "PR-008-level3.md").read_text()
    return {"head_is_v1": g(c, env, "rev-parse", "HEAD") == v1, "freeze_v1_line_set": f'V1 = "{v1}"' in me, "prereg_registered": 'status = "registered"' in pr,
            "staged": g(c, env, "diff", "--cached", "--name-only").split(), "changed": g(c, env, "diff", "--name-only").split()}


def main():
    t0 = time.time()
    res = {}
    try:
        # (a) identity
        cfg = TMP / "default.gitconfig"
        cfg.write_text("[user]\n\tname = Default Person\n\temail = default@example.invalid\n")
        plain = env_with(None, cfg)
        c, v1 = clone("a", plain)
        v1_author = g(c, plain, "log", "-n1", "--format=%an <%ae>", v1)
        out = register(c, v1, plain)
        reg = g(c, plain, "rev-parse", "HEAD")
        reg_author = g(c, plain, "log", "-n1", "--format=%an <%ae>", reg)
        name, email = v1_author.rsplit(" <", 1)
        as_v1 = env_with({"GIT_AUTHOR_NAME": name, "GIT_AUTHOR_EMAIL": email[:-1], "GIT_COMMITTER_NAME": name, "GIT_COMMITTER_EMAIL": email[:-1]}, cfg)
        step = subprocess.run([sys.executable, "-c", "import sys; from pathlib import Path; sys.path.insert(0, '.'); from harness import freeze; freeze.identity(Path('.')); print('identity accepted')"], cwd=c, env=as_v1, capture_output=True, text=True)
        step_plain = subprocess.run([sys.executable, "-c", "import sys; from pathlib import Path; sys.path.insert(0, '.'); from harness import freeze; freeze.identity(Path('.')); print('identity accepted')"], cwd=c, env=plain, capture_output=True, text=True)
        res["a_identity"] = {
            "register": out,
            "registering_commit_author_is_gits_default_identity": reg_author == "Default Person <default@example.invalid>",
            "registering_commit_author_is_v1s_author": reg_author == v1_author,
            "a_step_committing_as_v1s_author": clean((step.stdout + step.stderr).strip().splitlines()[-1]),
            "a_step_committing_as_gits_default_identity": clean((step_plain.stdout + step_plain.stderr).strip().splitlines()[-1]),
        }
        # (b) another git holds the index while the registering commit is made
        idt = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid"}
        e = env_with(idt, TMP / "empty.gitconfig")
        (TMP / "empty.gitconfig").write_text("")
        c, v1 = clone("b", e)
        lock = c / ".git" / "index.lock"
        lock.write_text("")
        first = register(c, v1, e)
        after = state(c, v1, e)
        lock.unlink()
        second = register(c, v1, e)
        res["b_index_lock"] = {"register_while_the_index_is_locked": first, "checkout_after": after, "register_again_once_the_lock_is_gone": second, "checkout_after_the_second_try": state(c, v1, e)}
        # (c) a merge in progress at V1
        c, v1 = clone("c", e)
        g(c, e, "checkout", "-q", "-b", "other", f"{v1}^")
        (c / "dev" / "other-note.md").write_text("a note\n")
        g(c, e, "add", "dev/other-note.md")
        g(c, e, "commit", "-q", "--no-verify", "-m", "other")
        g(c, e, "checkout", "-q", "main")
        g(c, e, "merge", "--no-commit", "--no-ff", "other")
        out = register(c, v1, e)
        res["c_merge_in_progress"] = {"register": out, "checkout_after": state(c, v1, e), "merge_still_in_progress": (c / ".git" / "MERGE_HEAD").exists()}
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    res["wall_seconds"] = round(time.time() - t0, 1)
    (Path(__file__).parent / "p4_register.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
