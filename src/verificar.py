#!/usr/bin/env python3
"""Verificador independente de solucoes do JIFC.

Uso:
    python3 src/verificar.py instances/jifc01.dat resultados/solver/jifc01.sol
    python3 src/verificar.py --todas instances resultados/solver

Formato da instancia:
    n m p H
    e_i a_i f_i          (n linhas, setores 1..n)
    u v                  (m linhas, portoes)
Formato da solucao: ids dos setores cultivados, separados por espaco/linha.
"""

import sys
from collections import deque
from pathlib import Path

BKV = {
    "jifc01": 88063, "jifc02": 136257, "jifc03": 186418, "jifc04": 209722,
    "jifc05": 62273, "jifc06": 103748, "jifc07": 118878, "jifc08": 141621,
    "jifc09": 45345, "jifc10": 59368, "jifc11": 76498, "jifc12": 88180,
}


def ler_instancia(caminho):
    tok = Path(caminho).read_text().split()
    pos = 0

    def prox():
        nonlocal pos
        pos += 1
        return int(tok[pos - 1])

    n, m, p, H = prox(), prox(), prox(), prox()
    e, a, f = {}, {}, {}
    for i in range(1, n + 1):
        e[i], a[i], f[i] = prox(), prox(), prox()
    viz = {i: set() for i in range(1, n + 1)}
    for _ in range(m):
        u, v = prox(), prox()
        viz[u].add(v)
        viz[v].add(u)
    if pos != len(tok):
        print(f"  AVISO: sobraram {len(tok) - pos} tokens na instancia")
    return n, p, H, e, a, f, viz


def verificar(inst_path, sol_path):
    n, p, H, e, a, f, viz = ler_instancia(inst_path)
    ids = [int(t) for t in Path(sol_path).read_text().split()]
    C = set(ids)
    erros = []

    if len(ids) != len(C):
        erros.append(f"{len(ids) - len(C)} setores repetidos")
    fora = [i for i in C if not 1 <= i <= n]
    if fora:
        erros.append(f"ids fora de 1..{n}: {fora[:10]}")
        C -= set(fora)

    if p not in C:
        erros.append(f"palacio {p} nao esta em C")

    # Conectividade: BFS a partir do palacio usando so setores de C
    alcancados = set()
    if p in C:
        alcancados = {p}
        fila = deque([p])
        while fila:
            u = fila.popleft()
            for v in viz[u]:
                if v in C and v not in alcancados:
                    alcancados.add(v)
                    fila.append(v)
    soltos = C - alcancados
    if soltos:
        erros.append(f"{len(soltos)} setores sem caminho ate o palacio "
                     f"(ex.: {sorted(soltos)[:10]})")

    # Agua: pior caso para |F| <= 2 sao os dois maiores f_i em C (f >= 0)
    soma_a = sum(a[i] for i in C)
    fs = sorted((f[i] for i in C), reverse=True)
    pior = soma_a + sum(fs[:2])
    if pior > H:
        erros.append(f"agua no pior caso {pior} > H = {H}")

    esplendor = sum(e[i] for i in C)
    nome = Path(inst_path).stem
    bkv = BKV.get(nome)
    comp = ""
    if bkv:
        dif = 100.0 * (esplendor - bkv) / bkv
        comp = f" | BKV {bkv} ({dif:+.3f}%)"
        if esplendor > bkv:
            comp += "  <-- ACIMA DO BKV"

    status = "VALIDA" if not erros else "INVALIDA"
    print(f"{nome}: {status} | |C|={len(C)} esplendor={esplendor} "
          f"agua={pior}/{H}{comp}")
    for msg in erros:
        print(f"  ERRO: {msg}")
    return not erros


def main():
    if len(sys.argv) == 4 and sys.argv[1] == "--todas":
        dir_inst, dir_sol = Path(sys.argv[2]), Path(sys.argv[3])
        ok = True
        for inst in sorted(dir_inst.glob("*.dat")):
            sol = dir_sol / f"{inst.stem}.sol"
            if sol.exists():
                ok &= verificar(inst, sol)
            else:
                print(f"{inst.stem}: sem solucao em {sol}")
        sys.exit(0 if ok else 1)
    elif len(sys.argv) == 3:
        sys.exit(0 if verificar(sys.argv[1], sys.argv[2]) else 1)
    else:
        print(__doc__)
        sys.exit(2)


if __name__ == "__main__":
    main()