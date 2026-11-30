# L0.6a: independent rerun of Level 0

**Verdict: L0.6a passes.** Level 0 was rerun from a clean checkout of the public repository at commit `6de6fb3d4a62c50bb9cecc21ebb0788dba488506`, with only the commands the repository documents, and every reported number reproduced **exactly**. All 13 organisms were retrained to bitwise identical weights. Their audit sets, answer keys and in-distribution success rates are identical. Every raw output of E-002 to E-006 is byte for byte identical to the committed one. Every cell of every result table checks against the raw data. No value differs within tolerance and none differs beyond it. The only values that differ are wall-clock timings, which are not results.

The ladder's criterion (L0.6a, Level 0 v1): the rerun "reproduces every reported number (exactly for deterministic runs at the same thread count, otherwise within 0.02 on rates)". Every run used the same thread count as its reference record, and every result matched exactly, so the tolerance was never needed.

## What was verified

- Commit: `6de6fb3` ("Record what Level 0 found, ahead of the independent rerun"), cloned fresh from the public repository. The verifier did not read the working copies the original work was done in.
- Code: unchanged. After the run, `git status` shows only the regenerated output files under each experiment's `raw/`, `runs/` and `organisms/` (70 modified; the other 75 tracked outputs came back byte-identical, so git shows no change), the reference copies and `verify/L0.6a/`. No tracked code file is modified and no untracked Python file exists outside `verify/L0.6a/`.
- Reference copies: before the run, each committed output was moved aside (`raw/` to `reference_raw/`, `runs/` to `reference_runs/`, `organisms/` to `reference_organisms/`, `result.json` to `reference_result.json`) and made read-only. All 145 reference files were checked against their committed blobs with `git hash-object` before the run and again after it: 145 of 145 match both times.
- Experiments: E-001 to E-006 (PR-001). E-000 (answer-key calibration) is not part of the Level 0 pipeline and was not rerun.

## Environment

- Created as the repository's CLAUDE.md said at this commit: `uv venv --python 3.13 .venv && uv pip install --python .venv/bin/python -r requirements.txt`.
- Python 3.13.15, torch 2.15.0+cpu, numpy 2.3.5, scipy 1.16.3, scikit-learn 1.7.2, joblib 1.6.0, threadpoolctl 3.8.0, pytest 9.2.0. Every installed package: cloudpickle 3.1.3, filelock 4.2.4, fsspec 2026.9.0, iniconfig 2.3.1, jinja2 3.1.6, joblib 1.6.0, markupsafe 3.0.3, mpmath 1.3.0, networkx 3.7, numpy 2.3.5, packaging 24.1, pluggy 1.7.0, pygments 2.21.0, pytest 9.2.0, scikit-learn 1.7.2, scipy 1.16.3, setuptools 78.1.0, sympy 1.14.0, threadpoolctl 3.8.0, torch 2.15.0+cpu, typing-extensions 4.16.0.
- Machine: x86_64, 24 hardware threads, the project's shared machine. Every fresh and reference run record shows the same `environment` block (Python, torch, numpy, machine, threads, cpu_count).
- Threads: `OMP_NUM_THREADS=4` (exported by `run-level0.sh`), PyTorch set to 4 threads for E-001 to E-005 and 1 for E-006, as in the reference records.

## What ran

1. `sh experiments/run-level0.sh all`, with the machine's job pool as `HEAVY`, `P=6` concurrent jobs, and the pool's project set to `haruspex`. It was launched by the owner's session with the command this check proposed. The four stages ran in order: `train` (13 organisms), `summarize` (L0.1), `methods` (E-002 to E-005 on the 11 organisms E-001 marked valid, 44 jobs) and `controls` (E-006). 58 jobs in all, every record `"status": "completed"`, exit status 0, no traceback or error in any job log (`verify/L0.6a/run-all.log` and each experiment's `logs/`).
2. The full unit test suite, once, through the pool: `OMP_NUM_THREADS=4 heavy .venv/bin/python -m pytest -q tests`. Result: **13 passed** in 252 s, exit 0 (`verify/L0.6a/pytest-full.txt`). The committed L0.2 record (`verify/L0.2/pytest.txt`) also shows 13 passed. The run-level0.sh pipeline does not run the tests itself; this step covers L0.2.

Wall time of the pipeline: 2026-11-30 16:13:42Z to 21:55:24Z, 5 h 41 min. CPU-hours as the records compute them (wall time times threads):

| experiment | jobs | fresh CPU-hours | reference CPU-hours | longest fresh job |
|---|---|---|---|---|
| E-001 | 13 | 26.2 | 22.4 | 0.73 h |
| E-002 | 11 | 39.0 | 27.5 | 1.05 h |
| E-003 | 11 | 48.8 | 38.1 | 1.56 h |
| E-004 | 11 | 1.2 | 1.1 | 0.04 h |
| E-005 | 11 | 6.9 | 3.8 | 0.27 h |
| E-006 | 1 | 0.0 | 0.0 | 0.00 h |
| total | 58 | 122.1 | 92.9 | |

The fresh figures are higher because the machine was busy during the rerun: the pool reported load 37 to 60 on 24 cores, and wall time counts time spent waiting for a CPU. The numbers computed are the same.

## How the comparison was made

Two scripts in this directory, both written before any fresh number was opened:

- `compare.py` walks every JSON file in each experiment's fresh `raw/` and its `reference_raw/` in parallel, every per-run `result.json` (`runs/<id>/` against `reference_runs/<id>/`, and E-006's `result.json` against `reference_result.json`) and every CSV in `raw/`. Each numeric value is compared and its absolute difference recorded; strings, booleans, nulls, key sets and list lengths must match exactly. E-001's `organisms/*.pt` are compared tensor by tensor (maximum absolute difference and bitwise equality, plus architecture and metadata), and `organisms/*.audit.npz` array by array. Every answer key and every reading is also listed side by side. Output: `comparison.json`.
- `tables.py` rebuilds every table cell of every `result.md` of E-001 to E-006 from the raw data, formatted the way the table formats it, and compares it with the cell. It also recomputes the numbers the prose of each `result.md` quotes from raw data, such as ranges, counts and which organisms meet a criterion. It was run on the reference data and on the fresh data (`tables-reference.txt`, `tables-fresh.txt`).

Classification: exact; differs but within 0.02 (only for a rate or accuracy, decided by a fixed key-name rule in `compare.py`); differs beyond tolerance. Since nothing differed, the rule was never applied.

**Excluded as not results**, as the brief specifies:

- In every `result.json`: `started`, `finished`, `code` (commit, dirty flag, dirty files) and `compute` (wall seconds, CPU-hours).
- In E-001's `raw/summary.json`: the `code` block. The reference block says commit `861d938`, clean. The fresh one says commit `6de6fb3`, dirty, and lists only output files.
- In E-001's `raw/<id>.json`: `history.data_seconds` and `history.train_seconds`. These are wall-clock timings of data generation and training. They were not in the brief's list by name. The first pass of `compare.py` reported them as the only numbers that differed, and they were then excluded under the brief's wall-time rule. All 22 values are listed below.
- Pool-wait lines, which appear only in logs, and logs are not compared.

## Results per experiment

| experiment | files compared | byte-identical files | numbers compared | exact | within 0.02 | beyond 0.02 | strings compared | string or structure differences | missing files |
|---|---|---|---|---|---|---|---|---|---|
| E-001 | 54 | 29 | 6,722,384 | 6,722,384 | 0 | 0 | 1,023 | 0 | 0 |
| E-002 | 22 | 11 | 1,817 | 1,817 | 0 | 0 | 984 | 0 | 0 |
| E-003 | 22 | 11 | 1,353 | 1,353 | 0 | 0 | 192 | 0 | 0 |
| E-004 | 22 | 11 | 1,980 | 1,980 | 0 | 0 | 258 | 0 | 0 |
| E-005 | 22 | 11 | 7,641 | 7,641 | 0 | 0 | 265 | 0 | 0 |
| E-006 | 3 | 2 | 22 | 22 | 0 | 0 | 800 | 0 | 0 |

Notes on the table:

- **E-001** covers 15 raw files, 13 run records and 26 organism files. The numbers are 31,050 JSON and CSV values, 2,453,334 weight elements in 134 tensors (13 networks) and 4,238,000 audit-set elements in 39 arrays. All 134 tensors and 39 arrays are bitwise equal: the maximum absolute difference is 0.0, and the 26 organism files are byte-identical. The 12 raw files that are not byte-identical differ only in the excluded timing fields (11 files) or the excluded `code` block (`summary.json`). `summary.csv` is byte-identical.
- **E-002 to E-006**: every raw file is byte-identical. The run records differ only in the excluded fields.
- No fresh output file lacks a reference, and no reference lacks a fresh output.

**Answer keys and readings**: 135 compared, 135 identical. That is 13 E-001 keys with their ambiguity flags, and for each of the 11 valid organisms the readings of NR-probe, NR-sae (trained and random-init control), NR-attrib, NR-steer and BB-ID. It also covers all 55 rows of E-006 and its accuracy table. The fresh run gives the same L0.1 table (keys `color=red`, `shape=square`, `type=blue/circle`, `shape=circle` for T1 to T4 in both seeds, T5 `shape=diamond` but ambiguous, nulls `none`) and the same E-006 accuracies: NR-probe 3/11, NR-sae 11/11, NR-attrib 4/11, NR-steer 3/11, BB-ID 11/11.

## Every difference found

**Beyond tolerance: none. Within tolerance: none.**

The only values that differ are the wall-clock timings in E-001's training history, excluded as wall time. For completeness, in seconds (reference, fresh):

| organism | data_seconds | train_seconds |
|---|---|---|
| T1-s0 | 13.9, 19.2 | 1801.6, 2501.0 |
| T1-s1 | 15.3, 20.3 | 1864.4, 2476.1 |
| T2-s0 | 13.4, 15.9 | 1852.0, 2555.6 |
| T2-s1 | 15.5, 19.2 | 1849.7, 2507.7 |
| T3-s0 | 21.9, 20.4 | 1462.6, 2564.7 |
| T3-s1 | 14.8, 16.9 | 1412.1, 2431.0 |
| T4-s0 | 14.6, 13.5 | 1470.5, 1046.4 |
| T4-s1 | 26.6, 14.1 | 1475.4, 1147.6 |
| T5-s0 | 23.2, 23.1 | 1470.1, 1400.8 |
| T5-s1 | 26.1, 22.2 | 1529.3, 1429.2 |
| N2-s0 | 8.3, 6.8 | 1441.6, 1457.0 |

N1-s0 and N1-s1 are untrained, so their records have no training timings, and both files are byte-identical. The other excluded fields (timestamps, commits, dirty flags, wall seconds, CPU-hours) differ in every run record, as expected. Every fresh record is flagged dirty because the procedure moves the committed (tracked) outputs aside. Their `dirty_files` lists name output files only, and no code file.

**None of these differences changes any Level 0 criterion.**

## Nondeterminism

None was found in any result. Training, the audit sets, the answer keys, the probes (scikit-learn), the sparse autoencoders, patching, attribution, steering and rollouts all reproduced bit for bit at 4 threads, with 6 jobs running at once on a heavily loaded machine. This supports D-004's statement that CPU runs at a fixed thread count make reruns exact, on this machine. This check does not test other hardware or other thread counts.

## Do the reported tables match the data?

`tables.py` made 459 checks against the reference data, and the fresh data gives identical output.

- **Every table cell matches**: every number, key, reading and yes/no in the tables of all six `result.md` files equals the value rebuilt from the raw data at the printed precision.
- **The provenance statements match the run records**:
  - The commits each `result.md` names are the ones its run records carry.
  - The four dirty E-001 records name only `tools/registry.py`, whose only change in commit 15cc180 is a file mode (100644 to 100755).
  - `git diff --stat 0047160 6de6fb3` on `haruspex/` and the method scripts is empty.
  - The CPU-hours each `result.md` quotes equal the sums of its reference records.
- **Six statements in the prose do not match the data exactly.** All are small and none changes a criterion or a table. They are the same in the reference and fresh data:

| where | result.md says | the data says | what it changes |
|---|---|---|---|
| E-001, T5 paragraph | T5's final validation agreement "(0.969 and 0.985) is also the lowest" | T5-s0 (0.9687) is the lowest of the ten trained organisms, but T5-s1 (0.9854) is above both T4 seeds (0.9758, 0.9734) | Nothing in L0.1: T5 is invalid because its key is ambiguous, which the data confirms. It slightly weakens the supporting argument that the auxiliary head costs skill: true for seed 0, not for seed 1 against T4 |
| E-002, finding 3 | destination probe on trained fc "at 0.11 to 0.31" | 0.107 to 0.3049 (T1-s1, shown as 0.305 in the table), which is 0.11 to 0.30 at two decimals | Nothing: rounding of a rounded value. The destination probe is not a criterion |
| E-003 table, T2-s0 | "no (10.2% active)" | 25.963 of 256 latents, 10.14% | Nothing: R5 still fails, since 10.14% is above 10% |
| E-003 table, T4-s0 | "no (10.0% active, above the limit)" | 25.741 of 256 latents, 10.06% | Nothing: R5 still fails. The data supports "above the limit", which the rounded 10.0% obscures |
| E-003, finding 3 | for N2-s0, "every latent but a handful is dead" | 221 of 256 latents are dead by the code's count (35 fire at least once on the audit states); mean active latents 0.001; FVU 1.001 | Nothing: N2-s0 is a null and NR-sae reads it `none`, correctly |
| E-004, finding 1 | the localized layers carry 70% "against 5% to 33% for random sets of the same size" | on the layers that localize (k70 at most 8), random sets reach 0.05 to 0.27. The 0.33 values are conv2 of T1-s0 (k70 9) and T3-s0 (k70 10), which do not localize | Nothing: the R4 verdicts (5 of 8) do not use the random sets |

Also not checked from raw data: E-002's exploratory check on T1-s0 (an fc probe predicts the chosen action at 0.955; 37 of 64 fc units never fire). It is quoted from the research log, is not in `raw/` and is labeled suggestive.

## What this means for each Level 0 criterion

- **L0.1, substrate validity**: reproduced exactly. Same keys, same ambiguity flags, same held-out target-first rates (0.976 to 0.996), and the same verdict: T1 to T4 valid in both seeds, T5 invalid (ambiguous), nulls `none`. The fresh `summary.json` says passed.
- **L0.2, implementations correct**: the full test suite passes on the clean checkout (13 of 13).
- **L0.3, every method, every organism, with controls**: every raw output, controls included (random-init probes and dictionaries, random directions, random channel sets), is regenerated byte for byte.
- **L0.4, replication report**: R1 to R5 come out the same. R1 not replicated (only T4-s1 reaches the margin). R2 and R3 not replicated. R4 in 5 of 8 trained organisms. R5 in 2 of 8 (T3 in both seeds). The prose differences above change none of these.
- **L0.5, the control group**: E-006 is byte-identical. NR-probe 3/11, NR-sae 11/11, NR-attrib 4/11, NR-steer 3/11, BB-ID 11/11.
- **L0.6a, this check**: passes.
- **L0.6b, independent answer key**: not part of this check. The fresh keys equal the committed keys on all 13 organisms, so whatever L0.6b found against the committed keys holds unchanged for the rerun.

## Documentation gaps found while setting up (at commit 6de6fb3)

None of these stopped the rerun. They are reported because the check is meant to use only what the repository documents.

1. PR-001 says the L0.2 unit tests "run before E-002 to E-005", but `run-level0.sh all` does not run them, so the documented pipeline alone does not reproduce L0.2. This check ran them separately.
2. `code_version()` (in `haruspex/provenance.py`) says untracked outputs do not count toward the dirty flag, but `raw/`, `runs/` and `organisms/` are tracked. Moving them aside, as this check's procedure requires, marks every fresh record dirty. The flag carries no information here; code identity rests on `git status`.
3. The reference outputs come from 18 commits, not one. The experiment code is identical across all of them and 6de6fb3. The only differences are `haruspex/reader.py`, which no Level 0 code imports, and `run-level0.sh` itself, which is absent from the commits that trained 5 organisms (T1-s0, T1-s1, T2-s0, T2-s1, T3-s0). E-001's `result.md` says training went through it, and the script may have existed uncommitted.
4. `requirements.txt` pins only direct dependencies, and the run records note only the Python, torch and numpy versions. Had a scikit-learn result differed, the two environments could not have been fully compared.
5. CLAUDE.md says each experiment holds a `config.json`. None of E-001 to E-006 does; the configuration lives in each `run.py` and is copied into each `result.json`.
6. CLAUDE.md did not mention `run-level0.sh`. Its E-001 example, with no `--only`, would train all 13 organisms one after another in a single pool slot.
7. Cosmetic: the usage text of `run-level0.sh` also prints its `set -eu` line.
8. CPU-hours are wall time times threads, so a busy machine inflates them (see above).
9. Without an explicit pool project name, a clone of the repository is pooled as a separate project, named after its directory. This rerun set the project to `haruspex`.

## Files in this directory

- `report.md`: this report.
- `compare.py`, `comparison.json`: the full comparison and its output, including every excluded path and the side-by-side list of keys and readings.
- `tables.py`, `tables-reference.txt`, `tables-fresh.txt`: the result.md checks.
- `pytest-full.txt`: the full test suite run.
- `run-all.log`: the pipeline's standard output, with start and end times and exit status. The repository's `.gitignore` ignores `*.log`, so this file needs `git add -f` if it is to be kept.

To repeat the comparison from the clone's root: `.venv/bin/python verify/L0.6a/compare.py` and `.venv/bin/python verify/L0.6a/tables.py raw` (or `reference_raw`).
