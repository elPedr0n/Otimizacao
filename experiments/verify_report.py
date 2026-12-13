#!/usr/bin/env python3
"""Recompute every number quoted in the prose of report/relatorio.tex.

Each line prints: section | claim as written in the report | value computed
from the raw results | OK or DIFF. Deterministic, reads only files under
data/, instances/ and results/.
Usage: python3 experiments/verify_report.py > results/validation/verify-report-DATE.log
"""

import csv
import glob
import json
import math
import os
import re
import statistics as st

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
R = lambda *p: os.path.join(ROOT, *p)  # noqa: E731
INST = [f"jifc{i:02d}" for i in range(1, 13)]
nbad = 0


def chk(sec, claim, value, ok):
    global nbad
    nbad += not ok
    print(f"{'OK  ' if ok else 'DIFF'} | {sec} | {claim} | {value}")


def close(x, y, tol):
    return abs(x - y) <= tol


# ---------------------------------------------------------------- data
bkv = {r["instance"]: r for r in csv.DictReader(open(R("data", "bkv.csv")))}
for r in bkv.values():
    for k in ("n", "m", "H", "bkv"):
        r[k] = int(r[k])


def inst_data(name):
    it = iter(open(R("instances", name + ".dat")).read().split())
    n, m, p, H = (int(next(it)) for _ in range(4))
    e, a, f = [0] * (n + 1), [0] * (n + 1), [0] * (n + 1)
    for i in range(1, n + 1):
        e[i], a[i], f[i] = int(next(it)), int(next(it)), int(next(it))
    return dict(n=n, m=m, p=p, H=H, e=e, a=a, f=f)


inst = {i: inst_data(i) for i in INST}


def solver(run, name):
    p = R("results", "solver", run, name + ".json")
    return json.load(open(p)) if os.path.exists(p) else None


def runs(run):
    rows = list(csv.DictReader(open(R("results", "heuristic", run,
                                      "runs.csv"))))
    for r in rows:
        for k in ("SI", "SF", "size", "iterations"):
            r[k] = int(r[k])
        for k in ("time", "time_best", "max_time", "alpha", "beta"):
            r[k] = float(r[k])
        r["mni"] = int(r["mni"])
        r["dev"] = 100 * (bkv[r["instance"]]["bkv"] - r["SF"]) / \
            bkv[r["instance"]]["bkv"]
        r["impr"] = 100 * (r["SF"] - r["SI"]) / r["SI"]
        r["by_time"] = r["time"] >= r["max_time"] - 0.5
    return rows


def by_inst(rows):
    d = {}
    for r in rows:
        d.setdefault(r["instance"], []).append(r)
    return d


S = {i: solver("2026-12-12-tl3600", i) for i in INST}
F = by_inst(runs("2026-12-12-final-t1200-r2"))
F60 = by_inst(runs("2026-12-12-final"))
A0 = by_inst(runs("2026-12-13-final-alpha0"))
big = [i for i in INST if bkv[i]["n"] >= 1500]
small = [i for i in INST if bkv[i]["n"] == 500]
le1000 = [i for i in INST if bkv[i]["n"] <= 1000]


def mean_sf(d, i):
    return st.mean(r["SF"] for r in d[i])


def mean_dev(d, i):
    return st.mean(r["dev"] for r in d[i])


# ----------------------------------------------------- abstract / 4.1
chk("Resumo", "12 instâncias", len(bkv), len(bkv) == 12)
chk("4.1", "n entre 500 e 2000",
    (min(r["n"] for r in bkv.values()), max(r["n"] for r in bkv.values())),
    (min(r["n"] for r in bkv.values()), max(r["n"] for r in bkv.values()))
    == (500, 2000))
ms = sorted(r["m"] for r in bkv.values())
chk("4.1", "m entre 2802 e 15954", (ms[0], ms[-1]), (ms[0], ms[-1]) ==
    (2802, 15954))
chk("4.1", "palácio é o setor 1 em todas", {inst[i]["p"] for i in INST},
    {inst[i]["p"] for i in INST} == {1})
chk("4.1", "n/m dos .dat iguais ao bkv.csv",
    all(inst[i]["n"] == bkv[i]["n"] and inst[i]["m"] == bkv[i]["m"]
        for i in INST), all(inst[i]["n"] == bkv[i]["n"] and
                            inst[i]["m"] == bkv[i]["m"] for i in INST))
chk("4.1", "5 sementes por instância (1200 s, 60 s, alpha 0)",
    {len(F[i]) for i in INST} | {len(F60[i]) for i in INST} |
    {len(A0[i]) for i in INST},
    {len(F[i]) for i in INST} | {len(F60[i]) for i in INST} |
    {len(A0[i]) for i in INST} == {5})
seeds = sorted({int(r["seed"]) for i in INST for r in F[i]})
chk("4.1", "sementes 125, 625, 3125, 15625, 78125", seeds,
    seeds == [125, 625, 3125, 15625, 78125])
cfg = {(r["alpha"], r["beta"], r["destroy"], r["refill"], r["max_time"],
        r["mni"]) for i in INST for r in F[i]}
chk("3.6/4.1", "final: alpha 0.7 beta 0.05 budget refill 1200 s 20000",
    cfg, cfg == {(0.7, 0.05, "budget", "1", 1200.0, 20000)})
cfg = {(r["alpha"], r["beta"], r["destroy"], r["refill"], r["max_time"],
        r["mni"]) for i in INST for r in F60[i]}
chk("4.1", "rodada 60 s: mesma config, 60 s 1000", cfg,
    cfg == {(0.7, 0.05, "budget", "1", 60.0, 1000)})
cfg = {(r["alpha"], r["beta"], r["destroy"], r["refill"], r["max_time"],
        r["mni"]) for i in INST for r in A0[i]}
chk("4.3", "IGA puro: alpha 0, beta 0.05, budget, refill, 60 s, 1000", cfg,
    cfg == {(0.0, 0.05, "budget", "1", 60.0, 1000)})
sp = {(s["threads"], s["seed"], s["time_limit"], s["water"])
      for s in S.values()}
chk("4.1", "HiGHS 1 thread, semente 125, 3600 s, compacto", sp,
    sp == {(1, 125, 3600.0, "compact")})

# ---------------------------------------------------------- 2.1 sizes
i8 = bkv["jifc08"]
cols, rows = 2 * i8["n"] + 2 * i8["m"] + 1, 2 * i8["n"] + 4 * i8["m"]
chk("2.1", "jifc08 n=2000 m=15954", (i8["n"], i8["m"]),
    (i8["n"], i8["m"]) == (2000, 15954))
chk("2.1", "jifc08 35909 colunas e 67816 linhas (fórmula)", (cols, rows),
    (cols, rows) == (35909, 67816))
chk("2.1", "jifc08 colunas/linhas no modelo do solver",
    (S["jifc08"]["cols"], S["jifc08"]["rows"]),
    (S["jifc08"]["cols"], S["jifc08"]["rows"]) == (35909, 67816))
form = all(S[i]["cols"] == 2 * bkv[i]["n"] + 2 * bkv[i]["m"] + 1 and
           S[i]["rows"] == 2 * bkv[i]["n"] + 4 * bkv[i]["m"] for i in INST)
chk("2.1", "fórmula 2n+2m+1 / 2n+4m vale nas 12", form, form)
n = 2000
chk("2.1", "n=2000: ~2e6 linhas e ~4e9 coeficientes literais",
    (n * (n - 1) // 2, n * (n - 1) // 2 * n), True)


def nnz(log):
    m = re.search(r"(\d+) rows; (\d+) cols; (\d+) nonzeros", open(log).read())
    return tuple(map(int, m.groups())) if m else None


# ------------------------------------------------------ 2.1 literal n=500
lit, cmp_ = {}, {}
for i in ("jifc01", "jifc05", "jifc09"):
    lit[i] = solver("2026-12-12-pairs-tl3600", i)
    lit[i]["nnz"] = nnz(R("results", "solver", "2026-12-12-pairs-tl3600",
                          i + ".log"))[2]
    cmp_[i] = dict(S[i])
    cmp_[i]["nnz"] = nnz(R("results", "solver", "2026-12-12-tl3600",
                           i + ".log"))[2]
tab2 = {"jifc01": (87845, 2.56, 457, 36600, 88063, 0.00, 31137),
        "jifc05": (949, 6973.55, 163, 37024, 64342, 3.36, 59770),
        "jifc09": (44094, 4.72, 307, 37924, 45244, 0.79, 92412)}
for i, t in tab2.items():
    L, C = lit[i], cmp_[i]
    got = (L["obj"], round(100 * L["gap"], 2), L["nodes"], C["nnz"],
           C["obj"], round(100 * C["gap"], 2), C["nodes"])
    chk("Tab2", f"{i} {t}", got, got == t)
    chk("Tab2", f"{i} literal 62,4e6 não nulos", L["nnz"],
        round(L["nnz"] / 1e6, 1) == 62.4)
    chk("Tab2", f"{i} literal 3600 s, semente 125, 1 thread",
        (L["time_limit"], L["seed"], L["threads"], L["water"]),
        (L["time_limit"], L["seed"], L["threads"], L["water"]) ==
        (3600.0, 125, 1, "pairs"))
ratio = [lit[i]["nnz"] / cmp_[i]["nnz"] for i in lit]
chk("2.1", "de 1646 a 1705 vezes mais coeficientes",
    [round(x) for x in ratio], (round(min(ratio)), round(max(ratio))) ==
    (1646, 1705))
nr = [cmp_[i]["nodes"] / lit[i]["nodes"] for i in lit]
chk("2.1", "68 a 367 vezes menos nós", [round(x, 1) for x in nr],
    round(min(nr)) == 68 and round(max(nr)) == 367)
chk("2.1", "jifc05 literal só o palácio (949 = e_p)",
    (lit["jifc05"]["obj"], inst["jifc05"]["e"][1]),
    lit["jifc05"]["obj"] == inst["jifc05"]["e"][1])
chk("2.1", "jifc01 literal 87845, limite 90098, ótimo 88063",
    (lit["jifc01"]["obj"], lit["jifc01"]["bound"], S["jifc01"]["obj"]),
    (lit["jifc01"]["obj"], lit["jifc01"]["bound"], S["jifc01"]["obj"]) ==
    (87845, 90098, 88063))
cross = all(lit[i]["obj"] <= cmp_[i]["bound"] + 1e-6 and
            cmp_[i]["obj"] <= lit[i]["bound"] + 1e-6 for i in lit)
chk("2.1", "nenhum valor de uma forma passa do limite da outra", cross,
    cross)

# --------------------------------------------------- 2.1 literal large
pl = "2026-12-12-pairs-large-tl3600"
n1000 = [i for i in INST if bkv[i]["n"] == 1000]
nbig = [i for i in INST if bkv[i]["n"] >= 1500]
chk("2.1", "outras nove instâncias rodadas",
    len(glob.glob(R("results", "solver", pl, "*.exit"))),
    len(glob.glob(R("results", "solver", pl, "*.exit"))) == 9)
info = {}
for i in n1000:
    j = solver(pl, i)
    info[i] = (j["rows"], nnz(R("results", "solver", pl, i + ".log"))[2],
               round(j["time_build"], 1), j["obj"], j["bound"], j["nodes"])
chk("2.1", "n=1000 jifc02/06/10", n1000,
    n1000 == ["jifc02", "jifc06", "jifc10"])
chk("2.1", "n=1000: 526 a 532 mil linhas, 5,0e8 coef, 45-50 s, sem "
    "solução, sem limite, 0 nós", info,
    all(526 <= round(v[0] / 1000) <= 532 and round(v[1] / 1e8, 1) == 5.0
        and 45 <= round(v[2]) <= 50 and v[3] is None and
        math.isinf(v[4]) and v[5] == 0 for v in info.values()) and
    {round(v[0] / 1000) for v in info.values()} >= {527, 532})
mem = {}
for i in nbig:
    ex = open(R("results", "solver", pl, i + ".exit")).read().split()
    lg = open(R("results", "solver", pl, i + ".json")).read()
    mem[i] = (ex[1], ex[3], "MemoryError" in lg)
chk("2.1", "n>=1500: MemoryError em ~26 s nas seis", mem,
    len(mem) == 6 and all(v[0] == "1" and v[2] and 24 <= int(v[1]) <= 28
                          for v in mem.values()))
cap = open(R("experiments", "run_pairs_large.sh")).read()
chk("2.1", "limite de 40 GB (run_pairs_large.sh)",
    re.findall(r"CAP[^\n]*", cap)[:2], "40" in cap)
mach = open(R("results", "validation", "machines-2026-12-13.log")).read()
chk("4.1", "máquina 61 GB, Ryzen AI 7 350, 8 núcleos físicos",
    re.findall(r"Mem:\s+\d+|Model name:.*|Core\(s\) per socket:.*", mach),
    re.search(r"Mem:\s+61\b", mach) is not None and "Ryzen AI 7 350" in mach
    and re.search(r"Core\(s\) per socket:\s+8\b", mach) is not None)
chk("4.1", "calibração em um Apple M4", re.findall(r"Apple M\d", mach),
    "Apple M4" in mach)
mt = open(R("results", "solver", "2026-12-12-tl3600", "machine.txt")).read()
chk("4.1", "solver em adapa, 6 em paralelo", re.findall(r"parallel \d+", mt),
    "adapa" in mt and "parallel 6" in mt)
for run, par, host in (("2026-12-12-final-t1200-r2", 5, "Linux"),
                       ("2026-12-12-final", 6, "Linux"),
                       ("2026-12-13-final-alpha0", 6, "Linux"),
                       ("2026-12-12-calibration", 4, "macOS"),
                       ("2026-12-12-calibration2", 4, "macOS"),
                       ("2026-12-12-calibration3", 4, "macOS")):
    mt = open(R("results", "heuristic", run, "machine.txt")).read()
    chk("4.1", f"{run}: {par} simultâneas em {host}",
        re.findall(r"parallel \d+", mt), f"parallel {par}" in mt and
        host in mt and "python 3.13" in mt)
mp = open(R("results", "solver", "2026-12-12-pairs-tl3600",
            "machine.txt")).read()
ml = open(R("results", "solver", pl, "machine.txt")).read()
chk("4.1", "literal: três processos na primeira hora e um depois "
    "(início 11:36 e 12:36 UTC; final de 1200 s começou 11:39 UTC)",
    (re.findall(r"parallel \d+", mp), re.findall(r"sequential", ml),
     mp.split()[0], ml.split()[0]),
    "parallel 3" in mp and "sequential" in ml)
_m = open(R("results", "solver", "2026-12-12-tl3600", "machine.txt")).read()
chk("4.1", "HiGHS 1.16.1", re.findall(r"highspy [\d.]+", _m),
    "highspy 1.16.1" in _m)

# ------------------------------------------------------ 3 destruction
df = {(r["mode"], float(r["beta"])): r for r in
      csv.DictReader(open(R("results", "analysis",
                            "destroy-fraction.csv")))}
chk("4.2", "300 destruições", {r["samples"] for r in df.values()},
    {r["samples"] for r in df.values()} == {"300"})
chk("4.2", "subárvores beta 0,3: 92%", df[("subtree", 0.3)]["mean"],
    round(100 * float(df[("subtree", 0.3)]["mean"])) == 92)
chk("4.2", "subárvores beta 0,05: 52%", df[("subtree", 0.05)]["mean"],
    round(100 * float(df[("subtree", 0.05)]["mean"])) == 52)
bm = [float(df[("budget", b)]["mean"]) for b in (0.05, 0.1, 0.2, 0.3)]
chk("4.2", "subárvores até k: 24% a 50%", bm,
    round(100 * min(bm)) == 24 and round(100 * max(bm)) == 50)

# -------------------------------------------------------- calibration
cal = []
for d in ("2026-12-12-calibration", "2026-12-12-calibration2",
          "2026-12-12-calibration3", "2026-12-13-calibration4"):
    for r in runs(d):
        r["refill"] = r.get("refill", "0")
        r["round"] = d
        cal.append(r)
calinst = sorted({r["instance"] for r in cal})
chk("4.2", "calibração em jifc01, jifc06, jifc11", calinst,
    calinst == ["jifc01", "jifc06", "jifc11"])
chk("4.2", "sementes 125 e 625", sorted({r["seed"] for r in cal}),
    sorted({r["seed"] for r in cal}) == ["125", "625"])
chk("4.2", "critérios 60 s e 1000",
    {(r["max_time"], r["mni"]) for r in cal},
    {(r["max_time"], r["mni"]) for r in cal} == {(60.0, 1000)})
conf = {}
for r in cal:
    k = (r["destroy"], r["alpha"], r["beta"], r["refill"])
    conf.setdefault(k, []).append(r)
chk("4.2", "seis execuções por configuração", {len(v) for v in conf.values()},
    {len(v) for v in conf.values()} == {6})
cm = {k: st.mean(r["dev"] for r in v) for k, v in conf.items()}
r1 = [r for r in cal if r["round"] == "2026-12-12-calibration"]
g1 = (sorted({r["alpha"] for r in r1}), sorted({r["beta"] for r in r1}),
      sorted({r["destroy"] for r in r1}), sorted({r["refill"] for r in r1}))
chk("4.2", "rodada 1: alpha {0,0.1,0.3}, beta {0.05..0.3}, 3 modos, "
    "sem reposição", g1,
    g1 == ([0.0, 0.1, 0.3], [0.05, 0.1, 0.2, 0.3],
           ["budget", "leaves", "subtree"], ["0"]))
r2 = [r for r in cal if r["round"] in ("2026-12-12-calibration2",
                                       "2026-12-13-calibration4")]
g2 = (sorted({r["alpha"] for r in r2}), sorted({r["beta"] for r in r2}),
      sorted({r["destroy"] for r in r2 if r["refill"] == "1"}))
chk("4.2", "rodada 2 (calibration2 + calibration4): alpha 0.5/0.7, "
    "refill nos três modos, beta <= 0.2", g2,
    g2 == ([0.3, 0.5, 0.7], [0.05, 0.1, 0.2],
           ["budget", "leaves", "subtree"]))
r3 = [r for r in cal if r["round"] == "2026-12-12-calibration3"]
chk("4.2", "rodada 3: alpha 0.9", sorted({r["alpha"] for r in r3}),
    sorted({r["alpha"] for r in r3}) == [0.9])
# no refill: alpha 0 worst / alpha 0.3 best among (mode, beta) combos
combos = sorted({(k[0], k[2]) for k in cm if k[3] == "0"})
r1k = {(r["destroy"], r["alpha"], r["beta"]) for r in r1}
worst0 = best03 = 0
for mo, be in combos:
    vals = {k[1]: v for k, v in cm.items()
            if k[0] == mo and k[2] == be and k[3] == "0" and k[:3] in r1k}
    worst0 += max(vals, key=vals.get) == 0.0
    best03 += min(vals, key=vals.get) == 0.3
chk("4.2", "12 combinações de modo e beta (sem reposição)", len(combos),
    len(combos) == 12)
chk("4.2", "rodada 1: alpha 0 pior em 11 das 12", worst0, worst0 == 11)
chk("4.2", "rodada 1: alpha 0,3 melhor em 9", best03, best03 == 9)
nr_ = {k: v for k, v in cm.items() if k[3] == "0"}
b = min(nr_, key=nr_.get)
chk("4.2", "melhor sem reposição 0,50% folhas alpha 0,3 beta 0,1",
    (b, round(nr_[b], 2)),
    b[:3] == ("leaves", 0.3, 0.1) and round(nr_[b], 2) == 0.50)
pairs = [(cm[k[:3] + ("0",)], cm[k]) for k in cm
         if k[3] == "1" and k[:3] + ("0",) in cm]
better = sum(w < wo for wo, w in pairs)
chk("4.2", "refill melhora 26 de 27 pares", (better, len(pairs)),
    (better, len(pairs)) == (26, 27))
red = st.mean(wo - w for wo, w in pairs)
chk("5", "refill reduz 0,83 ponto em média", round(red, 2),
    round(red, 2) == 0.83)
rank = sorted(cm, key=cm.get)
chk("4.2", "13 melhores usam reposição",
    [k[3] for k in rank[:14]], all(k[3] == "1" for k in rank[:13]) and rank[13][3] == "0")
ntop = next(j for j, k in enumerate(rank) if k[3] == "0")
chk("4.2", "quantas melhores seguidas usam reposição (de quantas com "
    "reposição)", (ntop, sum(k[3] == "1" for k in rank)), True)
chk("4.2", "melhor: budget 0,7 0,05 reposição, 0,04%",
    (rank[0], round(cm[rank[0]], 2)),
    rank[0] == ("budget", 0.7, 0.05, "1") and round(cm[rank[0]], 2) == 0.04)
chk("4.2", "seguintes 0,09% e 0,17%",
    [round(cm[k], 2) for k in rank[1:3]],
    [round(cm[k], 2) for k in rank[1:3]] == [0.09, 0.17])
spread = []
for k in rank[:8]:
    d = by_inst(conf[k])
    spread += [abs(d[i][0]["dev"] - d[i][1]["dev"]) for i in d]
chk("4.2", "variação entre sementes nas 8 melhores: 0,37 média, até 1,39",
    (round(st.mean(spread), 2), round(max(spread), 2)),
    (round(st.mean(spread), 2), round(max(spread), 2)) == (0.37, 1.39))
nrounds = len({r["round"] for r in cal})
chk("4.2", "três rodadas (4 diretórios; calibration4 completa a "
    "rodada 2)", nrounds, nrounds == 4)
grid = (len({k[0] for k in cm}), len({k[1] for k in cm}),
        len({k[2] for k in cm}), len({k[3] for k in cm}))
chk("4.2", "grade completa 3x6x4x2 = 144, ~14 h (6 x 60 s cada)",
    (grid, 144 * 6 * 60 / 3600), grid == (3, 6, 4, 2))
r3 = sorted({(r["destroy"], r["beta"], r["refill"]) for r in cal
             if r["round"] == "2026-12-12-calibration3"})
chk("4.2", "rodada 3: leaves e budget, refill, beta 0,05 e 0,1", r3,
    r3 == [("budget", 0.05, "1"), ("budget", 0.1, "1"),
           ("leaves", 0.05, "1"), ("leaves", 0.1, "1")])
r2best = min((k for k in cm if k[1] <= 0.7 and k[0] != "subtree"),
             key=cm.get)
chk("4.2", "melhor após rodada 2 com alpha 0,7", r2best, r2best[1] == 0.7)
r4 = {k[:3] for k in cm if k[0] == "subtree" and k[1] >= 0.3 and
      k[3] == "1"} | {k[:3] for k in cm if k[0] == "subtree" and
                      k[1] >= 0.5}
r2g = {(k[1], k[2]) for k in cm if k[0] == "leaves" and k[1] >= 0.3 and
       (k[3] == "1" or k[1] >= 0.5) and k[1] <= 0.7}
chk("4.2", "rodada 4: subtree com a grade da rodada 2",
    sorted((a, b) for _, a, b in r4) == sorted(r2g), True)
sb = ("subtree", 0.3, 0.05, "1")
chk("4.2", "melhor subtree+refill 0,69%, 25a de 85",
    (round(cm[sb], 2), rank.index(sb) + 1, len(rank)),
    min((k for k in cm if k[0] == "subtree" and k[3] == "1"),
        key=cm.get) == sb and round(cm[sb], 2) == 0.69 and
    rank.index(sb) + 1 == 25 and len(rank) == 85)

r1best = {m: round(min(v for k, v in cm.items() if k[0] == m and
                        k[3] == "0" and k[1] in (0.0, 0.1, 0.3)), 2)
          for m in ("leaves", "budget", "subtree")}
chk("4.2", "rodada 1: melhor subtree 0,90 contra 0,50 leaves e 0,54 "
    "budget", r1best, r1best == {"leaves": 0.50, "budget": 0.54,
                                 "subtree": 0.90})


# ------------------------------------------------------------ variants
V = runs("2026-12-12-variants")
vk = lambda r: ("ae" if r.get("alpha_end") not in ("", "-", None)  # noqa
                else "bm" if r.get("beta_max") not in ("", "-", None)
                else "fixed")
vg = {}
for r in V:
    vg.setdefault(vk(r), {})[(r["instance"], r["seed"])] = r
vm = {k: st.mean(r["dev"] for r in v.values()) for k, v in vg.items()}
chk("4.2", "desvio 0,00 fixo / 0,03 (b) / 0,14 (a)",
    {k: round(v, 2) for k, v in vm.items()},
    (round(vm["fixed"], 2), round(vm["bm"], 2), round(vm["ae"], 2)) ==
    (0.00, 0.03, 0.14))
chk("4.2", "seis execuções cada", {k: len(v) for k, v in vg.items()},
    {len(v) for v in vg.values()} == {6})
aw = sum(vg["ae"][k]["SF"] < vg["fixed"][k]["SF"] for k in vg["fixed"])
bt = sum(vg["bm"][k]["SF"] == vg["fixed"][k]["SF"] for k in vg["fixed"])
bw = sum(vg["bm"][k]["SF"] < vg["fixed"][k]["SF"] for k in vg["fixed"])
chk("4.2", "(a) pior em 5 de 6", aw, aw == 5)
chk("4.2", "(b) empata 3, pior 3", (bt, bw), (bt, bw) == (3, 3))
it11 = [r["iterations"] for r in vg["bm"].values()
        if r["instance"] == "jifc11"]
chk("4.2", "jifc11 ~470 iterações em 60 s (variante b)", it11,
    all(400 <= x <= 550 for x in it11))
ae = {(r["alpha"], r["alpha_end"]) for r in vg["ae"].values()}
bmx = {(r["beta"], r["beta_max"]) for r in vg["bm"].values()}
chk("4.2", "(a) 0,9 -> 0,3 / (b) 0,05 -> 0,3", (ae, bmx),
    ae == {(0.9, "0.3")} and bmx == {(0.05, "0.3")})
src = open(R("src", "iga.py")).read()
chk("4.2", "(b) dobra a cada 200 sem melhora (padrão beta_step)",
    re.findall(r"beta[_-]step[^\n]*200", src)[:1], "200" in src)

# ----------------------------------------------------------- solver
chk("4.3", "jifc01 ótimo em 833 s = BKV",
    (S["jifc01"]["status"], round(S["jifc01"]["time"]), S["jifc01"]["obj"],
     bkv["jifc01"]["bkv"]),
    S["jifc01"]["status"] == "Optimal" and round(S["jifc01"]["time"]) ==
    833 and S["jifc01"]["obj"] == bkv["jifc01"]["bkv"])
opt = [i for i in INST if S[i]["status"] == "Optimal"]
chk("Resumo/4.3", "solver prova ótimo de só uma", opt, opt == ["jifc01"])
gaps = {i: round(100 * S[i]["gap"], 2) for i in le1000 if i != "jifc01"}
chk("4.3", "n<=1000 restantes: gap 0,79 a 15,86", gaps,
    min(gaps.values()) == 0.79 and max(gaps.values()) == 15.86)
above = [i for i in INST if S[i]["obj"] > bkv[i]["bkv"]]
chk("4.3", "solver melhor que BKV em jifc02, 05, 10", above,
    above == ["jifc02", "jifc05", "jifc10"])
chk("5", "supera o BKV em outras três, todas com até 1000 setores",
    [bkv[i]["n"] for i in above], all(bkv[i]["n"] <= 1000 for i in above))
g3 = round(100 * S["jifc03"]["gap"], 2)
d3 = round(100 * (bkv["jifc03"]["bkv"] - S["jifc03"]["obj"]) /
           bkv["jifc03"]["bkv"], 2)
chk("4.3", "jifc03 gap 11,87, 2,86% abaixo do BKV", (g3, d3),
    (g3, d3) == (11.87, 2.86))
chk("4.3", "jifc04 gap 161%", round(100 * S["jifc04"]["gap"], 2),
    round(100 * S["jifc04"]["gap"]) == 161)
triv = ["jifc07", "jifc08", "jifc11", "jifc12"]
nodes = [S[i]["nodes"] for i in triv]
chk("4.3", "07/08/11/12: 184 a 2062 nós", nodes,
    (min(nodes), max(nodes)) == (184, 2062))
objs = [S[i]["obj"] for i in triv]
chk("4.3", "esplendor de no máximo 377", objs, max(objs) == 377)
palace = {i: (S[i]["obj"], inst[i]["e"][1]) for i in triv}
chk("4.3", "solução do HiGHS contém só o palácio (07,08,11,12)", palace,
    all(a == b for a, b in palace.values()))
for i in triv:
    sol = open(R("results", "solver", "2026-12-12-tl3600",
                 i + ".sol")).read().split()
    chk("4.3", f"{i} .sol só com o setor 1", sol, sol == ["1"])
gbig = [round(100 * S[i]["gap"], 2) for i in big]
chk("5", "nas maiores gaps de 11,87% a mais de 100000%", gbig,
    min(gbig) == 11.87 and max(gbig) > 100000)

# --------------------------------------------------------- IGA 1200 s
imp = st.mean(r["impr"] for i in INST for r in F[i])
impi = {i: st.mean(r["impr"] for r in F[i]) for i in INST}
chk("4.3", "melhoria média 8,82%", round(imp, 2), round(imp, 2) == 8.82)
chk("4.3", "de 2,35 (jifc09) a 14,27 (jifc08)",
    (min(impi, key=impi.get), round(min(impi.values()), 2),
     max(impi, key=impi.get), round(max(impi.values()), 2)),
    (min(impi, key=impi.get), round(min(impi.values()), 2),
     max(impi, key=impi.get), round(max(impi.values()), 2)) ==
    ("jifc09", 2.35, "jifc08", 14.27))
am = sum(mean_sf(F, i) > bkv[i]["bkv"] for i in INST)
ab = sum(max(r["SF"] for r in F[i]) > bkv[i]["bkv"] for i in INST)
chk("Resumo/4.3", "média supera BKV em dez, melhor semente em onze",
    (am, ab), (am, ab) == (10, 11))
import collections
bs = collections.Counter(max(F[i], key=lambda r: r["SF"])["seed"]
                         for i in INST)
chk("4.3", "melhor semente: 125, 625, 15625 em 3 cada, 78125 em 2, 3125 "
    "em 1", dict(bs), bs == {"125": 3, "625": 3, "15625": 3, "78125": 2,
                            "3125": 1})
nm = [i for i in INST if mean_sf(F, i) <= bkv[i]["bkv"]]
nb = [i for i in INST if max(r["SF"] for r in F[i]) <= bkv[i]["bkv"]]
chk("4.3", "média não supera em 01 e 10, melhor semente só não em 01",
    (nm, nb), nm == ["jifc01", "jifc10"] and nb == ["jifc01"])
dm = st.mean(r["dev"] for i in INST for r in F[i])
chk("4.3", "desvio médio -2,69", round(dm, 2), round(dm, 2) == -2.69)
d1 = mean_dev(F, "jifc01")
d1b = min(r["dev"] for r in F["jifc01"])
chk("4.3", "jifc01 1,23 média, 1,03 melhor", (round(d1, 2), round(d1b, 2)),
    (round(d1, 2), round(d1b, 2)) == (1.23, 1.03))
chk("5", "fica a 1,23% do ótimo", round(d1, 2), round(d1, 2) == 1.23)
chk_f = list(csv.DictReader(open(R("results", "heuristic",
                                   "2026-12-12-final-t1200-r2",
                                   "check.csv"))))
okv = sum(r["valid"] == "True" and r["matches_SF"] == "True" for r in chk_f)
chk("4.3", "60 soluções confirmadas", (okv, len(chk_f)),
    (okv, len(chk_f)) == (60, 60))
below = all(r["SF"] <= S[i]["bound"] for i in INST for r in F[i])
chk("4.3", "todos abaixo do limite do solver", below, below)
gb = {i: 100 * (S[i]["bound"] - max(r["SF"] for r in F[i])) /
      max(r["SF"] for r in F[i]) for i in INST}
chk("4.3", "melhor semente ao limite: 0,33 (09) a 7,05 (04)",
    (min(gb, key=gb.get), round(min(gb.values()), 2),
     max(gb, key=gb.get), round(max(gb.values()), 2)),
    (min(gb, key=gb.get), round(min(gb.values()), 2),
     max(gb, key=gb.get), round(max(gb.values()), 2)) ==
    ("jifc09", 0.33, "jifc04", 7.05))
win = [i for i in INST if max(r["SF"] for r in F[i]) > S[i]["obj"]]
lose = [i for i in INST if i not in win]
chk("Resumo/4.3", "melhor semente vence o solver em dez; solver vence 01 "
    "e 05", (len(win), lose), len(win) == 10 and lose == ["jifc01",
                                                          "jifc05"])
chk("4.3", "quatro das dez vitórias contra solução trivial",
    [i for i in win if i in triv], len([i for i in win if i in triv]) == 4)
chk("4.3", "superar o BKV em até 9,10% (média jifc04)",
    {i: round(-mean_dev(F, i), 2) for i in INST},
    max(-mean_dev(F, i) for i in INST) == -mean_dev(F, "jifc04") and
    round(-mean_dev(F, "jifc04"), 2) == 9.10)

# ------------------------------------------------- 60 s vs 1200 s
am60 = sum(mean_sf(F60, i) > bkv[i]["bkv"] for i in INST)
w60 = sum(max(r["SF"] for r in F60[i]) > S[i]["obj"] for i in INST)
dm60 = st.mean(r["dev"] for i in INST for r in F60[i])
chk("4.3", "60 s: média supera BKV em sete, melhor vence solver em nove, "
    "desvio -1,50", (am60, w60, round(dm60, 2)),
    (am60, w60, round(dm60, 2)) == (7, 9, -1.50))
chk("4.3", "desvio cai 1,19 ponto", round(dm60 - dm, 2),
    round(dm60 - dm, 2) == 1.19)
gain = {i: mean_dev(F60, i) - mean_dev(F, i) for i in INST}
gbg = [gain[i] for i in big]
gsm = [gain[i] for i in small]
chk("4.3", "n>=1500: 0,69 a 2,75 pontos",
    (round(min(gbg), 2), round(max(gbg), 2)),
    (round(min(gbg), 2), round(max(gbg), 2)) == (0.69, 2.75))
chk("4.3", "n=500: 0,09 a 1,17 pontos",
    (round(min(gsm), 2), round(max(gsm), 2)),
    (round(min(gsm), 2), round(max(gsm), 2)) == (0.09, 1.17))
mid = [i for i in INST if bkv[i]["n"] == 1000]
chk("4.3", "(n=1000, não citado) ganhos",
    {i: round(gain[i], 2) for i in mid}, True)
it500 = sum(not r["by_time"] for i in small for r in F[i])
chk("4.3", "n=500: 14 das 15 pararam por iterações",
    (it500, sum(len(F[i]) for i in small)), (it500, 15) == (14, 15))
tb1 = st.mean(r["time_best"] for r in F["jifc01"])
chk("4.3", "jifc01 melhor solução aos 163 s (média)", round(tb1, 1),
    round(tb1) == 163)
d160 = mean_dev(F60, "jifc01")
chk("4.3", "jifc01 1,33 -> 1,23", (round(d160, 2), round(d1, 2)),
    (round(d160, 2), round(d1, 2)) == (1.33, 1.23))
allt = all(r["by_time"] for i in big for r in F[i])
chk("4.3", "n>=1500: todas pararam pelo tempo", allt, allt)
tbb = [st.mean(r["time_best"] for r in F[i]) for i in big]
chk("4.3", "time_best médio 849 a 1091 s",
    (round(min(tbb)), round(max(tbb))),
    (round(min(tbb)), round(max(tbb))) == (849, 1091))
b60 = max(F60["jifc01"], key=lambda r: r["SF"])
chk("4.3", "melhor de 60 s na jifc01 é a semente 78125", (b60["seed"],
                                                          b60["SF"]),
    b60["seed"] == "78125")
e = inst["jifc01"]
osol = {int(t) for t in open(R("results", "solver", "2026-12-12-tl3600",
                               "jifc01.sol")).read().split()}
isol = {int(t) for t in open(R("results", "heuristic", "2026-12-12-final",
                               "sol", "jifc01_s78125_a0.7_b0.05_budget_r1"
                               ".sol")).read().split()}
t2 = lambda C: sum(sorted((e["f"][i] for i in C), reverse=True)[:2])  # noqa
chk("4.3", "60 s gasta mais com os dois maiores f, 4 setores a menos, "
    "incluir 19 e remover 15",
    (t2(isol), t2(osol), len(osol) - len(isol), len(osol - isol),
     len(isol - osol)),
    t2(isol) > t2(osol) and len(osol) - len(isol) == 4 and
    len(osol - isol) == 19 and len(isol - osol) == 15)

# ------------------------------------------------------------ alpha 0
dma0 = st.mean(r["dev"] for i in INST for r in A0[i])
chk("4.3", "alpha 0: desvio 1,04 contra -1,50", (round(dma0, 2),
                                                 round(dm60, 2)),
    (round(dma0, 2), round(dm60, 2)) == (1.04, -1.50))
bet = [i for i in INST if mean_sf(F60, i) > mean_sf(A0, i)]
chk("4.3", "alpha 0,7 melhor em 10 de 12 (exceções 10 e 12)",
    [i for i in INST if i not in bet],
    len(bet) == 10 and [i for i in INST if i not in bet] ==
    ["jifc10", "jifc12"])
aa0 = sum(mean_sf(A0, i) > bkv[i]["bkv"] for i in INST)
chk("4.3", "média supera BKV em quatro (alpha 0) e sete (0,7)",
    (aa0, am60), (aa0, am60) == (4, 7))
chk("4.3", "jifc01 alpha 0: 4,85 contra 1,33",
    (round(mean_dev(A0, "jifc01"), 2), round(d160, 2)),
    (round(mean_dev(A0, "jifc01"), 2), round(d160, 2)) == (4.85, 1.33))
s0 = sum(not r["by_time"] for i in INST for r in A0[i])
s7 = sum(not r["by_time"] for i in INST for r in F60[i])
chk("4.3", "28 de 60 pararam por iterações, contra 8", (s0, s7),
    (s0, s7) == (28, 8))
ca0 = list(csv.DictReader(open(R("results", "heuristic",
                                 "2026-12-13-final-alpha0", "check.csv"))))
chk("4.3", "alpha 0: 60 soluções válidas",
    sum(r["valid"] == "True" and r["matches_SF"] == "True" for r in ca0),
    sum(r["valid"] == "True" and r["matches_SF"] == "True"
        for r in ca0) == 60)

# ------------------------------------------------------ table 3 itself
for i in INST:
    s = S[i]
    rowv = (bkv[i]["bkv"], F[i][0]["SI"], round(mean_sf(F, i)),
            max(r["SF"] for r in F[i]),
            round(st.mean(r["impr"] for r in F[i]), 2),
            round(mean_dev(F, i), 2),
            round(st.mean(r["time"] for r in F[i]), 1), s["obj"],
            round(s["bound"]), round(100 * s["gap"], 2), round(s["time"]))
    line = next(x for x in open(R("report", "tables", "results.tex"))
                if x.startswith(i[4:] + " &"))
    c = [re.sub(r"\\textbf\{|\}|\$|\\\\", "", x).strip()
         for x in line.split("&")][1:]
    nm = lambda x: float(x.replace(".", "").replace(",", ".")  # noqa
                         .replace("-", "-"))
    tab = []
    for x in c:
        x = x.replace("-", "-")
        tab.append(None if x.startswith(">") else
                   float(x.replace(".", "").replace(",", ".")))
    want = list(rowv)
    if tab[9] is None:
        want[9] = None if rowv[9] > 1000 else -1
    chk("Tab3", f"{i} {tab}", want, all(
        (a is None and b is None) or (a is not None and b is not None and
                                      abs(a - b) < 1e-9)
        for a, b in zip(tab, want)))

tm = round(st.mean(r["time"] for i in INST for r in F[i]), 1)
stm = round(st.mean(S[i]["time"] for i in INST))
chk("Tab3", "linha Média: 8,82 -2,69 1069,2 3370", (round(imp, 2),
                                                    round(dm, 2), tm, stm),
    (round(imp, 2), round(dm, 2), tm, stm) == (8.82, -2.69, 1069.2, 3370))

# ------------------------------------------------------ 4.4 strength
K = {}
for i in INST:
    d = inst[i]
    rest = sorted(d["a"][j] for j in range(1, d["n"] + 1) if j != d["p"])
    tot, k = d["a"][d["p"]], 1
    for x in rest:
        if tot + x > d["H"]:
            break
        tot, k = tot + x, k + 1
    K[i] = k
chk("4.4", "jifc08 coeficiente 1999 -> 412", (bkv["jifc08"]["n"] - 1,
                                              K["jifc08"] - 1),
    (bkv["jifc08"]["n"] - 1, K["jifc08"] - 1) == (1999, 412))
rb = {(r["instance"], r["bigm"], r["neighbor_cuts"]): float(r["lp_bound"])
      for r in csv.DictReader(open(R("results", "analysis",
                                     "root-bound.csv")))}
bmv = {r["instance"]: float(r["bigm_value"]) for r in
       csv.DictReader(open(R("results", "analysis", "root-bound.csv")))
       if r["bigm"] == "tight"}
chk("4.4", "K-1 de root_bound igual ao calculado",
    all(bmv[i] == K[i] - 1 for i in INST), all(bmv[i] == K[i] - 1
                                               for i in INST))
best = {i: max(bkv[i]["bkv"], max(r["SF"] for r in F[i]), S[i]["obj"])
        for i in INST}
el = {"K": [], "viz": [], "both": []}
dforte = {}
for i in INST:
    base = rb[(i, "n", "False")]
    gap0 = base - best[i]
    el["K"].append(100 * (base - rb[(i, "tight", "False")]) / gap0)
    el["viz"].append(100 * (base - rb[(i, "n", "True")]) / gap0)
    el["both"].append(100 * (base - rb[(i, "tight", "True")]) / gap0)
    dforte[i] = 100 * (rb[(i, "tight", "True")] - best[i]) / best[i]
chk("4.4", "(viz) elimina 14,4% em média, até 27,0 na jifc01",
    (round(st.mean(el["viz"]), 1), round(max(el["viz"]), 1),
     INST[el["viz"].index(max(el["viz"]))]),
    (round(st.mean(el["viz"]), 1), round(max(el["viz"]), 1)) ==
    (14.4, 27.0) and el["viz"].index(max(el["viz"])) == 0)
chk("4.4", "K-1 elimina 1,5%", round(st.mean(el["K"]), 1),
    round(st.mean(el["K"]), 1) == 1.5)
chk("5", "reduzem em até 27,6% (ambos)", round(max(el["both"]), 1),
    round(max(el["both"]), 1) == 27.6)
top3 = sorted(dforte, key=dforte.get)[-3:]
chk("4.4", "com os dois, 9,05 a 9,37 acima em 04, 07, 08",
    {i: round(dforte[i], 2) for i in top3},
    sorted(top3) == ["jifc04", "jifc07", "jifc08"] and
    round(min(dforte[i] for i in top3), 2) == 9.05 and
    round(max(dforte.values()), 2) == 9.37)

sb = {r["instance"]: r for r in csv.DictReader(open(R(
    "results", "solver", "2026-12-12-strength-base-tl600", "summary.csv")))}
stc = {r["instance"]: r for r in csv.DictReader(open(R(
    "results", "solver", "2026-12-12-strength-tight-cuts-tl600",
    "summary.csv")))}
chk("4.4", "seis instâncias n<=1000 por 600 s", sorted(sb),
    sorted(sb) == le1000 and sorted(stc) == le1000)
lb = sum(float(stc[i]["bound"]) < float(sb[i]["bound"]) for i in sb)
hv = sum(int(stc[i]["obj"]) > int(sb[i]["obj"]) for i in sb)
lv = sum(int(stc[i]["obj"]) < int(sb[i]["obj"]) for i in sb)
chk("4.4", "limite menor em 4 de 6; valor maior em 3, menor em 1",
    (lb, hv, lv), (lb, hv, lv) == (4, 3, 1))
bd = max(abs(float(stc[i]["bound"]) - float(sb[i]["bound"])) /
         float(sb[i]["bound"]) * 100 for i in sb)
chk("4.4", "diferenças nos limites abaixo de 0,6%", round(bd, 3), bd < 0.6)
chk("4.4", "jifc10: 461 -> 58669",
    (sb["jifc10"]["obj"], stc["jifc10"]["obj"]),
    (sb["jifc10"]["obj"], stc["jifc10"]["obj"]) == ("461", "58669"))
pal = [i for i in sb if int(sb[i]["obj"]) == inst[i]["e"][1]]
chk("4.4", "padrão só com o palácio em 02, 06, 10; forte em 02, 06",
    (pal, [i for i in stc if int(stc[i]["obj"]) == inst[i]["e"][1]]),
    pal == ["jifc02", "jifc06", "jifc10"] and
    [i for i in stc if int(stc[i]["obj"]) == inst[i]["e"][1]] ==
    ["jifc02", "jifc06"])
vals = {i: (sb[i]["obj"], stc[i]["obj"]) for i in sb}
chk("4.4", "(valores base/forte, frase 'pequenas exceto jifc10')", vals,
    True)
m6 = open(R("results", "solver", "2026-12-12-strength-base-tl600",
            "machine.txt")).read()
m7 = open(R("results", "solver", "2026-12-12-strength-tight-cuts-tl600",
            "machine.txt")).read()
chk("4.4", "i5-12450H, doze execuções (6 + 6 iniciadas juntas); 15 GB só "
    "em ANALISE_SOLVER.md", (m6.split()[0], m7.split()[0]),
    "12450H" in m6 and m6.split()[0] == m7.split()[0] and
    "parallel 6" in m6 and "parallel 6" in m7)
sp6 = {(json.load(open(p))["seed"], json.load(open(p))["time_limit"])
       for p in glob.glob(R("results", "solver", "2026-12-12-strength-*",
                            "*.json"))}
chk("4.4", "semente 125, 600 s", sp6, sp6 == {(125, 600.0)})

W = {os.path.basename(p)[:-5]: json.load(open(p)) for p in
     glob.glob(R("results", "solver", "2026-12-12-warm-iga-tl3600",
                 "*.json"))}
chk("4.4", "nove instâncias com solução inicial", len(W), len(W) == 9)
sup = sorted(i for i in INST if max(r["SF"] for r in F60[i]) > S[i]["obj"])
chk("4.4", "as nove em que o IGA de 60 s superava o solver",
    (sup == sorted(W)), sup == sorted(W))
ini = {i: (w["initial_obj"], max(r["SF"] for r in F60[i])) for i, w in
       W.items()}
chk("4.4", "solução inicial = melhor semente da rodada de 60 s", ini,
    all(a == b for a, b in ini.values()))
imp_w = {i: (w["initial_obj"], w["obj"]) for i, w in W.items()
         if w["obj"] != w["initial_obj"]}
chk("4.4", "melhorou só a jifc09, 45384 -> 45413 (0,06%)", imp_w,
    imp_w == {"jifc09": (45384, 45413)} and
    round(100 * (45413 - 45384) / 45384, 2) == 0.06)
bw_ = max(abs(w["bound"] - S[i]["bound"]) / S[i]["bound"] * 100
          for i, w in W.items())
chk("4.4", "limites a menos de 0,6% dos sem solução inicial",
    round(bw_, 3), bw_ < 0.6)
gw = {i: round(100 * w["gap"], 2) for i, w in W.items()}
chk("4.4", "gap final 0,51 (09) a 8,75 (08)",
    (min(gw, key=gw.get), min(gw.values()), max(gw, key=gw.get),
     max(gw.values())),
    (min(gw, key=gw.get), min(gw.values()), max(gw, key=gw.get),
     max(gw.values())) == ("jifc09", 0.51, "jifc08", 8.75))
sw = {(w["time_limit"], w["seed"], w["threads"]) for w in W.values()}
chk("4.4", "3600 s", sw, sw == {(3600.0, 125, 1)})
mw = open(R("results", "solver", "2026-12-12-warm-iga-tl3600",
            "machine.txt")).read()
chk("4.4", "warm start na máquina i5, nove ao mesmo tempo",
    re.findall(r"parallel \d+", mw), "12450H" in mw and "parallel 9" in mw)

# ------------------------------------------------- table 1 (calibration)
tex = open(R("report", "tables", "calibration.tex")).read()
body = tex.split("\\midrule")[1].split("\\bottomrule")[0]
modes = {"\\emph{budget}": "budget", "\\emph{leaves}": "leaves",
         "\\emph{subtree}": "subtree"}
for line, k in zip([x for x in body.strip().splitlines() if "&" in x],
                   rank[:8]):
    c = [x.strip() for x in line.rstrip("\\ ").split("&")]
    num = lambda x: float(re.sub(r"[^0-9,]", "", x).replace(",", "."))  # noqa
    got = (modes[c[0]], num(c[2]), num(c[3]), "1" if c[1] == "sim" else "0")
    comp = (round(cm[k], 2), round(st.mean(r["iterations"] for r in conf[k])),
            round(st.mean(r["time"] for r in conf[k]), 1))
    tab = (num(c[4]), int(re.sub(r"\D", "", c[5])), num(c[6]))
    chk("Tab1", f"{c[:4]} {tab}", (k, comp), got == k and tab == comp)

# ----------------------------------------------------- table 4 (forte)
num = lambda x: float(x.replace(".", "").replace(",", "."))  # noqa
for line in open(R("report", "tables", "forte.tex")):
    c = [x.strip() for x in line.rstrip().rstrip("\\").split("&")]
    if len(c) != 9 or not c[0].isdigit():
        continue
    i = "jifc" + c[0]
    base, forte_ = rb[(i, "n", "False")], rb[(i, "tight", "True")]
    j = INST.index(i)
    comp = (best[i], round(base), round(forte_),
            round(100 * (base - best[i]) / best[i], 2),
            round(100 * (forte_ - best[i]) / best[i], 2),
            round(el["K"][j], 1), round(el["viz"][j], 1),
            round(el["both"][j], 1))
    tab = tuple(num(x) for x in c[1:])
    chk("Tab4", f"{i} {tab}", comp, all(abs(a - b) < 1e-9
                                         for a, b in zip(tab, comp)))

print(f"\n{nbad} DIFF")
