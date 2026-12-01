#!/bin/sh
# L1.5 reread: read the given S1-test organisms one after another with E-011's frozen --read,
# through the shared machine's job pool. Four lanes run at once, so at most four reads at a time.
# Usage (from the repository root): sh verify/L1.5/run_lane.sh LANE NAME...
# Each organism's output goes to verify/L1.5/logs/<NAME>.log; the exit code and wall time go to
# verify/L1.5/logs/lane-<LANE>.tsv. A failure is recorded and the lane moves on.
lane=$1
shift
HEAVY=$HOME/.claude/claude-core/bin/heavy
mkdir -p verify/L1.5/logs
for name in "$@"; do
  start=$(date -u +%Y-%m-%dT%H:%M:%SZ)
  t0=$(date +%s)
  BOX_HEAVY_PROJECT=haruspex OMP_NUM_THREADS=4 "$HEAVY" .venv/bin/python experiments/E-011-level1/run.py --read "$name" \
    > "verify/L1.5/logs/$name.log" 2>&1
  code=$?
  printf '%s\t%s\t%s\t%s\n' "$name" "$code" "$start" "$(( $(date +%s) - t0 ))" >> "verify/L1.5/logs/lane-$lane.tsv"
done
echo "lane $lane done"
