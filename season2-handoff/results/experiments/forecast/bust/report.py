"""rows.jsonl + matches.jsonl -> tables.md (all tables of the note) and examples.md."""
import json, collections, random, statistics as st, gzip
from pathlib import Path
D = Path(__file__).resolve().parent
rows = [json.loads(l) for l in open(D / "rows.jsonl")]; ms = [json.loads(l) for l in open(D / "matches.jsonl")]
out = []; P = out.append
def mean(x): x = [v for v in x if v is not None]; return sum(x) / len(x) if x else float("nan")
def fm(x, n=2): return "-" if x != x else ("%." + str(n) + "f") % x

# ---- 1 level
by = collections.defaultdict(list)
for m in ms: by[m["seed"]].append(m)
lv = lambda ss: mean([m["score"] / 400 for s in ss for m in by[s]])
seeds = sorted(by); rng = random.Random(1); bs = sorted(lv([rng.choice(seeds) for _ in seeds]) for _ in range(4000))
br = lambda ss: mean([m["bust"] for s in ss for m in by[s]]); bb = sorted(br([rng.choice(seeds) for _ in seeds]) for _ in range(4000))
surv = [m["score"] / 400 for m in ms if not m["bust"]]
P("### 1. Level and bust rate (%d matches, seeds %d-%d)\n" % (len(ms), seeds[0], seeds[-1]))
P("| run | matches | level BB/100 [95% over seeds] | bust rate [95%] | mean BB/100 when surviving |\n|---|---|---|---|---|")
P("| this run (debug build, subprocess) | %d | %+.1f [%+.1f, %+.1f] | %.3f [%.3f, %.3f] | %+.1f |" % (len(ms), lv(seeds), bs[100], bs[3900], br(seeds), bb[100], bb[3900], mean(surv)))
P("| container, seeds 101-124 | 144 | +14.4 [+5.3, +23.1] | 0.625 | about +80 |\n")
P("Matches with a hero or any-seat error: %d.\n" % sum(m["errors"] > 0 for m in ms))

def coarse(r):
    if not r.get("cls"): return
    m, f = r["made"], r["facing"]
    if r["street"] == "preflop":
        r["made_c"] = "pre premium (QQ+,AK)" if m in ("pair QQ+", "AK") else "pre strong (88-JJ,AQ/AJ/ATs/Axs)" if m in ("pair 88-JJ", "AQ/AJ/ATs/Axs") else "pre other (22-77,broadway,suited conn,junk)"
        r["facing_c"] = "pre unopened/limp" if f.startswith("pre: unopened") else "pre vs raise/shove"
    else:
        r["made_c"] = ("air/draw" if m.startswith("nothing") or m in ("draw", "board trips", "board two pair") else "weak pair (second/low/under)" if m in ("second pair", "low pair", "underpair") else
                       "top pair/overpair" if m in ("top pair", "overpair") else "two pair" if m == "two pair" else "set/trips/straight+")
        r["facing_c"] = "post no bet" if f == "post: no bet" else "post vs bet <=1/2 pot" if f == "post: vs <=1/2 pot" else "post vs bet >1/2 pot"
    r["depth_c"] = "<=20bb" if r["stack_b"] in ("<=10", "10-20") else ">100bb" if r["stack_b"] == ">100" else "20-100bb"
    r["street_c"] = r["street"]
for r in rows: coarse(r)
with open(D / "rows_c.jsonl", "w") as fo:
    for r in rows: fo.write(json.dumps(r) + "\n")
hands = lambda r: r
bustrows = [r for r in rows if r["bust"]]; fatal = [r for r in rows if r["fatal"]]; big = [r for r in rows if r["big"]]
P("Busts %d (matches with a bust: %d), fatal hands (bust or loss >= half the hand-start stack) %d, big wins (gain >= half) %d.\n" % (len(bustrows), sum(m["bust"] for m in ms), len(fatal), len(big)))

def cls_table(rs, title):
    t = collections.defaultdict(list)
    for r in rs: t[r["cls"] or "no crossing decision"].append(r)
    P("### %s (n=%d)\n" % (title, len(rs)))
    P("| class | n | share | own eq (n) | true eq | needed eq | true<needed |\n|---|---|---|---|---|---|---|")
    for k, v in sorted(t.items(), key=lambda kv: -len(kv[1])):
        own = [r["bot_eq"] for r in v if r.get("bot_eq") is not None]
        P("| %s | %d | %.0f%% | %s (%d) | %s | %s | %s |" % (k, len(v), 100 * len(v) / len(rs), fm(mean(own)), len(own), fm(mean([r.get("p_true") for r in v])), fm(mean([r.get("need") for r in v])),
            "%.0f%%" % (100 * mean([r["p_true"] < r["need"] for r in v if r.get("p_true") is not None and r.get("need") is not None]))))
    ow = [(r["bot_eq"], r["p_true"]) for r in rs if r.get("bot_eq") is not None and r.get("p_true") is not None]
    P("| paired subset (own eq present) | %d | | %s | %s | | |\n" % (len(ow), fm(mean([a for a, b in ow])), fm(mean([b for a, b in ow]))))
cls_table(bustrows, "2a. Busts by crossing-decision class"); cls_table(fatal, "2b. All fatal hands")

def dim(rs, key, title):
    t = collections.defaultdict(list)
    for r in rs: t[r.get(key) if not isinstance(r.get(key), list) else ",".join(r[key]) or "none"].append(r)
    P("**%s (busts)**\n\n| value | n | share | own eq (n) | true eq |\n|---|---|---|---|---|" % title)
    for k, v in sorted(t.items(), key=lambda kv: -len(kv[1])):
        own = [r["bot_eq"] for r in v if r.get("bot_eq") is not None]
        P("| %s | %d | %.0f%% | %s (%d) | %s |" % (k, len(v), 100 * len(v) / len(rs), fm(mean(own)), len(own), fm(mean([r.get("p_true") for r in v]))))
    P("")
for k, t in (("made", "Made-hand class at the decision"), ("facing", "Facing"), ("stack_b", "Hero stack at hand start (BB)"), ("n_opp", "Opponents live at the decision"), ("rungs", "Preflop rung fired in the hand")): dim(bustrows, k, t)
t = collections.Counter(w for r in bustrows for w in r["opp_winner"][:1]); P("**Opponent taking the bust pot (busts)**: " + ", ".join("%s %d" % kv for kv in t.most_common()) + "\n")
tf = collections.Counter(w for r in fatal for w in r["opp_winner"][:1]); P("Same over all fatal hands: " + ", ".join("%s %d" % kv for kv in tf.most_common()) + "\n")
top2 = [k for k, _ in t.most_common(2)]

PK = ["street", "typ", "made", "facing"]
def pat(r): return tuple(r[k] for k in PK) if r.get("cls") else None
def patterns(rs, title, n=10):
    c = collections.defaultdict(list)
    for r in rs:
        if pat(r): c[pat(r)].append(r)
    P("### %s\n\n| # | street | action | made hand | facing | n | share | own eq (n) | true eq | needed |\n|---|---|---|---|---|---|---|---|---|---|" % title)
    for i, (k, v) in enumerate(sorted(c.items(), key=lambda kv: -len(kv[1]))[:n]):
        own = [r["bot_eq"] for r in v if r.get("bot_eq") is not None]
        P("| %d | %s | %s | %s | %s | %d | %.0f%% | %s (%d) | %s | %s |" % ((i + 1,) + k + (len(v), 100 * len(v) / len(rs), fm(mean(own)), len(own), fm(mean([r["p_true"] for r in v])), fm(mean([r["need"] for r in v])))))
    P("")
    return [k for k, _ in sorted(c.items(), key=lambda kv: -len(kv[1]))[:3]]
top3f = patterns(bustrows, "3a. Ten most common bust patterns (fine classes)")
PK = ["street", "typ", "made_c", "facing_c"]
top3 = patterns(bustrows, "3a2. Ten most common bust patterns (coarse classes; used for the examples)")
patterns(fatal, "3b. Same over all fatal hands (coarse)")
for o in top2: patterns([r for r in bustrows if r["opp_winner"][:1] == [o]], "3c. Busts whose pot %s won (coarse)" % o, 8)

# ---- 5 rule conditions
cross = [r for r in rows if r.get("cls")]
others = lambda r: not r["fatal"] and not r["big"]
def cond_stats(f):
    b = sum(f(r) for r in bustrows if r.get("cls")); fa = sum(f(r) for r in fatal if r.get("cls")); w = sum(f(r) for r in big if r.get("cls")); o = sum(f(r) for r in cross if others(r))
    return b, fa, w, o
nb = sum(1 for r in bustrows); nfa = len(fatal); nw = len(big)
cands = collections.defaultdict(list)
dims = ("made", "facing", "stack_b", "street", "typ", "n_opp")
import itertools
for r in cross:
    pass
def keyf(sel): return lambda r: all(r.get(k) == v for k, v in sel)
tested = {}
for r in bustrows:
    if not r.get("cls"): continue
    for nd in (1, 2, 3):
        for ks in itertools.combinations(("made_c", "facing_c", "depth_c"), nd):
            tested[tuple((k, r[k]) for k in ks)] = None
res = []
for sel in tested:
    b, fa, w, o = cond_stats(keyf(sel))
    if b >= 4: res.append((sel, b, fa, w, o))
P("### 5. Candidate conditions (coarse made-hand class x facing x depth), crossing decision only\n")
P("Columns: busts / fatal hands / big wins / other crossing hands whose crossing decision meets the condition. 'cost' = big wins with that crossing / busts avoided. Only conditions covering >= 3 busts; sorted by busts; ratio < 1.5 first.\n")
P("| condition | busts | fatal | big wins | other hands | wins per bust |\n|---|---|---|---|---|---|")
for sel, b, fa, w, o in sorted(res, key=lambda x: (x[3] / x[1] >= 1.5, -x[1]))[:18]:
    P("| %s | %d | %d | %d | %d | %.2f |" % (" & ".join("%s=%s" % kv for kv in sel), b, fa, w, o, w / b))
P("\nTotals: busts %d (with a crossing decision %d), fatal %d, big wins %d (with a crossing decision %d).\n" % (nb, sum(1 for r in bustrows if r.get("cls")), nfa, nw, sum(1 for r in big if r.get("cls"))))
(D / "tables.md").write_text("\n".join(out)); print("\n".join(out)[:200])
json.dump([list(k) for k in top3], open(D / "top3.json", "w"))

# greedy union of rules with wins/bust <= 1
sel_rows = [r for r in bustrows if r.get("cls")]
def meets(sel, r): return all(r.get(k) == v for k, v in sel)
def greedy(pool_res, tag):
    picked = []; covered = set()
    for _ in range(4):
        best = None
        for sel, b, fa, w, o in pool_res:
            new = [r["hid"] + r["mid"] for r in sel_rows if meets(sel, r) and r["hid"] + r["mid"] not in covered]
            if len(new) >= 3 and w / b <= 1.0 and (best is None or len(new) > best[1]): best = (sel, len(new))
        if not best: break
        picked.append(best[0]); covered |= {r["hid"] + r["mid"] for r in sel_rows if meets(best[0], r)}
    f = lambda r: any(meets(s_, r) for s_ in picked)
    b, fa, w, o = cond_stats(f)
    P("**%s** greedy union (each rule adds >= 3 new busts, big wins per bust <= 1): " % tag + " OR ".join("(" + " & ".join("%s=%s" % kv for kv in s_) + ")" for s_ in picked) + "\n")
    P("Union: busts %d of %d, fatal hands %d of %d, big wins %d of %d with a crossing decision, other crossing hands %d of %d.\n" % (b, len(sel_rows), fa, sum(1 for r in fatal if r.get("cls")), w, sum(1 for r in big if r.get("cls")), o, sum(1 for r in cross if others(r))))
greedy(res, "All conditions.")
greedy([x for x in res if not any(str(v).startswith("pre") or v == "<=20bb" for _, v in x[0])], "Post-flop, stack above 20 BB only.")
(D / "tables.md").write_text("\n".join(out))
