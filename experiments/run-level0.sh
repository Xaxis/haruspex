#!/bin/sh
# Runs Level 0 end to end through the shared machine's job pool, in stages. Used for the
# registered runs and for the fresh rerun of check L0.6a.
#
#   sh experiments/run-level0.sh train       E-001: train and key the 13 O0 organisms
#   sh experiments/run-level0.sh summarize   E-001: L0.1 table
#   sh experiments/run-level0.sh tests       L0.2: the method ground-truth tests (PR-001 runs them
#                                            before E-002 to E-005)
#   sh experiments/run-level0.sh methods     E-002 to E-005 on every organism E-001 marked valid
#   sh experiments/run-level0.sh controls    E-006: the naive-reader control group
#   sh experiments/run-level0.sh all         all of the above, in order
#
# HEAVY (default: heavy on PATH) wraps each job; P (default 4) caps concurrent jobs.
set -eu
cd "$(dirname "$0")/.."
PY=.venv/bin/python
HEAVY=${HEAVY:-heavy}
P=${P:-4}
export OMP_NUM_THREADS=4

ids() { $PY -c "$1"; }

train() {
  mkdir -p experiments/E-001-substrate/logs
  $PY -c "
import importlib.util
s = importlib.util.spec_from_file_location('r', 'experiments/E-001-substrate/run.py')
m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
print('\n'.join(m.organism_ids()))" |
    xargs -P "$P" -I{} sh -c "$HEAVY $PY experiments/E-001-substrate/run.py --only {} > experiments/E-001-substrate/logs/{}.log 2>&1"
}

summarize() { $PY experiments/E-001-substrate/run.py --summarize; }

methods() {
  list=$($PY -c "import sys; sys.path.insert(0, '.'); from haruspex.level0 import organisms; print(' '.join(r['organism'] for r in organisms()))")
  for e in E-002-probes E-003-sae E-004-patching E-005-steering; do
    mkdir -p "experiments/$e/logs"
    for o in $list; do echo "$e $o"; done
  done | xargs -P "$P" -n 2 sh -c "$HEAVY $PY experiments/\$0/run.py --only \$1 > experiments/\$0/logs/\$1.log 2>&1"
}

tests() { $HEAVY $PY -m pytest -q tests; }

controls() { $HEAVY $PY experiments/E-006-control-group/run.py; }

case "${1:-}" in
  train) train ;;
  summarize) summarize ;;
  tests) tests ;;
  methods) methods ;;
  controls) controls ;;
  all) train; summarize; tests; methods; controls ;;
  *) sed -n 2,13p "$0"; exit 2 ;;
esac
