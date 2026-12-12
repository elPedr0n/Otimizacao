#!/usr/bin/env python3
"""Collect solver results into results/solver/RUN_ID/summary.csv.

Reads jifcXX.json (stderr of src/ilp.py) and checks every solution with
src/check.py. Only the instances with a jifcXX.json in the run are collected.
Usage: python3 experiments/collect_solver.py RUN_ID
"""

import csv
import json
import os
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def main():
    out = os.path.join(ROOT, "results", "solver", sys.argv[1])
    rows = []
    for i in range(1, 13):
        b = f"jifc{i:02d}"
        if not os.path.exists(os.path.join(out, b + ".json")):
            continue
        js = json.loads(open(os.path.join(out, b + ".json")).read()
                        .strip().splitlines()[-1])
        chk = json.loads(subprocess.run(
            [sys.executable, os.path.join(ROOT, "src", "check.py"),
             os.path.join(ROOT, "instances", b + ".dat"),
             os.path.join(out, b + ".sol")],
            capture_output=True, text=True, check=True).stdout)
        if js["obj"] is not None:
            assert chk["valid"] and chk["splendor"] == js["obj"], (b, chk)
        rows.append(dict(instance=b, status=js["status"], obj=js["obj"],
                         bound=js["bound"], gap=js["gap"], time=js["time"],
                         nodes=js["nodes"], valid=chk["valid"]))
    path = os.path.join(out, "summary.csv")
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(open(path).read())


if __name__ == "__main__":
    main()
