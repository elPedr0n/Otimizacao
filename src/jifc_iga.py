#!/usr/bin/env python3
"""IGA (Iterated Greedy) heuristic for the JIFC problem (INF05010).

Instance format (see https://github.com/mrpritt/co-datasets/tree/main/jifc):

    n m p H
    e_1 a_1 f_1
    ...
    e_n a_n f_n
    i_1 j_1
    ...
    i_m j_m
"""

import argparse
import heapq
import random
import time


class Instance:
    def __init__(self, n, p, H, e, a, f, adj):
        self.n = n
        self.p = p
        self.H = H
        self.e = e
        self.a = a
        self.f = f
        self.adj = adj


def read_instance(path):
    with open(path) as fh:
        tokens = fh.read().split()
    it = iter(tokens)
    n, m, p, H = (int(next(it)) for _ in range(4))
    e = [0] * (n + 1)
    a = [0] * (n + 1)
    f = [0] * (n + 1)
    for i in range(1, n + 1):
        e[i] = int(next(it))
        a[i] = int(next(it))
        f[i] = int(next(it))
    adj = {i: set() for i in range(1, n + 1)}
    for _ in range(m):
        u = int(next(it))
        v = int(next(it))
        adj[u].add(v)
        adj[v].add(u)
    return Instance(n, p, H, e, a, f, adj)


class Solution:
    """Conjunto C de setores cultivados, conectado a p por um vetor de pais.

    O vetor de pais e um certificado auxiliar de conectividade (ver proposta,
    Secao 4) -- nao ha custo por portao usado, entao o subgrafo induzido por
    C pode ter arestas extras (ciclos) que nao sao representadas aqui.
    """

    def __init__(self, inst):
        self.inst = inst
        self.C = {inst.p}
        self.parent = {}
        self.children = {inst.p: set()}
        self.a_sum = inst.a[inst.p]

    def clone(self):
        new = Solution.__new__(Solution)
        new.inst = self.inst
        new.C = set(self.C)
        new.parent = dict(self.parent)
        new.children = {k: set(v) for k, v in self.children.items()}
        new.a_sum = self.a_sum
        return new

    def splendor(self):
        return sum(self.inst.e[i] for i in self.C)

    def top2_f(self):
        return heapq.nlargest(2, (self.inst.f[i] for i in self.C))

    def water_used(self):
        return self.a_sum + sum(self.top2_f())

    def water_if_added(self, j):
        f_values = [self.inst.f[i] for i in self.C]
        f_values.append(self.inst.f[j])
        top2 = heapq.nlargest(2, f_values)
        return self.a_sum + self.inst.a[j] + sum(top2)

    def frontier(self):
        adj = self.inst.adj
        C = self.C
        return {j for i in C for j in adj[i] if j not in C}

    def add(self, j, parent_i):
        self.C.add(j)
        self.parent[j] = parent_i
        self.children.setdefault(j, set())
        self.children[parent_i].add(j)
        self.a_sum += self.inst.a[j]

    def remove_subtree(self, i):
        stack = [i]
        removed = []
        while stack:
            node = stack.pop()
            stack.extend(self.children.get(node, ()))
            removed.append(node)
        for node in removed:
            self.C.discard(node)
            self.a_sum -= self.inst.a[node]
            parent = self.parent.pop(node, None)
            if parent is not None:
                self.children.get(parent, set()).discard(node)
            self.children.pop(node, None)
        return removed

    def is_valid(self):
        if self.water_used() > self.inst.H:
            return False
        visited = {self.inst.p}
        stack = [self.inst.p]
        while stack:
            u = stack.pop()
            for v in self.inst.adj[u]:
                if v in self.C and v not in visited:
                    visited.add(v)
                    stack.append(v)
        return visited == self.C


def greedy_construct(sol, inst, rng, alpha):
    """Preenche sol gulosamente ate saturacao (Secao 5 da proposta).

    alpha = 0: sempre escolhe o candidato de maior densidade.
    alpha > 0: sorteia entre os candidatos com densidade >= (1-alpha) da
    melhor (lista restrita de candidatos, RCL), para diversificar a
    reconstrucao dentro do IGA.
    """
    while True:
        frontier = sol.frontier()
        if not frontier:
            break
        top2_now = sol.top2_f()
        f2 = top2_now[1] if len(top2_now) >= 2 else 0
        candidates = []
        for j in frontier:
            if sol.water_if_added(j) > inst.H:
                continue
            denom = inst.a[j] + max(0, inst.f[j] - f2)
            density = inst.e[j] / denom if denom > 0 else float("inf")
            parent_i = next(iter(inst.adj[j] & sol.C))
            candidates.append((density, j, parent_i))
        if not candidates:
            break
        candidates.sort(key=lambda c: -c[0])
        best_density = candidates[0][0]
        if alpha <= 0 or best_density == float("inf"):
            chosen = candidates[0]
        else:
            threshold = best_density * (1 - alpha)
            rcl = [c for c in candidates if c[0] >= threshold]
            chosen = rng.choice(rcl)
        _, j, parent_i = chosen
        sol.add(j, parent_i)
    return sol


def local_search(sol, inst, rng):
    """Vizinhancas de adicao e troca, ate um otimo local (Secao 6)."""
    greedy_construct(sol, inst, rng, alpha=0.0)
    improved = True
    while improved:
        improved = False
        leaves = [i for i in sol.C if i != inst.p and not sol.children.get(i)]
        best_gain, best_move = 0, None
        for i in leaves:
            trial = sol.clone()
            trial.remove_subtree(i)
            for j in trial.frontier():
                if inst.e[j] <= inst.e[i]:
                    continue
                if trial.water_if_added(j) > inst.H:
                    continue
                gain = inst.e[j] - inst.e[i]
                if gain > best_gain:
                    parent_i = next(iter(inst.adj[j] & trial.C))
                    best_gain, best_move = gain, (i, j, parent_i)
        if best_move:
            i, j, parent_i = best_move
            sol.remove_subtree(i)
            sol.add(j, parent_i)
            greedy_construct(sol, inst, rng, alpha=0.0)
            improved = True
    return sol


def destroy(sol, inst, rng, beta):
    """Remove uma fracao beta de C (e suas substarvores), Secao 7."""
    non_root = [i for i in sol.C if i != inst.p]
    if not non_root:
        return
    d = max(1, round(beta * len(sol.C)))
    d = min(d, len(non_root))
    for seed in rng.sample(non_root, d):
        if seed in sol.C:
            sol.remove_subtree(seed)


def iterated_greedy(inst, alpha, beta, max_non_improving, max_time, seed, use_local_search):
    rng = random.Random(seed)

    sol = Solution(inst)
    greedy_construct(sol, inst, rng, alpha=0.0)
    if use_local_search:
        local_search(sol, inst, rng)
    initial_splendor = sol.splendor()

    best = sol.clone()
    best_splendor = initial_splendor
    non_improving = 0
    start = time.time()

    while non_improving < max_non_improving and (time.time() - start) < max_time:
        trial = sol.clone()
        destroy(trial, inst, rng, beta)
        greedy_construct(trial, inst, rng, alpha=alpha)
        if use_local_search:
            local_search(trial, inst, rng)

        trial_splendor = trial.splendor()
        if trial_splendor > best_splendor:
            best, best_splendor = trial.clone(), trial_splendor
            non_improving = 0
        else:
            non_improving += 1

        if trial_splendor >= sol.splendor():
            sol = trial

    return best, best_splendor, initial_splendor, time.time() - start


def main():
    parser = argparse.ArgumentParser(
        description="IGA (Iterated Greedy) heuristico para o problema JIFC (INF05010)."
    )
    parser.add_argument("instance", help="arquivo de instancia JIFC (.dat)")
    parser.add_argument("--alpha", type=float, default=0.1,
                         help="largura da RCL na reconstrucao, em [0,1] (default: 0.1)")
    parser.add_argument("--beta", type=float, default=0.3,
                         help="fracao de C destruida a cada iteracao, em (0,1) (default: 0.3)")
    parser.add_argument("--max-non-improving", type=int, default=200,
                         help="para apos N iteracoes seguidas sem melhora (default: 200)")
    parser.add_argument("--max-time", type=float, default=60.0,
                         help="tempo maximo de execucao em segundos (default: 60)")
    parser.add_argument("--seed", type=int, default=42,
                         help="semente do gerador aleatorio (default: 42)")
    parser.add_argument("--no-local-search", action="store_true",
                         help="desativa a busca local (adicionar/trocar)")
    parser.add_argument("--output", help="arquivo para gravar os setores escolhidos (um id por linha)")
    args = parser.parse_args()

    inst = read_instance(args.instance)
    best, best_splendor, initial_splendor, elapsed = iterated_greedy(
        inst,
        alpha=args.alpha,
        beta=args.beta,
        max_non_improving=args.max_non_improving,
        max_time=args.max_time,
        seed=args.seed,
        use_local_search=not args.no_local_search,
    )

    assert best.is_valid(), "solucao final invalida (conectividade ou capacidade violada)"

    print(f"instancia: {args.instance}")
    print(f"setores cultivados: {len(best.C)} / {inst.n}")
    print(f"esplendor inicial (SI): {initial_splendor}")
    print(f"esplendor final (SF): {best_splendor}")
    print(f"agua usada / capacidade: {best.water_used()} / {inst.H}")
    print(f"tempo: {elapsed:.2f}s")

    if args.output:
        with open(args.output, "w") as fh:
            for i in sorted(best.C):
                fh.write(f"{i}\n")


if __name__ == "__main__":
    main()
