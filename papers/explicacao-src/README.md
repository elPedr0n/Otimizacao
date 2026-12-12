# Fontes das páginas de explicação do IGA

Scripts que geram as páginas HTML em `papers/` a partir de `src/iga.py`.
Rodar todos os comandos da raiz do repositório.

| arquivo | o que faz |
|---|---|
| `linefind.py` | acha números de linha do `iga.py` por textos únicos (com asserts) |
| `gen_code_page.py` | gera `papers/explicacao-iga-codigo.html` (código comentado) |
| `trace_iga.py` | roda o `iga.py` instrumentado e grava `trace.json` |
| `template.html` | modelo da página com o player e os gráficos |
| `build_page.py` | junta `template.html` + `trace.json` + `iga.py` em `papers/apresentacao-iga.html` |
| `shoot.sh` | grava `papers/media/iga-passo-a-passo.mp4` e `.gif` |
| `trace.json` | saída do `trace_iga.py` usada na página atual |

`papers/explicacao-iga.html` é escrita à mão (não é gerada). A tabela de
linhas da seção 12 dela vale para o commit `d324f8e`.

## Código comentado

    python3 papers/explicacao-src/gen_code_page.py src/iga.py papers/explicacao-iga-codigo.html

Se o `iga.py` mudar de um jeito que um texto procurado sumir ou repetir,
o script para com `AssertionError` em vez de gerar números errados.

## Página com o player

    python3 -I papers/explicacao-src/trace_iga.py . papers/explicacao-src/trace.json
    python3 papers/explicacao-src/build_page.py papers/explicacao-src/trace.json \
        src/iga.py papers/explicacao-src/template.html papers/apresentacao-iga.html

O `trace_iga.py` leva uns 2 minutos: roda o exemplo pequeno e depois
`jifc01` e `jifc04` com os valores padrão (destruição `budget`, reposição
ligada, alpha 0,7, beta 0,05, semente 125, 60 s cada). Os gráficos dependem do
tempo, então o número de iterações muda um pouco entre máquinas. Para
testar só o exemplo pequeno (sem os gráficos), use `TOY_ONLY=1`.

## Vídeo e gif

    bash papers/explicacao-src/shoot.sh

Precisa do Google Chrome (caminho em `CHROME`, padrão o do macOS) e do
`ffmpeg`. Tira um print por passo do player (`#v=1&f=N`) e sobrescreve os
arquivos em `papers/media/`. Leva alguns minutos.
