"""Probe 3 (review 10): `tools/register.py` meeting the checkout states an owner may bring to it.

Each case works in a temporary sparse clone of this branch at V1 = eef071a (deleted at the end) and
runs the real tool in a fresh interpreter, then reads the clone's state. Cases:
  a. a clean clone at V1;
  b. the repository's own pre-commit hook installed (tools/install-hooks.sh), clean;
  c. that hook, and an em dash in an edit of PR-008's text made beforehand (as the tool allows);
     then the tool run again;
  d. the ladder's Level 3 heading set to v1 beforehand (PR-008:16-18 says the registering commit
     registers PR-008 "with the ladder's Level 3 as v1"), and what `freeze.registration` says of a
     registering commit made by hand that does so;
  e. a shallow clone at V1 (a check that fails only after the commit); then the tool run again;
  f. HEAD detached at V1.
"""

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[1]
PY = str(SRC / ".venv" / "bin" / "python")
AT = "eef071a5c6489aefc43d1336658e007648f278aa"
SPARSE = ["/.gitignore", "/harness/", "/haruspex/", "/tools/", "/research/", "/paper/"]
ID = {"GIT_AUTHOR_NAME": "probe", "GIT_AUTHOR_EMAIL": "probe@example.invalid", "GIT_COMMITTER_NAME": "probe", "GIT_COMMITTER_EMAIL": "probe@example.invalid"}
EM = chr(0x2014)


def git(root, *a, check=True):
    return subprocess.run(["git", *a], cwd=root, capture_output=True, text=True, check=check, env={**os.environ, **ID})


def clone(base: Path, name: str, shallow=False, detached=False) -> Path:
    root = base / name
    if shallow:
        subprocess.run(["git", "clone", "-q", "--depth", "1", "--no-checkout", "--no-local", "-b", "l3-draft12", f"file://{SRC}", str(root)], check=True)
    else:
        subprocess.run(["git", "clone", "-q", "--shared", "--no-checkout", str(SRC), str(root)], check=True)
    git(root, "sparse-checkout", "set", "--no-cone", *SPARSE)
    if detached:
        git(root, "checkout", "-q", "--detach", AT)
    else:
        git(root, "checkout", "-q", "-B", "main", AT)
    return root


def register(root):
    r = subprocess.run([PY, "tools/register.py", AT], cwd=root, capture_output=True, text=True, env={**os.environ, **ID})
    tail = (r.stdout + r.stderr).strip().splitlines()
    return {"exit": r.returncode, "last_line": tail[-1][-300:] if tail else ""}


def state(root):
    return {
        "head_is_v1": git(root, "rev-parse", "HEAD").stdout.strip() == AT,
        "head_subject": git(root, "log", "-n1", "--format=%s").stdout.strip(),
        "status": git(root, "status", "--porcelain", "--untracked-files=no").stdout.splitlines(),
    }


def main():
    base = Path(tempfile.mkdtemp(prefix="l3r10-p3-", dir=os.environ.get("PROBE_TMP")))
    res = {}
    try:
        r = clone(base, "a")
        res["a_clean"] = {"tool": register(r), **state(r), "changed_files": git(r, "show", "--format=", "--name-only", "HEAD").stdout.split()}

        r = clone(base, "b")
        subprocess.run(["sh", "tools/install-hooks.sh"], cwd=r, capture_output=True, check=True)
        res["b_with_the_repositorys_hook"] = {"tool": register(r), **state(r)}

        r = clone(base, "c")
        subprocess.run(["sh", "tools/install-hooks.sh"], cwd=r, capture_output=True, check=True)
        pr = r / "research/prereg/PR-008-level3.md"
        pr.write_text(pr.read_text().replace("Status: **draft**", f"Status: **registered** {EM} frozen", 1))
        first = register(r)
        after_first = state(r)
        res["c_hook_refuses_the_commit"] = {"tool": first, **after_first, "tool_run_again": register(r)}

        r = clone(base, "d")
        lad = r / "research/ladder.md"
        lad.write_text(lad.read_text().replace("(draft 12, not yet in force)", "(v1)", 1))
        res["d_ladder_set_to_v1_first"] = {"tool": register(r), **state(r)}
        sys_code = (
            "import sys, json; sys.path.insert(0, '.'); from harness import freeze; "
            "want = freeze.frozen(freeze.ROOT, %r, freeze.ME); open(freeze.ME, 'wb').write(want); "
            "p = open(freeze.PREREG).read().replace('status = \"draft\"', 'status = \"registered\"', 1); open(freeze.PREREG, 'w').write(p)"
        ) % AT
        subprocess.run([PY, "-c", sys_code], cwd=r, check=True)
        git(r, "commit", "-q", "-am", "register by hand, ladder included")
        chk = subprocess.run([PY, "-c", "import sys, json; sys.path.insert(0, '.'); from harness import freeze; print(json.dumps(freeze.registration(freeze.ROOT, %r)))" % AT], cwd=r, capture_output=True, text=True)
        res["d_ladder_set_to_v1_first"]["registration_of_a_commit_by_hand_that_sets_the_ladder"] = json.loads(chk.stdout) if chk.returncode == 0 else chk.stderr[-300:]

        r = clone(base, "e", shallow=True)
        res["e_shallow_clone"] = {"is_shallow": git(r, "rev-parse", "--is-shallow-repository").stdout.strip(), "tool": register(r), **state(r)}
        res["e_shallow_clone"]["tool_run_again"] = register(r)

        r = clone(base, "f", detached=True)
        res["f_detached_head"] = {"tool": register(r), **state(r), "branch": git(r, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()}
    finally:
        shutil.rmtree(base, ignore_errors=True)
    res["clones_deleted"] = not base.exists()
    text = json.dumps(res, indent=1).replace(str(base), "<tmp>").replace(str(SRC), "<repo>")
    (HERE / "p3_register.json").write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
