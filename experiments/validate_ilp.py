#!/usr/bin/env python3
"""Validate src/ilp.py on small random instances.

For each instance, compares the optimum of the compact model, the literal
pair model (constraint (3) of the report), the compact model with the
optional strengthenings (--bigm tight --neighbor-cuts) and brute force over
all subsets.
Seed 125 (fixed). Usage: python3 experiments/validate_ilp.py [count]
"""

import io
import itertools
import os
import random
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "src")


def random_instance(rng, n):
    # random connected graph: random tree plus extra edges
    edges = {(rng.randrange(1, i), i) for i in range(2, n + 1)}
    for _ in range(rng.randrange(0, n)):
        i, j = rng.sample(range(1, n + 1), 2)
        edges.add((min(i, j), max(i, j)))
    e = [rng.randint(1, 20) for _ in range(n)]
    a = [rng.randint(0, 6) for _ in range(n)]
    f = [rng.randint(0, 8) for _ in range(n)]
    H = rng.randint(5, sum(a) + 10)
    lines = [f"{n} {len(edges)} 1 {H}"]
    lines += [f"{e[i]} {a[i]} {f[i]}" for i in range(n)]
    lines += [f"{i} {j}" for i, j in sorted(edges)]
    return "\n".join(lines) + "\n", n, edges, e, a, f, H


def brute(n, edges, e, a, f, H):
    adj = {i: set() for i in range(1, n + 1)}
    for i, j in edges:
        adj[i].add(j)
        adj[j].add(i)
    best = None
    others = list(range(2, n + 1))
    for r in range(len(others) + 1):
        for S in itertools.combinations(others, r):
            C = {1, *S}
            seen, st = {1}, [1]
            while st:
                u = st.pop()
                for v in adj[u] & C:
                    if v not in seen:
                        seen.add(v)
                        st.append(v)
            if seen != C:
                continue
            top = sorted((f[i - 1] for i in C), reverse=True)[:2]
            if sum(a[i - 1] for i in C) + sum(top) > H:
                continue
            val = sum(e[i - 1] for i in C)
            best = val if best is None else max(best, val)
    return best   # None: even {palace} infeasible


def ilp(text, water, extra=()):
    with tempfile.NamedTemporaryFile("r", suffix=".sol") as out:
        r = subprocess.run([sys.executable, os.path.join(SRC, "ilp.py"),
                            out.name, "--water", water, *extra],
                           input=text, capture_output=True, text=True,
                           check=True)
        import json
        return json.loads(r.stderr.strip().splitlines()[-1])


def main():
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    rng = random.Random(125)
    bad = 0
    for t in range(count):
        n = rng.randint(1, 11)
        text, n, edges, e, a, f, H = random_instance(rng, n)
        bf = brute(n, edges, e, a, f, H)
        c = ilp(text, "compact")
        p = ilp(text, "pairs")
        s = ilp(text, "compact", ("--bigm", "tight", "--neighbor-cuts"))
        oc = c["obj"] if c["status"] == "Optimal" else None
        op = p["obj"] if p["status"] == "Optimal" else None
        os_ = s["obj"] if s["status"] == "Optimal" else None
        if not (oc == op == os_ == bf):
            bad += 1
            print(f"MISMATCH t={t} n={n} brute={bf} compact={oc} "
                  f"pairs={op} strengthened={os_}\n{text}")
    print(f"{count} instances, {bad} mismatches")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
