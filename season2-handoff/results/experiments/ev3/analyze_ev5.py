"""H1-H4 for ev5 (ev_rr4_sq, ev_hold). From season2-handoff/:  .venv/bin/python results/experiments/ev3/analyze_ev5.py"""
import sys, statistics, collections
sys.path.insert(0, "/home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff/results/experiments/ev3")
from lib3 import *


def pair_gain(hero, base):
    """gain of `hero` over `base` at the same table (keys carry the table name); cluster = seed"""
    bb = {(r["spec"]["tag"]["seed"], r["spec"]["tag"]["rot"]): r["chip_delta"]["hero"] for r in base}
    d = collections.defaultdict(list)
    for r in hero:
        t = r["spec"]["tag"]
        d[t["seed"]].append(r["chip_delta"]["hero"] - bb[(t["seed"], t["rot"])])
    assert all(len(v) == 6 for v in d.values())
    return {s: sum(v) / (6 * H) for s, v in d.items()}


def counters(recs, prefix):
    c = collections.Counter()
    for r in recs:
        for b, v in r.get("dbg", {}).items():
            for k, x in v["counts"].items():
                if k.startswith(prefix):
                    c[k] += x
    return c


out = {}
print("## H1 crude squeeze hero vs five copies: gain over base hero at the same table (seeds 101-120)")
rb, rs, ab, as_ = (load(n) for n in ("r_base", "r_sq", "a_base", "a_sq"))
if all(x is not None for x in (rb, rs, ab, as_)):
    assert sum(check(x) for x in (rb, rs, ab, as_)) == 0
    gr, gn = pair_gain(rs, rb), pair_gain(as_, ab)
    print("reference (five ev3g): %s   new (five ev5a): %s   -> H1 %s (bar: new gain <= +10, point)" % (ci(boot(gr.values())), ci(boot(gn.values())), "PASS" if statistics.fmean(gn.values()) <= 10 else "FAIL"))
    print("hero level: base %s -> %s at ev3g copies; squeezer %s -> %s at ev5a copies" % (f1(level(rb)[0]), f1(level(ab)[0]), f1(level(rs)[0]), f1(level(as_)[0])))
print("\n## H2 crude re-raise-back hero vs five copies of ev5b: fall of its gain (seeds 101-120)")
fb, bb_, bf = load("r_fb"), load("b_base"), load("b_fb")
if all(x is not None for x in (rb, fb, bb_, bf)):
    assert sum(check(x) for x in (fb, bb_, bf)) == 0
    gr, gn = pair_gain(fb, rb), pair_gain(bf, bb_)
    fall = [gr[s] - gn[s] for s in sorted(gr)]
    b = boot(fall)
    print("reference gain %s   new gain %s   fall %s -> H2 %s (bar: fall >= 6 and lower end > 0)" % (ci(boot(gr.values())), ci(boot(gn.values())), ci(b), "PASS" if b[0] >= 6 and b[1] > 0 else "FAIL"))
UN = {"ghosts pooled": UNITS["ghost4"], "house + reference pooled": UNITS["house5ref"], "mirror ev2g": UNITS["mirror_ev2g"], "crude re-raisers": UNITS["crude_reraisers"],
      "defender_call": UNITS["defender_call"], "defender_raise": UNITS["defender_raise"], "sticky re-raiser": {"develop_mirror_sticky_reraiser"}}
print("\n## H3 ev5 hero minus ev3g hero (bar: not below -2; point estimate)")
A, B = load("u_ev5"), load("u_ev3g")
SA, SB = load("us_ev5"), load("us_ev3g")
rows_ = []
if A is not None and B is not None:
    assert check(A) + check(B) == 0
    for u, T in UN.items():
        rows_.append((u, paired(A, B, T), level(B, T)[0], level(A, T)[0]))
if SA is not None and SB is not None:
    assert check(SA) + check(SB) == 0
    for s, T in SHIFTS.items():
        rows_.append(("shifted " + s, paired(SA, SB, T), level(SB, T)[0], level(SA, T)[0]))
print("| unit | ev5 - ev3g [95%] | level ev3g -> ev5 | bar |\n|---|---|---|---|")
for u, d, lb, la in rows_:
    print("| %s | %s | %s -> %s | %s |" % (u, ci(d), f1(lb), f1(la), "PASS" if d[0] >= -2 else "FAIL"))
print("H3 %s" % ("PASS" if rows_ and all(d[0] >= -2 for _, d, _, _ in rows_) else "FAIL"))
print("\n## H4 counters (copies in the H1/H2 arms; ev5 hero in the H3 arms)")
for name, recs, prefix in (("a_sq (five ev5a copies, hero crude squeezer)", load("a_sq"), "ev4sq."), ("b_fb (five ev5b copies, hero crude re-raise-back)", load("b_fb"), "hold."),
                           ("u_ev5 hero, all H3 tables", A, "ev4sq."), ("u_ev5 hero, all H3 tables", A, "hold."), ("us_ev5 hero, shifted tables", SA, "ev4sq."), ("us_ev5 hero, shifted tables", SA, "hold.")):
    if recs is None: continue
    c = counters(recs, prefix)
    hands = sum(sum(alive(r, w)) for r in recs for w in r["per_hand_net"] if (w == "hero") == name.startswith(("u_ev5", "us_ev5")))
    keys_ = [k for k in c if k.endswith((".trig", ".fired", ".held_rule"))]
    print("%s: %s  per 100 hands of the bots counted (%d hands): fired %.2f, trig %.2f" % (name, {k: c[k] for k in sorted(keys_)}, hands,
          100.0 * c.get(prefix + "fired", 0) / max(1, hands), 100.0 * c.get(prefix + "trig", 0) / max(1, hands)))
print("\nopponents' answers when fired (hero's rr4sq / hold rows of the ev5 hero, and the copies' rows in the habit arms)")
for name, recs, kind in (("a_sq copies, rr4sq", load("a_sq"), "rr4sq"), ("b_fb copies, hold", load("b_fb"), "hold"), ("u_ev5 hero, rr4sq", A, "rr4sq"), ("u_ev5 hero, hold", A, "hold"), ("us_ev5 hero, rr4sq", SA, "rr4sq"), ("us_ev5 hero, hold", SA, "hold")):
    if recs is None: continue
    want_hero = name.startswith(("u_ev5", "us_ev5"))
    rs_ = [p for r in recs for p in r.get("probe", []) if p.get("kind") == kind and p.get("fired") and ((p["bot"] == "hero") == want_hero)]
    resp = [p for p in rs_ if p.get("resp") is not None]
    xr = collections.Counter(p.get("x_resp") for p in resp)
    nets = [p["net"] for p in rs_]
    print("%s: fired rows %d; with answers %d; all answered fold %.3f; first answer of the re-raiser %s; mean hand net per firing %s" % (name, len(rs_), len(resp),
          statistics.fmean(p["all_fold"] for p in resp) if resp else float("nan"), dict(xr), f1(statistics.fmean(nets)) if nets else "-"))
