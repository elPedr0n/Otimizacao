ll# Resultados do solver (HiGHS 1.16.1, 1800 s, 1 thread)

| Instância | n | portões | BKV | Valor | Desvio BKV | Limitante | Gap | Tempo (s) | Warm: inicial = final | Warm: limitante | Warm: gap |
|---|---|---|---|---|---|---|---|---|---|---|---|
| jifc01 | 500 | 2802 | 88.063 | **88.063 (ótimo)** | 0,00% | 88.063 | 0,00% | 457 | — | — | — |
| jifc02 | 1000 | 6543 | 136.257 | 117.755 | 13,58% | 146.243 | 24,19% | 1800 | 134.476 | 145.319 | 8,06% |
| jifc03 | 1500 | 10455 | 186.418 | **194.440** | -4,30% | 202.403 | 4,10% | 1800 | — | — | — |
| jifc04 | 2000 | 14578 | 209.722 | 868 | 99,59% | 244.495 | — | 1801 | 209.698 | 244.775 | 16,73% |
| jifc05 | 500 | 2837 | 62.273 | **64.084** | -2,91% | 66.050 | 3,07% | 1800 | — | — | — |
| jifc06 | 1000 | 7892 | 103.748 | **104.953** | -1,16% | 108.664 | 3,54% | 1800 | — | — | — |
| jifc07 | 1500 | 10385 | 118.878 | 106 | 99,91% | 132.496 | — | 1800 | 115.073 | 132.562 | 15,20% |
| jifc08 | 2000 | 15954 | 141.621 | 131 | 99,91% | 161.961 | — | 1800 | 139.674 | 162.111 | 16,06% |
| jifc09 | 500 | 2912 | 45.345 | **45.461** | -0,26% | 45.501 | 0,09% | 1800 | — | — | — |
| jifc10 | 1000 | 6463 | 59.368 | **59.449** | -0,14% | 60.095 | 1,09% | 1800 | — | — | — |
| jifc11 | 1500 | 10348 | 76.498 | 364 | 99,52% | 80.895 | — | 1800 | 76.031 | 80.890 | 6,39% |
| jifc12 | 2000 | 14513 | 88.180 | 377 | 99,57% | 93.420 | — | 1800 | **88.349** | 93.437 | 5,76% |

- **Valor, limitante, gap, tempo:** rodada pura do solver, sem solução inicial.
- **Desvio BKV** = (BKV − valor) / BKV; negativo significa acima do BKV.
- **Gap** = (limitante − valor) / valor. "—": o solver só encontrou a solução trivial C = {p} em 1800 s, e o gap não tem significado.
- **Warm:** rodada complementar com a solução do IGA (seed 42, 300 s) como ponto de partida, só nas instâncias em que a rodada pura falhou ou ficou fraca. Em nenhuma delas o solver melhorou a solução inicial; o valor final é o do IGA.
- Em negrito: valores iguais ou acima do BKV (todas as soluções conferidas com `src/verificar.py`).
