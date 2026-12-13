#!/usr/bin/env python3
"""Run src/iga.py over a grid of configurations, instances and seeds.

Usage:
  python3 experiments/run_heuristic.py RUN_ID PLAN [--parallel N]
PLAN is one of the plans defined below (calibration, final).
Output: results/heuristic/RUN_ID/
  runs.csv            one row per run (instance, seed, config, SI, SF, ...)
  sol/, err/, trace/  best solution, stderr line and per-iteration CSV
  machine.txt         machine, python version, date
Seeds: 125, then powers of 5 (625, 3125, 15625, 78125).
Existing output directories are never overwritten.
"""

import argparse
import csv
import itertools
import os
import platform
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SEEDS = [125, 625, 3125, 15625, 78125]
ALL = [f"jifc{i:02d}" for i in range(1, 13)]

PLANS = {
    # alpha x beta x destroy mode on one instance of each size class,
    # two seeds; default stop rule (60 s or 1000 non-improving iterations)
    "calibration": dict(
        instances=["jifc01", "jifc06", "jifc11"],
        seeds=SEEDS[:2],
        grid=dict(alpha=[0.0, 0.1, 0.3], beta=[0.05, 0.1, 0.2, 0.3],
                  destroy=["leaves", "budget", "subtree"], refill=[0]),
        trace=False),
    # full calibration grid used in the report: 3 modes x 6 alpha x 4 beta
    # x refill on/off = 144 configurations (2026-12-13-calibration-full)
    "calibration-full": dict(
        instances=["jifc01", "jifc06", "jifc11"],
        seeds=SEEDS[:2],
        grid=dict(alpha=[0.0, 0.1, 0.3, 0.5, 0.7, 0.9],
                  beta=[0.05, 0.1, 0.2, 0.3],
                  destroy=["leaves", "budget", "subtree"], refill=[0, 1]),
        trace=False),
    # second calibration round (larger alpha, refill move on/off),
    # configurations given on the command line with --configs
    "calibration2": dict(
        instances=["jifc01", "jifc06", "jifc11"],
        seeds=SEEDS[:2],
        grid=None,  # given on the command line with --configs
        trace=False),
    # fixed vs varying alpha/beta, same instances and seeds as calibration;
    # configs 'alpha:beta:destroy:refill:alpha_end:beta_max' ('-' = off)
    "variants": dict(
        instances=["jifc01", "jifc06", "jifc11"],
        seeds=SEEDS[:2],
        grid=None,
        trace=False),
    # final experiment: chosen config, all instances, five seeds
    "final": dict(
        instances=ALL, seeds=SEEDS,
        grid=None,  # given on the command line with --configs
        trace=True),
}


def run_one(job, out, python):
    inst, seed, cfg = job
    tag = (f"{inst}_s{seed}_a{cfg['alpha']}_b{cfg['beta']}_{cfg['destroy']}"
           f"_r{cfg['refill']}")
    if cfg.get("alpha_end") is not None:
        tag += f"_ae{cfg['alpha_end']}"
    if cfg.get("beta_max") is not None:
        tag += f"_bm{cfg['beta_max']}"
    cmd = [python, os.path.join(ROOT, "src", "iga.py"),
           os.path.join(out, "sol", tag + ".sol"), "--seed", str(seed),
           "--alpha", str(cfg["alpha"]), "--beta", str(cfg["beta"]),
           "--destroy", cfg["destroy"],
           "--max-time", str(cfg["max_time"]),
           "--max-non-improving", str(cfg["mni"])]
    cmd += ["--refill" if cfg["refill"] else "--no-refill"]
    if cfg.get("alpha_end") is not None:
        cmd += ["--alpha-end", str(cfg["alpha_end"])]
    if cfg.get("beta_max") is not None:
        cmd += ["--beta-max", str(cfg["beta_max"])]
    if cfg["trace"]:
        cmd += ["--trace", os.path.join(out, "trace", tag + ".csv")]
    with open(os.path.join(ROOT, "instances", inst + ".dat")) as fin:
        r = subprocess.run(cmd, stdin=fin, capture_output=True, text=True)
    err = r.stderr.strip()
    with open(os.path.join(out, "err", tag + ".txt"), "w") as fh:
        fh.write(err + "\n")
    if r.returncode != 0:
        raise RuntimeError(f"{tag}: {err}")
    tok = err.splitlines()[-1].split()
    kv = dict(zip(tok[0::2], tok[1::2]))
    return dict(instance=inst, seed=seed, alpha=cfg["alpha"],
                beta=cfg["beta"], destroy=cfg["destroy"],
                refill=cfg["refill"],
                alpha_end=cfg.get("alpha_end"), beta_max=cfg.get("beta_max"),
                max_time=cfg["max_time"], mni=cfg["mni"], SI=kv["SI"],
                SF=kv["SF"], water=kv["water"], size=kv["size"],
                iterations=kv["iterations"], time=kv["time"],
                time_best=kv["time_best"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run_id")
    ap.add_argument("plan", choices=sorted(PLANS))
    ap.add_argument("--parallel", type=int, default=4)
    ap.add_argument("--configs", default="",
                    help="plans calibration2/final: 'alpha:beta:destroy:refill' "
                         "items separated by commas")
    ap.add_argument("--max-time", type=float, default=60.0)
    ap.add_argument("--mni", type=int, default=1000)
    args = ap.parse_args()

    plan = PLANS[args.plan]
    if plan["grid"] is not None:
        g = plan["grid"]
        configs = [c + (None, None) for c in itertools.product(
            g["alpha"], g["beta"], g["destroy"], g["refill"])]
    else:
        configs = []
        for item in args.configs.split(","):
            parts = item.split(":")
            a, b, d, r = parts[:4]
            ae, bm = (parts[4:6] + ["-", "-"])[:2]
            configs.append((float(a), float(b), d, int(r),
                            None if ae == "-" else float(ae),
                            None if bm == "-" else float(bm)))
        assert configs
    out = os.path.join(ROOT, "results", "heuristic", args.run_id)
    if os.path.exists(out):
        sys.exit(f"{out} exists, refusing to overwrite")
    for d in ("sol", "err", "trace"):
        os.makedirs(os.path.join(out, d))
    python = sys.executable
    with open(os.path.join(out, "machine.txt"), "w") as fh:
        fh.write(f"{time.strftime('%Y-%m-%dT%H:%M:%S%z')}\n"
                 f"{platform.platform()} {platform.processor()}\n"
                 f"python {platform.python_version()}\n"
                 f"plan {args.plan} parallel {args.parallel} "
                 f"max_time {args.max_time} mni {args.mni}\n"
                 f"argv {' '.join(sys.argv)}\n")

    jobs = []
    for a, b, d, r, ae, bm in configs:
        cfg = dict(alpha=a, beta=b, destroy=d, refill=r,
                   alpha_end=ae, beta_max=bm,
                   max_time=args.max_time,
                   mni=args.mni, trace=plan["trace"])
        for inst in plan["instances"]:
            for seed in plan["seeds"]:
                jobs.append((inst, seed, cfg))
    print(f"{len(jobs)} runs, parallel {args.parallel}", flush=True)

    rows = []
    with ThreadPoolExecutor(args.parallel) as ex:
        for k, row in enumerate(ex.map(lambda j: run_one(j, out, python),
                                       jobs), 1):
            rows.append(row)
            if k % 20 == 0:
                print(f"{k}/{len(jobs)}", flush=True)
    with open(os.path.join(out, "runs.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print("done", flush=True)


if __name__ == "__main__":
    main()
