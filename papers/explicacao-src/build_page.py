#!/usr/bin/env python3
"""Fill template.html with trace.json, src/iga.py and its line ranges.

Usage (from the repo root):
  python3 papers/explicacao-src/build_page.py papers/explicacao-src/trace.json \
      src/iga.py papers/explicacao-src/template.html papers/apresentacao-iga.html
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from linefind import Src, iga_refs, r  # noqa: E402

tr, code, tpl, out = sys.argv[1:5]
d = json.load(open(tr, encoding="utf-8"))
t = d["toy"]
p = d["params"]
S = Src(code)
R, L = iga_refs(S)

# line ranges used by the player (code highlight) and by the page text
LN = {
    "init": (R["solution"][0], L["palace"]),
    "insert": S.def_range("    def _insert(self, j, par):"),
    "add": S.def_range("    def add(self, j):"),
    "water": (L["water"], L["water"]),
    "gc_cands": (L["gc_a"], L["gc_b"]),
    "gc_stop": (L["gc_c"], L["gc_d"]),
    "gc_greedy": (L["gc_e"], L["gc_f"]),
    "gc_rcl": (L["gc_g"], L["gc_h"]),
    "gc_add": (L["gc_i"], L["gc_j"]),
    "ls_all": R["local_search"],
    "ls_swap": (L["ls_b"], L["ls_c"]),
    "ls_refill": (L["ls_d"], L["ls_e"]),
    "sw_leaves": (L["sw_a"], L["sw_b"]),
    "sw_conn": (L["sw_f"], L["sw_f"]),
    "sw_water": (L["sw_g"], L["sw_h"]),
    "sw_scan": (L["sw_c"], L["sw_h"]),
    "sw_apply": (L["sw_i"], L["sw_j"]),
    "sw_none": (R["swap_move"][1], R["swap_move"][1]),
    "rf_rm": (L["rf_c"], L["rf_d"]),
    "rf_fill": (L["rf_e"], L["rf_e"]),
    "rf_keep": (L["rf_f"], L["rf_g"]),
    "rf_undo": (L["rf_h"], L["rf_i"]),
    "rf_none": (R["refill_move"][1], R["refill_move"][1]),
    "ig_ls0": (L["ig_ls0"], L["ig_bt0"]),
    "ig_loop": (L["ig_w1"], L["copy_loop"]),
    "ig_imp": (L["ig_imp"], L["ig_ni"]),
    "ig_acc": (L["ig_acc"], L["ig_acc2"]),
    "ig_decide": (L["ig_imp"], L["ig_acc2"]),
    "ig_stop": (L["ig_w1"], L["ig_w2"]),
    "ig_stats": (L["ig_st"], L["ig_ret"]),
    "de_k": (L["de_k1"], L["de_k2"]),
    "de_budget": (L["de_b"], L["de_s"] - 1),
    "rm": (L["rm_a"], L["rm_i"]),
    "rm_core": (L["rm_a"], L["rm_f"]),
}
S.at(L["de_s"] - 1, "return sol")
S.at(LN["sw_none"][0], "return False")
S.at(LN["rf_none"][0], "return False")
for a, b in LN.values():
    assert 1 <= a <= b <= len(S.lines)

s = open(tpl, encoding="utf-8").read()


def dec(x):
    return str(x).replace(".", ",")


rep = {"__DATA__": json.dumps(d, ensure_ascii=False).replace("</", "<\\/"),
       "__CODE__": json.dumps(S.lines, ensure_ascii=False).replace("</", "<\\/"),
       "__LN__": json.dumps(LN),
       "__GEN__": d["generated"], "__N__": str(t["n"]), "__H__": str(t["H"]),
       "__ALPHA__": dec(t["alpha"]), "__BETA__": dec(t["beta"]),
       "__MNI__": str(t["mni"]), "__SEED__": str(t["seed"]),
       "__DESTROY__": t["destroy"],
       "__RA__": dec(p["alpha"]), "__RB__": dec(p["beta"]),
       "__RS__": str(p["seed"]), "__RD__": p["destroy"],
       "__RT__": "%g" % p["max_time"], "__RM__": str(p["mni"])}
for k, v in rep.items():
    assert k in s, k
    s = s.replace(k, v)
# __R_<key>__ in the static text -> "a-b" range of LN[key] (en dash in the page)
s = re.sub(r"__R_(\w+?)__", lambda m: r(*LN[m.group(1)]), s)
left = re.findall(r"__[A-Z][A-Z_]*__", s)
assert not left, "placeholders left in page: %s" % left
open(out, "w", encoding="utf-8").write(s)
print("ok", out)
