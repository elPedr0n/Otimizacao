#!/usr/bin/env python3
"""LP relaxation bound of the ILP with and without the optional strengthenings.

For every instance, solves only the LP relaxation (HiGHS, solve_relaxation)
of src/ilp.py's compact model for each combination of
    --bigm {n, tight}  x  --neighbor-cuts {off, on}
The LP is deterministic, so this compares the formulations without the noise
of branch-and-bound (seeds, machine load, time limits).

Usage: python3 experiments/root_bound.py [--parallel 6] [--time-limit 900]
Output: results/analysis/root-bound.csv
"""

import argparse
import csv
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))

import highspy  # noqa: E402

from iga import read_instance  # noqa: E402
from ilp import build  # noqa: E402

VARIANTS = [("n", False), ("tight", False), ("n", True), ("tight", True)]


def lp_bound(task):
    name, bigm, cuts, time_limit = task
    with open(os.path.join(ROOT, "instances", name + ".dat")) as fh:
        inst = read_instance(fh)
    h = highspy.Highs()
    h.setOptionValue("output_flag", False)
    h.setOptionValue("threads", 1)
    h.setOptionValue("time_limit", time_limit)
    h.setOptionValue("solve_relaxation", True)
    ncol, nrow, M = build(h, inst, "compact", bigm, cuts)
    t0 = time.perf_counter()
    h.run()
    status = h.modelStatusToString(h.getModelStatus())
    return dict(instance=name, n=inst.n, bigm=bigm, bigm_value=M,
                neighbor_cuts=cuts, status=status,
                lp_bound=h.getInfo().objective_function_value,
                time=time.perf_counter() - t0, rows=nrow, cols=ncol)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--parallel", type=int, default=6)
    ap.add_argument("--time-limit", type=float, default=900.0)
    args = ap.parse_args()

    tasks = [(f"jifc{i:02d}", b, c, args.time_limit)
             for i in range(1, 13) for b, c in VARIANTS]
    with ProcessPoolExecutor(args.parallel) as pool:
        rows = []
        for r in pool.map(lp_bound, tasks):
            print(f"{r['instance']} bigm={r['bigm']:5} cuts={r['neighbor_cuts']!s:5} "
                  f"lp={r['lp_bound']:.1f} {r['status']} {r['time']:.1f}s", flush=True)
            rows.append(r)

    out = os.path.join(ROOT, "results", "analysis", "root-bound.csv")
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
