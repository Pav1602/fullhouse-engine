"""ev6b / ev6 (hold v2) bars on seeds 121-140 (shifted 121-130). From season2-handoff/: .venv/bin/python results/experiments/ev3/analyze_ev6.py"""
import sys, collections, statistics
sys.path.insert(0, "results/experiments/ev3")
from lib3 import *
import eval7

def pair_gain(hero, base):
    bb = {(r["spec"]["tag"]["seed"], r["spec"]["tag"]["rot"]): r["chip_delta"]["hero"] for r in base}
    d = collections.defaultdict(list)
    for r in hero:
        t = r["spec"]["tag"]
        d[t["seed"]].append(r["chip_delta"]["hero"] - bb[(t["seed"], t["rot"])])
    assert all(len(v) == 6 for v in d.values())
    return {s: sum(v) / (6 * H) for s, v in d.items()}

def counters(recs, prefix, hero_only=None):
    c = collections.Counter()
    for r in recs:
        for b, v in r.get("dbg", {}).items():
            if hero_only is not None and (b == "hero") != hero_only: continue
            for k, x in v["counts"].items():
                if k.startswith(prefix): c[k] += x
    return c

print("## H2 crude re-raise-back hero vs five copies of ev6b (seeds 121-140)")
fb_ref, fb_new, b_ref, b_new = (load(n) for n in ("r6_fb_ev3g", "r6_fb_ev6b", "r6_base", "b6_base"))
if all(x is not None for x in (fb_ref, fb_new, b_ref, b_new)):
    assert sum(check(x) for x in (fb_ref, fb_new, b_ref, b_new)) == 0
    gr, gn = pair_gain(fb_ref, b_ref), pair_gain(fb_new, b_new)
    fall = [gr[s] - gn[s] for s in sorted(gr)]
    b = boot(fall)
    print("reference gain (five ev3g) %s   new gain (five ev6b) %s   fall %s -> H2 %s (bar: fall >= 6 and lower end > 0)" % (ci(boot(gr.values())), ci(boot(gn.values())), ci(b), "PASS" if b[0] >= 6 and b[1] > 0 else "FAIL"))
UN = {"ghosts pooled": UNITS["ghost4"], "house + reference pooled": UNITS["house5ref"], "mirror ev2g": UNITS["mirror_ev2g"], "crude re-raisers": UNITS["crude_reraisers"],
      "defender_call": UNITS["defender_call"], "defender_raise": UNITS["defender_raise"], "sticky re-raiser": {"develop_mirror_sticky_reraiser"}}
print("\n## H3 ev6 hero minus ev3g hero (bar: not below -2, point estimate), seeds 121-140")
A, B = load("u6_ev6"), load("u6_ev3g"); SA, SB = load("us6_ev6"), load("us6_ev3g")
rows_ = []
if A is not None and B is not None:
    assert check(A) + check(B) == 0
    for u, T in UN.items(): rows_.append((u, paired(A, B, T), level(B, T)[0], level(A, T)[0]))
if SA is not None and SB is not None:
    assert check(SA) + check(SB) == 0
    for s, T in SHIFTS.items(): rows_.append(("shifted " + s, paired(SA, SB, T), level(SB, T)[0], level(SA, T)[0]))
print("| unit | ev6 - ev3g [95%] | level ev3g -> ev6 | bar |\n|---|---|---|---|")
for u, d, lb, la in rows_: print("| %s | %s | %s -> %s | %s |" % (u, ci(d), f1(lb), f1(la), "PASS" if d[0] >= -2 else "FAIL"))
print("H3 %s (%d units)" % ("PASS" if rows_ and all(d[0] >= -2 for _, d, _, _ in rows_) else "FAIL", len(rows_)))

def called_win(p):
    if not (p.get("x_cards") and p.get("board") and p.get("cards")): return None
    h = [eval7.Card(c) for c in p["cards"]]; v = [eval7.Card(c) for c in p["x_cards"]]; bd = [eval7.Card(c) for c in p["board"]]
    a, b = eval7.evaluate(h + bd), eval7.evaluate(v + bd)
    return 1.0 if a > b else (0.5 if a == b else 0.0)

print("\n## H4 and the range model: ev6 hero's hold rows, per table (u6_ev6 and us6_ev6)")
allrows = []
for name, recs in (("u6_ev6", A), ("us6_ev6", SA)):
    if recs is None: continue
    bytab = collections.defaultdict(list); hands = collections.Counter()
    for r in recs:
        tb = r["spec"]["tag"]["table"]
        hands[tb] += sum(alive(r, "hero"))
        for p in r["probe"]:
            if p.get("kind") == "hold" and p["bot"] == "hero": bytab[tb].append(p)
    print("| table | hero hands | triggers | firings | per 100 hands | opp folded / called | called with showdown | realised win share | predicted e (same rows) |\n|---|---|---|---|---|---|---|---|---|")
    for tb in sorted(hands):
        rs = bytab.get(tb, []); fr = [p for p in rs if p["fired"]]
        ans = collections.Counter(p.get("x_resp") for p in fr)
        cw = [(called_win(p), p["dx"].get("hold.fired.e_milli", 0) / 1000.0) for p in fr if p.get("x_resp") in ("call", "all_in")]
        cw = [(w, e) for w, e in cw if w is not None]
        print("| %s | %d | %d | %d | %.3f | %d / %d | %d | %s | %s |" % (tb, hands[tb], len(rs), len(fr), 100.0 * len(fr) / max(1, hands[tb]), ans["fold"], ans["call"] + ans["all_in"], len(cw),
              "%.3f" % statistics.fmean(w for w, _ in cw) if cw else "-", "%.3f" % statistics.fmean(e for _, e in cw) if cw else "-"))
        allrows += [p for p in fr]
cw = [(called_win(p), p["dx"].get("hold.fired.e_milli", 0) / 1000.0) for p in allrows if p.get("x_resp") in ("call", "all_in")]
cw = [(w, e) for w, e in cw if w is not None]
fo = sum(1 for p in allrows if p.get("x_resp") == "fold")
print("POOLED all tables: firings %d, opponent folded %d, called with showdown %d, realised win share %s, predicted e %s" % (len(allrows), fo, len(cw),
      "%.3f" % statistics.fmean(w for w, _ in cw) if cw else "-", "%.3f" % statistics.fmean(e for _, e in cw) if cw else "-"))
for nm, recs, hero in (("u6_ev6 hero", A, True), ("us6_ev6 hero", SA, True), ("r6_fb_ev6b copies", fb_new, False)):
    if recs is None: continue
    c = counters(recs, "hold.", hero)
    print(nm, {k: c[k] for k in sorted(c) if k.endswith((".trig", ".fired", ".held_rule", ".no_open", ".no_model"))})
