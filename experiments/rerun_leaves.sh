#!/usr/bin/env bash
# Rerun of the config-dependent experiments with the full-grid best config
# (leaves, alpha 0.5, beta 0.1, refill). Run on adapa, 8 parallel, 2026-12-13.
# Usage (from the repo root): nohup experiments/rerun_leaves.sh > rerun-leaves.out 2>&1 &
set -e
for r in 2026-12-13-final-leaves 2026-12-13-final-alpha0-leaves \
         2026-12-13-variants-leaves 2026-12-13-final-t1200-leaves; do
    test ! -e results/heuristic/$r || { echo "EXISTS $r"; exit 1; }
done
P="nix-shell shell.nix --run"
C=0.5:0.1:leaves:1
$P ".venv/bin/python experiments/run_heuristic.py 2026-12-13-final-leaves final --parallel 8 --configs $C"
$P ".venv/bin/python experiments/run_heuristic.py 2026-12-13-final-alpha0-leaves final --parallel 8 --configs 0:0.1:leaves:1"
$P ".venv/bin/python experiments/run_heuristic.py 2026-12-13-variants-leaves variants --parallel 8 --configs $C,0.9:0.1:leaves:1:0.3:-,0.5:0.1:leaves:1:-:0.3"
$P ".venv/bin/python experiments/run_heuristic.py 2026-12-13-final-t1200-leaves final --parallel 8 --configs $C --max-time 1200 --mni 20000"
echo ALLDONE
