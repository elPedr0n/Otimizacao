#!/usr/bin/env python3
"""Table of the 600 s solver runs with the standard model and with both
strengthenings (--bigm tight --neighbor-cuts), from
results/solver/<BASE_RUN>/summary.csv and results/solver/<STRONG_RUN>/summary.csv.

Usage: python3 analysis/strength_table.py BASE_RUN STRONG_RUN
Writes report/tables/forte-bb.tex (rows only, plus bottomrule).
"""
import csv
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def load(run):
    path = os.path.join(ROOT, "results", "solver", run, "summary.csv")
    return {r["instance"]: r for r in csv.DictReader(open(path))}


def fi(x):
    return f"{round(float(x)):,}".replace(",", ".")


base, strong = load(sys.argv[1]), load(sys.argv[2])
assert sorted(base) == sorted(strong)
lines = []
for i in sorted(base):
    b, s = base[i], strong[i]
    lines.append(" & ".join([i[4:], fi(b["obj"]), fi(b["bound"]),
                             fi(b["nodes"]), fi(s["obj"]), fi(s["bound"]),
                             fi(s["nodes"])]) + "\\\\")
lines.append("\\bottomrule")
out = os.path.join(ROOT, "report", "tables", "forte-bb.tex")
open(out, "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
