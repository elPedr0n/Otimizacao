#!/usr/bin/env python3
"""Measure the fraction of C actually removed by each destroy mode.

Solution: greedy (alpha 0) + local search on jifc01, seed 125. For each
mode and beta, 300 destructions of a copy of that solution.
Output: results/analysis/destroy-fraction.csv
Usage: python3 experiments/destroy_fraction.py
"""

import csv
import os
import random
import statistics
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
import iga  # noqa: E402


def main():
    inst = iga.read_instance(open(os.path.join(ROOT, "instances",
                                               "jifc01.dat")))
    rng = random.Random(125)
    cur = iga.greedy_construct(iga.Solution(inst), rng, 0.0)
    iga.local_search(cur, rng)
    rows = []
    for mode in ("leaves", "budget", "subtree"):
        for beta in (0.05, 0.1, 0.2, 0.3):
            fr = []
            for _ in range(300):
                s = cur.copy()
                n0 = s.size - 1
                iga.destroy(s, rng, beta, mode)
                assert s.is_valid()
                fr.append((n0 - (s.size - 1)) / n0)
            rows.append(dict(mode=mode, beta=beta, samples=len(fr),
                             mean=round(statistics.mean(fr), 3),
                             min=round(min(fr), 3), max=round(max(fr), 3)))
    os.makedirs(os.path.join(ROOT, "results", "analysis"), exist_ok=True)
    path = os.path.join(ROOT, "results", "analysis", "destroy-fraction.csv")
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(open(path).read())


if __name__ == "__main__":
    main()
