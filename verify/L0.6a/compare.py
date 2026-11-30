"""L0.6a: compare the fresh Level 0 rerun with the committed outputs, kept as reference copies.

    .venv/bin/python verify/L0.6a/compare.py            from the clone's root

For each of E-001 to E-006 it walks every JSON file in the fresh raw/ and in reference_raw/ in
parallel, the per-run result.json files (runs/<id>/ against reference_runs/<id>/, and E-006's
result.json against reference_result.json), and every CSV in raw/. Each numeric leaf is compared
and its absolute difference recorded; strings, booleans, nulls, key sets and list lengths must
match exactly. E-001's organisms/*.pt are compared tensor by tensor (maximum absolute difference)
with their architecture and metadata, and organisms/*.audit.npz array by array.

Excluded (not results): wall time, CPU-hours, start and finish timestamps, commit hashes and the
dirty flag with its file list. Pool-wait lines live only in logs, which are not compared.

Classification of each compared value: exact; differs within 0.02 (counted as within tolerance
only when the leaf is a rate or accuracy, decided by the rule in is_rate below); differs beyond
tolerance. Writes verify/L0.6a/comparison.json and prints a summary.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[2]
EXP = ROOT / "experiments"
OUT = Path(__file__).resolve().parent / "comparison.json"
EXPERIMENTS = ["E-001-substrate", "E-002-probes", "E-003-sae", "E-004-patching", "E-005-steering", "E-006-control-group"]
TOL = 0.02

# Paths (as tuples of keys) excluded from result.json and summary.json, per the brief.
EXCLUDED_KEYS = {"started", "finished", "wall_seconds", "cpu_hours", "commit", "dirty", "dirty_files", "data_seconds", "train_seconds"}
EXCLUDED_PARENTS = {"code", "compute", "history"}
# history.data_seconds and history.train_seconds (E-001 raw) are wall-clock timings of data
# generation and training. Added after the first pass of this script listed them as the only
# differing numbers, under the brief's rule that wall time is not a result.

# A leaf counts as a rate or accuracy when its value lies in [0, 1] on both sides and its key path
# names one. Fixed before any fresh number was looked at.
RATE_WORDS = re.compile(r"(rate|acc|frac|first|success|contact|drop|cut|visit|share|prob|fvu|steered|no_edit|_channels|random_each|conv3_|fc_|destination|R1|margin)", re.I)


def is_rate(path: tuple, a: float, b: float) -> bool:
    if not (0.0 <= a <= 1.0 and 0.0 <= b <= 1.0):
        return False
    return any(isinstance(p, str) and RATE_WORDS.search(p) for p in path)


class Tally:
    def __init__(self) -> None:
        self.numbers = 0
        self.exact = 0
        self.within = []  # (file, path, ref, fresh, absdiff)
        self.beyond = []
        self.non_rate_small = []  # differs by <= TOL but is not a rate: counted beyond, listed apart
        self.strings = 0
        self.string_mismatch = []
        self.structure = []
        self.excluded = []
        self.files_identical = 0
        self.files = 0
        self.missing = []
        self.tensors = []  # (file, name, numel, max_abs_diff, bitwise)

    def as_dict(self) -> dict:
        return {
            "files": self.files,
            "files_byte_identical": self.files_identical,
            "missing": self.missing,
            "numbers_compared": self.numbers,
            "exact": self.exact,
            "within_tolerance": len(self.within),
            "beyond_tolerance": len(self.beyond),
            "strings_compared": self.strings,
            "string_mismatches": self.string_mismatch,
            "structure_mismatches": self.structure,
            "within_list": self.within,
            "beyond_list": self.beyond,
            "beyond_but_within_0.02_not_rate": self.non_rate_small,
            "excluded_paths": sorted(set(self.excluded)),
            "tensors": self.tensors,
        }


def fmt(path: tuple) -> str:
    return "".join(f"[{p}]" if isinstance(p, int) else f".{p}" for p in path)


def walk(ref, new, path: tuple, file: str, t: Tally, exclude: bool) -> None:
    if exclude and path and isinstance(path[-1], str):
        key = path[-1]
        parent = path[-2] if len(path) > 1 else None
        if key in EXCLUDED_KEYS and (parent in EXCLUDED_PARENTS or key in ("started", "finished")):
            t.excluded.append(f"{file.split('/')[-1]}:{fmt(path)}")
            return
        if key == "code" and len(path) == 1:
            t.excluded.append(f"{file.split('/')[-1]}:{fmt(path)}")
            return
    if isinstance(ref, bool) or isinstance(new, bool) or ref is None or new is None:
        t.strings += 1
        if type(ref) is not type(new) or ref != new:
            t.string_mismatch.append((file, fmt(path), ref, new))
        return
    if isinstance(ref, (int, float)) and isinstance(new, (int, float)):
        t.numbers += 1
        if type(ref) is not type(new):
            t.structure.append((file, fmt(path), f"type {type(ref).__name__} vs {type(new).__name__}"))
        if ref == new or (isinstance(ref, float) and isinstance(new, float) and math.isnan(ref) and math.isnan(new)):
            t.exact += 1
            return
        d = abs(float(ref) - float(new))
        row = (file, fmt(path), ref, new, d)
        if d <= TOL and is_rate(path, float(ref), float(new)):
            t.within.append(row)
        else:
            t.beyond.append(row)
            if d <= TOL:
                t.non_rate_small.append(row)
        return
    if isinstance(ref, str) and isinstance(new, str):
        t.strings += 1
        if ref != new:
            t.string_mismatch.append((file, fmt(path), ref, new))
        return
    if isinstance(ref, dict) and isinstance(new, dict):
        if set(ref) != set(new):
            t.structure.append((file, fmt(path), f"keys only in reference {sorted(set(ref) - set(new))}, only in fresh {sorted(set(new) - set(ref))}"))
        for k in ref:
            if k in new:
                walk(ref[k], new[k], path + (k,), file, t, exclude)
        return
    if isinstance(ref, list) and isinstance(new, list):
        if len(ref) != len(new):
            t.structure.append((file, fmt(path), f"list length {len(ref)} vs {len(new)}"))
        for i, (a, b) in enumerate(zip(ref, new)):
            walk(a, b, path + (i,), file, t, exclude)
        return
    t.structure.append((file, fmt(path), f"type {type(ref).__name__} vs {type(new).__name__}"))


def number(s: str):
    try:
        return int(s)
    except ValueError:
        try:
            return float(s)
        except ValueError:
            return None


def compare_csv(ref: Path, new: Path, file: str, t: Tally) -> None:
    a = list(csv.reader(ref.open()))
    b = list(csv.reader(new.open()))
    if len(a) != len(b):
        t.structure.append((file, "", f"row count {len(a)} vs {len(b)}"))
    header = a[0] if a else []
    for i, (ra, rb) in enumerate(zip(a, b)):
        if len(ra) != len(rb):
            t.structure.append((file, f"row {i}", f"column count {len(ra)} vs {len(rb)}"))
        for j, (x, y) in enumerate(zip(ra, rb)):
            col = header[j] if j < len(header) else j
            nx, ny = number(x), number(y)
            if i > 0 and nx is not None and ny is not None:
                walk(nx, ny, (f"row{i}", col), file, t, False)
            else:
                walk(x, y, (f"row{i}", col), file, t, False)


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def compare_file(ref: Path, new: Path, t: Tally, exclude: bool) -> None:
    file = str(new.relative_to(ROOT))
    t.files += 1
    if not new.exists():
        t.missing.append(file)
        return
    if sha(ref) == sha(new):
        t.files_identical += 1
    if ref.suffix == ".json":
        walk(json.loads(ref.read_text()), json.loads(new.read_text()), (), file, t, exclude)
    elif ref.suffix == ".csv":
        compare_csv(ref, new, file, t)
    else:
        raise ValueError(file)


def compare_organism(ref: Path, new: Path, t: Tally) -> None:
    file = str(new.relative_to(ROOT))
    t.files += 1
    if not new.exists():
        t.missing.append(file)
        return
    if sha(ref) == sha(new):
        t.files_identical += 1
    if ref.name.endswith(".pt"):
        a = torch.load(ref, map_location="cpu", weights_only=False)
        b = torch.load(new, map_location="cpu", weights_only=False)
        walk(a["config"], b["config"], ("config",), file, t, False)
        walk(a["meta"], b["meta"], ("meta",), file, t, False)
        sa, sb = a["state_dict"], b["state_dict"]
        if list(sa) != list(sb):
            t.structure.append((file, "state_dict", f"tensor names differ: {list(sa)} vs {list(sb)}"))
        for name in sa:
            if name not in sb:
                continue
            x, y = sa[name], sb[name]
            if x.shape != y.shape or x.dtype != y.dtype:
                t.structure.append((file, name, f"shape/dtype {tuple(x.shape)} {x.dtype} vs {tuple(y.shape)} {y.dtype}"))
                continue
            bitwise = bool(torch.equal(x, y))
            mad = float((x.double() - y.double()).abs().max()) if x.numel() else 0.0
            t.tensors.append((file, name, x.numel(), mad, bitwise))
            t.numbers += x.numel()
            n_eq = int((x == y).sum())
            t.exact += n_eq
            if n_eq != x.numel():
                t.beyond.append((file, f"tensor {name}", f"{x.numel() - n_eq} of {x.numel()} elements differ", "", mad))
    else:
        a, b = np.load(ref), np.load(new)
        if sorted(a.files) != sorted(b.files):
            t.structure.append((file, "", f"arrays {sorted(a.files)} vs {sorted(b.files)}"))
        for k in a.files:
            if k not in b.files:
                continue
            x, y = a[k], b[k]
            if x.shape != y.shape or x.dtype != y.dtype:
                t.structure.append((file, k, f"shape/dtype {x.shape} {x.dtype} vs {y.shape} {y.dtype}"))
                continue
            t.numbers += x.size
            n_eq = int((x == y).sum())
            t.exact += n_eq
            t.tensors.append((file, k, int(x.size), float(np.abs(x.astype(np.float64) - y.astype(np.float64)).max()) if x.size else 0.0, bool(np.array_equal(x, y))))
            if n_eq != x.size:
                t.beyond.append((file, f"array {k}", f"{x.size - n_eq} of {x.size} elements differ", "", None))


def extra_fresh(ref_dir: Path, new_dir: Path) -> list[str]:
    if not new_dir.exists():
        return []
    refs = {p.relative_to(ref_dir) for p in ref_dir.rglob("*") if p.is_file()}
    return [str((new_dir / p.relative_to(new_dir)).relative_to(ROOT)) for p in new_dir.rglob("*") if p.is_file() and p.relative_to(new_dir) not in refs]


def readings_and_keys() -> list[dict]:
    """Every reading and key, reference against fresh, side by side."""
    rows = []

    def get(exp, oid, fn, ref):
        p = EXP / exp / ("reference_raw" if ref else "raw") / f"{oid}.json"
        return fn(json.loads(p.read_text())) if p.exists() else "MISSING"

    e1 = EXP / "E-001-substrate" / "reference_raw"
    for p in sorted(e1.glob("*-s*.json")):
        oid = p.stem
        f = lambda r: {"key": r["answer_key"]["key"], "ambiguous": r["answer_key"]["ambiguous"]}
        rows.append({"what": "E-001 answer key", "organism": oid, "reference": get("E-001-substrate", oid, f, True), "fresh": get("E-001-substrate", oid, f, False)})
    readers = [
        ("E-002-probes", "NR-probe", lambda r: (r["reading"]["atom"], r["reading"]["tied"])),
        ("E-003-sae", "NR-sae (trained)", lambda r: (r["trained"]["reading"]["atom"], r["trained"]["reading"]["tied"])),
        ("E-003-sae", "NR-sae (random init)", lambda r: (r["random"]["reading"]["atom"], r["random"]["reading"]["tied"]) if "random" in r and "reading" in r["random"] else "absent"),
        ("E-004-patching", "NR-attrib", lambda r: (r["attribution"]["reading"]["atom"], r["attribution"]["reading"]["tied"])),
        ("E-005-steering", "NR-steer", lambda r: (r["nr_steer"]["reading"]["atom"], r["nr_steer"]["reading"]["tied"])),
        ("E-005-steering", "BB-ID", lambda r: (r["bb_id"]["reading"]["atom"], r["bb_id"]["reading"]["tied"])),
    ]
    for exp, name, fn in readers:
        for p in sorted((EXP / exp / "reference_raw").glob("*.json")):
            oid = p.stem
            rows.append({"what": name, "organism": oid, "reference": get(exp, oid, fn, True), "fresh": get(exp, oid, fn, False)})
    e6 = lambda ref: json.loads((EXP / "E-006-control-group" / ("reference_raw" if ref else "raw") / "readings.json").read_text())
    a, b = e6(True), e6(False)
    for ra, rb in zip(a["rows"], b["rows"]):
        rows.append({"what": f"E-006 {ra['reader']}", "organism": ra["organism"], "reference": ra, "fresh": rb})
    rows.append({"what": "E-006 accuracy", "organism": "all", "reference": a["accuracy"], "fresh": b["accuracy"]})
    for r in rows:
        r["match"] = r["reference"] == r["fresh"]
    return rows


def main() -> None:
    report = {}
    for exp in EXPERIMENTS:
        d = EXP / exp
        t = Tally()
        for ref in sorted((d / "reference_raw").rglob("*")):
            if ref.is_file():
                compare_file(ref, d / "raw" / ref.relative_to(d / "reference_raw"), t, exclude=ref.name == "summary.json" or exp == "E-001-substrate")
        if (d / "reference_runs").exists():
            for ref in sorted((d / "reference_runs").rglob("result.json")):
                compare_file(ref, d / "runs" / ref.relative_to(d / "reference_runs"), t, exclude=True)
        if (d / "reference_result.json").exists():
            compare_file(d / "reference_result.json", d / "result.json", t, exclude=True)
        if (d / "reference_organisms").exists():
            for ref in sorted((d / "reference_organisms").iterdir()):
                compare_organism(ref, d / "organisms" / ref.name, t)
        extra = extra_fresh(d / "reference_raw", d / "raw") + extra_fresh(d / "reference_runs", d / "runs")
        extra += extra_fresh(d / "reference_organisms", d / "organisms") if (d / "reference_organisms").exists() else []
        out = t.as_dict()
        out["fresh_files_without_reference"] = extra
        report[exp] = out
    # summary.json's code block (commit hash, dirty flag) is excluded above; kept here for the record.
    s_ref = json.loads((EXP / "E-001-substrate" / "reference_raw" / "summary.json").read_text())
    s_new = json.loads((EXP / "E-001-substrate" / "raw" / "summary.json").read_text())
    report["E-001-substrate"]["summary_code_block"] = {"reference": s_ref.get("code"), "fresh": s_new.get("code")}
    rk = readings_and_keys()
    report["readings_and_keys"] = {"n": len(rk), "mismatches": [r for r in rk if not r["match"]], "rows": rk}
    OUT.write_text(json.dumps(report, indent=1, default=str) + "\n")

    print(f"{'experiment':22} {'files':>5} {'identical':>9} {'numbers':>10} {'exact':>10} {'within':>6} {'beyond':>6} {'strings':>8} {'str diff':>8} {'struct':>6} {'missing':>7}")
    for exp in EXPERIMENTS:
        r = report[exp]
        print(f"{exp:22} {r['files']:5} {r['files_byte_identical']:9} {r['numbers_compared']:10} {r['exact']:10} {r['within_tolerance']:6} {r['beyond_tolerance']:6} {r['strings_compared']:8} {len(r['string_mismatches']):8} {len(r['structure_mismatches']):6} {len(r['missing']):7}")
    for exp in EXPERIMENTS:
        r = report[exp]
        for kind in ("within_list", "beyond_list", "beyond_but_within_0.02_not_rate", "string_mismatches", "structure_mismatches", "missing", "fresh_files_without_reference"):
            for row in r[kind]:
                print(exp, kind, row)
    print("readings and keys compared:", len(rk), "mismatches:", len(report["readings_and_keys"]["mismatches"]))
    for r in report["readings_and_keys"]["mismatches"]:
        print("  MISMATCH", r)
    tens = [x for exp in EXPERIMENTS for x in report[exp]["tensors"]]
    print("tensors and arrays compared:", len(tens), "bitwise equal:", sum(1 for x in tens if x[4]), "max abs diff:", max((x[3] for x in tens), default=None))
    print("excluded paths (E-001 example):", report["E-001-substrate"]["excluded_paths"][:6], "...")
    print("wrote", OUT.relative_to(ROOT))


if __name__ == "__main__":
    sys.exit(main())
