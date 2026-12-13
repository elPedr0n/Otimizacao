# Análise do solver: `ilp.py` (Rayan) × `modelo.py` (Pedro)

Data: 12/12/2026. Branch `solver-fortalecimento-warmstart`.

> **Relatório:** a seção 4.4 nova ("Fortalecimento do modelo e solução inicial"), uma
> frase no fim da seção 2.1 e o parágrafo de trabalhos futuros da conclusão foram
> escritos em **azul** no `report/relatorio.tex`. O trecho removido da conclusão
> aparece em vermelho, marcado como "removido:". O PDF (`report/relatorio.pdf`, 10
> páginas) foi recompilado com essas marcações. Para aprovar, trocar os
> `{\color{blue} ...}` por texto normal e apagar o bloco "removido". Os `slides/`
> não foram alterados. No `TRABALHO.md`, só saiu a linha do item 14 sobre o warm
> start antigo.

> **Aprovado (13/12/2026):** o texto em azul virou texto normal no relatório e o
> bloco "removido" saiu.

> **Atualização:** os arquivos paralelos do Pedro (`src/modelo.py`,
> `src/rodar_solver.py`, `src/verificar.py`, `SOLVER.md` e `resultados/`) foram
> removidos depois desta análise (seção 7). Eles continuam no histórico do git:
> `git show 423df3c:src/modelo.py`, `git show 423df3c:SOLVER.md`,
> `git checkout 423df3c -- resultados/`.

## 1. Resumo

- Os dois solvers usam **o mesmo modelo** (fluxo de uma mercadoria + água compacta
  por dualidade). Diferem em dois detalhes de modelagem que só o `modelo.py` tinha:
  o **big-M apertado** e o **corte de vizinhança**.
- Essas duas melhorias foram levadas para o `src/ilp.py` como **opções desligadas por
  padrão** (`--bigm tight`, `--neighbor-cuts`). O modelo padrão continua idêntico ao
  do relatório, então as tabelas atuais não mudam.
- A validação contra força bruta continua sem divergências (300 instâncias, agora
  com 4 versões do modelo).
- **Relaxação linear:** o corte de vizinhança fecha em média **13,2%** da folga entre a
  relaxação e o melhor valor conhecido; o M apertado fecha só **1,3%**; juntos,
  **14,2%**.
- **No branch-and-bound** (600 s, mesma máquina e semente), o ganho é **pequeno e
  misto**: limitante melhor em 4 de 6 instâncias, valor melhor em 3 e pior em 1. O
  HiGHS gera os próprios cortes e compensa boa parte da diferença.
- **Warm start com o IGA final** (3600 s, 9 instâncias): o solver melhorou a solução
  do IGA **só na jifc09** (+29, ou 0,06%). Nas outras 8 terminou com a própria
  solução do IGA (seção 6b).
- **Recomendação:** manter o `ilp.py` como solver oficial e os resultados de 3600 s
  do relatório como estão. As opções ficam disponíveis e documentadas. O código
  duplicado (`modelo.py` etc.) foi removido (seção 7).

## 2. Diferenças entre os dois solvers

**Modelo:**

| Aspecto | `src/ilp.py` (Rayan, oficial) | `src/modelo.py` (Pedro) |
|---|---|---|
| Restrição da água | compacta (λ, μ) **ou** literal por pares (`--water pairs`) | compacta (u, v), mesma forma |
| Big-M do fluxo | n − 1 (como no `main.tex`) | K − 1, com K = máx. de setores que cabem em H |
| Corte $x_i \le \sum_{j\in N(i)} x_j$ | não tinha | ligado por padrão |
| Semente do HiGHS | 125 | 0 |
| Solução inicial (warm start) | não | `--inicial` |

**Infraestrutura:**

| Aspecto | `src/ilp.py` (Rayan, oficial) | `src/modelo.py` (Pedro) |
|---|---|---|
| Validação do modelo | `experiments/validate_ilp.py` (compacto = literal = força bruta) | só checa a solução final |
| Verificador | `src/check.py` (força bruta em F), chamado no `collect_solver.py` | `src/verificar.py` |
| Integração | `run_solver.sh` → `summary.csv` → `analysis/results.R` → relatório | `rodar_solver.py` → `resumo.csv` (fora do relatório) |

**Rodadas que já existiam** (não comparáveis diretamente: máquina, tempo e semente
diferentes):
- Rayan, 3600 s na máquina "adapa";
- Pedro, 1800 s no notebook.

O `modelo.py` teve limitante mais apertado em 8 de 11 instâncias com metade do tempo.
Os testes abaixo servem para separar o efeito real das melhorias do ruído dessas
diferenças.

## 3. O que foi alterado

| Arquivo | Mudança |
|---|---|
| `src/ilp.py` | `max_cardinality(inst)`; `build(..., bigm="n", neighbor_cuts=False)`; opções `--bigm {n,tight}` e `--neighbor-cuts`; o JSON de saída grava `bigm`, `bigm_value` e `neighbor_cuts`. Sem as opções, o modelo é o mesmo de antes (jifc08: 35909 colunas e 67816 linhas, iguais a `results/solver/2026-12-12-tl3600/jifc08.json`). |
| `experiments/validate_ilp.py` | Também compara `compact --bigm tight --neighbor-cuts` com a força bruta. |
| `src/ilp.py` (warm start) | Opção `--initial ARQ`: passa ao HiGHS os x da solução do arquivo (`setSolution`); o JSON grava `initial` e `initial_obj`. |
| `experiments/run_solver.sh` | 6º parâmetro opcional `EXTRA`, repassado ao `ilp.py`, e 7º parâmetro `INIT_DIR` (usa `INIT_DIR/jifcXX.sol` como `--initial`). Ambos gravados no `machine.txt`. |
| `experiments/best_iga_solutions.py` (novo) | Copia a melhor semente do IGA de cada instância para uma pasta, mais um `source.csv` com semente e SF. |
| `results/heuristic/2026-12-12-final-best/` (novo) | Melhor solução do IGA final por instância (saída do script acima). |
| `results/solver/2026-12-12-warm-iga-tl3600/` (novo) | Warm start com o IGA final, 3600 s, 9 instâncias. |
| `experiments/collect_solver.py` | Aceita rodadas com só algumas instâncias (pula as que não têm `.json`). |
| `experiments/root_bound.py` (novo) | Resolve só a relaxação linear das 12 instâncias nas 4 combinações de opções. |
| `results/analysis/root-bound.csv` (novo) | Saída do `root_bound.py`. |
| `results/solver/2026-12-12-strength-base-tl600/` (novo) | Rodada de 600 s, modelo padrão. |
| `results/solver/2026-12-12-strength-tight-cuts-tl600/` (novo) | Rodada de 600 s, com `--bigm tight --neighbor-cuts`. |

**Por que as melhorias são válidas:**
- **M apertado.** No argumento de corretude do relatório, o fluxo num arco é o tamanho
  de uma subárvore, no máximo $|C| - 1$. E $|C| \le K$, porque só o consumo normal
  dos setores de $C$ já tem que caber em $H$. Logo $M = K - 1$ não corta nenhuma
  solução inteira.
- **Corte de vizinhança.** Se $i \ne p$ está em $C$ e $C$ é conexo e contém $p$, então
  $i$ tem um vizinho em $C$. Para $x$ inteiro, o fluxo já implica isso; na
  relaxação, não.

## 4. Validação

```bash
.venv/bin/python experiments/validate_ilp.py 300
# 300 instances, 0 mismatches
```

São 300 instâncias aleatórias com n ≤ 11 e semente 125. Os ótimos do compacto, do
literal, do compacto com as melhorias e da força bruta coincidem em todas. Todas as
soluções das rodadas de 600 s passaram no `src/check.py`, chamado pelo
`collect_solver.py`.

## 5. Experimento 1: relaxação linear

Esse teste é determinístico, então não sofre ruído de semente nem de carga da
máquina. "Folga" = relaxação padrão − melhor valor conhecido; a tabela mostra quanto
dela cada variante fecha. O melhor valor conhecido é o máximo entre o BKV, a melhor
semente do IGA e a rodada de 3600 s do solver (`results/analysis/results-summary.csv`),
ou seja, só valores que aparecem no relatório. A tabela é a mesma da Tabela 4 do
relatório.

| Inst. | Melhor conhecido | Relaxação padrão | Folga | M apertado | Corte viz. | Ambos | Folga com ambos |
|---|---|---|---|---|---|---|---|
| jifc01 | 88063 | 92780 | 5,36% | 1,1% | 27,0% | 27,6% | 3,88% |
| jifc02 | 141500 | 150497 | 6,36% | 1,2% | 13,3% | 14,7% | 5,43% |
| jifc03 | 188385 | 208043 | 10,44% | 0,9% | 9,2% | 10,1% | 9,38% |
| jifc04 | 226846 | 252886 | 11,48% | 1,4% | 10,5% | 11,6% | 10,14% |
| jifc05 | 64342 | 70556 | 9,66% | 2,8% | 20,4% | 22,7% | 7,47% |
| jifc06 | 103748 | 112733 | 8,66% | 1,6% | 12,3% | 13,6% | 7,48% |
| jifc07 | 123522 | 138744 | 12,32% | 1,2% | 11,9% | 13,0% | 10,72% |
| jifc08 | 149418 | 167641 | 12,20% | 1,4% | 8,5% | 9,7% | 11,01% |
| jifc09 | 45384 | 46782 | 3,08% | 1,1% | 8,4% | 9,1% | 2,80% |
| jifc10 | 59401 | 61145 | 2,94% | 0,9% | 16,4% | 17,0% | 2,44% |
| jifc11 | 77850 | 82417 | 5,87% | 1,1% | 11,7% | 12,3% | 5,15% |
| jifc12 | 89732 | 95241 | 6,14% | 1,2% | 8,6% | 9,5% | 5,56% |
| **Média** | | | | **1,3%** | **13,2%** | **14,2%** | |

O valor exato de cada relaxação está em `results/analysis/root-bound.csv`. A tabela
acima foi calculada a partir dele.

**Leitura:**
- **O corte de vizinhança é o que importa.** O M apertado quase não muda nada.
- **A relaxação continua fraca nas instâncias grandes**: mesmo com as duas
  melhorias, a folga fica entre 10% e 11% em jifc04, 07 e 08. O gargalo é a
  formulação por fluxo em si.

## 6. Experimento 2: branch-and-bound, 600 s

**Configuração:**
- mesma máquina (notebook do Pedro, 12 núcleos lógicos, HiGHS 1.16.1), semente 125,
  1 thread por execução;
- as duas rodadas foram **simultâneas** (6 + 6 processos), então ambas sofreram a
  mesma carga;
- instâncias com n = 500 (jifc01, 05, 09) e n = 1000 (jifc02, 06, 10).

| Inst. | Valor padrão | Valor melhorado | Limitante padrão | Limitante melhorado | Nós (padrão / melhorado) |
|---|---|---|---|---|---|
| jifc01 | 87926 | **88021** | 89028 | **88854** | 10316 / 9781 |
| jifc02 | 406 | 406 | **146304** | 146362 | 716 / 953 |
| jifc05 | 63785 | **63849** | **66671** | 66861 | 3873 / 3015 |
| jifc06 | 542 | 542 | 109303 | **109239** | 277 / 577 |
| jifc09 | **45126** | 44980 | 46061 | **45797** | 3229 / 4006 |
| jifc10 | 461 | **58669** | 60255 | **60242** | 224 / 662 |

**Leitura:**
- **Limitante:** melhor em 4 de 6 instâncias. As diferenças são de até 0,6%, nos dois
  sentidos.
- **Valor:** melhor em 3 (com destaque para a jifc10, em que o padrão só achou uma
  solução quase trivial em 600 s), pior em 1 (jifc09) e igual em 2.
- **O ganho da relaxação linear (seção 5) quase some no branch-and-bound**, porque
  o HiGHS gera os próprios cortes na raiz e cobre parte do que a desigualdade
  acrescenta.
- **É uma semente só**, com tempo curto e a máquina cheia. A variação entre sementes
  num MIP costuma ser do mesmo tamanho dessas diferenças, então o resultado é
  **inconclusivo, levemente favorável** às melhorias.

## 6b. Experimento 3: warm start com o IGA final, 3600 s

**Configuração:**
- solução inicial: a melhor das 5 sementes do IGA final de cada instância
  (`results/heuristic/2026-12-12-final-best/`, gerada por
  `experiments/best_iga_solutions.py`; é a coluna "SF melhor" da tabela do relatório);
- instâncias: as 9 em que o IGA supera o solver na tabela do relatório (jifc02, 03,
  04, 06, 07, 08, 09, 11, 12);
- 3600 s, 1 thread, semente 125, modelo padrão, notebook do Pedro (Intel i5-12450H,
  15 GB), as 9 execuções ao mesmo tempo.

| Inst. | IGA (inicial) | Valor final | Limitante | Gap | Limitante sem warm start | Nós (warm / sem) |
|---|---|---|---|---|---|---|
| jifc02 | 141500 | 141500 | 145931 | 3,13% | 145184 | 6903 / 17855 |
| jifc03 | 188385 | 188385 | 203303 | 7,92% | 202591 | 5143 / 8570 |
| jifc04 | 226846 | 226846 | 244751 | 7,89% | 245280 | 2125 / 2261 |
| jifc06 | 103392 | 103392 | 108473 | 4,91% | 108939 | 2585 / 3555 |
| jifc07 | 123522 | 123522 | 132365 | 7,16% | 133073 | 1025 / 2062 |
| jifc08 | 149418 | 149418 | 162488 | 8,75% | 162585 | 160 / 241 |
| jifc09 | 45384 | **45413** | 45644 | 0,51% | 45603 | 29612 / 92412 |
| jifc11 | 77850 | 77850 | 80909 | 3,93% | 80911 | 533 / 914 |
| jifc12 | 89732 | 89732 | 93444 | 4,14% | 93349 | 222 / 184 |

"Sem warm start" = rodada principal de 3600 s (máquina do Rayan, 6 em paralelo).

**Leitura:**
- **O solver melhorou a solução do IGA só na jifc09**, em 0,06%. Nas outras 8
  terminou com a solução que recebeu.
- **Os limitantes ficaram a menos de 0,6% dos da rodada sem solução inicial**, para
  mais ou para menos. Como as máquinas e a carga são diferentes, isso é variação, e
  não efeito do warm start.
- **Menos nós explorados** na maioria: a máquina é mais lenta e estava com 9
  execuções simultâneas.
- **Conclusão:** uma boa solução inicial não destrava o branch-and-bound. O
  gargalo é o limitante (a relaxação do modelo de fluxo), e não a falta de boas
  soluções.

## 7. Conclusão e recomendação

1. **O solver oficial continua sendo o `src/ilp.py`.** A infraestrutura dele é mais
   completa e já está integrada ao relatório. As melhorias do `modelo.py` agora estão
   nele como opções.
2. **Não refazer a rodada de 3600 s do relatório.** O ganho medido não justifica
   trocar tabelas e figuras na véspera da entrega.
3. **Texto no relatório (em azul, para revisão):** a seção 4.4 nova traz a Tabela 4
   (relaxação linear), o resultado dos 600 s e o warm start com o IGA final; a
   conclusão troca os trabalhos futuros já testados (M justo e solução inicial) por
   uma formulação de conectividade mais forte.
4. **Limpeza (feita):** foram removidos os arquivos que o pipeline do Rayan
   substitui:

   | Removido | Substituído por |
   |---|---|
   | `src/modelo.py` | `src/ilp.py` (com `--bigm tight` e `--neighbor-cuts`) |
   | `src/rodar_solver.py` | `experiments/run_solver.sh` + `collect_solver.py` |
   | `src/verificar.py` | `src/check.py` |
   | `resultados/solver/` (1800 s) | `results/solver/2026-12-12-tl3600/` (3600 s) |
   | `resultados/tabela_solver.*` | `report/tables/results.tex` |
   | `SOLVER.md` | `TRABALHO.md` + este arquivo |

   O warm start antigo de `resultados/` (IGA **antigo**, 1800 s) foi substituído pela
   rodada com o IGA final (seção 6b). Os arquivos antigos podem ser recuperados com
   `git checkout 423df3c -- resultados/`.

   A menção ao warm start no item 14 do `TRABALHO.md` foi removida.

## 8. Como reproduzir

```bash
# validação (≈ 1,5 min)
.venv/bin/python experiments/validate_ilp.py 300

# relaxação linear, 12 instâncias × 4 variantes (≈ 1,5 min com 6 processos)
.venv/bin/python experiments/root_bound.py --parallel 6

# branch-and-bound, 600 s, padrão × melhorado, simultâneos (≈ 10 min)
I="jifc01 jifc05 jifc09 jifc02 jifc06 jifc10"
experiments/run_solver.sh 2026-12-12-strength-base-tl600 600 6 compact "$I" "" &
experiments/run_solver.sh 2026-12-12-strength-tight-cuts-tl600 600 6 compact "$I" "--bigm tight --neighbor-cuts" &
wait
.venv/bin/python experiments/collect_solver.py 2026-12-12-strength-base-tl600
.venv/bin/python experiments/collect_solver.py 2026-12-12-strength-tight-cuts-tl600

# warm start com o IGA final, 3600 s, 9 instâncias ao mesmo tempo (≈ 1 h)
.venv/bin/python experiments/best_iga_solutions.py 2026-12-12-final results/heuristic/2026-12-12-final-best
experiments/run_solver.sh 2026-12-12-warm-iga-tl3600 3600 9 compact \
    "jifc02 jifc03 jifc04 jifc06 jifc07 jifc08 jifc09 jifc11 jifc12" "" \
    results/heuristic/2026-12-12-final-best
.venv/bin/python experiments/collect_solver.py 2026-12-12-warm-iga-tl3600

# uma instância com as melhorias
.venv/bin/python src/ilp.py melhor.sol --time-limit 3600 --bigm tight --neighbor-cuts < instances/jifc01.dat
```

## 9. Commits

Tudo está na branch `solver-fortalecimento-warmstart` (a partir do `main`, sem
merge). Os `.log` das rodadas novas foram adicionados com `git add -f`, porque o
`.gitignore` ignora `*.log` (como o Rayan fez com os logs da rodada principal).

Como o Rayan mantém o pipeline, vale avisar a ele das mudanças no `ilp.py` e nos
scripts de `experiments/`. Elas não alteram o comportamento padrão.
