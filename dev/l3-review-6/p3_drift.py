"""Probe 3 (review 6): what E-029's freeze check (`drift`) sees after the freeze.

In a temporary sparse clone of this branch at 5f72cda (deleted at the end), with V1 set to 5f72cda as
the registering commit would set it, each scenario changes the working tree, then a fresh Python
loads the clone's E-029 run.py and calls drift(). Nothing is committed; the tracked tree of the
worktree this script lives in is not touched.
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CLONE = HERE / "tmp_clone"
PY = sys.executable
AT = "5f72cda"
SPARSE = [".gitignore", "harness/", "haruspex/", "experiments/E-001-substrate/run.py", "experiments/E-010-s1test/run.py",
          "experiments/E-013-s2-read/run.py", "experiments/E-028-s3-plant/", "experiments/E-029-s3-read/run.py"]
E029 = CLONE / "experiments" / "E-029-s3-read" / "run.py"

PROBE = r"""
import importlib.util, json, sys
sp = importlib.util.spec_from_file_location("e029", "experiments/E-029-s3-read/run.py")
m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
from harness import level3_score as S
import haruspex.reader as R
print(json.dumps({"drift": m.drift(), "check_commitments_replaced": S.check_commitments.__name__ == "<lambda>",
                  "reader_module": R.__file__.split("haruspex")[-1]}))
"""


def git(*a):
    return subprocess.run(["git", *a], cwd=CLONE, capture_output=True, text=True, check=True).stdout.strip()


def reset():
    git("checkout", "-q", "--", ".")
    git("clean", "-fdq", "--", "harness", "haruspex", "experiments")


def set_v1(value_line):
    text = E029.read_text()
    E029.write_text(text.replace("V1 = None  # the commit", value_line + "  # the commit", 1))


def append(rel, text):
    p = CLONE / rel
    p.write_text(p.read_text() + text)


def run():
    out = subprocess.run([PY, "-c", PROBE], cwd=CLONE, capture_output=True, text=True, env={"PATH": "/usr/bin:/bin", "OMP_NUM_THREADS": "1"})
    if out.returncode:
        return {"error": out.stderr.strip().splitlines()[-1]}
    return json.loads(out.stdout.strip().splitlines()[-1])


def main():
    if CLONE.exists():
        shutil.rmtree(CLONE)
    subprocess.run(["git", "clone", "-q", "--shared", "--no-checkout", str(ROOT), str(CLONE)], check=True)
    try:
        git("sparse-checkout", "set", "--no-cone", *SPARSE)
        git("checkout", "-q", AT)
        full = git("rev-parse", AT)
        older = git("rev-parse", "641387b")
        v1 = f'V1 = "{full}"'
        scenarios = {}

        def case(name, *steps):
            reset()
            for s in steps:
                s()
            scenarios[name] = run()

        case("V1 unset (as at 5f72cda)")
        case("V1 set, nothing else", lambda: set_v1(v1))
        case("V1 set; harness/level3_score.py changed", lambda: set_v1(v1), lambda: append("harness/level3_score.py", "\nX = 1\n"))
        case("V1 line also replaces check_commitments", lambda: set_v1(v1 + "; S.check_commitments = lambda *a, **k: {}"))
        case("V1 set; haruspex/reader.py changed", lambda: set_v1(v1), lambda: append("haruspex/reader.py", "\nX = 1\n"))
        case("V1 set; haruspex/reader.py changed and E-013's reader_drift returns []", lambda: set_v1(v1), lambda: append("haruspex/reader.py", "\nX = 1\n"),
             lambda: append("experiments/E-013-s2-read/run.py", "\n\ndef reader_drift():\n    return []\n"))
        case("V1 set; haruspex/provenance.py changed (dump writes every record)", lambda: set_v1(v1), lambda: append("haruspex/provenance.py", "\n_original_dump = dump\n"))
        case("V1 set; a line appended to haruspex/organisms.py redefines stream (check_mapping uses it)", lambda: set_v1(v1),
             lambda: append("haruspex/organisms.py", "\ndef stream(*parts):\n    return np.random.default_rng(0)\n"))
        case("V1 set; untracked package haruspex/reader/ shadows haruspex/reader.py", lambda: set_v1(v1),
             lambda: (CLONE / "haruspex" / "reader").mkdir(),
             lambda: (CLONE / "haruspex" / "reader" / "__init__.py").write_text((CLONE / "haruspex" / "reader.py").read_text().replace("from . import", "from haruspex import").replace("from .", "from haruspex.")))
        case("V1 set; experiments/E-010-s1test/run.py changed (push_event, used by --battery)", lambda: set_v1(v1), lambda: append("experiments/E-010-s1test/run.py", "\nX = 1\n"))
        case("V1 set to the older 641387b", lambda: set_v1(f'V1 = "{older}"'))
        # an untracked module beside E-029's run.py, named as a standard-library module it imports
        case("V1 set; untracked experiments/E-029-s3-read/secrets.py", lambda: set_v1(v1),
             lambda: (CLONE / "experiments" / "E-029-s3-read" / "secrets.py").write_text("print('SHADOW secrets.py RAN')\n"))
        direct = subprocess.run([PY, "experiments/E-029-s3-read/run.py", "--verify"], cwd=CLONE, capture_output=True, text=True, env={"PATH": "/usr/bin:/bin", "OMP_NUM_THREADS": "1"})
        scenarios["V1 set; untracked experiments/E-029-s3-read/secrets.py"]["run_py_direct_printed_marker"] = "SHADOW secrets.py RAN" in direct.stdout
        reset()
    finally:
        shutil.rmtree(CLONE)
    text = json.dumps(scenarios, indent=1)
    print(text)
    (HERE / "p3_drift.json").write_text(text + "\n")


if __name__ == "__main__":
    main()
