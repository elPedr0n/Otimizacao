#!/usr/bin/env python3
"""Modelo de programacao inteira para o JIFC resolvido com o HiGHS.

Uso (convencao do trabalho: instancia pela entrada padrao, primeiro
argumento e o arquivo onde a melhor solucao e gravada):

    python3 src/modelo.py solucao.txt [--tempo 600] [--log arquivo.log] < instancia.dat

Formulacao (ver relatorio, secao Formulacao):

    max  sum_i e_i x_i
    s.a. x_p = 1
         sum_i a_i x_i + 2u + sum_j v_j <= H         (agua, forma compacta)
         v_j >= f_j x_j - u                 forall j
         sum_{(j,i)} g_ji - sum_{(i,j)} g_ij = x_i   forall i != p   (fluxo)
         g_ij <= M x_i,  g_ij <= M x_j      forall (i,j) in A
         x binario, g, u, v >= 0

A restricao da agua original tem uma linha para cada par T de setores
(O(n^2) linhas com O(n) coeficientes cada). A forma compacta vem da
dualidade de PL: para x fixo, max {sum_j f_j x_j z_j : sum_j z_j <= 2,
0 <= z <= 1} = min {2u + sum_j v_j : u + v_j >= f_j x_j, u, v >= 0}.
O primal tem matriz totalmente unimodular, entao seu otimo e a soma dos
dois maiores f_j x_j -- vale tanto para x inteiro quanto fracionario, e a
relaxacao linear e a mesma da formulacao por pares.

M e o numero maximo de setores que cabem no aqueduto menos 1 (o fluxo num
arco nunca excede |C| - 1), mais apertado que n - 1.

Por padrao tambem e adicionada a desigualdade valida x_i <= sum_{j in N(i)} x_j
para i != p (todo setor cultivado tem um vizinho cultivado), que e implicada
pelo fluxo em solucoes inteiras mas fortalece a relaxacao linear.
"""

import argparse
import sys
import time

import highspy
import numpy as np


def read_instance(stream):
    tokens = stream.read().split()
    it = iter(tokens)
    n, m, p, H = (int(next(it)) for _ in range(4))
    e = np.zeros(n + 1, dtype=np.int64)
    a = np.zeros(n + 1, dtype=np.int64)
    f = np.zeros(n + 1, dtype=np.int64)
    for i in range(1, n + 1):
        e[i], a[i], f[i] = int(next(it)), int(next(it)), int(next(it))
    edges = []
    seen = set()
    for _ in range(m):
        u, v = int(next(it)), int(next(it))
        key = (min(u, v), max(u, v))
        if u != v and key not in seen:
            seen.add(key)
            edges.append(key)
    return n, p, H, e, a, f, edges


def max_cardinality(n, p, H, a):
    """Maior |C| possivel, considerando so o consumo normal a_i (com p em C)."""
    rest = np.sort(np.delete(a[1:], p - 1))
    budget = H - a[p]
    k = int(np.searchsorted(np.cumsum(rest), budget, side="right"))
    return 1 + k


def build_model(h, n, p, H, e, a, f, edges, neighbor_cuts):
    inf = highspy.kHighsInf
    arcs = [(i, j) for i, j in edges] + [(j, i) for i, j in edges]
    na = len(arcs)
    M = max(1, max_cardinality(n, p, H, a) - 1)

    # Indices das colunas: x_1..x_n, g_arcos, u, v_1..v_n
    ix = lambda i: i - 1
    ig = lambda k: n + k
    iu = n + na
    iv = lambda j: n + na + 1 + (j - 1)
    ncols = n + na + 1 + n

    cost = np.zeros(ncols)
    cost[:n] = e[1:]
    lower = np.zeros(ncols)
    upper = np.full(ncols, inf)
    upper[:n] = 1.0
    lower[ix(p)] = 1.0  # x_p = 1
    h.addVars(ncols, lower, upper)
    h.changeColsCost(ncols, np.arange(ncols, dtype=np.int32), cost)
    h.changeColsIntegrality(
        n, np.arange(n, dtype=np.int32),
        np.full(n, highspy.HighsVarType.kInteger),
    )
    h.changeObjectiveSense(highspy.ObjSense.kMaximize)

    rows_lo, rows_hi, starts, idx, val = [], [], [], [], []

    def row(lo, hi, coefs):
        starts.append(len(idx))
        rows_lo.append(lo)
        rows_hi.append(hi)
        for c, v in coefs:
            idx.append(c)
            val.append(v)

    # Agua: sum a_i x_i + 2u + sum v_j <= H
    coefs = [(ix(i), float(a[i])) for i in range(1, n + 1) if a[i] != 0]
    coefs.append((iu, 2.0))
    coefs += [(iv(j), 1.0) for j in range(1, n + 1)]
    row(-inf, float(H), coefs)

    # v_j + u - f_j x_j >= 0  (desnecessaria quando f_j = 0)
    for j in range(1, n + 1):
        if f[j] > 0:
            row(0.0, inf, [(iv(j), 1.0), (iu, 1.0), (ix(j), -float(f[j]))])

    # Conservacao de fluxo nos setores i != p
    inc = {i: [] for i in range(1, n + 1)}
    out = {i: [] for i in range(1, n + 1)}
    for k, (i, j) in enumerate(arcs):
        out[i].append(k)
        inc[j].append(k)
    for i in range(1, n + 1):
        if i == p:
            continue
        coefs = [(ig(k), 1.0) for k in inc[i]] + [(ig(k), -1.0) for k in out[i]]
        coefs.append((ix(i), -1.0))
        row(0.0, 0.0, coefs)

    # Capacidade dos arcos: g_ij <= M x_i e g_ij <= M x_j
    for k, (i, j) in enumerate(arcs):
        row(-inf, 0.0, [(ig(k), 1.0), (ix(i), -float(M))])
        row(-inf, 0.0, [(ig(k), 1.0), (ix(j), -float(M))])

    # Desigualdade valida opcional: setor cultivado tem vizinho cultivado
    if neighbor_cuts:
        adj = {i: set() for i in range(1, n + 1)}
        for i, j in edges:
            adj[i].add(j)
            adj[j].add(i)
        for i in range(1, n + 1):
            if i != p:
                coefs = [(ix(i), 1.0)] + [(ix(j), -1.0) for j in adj[i]]
                row(-inf, 0.0, coefs)

    h.addRows(
        len(rows_lo), np.array(rows_lo), np.array(rows_hi), len(idx),
        np.array(starts, dtype=np.int32), np.array(idx, dtype=np.int32),
        np.array(val),
    )
    return M, na


def check_solution(C, n, p, H, a, f, edges):
    """Verifica conectividade e agua de forma independente do modelo."""
    if p not in C:
        return False, "palacio fora de C"
    adj = {i: [] for i in C}
    for i, j in edges:
        if i in C and j in C:
            adj[i].append(j)
            adj[j].append(i)
    seen, stack = {p}, [p]
    while stack:
        u = stack.pop()
        for v in adj[u]:
            if v not in seen:
                seen.add(v)
                stack.append(v)
    if seen != C:
        return False, "C desconexo"
    top2 = sorted((int(f[i]) for i in C), reverse=True)[:2]
    water = sum(int(a[i]) for i in C) + sum(top2)
    if water > H:
        return False, f"agua {water} > {H}"
    return True, f"agua {water} / {H}"


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("saida", help="arquivo onde gravar a melhor solucao (um setor por linha)")
    parser.add_argument("--tempo", type=float, default=600.0,
                        help="limite de tempo do solver em segundos (default: 600)")
    parser.add_argument("--log", help="arquivo para o log do HiGHS")
    parser.add_argument("--threads", type=int, default=1,
                        help="threads do HiGHS (default: 1)")
    parser.add_argument("--seed", type=int, default=0,
                        help="semente do HiGHS (default: 0)")
    parser.add_argument("--heuristicas", type=float, default=0.05,
                        help="mip_heuristic_effort do HiGHS, em [0,1] (default: 0.05)")
    parser.add_argument("--inicial",
                        help="arquivo com uma solucao inicial (um setor por linha), p.ex. do IGA")
    parser.add_argument("--sem-cortes", action="store_true",
                        help="nao adiciona a desigualdade valida x_i <= sum_{j vizinho} x_j (i != p)")
    args = parser.parse_args()

    n, p, H, e, a, f, edges = read_instance(sys.stdin)

    h = highspy.Highs()
    h.setOptionValue("output_flag", True)
    h.setOptionValue("log_to_console", False)
    if args.log:
        h.setOptionValue("log_file", args.log)
    h.setOptionValue("time_limit", args.tempo)
    h.setOptionValue("threads", args.threads)
    h.setOptionValue("random_seed", args.seed)
    h.setOptionValue("mip_rel_gap", 0.0)
    h.setOptionValue("mip_heuristic_effort", args.heuristicas)

    t0 = time.time()
    M, na = build_model(h, n, p, H, e, a, f, edges, not args.sem_cortes)
    build_time = time.time() - t0

    if args.inicial:
        # So fixamos x; o HiGHS completa g, u, v resolvendo o PL restante.
        with open(args.inicial) as fh:
            C0 = {int(tok) for tok in fh.read().split()}
        cols = np.arange(n, dtype=np.int32)
        vals = np.array([1.0 if i in C0 else 0.0 for i in range(1, n + 1)])
        h.setSolution(n, cols, vals)

    h.run()
    elapsed = time.time() - t0
    info = h.getInfo()
    status = h.modelStatusToString(h.getModelStatus())

    C = set()
    if info.primal_solution_status == 2:  # kSolutionStatusFeasible
        x = h.getSolution().col_value
        C = {i for i in range(1, n + 1) if x[i - 1] > 0.5}
    ok, msg = check_solution(C, n, p, H, a, f, edges) if C else (False, "sem solucao")
    value = sum(int(e[i]) for i in C)
    bound = info.mip_dual_bound
    # Mesma definicao do HiGHS/Gurobi: (limitante - valor) / valor
    gap = 100.0 * (bound - value) / value if value > 0 else float("inf")

    with open(args.saida, "w") as fh:
        for i in sorted(C):
            fh.write(f"{i}\n")

    print(f"setores cultivados: {' '.join(map(str, sorted(C)))}")
    print(f"n={n} arestas={len(edges)} arcos={na} M={M}", file=sys.stderr)
    print(f"status={status} valido={ok} ({msg})", file=sys.stderr)
    print(f"valor={value} limitante={bound:.1f} gap={gap:.2f}% "
          f"tempo={elapsed:.1f}s montagem={build_time:.1f}s nos={info.mip_node_count}",
          file=sys.stderr)


if __name__ == "__main__":
    main()
