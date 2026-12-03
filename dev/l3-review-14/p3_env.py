"""Fourteenth review, probe 3: draft 16's `provenance.numeric_environment` (a count's value, only the
name of any other variable, read before `pin_threads`).

a. In fresh processes, the variables with a NUMERIC prefix that importing each step's modules sets
   (E-028's and E-029's scripts loaded as modules, so without the guard), before any Run starts:
   what `Run` and E-028's bundle would then read as "the environment the step found".
b. A real `provenance.Run`, in a fresh process, under variables that hold a local folder, a list of
   counts, a word and an empty value, with threadpoolctl imported first as a library could: its
   record's `numeric_variables`, and every committed-text rule of tools/check.py on the whole record
   (local path, personal address, em dash).
c. Every other field a run record, the commitment or the lock copies from the process: the steps'
   CONFIG dicts and `packages()`, under the same rules.

Output: p3_env.json.

    .venv/bin/python dev/l3-review-14/p3_env.py
"""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).with_suffix(".json")
HOME = str(Path.home())


def clean(s: str) -> str:
    return s.replace(str(ROOT), "<repo>").replace(HOME, "<home>").replace(tempfile.gettempdir(), "<tmp>")


def child(code: str, env: dict) -> dict:
    r = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env, capture_output=True, text=True)
    if r.returncode:
        return {"error": clean(r.stderr[-800:])}
    return json.loads(r.stdout.strip().splitlines()[-1])


BASE_ENV = {k: v for k, v in os.environ.items() if not k.startswith(("OMP_", "OPENBLAS_", "GOTO", "MKL_", "KMP_", "ONEDNN_", "DNNL_", "ATEN_", "NPY_", "TORCH_"))}
BASE_ENV["OMP_NUM_THREADS"] = "4"  # as the pool sets it

IMPORTS = """
import importlib.util, json, os, sys
before = dict(os.environ)
spec = importlib.util.spec_from_file_location("step", sys.argv[1] if len(sys.argv) > 1 else {path!r})
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
from haruspex.provenance import NUMERIC, numeric_environment
new = sorted(k for k in os.environ if k not in before)
print(json.dumps({{"set_by_imports": new, "numeric_set_by_imports": [k for k in new if k.startswith(NUMERIC)], "numeric_environment_now": numeric_environment()}}))
"""

RUN = """
import json, os, re, sys, pathlib
sys.path.insert(0, {root!r})
import threadpoolctl  # a library imported before the Run, as a step's module could
from haruspex.provenance import Run
d = pathlib.Path({tmp!r})
with Run(d, {{"probe": True}}, threads=4) as run:
    pass
text = (d / "result.json").read_text()
spec = __import__("importlib.util").util.spec_from_file_location("check", {check!r})
C = __import__("importlib.util").util.module_from_spec(spec); spec.loader.exec_module(C)
rec = json.loads(text)
print(json.dumps({{"numeric_variables": rec["environment"]["numeric_variables"], "local_path": bool(C.LOCAL.search(text)), "address": bool(C.EMAIL.search(text)), "em_dash": C.EM_DASH in text, "KMP_DUPLICATE_LIB_OK_in_process_after": os.environ.get("KMP_DUPLICATE_LIB_OK")}}))
"""

CONFIGS = """
import importlib.util, json, sys
out = {{}}
spec = importlib.util.spec_from_file_location("check", {check!r})
C = importlib.util.module_from_spec(spec); spec.loader.exec_module(C)
for name, path in (("E-028", {e028!r}), ("E-029", {e029!r})):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    text = json.dumps(m.CONFIG, default=str)
    out[name] = {{"config_keys": sorted(m.CONFIG), "local_path": bool(C.LOCAL.search(text)), "address": bool(C.EMAIL.search(text)), "em_dash": C.EM_DASH in text}}
from haruspex.provenance import packages, code_version
p = json.dumps(packages())
out["packages"] = {{"n": len(packages()), "local_path": bool(C.LOCAL.search(p)), "address": bool(C.EMAIL.search(p)), "slash_or_at_in_a_version": sorted(k for k, v in packages().items() if "/" in v or "@" in v)}}
cv = json.dumps(code_version())
out["code_version"] = {{"local_path": bool(C.LOCAL.search(cv))}}
print(json.dumps(out))
"""


def main() -> dict:
    res: dict = {}
    for name, path in (("E-028", ROOT / "experiments/E-028-s3-plant/run.py"), ("E-029", ROOT / "experiments/E-029-s3-read/run.py")):
        res[f"a_imports_{name}"] = child(IMPORTS.format(path=str(path)), {**BASE_ENV, "PYTHONPATH": str(ROOT)})
    with tempfile.TemporaryDirectory() as tmp:
        env = {**BASE_ENV, "TORCH_HOME": HOME + "/.cache/torch", "OMP_PLACES": "0,1,2,3", "OMP_PROC_BIND": "close", "KMP_AFFINITY": "granularity=fine,compact,1,0", "MKL_NUM_THREADS": "4", "OPENBLAS_VERBOSE": "2", "NPY_PROBE": "", "TORCH_PROBE_ADDRESS": "someone" + "@example.com"}
        res["b_run_record"] = child(RUN.format(root=str(ROOT), tmp=tmp, check=str(ROOT / "tools/check.py")), env)
        res["b_variables_set"] = sorted(k for k in env if k not in BASE_ENV or k == "OMP_NUM_THREADS")
    res["c_configs_and_packages"] = child(CONFIGS.format(check=str(ROOT / "tools/check.py"), e028=str(ROOT / "experiments/E-028-s3-plant/run.py"), e029=str(ROOT / "experiments/E-029-s3-read/run.py")), {**BASE_ENV, "PYTHONPATH": str(ROOT)})
    return res


if __name__ == "__main__":
    OUT.write_text(json.dumps(main(), indent=1) + "\n")
