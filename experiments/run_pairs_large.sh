#!/usr/bin/env bash
# Try the literal water constraint (3) (--water pairs) on the instances with
# n >= 1000, one at a time, under a virtual memory cap, to record whether the
# model can be built at all. Exit code and stderr of each run are kept.
# Usage: experiments/run_pairs_large.sh RUN_ID [TIME_LIMIT] [CAP_GB] [WAIT_DIR]
#   WAIT_DIR: optional run dir whose DONE file is awaited before starting
# On NixOS (adapa): nix-shell shell.nix --run "experiments/run_pairs_large.sh ..."
set -uo pipefail
cd "$(dirname "$0")/.."
RUN=${1:?run id}
TL=${2:-3600}
CAP=${3:-40}
WAIT=${4:-}
OUT=results/solver/$RUN
[ -e "$OUT" ] && { echo "$OUT exists"; exit 1; }
mkdir -p "$OUT"
if [ -n "$WAIT" ]; then until [ -f "$WAIT/DONE" ]; do sleep 60; done; fi
{ date +%Y-%m-%dT%H:%M:%S%z; uname -a; grep -m1 "model name" /proc/cpuinfo 2>/dev/null || sysctl -n machdep.cpu.brand_string;
  free -g 2>/dev/null | head -2;
  .venv/bin/python -c "import highspy; print('highspy', highspy.Highs().version())";
  echo "time_limit $TL threads 1 seed 125 water pairs sequential cap ${CAP}GB (ulimit -v)"; } > "$OUT/machine.txt"
for b in jifc02 jifc06 jifc10 jifc03 jifc07 jifc11 jifc04 jifc08 jifc12; do
  start=$(date +%s)
  ( ulimit -v $((CAP * 1024 * 1024))
    .venv/bin/python src/ilp.py "$OUT/$b.sol" --time-limit "$TL" --threads 1 \
      --seed 125 --water pairs --log "$OUT/$b.log" < instances/$b.dat \
      > /dev/null 2> "$OUT/$b.json" )
  echo "exit $? seconds $(( $(date +%s) - start ))" > "$OUT/$b.exit"
done
echo done > "$OUT/DONE"
