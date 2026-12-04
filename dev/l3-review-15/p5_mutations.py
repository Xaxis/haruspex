"""Fifteenth review, probe 5: does each test draft 17 added fail when its fix is undone? D-010 and the
log say so; this checks it in a scratch clone of b193fc7 (git clone --shared), one fix undone at a
time, running only the tests that name the fix.

Output: p5_mutations.json.

    .venv/bin/python dev/l3-review-15/p5_mutations.py
"""

import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import BASE, ROOT, Box  # noqa: E402

OUT = Path(__file__).with_suffix(".json")
B = Box("r15-p5-")
res: dict = {}
T_HOOKS = "tests/test_harness_freeze.py::test_a_step_commits_only_where_the_installed_hooks_are_v1s"
T_RECORD = "tests/test_harness_freeze.py::test_a_removed_output_is_never_held_again_and_one_needs_its_record"
T_FROZEN = "tests/test_tools_check.py::test_the_frozen_files_are_the_steps_lists_and_bind_only_while_registered"
T_BRANCH = "tests/test_tools_check.py::test_hooks_from_a_branch_cannot_be_installed_and_a_commit_on_main_refuses_them"
T_MADE = "tests/test_tools_check.py::test_an_output_whose_record_does_not_name_it_as_made_is_refused"
T_REGISTER = "tests/test_harness_freeze.py::test_the_registering_commit_is_made_and_checked_by_the_tool"
INSTALL_BLOCK = """if [ -n "$v1" ]; then
  for f in pre-commit pre-push; do
    if ! git show "$v1:tools/$f" | cmp -s - "$root/tools/$f"; then
      echo "PR-008 is registered: tools/$f here is not V1's, and every worktree of this clone shares its hooks. Install the hooks from main; try a hook change in a scratch clone of its own" >&2
      exit 1
    fi
  done
fi
"""
RECORD_BLOCK = """        try:
            r = json.loads(mine)
        except ValueError:
            return []
        if not isinstance(r, dict) or r.get("status") != "completed" or r.get("output_sha256") != hashlib.sha256(blob(root, c, path) or b"").hexdigest():
            return []
"""
MUTATIONS = {
    "S-1: hooks_problems without the executable check": ("harness/freeze.py", " or not os.access(f, os.X_OK)", "", [T_HOOKS, T_FROZEN]),
    "S-2 fix 1: frozen_problems without the hook check": ("tools/check.py", '    out += [f"this clone\'s installed {h} hook is not V1\'s or not executable, so V1\'s check would not judge its pushes: run sh tools/install-hooks.sh at main (PR-008)" for h in freeze.hooks_problems(root, v1)]\n', "", [T_FROZEN, T_BRANCH]),
    "S-2 fix 2: install-hooks.sh without its refusal": ("tools/install-hooks.sh", INSTALL_BLOCK, "", [T_BRANCH]),
    "m-1: recorded without reading the record": ("harness/freeze.py", RECORD_BLOCK, "", [T_RECORD, T_MADE]),
    "S-1: register.py without the executable check": ("tools/register.py", " or not os.access(hooks / hook, os.X_OK)", "", [T_REGISTER]),
}


def pytest(clone: Path, tests: list[str]) -> dict:
    # the tests set their own identities, which GIT_AUTHOR_* and GIT_COMMITTER_* in the environment would override
    env = {**{k: v for k, v in B.env.items() if not k.startswith(("GIT_AUTHOR_", "GIT_COMMITTER_"))}, "PYTHONPYCACHEPREFIX": str(B.tmp / "pyc-tests"), "OMP_NUM_THREADS": "4", "TMPDIR": str(B.tmp)}
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *tests], cwd=clone, env=env, capture_output=True, text=True)
    lines = [ln for ln in r.stdout.splitlines() if ln.startswith(("FAILED", "ERROR")) or " passed" in ln or " failed" in ln]
    return {"exit": r.returncode, "summary": [B.clean(ln)[:240] for ln in lines][-6:]}


def main():
    c = B.tmp / "clone"
    B.gitconfig.write_text("")
    B.g(B.tmp, "clone", "-q", "--shared", "--no-checkout", str(ROOT), str(c))
    B.g(c, "checkout", "-q", "--detach", BASE)
    every = sorted({t for *_, ts in MUTATIONS.values() for t in ts})
    res["unchanged"] = pytest(c, every)
    for name, (path, old, new, tests) in MUTATIONS.items():
        p = c / path
        text = p.read_text()
        assert text.count(old) == 1, name
        p.write_text(text.replace(old, new))
        res[name] = {"file": path, **pytest(c, tests)}
        p.write_text(text)
    B.g(c, "diff", "--exit-code")


try:
    main()
finally:
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    B.done()
print(json.dumps({k: v.get("exit") for k, v in res.items()}, indent=1))
