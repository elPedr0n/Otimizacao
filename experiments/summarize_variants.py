#!/usr/bin/env python3
"""Summarize a 'variants' run: deviation from BKV per configuration.
Usage: python3 experiments/summarize_variants.py RUN_ID
Writes results/analysis/variants-RUN_ID.csv and prints it."""
import csv, os, sys
from collections import defaultdict
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
run = sys.argv[1]
bkv = {r["instance"]: int(r["bkv"]) for r in
       csv.DictReader(open(os.path.join(ROOT, "data", "bkv.csv")))}
rows = list(csv.DictReader(open(os.path.join(
    ROOT, "results", "heuristic", run, "runs.csv"))))
def name(r):
    if r["alpha_end"]:
        return f"alpha {r['alpha']}->{r['alpha_end']}"
    if r["beta_max"]:
        return f"beta {r['beta']}->{r['beta_max']} (stagnation)"
    return f"fixed alpha {r['alpha']} beta {r['beta']}"
by = defaultdict(list)
for r in rows:
    by[name(r)].append(r)
out = []
for k, rs in by.items():
    devs = [100 * (bkv[r["instance"]] - int(r["SF"])) / bkv[r["instance"]]
            for r in rs]
    per = {}
    for r, d in zip(rs, devs):
        per.setdefault(r["instance"], []).append(d)
    out.append(dict(config=k, n=len(rs),
                    dev_mean=round(sum(devs) / len(devs), 3),
                    **{i: round(sum(v) / len(v), 3) for i, v in sorted(per.items())},
                    iters_mean=round(sum(int(r["iterations"]) for r in rs) / len(rs)),
                    stop_by_time=sum(float(r["time"]) >= 59.9 for r in rs)))
out.sort(key=lambda d: d["dev_mean"])
path = os.path.join(ROOT, "results", "analysis", f"variants-{run}.csv")
with open(path, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(out[0]))
    w.writeheader(); w.writerows(out)
for d in out:
    print(d)
