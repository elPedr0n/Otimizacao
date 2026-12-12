#!/usr/bin/env python3
"""Copy the best IGA solution of each instance (over the seeds of a run).

Reads results/heuristic/RUN/runs.csv, picks the seed with the largest SF for
each instance (ties: smallest seed) and copies its .sol to OUT/jifcXX.sol,
for use as warm start (experiments/run_solver.sh ... INIT_DIR=OUT).
Writes OUT/source.csv with instance, seed and SF.

Usage: python3 experiments/best_iga_solutions.py RUN OUT
"""

import csv
import os
import shutil
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def main():
    run, out = sys.argv[1], sys.argv[2]
    rundir = os.path.join(ROOT, "results", "heuristic", run)
    best = {}
    for r in csv.DictReader(open(os.path.join(rundir, "runs.csv"))):
        key = (int(r["SF"]), -int(r["seed"]))
        if r["instance"] not in best or key > best[r["instance"]][0]:
            best[r["instance"]] = (key, r)
    os.makedirs(out, exist_ok=True)
    rows = []
    for inst in sorted(best):
        r = best[inst][1]
        name = (f"{inst}_s{r['seed']}_a{r['alpha']}_b{r['beta']}_"
                f"{r['destroy']}_r{r['refill']}.sol")
        shutil.copy(os.path.join(rundir, "sol", name),
                    os.path.join(out, inst + ".sol"))
        rows.append(dict(instance=inst, seed=r["seed"], SF=r["SF"], source=name))
    with open(os.path.join(out, "source.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(open(os.path.join(out, "source.csv")).read())


if __name__ == "__main__":
    main()
