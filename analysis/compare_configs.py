#!/usr/bin/env python3
"""Paired comparison of two final IGA runs (same instances and seeds).

Deviation from the BKV (data/bkv.csv) per run, paired by (instance, seed).
Prints per-instance means, the best seed, and a two-sided Wilcoxon
signed-rank test on the paired deviations (zero differences dropped,
average ranks for ties, normal approximation with tie correction;
standard library only).

Usage: python3 analysis/compare_configs.py RUN_A RUN_B
"""
import csv
import os
import statistics as st
import sys

import math


def wilcoxon(x, y):
    d = [a - b for a, b in zip(x, y) if a != b]
    n = len(d)
    order = sorted(range(n), key=lambda i: abs(d[i]))
    ranks = [0.0] * n
    i, ties = 0, 0.0
    while i < n:
        j = i
        while j + 1 < n and abs(d[order[j + 1]]) == abs(d[order[i]]):
            j += 1
        for k in range(i, j + 1):
            ranks[order[k]] = (i + j) / 2 + 1
        t = j - i + 1
        ties += t ** 3 - t
        i = j + 1
    wp = sum(r for r, v in zip(ranks, d) if v > 0)
    wm = sum(r for r, v in zip(ranks, d) if v < 0)
    mu = n * (n + 1) / 4
    sd = math.sqrt(n * (n + 1) * (2 * n + 1) / 24 - ties / 48)
    z = (min(wp, wm) - mu) / sd
    p = math.erfc(abs(z) / math.sqrt(2))
    return n, wp, wm, z, p

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
bkv = {r["instance"]: int(r["bkv"]) for r in csv.DictReader(open(
    os.path.join(ROOT, "data", "bkv.csv")))}


def load(run):
    rows = csv.DictReader(open(os.path.join(ROOT, "results", "heuristic",
                                            run, "runs.csv")))
    return {(r["instance"], r["seed"]): r for r in rows}


a_run, b_run = sys.argv[1], sys.argv[2]
A, B = load(a_run), load(b_run)
assert sorted(A) == sorted(B), "runs do not pair"
dev = lambda r: 100 * (bkv[r["instance"]] - int(r["SF"])) / bkv[r["instance"]]  # noqa
print(f"A = {a_run}\nB = {b_run}\n{len(A)} paired runs\n")
print("inst   meanA   meanB   bestA   bestB  A<B(seeds)")
insts = sorted({k[0] for k in A})
for i in insts:
    ks = [k for k in A if k[0] == i]
    da = [dev(A[k]) for k in ks]
    db = [dev(B[k]) for k in ks]
    print(f"{i} {st.mean(da):7.2f} {st.mean(db):7.2f} {min(da):7.2f} "
          f"{min(db):7.2f}  {sum(x < y for x, y in zip(da, db))}/{len(ks)}")
ks = sorted(A)
da = [dev(A[k]) for k in ks]
db = [dev(B[k]) for k in ks]
print(f"\nmean deviation A {st.mean(da):.2f}  B {st.mean(db):.2f}")
print(f"A better in {sum(x < y for x, y in zip(da, db))}, "
      f"B better in {sum(x > y for x, y in zip(da, db))}, "
      f"ties {sum(x == y for x, y in zip(da, db))}")
im = [st.mean(dev(A[k]) for k in ks if k[0] == i) < st.mean(dev(B[k]) for k in ks if k[0] == i) for i in insts]
print(f"A better on instance mean in {sum(im)} of {len(insts)}")
n, wp, wm, z, p = wilcoxon(da, db)
print(f"Wilcoxon signed-rank (two-sided, normal approx., n={n} nonzero): "
      f"W+={wp:.1f} W-={wm:.1f} z={z:.2f} p={p:.4f}")
