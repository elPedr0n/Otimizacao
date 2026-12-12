# Trabalho final INF05010 2026/2: JIFC + IGA (grupo 9)

Guia do que foi feito, onde está e como reproduzir.

## Estrutura

| Caminho | Conteúdo |
|---|---|
| `src/ilp.py` | modelo inteiro (`papers/main.tex`) resolvido com HiGHS |
| `src/iga.py` | heurística IGA (guloso iterado) |
| `src/check.py` | verificador independente de soluções (conexão + água por força bruta) |
| `experiments/` | scripts de execução (solver, heurística, validação, medições) |
| `analysis/` | scripts R que geram tabelas e figuras do relatório |
| `data/bkv.csv` | BKVs da página da disciplina (fonte em `data/README.md`) |
| `results/solver/<run>/` | soluções, logs do HiGHS e `summary.csv` |
| `results/heuristic/<run>/` | `runs.csv`, soluções, stderr e traços por iteração |
| `results/analysis/` | resumos em CSV usados no texto |
| `report/relatorio.tex` | relatório (formato SBPO) |
| `slides/apresentacao.tex` | slides (beamer) |
| `papers/` | formulação, proposta e páginas HTML de explicação |

## Ambiente

- Python 3.13, `highspy==1.16.1`, `numpy==2.5.5` (`requirements.txt`).
  Local: `uv venv .venv && uv pip install -r requirements.txt`.
  No adapa (NixOS): `nix-shell shell.nix` (fornece zlib e libstdc++ para as wheels).
- R 4.5 com `dplyr`, `readr`, `tidyr`, `purrr`, `ggplot2`.
- LaTeX: `latexmk -pdf` em `report/` e `slides/`.
- Sementes: 125 e potências de 5 (125, 625, 3125, 15625, 78125).

## Reproduzir (da raiz do repositório)

```sh
# 1. validar o modelo (compacto = literal = força bruta, 300 instâncias pequenas)
.venv/bin/python experiments/validate_ilp.py 300

# 2. solver: 12 instâncias, 3600 s, 1 thread, 6 em paralelo (feito no adapa)
experiments/run_solver.sh 2026-12-12-tl3600 3600 6
.venv/bin/python experiments/collect_solver.py 2026-12-12-tl3600

# 3. medição de quanto cada modo de destruição remove
.venv/bin/python experiments/destroy_fraction.py

# 4. calibração (3 rodadas, feita no Mac M4, 4 em paralelo)
.venv/bin/python experiments/run_heuristic.py 2026-12-12-calibration calibration --parallel 4
#    rodadas 2 e 3: ver argv em results/heuristic/2026-12-12-calibration{2,3}/machine.txt
Rscript analysis/calibration.R 2026-12-12-calibration 2026-12-12-calibration2 2026-12-12-calibration3

# 5. experimento final: 12 instâncias x 5 sementes (feito no adapa, 6 em paralelo)
.venv/bin/python experiments/run_heuristic.py 2026-12-12-final final --parallel 6 \
    --configs 0.7:0.05:budget:1
Rscript analysis/results.R 2026-12-12-final 2026-12-12-tl3600

# 6. documentos
(cd report && latexmk -pdf relatorio.tex)
(cd slides && latexmk -pdf apresentacao.tex)
```

Rodar uma instância isolada:

```sh
.venv/bin/python src/iga.py melhor.sol --seed 125 < instances/jifc01.dat
.venv/bin/python src/ilp.py melhor.sol --time-limit 3600 --log run.log < instances/jifc01.dat
```

## Decisões (para revisar)

Ver a seção "Decisões e pontos para revisar" no fim deste arquivo.
