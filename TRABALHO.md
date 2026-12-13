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

# 4. calibração: grade completa, 144 configurações (adapa, 8 em paralelo)
#    (as rodadas antigas 2026-12-12-calibration* e 2026-12-13-calibration4,
#    feitas no Mac M4, ficam no repositório mas não entram no relatório)
#    argv completo em results/heuristic/2026-12-13-calibration-full/machine.txt
.venv/bin/python experiments/check_heuristic.py 2026-12-13-calibration-full
.venv/bin/python analysis/calibration_full.py 2026-12-13-calibration-full
Rscript analysis/calibration.R 2026-12-13-calibration-full
#    as duas melhores empatam: experimentos finais também com leaves
#    (adapa, 8 em paralelo): 60 s, alpha 0, variantes e 1200 s
experiments/rerun_leaves.sh
.venv/bin/python analysis/compare_configs.py 2026-12-13-final-leaves 2026-12-12-final
.venv/bin/python analysis/compare_configs.py 2026-12-13-final-t1200-leaves 2026-12-12-final-t1200-r2
#    warm start com a melhor solução do leaves de 60 s (Mac M4)
.venv/bin/python experiments/best_iga_solutions.py 2026-12-13-final-leaves results/heuristic/2026-12-13-final-leaves-best
experiments/run_solver.sh 2026-12-13-warm-iga-leaves-tl3600-r2 3600 8 compact \
    "jifc02 jifc03 jifc04 jifc06 jifc07 jifc08 jifc11 jifc12" "" results/heuristic/2026-12-13-final-leaves-best

# 5. experimento final: 12 instâncias x 5 sementes, 1200 s (feito no adapa, 5 em paralelo)
.venv/bin/python experiments/run_heuristic.py 2026-12-12-final-t1200-r2 final --parallel 5 \
    --configs 0.7:0.05:budget:1 --max-time 1200 --mni 20000
.venv/bin/python experiments/check_heuristic.py 2026-12-12-final-t1200-r2
#    rodada de 60 s usada para comparação (adapa, 6 em paralelo)
.venv/bin/python experiments/run_heuristic.py 2026-12-12-final final --parallel 6 \
    --configs 0.7:0.05:budget:1
Rscript analysis/results.R 2026-12-12-final-t1200-r2 2026-12-12-tl3600 2026-12-12-final
#    IGA puro (alpha = 0), 60 s, mesma máquina, para comparar com a rodada de 60 s
.venv/bin/python experiments/run_heuristic.py 2026-12-13-final-alpha0 final --parallel 6 \
    --configs 0:0.05:budget:1
.venv/bin/python experiments/check_heuristic.py 2026-12-13-final-alpha0

# 5b. restrição de água literal (adapa): n = 500 e depois n >= 1000 com limite de 40 GB
experiments/run_solver.sh 2026-12-12-pairs-tl3600 3600 3 pairs "jifc01 jifc05 jifc09"
experiments/run_pairs_large.sh 2026-12-12-pairs-large-tl3600 3600 40

# 5c. fortalecimento do modelo e warm start (Pedro): ver ANALISE_SOLVER.md, seção 8
.venv/bin/python analysis/root_bound_table.py 2026-12-12-final-t1200-r2

# 6. documentos (as figuras dos slides saem dos mesmos scripts R)
(cd slides && python3 tabela_resultados.py 2026-12-12-final-t1200-r2)
(cd report && latexmk -pdf relatorio.tex)
(cd slides && latexmk -pdf apresentacao.tex)
```

Rodar uma instância isolada:

```sh
.venv/bin/python src/iga.py melhor.sol --seed 125 < instances/jifc01.dat
.venv/bin/python src/ilp.py melhor.sol --time-limit 3600 --log run.log < instances/jifc01.dat
```

Reprodutibilidade: com a mesma semente, uma execução que para pelas 1000
iterações sem melhora é idêntica em qualquer máquina (conferido: jifc05,
semente 125, Mac e adapa dão a mesma solução, SF 63050, 2243 iterações).
Execuções que param pelo tempo limite dependem da velocidade da máquina.

## Resultados principais

- HiGHS (3600 s, 1 thread): ótimo só na jifc01 (88063 = BKV, 833 s). Acima do
  BKV em jifc02, jifc05, jifc10. Com n >= 1500 fraco: jifc04 gap 161%,
  jifc07/08/11/12 só acha soluções com esplendor <= 377.
- IGA (1200 s, 5 sementes): melhoria média SF/SI de 8,82%; média das
  sementes acima do BKV em 10 instâncias (melhor semente em 11); desvio médio
  -2,69%; jifc01 a 1,23% do ótimo (preso em ótimo local: 5 de 5 sementes param
  por iterações). Melhor que o solver em 10 das 12 (solver vence 01 e 05).
  Com 60 s: desvio médio -1,50%, 7 acima do BKV, melhor que o solver em 9.
- IGA puro (alpha = 0, 60 s): desvio médio 1,04% contra -1,50% com alpha 0,7;
  alpha 0,7 melhor em 10 de 12; 28 de 60 execuções param por iterações (8 com 0,7).
- Restrição (3) literal: n = 500 pior que a compacta (Tabela 2); n = 1000
  passa a hora inteira no pré-processamento; n >= 1500 MemoryError (40 GB).
- Todas as soluções (12 do solver, 60 + 60 da heurística) passaram no
  `src/check.py`; todos os valores do IGA ficam abaixo do limite do solver.

## Decisões e pontos para revisar

1. **Restrição de água no solver.** A (3) literal tem n(n-1)/2 linhas com
   n coeficientes (4e9 para n = 2000): não dá para montar. O `ilp.py` usa a
   forma equivalente com lambda (segundo maior f) e mu_i (excesso), com prova
   no relatório (seção 2.1) e validação contra a (3) literal e força bruta
   (`experiments/validate_ilp.py`). A formulação do relatório continua a do
   `papers/main.tex`. Se preferir não usar lambda/mu, a alternativa seria
   gerar as linhas de (3) sob demanda.
2. **Destruição.** A proposta (k setores com subárvore) remove em média 92%
   de C com beta = 0,3 (`results/analysis/destroy-fraction.csv`). Foram
   criados os modos `leaves` e `budget`; a calibração escolheu `budget`.
3. **Movimento novo: reposição (`refill`).** Não estava na proposta. Tira
   uma folha, completa com o guloso e só aceita se melhorar. Motivo: a
   heurística gastava mais água com f1 + f2 que o solver (1837 vs 1685 na
   jifc01, numa execução exploratória com o código antigo, não versionada).
   Reduziu o desvio em 17 de 18 pares de configurações (0,80 ponto
   percentual em média) na calibração.
4. **Parâmetros finais** (padrão do `iga.py`): alpha 0,7, beta 0,05,
   destroy budget, refill ligado, parada 60 s ou 1000 iterações (padrão,
   calibração); experimento final com 1200 s e 20000 iterações, a pedido.
   A diferença entre as melhores configurações é menor que a variação entre
   sementes (dito no relatório).
5. **Sementes**: 125, 625, 3125, 15625, 78125 (125 e potências de 5).
6. **Tempo do solver**: o site não define; usei 3600 s, 1 thread.
7. **Máquinas**: solver e experimento final no adapa (Ryzen AI 7 350, 6
   execuções simultâneas); calibração no Mac M4 (4 simultâneas). A primeira
   rodada de calibração rodou antes da opção `--refill` existir (equivale a
   refill desligado).
8. **SBPO**: o pacote LaTeX oficial não pôde ser baixado (Overleaf pede
   login). O preâmbulo segue as regras do modelo Word 2026 (A4, margens
   3,3/2,5/2,9 cm, Times 11, sem número de página, resumo; o abstract em inglês foi retirado a pedido).
9. **Nome do autor**: relatório e slides usam o nome completo, "Rayan Raddatz
   de Matos", como na lista de grupos do site.
10. **Apresentação**: duração não definida no site; slides com ~16-20
    quadros. Confirmar a duração com o professor.
11. **Parte do solver**: o combinado era o Pedro fazer o solver; o
    `src/ilp.py` foi feito agora para fechar o trabalho. Alinhar com ele.
12. As páginas HTML de explicação foram atualizadas para o código final
    (geradores em `papers/explicacao-src/`).
13. **Declaração de IA** (fim do relatório): descreve o uso real (agentes
    implementaram código, experimentos e rascunhos). Ajustar a redação com o
    Pedro antes de entregar; ela diz que os autores revisaram tudo.
14. **Arquivos antigos** `src/jifc_iga.py` e `src/solucao.py` foram removidos
    a pedido (2026-12-12); continuam no histórico (`git show 89e6d5e:src/jifc_iga.py`).
15. **SBPO**: a primeira página não tem e-mails nem "Tópicos"; adicionar se
    o professor exigir.
16. **Branch**: tudo está em `trabalho-final` (a partir de `iga-rewrite`),
    sem push e sem merge.
17. **alpha/beta variáveis** (2026-12-12, a pedido): testadas (a) alpha
    0,9 -> 0,3 linear no tempo e (b) beta dobrando a cada 200 iterações sem
    melhora até 0,3. Nenhuma melhorou (desvio 0,00% fixo, 0,03% (b), 0,14%
    (a); 6 execuções cada, Mac). Mantidos fixos; opções `--alpha-end`,
    `--beta-max`, `--beta-step` em `src/iga.py`, desligadas por padrão.
    Reproduzir: `.venv/bin/python experiments/run_heuristic.py RUN variants
    --configs "0.7:0.05:budget:1,0.9:0.05:budget:1:0.3:-,0.7:0.05:budget:1:-:0.3"`
    e `experiments/summarize_variants.py RUN`. Texto em 4.2 do relatório.
