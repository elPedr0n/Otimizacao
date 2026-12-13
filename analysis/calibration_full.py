#!/usr/bin/env python3
"""Summary of the full calibration grid (results/heuristic/<RUN>/runs.csv).

Deviation from the BKV (data/bkv.csv) per run, mean per configuration
over 3 instances x 2 seeds. Prints the top configurations, the best per
mode and refill, and the agreement between seeds.

Usage: python3 analysis/calibration_full.py RUN
Writes results/analysis/calibration-full-summary-<RUN>.csv
"""
import csv
import os
import statistics as st
import sys
from collections import defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
run = sys.argv[1]
bkv = {r["instance"]: int(r["bkv"]) for r in csv.DictReader(open(
    os.path.join(ROOT, "data", "bkv.csv")))}
rows = list(csv.DictReader(open(os.path.join(ROOT, "results", "heuristic",
                                             run, "runs.csv"))))
cfg = defaultdict(list)
for r in rows:
    k = (r["destroy"], int(r["refill"]), float(r["alpha"]), float(r["beta"]))
    dev = 100 * (bkv[r["instance"]] - int(r["SF"])) / bkv[r["instance"]]
    cfg[k].append((r["instance"], int(r["seed"]), dev, int(r["iterations"]),
                   float(r["time"])))
assert all(len(v) == 6 for v in cfg.values()), "expected 6 runs per config"
summ = []
for k, v in cfg.items():
    summ.append(dict(destroy=k[0], refill=k[1], alpha=k[2], beta=k[3],
                     dev=st.mean(x[2] for x in v),
                     dev125=st.mean(x[2] for x in v if x[1] == 125),
                     dev625=st.mean(x[2] for x in v if x[1] == 625),
                     iters=st.mean(x[3] for x in v),
                     time=st.mean(x[4] for x in v)))
summ.sort(key=lambda s: s["dev"])
out = os.path.join(ROOT, "results", "analysis",
                   f"calibration-full-summary-{run}.csv")
with open(out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(summ[0]))
    w.writeheader()
    w.writerows(summ)
print(f"{len(rows)} runs, {len(summ)} configurations -> {out}\n")
fmt = "{:3} {:8} r{} a={:.1f} b={:.2f} dev={:6.3f} s125={:6.3f} s625={:6.3f} it={:6.0f} t={:5.1f}"
print("Top 15:")
for i, s in enumerate(summ[:15], 1):
    print(fmt.format(i, s["destroy"], s["refill"], s["alpha"], s["beta"],
                     s["dev"], s["dev125"], s["dev625"], s["iters"], s["time"]))
print("\nBest per mode and refill (rank, config):")
for d in ("leaves", "budget", "subtree"):
    for rf in (0, 1):
        g = [(i, s) for i, s in enumerate(summ, 1)
             if s["destroy"] == d and s["refill"] == rf]
        i, s = g[0]
        print(fmt.format(i, d, rf, s["alpha"], s["beta"], s["dev"],
                         s["dev125"], s["dev625"], s["iters"], s["time"]),
              f" mean of group={st.mean(x['dev'] for _, x in g):.3f}")
print("\nRefill effect (same mode, alpha, beta):")
by = {(s["destroy"], s["refill"], s["alpha"], s["beta"]): s["dev"] for s in summ}
diffs = [by[(d, 0, a, b)] - by[(d, 1, a, b)] for (d, rf, a, b) in by if rf == 0]
print(f"refill better in {sum(x > 0 for x in diffs)} of {len(diffs)} pairs, "
      f"mean gain {st.mean(diffs):.3f} pp")
print("\nMean deviation per alpha (all configs):")
for a in sorted({s["alpha"] for s in summ}):
    print(f"  alpha {a:.1f}: {st.mean(s['dev'] for s in summ if s['alpha'] == a):.3f}")
print("\nSeed agreement: rank of top-5 by seed 125 under seed 625")
r125 = sorted(summ, key=lambda s: s["dev125"])
r625 = {id(s): i for i, s in enumerate(sorted(summ, key=lambda s: s["dev625"]), 1)}
for i, s in enumerate(r125[:5], 1):
    print(f"  {i}: {s['destroy']} r{s['refill']} a={s['alpha']} b={s['beta']} -> rank {r625[id(s)]} by 625")

print("\nPer (mode, refill, beta): which alpha is best / worst")
from collections import Counter
best_a, worst_a = Counter(), Counter()
groups = defaultdict(list)
for s in summ:
    groups[(s["destroy"], s["refill"], s["beta"])].append(s)
for k, g in groups.items():
    g.sort(key=lambda s: s["dev"])
    best_a[(k[1], g[0]["alpha"])] += 1
    worst_a[(k[1], g[-1]["alpha"])] += 1
print("  best  (refill, alpha): count", sorted(best_a.items()))
print("  worst (refill, alpha): count", sorted(worst_a.items()))
print("  groups per refill:", Counter(k[1] for k in groups))
top_r = 0
for s in summ:
    if s["refill"] != 1:
        break
    top_r += 1
print(f"\nLeading configurations that all use refill: {top_r}")
print("\nSeed spread |dev(125) - dev(625)| per instance, top 8 configs:")
sp = []
for s in summ[:8]:
    v = cfg[(s["destroy"], s["refill"], s["alpha"], s["beta"])]
    for inst in {x[0] for x in v}:
        d = {x[1]: x[2] for x in v if x[0] == inst}
        sp.append(abs(d[125] - d[625]))
print(f"  n={len(sp)} mean={st.mean(sp):.2f} max={max(sp):.2f}")
