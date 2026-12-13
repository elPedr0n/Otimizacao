#!/usr/bin/env bash
# Solve all instances with the ILP (src/ilp.py, HiGHS), 1 thread each.
# Usage: experiments/run_solver.sh RUN_ID [TIME_LIMIT] [PARALLEL] [WATER] [INSTANCES] [EXTRA] [INIT_DIR]
#   WATER: compact (default) or pairs (literal constraint (3), n <= 500 only)
#   INSTANCES: space-separated names, e.g. "jifc01 jifc05" (default: all)
#   EXTRA: extra options for src/ilp.py, e.g. "--bigm tight --neighbor-cuts"
#   INIT_DIR: directory with initial solutions INIT_DIR/jifcXX.sol (warm start)
# Output: results/solver/RUN_ID/{jifcXX.sol,jifcXX.log,jifcXX.json}
# On NixOS (adapa): nix-shell shell.nix --run "experiments/run_solver.sh ..."
set -euo pipefail
cd "$(dirname "$0")/.."
RUN=${1:?run id}
TL=${2:-3600}
PAR=${3:-6}
WATER=${4:-compact}
INSTS=${5:-}
EXTRA=${6:-}
INIT=${7:-}
OUT=results/solver/$RUN
mkdir -p "$OUT"
[ -z "$(ls -A "$OUT" | grep -v '^machine.txt$' || true)" ] || { echo "$OUT not empty"; exit 1; }
{ date +%Y-%m-%dT%H:%M:%S%z; uname -a; grep -m1 "model name" /proc/cpuinfo 2>/dev/null || sysctl -n machdep.cpu.brand_string;
  .venv/bin/python -c "import highspy; print('highspy', highspy.Highs().version())";
  echo "time_limit $TL parallel $PAR threads 1 seed 125 water $WATER instances ${INSTS:-all} extra ${EXTRA:-none} initial ${INIT:-none}"; } > "$OUT/machine.txt"
if [ -n "$INSTS" ]; then FILES=$(for b in $INSTS; do echo instances/$b.dat; done)
else FILES=$(ls instances/jifc*.dat); fi
echo "$FILES" | xargs -P "$PAR" -n 1 bash -c '
  b=$(basename "$1" .dat)
  init=""; [ -n "'"$INIT"'" ] && init="--initial '"$INIT"'/$b.sol"
  .venv/bin/python src/ilp.py '"$OUT"'/$b.sol --time-limit '"$TL"' \
     --threads 1 --seed 125 --water '"$WATER"' '"$EXTRA"' $init --log '"$OUT"'/$b.log < "$1" > /dev/null 2> '"$OUT"'/$b.json' _
echo done > "$OUT/DONE"
