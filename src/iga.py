#!/usr/bin/env python3
"""Iterated Greedy (IGA) for the JIFC problem (INF05010, 2026/2).

Follows papers/proposta-jifc-iga.tex:
  - solution: set C of cultivated sectors, plus a parent pointer per sector
    (a spanning tree rooted at the palace) used only to keep C connected;
  - water: sum(a_i, i in C) + two largest f_i in C <= H;
  - construction: add the frontier sector with the best ratio
    e_j / (extra water it really costs), RCL controlled by alpha;
  - local search: "add" (fill remaining water), "swap" (remove a leaf,
    insert a better neighbor that fits) and "refill" (remove a leaf, fill
    greedily, keep if better; added after the calibration);
  - destroy: remove a fraction beta of C, then rebuild. Three modes:
    "subtree" (literal proposal: beta|C| sectors with their subtrees),
    "budget" (subtrees until beta|C| sectors are gone) and "leaves";
  - acceptance: the new solution replaces the current one if not worse;
  - stop: max_time seconds or max_non_improving iterations without
    improving the best.

Conventions (course rules):
  - instance read from stdin;
  - argv[1] = file where the best solution is written;
  - best solution printed to stdout (sorted sector ids, one line);
  - statistics printed to stderr.

Defaults are the calibrated configuration (experiments/, analysis/):
alpha 0.7, beta 0.05, destroy budget, refill on, 60 s or 1000 iterations.

Usage:
  python3 src/iga.py best.sol --seed 125 < instances/jifc01.dat
"""

import argparse
import math
import random
import sys
import time


# ---------------------------------------------------------------- instance

class Instance:
    """JIFC instance: n sectors (1..n), palace p, capacity H, gates adj."""

    def __init__(self, n, p, H, e, a, f, adj):
        self.n = n
        self.p = p
        self.H = H
        self.e = e      # splendor, index 1..n
        self.a = a      # normal water
        self.f = f      # extra water when blooming
        self.adj = adj  # adjacency lists (undirected gates)


def read_instance(stream):
    """Format: 'n m p H', n lines 'e a f', m lines 'i j'."""
    tok = stream.read().split()
    it = iter(tok)
    n, m, p, H = (int(next(it)) for _ in range(4))
    e = [0] * (n + 1)
    a = [0] * (n + 1)
    f = [0] * (n + 1)
    for i in range(1, n + 1):
        e[i], a[i], f[i] = int(next(it)), int(next(it)), int(next(it))
    adj = [[] for _ in range(n + 1)]
    for _ in range(m):
        i, j = int(next(it)), int(next(it))
        if i != j:
            adj[i].append(j)
            adj[j].append(i)
    return Instance(n, p, H, e, a, f, adj)


# ---------------------------------------------------------------- solution

class Solution:
    """Set C with parent tree, water totals and frontier kept incrementally.

    cnt[j]   : number of neighbors of j inside C
    frontier : sectors outside C with cnt > 0 (candidates to enter C)
    f1 >= f2 : two largest f among C (0 when missing)
    """

    def __init__(self, inst):
        self.inst = inst
        n = inst.n
        self.inC = [False] * (n + 1)
        self.parent = [0] * (n + 1)
        self.children = [set() for _ in range(n + 1)]
        self.cnt = [0] * (n + 1)
        self.frontier = set()
        self.size = 0
        self.splendor = 0
        self.sum_a = 0
        self.f1 = 0
        self.f2 = 0
        self._insert(inst.p, 0)

    def copy(self):
        s = Solution.__new__(Solution)
        s.inst = self.inst
        s.inC = self.inC[:]
        s.parent = self.parent[:]
        s.children = [set(c) for c in self.children]
        s.cnt = self.cnt[:]
        s.frontier = set(self.frontier)
        s.size = self.size
        s.splendor = self.splendor
        s.sum_a = self.sum_a
        s.f1 = self.f1
        s.f2 = self.f2
        return s

    def members(self):
        return [i for i in range(1, self.inst.n + 1) if self.inC[i]]

    def water(self):
        """Worst-case water: normal water plus the two largest f in C."""
        return self.sum_a + self.f1 + self.f2

    def extra_water(self, j):
        """Increase of worst-case water if j enters C."""
        fj = self.inst.f[j]
        if fj > self.f1:
            top2 = fj + self.f1
        elif fj > self.f2:
            top2 = self.f1 + fj
        else:
            top2 = self.f1 + self.f2
        return self.inst.a[j] + top2 - (self.f1 + self.f2)

    def fits(self, j):
        return self.water() + self.extra_water(j) <= self.inst.H

    def _insert(self, j, par):
        inst = self.inst
        self.inC[j] = True
        self.parent[j] = par
        if par:
            self.children[par].add(j)
        self.size += 1
        self.splendor += inst.e[j]
        self.sum_a += inst.a[j]
        fj = inst.f[j]
        if fj > self.f1:
            self.f1, self.f2 = fj, self.f1
        elif fj > self.f2:
            self.f2 = fj
        self.frontier.discard(j)
        for k in inst.adj[j]:
            self.cnt[k] += 1
            if not self.inC[k]:
                self.frontier.add(k)

    def add(self, j):
        """Insert frontier sector j, hanging it on any neighbor in C."""
        par = next(k for k in self.inst.adj[j] if self.inC[k])
        self._insert(j, par)

    def remove_subtree(self, i):
        """Remove i and every sector hanging below it in the parent tree."""
        inst = self.inst
        stack = [i]
        removed = []
        while stack:
            u = stack.pop()
            removed.append(u)
            stack.extend(self.children[u])
        par = self.parent[i]
        if par:
            self.children[par].discard(i)
        for u in removed:
            self.inC[u] = False
            self.children[u] = set()
            self.parent[u] = 0
            self.size -= 1
            self.splendor -= inst.e[u]
            self.sum_a -= inst.a[u]
            for k in inst.adj[u]:
                self.cnt[k] -= 1
        # frontier and top-2 f are rebuilt locally
        for u in removed:
            if self.cnt[u] > 0:
                self.frontier.add(u)
            for k in inst.adj[u]:
                if not self.inC[k] and self.cnt[k] == 0:
                    self.frontier.discard(k)
        self._recompute_top2()
        return removed

    def _recompute_top2(self):
        f = self.inst.f
        f1 = f2 = 0
        for i in range(1, self.inst.n + 1):
            if self.inC[i]:
                fi = f[i]
                if fi > f1:
                    f1, f2 = fi, f1
                elif fi > f2:
                    f2 = fi
        self.f1, self.f2 = f1, f2

    def is_valid(self):
        """Full check from scratch: palace, connectivity, every |F| <= 2."""
        inst = self.inst
        C = self.members()
        if not self.inC[inst.p]:
            return False
        seen = {inst.p}
        stack = [inst.p]
        while stack:
            u = stack.pop()
            for k in inst.adj[u]:
                if self.inC[k] and k not in seen:
                    seen.add(k)
                    stack.append(k)
        if len(seen) != len(C):
            return False
        fs = sorted((inst.f[i] for i in C), reverse=True)
        return sum(inst.a[i] for i in C) + sum(fs[:2]) <= inst.H


# ---------------------------------------------------------------- phases

def greedy_construct(sol, rng, alpha, record=False):
    """Add frontier sectors by ratio e_j / extra water until none fits.

    alpha = 0 is pure greedy; otherwise pick at random from the RCL
    {j : ratio_j >= best - alpha * (best - worst)}.
    """
    e = sol.inst.e
    H = sol.inst.H
    added = []
    while True:
        w = sol.water()
        cands = []
        for j in sol.frontier:
            dw = sol.extra_water(j)
            if w + dw <= H:
                ratio = math.inf if dw == 0 else e[j] / dw
                cands.append((ratio, j))
        if not cands:
            return added if record else sol
        if alpha <= 0:
            j = max(cands)[1]
        else:
            best = max(c[0] for c in cands)
            worst = min(c[0] for c in cands)
            if math.isinf(best):
                rcl = [j for r, j in cands if math.isinf(r)]
            else:
                thr = best - alpha * (best - worst)
                rcl = [j for r, j in cands if r >= thr]
            j = rng.choice(sorted(rcl))
        sol.add(j)
        added.append(j)


def swap_move(sol, rng):
    """Remove one leaf i (p excluded), insert the best j with e_j > e_i that
    fits and stays connected. First leaf (random order) with a move wins."""
    inst = sol.inst
    e, f = inst.e, inst.f
    leaves = [i for i in sol.members()
              if i != inst.p and not sol.children[i]]
    rng.shuffle(leaves)
    for i in leaves:
        # water of C \ {i}: recompute top-2 f without i
        fs = sorted((f[k] for k in sol.members() if k != i), reverse=True)
        sum_a = sol.sum_a - inst.a[i]
        top = fs[:2] + [0] * (2 - len(fs[:2]))
        nbr_i = set(inst.adj[i])
        best_j = None
        for j in sol.frontier:
            if e[j] <= e[i] or (best_j is not None and e[j] <= e[best_j]):
                continue
            if sol.cnt[j] - (1 if j in nbr_i else 0) <= 0:
                continue  # only connected through i
            fj = f[j]
            t2 = (fj + top[0] if fj > top[0] else
                  top[0] + fj if fj > top[1] else top[0] + top[1])
            if sum_a + inst.a[j] + t2 <= inst.H:
                best_j = j
        if best_j is not None:
            sol.remove_subtree(i)  # i is a leaf: removes only i
            sol.add(best_j)
            return True
    return False


def refill_move(sol, rng):
    """Remove one leaf i (p excluded) and refill C greedily (alpha 0).
    Keep the change if the splendor increases, otherwise undo it.
    First improving leaf (random order) wins."""
    leaves = [i for i in sol.members()
              if i != sol.inst.p and not sol.children[i]]
    rng.shuffle(leaves)
    for i in leaves:
        old = sol.splendor
        par = sol.parent[i]
        sol.remove_subtree(i)  # i is a leaf: removes only i
        added = greedy_construct(sol, rng, 0.0, record=True)
        if sol.splendor > old:
            return True
        for j in reversed(added):  # undo: each j is a leaf when removed
            sol.remove_subtree(j)
        sol._insert(i, par)
    return False


def local_search(sol, rng, refill=False):
    """Alternate 'add' (greedy fill) and 'swap' until no swap improves.
    With refill=True, also try 'refill' moves when swap is exhausted."""
    greedy_construct(sol, rng, 0.0)
    while True:
        while swap_move(sol, rng):
            greedy_construct(sol, rng, 0.0)
        if not (refill and refill_move(sol, rng)):
            return sol


def destroy(sol, rng, beta, mode="leaves"):
    """Destroy part of C, keeping it connected and with the palace.

    mode "leaves"  : remove exactly k = ceil(beta * (|C| - 1)) sectors, one
                     random leaf of the parent tree at a a time (a leaf never
                     disconnects C; its parent may become a new leaf).
    mode "subtree" : pick k random sectors and remove each with its whole
                     subtree. Removes far more than k when the tree is deep.
    mode "budget"  : remove random sectors with their subtrees until at
                     least k sectors are gone (may overshoot by one subtree).
    """
    others = [i for i in sol.members() if i != sol.inst.p]
    k = min(len(others), math.ceil(beta * len(others)))
    if mode == "budget":
        n0 = sol.size
        while n0 - sol.size < k:
            i = rng.choice(others)
            if sol.inC[i]:
                sol.remove_subtree(i)
        return sol
    if mode == "subtree":
        for i in rng.sample(others, k):
            if sol.inC[i]:  # may already be gone with an ancestor's subtree
                sol.remove_subtree(i)
        return sol
    leaves = [i for i in others if not sol.children[i]]
    for _ in range(k):
        i = leaves.pop(rng.randrange(len(leaves)))
        par = sol.parent[i]
        sol.remove_subtree(i)  # i is a leaf: removes only i
        if par != sol.inst.p and not sol.children[par]:
            leaves.append(par)
    return sol


# ---------------------------------------------------------------- IGA

def iterated_greedy(inst, alpha, beta, max_non_improving, max_time, seed,
                    use_local_search=True, destroy_mode="leaves",
                    trace=None, refill=False, alpha_end=None,
                    beta_max=None, beta_step=200):
    """alpha_end: if set, alpha moves linearly from alpha to alpha_end over
    max_time. beta_max: if set, beta doubles every beta_step iterations
    without improving the best solution, up to beta_max, and returns to
    beta after an improvement. Both off by default (fixed alpha, beta)."""
    rng = random.Random(seed)
    start = time.perf_counter()

    cur = greedy_construct(Solution(inst), rng, 0.0)
    initial = cur.splendor
    if use_local_search:
        local_search(cur, rng, refill)
    best = cur.copy()
    best_time = time.perf_counter() - start

    it = 0
    non_improving = 0
    while (non_improving < max_non_improving
           and time.perf_counter() - start < max_time):
        it += 1
        b = beta
        if beta_max is not None:
            b = min(beta_max, beta * 2 ** (non_improving // beta_step))
        a = alpha
        if alpha_end is not None:
            frac = min(1.0, (time.perf_counter() - start) / max_time)
            a = alpha + (alpha_end - alpha) * frac
        new = destroy(cur.copy(), rng, b, destroy_mode)
        greedy_construct(new, rng, a)
        if use_local_search:
            local_search(new, rng, refill)
        if new.splendor > best.splendor:
            best = new.copy()
            best_time = time.perf_counter() - start
            non_improving = 0
        else:
            non_improving += 1
        if new.splendor >= cur.splendor:
            cur = new
        if trace is not None:
            trace.append((it, time.perf_counter() - start, new.splendor,
                          cur.splendor, best.splendor))

    stats = {
        "SI": initial,
        "SF": best.splendor,
        "iterations": it,
        "time": time.perf_counter() - start,
        "time_best": best_time,
    }
    return best, stats


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(
        description="IGA for JIFC. Instance from stdin, best solution to "
                    "stdout and to OUTPUT.")
    ap.add_argument("output", help="file to write the best solution")
    ap.add_argument("--alpha", type=float, default=0.7,
                    help="RCL width in reconstruction, in [0,1] (0.7)")
    ap.add_argument("--beta", type=float, default=0.05,
                    help="fraction of C destroyed per iteration (0.05)")
    ap.add_argument("--max-non-improving", type=int, default=1000,
                    help="stop after N iterations without improving (1000)")
    ap.add_argument("--max-time", type=float, default=60.0,
                    help="time limit in seconds (60)")
    ap.add_argument("--seed", type=int, default=125,
                    help="random seed (125)")
    ap.add_argument("--no-local-search", action="store_true",
                    help="disable add/swap local search")
    ap.add_argument("--destroy", choices=["leaves", "budget", "subtree"],
                    default="budget",
                    help="destruction mode (budget)")
    ap.add_argument("--refill", action=argparse.BooleanOptionalAction,
                    default=True,
                    help="use the refill move in the local search (on)")
    ap.add_argument("--alpha-end", type=float, default=None,
                    help="if set, alpha goes linearly to this value over "
                         "max-time (off)")
    ap.add_argument("--beta-max", type=float, default=None,
                    help="if set, beta doubles every --beta-step "
                         "non-improving iterations up to this value (off)")
    ap.add_argument("--beta-step", type=int, default=200,
                    help="non-improving iterations per beta doubling (200)")
    ap.add_argument("--trace", default="",
                    help="CSV file for per-iteration values (optional)")
    args = ap.parse_args()

    inst = read_instance(sys.stdin)
    trace = [] if args.trace else None
    best, st = iterated_greedy(inst, args.alpha, args.beta,
                               args.max_non_improving, args.max_time,
                               args.seed, not args.no_local_search,
                               args.destroy, trace, args.refill,
                               args.alpha_end, args.beta_max, args.beta_step)
    if args.trace:
        with open(args.trace, "w") as fh:
            fh.write("iteration,time,new,current,best\n")
            for row in trace:
                fh.write("%d,%.4f,%d,%d,%d\n" % row)
    assert best.is_valid(), "invalid final solution"

    line = " ".join(map(str, best.members()))
    with open(args.output, "w") as fh:
        fh.write(line + "\n")
    print(line)
    print(f"SI {st['SI']} SF {st['SF']} water {best.water()}/{inst.H} "
          f"size {best.size} iterations {st['iterations']} "
          f"time {st['time']:.2f} time_best {st['time_best']:.2f} "
          f"seed {args.seed} alpha {args.alpha} beta {args.beta} "
          f"destroy {args.destroy} refill {int(args.refill)} "
          f"alpha_end {args.alpha_end} beta_max {args.beta_max} "
          f"beta_step {args.beta_step}",
          file=sys.stderr)


if __name__ == "__main__":
    main()
