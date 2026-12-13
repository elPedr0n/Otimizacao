#!/usr/bin/env python3
"""Table of LP relaxation bounds (results/analysis/root-bound.csv) against the
best known value of each instance: max of BKV, best IGA seed and solver value
in results/analysis/results-summary-<HEUR_RUN_ID>.csv.

Usage: python3 analysis/root_bound_table.py HEUR_RUN_ID
Writes report/tables/forte.tex and prints the means.
"""
import csv
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
heur = sys.argv[1]
summ = {r["instance"]: r for r in csv.DictReader(open(os.path.join(
    ROOT, "results", "analysis", f"results-summary-{heur}.csv")))}
lp = {}
for r in csv.DictReader(open(os.path.join(ROOT, "results", "analysis",
                                          "root-bound.csv"))):
    lp[(r["instance"], r["bigm"], r["neighbor_cuts"] == "True")] = float(r["lp_bound"])


def fi(x):
    return f"{round(x):,}".replace(",", ".")


def fd(x, d):
    return f"{x:.{d}f}".replace(".", ",")


lines, sums = [], [0.0, 0.0, 0.0]
for inst in sorted(summ):
    s = summ[inst]
    best = max(float(s["bkv"]), float(s["SF_best"]), float(s["s_obj"]))
    base = lp[(inst, "n", False)]
    tight = lp[(inst, "tight", False)]
    cuts = lp[(inst, "n", True)]
    both = lp[(inst, "tight", True)]
    gap = base - best
    elim = [100 * (base - v) / gap for v in (tight, cuts, both)]
    sums = [a + b for a, b in zip(sums, elim)]
    lines.append(" & ".join([
        inst[-2:], fi(best), fi(base), fi(both),
        fd(100 * gap / best, 2), fd(100 * (both - best) / best, 2),
        *(fd(e, 1) for e in elim)]) + "\\\\")
k = len(summ)
lines += ["\\midrule", "Média & & & & & & " +
          " & ".join(fd(x / k, 1) for x in sums) + "\\\\", "\\bottomrule"]
out = os.path.join(ROOT, "report", "tables", "forte.tex")
with open(out, "w") as fh:
    fh.write("\n".join(lines) + "\n")
print(open(out).read())
