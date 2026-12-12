#!/usr/bin/env python3
"""Instrument src/iga.py (monkeypatch, no edits) and dump traces as JSON.

  toy  : small generated instance, every insert/remove with full state
  real : per-iteration splendor on jifc01 and jifc04 (iga's own trace list)

Both runs use the program defaults (destroy "budget", refill on, seed 125).
The toy run uses a larger beta than the default, so that each iteration
removes more than one sector of the small instance (see TOY below).

Usage (from the repo root):
  python3 -I papers/explicacao-src/trace_iga.py . papers/explicacao-src/trace.json
"""
import io
import json
import math
import os
import random
import sys
import time

repo, out = sys.argv[1], sys.argv[2]
sys.path.insert(0, os.path.join(repo, "src"))
import iga  # noqa: E402

ORIG = {k: getattr(iga, k) for k in
        ("greedy_construct", "swap_move", "refill_move", "local_search",
         "destroy")}
ORIG_ADD = iga.Solution.add
ORIG_REM = iga.Solution.remove_subtree

SEED = 125
DESTROY = "budget"
REFILL = True
# toy run: alpha is the program default; beta 0.2 instead of 0.05 because
# |C| is about 10 here, so k = ceil(0.2 * 9) = 2 sectors per destruction
TOY = {"alpha": 0.7, "beta": 0.2, "mni": 8, "seed": SEED}
# real runs: all program defaults
REAL = {"alpha": 0.7, "beta": 0.05, "mni": 1000, "max_time": 60.0,
        "seed": SEED}


# ---------------------------------------------------------------- toy instance

def make_toy(seed=27, frac=0.6):
    rng = random.Random(seed)
    cols, rows = 5, 4
    n = cols * rows
    pos, idx = {}, {}
    k = 1
    for r in range(rows):
        for c in range(cols):
            idx[(r, c)] = k
            pos[k] = (c + rng.uniform(-0.18, 0.18), r + rng.uniform(-0.18, 0.18))
            k += 1
    edges = set()
    for r in range(rows):
        for c in range(cols):
            u = idx[(r, c)]
            if c + 1 < cols and rng.random() < 0.8:
                edges.add((u, idx[(r, c + 1)]))
            if r + 1 < rows and rng.random() < 0.8:
                edges.add((u, idx[(r + 1, c)]))
            if r + 1 < rows and c + 1 < cols and rng.random() < 0.15:
                edges.add((u, idx[(r + 1, c + 1)]))
    # connect any isolated component to the grid neighbor
    adj = {i: set() for i in range(1, n + 1)}
    for u, v in edges:
        adj[u].add(v)
        adj[v].add(u)
    seen, st = {1}, [1]
    while st:
        u = st.pop()
        for v in adj[u]:
            if v not in seen:
                seen.add(v)
                st.append(v)
    for r in range(rows):
        for c in range(cols):
            u = idx[(r, c)]
            if u not in seen:
                v = idx[(r, c - 1)] if c else idx[(r - 1, c)]
                edges.add((min(u, v), max(u, v)))
                adj[u].add(v)
                adj[v].add(u)
                seen.add(u)
    e = {i: rng.randint(2, 20) for i in range(1, n + 1)}
    a = {i: rng.randint(2, 8) for i in range(1, n + 1)}
    f = {i: rng.randint(0, 12) for i in range(1, n + 1)}
    e[1], f[1] = 0, 0
    H = int(sum(a.values()) * frac)
    lines = [f"{n} {len(edges)} 1 {H}"]
    lines += [f"{e[i]} {a[i]} {f[i]}" for i in range(1, n + 1)]
    lines += [f"{u} {v}" for u, v in sorted(edges)]
    return "\n".join(lines) + "\n", pos


def state(sol):
    return {
        "C": sol.members(),
        "parent": {i: sol.parent[i] for i in sol.members() if sol.parent[i]},
        "frontier": sorted(sol.frontier),
        "cnt": sol.cnt[1:],
        "sum_a": sol.sum_a, "f1": sol.f1, "f2": sol.f2,
        "splendor": sol.splendor, "water": sol.water(),
    }


def trace_toy(text, alpha, beta, mni, seed):
    inst = iga.read_instance(io.StringIO(text))
    ev = []
    # phase: init | ls | add | swap | destroy | rebuild | refill
    ctx = {"phase": "init", "alpha": 0.0, "iter": 0, "k": 0,
           "tries": None, "undo_left": 0}

    def cands(sol):
        w = sol.water()
        res = []
        for j in sorted(sol.frontier):
            dw = sol.extra_water(j)
            fit = w + dw <= inst.H
            r = (math.inf if dw == 0 else inst.e[j] / dw)
            res.append({"j": j, "dw": dw, "fits": fit,
                        "ratio": None if math.isinf(r) else round(r, 3)})
        ok = [c for c in res if c["fits"]]
        thr = None
        if ok and ctx["alpha"] > 0:
            rs = [math.inf if c["ratio"] is None else c["ratio"] for c in ok]
            b, wst = max(rs), min(rs)
            if not math.isinf(b):
                thr = round(b - ctx["alpha"] * (b - wst), 3)
        return res, thr

    def add(self, j):
        if ctx["phase"] == "refill":
            return ORIG_ADD(self, j)  # summarized in the refill event
        if ctx["phase"] in ("init", "rebuild", "add"):
            cs, thr = cands(self)
        else:
            cs, thr = None, None
        ORIG_ADD(self, j)
        ev.append({"t": "add", "j": j, "phase": ctx["phase"],
                   "alpha": ctx["alpha"], "iter": ctx["iter"], "cands": cs,
                   "thr": thr, "s": state(self)})

    def rem(self, i):
        if ctx["phase"] == "refill":
            if ctx["undo_left"] > 0:  # undo of a refill try
                ctx["undo_left"] -= 1
                return ORIG_REM(self, i)
            old = self.splendor
            r = ORIG_REM(self, i)  # a new try: leaf i leaves
            ctx["tries"].append({"i": i, "old": old, "s_rm": state(self)})
            return r
        r = ORIG_REM(self, i)
        ev.append({"t": "remove", "i": i, "removed": r, "phase": ctx["phase"],
                   "iter": ctx["iter"], "k": ctx["k"], "s": state(self)})
        return r

    def greedy(sol, rng, alpha, record=False):
        if ctx["phase"] == "refill":
            added = ORIG["greedy_construct"](sol, rng, alpha, record)
            t = ctx["tries"][-1]
            t.update(added=list(added), new=sol.splendor,
                     kept=sol.splendor > t["old"], s_fill=state(sol))
            if not t["kept"]:
                ctx["undo_left"] = len(added)
            return added
        old = dict(ctx)
        if ctx["phase"] == "ls":
            ctx["phase"] = "add"
        elif ctx["phase"] == "destroy":
            ctx["phase"] = "rebuild"
        ctx["alpha"] = alpha
        r = ORIG["greedy_construct"](sol, rng, alpha, record)
        cs, _ = cands(sol)
        ev.append({"t": "stop", "phase": ctx["phase"], "iter": ctx["iter"],
                   "cands": cs, "s": state(sol)})
        ctx.update(phase=old["phase"] if old["phase"] != "destroy" else "rebuilt",
                   alpha=old["alpha"])
        return r

    def swap(sol, rng):
        ctx["phase"] = "swap"
        r = ORIG["swap_move"](sol, rng)
        ev.append({"t": "swap_done", "ok": r, "iter": ctx["iter"],
                   "s": state(sol)})
        ctx["phase"] = "ls"
        return r

    def refill(sol, rng):
        ctx["phase"] = "refill"
        ctx["tries"], ctx["undo_left"] = [], 0
        r = ORIG["refill_move"](sol, rng)
        tries = ctx["tries"]
        assert ctx["undo_left"] == 0
        assert r == bool(tries and tries[-1]["kept"])
        assert all(not t["kept"] for t in tries[:-1])
        for t in tries if not r else tries[:-1]:
            del t["s_rm"]  # undone tries are drawn after the fill only
        ev.append({"t": "refill", "ok": r, "iter": ctx["iter"],
                   "tries": tries, "s": state(sol)})
        ctx["phase"] = "ls"
        return r

    def ls(sol, rng, refill=False):
        ctx["phase"] = "ls"
        ev.append({"t": "ls_start", "iter": ctx["iter"], "s": state(sol)})
        r = ORIG["local_search"](sol, rng, refill)
        ev.append({"t": "ls_end", "iter": ctx["iter"], "s": state(sol)})
        return r

    def destroy(sol, rng, b, mode="leaves"):
        ctx["iter"] += 1
        others = sol.size - 1
        ctx["k"] = min(others, math.ceil(b * others))
        ev.append({"t": "iter_start", "iter": ctx["iter"], "k": ctx["k"],
                   "mode": mode, "s": state(sol)})
        ctx["phase"] = "destroy"
        return ORIG["destroy"](sol, rng, b, mode)

    iga.Solution.add, iga.Solution.remove_subtree = add, rem
    iga.greedy_construct, iga.swap_move = greedy, swap
    iga.refill_move, iga.local_search, iga.destroy = refill, ls, destroy
    ev.append({"t": "start", "s": None})
    try:
        best, st = iga.iterated_greedy(inst, alpha, beta, mni, 30, seed,
                                       True, DESTROY, None, REFILL)
    finally:
        restore()
    return inst, ev, best, st


def restore():
    iga.Solution.add, iga.Solution.remove_subtree = ORIG_ADD, ORIG_REM
    for k, v in ORIG.items():
        setattr(iga, k, v)


# ---------------------------------------------------------------- real runs

def trace_real(path, alpha, beta, mni, max_time, seed):
    with open(path) as fh:
        inst = iga.read_instance(fh)
    first = []
    t0 = [None]

    def ls(sol, rng, refill=False):  # only to time the initial solution
        r = ORIG["local_search"](sol, rng, refill)
        if not first:
            first.append((time.perf_counter() - t0[0], sol.splendor))
        return r

    iga.local_search = ls
    rows = []
    t0[0] = time.perf_counter()
    try:
        best, st = iga.iterated_greedy(inst, alpha, beta, mni, max_time, seed,
                                       True, DESTROY, rows, REFILL)
    finally:
        restore()
    t, s = first[0]
    traj = [{"it": 0, "t": round(t, 3), "new": s, "cur": s, "best": s}]
    for it, tt, new, cur, bst in rows:
        traj.append({"it": it, "t": round(tt, 3), "new": new, "cur": cur,
                     "best": bst})
    assert traj[-1]["best"] == st["SF"], (traj[-1]["best"], st["SF"])
    assert best.is_valid()
    return {"SI": st["SI"], "SF": st["SF"], "iterations": st["iterations"],
            "time": round(st["time"], 2), "traj": traj}


def read_bkv(name):
    with open(os.path.join(repo, "data", "bkv.csv")) as fh:
        head = fh.readline().strip().split(",")
        for line in fh:
            row = dict(zip(head, line.strip().split(",")))
            if row[head[0]] == name:
                return int(row[head[-1]])
    raise SystemExit("no BKV for " + name)


if __name__ == "__main__":
    text, pos = make_toy(27, 0.6)
    inst, ev, best, st = trace_toy(text, TOY["alpha"], TOY["beta"],
                                   TOY["mni"], TOY["seed"])
    nref = sum(1 for e in ev if e["t"] == "refill")
    nrok = sum(1 for e in ev if e["t"] == "refill" and e["ok"])
    print("toy SI", st["SI"], "SF", st["SF"], "iters", st["iterations"],
          "events", len(ev), "refill calls", nref, "kept", nrok,
          file=sys.stderr)
    toy = {
        "text": text, "seed": TOY["seed"], "alpha": TOY["alpha"],
        "beta": TOY["beta"], "mni": TOY["mni"], "destroy": DESTROY,
        "refill": REFILL,
        "n": inst.n, "H": inst.H, "p": inst.p,
        "e": inst.e[1:], "a": inst.a[1:], "f": inst.f[1:],
        "edges": [[int(x) for x in ln.split()]
                  for ln in text.strip().split("\n")[1 + inst.n:]],
        "pos": {str(k): v for k, v in pos.items()},
        "events": ev, "SI": st["SI"], "SF": st["SF"], "best": best.members(),
    }
    real = {}
    if os.environ.get("TOY_ONLY") != "1":
        for name in ("jifc01", "jifc04"):
            r = trace_real(os.path.join(repo, "instances", name + ".dat"),
                           REAL["alpha"], REAL["beta"], REAL["mni"],
                           REAL["max_time"], REAL["seed"])
            r["BKV"] = read_bkv(name)
            real[name] = r
            print(name, r["SI"], r["SF"], r["iterations"], r["time"],
                  file=sys.stderr)
    params = dict(REAL, destroy=DESTROY, refill=REFILL)
    with open(out, "w") as fh:
        json.dump({"toy": toy, "real": real, "params": params,
                   "generated": time.strftime("%Y-%m-%d %H:%M")}, fh)
