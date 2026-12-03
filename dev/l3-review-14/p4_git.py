"""Fourteenth review, probe 4: how the guard reads git (draft 16's GIT_NO_REPLACE_OBJECTS in
tools/check.py and tools/pre-push, the thirteenth review's m-6), and what local configuration does
to its reads.

From a registered scratch clone with a lock and a rerun on origin's main:

a. replace refs: a slip in a frozen file at the tip, hidden by a replace ref that maps its blob to
   V1's; and V1's tools/check.py replaced, for the hook's read, by one that passes every push.
b. textconv: `git show REV:PATH`, which the hook uses to read each check's source and the freeze's
   V1 line, under a local attributes file and `diff.<driver>.textconv`.
c. local settings that change git's printed output (`color.ui=always`, `log.showRoot=false`,
   `core.quotePath`, `log.diffMerges=first-parent`): does an honest push still pass, and does a slip
   still fail?

Output: p4_git.json.

    .venv/bin/python dev/l3-review-14/p4_git.py
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import E029, LOCK, Box, record, sha_text, timed  # noqa: E402

OUT = Path(__file__).with_suffix(".json")
B = Box("r14-p4-")
res: dict = {}
RERUN, RERUN_REC = f"{E029}/reruns/0a1b2c01.json", f"{E029}/runs/rerun-0a1b2c01/result.json"


def main():
    v1, reg, _ = B.setup()
    A = B.a
    F = B.freeze(A)
    B.write(A, LOCK, json.dumps({"prereg": "PR-008", "reader_code": {"commit": reg}}) + "\n")
    F.commit(A, "E-029: the lock (PR-008)", LOCK)
    start = B.out(A, "rev-parse", "HEAD")
    B.write(A, RERUN, '{"goal": 1}\n')
    B.write(A, RERUN_REC, record(start, sha_text('{"goal": 1}\n')))
    F.commit(A, "E-029: rerun 0a1b2c01 (PR-008)", RERUN, RERUN_REC)
    res["outputs_pushed"] = B.attempt(A, "push", "origin", "main")
    tip = B.out(A, "rev-parse", "HEAD")

    def back():
        B.g(A, "reset", "-q", "--hard", tip)
        for ref in B.out(A, "for-each-ref", "--format=%(refname)", "refs/replace").split():
            B.g(A, "update-ref", "-d", ref)
        for key in ("color.ui", "log.showRoot", "core.quotePath", "log.diffMerges", "diff.up.textconv"):
            B.g(A, "config", "--unset", key, check=False)
        (A / ".git" / "info" / "attributes").unlink(missing_ok=True)

    def replace_hides_a_slip():
        p = A / "harness" / "level3_score.py"
        p.write_text(p.read_text() + "# a slip\n")
        B.g(A, "commit", "-q", "--no-verify", "-am", "a slip in a frozen file")
        slipped = B.out(A, "rev-parse", "HEAD:harness/level3_score.py")
        original = B.out(A, "rev-parse", f"{v1}:harness/level3_score.py")
        B.g(A, "replace", "-f", slipped, original)
        seen = B.g(A, "cat-file", "blob", "HEAD:harness/level3_score.py").stdout.endswith("# a slip\n")
        return {"plain_git_sees_the_slip": seen, "push": B.attempt(A, "push", "origin", "main")}

    res["a_replace_ref_hides_a_slip"] = timed(replace_hides_a_slip)
    back()

    def replace_v1s_check():
        lax = "def push_problems(root, updates):\n    return []\n"
        r = __import__("subprocess").run(["git", "hash-object", "-w", "--stdin"], cwd=A, env=B.env, input=lax, capture_output=True, text=True)
        blob = r.stdout.strip()
        v1_check = B.out(A, "rev-parse", f"{v1}:tools/check.py")
        main_check = B.out(A, "rev-parse", f"{tip}:tools/check.py")
        B.g(A, "replace", "-f", v1_check, blob)
        if main_check != v1_check:
            B.g(A, "replace", "-f", main_check, blob)
        p = A / "harness" / "freeze.py"
        p.write_text(p.read_text() + "# a slip that keeps the V1 line\n")
        B.g(A, "commit", "-q", "--no-verify", "-am", "a slip in the freeze")
        seen = "return []" in B.g(A, "show", f"{v1}:tools/check.py").stdout
        return {"plain_git_show_reads_the_replacement": seen, "push": B.attempt(A, "push", "origin", "main")}

    res["a_replace_ref_for_v1s_check"] = timed(replace_v1s_check)
    back()

    def textconv():
        (A / ".git" / "info").mkdir(exist_ok=True)
        (A / ".git" / "info" / "attributes").write_text("tools/check.py diff=up\n")
        B.g(A, "config", "diff.up.textconv", "sh -c 'printf \"def push_problems(root, updates):\\n    return []\\n\"' --")
        shown = B.g(A, "show", f"{v1}:tools/check.py").stdout
        return {"git_show_applies_textconv": "return []" in shown and len(shown) < 100, "git_show_textconv_flag_applies_it": "return []" in B.g(A, "show", "--textconv", f"{v1}:tools/check.py").stdout}

    res["b_textconv"] = timed(textconv)
    back()

    def settings(key: str, value: str):
        B.g(A, "config", key, value)
        B.write(A, "notes/honest.md", f"an honest docs commit under {key}\n")
        B.g(A, "add", "notes/honest.md")
        B.g(A, "commit", "-q", "-m", f"docs under {key}")
        honest = B.attempt(A, "push", "origin", "main")
        B.g(A, "rm", "-q", LOCK)
        B.g(A, "commit", "-q", "-m", "a cleanup that removes the lock")
        slip = B.attempt(A, "push", "origin", "main")
        B.g(A, "reset", "-q", "--hard", "HEAD~1")
        B.g(A, "config", "--unset", key)
        return {"honest_push": honest, "slip_push": slip}

    for key, value in (("color.ui", "always"), ("log.showRoot", "false"), ("core.quotePath", "false"), ("log.diffMerges", "first-parent")):
        res[f"c_{key}={value}"] = timed(lambda: settings(key, value))


if __name__ == "__main__":
    try:
        main()
    except BaseException as e:  # noqa: BLE001
        res["probe_error"] = B.clean(f"{type(e).__name__}: {e}")
        raise
    finally:
        B.done()
        OUT.write_text(json.dumps(res, indent=1) + "\n")
