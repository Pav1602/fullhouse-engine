"""ev7 (ev6 + ev_def3=v1) bars D2-D5, seeds 141-164. From season2-handoff/: .venv/bin/python results/experiments/ev3/analyze_ev7.py [d5|d3|d4|d2|all]"""
import sys, collections, statistics
sys.path.insert(0, "results/experiments/ev3")
from lib3 import *
import eval7
what = sys.argv[1] if len(sys.argv) > 1 else "all"
def pair_gain(hero, base):
    bb = {(r["spec"]["tag"]["seed"], r["spec"]["tag"]["rot"]): r["chip_delta"]["hero"] for r in base}
    d = collections.defaultdict(list)
    for r in hero:
        t = r["spec"]["tag"]; d[t["seed"]].append(r["chip_delta"]["hero"] - bb[(t["seed"], t["rot"])])
    assert all(len(v) == 6 for v in d.values())
    return {s: sum(v) / (6 * H) for s, v in d.items()}
def errs(*names):
    t = e = 0
    for n in names:
        R = load(n)
        if R is None: continue
        t += len(R); e += sum(1 for r in R if r["status"] != "ok" or any(r["bot_errors"].values()))
    return t, e
def hero_hands(recs, tables=None):
    return sum(sum(alive(r, "hero")) for r in recs if tables is None or r["spec"]["tag"]["table"] in tables)
def win(p):
    if not (p.get("x_cards") and p.get("board") and p.get("cards")): return None
    h = [eval7.Card(c) for c in p["cards"]]; v = [eval7.Card(c) for c in p["x_cards"]]; bd = [eval7.Card(c) for c in p["board"]]
    a, b = eval7.evaluate(h + bd), eval7.evaluate(v + bd)
    return 1.0 if a > b else (0.5 if a == b else 0.0)
def def3_rows(recs, tables=None, fired=True):
    return [p for r in recs if tables is None or r["spec"]["tag"]["table"] in tables for p in r["probe"] if p.get("kind") == "def3" and p["bot"] == "hero" and (p["fired"] or not fired)]
def rr4_net(recs, tables=None):
    rs = [p for r in recs if tables is None or r["spec"]["tag"]["table"] in tables for p in r["probe"] if p.get("kind") == "rr4" and p["bot"] == "hero"]
    h = hero_hands(recs, tables)
    return len(rs), sum(p["net"] for p in rs) / max(1, h), h
FT = {"develop_forecast_dev_v1"}
if what in ("d5", "all"):
    def cat(names):
        out = []
        for n in names:
            r = load(n)
            if r: out += r
        return out or None
    A, B = cat(["f9_ev7b", "f9b_ev7b", "f9c_ev7b", "f9d_ev7b"]), cat(["f7_ev6", "f9b_ev6", "f9c_ev6", "f9d_ev6"])
    if A: print("seeds used:", min(r["spec"]["tag"]["seed"] for r in A), "-", max(r["spec"]["tag"]["seed"] for r in A), "(%d seeds)" % len({r["spec"]["tag"]["seed"] for r in A}))
    if A and B:
        print("## D5 forecast develop field, seeds 141-164 (bar: ev7 - ev6 >= +3, lower end > 0)")
        d = paired(A, B, FT); print("ev7 - ev6 %s -> %s; level ev6 %s ev7 %s" % (ci(d), "PASS" if d[1] > 3 else ("FAIL (interval below the bar)" if d[2] < 3 else "UNRESOLVED (interval straddles +3)"), f1(level(B)[0]), f1(level(A)[0])))
        print("bust rate: ev6 %.3f ev7 %.3f (matches %d / %d)" % (bust(B), bust(A), len(B), len(A)))
        for nm, R in (("ev6", B), ("ev7", A)):
            n, v, h = rr4_net(R); print("%s re-raised opens (rung-three trigger rows): %.2f per 100 hero hands (BB), rows %d, hero hands %d, net per hand BB-chips/hand %.2f" % (nm, 100.0 * n / h, n, h, v))
        fr = def3_rows(A); trig = def3_rows(A, fired=False)
        print("def3: triggers %d, firings %d (%.3f per 100 hero hands); cases %s" % (len(trig), len(fr), 100.0 * len(fr) / hero_hands(A), dict(collections.Counter(p["case"] for p in fr))))
        print("errors/timeouts (matches, bad):", errs("f9_ev7b", "f7_ev6"))
        # lower-noise readings on the same matches (diagnostics): hands 1-100 only; hands where a trigger occurred (rung-three or def3 rows, either arm)
        def hero_net(R, sel):
            per = collections.defaultdict(list)
            for r in R:
                t = r["spec"]["tag"]; ph = r["per_hand_net"]["hero"]
                per[(t["seed"], t["rot"])] = sel(r, ph)
            return per
        def paired_hand(sel_fn, label):
            ga, gb = collections.defaultdict(list), collections.defaultdict(list)
            hands_a = hands_b = 0
            na, nb = {}, {}
            for R, store in ((A, na), (B, nb)):
                for r in R:
                    t = r["spec"]["tag"]; store[(t["seed"], t["rot"])] = sel_fn(r)
            cl = collections.defaultdict(list)
            for k in na:
                (sa, ca), (sb, cb) = na[k], nb[k]
                cl[k[0]].append((sa - sb, max(1, (ca + cb) / 2.0)))
            vals = [sum(x for x, _ in v) / max(1.0, sum(h for _, h in v)) for v in cl.values()]
            print("%s: ev7 - ev6 (BB per 100 hero hands; chips per hero hand = BB/100) %s" % (label, ci(boot(vals))))
        first100 = lambda r: (sum(r["per_hand_net"]["hero"][:100]), sum(alive(r)[:100]))
        paired_hand(first100, "hands 1-100")
        trig = collections.defaultdict(set)
        for R in (A, B):
            for r in R:
                for p in r["probe"]:
                    if p["bot"] == "hero" and p.get("kind") in ("rr4", "def3"):
                        trig[r["spec"]["match_id"]].add(p["hand_num"])
        def on_trig(r):
            hs = trig.get(r["spec"]["match_id"], set()); ph = r["per_hand_net"]["hero"]
            return sum(ph[h] for h in hs if h < len(ph)), sum(alive(r))
        paired_hand(on_trig, "trigger hands (union of both arms)")
if what in ("d3", "all"):
    cr6, cr7, b6, b7 = (load(n) for n in ("d3_cr_ev6", "d3_cr_ev7b", "d3_base_ev6", "d3_base_ev7b"))
    if all(x is not None for x in (cr6, cr7, b6, b7)):
        print("\n## D3 crude re-raise-everything hero (atlas_reraise), gain over base_flags_off at the same table, seeds 141-160")
        g6, g7 = pair_gain(cr6, b6), pair_gain(cr7, b7)
        fall = boot([g6[s] - g7[s] for s in sorted(g6)])
        ok = (fall[0] >= 5 and fall[1] > 0) or (statistics.fmean(g6.values()) <= 0 and statistics.fmean(g7.values()) <= 0)
        print("gain vs five ev6 %s; vs five ev7 %s; fall %s -> D3 %s (bar: fall >= 5 with lower end > 0, or both gains <= 0)" % (ci(boot(g6.values())), ci(boot(g7.values())), ci(fall), "PASS" if ok else "FAIL"))
        print("errors:", errs("d3_cr_ev6", "d3_cr_ev7b", "d3_base_ev6", "d3_base_ev7b"))
if what in ("d4", "all"):
    A, B, SA, SB = load("u7_ev7b"), load("u7_ev6"), load("us7_ev7b"), load("us7_ev6")
    UN = {"ghosts pooled": UNITS["ghost4"], "house + reference pooled": UNITS["house5ref"], "mirror ev2g": UNITS["mirror_ev2g"], "crude re-raisers": UNITS["crude_reraisers"],
          "defender_call": UNITS["defender_call"], "defender_raise": UNITS["defender_raise"], "sticky re-raiser": {"develop_mirror_sticky_reraiser"}}
    rows_ = []
    if A and B:
        for u, T in UN.items(): rows_.append((u, paired(A, B, T), -2))
        rows_.append(("reference bots alone", paired(A, B, {"reference_bots"}), -4))
    if SA and SB:
        for s, T in SHIFTS.items(): rows_.append(("shifted " + s, paired(SA, SB, T), -2))
    if rows_:
        print("\n## D4 ev7 - ev6 (seeds 141-160; shifted 141-150)\n| unit | diff [95%] | bar |\n|---|---|---|")
        for u, d, bar in rows_: print("| %s | %s | %s (%+d) |" % (u, ci(d), "PASS" if d[0] >= bar else "FAIL", bar))
        print("errors:", errs("u7_ev7b", "u7_ev6", "us7_ev7b", "us7_ev6"))
if what in ("d2", "all"):
    allr = []; per = []
    for n in ("f9_ev7b", "u7_ev7", "us7_ev7"):
        R = load(n)
        if R is None: continue
        fr = def3_rows(R); h = hero_hands(R); allr += fr
        xs = [p["dx"]["def3.fired.x_milli"] / 1000 for p in fr]; gs = [p["dx"]["def3.fired.g_milli"] / 1000 for p in fr]
        if fr: print("%s: firings %d (%.3f per 100 hero hands), A %d B %d; x mean %.3f [%.3f, %.3f]; g mean %.3f [%.3f, %.3f]" % (n, len(fr), 100.0 * len(fr) / h, sum(p["case"] == "A" for p in fr), sum(p["case"] == "B" for p in fr), statistics.fmean(xs), min(xs), max(xs), statistics.fmean(gs), min(gs), max(gs)))
    called = [(win(p), p["dx"]["def3.fired.e_milli"] / 1000.0, p) for p in allr if (p["case"] == "B" and p.get("x_resp") in ("call", "all_in")) or (p["case"] == "A")]
    called = [(w, e, p) for w, e, p in called if w is not None]
    fo = sum(1 for p in allr if p["case"] == "B" and p.get("x_resp") == "fold")
    print("\n## D2 pooled: firings %d, Y folded to our shove %d, called with showdown %d: realised win share %s, predicted e %s (bar: within 0.08 on >= 100 called)" % (len(allr), fo, len(called),
          "%.3f" % statistics.fmean(w for w, _, _ in called) if called else "-", "%.3f" % statistics.fmean(e for _, e, _ in called) if called else "-"))
