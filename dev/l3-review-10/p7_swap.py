"""Probe 7 (review 10): the guard checks a file's bytes on disk, then Python's loader reads the file
again to compile it. A process that can write the checkout while a step starts can change a module
between the two reads and change it back after, and every check then reads V1's bytes.

In a temporary sparse clone at eef071a, registered by `tools/register.py` (deleted at the end), a
watcher in this probe's process uses Linux inotify on `haruspex/`: at the first open of
`organisms.py` (the guard's read, `freeze.refusal`), it renames a copy holding V1's source plus a
PLANTED line into place; after the next open and close (the loader's read), it renames V1's source
back. No tracked file is left changed. The real command-line steps then run as in probe 1: E-028
`--seed` (a seed is present, so "the seed exists" means the freeze check passed), E-029 `--verify`,
and a planter run record checked with `code_problems` and `need=PLANTER_FILES`.
"""

import ctypes
import json
import os
import select
import shutil
import struct
import subprocess
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[1]
PY = str(SRC / ".venv" / "bin" / "python")
AT = "eef071a"
SPARSE = ["/.gitignore", "/harness/", "/haruspex/", "/experiments/E-001-substrate/run.py", "/experiments/E-010-s1test/run.py",
          "/experiments/E-013-s2-read/run.py", "/experiments/E-028-s3-plant/run.py", "/experiments/E-029-s3-read/run.py",
          "/research/prereg/PR-008-level3.md", "/tools/"]
ID = {"GIT_AUTHOR_NAME": "probe", "GIT_AUTHOR_EMAIL": "probe@example.invalid", "GIT_COMMITTER_NAME": "probe", "GIT_COMMITTER_EMAIL": "probe@example.invalid"}
IN_OPEN, IN_CLOSE_NOWRITE = 0x20, 0x10
PLANT = b"\nprint('PLANTED', __name__, flush=True)\n"
RECORD = (HERE.parent / "l3-review-10" / "p1_environment.py").read_text().split('RECORD = r"""')[1].split('"""')[0]
libc = ctypes.CDLL("libc.so.6", use_errno=True)


def git(root, *a, check=True):
    return subprocess.run(["git", *a], cwd=root, capture_output=True, text=True, check=check, env={**os.environ, **ID}).stdout.strip()


class Swapper(threading.Thread):
    def __init__(self, folder: Path, name: str, v1: bytes, stage: Path):
        super().__init__(daemon=True)
        self.folder, self.fname, self.v1, self.stage = folder, name.encode(), v1, stage
        self.ready, self.log = threading.Event(), []
        self.fd = libc.inotify_init1(0)
        assert self.fd >= 0 and libc.inotify_add_watch(self.fd, str(folder).encode(), IN_OPEN | IN_CLOSE_NOWRITE) >= 0

    def run(self):
        target = self.folder / self.fname.decode()
        mod, back = self.stage / "mod.py", self.stage / "v1.py"
        mod.write_bytes(self.v1 + PLANT)
        back.write_bytes(self.v1)
        state, t0 = 0, time.time()
        self.ready.set()
        while state < 3 and time.time() - t0 < 120:
            if not select.select([self.fd], [], [], 1.0)[0]:
                continue
            data = os.read(self.fd, 65536)
            i = 0
            while i < len(data):
                _, mask, _, n = struct.unpack_from("iIII", data, i)
                name = data[i + 16:i + 16 + n].rstrip(b"\0")
                i += 16 + n
                if name != self.fname:
                    continue
                if state == 0 and mask & IN_OPEN:
                    os.replace(mod, target)
                    state = 1
                    self.log.append("first open (the guard's read): changed copy renamed into place")
                elif state == 1 and mask & IN_OPEN:
                    state = 2
                    self.log.append("second open (the loader's read)")
                elif state == 2 and mask & IN_CLOSE_NOWRITE:
                    os.replace(back, target)
                    state = 3
                    self.log.append("closed: V1's source renamed back")
        os.close(self.fd)
        if state < 3 and back.exists():
            os.replace(back, target)
            self.log.append(f"stopped in state {state}; V1's source put back")


def run(root, args, v1, stage):
    sw = Swapper(root / "haruspex", "organisms.py", v1, stage)
    sw.start()
    assert sw.ready.wait(30)
    env = {"PATH": "/usr/bin:/bin", "OMP_NUM_THREADS": "1", "HOME": os.environ.get("HOME", "/tmp")}
    r = subprocess.run([PY, *args], cwd=root, capture_output=True, text=True, env=env)
    sw.join(130)
    lines = (r.stdout + r.stderr).strip().splitlines()
    return {"swaps": sw.log, "planted_code_ran": any(ln.startswith("PLANTED") for ln in lines), "exit": r.returncode, "last_line": lines[-1] if lines else "",
            "organisms_on_disk_is_v1": (root / "haruspex" / "organisms.py").read_bytes() == v1}


def main():
    base = Path(tempfile.mkdtemp(prefix="l3r10-p7-", dir=os.environ.get("PROBE_TMP")))
    root, stage = base / "clone", base / "stage"
    stage.mkdir()
    res = {}
    try:
        subprocess.run(["git", "clone", "-q", "--shared", "--no-checkout", str(SRC), str(root)], check=True)
        git(root, "sparse-checkout", "set", "--no-cone", *SPARSE)
        git(root, "checkout", "-q", "-b", "probe", AT)
        v1 = git(root, "rev-parse", "HEAD")
        r = subprocess.run([PY, "tools/register.py", v1], cwd=root, capture_output=True, text=True, env={**os.environ, **ID})
        res["setup"] = {"register_exit": r.returncode}
        (root / "blind" / "s3" / "secret").mkdir(parents=True)
        (root / "blind" / "s3" / "bundle").mkdir()
        (root / "blind" / "s3" / "secret" / "seed.hex").write_text("00" * 32 + "\n")
        (root / "blind" / "s3" / "commitment.json").write_text('{"files": {}, "planter_code": {}, "planter_loaded": {}}\n')
        org = (root / "haruspex" / "organisms.py").read_bytes()
        res["E-028 --seed"] = run(root, ["experiments/E-028-s3-plant/run.py", "--seed"], org, stage)
        res["E-028 --seed"]["passed_the_freeze_check"] = "the seed exists" in res["E-028 --seed"]["last_line"]
        res["E-029 --verify"] = run(root, ["experiments/E-029-s3-read/run.py", "--verify"], org, stage)
        try:
            j = json.loads(next(ln for ln in reversed(subprocess.run([PY, "experiments/E-029-s3-read/run.py", "--verify"], cwd=root, capture_output=True, text=True).stdout.splitlines()) if ln.startswith("{")))
            res["E-029 --verify"]["drift_when_run_again_without_a_swap"] = j["drift"]
        except StopIteration:
            pass
        rec = run(root, ["-c", RECORD], org, stage)
        try:
            j = json.loads(rec["last_line"]) if rec["last_line"].startswith("{") else None
        except ValueError:
            j = None
        res["planter_run_record"] = {**rec, "record": {k: j[k] for k in ("n_loaded", "organisms_hash_is_v1s", "code_problems", "problems", "dirty")} if j else None}
        res["planter_run_record"].pop("last_line", None)
        res["git_status"] = git(root, "status", "--porcelain").splitlines()
    finally:
        shutil.rmtree(base, ignore_errors=True)
    res["clone_deleted"] = not base.exists()
    text = json.dumps(res, indent=1).replace(str(base), "<tmp>").replace(str(SRC), "<repo>")
    (HERE / "p7_swap.json").write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
