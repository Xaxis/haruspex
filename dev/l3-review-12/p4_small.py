"""Twelfth review, probe 4: two small checks.

a. One output, one content, made in two clones: does merging the two commits conflict? Each
   commit holds the output (the same bytes) and its run record (different timings, as two runs'
   records always are). PR-008 says such a clone "is merged only if the two are one file".
b. The control in tests/test_harness_freeze.py's `test_steps_sharing_a_clone_fetch_one_at_a_time`
   asserts that twelve plain `git fetch` processes started together collide at least once. How
   often do they, here, over ten trials?

Output: p4_small.json.

    .venv/bin/python dev/l3-review-12/p4_small.py
"""

import json
import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

TMP = Path(tempfile.mkdtemp(prefix="r12-p4-"))
ENV = {**{k: v for k, v in os.environ.items() if not k.startswith("GIT_")}, "GIT_CONFIG_GLOBAL": str(TMP / "gitconfig"), "GIT_CONFIG_NOSYSTEM": "1",
       "GIT_AUTHOR_NAME": "Probe", "GIT_AUTHOR_EMAIL": "probe@example.invalid", "GIT_COMMITTER_NAME": "Probe", "GIT_COMMITTER_EMAIL": "probe@example.invalid"}


def g(cwd, *args, check=True):
    r = subprocess.run(["git", *args], cwd=cwd, env=ENV, capture_output=True, text=True)
    if check and r.returncode:
        raise RuntimeError(f"git {' '.join(args)}: {r.stderr}")
    return r


def main():
    t0, c0 = time.time(), time.process_time()
    res = {}
    try:
        (TMP / "gitconfig").write_text("")
        origin, a, b = TMP / "origin.git", TMP / "a", TMP / "b"
        g(TMP, "init", "-q", "--bare", "-b", "main", str(origin))
        g(TMP, "clone", "-q", str(origin), str(a))
        (a / "notes.md").write_text("notes\n")
        g(a, "add", ".")
        g(a, "commit", "-q", "-m", "base")
        g(a, "push", "-q", "origin", "HEAD:main")
        g(TMP, "clone", "-q", str(origin), str(b))
        for c, started in ((a, "2026-12-02T10:00:00"), (b, "2026-12-02T11:00:00")):
            out = c / "experiments" / "E-029-s3-read" / "reruns" / "0a1b2c3d.json"
            rec = c / "experiments" / "E-029-s3-read" / "runs" / "rerun-0a1b2c3d" / "result.json"
            out.parent.mkdir(parents=True)
            rec.parent.mkdir(parents=True)
            out.write_text('{"basis": [0.1]}\n')
            rec.write_text(json.dumps({"status": "completed", "started": started, "output_sha256": "same"}, indent=2) + "\n")
            g(c, "add", ".")
            g(c, "commit", "-q", "-m", "E-029: rerun 0a1b2c3d (PR-008)")
        g(b, "push", "-q", "origin", "HEAD:main")
        r = g(a, "pull", "--no-rebase", "--no-edit", "origin", "main", check=False)
        res["a_merge_of_one_content"] = {"merged_cleanly": r.returncode == 0, "conflicted": [ln for ln in (r.stdout + r.stderr).splitlines() if "CONFLICT" in ln]}

        trials = []
        clone = TMP / "c"
        g(TMP, "clone", "-q", str(origin), str(clone))
        g(a, "merge", "--abort", check=False)
        for _ in range(10):
            g(a, "commit", "-q", "--allow-empty", "-m", "main moves")
            g(a, "push", "-q", "-f", "origin", "HEAD:main")
            ps = [subprocess.Popen(["git", "fetch", "-q", "origin"], cwd=clone, env=ENV, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE) for _ in range(12)]
            trials.append(sum(p.wait() != 0 for p in ps))
        res["plain_fetches_failed_of_12_per_trial"] = trials
        res["trials_with_no_collision"] = sum(t == 0 for t in trials)
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    res["cpu"] = {"wall_seconds": round(time.time() - t0, 1), "process_cpu_seconds": round(time.process_time() - c0, 1)}
    (Path(__file__).parent / "p4_small.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
