import json, statistics as st, collections, sys
R = [json.loads(l) for l in open("enriched_cf.jsonl")]
F = [r for r in R if r["street"] == "flop" and r.get("eq_N0") is not None]
for r in F:
    eff = r["eff"] if "eff" in r else min(r["owed"], r["stack"])
    r["ev"] = r["eq_all"] * (r["pot"] + eff) - eff
nm = sum(400 for _ in range(240))
print("n flop decisions with ranges:", len(F), " folds:", sum(1 for r in F if r["decision"] == "fold"))
print("mean estimate / bias vs true (eq_bettor):")
for k in ("eq", "eq_N0", "eq_N1", "eq_N2"):
    v = [r[k] - r["eq_bettor"] for r in F if r["eq_bettor"] is not None]
    print("  %s mean %.3f bias %+.3f" % (k, st.fmean(r[k] for r in F), st.fmean(v)))
def go(est, req):
    return est >= req or est >= 0.7687326130974848
print("|rule|extra calls|chips each|BB/100|%EV>0|fold/100 hands(of 64006)|")
for name, ek, rq in [("logged", "eq", "required_eq"), ("N0 no narrowing", "eq_N0", "required_eq"), ("N1 dry lists always", "eq_N1", "required_eq"), ("N2 no 'strong' for paired-board single bet", "eq_N2", "required_eq"),
                     ("N0 + pot odds only", "eq_N0", "pot_odds"), ("logged est + pot odds only", "eq", "pot_odds")]:
    extra = [r for r in F if r["decision"] == "fold" and go(r[ek], r[rq])]
    e = [r["ev"] for r in extra]
    folds = sum(1 for r in F if not go(r[ek], r[rq]))
    print("|%s|%d|%.0f|%.2f|%.0f%%|%.1f|" % (name, len(extra), st.fmean(e) if e else 0, sum(e) / nm, 100 * sum(1 for x in e if x > 0) / max(1, len(e)), 100 * folds / 64006))
# attribution among +EV folds
pos = [r for r in F if r["decision"] == "fold" and r["ev"] > 0]
print("\n+EV folds:", len(pos), "of", sum(1 for r in F if r["decision"] == "fold"), " sum EV %.0f chips = %.2f BB/100" % (sum(r["ev"] for r in pos), sum(r["ev"] for r in pos) / nm))
print("  est below pot odds:", sum(1 for r in pos if r["eq"] < r["pot_odds"]), " est in [pot odds, required):", sum(1 for r in pos if r["eq"] >= r["pot_odds"]))
print("  EV share with est < pot odds: %.0f%%" % (100 * sum(r["ev"] for r in pos if r["eq"] < r["pot_odds"]) / sum(r["ev"] for r in pos)))
for k, lab in (("eq_N0", "N0"), ("eq_N1", "N1"), ("eq_N2", "N2")):
    fixed = [r for r in pos if r[k] >= r["required_eq"]]
    print("  fixed by %s (logged thresholds): %d (%.0f%% of count, %.0f%% of EV)" % (lab, len(fixed), 100 * len(fixed) / len(pos), 100 * sum(r["ev"] for r in fixed) / sum(r["ev"] for r in pos)))
fixed = [r for r in pos if r["eq"] >= r["pot_odds"]]
print("  fixed by removing the buffer alone: %d (%.0f%% of count, %.0f%% of EV)" % (len(fixed), 100 * len(fixed) / len(pos), 100 * sum(r["ev"] for r in fixed) / sum(r["ev"] for r in pos)))
# per type, rule N0
print("\nper type, rule N0 (no narrowing), logged thresholds: extra calls / chips each / BB/100 (pot-odds EV, true eq vs all)")
for t in ["neutral", "tight", "loose", "aggressive", "ref"]:
    ex = [r for r in F if r["table"] == t and r["decision"] == "fold" and go(r["eq_N0"], r["required_eq"])]
    e = [r["ev"] for r in ex]
    print("  %s %d %.0f %.2f" % (t, len(ex), st.fmean(e) if e else 0, sum(e) / (400 * 48)))
# margin
fo = [r for r in F if r["decision"] == "fold"]
print("\nfolds: P(true eq vs bettor > pot odds) = %.1f%% ; mean true eq %.3f vs mean pot odds %.3f ; logged est %.3f" % (
    100 * sum(1 for r in fo if r["eq_bettor"] is not None and r["eq_bettor"] > r["pot_odds"]) / len(fo), st.fmean(r["eq_bettor"] for r in fo if r["eq_bettor"] is not None), st.fmean(r["pot_odds"] for r in fo), st.fmean(r["eq"] for r in fo)))
# bias by hand class with N0
print("\nbias by hand class: logged est | N0 (no narrowing)")
d = collections.defaultdict(list)
for r in F:
    if r["eq_bettor"] is not None:
        d[r["hero_class"]].append((r["eq"] - r["eq_bettor"], r["eq_N0"] - r["eq_bettor"]))
for k, v in sorted(d.items()):
    print("  %s n=%d %+.3f | %+.3f" % (k, len(v), st.fmean(a for a, b in v), st.fmean(b for a, b in v)))
