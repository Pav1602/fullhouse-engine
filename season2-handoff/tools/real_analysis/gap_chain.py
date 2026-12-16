"""Flop-bet chain: card arithmetic (share of random hands that are pair+ or strong draw), minimum weak share of bets,
minimum defence (MDF), turn second barrels; also heterogeneity (extreme-bot shares, per-agent spread) and bet-size tails.
Needs results/gap/gap_stats.json (gap_stats.py). Seeded; single process.
Run from season2-handoff:  .venv/bin/python tools/real_analysis/gap_chain.py   -> results/gap/gap_chain.json
Definitions (made = better than board alone): pocket pair, or a hole rank equal to a board rank (pair/two pair/trips), or a
made straight/flush. Strong draw (not made): 4 to a flush using >=1 hole card, or >=2 distinct ranks that complete a straight
(8 outs). Weak = everything else (includes underpairs-to-board? no: pocket pairs count as made). Unpaired/paired = flop texture.
"""
import itertools, json, os, random, sys
import numpy as np
S2 = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, S2)
from tools.real_analysis import gap_stats as G   # noqa: E402

def rk(c): return c // 4
def su(c): return c % 4

def has_straight(ranks):
    s = set(ranks)
    if 12 in s: s = s | {-1}
    return any(all((lo + i) in s for i in range(5)) for lo in range(-1, 9))

def straight_outs(ranks):
    """number of distinct ranks that would complete a straight"""
    n = 0
    for r in range(13):
        if r not in ranks and has_straight(set(ranks) | {r}): n += 1
    return n

def classify(hole, board):
    """-> 0 weak, 1 strong draw (not made), 2 made (better than board alone)"""
    cards = list(hole) + list(board)
    ranks = [rk(c) for c in cards]; suits = [su(c) for c in cards]
    brk = [rk(c) for c in board]
    if rk(hole[0]) == rk(hole[1]) or rk(hole[0]) in brk or rk(hole[1]) in brk:
        return 2
    if has_straight(ranks): return 2
    if any(suits.count(s) >= 5 for s in range(4)): return 2
    for s in range(4):
        if suits.count(s) == 4 and any(su(h) == s for h in hole): return 1
    if straight_outs(set(ranks)) >= 2: return 1
    return 0

def chen(a, b):
    def base(r): return {12: 10, 11: 8, 10: 7, 9: 6}.get(r, (r + 2) / 2.0)
    hi, lo = max(rk(a), rk(b)), min(rk(a), rk(b))
    if hi == lo: return max(5, 2 * base(hi))
    s = base(hi); gap = hi - lo - 1
    if su(a) == su(b): s += 2
    s -= {0: 0, 1: 1, 2: 2, 3: 4}.get(gap, 5)
    if gap <= 1 and hi < 10: s += 1
    return np.ceil(s)

def arithmetic(n=60000, seed=1, top=None):
    rnd = random.Random(seed)
    combos = list(itertools.combinations(range(52), 2))
    if top:
        sc = sorted(combos, key=lambda c: -chen(*c))
        combos = sc[:int(top * len(sc))]
    res = {"unpaired": np.zeros(3), "paired": np.zeros(3)}
    turn = {"unpaired": np.zeros((3, 3)), "paired": np.zeros((3, 3))}   # [flop class][turn class]
    for _ in range(n):
        hole = rnd.choice(combos)
        rest = [c for c in range(52) if c not in hole]
        board = rnd.sample(rest, 3)
        t = rnd.choice([c for c in rest if c not in board])
        tex = "paired" if len({rk(c) for c in board}) < 3 else "unpaired"
        c1 = classify(hole, board); c2 = classify(hole, board + [t])
        res[tex][c1] += 1; turn[tex][c1, c2] += 1
    out = {}
    for tex in res:
        tot = res[tex].sum()
        out[tex] = {"n": int(tot), "weak": res[tex][0] / tot, "draw": res[tex][1] / tot, "made": res[tex][2] / tot,
                    "value_or_draw": (res[tex][1] + res[tex][2]) / tot, "turn_given_flop": (turn[tex] / np.maximum(turn[tex].sum(1, keepdims=True), 1)).tolist()}
    pu = res["unpaired"].sum() / (res["unpaired"].sum() + res["paired"].sum())
    out["share_unpaired_flops"] = pu
    out["mix_value_or_draw"] = pu * out["unpaired"]["value_or_draw"] + (1 - pu) * out["paired"]["value_or_draw"]
    # turn: value-or-draw on turn, jointly with flop class (mix over textures)
    jt = (np.array(turn["unpaired"]) + np.array(turn["paired"])) / (res["unpaired"].sum() + res["paired"].sum())   # P(flop class i, turn class j)
    out["joint_flop_turn"] = jt.tolist()
    return out

def min_weak(q, f):
    """smallest weak share among bets if the bettor bets fraction f of hands, best-first, value/draw share of hands q"""
    return max(0.0, 1 - q / f) if f > 0 else None

def second_barrel_minweak(jt, f1, f2):
    jt = np.array(jt); a = jt[1:, :].sum()              # P(value or draw on flop)
    vd_vd = jt[1:, 1:].sum(); w_vd = jt[0, 1:].sum()     # P(VD flop & VD turn), P(weak flop & VD turn)
    fill = max(0, f1 - a) / (1 - a); scale = min(1, f1 / a)
    V2 = scale * vd_vd + fill * w_vd
    share_value = min(1.0, V2 / (f1 * f2)) if f1 * f2 > 0 else None
    return 1 - share_value, a

def mdf(s): return 1 / (1 + s)

def main():
    S = json.load(open(os.path.join(S2, "results/gap/gap_stats.json")))
    A = arithmetic(); B = arithmetic(top=0.30, seed=2)
    out = {"arith_any": A, "arith_top30": B}
    groups = ["field", "house_neutral", "house_tight", "house_loose", "house_aggressive", "ref_aggressor", "ref_mathematician", "ref_ref_bot_2", "ref_shark", "ref_template", "ours_695ec11e", "ours_9fa3d814"]
    def rate(fam, g, hu=None):
        r = S["families"][fam]
        if g == "field":
            po = r["field"]["per_outcome"]
            return po[1]["mean"] if po else None, r["field"]["pooled"][1]
        return (r[g]["freq"][1] if r[g]["freq"] else None), r[g]["n"]
    rows = {}
    for g in groups:
        row = {}
        row["cbet_hu"], row["cbet_hu_n"] = rate("flop bet prev aggr, HU", g)
        row["probe_hu"], row["probe_hu_n"] = rate("flop bet non-aggr, HU", g)
        row["cbet_all"], _ = rate("flop bet, prev aggressor", g)
        row["probe_all"], _ = rate("flop bet, non-aggr (checked to)", g)
        row["turn_cbet"], _ = rate("turn bet, prev aggressor", g)
        sz = S["sizes"]["1"][g]; row["flop_size"] = sz.get("median_of_bot_medians", sz.get("median")) if isinstance(sz, dict) else None
        rows[g] = row
    out["rates"] = rows
    qa, qb = A["mix_value_or_draw"], B["mix_value_or_draw"]
    chain = {}
    for g, row in rows.items():
        c = {}
        for role in ("cbet_all", "probe_all"):
            f = row[role]
            if f is None: c[role] = None; continue
            c[role] = {"f": f, "min_weak_any": min_weak(qa, f), "min_weak_top30": min_weak(qb, f)}
        s = row["flop_size"]
        c["mdf"] = mdf(s) if s else None
        c["breakeven_bluff_share"] = s / (1 + s) if s else None
        f1, f2 = row["cbet_all"], row["turn_cbet"]
        if f1 and f2:
            mw_any, a_any = second_barrel_minweak(A["joint_flop_turn"], f1, f2)
            mw_top, a_top = second_barrel_minweak(B["joint_flop_turn"], f1, f2)
            c["second_barrel"] = {"f1": f1, "f2": f2, "min_weak_any": mw_any, "min_weak_top30": mw_top}
        chain[g] = c
    out["chain"] = chain
    # heterogeneity and tails
    real = [h for m in G.load_real() for h in m["hands"]]
    bs = G.stats_for(real)
    field = {b: d for b, d in bs.items() if d["hands"] >= G.MIN_HANDS and not b.startswith(G.OURS)}
    hs = G.stats_for([h for m in map(json.loads, open(os.path.join(S2, "results/oppmodel/fit.jsonl"))) for h in m["hands"]], only=lambda b: b.startswith("nlhe6-"))
    het = {}
    def per_bot(bset, fam, i):
        return {b: v[1][i] for b, v in G.freqs(bset, fam).items()}
    for name, fam, i in (("fold_to_flop_bet", "flop facing bet", 0), ("cbet_flop_HU", "flop bet prev aggr, HU", 1), ("probe_flop", "flop bet, non-aggr (checked to)", 1),
                         ("first_in_raise_CO", "first-in CO", 2), ("first_in_limp_BTN", "first-in BTN", 1)):
        f, h = per_bot(field, fam, i), per_bot(hs, fam, i)
        fv, hv = np.array(list(f.values())), np.array(list(h.values()))
        het[name] = {"field_n": len(fv), "field_sd": float(fv.std(ddof=1)), "field_share_le_5pct": float((fv <= .05).mean()), "field_share_ge_90pct": float((fv >= .90).mean()),
                     "house_agents_n": len(hv), "house_sd": float(hv.std(ddof=1)) if len(hv) > 1 else None, "house_min": float(hv.min()) if len(hv) else None, "house_max": float(hv.max()) if len(hv) else None}
    out["heterogeneity"] = het
    # share of real bots whose pooled flop/turn/river bets are never made (never bet when checked to)
    nb = 0; tot = 0
    for b, d in field.items():
        v = G.family_counts(d["cnt"], ["probe_flop", "probe_turn", "probe_river", "cbet_flop", "cbet_turn", "cbet_river"])[:2]
        if v.sum() >= 40: tot += 1; nb += (v[1] / v.sum()) < 0.03
    out["heterogeneity"]["field_bots_that_almost_never_bet_postflop(<3% of 40+ chances)"] = [nb, tot]
    # bet-size tails: share of bets > 1.0 pot, by street
    tails = {}
    for st in (1, 2, 3):
        fa = [x for d in field.values() for x in d["sizes"][st]]
        ha = [x for d in hs.values() for x in d["sizes"][st]]
        tails[st] = {"field_n": len(fa), "field_gt1pot": float(np.mean(np.array(fa) > 1.0)), "field_lt04pot": float(np.mean(np.array(fa) < 0.4)), "house_lt04pot": float(np.mean(np.array(ha) < 0.4)), "field_p10_p50_p90": [float(np.percentile(fa, q)) for q in (10, 50, 90)],
                     "house_n": len(ha), "house_gt1pot": float(np.mean(np.array(ha) > 1.0)), "house_p10_p50_p90": [float(np.percentile(ha, q)) for q in (10, 50, 90)]}
    out["size_tails"] = tails
    os.makedirs(os.path.join(S2, "results/gap"), exist_ok=True)
    json.dump(out, open(os.path.join(S2, "results/gap/gap_chain.json"), "w"), indent=1, default=float)
    print("done")

if __name__ == "__main__":
    main()
