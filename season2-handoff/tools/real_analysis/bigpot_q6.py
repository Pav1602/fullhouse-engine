"""Q6: our bots (9fa3d814 IveyBot, 695ec11e skantbot8) in pots of >=50 BB (contested pot >= 5000) played to showdown.
Verdict rules (fixed before the run):
  caller: C 'call too loose' if equity vs the field's range for that line < price - 0.03   (price = call / (pot after call))
  aggressor: D 'bet/shove too thin' if equity vs the field's calling range for that line < 0.47
  else if we lost the main pot (payout 0 in main layer, or equity-share result < 0.5 of pot): A 'ahead and unlucky' if equity vs actual hand >= 0.5, else B 'behind, correctly priced'
  else 'fine, won/chopped'.   Range = class mix of field (non-ours) showdown hands on the same line (street, size bin) from bigpot_q4/q2 events.
Run: .venv/bin/python -m tools.real_analysis.bigpot_q6"""
import csv, os, random, statistics as st
from collections import Counter, defaultdict
from tools.real_analysis.bigpot_common import *
from tools.real_analysis import bigpot_q2, bigpot_q4

D, META = load()
RNG = random.Random(5)
NS = 4000
ALLC = [C(x + y) for x in RANKS for y in "shdc"]
STR = {str(c): c for c in ALLC}


def bin3(ratio, shove):
    if shove or ratio > 1.25:
        return "over/shove"
    return "<0.75" if ratio < 0.75 else "0.75-1.25"


# ---- field ranges (exclude ours)
q4 = [e for e in bigpot_q4.events() if not e["ours"]]
LINE = defaultdict(Counter)   # (role_of_range, street, bin3) -> class counter
for e in q4:
    LINE[(e["role"], e["street"], bin3(e["ratio"], e["shove"]))][e["cls"]] += 1
q2 = [e for e in bigpot_q2.events() if not e["ours"]]
PRE = defaultdict(Counter)    # (role_of_range, stackgroup) -> class counter
for e in q2:
    sg = "<=40" if e["shover_stack_bb"] <= 40 else ">40"
    r = "shove" if e["role"] in ("first_shove", "re_shove") else "call"
    PRE[(r, sg)][e["cls"]] += 1
for k, v in sorted(LINE.items()):
    pass
print("field line ranges: postflop lines", len(LINE), "min n", min(sum(v.values()) for v in LINE.values()), " preflop", {k: sum(v.values()) for k, v in PRE.items()})


def combos_for_class(cl, dead):
    ranks = cl[:2]
    out = []
    if len(cl) == 2:
        for i, s1 in enumerate("shdc"):
            for s2 in "shdc"[i + 1:]:
                out.append((cl[0] + s1, cl[0] + s2))
    elif cl[2] == "s":
        for s in "shdc":
            out.append((cl[0] + s, cl[1] + s))
    else:
        for s1 in "shdc":
            for s2 in "shdc":
                if s1 != s2:
                    out.append((cl[0] + s1, cl[1] + s2))
    return [c for c in out if c[0] not in dead and c[1] not in dead]


def eq_vs_range(hero, board, counter, street, preflop):
    dead = set(hero) | set(board)
    if preflop:
        by = {cl: combos_for_class(cl, dead) for cl in counter}
    else:
        by = defaultdict(list)
        cards = [str(c) for c in ALLC if str(c) not in dead]
        for i in range(len(cards)):
            for j in range(i + 1, len(cards)):
                hole = (cards[i], cards[j])
                by[bigpot_q4.cls_at(hole, board)].append(hole)
    cls = [c for c in counter if by.get(c)]
    if not cls:
        return None
    wts = [counter[c] for c in cls]
    h = [STR[x] for x in hero]; bd = [STR[x] for x in board]
    wins = 0.0
    for _ in range(NS):
        c = RNG.choices(cls, wts)[0]
        v = RNG.choice(by[c])
        used = set(hero) | set(board) | set(v)
        need = 5 - len(board)
        deck = [x for x in ALLC if str(x) not in used]
        ro = RNG.sample(deck, need) if need else []
        hv = eval7.evaluate(h + bd + ro); ov = eval7.evaluate([STR[v[0]], STR[v[1]]] + bd + ro)
        wins += 1.0 if hv > ov else (0.5 if hv == ov else 0.0)
    return wins / NS


rows = []
for d in D:
    h = d["h"]
    if d["contested"] < 5000 or not d["sd"]:
        continue
    for ours in [b for b in h.revealed if is_ours(b)]:
        sp = d["first_allin_street"]
        acts = [a for a in h.acts if a.action not in ("small_blind", "big_blind")]
        if sp is None:
            sp = max(a.street for a in acts if a.put > 0 and a.bot_id in h.revealed)
        A = [a for a in h.acts if a.street == sp]
        aggs = [a for a in A if is_aggr(a) and a.bot_id in h.revealed and a.action not in ("small_blind", "big_blind")]
        aggr = aggs[-1] if aggs else None
        role = "none" if aggr is None else ("aggressor" if aggr.bot_id == ours else "caller")
        board = street_board(h.board, sp)
        exp_pay, share = event_equity(d, board)
        p0 = A[0].pot_before if A else 0
        opp = [b for b in h.revealed if b != ours]
        # main opponent
        if role == "caller":
            main = aggr.bot_id
        elif role == "aggressor":
            cl = [a.bot_id for a in A if a.idx > aggr.idx and a.put > 0 and a.bot_id in h.revealed and a.bot_id != ours]
            main = cl[0] if cl else opp[0]
        else:
            main = opp[0]
        # price (caller)
        req = None
        if role == "caller":
            mc = [a for a in A if a.bot_id == ours and a.action in ("call", "all_in") and a.put > 0 and a.idx > aggr.idx]
            if mc:
                req = mc[-1].put / (mc[-1].pot_before + mc[-1].put)
        # line
        ratio = (aggr.raise_to / p0) if (aggr is not None and p0 > 0 and sp > 0) else 0
        shove = bool(aggr is not None and aggr.all_in_after)
        pre = sp == 0
        eq_rng = None; line = ""
        hero = h.revealed[ours]
        if role in ("caller", "aggressor"):
            if pre:
                stk = (aggr.stack_before if aggr is not None else 0) / BB
                if role == "aggressor":
                    stk = [a for a in h.acts if a.bot_id == ours and a.street == 0 and a.all_in_after and a.put > 0]
                    stk = (stk[0].stack_before if stk else aggr.stack_before) / BB
                key = ("shove" if role == "caller" else "call", "<=40" if stk <= 40 else ">40")
                counter = PRE[key]; line = f"pre|{key[0]}|{key[1]}"
            else:
                key = ("aggressor" if role == "caller" else "caller", sp, bin3(ratio, shove))
                counter = LINE[key]; line = f"{['','flop','turn','river'][sp]}|{key[0]}|{key[2]}"
            if sp == 3 or True:
                eq_rng = eq_vs_range(hero, board, counter, sp, pre)
        net = d["pay"].get(ours, 0) - d["contrib"][ours]
        eq = share[ours]
        main_pay = d["pay"].get(ours, 0)
        lost = net < 0
        if role == "caller" and req is not None and eq_rng is not None and eq_rng < req - 0.03:
            v = "C call too loose"
        elif role == "aggressor" and eq_rng is not None and eq_rng < 0.47:
            v = "D bet/shove too thin"
        elif lost:
            v = "A ahead and unlucky" if eq >= 0.5 else "B behind, correctly priced"
        else:
            v = "fine (won or chopped)"
        cls_o = bigpot_q4.cls_at(hero, board) if sp > 0 else hole_class(hero)
        cls_v = bigpot_q4.cls_at(h.revealed[main], board) if sp > 0 else hole_class(h.revealed[main])
        rows.append(dict(bot="IveyBot" if ours.startswith("9fa3d814") else "skantbot8", mid=d["mid"][:8], hn=d["hn"], nsd=len(h.revealed), n=d["n"], street=sp, role=role, line=line,
                         hero=" ".join(hero), opp=" ".join(h.revealed[main]), board=" ".join(board), hero_cls=cls_o, opp_cls=cls_v, ratio=round(ratio, 2), shove=shove,
                         contested_bb=round(d["contested"] / BB), contrib_bb=round(d["contrib"][ours] / BB), eq_actual=round(eq, 3), eq_range=None if eq_rng is None else round(eq_rng, 3),
                         price=None if req is None else round(req, 3), net=net, exp_net=round(exp_pay[ours] - d["contrib"][ours]), verdict=v, later_bets=any(a.street > sp and a.put > 0 for a in h.acts)))
with open(os.path.join(AN, "bigpot_q6_our_hands.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print("our big pots at showdown:", len(rows), Counter(r["bot"] for r in rows))
print("net %d  expected %d" % (sum(r["net"] for r in rows), sum(r["exp_net"] for r in rows)))
for bot in ("IveyBot", "skantbot8", None):
    R = [r for r in rows if bot is None or r["bot"] == bot]
    print("\n==", bot or "both", len(R), "hands; net %d; mean eq actual %.3f" % (sum(r["net"] for r in R), st.mean(r["eq_actual"] for r in R)))
    for v in sorted({r["verdict"] for r in rows}):
        S = [r for r in R if r["verdict"] == v]
        print("  %-28s n=%3d net %8d  (won %d lost %d)" % (v, len(S), sum(r["net"] for r in S), sum(r["net"] > 0 for r in S), sum(r["net"] < 0 for r in S)))
for role in ("aggressor", "caller", "none"):
    S = [r for r in rows if r["role"] == role]
    if S:
        print("role", role, len(S), "mean eq %.3f net %d  by street" % (st.mean(r["eq_actual"] for r in S), sum(r["net"] for r in S)), {s: (sum(1 for r in S if r["street"] == s), sum(r["net"] for r in S if r["street"] == s)) for s in range(4)})
# recurring patterns among C and D
print("\nC and D by (role, line, hero_cls):")
cd = [r for r in rows if r["verdict"][0] in "CD"]
cnt = Counter((r["verdict"][0], r["role"], r["line"], r["hero_cls"]) for r in cd)
for k, n in cnt.most_common(14):
    S = [r for r in cd if (r["verdict"][0], r["role"], r["line"], r["hero_cls"]) == k]
    print("  ", k, n, "net", sum(r["net"] for r in S), "won", sum(r["net"] > 0 for r in S))
print("\nby (verdict class, hero_cls group):")
cc = Counter((r["verdict"][0], r["hero_cls"]) for r in cd)
print(cc.most_common(12))
# show the C/D hands
for r in cd:
    print("  ", r["bot"], r["mid"], r["hn"], r["verdict"][0], r["role"], r["line"], "hero", r["hero"], "(", r["hero_cls"], ") opp", r["opp"], "(", r["opp_cls"], ") board", r["board"], "eq", r["eq_actual"], "rng", r["eq_range"], "price", r["price"], "net", r["net"])
# totals: big vs small pots, all hands
print("\nTOTALS (all hands where ours dealt in)")
agg = defaultdict(lambda: [0, 0])
per_bot = defaultdict(lambda: defaultdict(lambda: [0, 0]))
for d in D:
    for b in d["start"]:
        if not is_ours(b):
            continue
        big = d["contested"] >= 5000
        sd = d["sd"] and b in d["h"].revealed
        k = ("big" if big else "small", "showdown" if sd else ("folded" if b not in d["alive"] else "won, no showdown"))
        agg[k][0] += 1; agg[k][1] += d["net"][b]
        nm = "IveyBot" if b.startswith("9fa3d814") else "skantbot8"
        per_bot[nm][k][0] += 1; per_bot[nm][k][1] += d["net"][b]
tot = []
for nm in ("IveyBot", "skantbot8", "both"):
    src = per_bot[nm] if nm != "both" else agg
    for k in sorted(src):
        tot.append([nm, k[0], k[1], src[k][0], src[k][1]])
        print("  %-9s %-6s %-17s hands %5d  net %9d" % (nm, k[0], k[1], src[k][0], src[k][1]))
with open(os.path.join(AN, "bigpot_q6_totals.csv"), "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["bot", "pot", "outcome", "hands", "net_chips"]); w.writerows(tot)
