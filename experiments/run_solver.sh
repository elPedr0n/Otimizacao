#!/usr/bin/env bash
# Solve all instances with the ILP (src/ilp.py, HiGHS), 1 thread each.
# Usage: experiments/run_solver.sh RUN_ID [TIME_LIMIT] [PARALLEL]
# Output: results/solver/RUN_ID/{jifcXX.sol,jifcXX.log,jifcXX.json}
# On NixOS (adapa): nix-shell shell.nix --run "experiments/run_solver.sh ..."
set -euo pipefail
cd "$(dirname "$0")/.."
RUN=${1:?run id}
TL=${2:-3600}
PAR=${3:-6}
OUT=results/solver/$RUN
mkdir -p "$OUT"
[ -z "$(ls -A "$OUT" | grep -v '^machine.txt$' || true)" ] || { echo "$OUT not empty"; exit 1; }
{ date -Is; uname -a; grep -m1 "model name" /proc/cpuinfo 2>/dev/null || sysctl -n machdep.cpu.brand_string;
  .venv/bin/python -c "import highspy; print('highspy', highspy.Highs().version())";
  echo "time_limit $TL parallel $PAR threads 1 seed 125"; } > "$OUT/machine.txt"
ls instances/jifc*.dat | xargs -P "$PAR" -I{} bash -c '
  b=$(basename {} .dat)
  .venv/bin/python src/ilp.py '"$OUT"'/$b.sol --time-limit '"$TL"' \
     --threads 1 --seed 125 --log '"$OUT"'/$b.log < {} > /dev/null 2> '"$OUT"'/$b.json'
echo done > "$OUT/DONE"
