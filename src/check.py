#!/usr/bin/env python3
"""Independent checker for a JIFC solution (shares no code with iga.py).

Checks: palace in C, C connected (BFS on gates restricted to C), and the
water rule by brute force over every F subset of C with |F| <= 2.

Usage: python3 src/check.py instance.dat solution.sol
Prints one JSON line: valid, splendor, water, H, size.
"""

import itertools
import json
import sys
from collections import deque


def main():
    inst_path, sol_path = sys.argv[1], sys.argv[2]
    tok = open(inst_path).read().split()
    n, m, p, H = map(int, tok[:4])
    e, a, f = {}, {}, {}
    k = 4
    for i in range(1, n + 1):
        e[i], a[i], f[i] = int(tok[k]), int(tok[k + 1]), int(tok[k + 2])
        k += 3
    adj = {i: set() for i in range(1, n + 1)}
    for _ in range(m):
        i, j = int(tok[k]), int(tok[k + 1])
        k += 2
        adj[i].add(j)
        adj[j].add(i)
    C = sorted({int(t) for t in open(sol_path).read().split()})
    Cs = set(C)
    ok_ids = all(1 <= i <= n for i in C)
    ok_palace = p in Cs
    seen = set()
    if ok_palace:
        seen = {p}
        q = deque([p])
        while q:
            u = q.popleft()
            for v in adj[u]:
                if v in Cs and v not in seen:
                    seen.add(v)
                    q.append(v)
    ok_conn = seen == Cs
    base = sum(a[i] for i in C)
    worst = base
    for r in (1, 2):
        for F in itertools.combinations(C, r):
            worst = max(worst, base + sum(f[i] for i in F))
    print(json.dumps({
        "valid": ok_ids and ok_palace and ok_conn and worst <= H,
        "palace": ok_palace, "connected": ok_conn,
        "splendor": sum(e[i] for i in C), "water": worst, "H": H,
        "size": len(C)}))


if __name__ == "__main__":
    main()
