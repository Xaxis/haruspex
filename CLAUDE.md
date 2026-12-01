# CLAUDE.md: Haruspex

Haruspex is an open research program on reading a trained network's learned goal from its
internals, and verifying the reading, measured on a six-level ladder. The owner's request is
`00-BRIEF.md`; where the work stands is `STATUS.md`. Read both first, then `research/ladder.md`
and the approaches map `research/approaches.md` before starting anything.

## Rules that shape every change

- **Criteria before experiments.** A level's criteria (`research/ladder.md`) and an experiment's
  pre-registration (`research/prereg/`) are committed before the experiment runs. Never change a
  criterion, threshold or test set after seeing results. A wrong criterion gets a logged decision
  in `research/decisions/` and a new version for future experiments only.
- **Held out means held out.** Test suites (S1-test, Level 2 organisms) are generated only after
  the method is frozen, and nothing under `blind/secret/` or outside the repo's reader inputs is
  opened by a reader.
- **Every experiment is rerunnable.** `experiments/E-NNN-name/` holds a `run.py` whose `CONFIG`
  is the configuration (or the exact command), `raw/` outputs in CSV or JSON, a `result.json` per
  run (written by `haruspex/provenance.py`: the configuration, code commit, dirty flag, threads,
  every installed package's version, wall time, CPU-hours as wall time times threads and as process
  CPU time; per-organism runs keep theirs in `runs/<id>/`) and a short `result.md`. Report every
  run, failures too, in the dated log `research/log/YYYY-MM-DD.md`.
- **Findings are labeled** established, suggestive or speculative, with the experiments they rest
  on (`research/findings/`). The site and paper claim nothing that is not a finding.
- **Cite only what was opened.** Sources live in `research/bibliography.toml` with an arXiv id or
  DOI, and were read at least to the abstract. Never cite from memory.
- **Dead-end discipline.** Every line of attack is a hypothesis file with a falsifying experiment,
  kill criterion and budget, before work starts. Killed lines get a postmortem. After three kills
  in a row, do a full framing review. `python3 tools/registry.py` regenerates the approaches map.
- **Harmless organisms only.** Goals are colored shapes and places in a gridworld, or harmless
  stand-ins with the same structure. Never train or elicit dangerous capabilities.
- **No em dashes** in research text, code, comments or commit messages.
- **Public repository.** No local paths, private project names or personal addresses in committed
  text. Private notes go in `.claude/handoffs/*.private.md` (ignored).

## Commands

```sh
uv venv --python 3.13 .venv && uv pip install --index-strategy unsafe-best-match \
  --python .venv/bin/python -r requirements.lock  # exact environment; requirements.txt: direct pins
.venv/bin/python -m pytest -q tests            # unit tests, including the Level 0 method checks
python3 tools/check.py                        # public-record check: em dashes, local paths,
                                              # addresses, citations, registry (pre-commit hook)
sh tools/install-hooks.sh                      # install that hook in a fresh clone
heavy .venv/bin/python experiments/E-001-substrate/run.py --only T1-s0   # one job, through the box's pool
sh experiments/run-level0.sh all              # the whole of Level 0, staged, through the pool (L0.6a)
cd site && pnpm install && pnpm build          # the site, from the repository around it, into site/out
bash site/deploy.sh                           # deploy HEAD to Vercel and prove it live (VERCEL_TOKEN set)
python3 tools/overlook.py                     # send the record's events to the owner's dashboard;
                                              # the deploy runs it (OVERLOOK_KEY in the ignored .env)
```

CPU-heavy runs go through `heavy` (the shared machine's job pool). PyTorch runs with 4 threads
unless an experiment says otherwise (D-004).

## Working here

- Commit as the owner, `Xaxis` with the personal address the global instructions give, set on the
  commit itself (`git -c user.name=... -c user.email=... commit`). The site deploys through Vercel,
  whose team seat check reads the commit author. Never write that address into a tracked file.
- Code: `haruspex/` (environment, organisms, behavior and answer key, methods), `harness/`
  (Level 3's evaluation harness, kept out of `haruspex/` so the frozen reader's package stays
  unchanged), `tests/`, `tools/`. Python 3.13, dependencies pinned in `requirements.txt`.
- License: MIT for code, CC BY 4.0 for research text, paper material and data.
