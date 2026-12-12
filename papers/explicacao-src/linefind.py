"""Find line numbers in src/iga.py from unique strings.

Every reference used by the pages goes through these helpers, so a change
in iga.py moves the numbers automatically, and a missing or duplicated
string stops the build with an error instead of a wrong number.
"""


class Src:
    def __init__(self, path):
        self.lines = open(path, encoding="utf-8").read().split("\n")
        if self.lines and self.lines[-1] == "":
            self.lines = self.lines[:-1]

    def find(self, s, lo=1, hi=None):
        """Line (1-based) of the only line in [lo, hi] that contains s."""
        hi = hi or len(self.lines)
        hits = [n for n in range(lo, hi + 1) if s in self.lines[n - 1]]
        assert len(hits) == 1, "expected 1 match for %r in %d-%d, got %s" % (
            s, lo, hi, hits)
        return hits[0]

    def find_line(self, s, lo=1, hi=None):
        """Line of the only line in [lo, hi] exactly equal to s."""
        hi = hi or len(self.lines)
        hits = [n for n in range(lo, hi + 1) if self.lines[n - 1] == s]
        assert len(hits) == 1, "expected 1 line == %r in %d-%d, got %s" % (
            s, lo, hi, hits)
        return hits[0]

    def at(self, n, s):
        """Assert that line n contains s and return n."""
        assert s in self.lines[n - 1], "line %d should contain %r: %r" % (
            n, s, self.lines[n - 1])
        return n

    def def_range(self, header):
        """Lines of a top-level or method definition: from the line that
        contains header to the last non-blank line before the next line
        with the same or smaller indentation."""
        a = self.find(header)
        ind = len(self.lines[a - 1]) - len(self.lines[a - 1].lstrip())
        b = a
        for n in range(a + 1, len(self.lines) + 1):
            t = self.lines[n - 1]
            if t.strip() == "":
                continue
            if len(t) - len(t.lstrip()) <= ind:
                break
            b = n
        return a, b


def r(a, b):
    """'a-b' (en dash) or 'a' when equal."""
    return str(a) if a == b else "%d–%d" % (a, b)


def iga_refs(S):
    """Block ranges R and line references L of src/iga.py."""

    R = {}  # anchor -> (first, last)
    R["cabecalho"] = (1, S.find("import time"))
    R["instance"] = S.def_range("class Instance:")
    R["read_instance"] = S.def_range("def read_instance(")
    R["solution"] = (S.find("class Solution:"),
                     S.def_range("    def __init__(self, inst):")[1])
    R["copy"] = S.def_range("    def copy(self):")
    R["members"] = (S.def_range("    def members(self):")[0],
                    S.def_range("    def water(self):")[1])
    R["extra_water"] = (S.def_range("    def extra_water(self, j):")[0],
                        S.def_range("    def fits(self, j):")[1])
    R["_insert"] = (S.def_range("    def _insert(self, j, par):")[0],
                    S.def_range("    def add(self, j):")[1])
    R["remove_subtree"] = S.def_range("    def remove_subtree(self, i):")
    R["_recompute_top2"] = S.def_range("    def _recompute_top2(self):")
    R["is_valid"] = S.def_range("    def is_valid(self):")
    R["greedy_construct"] = S.def_range("def greedy_construct(")
    R["swap_move"] = S.def_range("def swap_move(")
    R["refill_move"] = S.def_range("def refill_move(")
    R["local_search"] = S.def_range("def local_search(")
    R["destroy"] = S.def_range("def destroy(")
    R["iterated_greedy"] = S.def_range("def iterated_greedy(")
    R["main"] = (S.def_range("def main():")[0], len(S.lines))
    S.at(len(S.lines), "main()")

    def F(block, s):
        """Line of s inside a block (must be unique there)."""
        a, b = R[block]
        return S.find(s, a, b)

    # line references used in the explanations
    L = {}
    L["seed"] = F("iterated_greedy", "rng = random.Random(seed)")
    L["adj1"] = F("read_instance", "adj[i].append(j)")
    L["adj2"] = S.at(L["adj1"] + 1, "adj[j].append(i)")
    L["palace"] = F("solution", "self._insert(inst.p, 0)")
    L["copy_loop"] = F("iterated_greedy", "new = destroy(cur.copy()")
    L["copy_best0"] = F("iterated_greedy", "best = cur.copy()")
    L["copy_best"] = F("iterated_greedy", "best = new.copy()")
    L["fit_test"] = F("greedy_construct", "if w + dw <= H:")
    L["water"] = F("members", "return self.sum_a + self.f1 + self.f2")
    # _insert
    L["ins_a"] = F("_insert", "self.inC[j] = True")
    L["ins_b"] = F("_insert", "self.children[par].add(j)")
    L["ins_c"] = F("_insert", "self.size += 1")
    L["ins_d"] = F("_insert", "self.sum_a += inst.a[j]")
    L["ins_e"] = F("_insert", "fj = inst.f[j]")
    L["ins_f"] = S.find_line("            self.f2 = fj", *R["_insert"])
    L["ins_g"] = F("_insert", "self.frontier.discard(j)")
    L["ins_h"] = F("_insert", "self.frontier.add(k)")
    L["add_par"] = F("_insert", "par = next(k for k in self.inst.adj[j]")
    # remove_subtree
    L["rm_a"] = F("remove_subtree", "stack = [i]")
    L["rm_b"] = F("remove_subtree", "stack.extend(self.children[u])")
    L["rm_c"] = F("remove_subtree", "par = self.parent[i]")
    L["rm_d"] = F("remove_subtree", "self.children[par].discard(i)")
    L["rm_e"] = F("remove_subtree", "self.inC[u] = False")
    L["rm_f"] = F("remove_subtree", "self.cnt[k] -= 1")
    L["rm_g"] = F("remove_subtree", "# frontier and top-2")
    L["rm_h"] = F("remove_subtree", "self.frontier.discard(k)")
    L["rm_i"] = F("remove_subtree", "self._recompute_top2()")
    # is_valid
    L["iv_p"] = F("is_valid", "if not self.inC[inst.p]:")
    L["iv_a"] = F("is_valid", "seen = {inst.p}")
    L["iv_b"] = S.at(F("is_valid", "if len(seen) != len(C):") + 1, "return False")
    L["iv_c"] = F("is_valid", "fs = sorted(")
    L["iv_d"] = F("is_valid", "return sum(inst.a[i] for i in C)")
    L["iv_call"] = F("main", "assert best.is_valid()")
    # greedy_construct
    L["gc_a"] = F("greedy_construct", "for j in sol.frontier:")
    L["gc_b"] = F("greedy_construct", "cands.append((ratio, j))")
    L["gc_c"] = F("greedy_construct", "if not cands:")
    L["gc_d"] = F("greedy_construct", "return added if record else sol")
    L["gc_e"] = F("greedy_construct", "if alpha <= 0:")
    L["gc_f"] = F("greedy_construct", "j = max(cands)[1]")
    L["gc_g"] = F("greedy_construct", "best = max(c[0] for c in cands)")
    L["gc_h"] = F("greedy_construct", "j = rng.choice(sorted(rcl))")
    L["gc_i"] = F("greedy_construct", "sol.add(j)")
    L["gc_j"] = F("greedy_construct", "added.append(j)")
    # swap_move
    L["sw_a"] = F("swap_move", "leaves = [i for i in sol.members()")
    L["sw_b"] = F("swap_move", "rng.shuffle(leaves)")
    L["sw_c"] = F("swap_move", "fs = sorted(")
    L["sw_d"] = F("swap_move", "top = fs[:2]")
    L["sw_e"] = F("swap_move", "if e[j] <= e[i]")
    L["sw_f"] = F("swap_move", "if sol.cnt[j] - (1 if j in nbr_i else 0) <= 0:")
    L["sw_g"] = F("swap_move", "fj = f[j]")
    L["sw_h"] = F("swap_move", "if sum_a + inst.a[j] + t2 <= inst.H:")
    L["sw_i"] = F("swap_move", "if best_j is not None:")
    L["sw_j"] = F("swap_move", "return True")
    # refill_move
    L["rf_a"] = F("refill_move", "leaves = [i for i in sol.members()")
    L["rf_b"] = F("refill_move", "rng.shuffle(leaves)")
    L["rf_c"] = F("refill_move", "old = sol.splendor")
    L["rf_d"] = F("refill_move", "sol.remove_subtree(i)")
    L["rf_e"] = F("refill_move", "added = greedy_construct(sol, rng, 0.0, record=True)")
    L["rf_f"] = F("refill_move", "if sol.splendor > old:")
    L["rf_g"] = F("refill_move", "return True")
    L["rf_h"] = F("refill_move", "for j in reversed(added):")
    L["rf_i"] = F("refill_move", "sol._insert(i, par)")
    # local_search
    L["ls_a"] = S.find_line("    greedy_construct(sol, rng, 0.0)", *R["local_search"])
    L["ls_b"] = F("local_search", "while swap_move(sol, rng):")
    L["ls_c"] = S.at(L["ls_b"] + 1, "greedy_construct(sol, rng, 0.0)")
    L["ls_d"] = F("local_search", "if not (refill and refill_move(sol, rng)):")
    L["ls_e"] = S.at(L["ls_d"] + 1, "return sol")
    # destroy
    L["de_k1"] = F("destroy", "others = [i for i in sol.members()")
    L["de_k2"] = F("destroy", "k = min(len(others), math.ceil(beta * len(others)))")
    L["de_b"] = F("destroy", 'if mode == "budget":')
    L["de_s"] = F("destroy", 'if mode == "subtree":')
    L["de_s2"] = F("destroy", "if sol.inC[i]:  # may already be gone")
    L["de_l"] = F("destroy", "leaves = [i for i in others if not sol.children[i]]")
    L["de_end"] = R["destroy"][1]
    # iterated_greedy
    L["ig_init"] = F("iterated_greedy", "cur = greedy_construct(Solution(inst), rng, 0.0)")
    L["ig_si"] = F("iterated_greedy", "initial = cur.splendor")
    L["ig_ls0"] = F("iterated_greedy", "local_search(cur, rng, refill)")
    L["ig_bt0"] = S.at(L["copy_best0"] + 1, "best_time = time.perf_counter() - start")
    L["ig_doc"] = F("iterated_greedy", '"""alpha_end: if set')
    L["ig_b1"] = F("iterated_greedy", "b = beta")
    L["ig_b2"] = F("iterated_greedy", "b = min(beta_max, beta * 2 ** (non_improving // beta_step))")
    L["ig_a1"] = S.find_line("        a = alpha", *R["iterated_greedy"])
    L["ig_a2"] = F("iterated_greedy", "a = alpha + (alpha_end - alpha) * frac")
    L["ig_w1"] = F("iterated_greedy", "while (non_improving < max_non_improving")
    L["ig_w2"] = S.at(L["ig_w1"] + 1, "time.perf_counter() - start < max_time")
    L["ig_ls"] = F("iterated_greedy", "local_search(new, rng, refill)")
    L["ig_imp"] = F("iterated_greedy", "if new.splendor > best.splendor:")
    L["ig_ni"] = F("iterated_greedy", "non_improving += 1")
    L["ig_acc"] = F("iterated_greedy", "if new.splendor >= cur.splendor:")
    L["ig_acc2"] = S.at(L["ig_acc"] + 1, "cur = new")
    L["ig_tr"] = F("iterated_greedy", "if trace is not None:")
    L["ig_tr2"] = F("iterated_greedy", "cur.splendor, best.splendor))")
    L["ig_st"] = F("iterated_greedy", "stats = {")
    L["ig_sf"] = F("iterated_greedy", '"SF": best.splendor,')
    L["ig_ret"] = F("iterated_greedy", "return best, stats")
    # main
    L["mn_a"] = F("main", "ap = argparse.ArgumentParser(")
    L["mn_b"] = F("main", "args = ap.parse_args()")
    L["mn_in"] = F("main", "inst = read_instance(sys.stdin)")
    L["mn_r1"] = F("main", "trace = [] if args.trace else None")
    L["mn_r2"] = F("main", "args.alpha_end, args.beta_max, args.beta_step)")
    L["mn_ae"] = F("main", 'ap.add_argument("--alpha-end"')
    L["mn_bs"] = F("main", 'ap.add_argument("--beta-step"')
    L["mn_t1"] = F("main", "if args.trace:")
    L["mn_t2"] = F("main", 'fh.write("%d,%.4f,%d,%d,%d\\n" % row)')
    L["mn_o1"] = F("main", 'line = " ".join(map(str, best.members()))')
    L["mn_o2"] = F("main", "print(line)")
    L["mn_e1"] = F("main", 'print(f"SI {st')
    L["mn_e2"] = F("main", "file=sys.stderr)")
    L["mn_tr"] = F("main", 'ap.add_argument("--trace"')
    L["mn_rf"] = F("main", 'ap.add_argument("--refill"')
    L["mn_de"] = F("main", 'ap.add_argument("--destroy"')
    return R, L
