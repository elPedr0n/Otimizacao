#!/usr/bin/env python3
"""Check every solution of a heuristic run with src/check.py.

Usage: python3 experiments/check_heuristic.py RUN_ID
Writes results/heuristic/RUN_ID/check.csv and fails if any solution is
invalid or its splendor differs from the SF reported in runs.csv.
"""

import csv
import json
import os
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def main():
    out = os.path.join(ROOT, "results", "heuristic", sys.argv[1])
    sf = {}
    for r in csv.DictReader(open(os.path.join(out, "runs.csv"))):
        # tag as built by run_heuristic.py; older runs have no refill,
        # alpha_end or beta_max columns
        tag = (f"{r['instance']}_s{r['seed']}_a{r['alpha']}_b{r['beta']}"
               f"_{r['destroy']}")
        if "refill" in r:
            tag += f"_r{r['refill']}"
        if r.get("alpha_end", "") not in ("", "-"):
            tag += f"_ae{r['alpha_end']}"
        if r.get("beta_max", "") not in ("", "-"):
            tag += f"_bm{r['beta_max']}"
        sf[tag] = int(r["SF"])
    rows = []
    for tag in sorted(sf):
        inst = tag.split("_")[0]
        chk = json.loads(subprocess.run(
            [sys.executable, os.path.join(ROOT, "src", "check.py"),
             os.path.join(ROOT, "instances", inst + ".dat"),
             os.path.join(out, "sol", tag + ".sol")],
            capture_output=True, text=True, check=True).stdout)
        rows.append(dict(run=tag, valid=chk["valid"],
                         splendor=chk["splendor"], water=chk["water"],
                         H=chk["H"], matches_SF=chk["splendor"] == sf[tag]))
    with open(os.path.join(out, "check.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    bad = [r for r in rows if not (r["valid"] and r["matches_SF"])]
    print(f"{len(rows)} solutions, {len(bad)} invalid or mismatched")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
