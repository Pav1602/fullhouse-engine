import json, random, statistics as st, collections
from ffcommon import load_records
R = [json.loads(l) for l in open("enriched_cf.jsonl")]
F = [r for r in R if r["street"] == "flop" and r.get("eq_N0") is not None]
for r in F:
    r["ev"] = r["eq_all"] * (r["pot"] + r["eff"]) - r["eff"] if "eff" in r else r["eq_all"] * (r["pot"] + min(r["owed"], r["stack"])) - min(r["owed"], r["stack"])
def go(e, q): return e >= q or e >= 0.7687326130974848
def bs(v, n=4000):
    rng = random.Random(3); v = list(v)
    m = sorted(st.fmean(v[rng.randrange(len(v))] for _ in v) for _ in range(n)); return st.fmean(v), m[int(.025*n)], m[int(.975*n)-1]
keys = sorted({(r["table"], r["seed"], r["rot"]) for r in R})
for name, ek, rq in [("N0 (equity vs un-narrowed range), logged thresholds", "eq_N0", "required_eq"), ("N0 + pot odds only", "eq_N0", "pot_odds"), ("logged estimate, pot odds only (drop buffer)", "eq", "pot_odds")]:
    print(name)
    for t in ["neutral", "tight", "loose", "aggressive", "ref", "ALL"]:
        ks = [k for k in keys if t == "ALL" or k[0] == t]
        per = collections.defaultdict(float)
        for r in F:
            if r["decision"] == "fold" and go(r[ek], r[rq]):
                per[(r["table"], r["seed"], r["rot"])] += r["ev"]
        print("  %s %.2f [%.2f, %.2f]" % ((t,) + bs([per[k] / 400 for k in ks])))
# later-street play after a flop call (callflop arm)
C = load_records("../logs/main_callflop")
byh = collections.defaultdict(list)
for r in C: byh[(r["table"], r["seed"], r["rot"], r["hand_num"])].append(r)
forced = [h for h, rs in byh.items() if any(r["street"] == "flop" and r["branch"] == "decide_postflop_1930" and r["decision"] == "call" for r in rs)]
later_fold = sum(1 for h in forced if any(r["street"] in ("turn", "river") and r["decision"] == "fold" for r in byh[h]))
print("callflop arm: forced flop calls (branch 1930 -> call):", len(forced), " of which hero later folded turn/river:", later_fold, "(%.0f%%)" % (100 * later_fold / len(forced)))
N = load_records("../logs/main_nonarrow")
print("nonarrow arm: flop decisions with narrowing switched off:", sum(1 for r in N if r["street"] == "flop" and r["info"].get("strength") == "off(variant)"), "of", sum(1 for r in N if r["street"] == "flop"))
nf = [r for r in N if r["street"] == "flop"]
print("nonarrow arm flop decisions:", collections.Counter(r["decision"] for r in nf))
