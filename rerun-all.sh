#!/usr/bin/env bash
# Rerun every experiment of the report from scratch, in the order of the
# report sections, and rebuild the tables, figures, report and slides.
#
# The runs go into a fresh copy of the repository (code, data and documents,
# without results/), so nothing in this repository is overwritten. The copy
# uses the same run ids as the report, so experiments/verify_report.py can
# compare the report text with the new data (numbers that depend on the time
# limit change with the machine).
#
# Usage: ./rerun-all.sh [DEST] [PARALLEL]
#   DEST      new directory for the copy (default ../jifc-rerun-YYYY-MM-DD)
#   PARALLEL  simultaneous runs (default 8, at most the number of cores)
# Needs: git, uv (or an existing .venv), R with dplyr/readr/tidyr/purrr/ggplot2,
# latexmk. On NixOS: nix-shell shell.nix --run "./rerun-all.sh"
# Total time with 8 parallel runs: about 15 hours.
set -euo pipefail
cd "$(dirname "$0")"
SRC=$(pwd)
DEST=${1:-../jifc-rerun-$(date +%Y-%m-%d)}
P=${2:-8}
[ -e "$DEST" ] && { echo "$DEST exists, choose another directory"; exit 1; }
mkdir -p "$DEST"
git archive HEAD -- . ':!results' ':!papers' | tar -x -C "$DEST"
cd "$DEST"
[ -x .venv/bin/python ] || { uv venv -q .venv && uv pip install -q -r requirements.txt; }
PY=.venv/bin/python
mkdir -p results/validation
LOG=results/validation/rerun-all-$(date +%Y-%m-%d).log
exec > >(tee "$LOG") 2>&1
step() { echo; echo "== $(date '+%Y-%m-%d %H:%M') $*"; }
echo "source $SRC commit $(git -C "$SRC" rev-parse --short HEAD) parallel $P"

step "Seção 2: validação do modelo (300 instâncias pequenas)"
$PY experiments/validate_ilp.py 300
step "Seção 2: HiGHS nas 12 instâncias, 3600 s"
experiments/run_solver.sh 2026-12-12-tl3600 3600 "$P"
$PY experiments/collect_solver.py 2026-12-12-tl3600
step "Seção 2.1: restrição de água literal"
experiments/run_solver.sh 2026-12-12-pairs-tl3600 3600 3 pairs "jifc01 jifc05 jifc09"
$PY experiments/collect_solver.py 2026-12-12-pairs-tl3600
experiments/run_pairs_large.sh 2026-12-12-pairs-large-tl3600 3600 40

step "Seção 4.2: quanto cada modo de destruição remove"
$PY experiments/destroy_fraction.py
step "Seção 4.2: calibração, grade completa (144 configurações)"
$PY experiments/run_heuristic.py 2026-12-13-calibration-full calibration-full --parallel "$P"
$PY experiments/check_heuristic.py 2026-12-13-calibration-full
$PY analysis/calibration_full.py 2026-12-13-calibration-full
Rscript analysis/calibration.R 2026-12-13-calibration-full
step "Seção 4.2: variantes de alpha e beta"
$PY experiments/run_heuristic.py 2026-12-12-variants variants --parallel "$P" \
    --configs 0.7:0.05:budget:1,0.9:0.05:budget:1:0.3:-,0.7:0.05:budget:1:-:0.3
$PY experiments/summarize_variants.py 2026-12-12-variants

step "Seção 4.3: IGA final, 1200 s"
$PY experiments/run_heuristic.py 2026-12-12-final-t1200-r2 final --parallel "$P" \
    --configs 0.7:0.05:budget:1 --max-time 1200 --mni 20000
$PY experiments/check_heuristic.py 2026-12-12-final-t1200-r2
step "Seção 4.3: IGA com 60 s e IGA puro (alpha = 0)"
$PY experiments/run_heuristic.py 2026-12-12-final final --parallel "$P" \
    --configs 0.7:0.05:budget:1
$PY experiments/check_heuristic.py 2026-12-12-final
$PY experiments/run_heuristic.py 2026-12-13-final-alpha0 final --parallel "$P" \
    --configs 0:0.05:budget:1
$PY experiments/check_heuristic.py 2026-12-13-final-alpha0
Rscript analysis/results.R 2026-12-12-final-t1200-r2 2026-12-12-tl3600 2026-12-12-final
step "Seção 4.2: leaves contra budget no experimento final"
for r in final-leaves final-t1200-leaves; do
  C=0.5:0.1:leaves:1
  extra=""; [ $r = final-t1200-leaves ] && extra="--max-time 1200 --mni 20000"
  $PY experiments/run_heuristic.py 2026-12-13-$r final --parallel "$P" --configs $C $extra
  $PY experiments/check_heuristic.py 2026-12-13-$r
done
$PY analysis/compare_configs.py 2026-12-13-final-leaves 2026-12-12-final
$PY analysis/compare_configs.py 2026-12-13-final-t1200-leaves 2026-12-12-final-t1200-r2

step "Seção 4.4: relaxação linear"
$PY experiments/root_bound.py --parallel "$P"
$PY analysis/root_bound_table.py 2026-12-12-final-t1200-r2
step "Seção 4.4: branch-and-bound por 600 s, padrão e fortalecido"
I="jifc01 jifc05 jifc09 jifc02 jifc06 jifc10"
experiments/run_solver.sh 2026-12-12-strength-base-tl600 600 6 compact "$I" ""
experiments/run_solver.sh 2026-12-12-strength-tight-cuts-tl600 600 6 compact "$I" "--bigm tight --neighbor-cuts"
$PY experiments/collect_solver.py 2026-12-12-strength-base-tl600
$PY experiments/collect_solver.py 2026-12-12-strength-tight-cuts-tl600
step "Seção 4.4: HiGHS partindo da melhor solução do IGA de 60 s"
$PY experiments/best_iga_solutions.py 2026-12-12-final results/heuristic/2026-12-12-final-best
experiments/run_solver.sh 2026-12-12-warm-iga-tl3600 3600 9 compact \
    "jifc02 jifc03 jifc04 jifc06 jifc07 jifc08 jifc09 jifc11 jifc12" "" \
    results/heuristic/2026-12-12-final-best
$PY experiments/collect_solver.py 2026-12-12-warm-iga-tl3600

step "Documentos"
(cd slides && python3 tabela_resultados.py 2026-12-12-final-t1200-r2)
(cd report && latexmk -pdf -interaction=nonstopmode relatorio.tex > /dev/null)
(cd slides && latexmk -pdf -interaction=nonstopmode apresentacao.tex > /dev/null)
step "Conferência dos números do relatório com os dados novos"
$PY experiments/verify_report.py || true
step "fim: $DEST"
