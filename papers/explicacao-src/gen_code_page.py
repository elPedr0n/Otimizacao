#!/usr/bin/env python3
"""Generate an annotated HTML walkthrough of src/iga.py.

Every line number in the page is computed from the source with
linefind.Src (unique strings + asserts), so a change in iga.py either
moves the numbers or stops this script with an error.

Usage (from the repo root):
  python3 papers/explicacao-src/gen_code_page.py src/iga.py \
      papers/explicacao-iga-codigo.html
"""
import html
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from linefind import Src, iga_refs, r  # noqa: E402

src_path, out_path = sys.argv[1], sys.argv[2]
S = Src(src_path)
lines = S.lines

R, L = iga_refs(S)

# ---------------------------------------------------------------- texts

ig = '<a href="#iterated_greedy">'
mn = '<a href="#main">'

B = [
("cabecalho", "Cabeçalho e imports",
 f"""<p>A docstring resume o algoritmo, as convenções do professor e os valores padrão escolhidos na calibração (α = 0,7, β = 0,05, destruição <code>budget</code>, reposição ligada). Leia ela por último, como checklist.</p>
<p><code>random</code> é o único gerador aleatório. Ele é criado uma vez com a semente ({ig}linha {L["seed"]}</a>) e passado como <code>rng</code> para todas as funções. Por isso a mesma semente dá sempre o mesmo resultado.</p>"""),

("instance", "Instance: os dados, só leitura",
 """<p>Guarda a instância e nunca muda. Vetores indexados de <b>1 a n</b> (posição 0 sobra) para casar com os ids do arquivo.</p>
<ul><li><code>e[i]</code>: esplendor eᵢ</li><li><code>a[i]</code>: água normal aᵢ</li><li><code>f[i]</code>: água extra fᵢ</li>
<li><code>adj[i]</code>: lista de vizinhos de i (portões, nos dois sentidos)</li><li><code>p</code>: Palácio, <code>H</code>: capacidade</li></ul>"""),

("read_instance", "read_instance: lê o formato do professor",
 f"""<p>Lê todo o stdin e quebra em tokens. Formato:</p>
<pre>n m p H
e₁ a₁ f₁      ← n linhas
...
i j           ← m portões
...</pre>
<p>Cada portão entra em <code>adj</code> nos dois sentidos (linhas {r(L["adj1"], L["adj2"])}), porque o portão não tem direção. Laço <code>i == j</code> é ignorado.</p>"""),

("solution", "Solution: o estado de uma solução",
 f"""<p>Representa o conjunto <b>C</b> e mais algumas estruturas que deixam tudo rápido. <span class="o">Só duas funções alteram esses campos:</span> <a href="#_insert"><code>_insert</code></a> e <a href="#remove_subtree"><code>remove_subtree</code></a>.</p>
<table><tr><th>campo</th><th>significado</th></tr>
<tr><td><code>inC[i]</code></td><td>i ∈ C? (é o xᵢ da formulação)</td></tr>
<tr><td><code>parent[i]</code></td><td>vizinho em C pelo qual i foi pendurado (0 = Palácio/fora)</td></tr>
<tr><td><code>children[i]</code></td><td>setores pendurados em i</td></tr>
<tr><td><code>cnt[j]</code></td><td>quantos vizinhos de j estão em C</td></tr>
<tr><td><code>frontier</code></td><td>setores fora de C com cnt &gt; 0 = candidatos</td></tr>
<tr><td><code>splendor</code></td><td>Σ eᵢ em C (objetivo)</td></tr>
<tr><td><code>sum_a</code>, <code>f1</code>, <code>f2</code></td><td>Σ aᵢ em C e os dois maiores f em C</td></tr></table>
<p>Linha {L["palace"]}: toda solução nasce com o Palácio dentro → restrição <b>x_p = 1</b>.</p>"""),

("copy", "copy: cópia independente",
 f"""<p>Duplica todos os campos. Usada no laço do IGA para estragar uma cópia sem perder a solução atual ({ig}linha {L["copy_loop"]}</a>) e para guardar a melhor (linhas {L["copy_best0"]} e {L["copy_best"]}).</p>
<p><code>Solution.__new__</code> cria o objeto sem rodar <code>__init__</code>, que inseriria o Palácio de novo.</p>"""),

("members", "members e water",
 """<p><code>members()</code>: a lista de C, em ordem crescente. É o que vai para a saída.</p>
<p><code>water()</code>: a água do <b>pior caso</b> = <span class="b">sum_a</span> + <span class="o">f1 + f2</span>. É a restrição de água da formulação: como f ≥ 0, entre todos os pares T o pior é o dos dois maiores f.</p>"""),

("extra_water", "extra_water: quanto custa colocar j",
 f"""<p>Calcula, <b>sem inserir</b>, quanto <code>water()</code> subiria se j entrasse.</p>
<ul><li>fⱼ &gt; f1 → o novo par é (fⱼ, f1)</li><li>f1 ≥ fⱼ &gt; f2 → o novo par é (f1, fⱼ)</li><li>senão o par não muda</li></ul>
<p>Resultado: aⱼ + (novo par − par atual). Exemplo: f1 = 5, f2 = 1, fⱼ = 6, aⱼ = 3 → 3 + (6+5 − 6) = 8.</p>
<p><code>fits(j)</code> é o teste "cabe?". Hoje ninguém chama ela: <code>greedy_construct</code> faz a mesma conta direto (<a href="#greedy_construct">linha {L["fit_test"]}</a>).</p>"""),

("_insert", "_insert e add: colocar um setor em C",
 f"""<p><code>_insert(j, par)</code> faz a atualização incremental:</p>
<ul><li>{r(L["ins_a"], L["ins_b"])}: marca j em C e pendura j em <code>par</code> na árvore</li>
<li>{r(L["ins_c"], L["ins_d"])}: soma tamanho, esplendor e água normal</li>
<li>{r(L["ins_e"], L["ins_f"])}: atualiza o par f1 ≥ f2 em O(1)</li>
<li>{r(L["ins_g"], L["ins_h"])}: j sai da fronteira; cada vizinho ganha +1 em <code>cnt</code> e, se estiver fora de C, vira candidato</li></ul>
<p><code>add(j)</code> acha um vizinho de j que já está em C e usa como pai (linha {L["add_par"]}). <span class="o">É isto que garante a conexão</span>: todo setor entra ligado a alguém de C, então sempre existe caminho até o Palácio. Substitui as restrições de fluxo da formulação.</p>
<p><code>refill_move</code> chama <code>_insert(i, par)</code> direto para devolver uma folha ao mesmo pai de antes.</p>"""),

("remove_subtree", "remove_subtree: tirar i e quem depende dele",
 f"""<p>Remove i e todos os setores pendurados abaixo dele na árvore. Assim C continua conexo sem precisar testar nada.</p>
<ul><li>{r(L["rm_a"], L["rm_b"])}: busca em profundidade pelos <code>children</code> e junta a subárvore em <code>removed</code></li>
<li>{r(L["rm_c"], L["rm_d"])}: desliga i do pai</li>
<li>{r(L["rm_e"], L["rm_f"])}: desfaz o que <code>_insert</code> fez, setor por setor</li>
<li>{r(L["rm_g"], L["rm_h"])}: arruma a fronteira: setor removido que ainda tem vizinho em C volta a ser candidato; vizinho que ficou sem nenhum vizinho em C deixa de ser</li>
<li>{L["rm_i"]}: recalcula f1 e f2, porque não dá para saber o novo segundo maior sem olhar C inteiro</li></ul>
<p>Se i é folha, sai só i. É assim que <code>swap_move</code>, <code>refill_move</code> e o modo <code>leaves</code> de <code>destroy</code> usam a função. Nos modos <code>budget</code> e <code>subtree</code> a subárvore inteira sai, inclusive setores que tinham outro caminho até p por portões fora da árvore. A remontagem pode recolocá-los.</p>"""),

("_recompute_top2", "_recompute_top2",
 """<p>Percorre C e acha os dois maiores f. O(n). Só é chamada na remoção.</p>"""),

("is_valid", "is_valid: conferência independente",
 f"""<p>Refaz tudo do zero, <b>sem usar</b> os campos incrementais, para pegar bugs:</p>
<ul><li>{L["iv_p"]}: o Palácio está em C</li><li>{r(L["iv_a"], L["iv_b"])}: busca no grafo a partir de p andando só dentro de C; se não alcança todos, C está desconexo</li>
<li>{r(L["iv_c"], L["iv_d"])}: ordena f, soma os dois maiores e compara com H</li></ul>
<p>É chamada uma vez no fim ({mn}linha {L["iv_call"]}</a>). Se falhar, o programa para com erro.</p>"""),

("greedy_construct", "greedy_construct: montar / remontar / adicionar",
 f"""<p>Repete até nenhum candidato caber:</p>
<ul><li>{r(L["gc_a"], L["gc_b"])}: para cada j da fronteira, <code>dw = extra_water(j)</code>. Se cabe, nota = <b>eⱼ / dw</b> (∞ se dw = 0)</li>
<li>{r(L["gc_c"], L["gc_d"])}: ninguém cabe → para</li>
<li>{r(L["gc_e"], L["gc_f"])}: <b>α = 0</b>: pega a maior nota (empate: maior id)</li>
<li>{r(L["gc_g"], L["gc_h"])}: <b>α &gt; 0</b>: lista restrita = notas ≥ melhor − α·(melhor − pior), e sorteia uma. α = 1 aceita qualquer candidato</li>
<li>{r(L["gc_i"], L["gc_j"])}: <code>add(j)</code> e anota j em <code>added</code></li></ul>
<p>Com <code>record=True</code> devolve a lista <code>added</code> em vez da solução. Só <code>refill_move</code> usa isso, para saber o que desfazer.</p>
<p>Usada em quatro lugares: solução inicial (α = 0, dá o <b>SI</b>), remontagem do IGA (α do usuário, padrão 0,7), "adicionar" da busca local (α = 0) e reposição (α = 0).</p>
<p><code>sorted(rcl)</code> deixa a ordem fixa antes do sorteio, para a semente reproduzir a execução.</p>"""),

("swap_move", "swap_move: trocar uma folha",
 f"""<p>Procura <b>uma</b> troca que melhora: tira a folha i e põe j.</p>
<ul><li>{r(L["sw_a"], L["sw_b"])}: folhas = setores ≠ p sem filhos na árvore. Tirar uma folha nunca desconecta C. A ordem é embaralhada</li>
<li>{r(L["sw_c"], L["sw_d"])}: água de C sem i: <code>sum_a − aᵢ</code> e os dois maiores f sem i</li>
<li>{L["sw_e"]}: só interessa j com eⱼ &gt; eᵢ (melhora) e melhor que o j já achado</li>
<li>{L["sw_f"]}: <code>cnt[j]</code> menos 1 se j é vizinho de i. Se der 0, j só encostava em C por i → depois da troca ficaria solto</li>
<li>{r(L["sw_g"], L["sw_h"])}: mesma conta de <code>extra_water</code>, mas sobre C sem i</li>
<li>{r(L["sw_i"], L["sw_j"])}: aplica a primeira folha que tem troca: <code>remove_subtree(i)</code> (só i, pois é folha) e <code>add(j)</code></li></ul>
<p>Como eⱼ &gt; eᵢ sempre, cada troca aumenta o esplendor, então as trocas não ficam em ciclo.</p>"""),

("refill_move", "refill_move: reposição (tira uma folha, enche de novo)",
 f"""<p>Movimento novo, entrou depois da calibração. A troca põe <b>um</b> setor no lugar de outro. A reposição deixa a construção gulosa encher o espaço que a folha liberou, com quantos setores couberem.</p>
<ul><li>{r(L["rf_a"], L["rf_b"])}: folhas ≠ p, em ordem aleatória (igual à troca)</li>
<li>{r(L["rf_c"], L["rf_d"])}: guarda o esplendor e o pai da folha i e tira i</li>
<li>{L["rf_e"]}: enche com <code>greedy_construct</code> (α = 0, <code>record=True</code>), que devolve a lista do que entrou</li>
<li>{r(L["rf_f"], L["rf_g"])}: esplendor subiu → fica assim e termina</li>
<li>{r(L["rf_h"], L["rf_i"])}: senão desfaz: tira os setores que entraram, do último ao primeiro (cada um é folha nessa hora), e devolve i ao mesmo pai com <code>_insert</code></li></ul>
<p>Para que serve: uma folha com f alto pode ser um dos dois maiores f e travar muita água. Tirando ela, f1 + f2 cai e às vezes cabem dois ou três setores que juntos valem mais. A troca não acha isso, porque exige um j só com eⱼ &gt; eᵢ.</p>
<p>A folha i também volta para a fronteira, então o guloso pode escolher i de novo. Nesse caso o esplendor não sobe e a tentativa é desfeita.</p>"""),

("local_search", "local_search: ajuste fino",
 f"""<ul><li>{L["ls_a"]}: adiciona tudo que couber (<code>greedy_construct</code> com α = 0)</li>
<li>{r(L["ls_b"], L["ls_c"])}: tenta uma troca; se trocou, sobrou água ou fronteira nova, então adiciona de novo. Repete até nenhuma troca melhorar</li>
<li>{r(L["ls_d"], L["ls_e"])}: com <code>refill=True</code> (padrão do programa), tenta uma reposição. Se melhorou, volta às trocas. Se não, termina</li></ul>
<p>No fim, C é ótimo local para "adicionar", "trocar" e "repor". O parâmetro <code>refill</code> da função vale <code>False</code>, mas <code>main</code> passa <code>True</code> a menos que se use <code>--no-refill</code>.</p>"""),

("destroy", "destroy: estragar uma fração β",
 f"""<p>{r(L["de_k1"], L["de_k2"])}: k = ⌈β·(|C| − 1)⌉. O Palácio nunca é sorteado. Três modos (<code>--destroy</code>):</p>
<ul><li><b>budget</b> ({r(L["de_b"], L["de_s"] - 1)}, padrão): sorteia setores e tira cada um com a subárvore até sair <b>pelo menos</b> k. Pode passar de k, por causa da última subárvore</li>
<li><b>subtree</b> ({r(L["de_s"], L["de_l"] - 1)}, o da proposta): sorteia k setores e tira cada um com a subárvore. Linha {L["de_s2"]}: um sorteado pode já ter saído com um ancestral; aí pula</li>
<li><b>leaves</b> ({r(L["de_l"], L["de_end"])}): tira exatamente k folhas, uma por vez. Quando o pai vira folha, ele entra no sorteio</li></ul>
<p>Por que três modos: a árvore de pais é profunda, então no modo <code>subtree</code> cada sorteio leva muita coisa junto. Medido no jifc01 (300 destruições por caso, <code>results/analysis/destroy-fraction.csv</code>): com β = 0,3 o modo <code>subtree</code> tira em média 92% de C, e com β = 0,05 ainda tira 52%. O <code>budget</code> com β = 0,05 tira 24% em média e o <code>leaves</code> tira exatamente k. Na calibração a melhor configuração foi <code>budget</code> com β = 0,05.</p>
<p>O parâmetro <code>mode</code> da função vale <code>"leaves"</code>, mas <code>main</code> passa <code>"budget"</code> por padrão.</p>"""),

("iterated_greedy", "iterated_greedy: o laço do IGA",
 f"""<ul><li>{L["seed"]}: gerador aleatório com a semente</li>
<li>{r(L["ig_init"], L["ig_si"])}: solução inicial gulosa → <b>SI</b> (antes da busca local)</li>
<li>{r(L["ig_ls0"], L["ig_bt0"])}: busca local; a melhor C* começa nela</li>
<li>{r(L["ig_w1"], L["ig_w2"])}: <b>parada</b>: N iterações seguidas sem melhorar C* (padrão 1000) ou tempo (padrão 60 s)</li>
<li>{r(L["ig_b1"], L["ig_b2"])}: β desta iteração. Padrão: o β fixo. Com <code>--beta-max</code>, β dobra a cada <code>beta_step</code> (200) iterações seguidas sem melhorar C*, até <code>beta_max</code>; como depende de <code>non_improving</code>, volta ao β base assim que C* melhora</li>
<li>{r(L["ig_a1"], L["ig_a2"])}: α desta iteração. Padrão: o α fixo. Com <code>--alpha-end</code>, α vai em linha reta de α até <code>alpha_end</code> conforme a fração do tempo limite já usada</li>
<li>{r(L["copy_loop"], L["ig_ls"])}: estraga uma <b>cópia</b> da atual (com <code>b</code>), remonta com <code>a</code>, ajuste fino</li>
<li>{r(L["ig_imp"], L["ig_ni"])}: melhorou C*? guarda e zera o contador. Senão, conta +1</li>
<li>{r(L["ig_acc"], L["ig_acc2"])}: <b>aceitação</b>: a nova vira atual se não for pior (≥)</li>
<li>{r(L["ig_tr"], L["ig_tr2"])}: se recebeu uma lista <code>trace</code>, anota (iteração, tempo, nova, atual, melhor) a cada volta</li>
<li>{r(L["ig_st"], L["ig_ret"])}: estatísticas para a tabela: SI, SF, iterações, tempo total e tempo até achar a melhor</li></ul>
<p>As duas variações de α e β ({r(L["ig_doc"], L["ig_doc"] + 3)}) vêm <b>desligadas</b> e ficaram assim: no teste da calibração (jifc01, 06 e 11, sementes 125 e 625, 60 s) os parâmetros fixos deram desvio médio do BKV de 0,00%, contra 0,03% com β crescente e 0,14% com α decrescente (<code>results/analysis/variants-2026-12-12-variants.csv</code>). Desligadas, o laço faz exatamente as mesmas contas e sorteios de antes.</p>
<p>Os valores padrão dos argumentos (<code>destroy_mode="leaves"</code>, <code>refill=False</code>) não são os do programa. Quem decide é {mn}<code>main</code></a>.</p>"""),

("main", "main: linha de comando, entrada e saída",
 f"""<ul><li>{r(L["mn_a"], L["mn_b"])}: argumentos. O 1º posicional é o arquivo da solução (regra do professor); o resto tem valor padrão: α 0,7, β 0,05, 1000 iterações sem melhora, 60 s, semente 125, <code>--destroy budget</code> (linha {L["mn_de"]}), <code>--refill</code> ligado (linha {L["mn_rf"]}, desliga com <code>--no-refill</code>); {r(L["mn_ae"], L["mn_bs"] + 1)}: <code>--alpha-end</code>, <code>--beta-max</code> e <code>--beta-step</code>, as variações de α e β, desligadas por padrão</li>
<li>{L["mn_in"]}: instância lida do <b>stdin</b></li>
<li>{r(L["mn_r1"], L["mn_r2"])}: roda o IGA. Com <code>--trace arquivo.csv</code> (linha {L["mn_tr"]}) passa uma lista para guardar a trajetória</li>
<li>{r(L["mn_t1"], L["mn_t2"])}: grava essa trajetória em CSV: <code>iteration,time,new,current,best</code></li>
<li>{L["iv_call"]}: <code>is_valid</code> no resultado</li>
<li>{r(L["mn_o1"], L["mn_o2"])}: grava a solução no arquivo e imprime no <b>stdout</b> (ids em ordem, numa linha)</li>
<li>{r(L["mn_e1"], L["mn_e2"])}: estatísticas e parâmetros usados no <b>stderr</b> (inclusive <code>alpha_end</code>, <code>beta_max</code>, <code>beta_step</code>; <code>None</code> = desligado), para não misturar com a solução</li></ul>"""),
]

assert [b[0] for b in B] == list(R), "blocks and ranges out of sync"

concept = [
 ("Objetivo Σ eᵢ", "splendor em _insert / remove_subtree", "_insert"),
 ("Palácio x_p = 1", f"Solution.__init__ (linha {L['palace']})", "solution"),
 ("Água: todo par T", "water(), extra_water()", "extra_water"),
 ("Conexão (fluxo g)", "add() pendura em vizinho de C; remove_subtree()", "_insert"),
 ("Representação da solução", "classe Solution", "solution"),
 ("Construção gulosa e α", "greedy_construct()", "greedy_construct"),
 ("Busca local: adicionar", "local_search() → greedy_construct(α=0)", "local_search"),
 ("Busca local: trocar", "swap_move()", "swap_move"),
 ("Busca local: repor", "refill_move()", "refill_move"),
 ("Estragar, β e os 3 modos", "destroy()", "destroy"),
 ("Aceitação e melhor solução", f"iterated_greedy() linhas {r(L['ig_imp'], L['ig_acc2'])}", "iterated_greedy"),
 ("α e β variáveis (desligado)", f"iterated_greedy() linhas {r(L['ig_b1'], L['ig_a2'])}", "iterated_greedy"),
 ("Critério de parada", f"iterated_greedy() linhas {r(L['ig_w1'], L['ig_w2'])}", "iterated_greedy"),
 ("SI e SF", f"iterated_greedy() linhas {L['ig_si']} e {L['ig_sf']}", "iterated_greedy"),
 ("Semente", f"random.Random(seed), linha {L['seed']}", "iterated_greedy"),
 ("Trajetória (--trace)", f"iterated_greedy() linhas {r(L['ig_tr'], L['ig_tr2'])}, main()", "main"),
 ("stdin / arquivo / stdout", "main()", "main"),
 ("Validação final", "is_valid()", "is_valid"),
]

calls = """main
└─ iterated_greedy
   ├─ greedy_construct (α=0)          → SI
   ├─ local_search
   │   ├─ greedy_construct (α=0)      "adicionar"
   │   ├─ swap_move                   "trocar"
   │   │   ├─ remove_subtree
   │   │   └─ add → _insert
   │   └─ refill_move                 "repor"
   │       ├─ remove_subtree
   │       ├─ greedy_construct (α=0, record)
   │       └─ desfaz: remove_subtree, _insert
   └─ laço até parar:
       ├─ copy
       ├─ destroy (budget | subtree | leaves)
       │   └─ remove_subtree
       ├─ greedy_construct (α)        "remontar"
       └─ local_search
└─ is_valid"""


def code(a, b):
    out = []
    for n in range(a, b + 1):
        out.append(f'<span class="ln">{n:>3}</span> {html.escape(lines[n-1])}')
    return "\n".join(out)


css = """
:root{--ink:#14213D;--soft:#46516A;--paper:#F7F6F2;--card:#FFFDF8;--line:#D5DAE3;--o:#C8611B;--b:#2F63A8}
body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.55 -apple-system,"Segoe UI",Arial,sans-serif}
header{max-width:1400px;margin:0 auto;padding:40px 24px 8px}
h1{font-size:34px;margin:0 0 6px}
.wrap{max-width:1400px;margin:0 auto;padding:0 24px 80px}
.top{display:grid;grid-template-columns:1fr 1fr;gap:24px;margin:16px 0 32px}
table{width:100%;border-collapse:collapse;background:var(--card);font-size:15px}
th,td{text-align:left;padding:6px 9px;border-bottom:1px solid var(--line);vertical-align:top}
th{background:#ECEFF4}
code{font-family:Menlo,monospace;font-size:14px;color:var(--b)}
a{color:var(--b)}
pre{font-family:Menlo,monospace;font-size:13.5px;line-height:1.5;margin:0}
.tree{background:var(--ink);color:#E6ECF5;padding:16px 18px;border-radius:10px;overflow-x:auto}
.block{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr);gap:0;margin:0 0 28px;border:2px solid var(--line);border-radius:12px;overflow:hidden;background:var(--card)}
.block h2{grid-column:1/3;margin:0;padding:10px 16px;font-size:20px;background:#ECEFF4;border-bottom:2px solid var(--line)}
.block h2 small{color:var(--o);font-weight:600;font-size:14px;margin-left:8px}
.code{background:var(--ink);color:#E6ECF5;padding:14px 0 14px 8px;overflow-x:auto}
.ln{color:#6F7F9C;user-select:none}
.exp{padding:14px 20px;color:var(--soft)}
.exp p{margin:0 0 10px}.exp ul{margin:0 0 10px;padding-left:20px}.exp li{margin:0 0 4px}
.exp pre{background:#ECEFF4;color:var(--ink);padding:8px 10px;border-radius:6px;margin:0 0 10px}
.exp table{margin:0 0 10px}
.o{color:var(--o);font-weight:600}.b{color:var(--b);font-weight:600}
@media(max-width:1000px){.top,.block{grid-template-columns:1fr}.block h2{grid-column:1}}
"""

rows = "".join(f'<tr><td>{html.escape(c)}</td><td><a href="#{a}"><code>{html.escape(w)}</code></a></td></tr>' for c, w, a in concept)
blocks = "".join(
    f'<section class="block" id="{a}"><h2>{html.escape(t)}<small>linhas {r(*R[a])}</small></h2>'
    f'<div class="code"><pre>{code(*R[a])}</pre></div><div class="exp">{x}</div></section>'
    for a, t, x in B)

page = f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8"><title>iga.py comentado</title><style>{css}</style></head>
<body><header><h1>src/iga.py comentado</h1>
<p>O código real, bloco a bloco, com a explicação de cada trecho ao lado. Gerado a partir do arquivo ({len(lines)} linhas); os números de linha batem com o editor. Para gerar de novo: <code>papers/explicacao-src/README.md</code>.</p></header>
<div class="wrap">
<div class="top">
<div><h3>Onde está cada coisa</h3><table><tr><th>Conceito</th><th>Onde (clique)</th></tr>{rows}</table></div>
<div><h3>Quem chama quem</h3><pre class="tree">{html.escape(calls)}</pre>
<p>Leia de baixo para cima: primeiro <a href="#solution">Solution</a> (as estruturas), depois as fases, por fim <a href="#iterated_greedy">iterated_greedy</a> e <a href="#main">main</a>.</p></div>
</div>
{blocks}
</div></body></html>"""

open(out_path, "w", encoding="utf-8").write(page)
print("ok", out_path)
