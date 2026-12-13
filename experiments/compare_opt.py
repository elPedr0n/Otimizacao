#!/usr/bin/env python3
"""Compare an IGA solution with the proven optimum of the same instance.

Used for the jifc01 paragraph of Section 4.3 of the report (why the IGA
stays below the optimum): size, normal water, two largest f, and the
symmetric difference between the two sets.
Deterministic, no randomness.
Usage: python3 experiments/compare_opt.py INSTANCE OPT_SOL IGA_SOL
"""

import sys


def read_instance(path):
    it = iter(open(path).read().split())
    n, m, p, H = (int(next(it)) for _ in range(4))
    e, a, f = [0] * (n + 1), [0] * (n + 1), [0] * (n + 1)
    for i in range(1, n + 1):
        e[i], a[i], f[i] = int(next(it)), int(next(it)), int(next(it))
    return n, H, e, a, f


def read_sol(path):
    return {int(t) for t in open(path).read().split()}


def describe(name, C, e, a, f, H):
    top = sorted((f[i] for i in C), reverse=True)[:2]
    sa = sum(a[i] for i in C)
    print(f"{name}: size {len(C)} splendor {sum(e[i] for i in C)} "
          f"sum_a {sa} top2_f {top} (sum {sum(top)}) "
          f"water {sa + sum(top)}/{H}")


def main():
    inst, opt_path, iga_path = sys.argv[1:4]
    n, H, e, a, f = read_instance(inst)
    opt, iga = read_sol(opt_path), read_sol(iga_path)
    print(f"instance {inst}\nopt {opt_path}\niga {iga_path}")
    describe("opt", opt, e, a, f, H)
    describe("iga", iga, e, a, f, H)
    only_opt, only_iga = opt - iga, iga - opt
    print(f"in opt only: {len(only_opt)} {sorted(only_opt)}")
    print(f"in iga only: {len(only_iga)} {sorted(only_iga)}")
    print(f"symmetric difference: {len(only_opt) + len(only_iga)}")


if __name__ == "__main__":
    main()
