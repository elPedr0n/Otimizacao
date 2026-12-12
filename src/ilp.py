#!/usr/bin/env python3
"""ILP model of papers/main.tex for the JIFC problem, solved with HiGHS.

Variables: x_i binary (sector i cultivated), g_ij >= 0 flow on arc (i,j).

Water constraint, two equivalent versions (--water):
  pairs   : literal constraint (3) of the report, one row per pair T of
            sectors: sum_i a_i x_i + sum_{j in T} f_j x_j <= H.
            O(n^2) rows with O(n) nonzeros each: only usable for small n.
  compact : (default) LP-duality form of the same constraint. For a fixed
            binary x, the two largest values among f_i x_i are
                max { sum_i f_i x_i t_i : sum_i t_i <= 2, 0 <= t_i <= 1 }
              = min { 2 lam + sum_i mu_i : mu_i >= f_i x_i - lam,
                                            mu, lam >= 0 }
            so constraint (3) is equivalent to
                sum_i a_i x_i + 2 lam + sum_i mu_i <= H,
                mu_i >= f_i x_i - lam,   mu_i, lam >= 0,
            with n + 1 extra continuous variables and n + 1 rows.

Connectivity: single-commodity flow, constraints (4)-(6) of the report.

Usage:
  python3 src/ilp.py best.sol --time-limit 3600 --log run.log < inst.dat
Writes the best solution (sorted sector ids) to OUTPUT and stdout, and a
JSON line with status, objective, bound, gap and time to stderr.
"""

import argparse
import json
import sys
import time

import highspy
import numpy as np

from iga import read_instance


def build(h, inst, water):
    """Add variables and rows of the model to the Highs object h."""
    n, p, H = inst.n, inst.p, inst.H
    inf = highspy.kHighsInf
    arcs = sorted({(i, j) for i in range(1, n + 1) for j in inst.adj[i]})
    m2 = len(arcs)

    # columns: x_1..x_n | g_arcs | lam | mu_1..mu_n (compact only)
    def xi(i):
        return i - 1
    g0 = n
    ncol = n + m2
    if water == "compact":
        lam = ncol
        mu0 = ncol + 1
        ncol += 1 + n

    cost = np.zeros(ncol)
    cost[:n] = inst.e[1:]
    lb = np.zeros(ncol)
    ub = np.full(ncol, inf)
    ub[:n] = 1.0
    lb[xi(p)] = 1.0                                   # (2) x_p = 1
    h.addVars(ncol, lb, ub)
    h.changeColsCost(ncol, np.arange(ncol, dtype=np.int32), cost)
    h.changeColsIntegrality(
        n, np.arange(n, dtype=np.int32),
        np.full(n, highspy.HighsVarType.kInteger))
    h.changeObjectiveSense(highspy.ObjSense.kMaximize)

    rows_lo, rows_hi, starts, idx, val = [], [], [], [], []

    def row(lo, hi, cols, coefs):
        rows_lo.append(lo)
        rows_hi.append(hi)
        starts.append(len(idx))
        idx.extend(cols)
        val.extend(coefs)

    a = inst.a
    f = inst.f
    if water == "pairs":                               # (3) literal
        if n == 1:
            row(-inf, H, [0], [a[1] + f[1]])
        for j in range(1, n + 1):
            for k in range(j + 1, n + 1):
                coef = list(a[1:])
                coef[j - 1] += f[j]
                coef[k - 1] += f[k]
                row(-inf, H, list(range(n)), coef)
    else:                                              # (3) compact
        row(-inf, H,
            list(range(n)) + [lam] + list(range(mu0, mu0 + n)),
            list(a[1:]) + [2.0] + [1.0] * n)
        for i in range(1, n + 1):
            # mu_i + lam - f_i x_i >= 0
            row(0.0, inf, [mu0 + i - 1, lam, xi(i)], [1.0, 1.0, -f[i]])

    into = [[] for _ in range(n + 1)]
    outof = [[] for _ in range(n + 1)]
    for k, (i, j) in enumerate(arcs):
        outof[i].append(g0 + k)
        into[j].append(g0 + k)
    for i in range(1, n + 1):                          # (4) flow balance
        if i == p:
            continue
        row(0.0, 0.0, into[i] + outof[i] + [xi(i)],
            [1.0] * len(into[i]) + [-1.0] * len(outof[i]) + [-1.0])
    M = float(n - 1)
    for k, (i, j) in enumerate(arcs):                  # (5)-(6) capacity
        row(-inf, 0.0, [g0 + k, xi(i)], [1.0, -M])
        row(-inf, 0.0, [g0 + k, xi(j)], [1.0, -M])

    h.addRows(len(rows_lo), np.array(rows_lo), np.array(rows_hi),
              len(idx), np.array(starts, dtype=np.int32),
              np.array(idx, dtype=np.int32), np.array(val))
    return ncol, len(rows_lo)


def main():
    ap = argparse.ArgumentParser(
        description="ILP for JIFC (HiGHS). Instance from stdin.")
    ap.add_argument("output", help="file to write the best solution")
    ap.add_argument("--water", choices=["compact", "pairs"],
                    default="compact", help="water constraint form")
    ap.add_argument("--time-limit", type=float, default=3600.0,
                    help="solver time limit in seconds (3600)")
    ap.add_argument("--threads", type=int, default=1, help="threads (1)")
    ap.add_argument("--seed", type=int, default=125, help="solver seed")
    ap.add_argument("--log", default="", help="HiGHS log file")
    args = ap.parse_args()

    inst = read_instance(sys.stdin)
    t0 = time.perf_counter()
    h = highspy.Highs()
    h.setOptionValue("output_flag", bool(args.log))
    if args.log:
        h.setOptionValue("log_file", args.log)
        h.setOptionValue("log_to_console", False)
    h.setOptionValue("time_limit", args.time_limit)
    h.setOptionValue("threads", args.threads)
    h.setOptionValue("random_seed", args.seed)
    h.setOptionValue("mip_rel_gap", 0.0)
    ncol, nrow = build(h, inst, args.water)
    t_build = time.perf_counter() - t0
    h.run()
    t_total = time.perf_counter() - t0

    info = h.getInfo()
    status = h.modelStatusToString(h.getModelStatus())
    has_sol = info.primal_solution_status == 2       # kSolutionStatusFeasible
    members = []
    if has_sol:
        x = h.getSolution().col_value[:inst.n]
        members = [i + 1 for i in range(inst.n) if x[i] > 0.5]
    line = " ".join(map(str, members))
    with open(args.output, "w") as fh:
        fh.write(line + "\n")
    print(line)
    obj = sum(inst.e[i] for i in members) if has_sol else None
    bound = info.mip_dual_bound
    gap = (bound - obj) / obj if has_sol and obj else None
    print(json.dumps({
        "status": status, "obj": obj, "bound": bound, "gap": gap,
        "highs_gap": info.mip_gap, "nodes": info.mip_node_count,
        "time": t_total, "time_build": t_build, "cols": ncol, "rows": nrow,
        "water": args.water, "time_limit": args.time_limit,
        "threads": args.threads, "seed": args.seed}), file=sys.stderr)


if __name__ == "__main__":
    main()
