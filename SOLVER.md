# Solver: modelo do JIFC no HiGHS

Este documento registra o que foi alterado na formulação (`papers/main.tex`) para
que o modelo rode no solver, como o modelo está implementado e como os experimentos
estão sendo executados.

## 1. Mudanças na formulação

A formulação de `papers/main.tex` (fluxo de uma mercadoria a partir do Palácio +
restrição da água por pares) está correta, mas não é implementável nas instâncias
do trabalho. Foram feitas três mudanças: uma necessária e duas que fortalecem a
relaxação linear.

### 1.1 Restrição da água em forma compacta (necessária)

**Problema.** A restrição (`eq:agua`) tem uma linha para cada par $T \subseteq S$,
$|T| = 2$, e cada linha tem até $n$ coeficientes ($\sum_i a_i x_i$). Com $n = 2000$
isso dá cerca de $2 \times 10^6$ restrições e na ordem de $4 \times 10^9$ coeficientes
não nulos, o que não cabe na memória.

**Solução.** Para $x$ fixo, o termo que a restrição precisa limitar é a soma dos dois
maiores $f_j x_j$, que é o valor do PL

$$\max \Big\{ \sum_j f_j x_j z_j : \sum_j z_j \le 2,\ 0 \le z_j \le 1 \Big\}.$$

A matriz desse PL é totalmente unimodular, então o ótimo é inteiro e vale exatamente
a soma dos dois maiores $f_j x_j$. Pelo dual, introduzimos $u \ge 0$ (dual de
$\sum_j z_j \le 2$) e $v_j \ge 0$ (dual de $z_j \le 1$):

$$\min \Big\{ 2u + \sum_j v_j : u + v_j \ge f_j x_j,\ u, v \ge 0 \Big\}.$$

Como o dual é de minimização, basta exigir que alguma solução dual caiba em $H$, e a
restrição (`eq:agua`) é substituída por

$$\sum_{i \in S} a_i x_i + 2u + \sum_{j \in S} v_j \le H,$$
$$v_j \ge f_j x_j - u \quad \forall j \in S, \qquad u \ge 0,\ v_j \ge 0.$$

Isso troca $O(n^2)$ linhas por $n + 1$ linhas e $n + 1$ variáveis contínuas a mais.
Linhas com $f_j = 0$ são omitidas, já que $v_j \ge 0$ basta nesse caso.

**Equivalência.** O argumento de dualidade vale para qualquer $x \in [0,1]^n$, não só
para $x$ inteiro. Portanto a forma compacta é equivalente à formulação por pares
também na relaxação linear: o limitante da relaxação é o mesmo.

### 1.2 Big-M do fluxo mais apertado

Em (`eq:capi`)–(`eq:capj`) o coeficiente era $n - 1$. O fluxo num arco é no máximo
$|C| - 1$, e $|C|$ é limitado pelo consumo normal: com $p$ obrigatório,

$$|C| \le K := 1 + \max\Big\{k : a_p + \textstyle\sum \text{dos } k \text{ menores } a_i\ (i \ne p) \le H\Big\}.$$

O modelo usa $M = K - 1$. Exemplos: jifc01 tem $M = 152$ (antes 499); jifc08 tem
$M = 412$ (antes 1999).

### 1.3 Desigualdade válida de vizinhança (ligada por padrão)

$$x_i \le \sum_{j \in N(i)} x_j \quad \forall i \in S \setminus \{p\}$$

Ela diz que todo setor cultivado diferente do Palácio tem um vizinho cultivado. É
implicada pelo fluxo em soluções inteiras, mas não na relaxação linear, onde o fluxo
com big-M pode ser fracionário. Num teste de 60 s na jifc01, o gap caiu de 2,50% para
1,91% (uma execução só, então é indício e não conclusão). Pode ser desligada com
`--sem-cortes`.

### Modelo final implementado

$$
\begin{aligned}
\max\quad & \textstyle\sum_{i \in S} e_i x_i \\
\text{s.a.}\quad & x_p = 1 \\
& \textstyle\sum_{i} a_i x_i + 2u + \sum_j v_j \le H \\
& v_j + u - f_j x_j \ge 0 && \forall j \in S,\ f_j > 0 \\
& \textstyle\sum_{(j,i) \in \delta^-(i)} g_{ji} - \sum_{(i,j) \in \delta^+(i)} g_{ij} = x_i && \forall i \in S \setminus \{p\} \\
& g_{ij} \le M x_i,\quad g_{ij} \le M x_j && \forall (i,j) \in A \\
& x_i \le \textstyle\sum_{j \in N(i)} x_j && \forall i \in S \setminus \{p\} \\
& x \in \{0,1\}^n,\quad g \ge 0,\quad u \ge 0,\quad v \ge 0
\end{aligned}
$$

Tamanho na maior instância (jifc08, $n = 2000$, 15954 portões): 69770 linhas,
35908 colunas (1999 binárias), 237016 não nulos.

> **Pendente:** atualizar a seção Formulação de `papers/main.tex` com 1.1–1.3.

## 2. Implementação

| Arquivo | Função |
|---|---|
| `src/modelo.py` | Lê a instância, monta o modelo acima na API do HiGHS, resolve, valida e grava a solução. |
| `src/rodar_solver.py` | Roda `modelo.py` em várias instâncias em paralelo e gera `resultados/solver/resumo.csv`. |
| `requirements.txt` | Dependências: `highspy==1.16.1`, `numpy==2.5.5`. |

Detalhes de `modelo.py`:

- Segue a convenção do trabalho: a instância vem pela entrada padrão, o primeiro
  argumento é o arquivo onde a melhor solução é gravada (um setor por linha) e a
  solução também é impressa na saída padrão.
- Portões repetidos ou laços ($i = j$) na instância são descartados na leitura.
- A matriz é montada de uma vez (`addRows` com vetores esparsos), e a montagem leva
  cerca de 0,1 s mesmo na maior instância.
- `mip_rel_gap = 0`: o solver só para por otimalidade comprovada ou por tempo.
- Ao final, a solução é **verificada por fora do modelo** (Palácio em $C$, $C$ conexo,
  $\sum_{C} a_i$ + dois maiores $f_i$ em $C$ $\le H$), e o resultado aparece em `valido=`.
- O resumo vai para a saída de erro:
  `valor=… limitante=… gap=…% tempo=…s montagem=…s nos=…`.
- **Gap** = (limitante − valor) / valor, a mesma definição usada no log do HiGHS
  (e no Gurobi).

Opções:

| Opção | Default | Descrição |
|---|---|---|
| `saida` | (obrigatória) | Arquivo da melhor solução. |
| `--tempo` | 600 | Limite de tempo em segundos. |
| `--log` | (nenhum) | Arquivo para o log completo do HiGHS. |
| `--threads` | 1 | Threads do HiGHS. |
| `--seed` | 0 | Semente do HiGHS (`random_seed`). |
| `--heuristicas` | 0.05 | `mip_heuristic_effort` do HiGHS. |
| `--inicial` | (nenhum) | Solução inicial (um setor por linha, p.ex. a saída do IGA). Só $x$ é fixado; o HiGHS completa $g, u, v$ resolvendo um PL. |
| `--sem-cortes` | desligado | Remove a desigualdade de vizinhança (1.3). |

## 3. Como rodar

```bash
# uma vez
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

# uma instância
.venv/bin/python src/modelo.py sol.txt --tempo 1800 --log jifc01.log < instances/jifc01.dat

# todas as instâncias (o que está sendo usado no relatório)
.venv/bin/python src/rodar_solver.py --tempo 1800 --paralelo 6

# com solução inicial do IGA
python3 src/jifc_iga.py instances/jifc08.dat --output iga08.txt
.venv/bin/python src/modelo.py sol.txt --tempo 1800 --inicial iga08.txt < instances/jifc08.dat
```

Saídas de `rodar_solver.py`, em `resultados/solver/`:

- `jifcXX.log`: log completo do HiGHS;
- `jifcXX.sol`: melhor solução encontrada;
- `jifcXX.txt`: resumo impresso pelo modelo;
- `resumo.csv`: uma linha por instância (`instancia, bkv, valor, limitante, gap, tempo, status, valido`);
- `execucao.out`: saída do script.

## 4. Configuração experimental (rodada principal)

| Item | Valor |
|---|---|
| Solver | HiGHS 1.16.1 (via `highspy`), Python 3.12.3 |
| Limite de tempo | 1800 s por instância |
| Threads | 1 por instância |
| Paralelismo | 6 instâncias simultâneas |
| Semente | 0 |
| `mip_heuristic_effort` | 0.05 (default do HiGHS) |
| Cortes de vizinhança | ligados |
| Solução inicial | nenhuma (solver puro) |
| Máquina | Linux, 12 núcleos lógicos, 15 GB de RAM |

A rodada foi iniciada em 12/12/2026, com tempo total previsto de cerca de 1 h
(12 instâncias × 30 min ÷ 6 em paralelo). Rodar 6 instâncias ao mesmo tempo pode
deixar cada uma um pouco mais lenta do que se rodasse sozinha; isso deve ser
mencionado no relatório.

## 5. Observações dos testes preliminares

| Teste | Resultado |
|---|---|
| jifc01, 60 s, sem cortes | 87518, limitante 89806, gap 2,6% |
| jifc01, 60 s, com cortes | 87908, limitante 89622, gap 1,9% (BKV 88063) |
| jifc08, 120 s | Ainda na raiz; só a solução trivial {p} (valor 131); limitante ≈ 162600 (BKV 141621) |
| jifc08, 120 s, `--heuristicas 0.3` | Igual: nenhuma solução nova |
| jifc08, 120 s, `--inicial` (IGA 30 s = 138549) | 138549, limitante 162629, gap 17,4% |

Nas instâncias de 500 setores, o solver chega perto do BKV em segundos. Nas de 2000
setores, a raiz (PL + cortes) leva minutos e as heurísticas primais do HiGHS não
encontram soluções boas cedo. O gap da relaxação linear na raiz fica em torno de 15%
do BKV. É provável que as instâncias grandes terminem os 30 min com gap alto, o que
reforça a motivação para a heurística.

## 6. Resultados da rodada principal (solver puro)

Configuração da seção 4. Os arquivos estão em `resultados/solver/`. O gap é
(limitante − valor)/valor.

| Instância | BKV | Valor | Limitante | Gap | Tempo (s) | Status |
|---|---|---|---|---|---|---|
| jifc01 | 88063 | **88063** | 88063 | 0,00% | 457 | Ótimo |
| jifc02 | 136257 | 117755 | 146243 | 24,19% | 1800 | Limite de tempo |
| jifc03 | 186418 | **194440** | 202403 | 4,10% | 1800 | Limite de tempo |
| jifc04 | 209722 | 868 | 244495 | — | 1800 | Limite de tempo |
| jifc05 | 62273 | **64084** | 66050 | 3,07% | 1800 | Limite de tempo |
| jifc06 | 103748 | **104953** | 108664 | 3,54% | 1800 | Limite de tempo |
| jifc07 | 118878 | 106 | 132496 | — | 1800 | Limite de tempo |
| jifc08 | 141621 | 131 | 161961 | — | 1800 | Limite de tempo |
| jifc09 | 45345 | **45461** | 45501 | 0,09% | 1800 | Limite de tempo |
| jifc10 | 59368 | **59449** | 60095 | 1,09% | 1800 | Limite de tempo |
| jifc11 | 76498 | 364 | 80895 | — | 1800 | Limite de tempo |
| jifc12 | 88180 | 377 | 93420 | — | 1800 | Limite de tempo |

Em negrito, os valores iguais ou acima do BKV. Nas instâncias marcadas com "—", o
solver só encontrou a solução trivial ($C = \{p\}$) em 30 min: a raiz (PL + cortes)
consome quase todo o tempo. O gap nesses casos não tem significado. Os limitantes
continuam válidos e servem como cota superior.

## 7. Checagem dos resultados acima do BKV

Em 5 instâncias (jifc03, 05, 06, 09, 10) o solver passou do BKV do enunciado, por
+0,14% a +4,30%. Isso foi checado de três formas:

1. **Verificador independente.** `src/verificar.py` não usa nenhum código do
   `modelo.py`: tem leitor de instância próprio, BFS a partir do Palácio e o pior caso
   da água (soma de $a_i$ mais os dois maiores $f_i$ em $C$). As 12 soluções são
   válidas:
   ```
   python3 src/verificar.py --todas instances resultados/solver
   ```
2. **Instâncias idênticas às oficiais.** As 12 instâncias de `instances/` têm o mesmo
   md5 dos arquivos de `github.com/mrpritt/co-datasets/tree/main/jifc`, às quais os
   BKVs se referem.
3. **Mesma interpretação do problema.** Na jifc01, o solver provou otimalidade com
   valor 88063, exatamente o BKV. Se o modelo interpretasse o problema de outra forma,
   mais relaxada ou mais restrita, seria improvável coincidir com o BKV justo na
   instância resolvida até o ótimo.

Conclusão: os BKVs do enunciado não são ótimos (provavelmente vêm de uma heurística),
e os valores acima deles são soluções válidas. Além disso, os limitantes do solver
(p.ex. 202403 na jifc03) mostram quanto ainda se poderia ganhar.

## 8. Rodada complementar com warm start do IGA

**Objetivo.** Nas instâncias em que o solver puro não encontrou solução útil
(jifc04, 07, 08, 11, 12) ou encontrou uma fraca (jifc02), dar ao HiGHS a solução do
IGA como ponto de partida. Isso mostra se o solver consegue melhorá-la e quanto o
limitante garante sobre ela. **É um experimento complementar:** a tabela do
relatório usa a rodada pura (seção 6).

**Soluções iniciais** (`resultados/iga_inicial/`): uma execução do IGA por instância,
com `--max-time 300 --seed 42` e os demais parâmetros no padrão (alpha 0.1, beta 0.3,
200 iterações sem melhora, busca local ligada). As 6 soluções passaram no
`verificar.py`.

```bash
python3 src/jifc_iga.py instances/jifcXX.dat --max-time 300 --seed 42 \
    --output resultados/iga_inicial/jifcXX.txt > resultados/iga_inicial/jifcXX.out
```

| Instância | BKV | IGA SI | IGA SF | SF vs BKV |
|---|---|---|---|---|
| jifc02 | 136257 | 131356 | 134476 | −1,31% |
| jifc04 | 209722 | 201807 | 209698 | −0,01% |
| jifc07 | 118878 | 114192 | 115073 | −3,20% |
| jifc08 | 141621 | 133265 | 139674 | −1,38% |
| jifc11 | 76498 | 74771 | 76031 | −0,61% |
| jifc12 | 88180 | 86578 | 88349 | +0,19% |

**Rodada do solver** (`resultados/solver_warm/`): mesma configuração da seção 4
(1800 s, 1 thread, 6 em paralelo, semente 0), mais `--inicial`. O modelo fixa só as
variáveis $x$ da solução do IGA, e o HiGHS completa $g, u, v$ resolvendo um PL.

```bash
.venv/bin/python src/rodar_solver.py --tempo 1800 --paralelo 6 \
    --saida resultados/solver_warm --inicial-dir resultados/iga_inicial \
    instances/jifc02.dat instances/jifc04.dat instances/jifc07.dat \
    instances/jifc08.dat instances/jifc11.dat instances/jifc12.dat
```

**Resultados** (12/12/2026; `verificar.py` aprova as 6 soluções):

| Instância | BKV | Inicial (IGA) | Valor final | Limitante | Gap | Limitante (puro) | Nós (warm / puro) |
|---|---|---|---|---|---|---|---|
| jifc02 | 136257 | 134476 | 134476 | 145319 | 8,06% | 146243 | 154 / 258 |
| jifc04 | 209722 | 209698 | 209698 | 244775 | 16,73% | 244495 | 966 / 565 |
| jifc07 | 118878 | 115073 | 115073 | 132562 | 15,20% | 132496 | 6315 / 193 |
| jifc08 | 141621 | 139674 | 139674 | 162111 | 16,06% | 161961 | 933 / 974 |
| jifc11 | 76498 | 76031 | 76031 | 80890 | 6,39% | 80895 | 1399 / 203 |
| jifc12 | 88180 | 88349 | 88349 | 93437 | 5,76% | 93420 | 4417 / 346 |

**Leitura:**

- **O solver não melhorou nenhuma solução do IGA em 30 min.** Nessas instâncias, o
  valor que o HiGHS consegue entregar é exatamente o que recebeu da heurística.
- **O limitante praticamente não muda com o warm start.** As diferenças em relação à
  rodada pura ficam abaixo de 0,7% e vão nos dois sentidos, o que é variação entre
  execuções paralelas. Uma boa solução inicial ajuda a podar nós (mais nós explorados
  em jifc07, 11 e 12), mas não fecha a distância até o limitante: o gargalo é a
  relaxação linear fraca da formulação por fluxo com big-M.
- **Gaps de 6% a 17% são, em grande parte, culpa do limitante, não do IGA.** Onde o
  solver resolveu bem (instâncias de 500 setores) o ótimo ficou muito perto do valor
  encontrado. Nas grandes, não há como saber quanto do gap é folga real.
- **Para o relatório:** nas instâncias de 1500 e 2000 setores, o IGA encontra em
  5 min soluções que o solver não encontra sozinho e não consegue melhorar em 30 min. Isso
  justifica o uso da metaheurística. Os limitantes do solver servem como cota superior
  na tabela.

## 9. Pendências

- [x] Tabela do solver: `python3 src/tabela_solver.py` gera
      `resultados/tabela_solver.md` e `resultados/tabela_solver.tex` (pronta para
      `\input` no relatório) a partir dos `resumo.csv`.
- [ ] Juntar com as colunas da heurística (SI, SF, melhoria, desvio, tempo) quando os
      experimentos do IGA estiverem prontos.
- [ ] Atualizar a seção Formulação de `papers/main.tex` com as mudanças da seção 1.
- [ ] Atualizar o BKV usado no cálculo do desvio da heurística? O enunciado define o
      BKV, mas onde o solver achou valor maior vale mencionar no relatório (e talvez
      também comparar com o melhor valor conhecido por nós).
