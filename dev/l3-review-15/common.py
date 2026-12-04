"""Fifteenth review: what the probes share, adapted from the fourteenth review's `common.py`. A
registered scratch clone of the reviewed commit (b193fc7, main with draft 17 merged), made as the
thirteenth and fourteenth reviews made one: `git clone --shared` (objects borrowed, nothing written to
this repository), an empty commit V1 under a test identity, the real hooks from
`tools/install-hooks.sh`, a local bare origin and the real `tools/register.py`. git's global and
system configuration are replaced by an empty file, and every git runs under a test identity.

Local paths in anything written out are replaced by <tmp>, <repo>, <venv> and <home>.
"""

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = "b193fc7"  # main, draft 17 merged
SCRATCH = Path(os.environ.get("R15_SCRATCH", tempfile.gettempdir()))
WHO = {"GIT_AUTHOR_NAME": "Probe", "GIT_AUTHOR_EMAIL": "probe@example.invalid", "GIT_COMMITTER_NAME": "Probe", "GIT_COMMITTER_EMAIL": "probe@example.invalid"}
E029 = "experiments/E-029-s3-read"
LOCK, COMMITMENT, BATTERY = f"{E029}/lock.json", "blind/s3/commitment.json", f"{E029}/battery.json"
VERDICTS, VERDICTS_RUN = f"{E029}/raw/verdicts.json", f"{E029}/runs/verdicts/result.json"
REVEALED = "blind/s3/revealed"
WORDS = ("V1", "problem", "rejected", "error", "Traceback", "main only", "never", "fetch", "history", "more than once", "content", "verdict", "judge", "hook", "removed", "record", "reveal", "not as", "ignored", "hint")


class Box:
    """One scratch area: a bare origin, the registered clone A and helpers."""

    def __init__(self, prefix: str):
        self.tmp = Path(tempfile.mkdtemp(prefix=prefix, dir=SCRATCH))
        self.origin, self.a = self.tmp / "origin.git", self.tmp / "a"
        self.gitconfig = self.tmp / "gitconfig"
        self.env = {**{k: v for k, v in os.environ.items() if not k.startswith("GIT_")}, "GIT_CONFIG_GLOBAL": str(self.gitconfig), "GIT_CONFIG_NOSYSTEM": "1", **WHO, "PYTHONPYCACHEPREFIX": str(self.tmp / "pyc")}
        os.environ.update({k: v for k, v in self.env.items() if k.startswith("GIT_")})
        for k in [k for k in os.environ if k.startswith("GIT_") and k not in self.env]:
            del os.environ[k]
        self._mods = 0

    def clean(self, s: str) -> str:
        return s.replace(str(self.tmp), "<tmp>").replace(str(ROOT), "<repo>").replace(str(Path(sys.executable).parent.parent), "<venv>").replace(str(Path.home()), "<home>")

    def g(self, cwd, *args, check=True, env=None):
        r = subprocess.run(["git", *args], cwd=cwd, env=env or self.env, capture_output=True, text=True)
        if check and r.returncode:
            raise RuntimeError(self.clean(f"git {' '.join(args)}: {r.stderr}{r.stdout}"))
        return r

    def out(self, cwd, *args) -> str:
        return self.g(cwd, *args).stdout.strip()

    def attempt(self, cwd, *args, keep_all=False, env=None) -> dict:
        t = time.time()
        r = self.g(cwd, *args, check=False, env=env)
        text = self.clean(r.stderr + r.stdout)
        lines = text.splitlines() if keep_all else [ln for ln in text.splitlines() if any(w in ln for w in WORDS)]
        short = [a[:12] if re.fullmatch(r"[0-9a-f]{40}", a) else a for a in args]
        return {"command": self.clean("git " + " ".join(short)), "went_through": r.returncode == 0, "said": lines[:8], "seconds": round(time.time() - t, 1)}

    def sh(self, cwd, script: str) -> dict:
        r = subprocess.run(["sh", "-c", script], cwd=cwd, env=self.env, capture_output=True, text=True)
        return {"command": script, "exit": r.returncode, "said": self.clean(r.stdout + r.stderr).splitlines()[:6]}

    def install_hooks(self, cwd) -> dict:
        return self.sh(cwd, "sh tools/install-hooks.sh")

    def load(self, path: Path):
        """A module from a file, under a fresh name (each clone's freeze has its own V1 and ROOT)."""
        self._mods += 1
        spec = importlib.util.spec_from_file_location(f"probe_mod_{self._mods}", path)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        return m

    def freeze(self, clone: Path):
        return self.load(clone / "harness" / "freeze.py")

    def setup(self, push_v1_first: bool = True) -> tuple[str, str, dict]:
        """A registered clone A of BASE with origin at the registering commit."""
        self.gitconfig.write_text("")
        self.g(self.tmp, "init", "-q", "--bare", "-b", "main", str(self.origin))
        self.g(self.tmp, "clone", "-q", "--shared", "--no-checkout", str(ROOT), str(self.a))
        self.g(self.a, "checkout", "-q", "-B", "main", BASE)
        self.g(self.a, "remote", "set-url", "origin", str(self.origin))
        self.g(self.a, "config", "remote.origin.fetch", "+refs/heads/*:refs/remotes/origin/*")
        for ref in self.out(self.a, "for-each-ref", "--format=%(refname)", "refs/remotes", "refs/replace").split():
            self.g(self.a, "update-ref", "-d", ref)
        for b in self.out(self.a, "for-each-ref", "--format=%(refname:short)", "refs/heads").split():
            if b != "main":
                self.g(self.a, "branch", "-q", "-D", b)
        for t in self.out(self.a, "tag").split():
            self.g(self.a, "tag", "-d", t)
        self.install_hooks(self.a)
        self.g(self.a, "commit", "-q", "--allow-empty", "-m", "V1 for the probe, under the probe's identity")
        v1 = self.out(self.a, "rev-parse", "HEAD")
        steps = {}
        if push_v1_first:
            steps["v1_push"] = self.attempt(self.a, "push", "origin", "main", keep_all=True)
        else:
            base_only = self.out(self.a, "rev-parse", "HEAD~1")
            steps["base_push"] = self.attempt(self.a, "push", "origin", f"{base_only}:refs/heads/main", keep_all=True)
        r = subprocess.run([sys.executable, "tools/register.py", v1], cwd=self.a, env=self.env, capture_output=True, text=True)
        steps["register"] = {"exit": r.returncode, "said": self.clean(r.stdout + r.stderr).splitlines()[-3:]}
        assert r.returncode == 0, steps
        reg = self.out(self.a, "rev-parse", "HEAD")
        steps["registering_push"] = self.attempt(self.a, "push", "origin", "main", keep_all=True)
        return v1, reg, steps

    def clone(self, name: str, hooks: bool = True, at: str | None = None) -> Path:
        c = self.tmp / name
        if c.exists():
            shutil.rmtree(c)
        self.g(self.tmp, "clone", "-q", "--shared", str(self.origin), str(c))
        if at:
            self.g(c, "reset", "-q", "--hard", at)
        if hooks:
            self.install_hooks(c)
        return c

    def write(self, root: Path, rel: str, text: str) -> None:
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)

    def done(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


def record(commit: str, out_sha: str, wall: float = 1.0) -> str:
    """A run record as a step writes one: completed, at a commit, naming its output's SHA-256."""
    return json.dumps({"status": "completed", "code": {"commit": commit, "dirty": False, "dirty_files": []}, "output_sha256": out_sha, "compute": {"wall_seconds": wall}}, indent=2) + "\n"


def sha_text(text: str) -> str:
    import hashlib

    return hashlib.sha256(text.encode()).hexdigest()


def timed(fn):
    """Run fn, return its dict with its wall seconds, or the error it raised."""
    t = time.time()
    try:
        r = fn()
    except BaseException as e:  # noqa: BLE001  (SystemExit from the freeze is a result here)
        r = {"raised": f"{type(e).__name__}: {e}"}
    if not isinstance(r, dict):
        r = {"result": r}
    r["seconds"] = round(time.time() - t, 1)
    return r
