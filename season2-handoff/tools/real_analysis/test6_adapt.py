"""Test 6: do bots adapt?  Bots with >= 600 hands.
(a) Time: first vs second half of each match (by the bot's own dealt hands), per statistic.
    Stratified permutation test: the half label is permuted within strata (match, number of players at the table, seat position),
    so a bot is not credited with 'adapting' just because the table got shorter-handed.  Implemented exactly by drawing the
    second-half success count of every stratum from its hypergeometric distribution (identical to permuting labels inside
    the stratum), 10,000 draws.  Statistic: sum over strata of (observed - expected) second-half successes.
    Control: the same test with the label = parity of the bot's hand number (cannot reflect adaptation).
(b) Opponent: does the bot's response depend on WHO it faces?  Fold facing a raise (preflop), fold facing a bet (postflop),
    re-raise facing a bet, 3-bet vs the opener, fold to a steal.  The opponent label (the last aggressor) is permuted within strata
    (match, street class, size-of-bet decile, players at table, bot's position); statistic = chi-square heterogeneity of the rate across opponents with >= 15 events.
Correction: Benjamini-Hochberg at 5% within each family; Bonferroni counted with the normal approximation of the same statistic.
Run: .venv/bin/python -I tools/real_analysis/test6_adapt.py"""
from __future__ import annotations

import csv
import math
import os
import sys
import zlib
from collections import defaultdict
from multiprocessing import Pool

import numpy as np
from scipy.stats import norm

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from tools.real_analysis import data as D, stats as S  # noqa: E402

MIN_HANDS = 600
TIME_STATS = ["vpip", "pfr", "rfi_open", "limp", "t3", "f3", "cb", "fcb", "steal_def_fold", "fold_pre_raise", "fold_post_bet",
              "raise_post_bet", "bet_post"]
OPP_STATS = ["fold_pre_raise", "fold_post_bet", "raise_post_bet", "t3", "steal_def_fold"]
NDRAW = 10000
NPERM_OPP = 3000
MIN_PER_HALF = 30
POSIDX = {"UTG": 0, "HJ": 1, "CO": 2, "BTN": 3, "SB": 4, "BB": 5, "?": 6}
G = {}


MI = {}


def init(ev_by, rank_by, mi):
    G["ev"] = ev_by
    G["rank"] = rank_by
    MI.update(mi)


def prep_rank(events):
    """rank[(bot, match, hand)] = (index of the hand among the bot's hands in the match, number of hands)."""
    hands = defaultdict(list)
    for e in events:
        if e[0] == "vpip":
            hands[(e[1], e[2])].append(e[3])
    rank = {}
    for (b, m), L in hands.items():
        L.sort()
        for i, hn in enumerate(L):
            rank[(b, m, hn)] = (i, len(L))
    return rank


def run_time(args):
    bot, stat, mode, seed = args
    rng = np.random.default_rng(seed)
    E = G["ev"].get((bot, stat))
    if not E:
        return None
    rk = G["rank"]
    match = np.array([MI[e[2]] for e in E])
    succ = np.array([e[4] for e in E], float)
    npl = np.array([e[5] for e in E])
    pos = np.array([POSIDX.get(e[7], 6) for e in E])
    rr = np.array([rk[(bot, e[2], e[3])] for e in E])
    if mode == "half":
        lab = (rr[:, 0] >= (rr[:, 1] + 1) // 2).astype(int)
    else:
        lab = (rr[:, 0] % 2).astype(int)
    n1, n2 = int((lab == 0).sum()), int((lab == 1).sum())
    if n1 < MIN_PER_HALF or n2 < MIN_PER_HALF:
        return None
    k_tot = succ.sum()
    if k_tot < 5 or k_tot > len(succ) - 5:
        return None
    key = match * 1000 + npl * 10 + pos
    _, inv = np.unique(key, return_inverse=True)
    S_ = inv.max() + 1
    ns = np.bincount(inv, minlength=S_).astype(float)
    Ks = np.bincount(inv, weights=succ, minlength=S_)
    ms = np.bincount(inv, weights=lab, minlength=S_)
    Xs = np.bincount(inv, weights=succ * lab, minlength=S_)
    inf = (Ks > 0) & (Ks < ns) & (ms > 0) & (ms < ns)
    if inf.sum() == 0:
        return None
    E_s = ms * Ks / ns
    T_obs = float((Xs - E_s)[inf].sum())
    var = float((ms * (ns - ms) * Ks * (ns - Ks) / (ns ** 2 * np.maximum(ns - 1, 1)))[inf].sum())
    if var <= 0:
        return None
    draws = rng.hypergeometric(Ks[inf].astype(int), (ns - Ks)[inf].astype(int), ms[inf].astype(int), size=(NDRAW, int(inf.sum())))
    T = (draws - E_s[inf][None, :]).sum(axis=1)
    p = (1 + (np.abs(T) >= abs(T_obs) - 1e-9).sum()) / (NDRAW + 1)
    z = T_obs / math.sqrt(var)
    pz = 2 * norm.sf(abs(z))
    r1 = float(succ[lab == 0].mean()); r2 = float(succ[lab == 1].mean())
    return dict(bot=bot, stat=stat, mode=mode, n1=n1, n2=n2, rate1=r1, rate2=r2, delta=r2 - r1, T=T_obs, z=z, p_perm=p, p_norm=pz)


def run_opp(args):
    bot, stat, seed = args
    rng = np.random.default_rng(seed)
    E = [e for e in G["ev"].get((bot, stat), []) if e[6] is not None]
    if len(E) < 60:
        return None
    opp = np.array([e[6] for e in E])
    uo, c = np.unique(opp, return_counts=True)
    keep_o = set(uo[c >= 15])
    mask = np.array([o in keep_o for o in opp])
    if len(keep_o) < 2 or mask.sum() < 60:
        return None
    E = [e for e, mk in zip(E, mask) if mk]
    opp = opp[mask]
    succ = np.array([e[4] for e in E], float)
    match = np.array([MI[e[2]] for e in E])
    street = np.array([min(e[8], 1) for e in E])
    tcp = np.array([e[9] if e[9] is not None else 0.0 for e in E])
    cuts = np.quantile(tcp, np.linspace(0.1, 0.9, 9)) if tcp.std() > 0 else np.zeros(9)
    tb = np.digitize(tcp, cuts)                      # size decile of the bet faced
    npl = np.array([e[5] for e in E])
    pos = np.array([POSIDX.get(e[7], 6) for e in E])
    key = (((match * 10 + street) * 10 + tb) * 10 + npl) * 10 + pos
    _, inv = np.unique(key, return_inverse=True)
    oi = np.unique(opp, return_inverse=True)[1]
    O = oi.max() + 1
    N = len(succ)
    ns = np.bincount(inv).astype(float)
    ps = np.bincount(inv, weights=succ) / ns

    def chi(labels):
        # expected successes per opponent = sum over its events of stratum rate; variance sum p(1-p)
        S_o = np.bincount(labels, weights=succ, minlength=O)
        Ex = np.bincount(labels, weights=ps[inv], minlength=O)
        V = np.bincount(labels, weights=(ps * (1 - ps))[inv], minlength=O)
        ok = V > 1e-9
        return float((((S_o - Ex) ** 2)[ok] / V[ok]).sum()), int(ok.sum())
    obs, df = chi(oi)
    if df < 2:
        return None
    # permute opponent labels within strata
    order = np.argsort(inv, kind="stable")
    bounds = np.concatenate([[0], np.cumsum(np.bincount(inv))])
    cnt = 0
    for _ in range(NPERM_OPP):
        lab = oi.copy()
        for s0 in range(len(bounds) - 1):
            a, b = bounds[s0], bounds[s0 + 1]
            if b - a > 1:
                idx = order[a:b]
                lab[idx] = oi[rng.permutation(idx)]
        if chi(lab)[0] >= obs - 1e-9:
            cnt += 1
    p = (1 + cnt) / (NPERM_OPP + 1)
    rates = {int(o): float(succ[oi == o].mean()) for o in range(O)}
    return dict(bot=bot, stat=stat, n=N, n_opponents=O, chi2=obs, df=df, p_perm=p, rate_min=min(rates.values()), rate_max=max(rates.values()))


def bh(p):
    p = np.asarray(p, float)
    m = len(p)
    o = np.argsort(p)
    q = np.empty(m)
    prev = 1.0
    for rank, i in enumerate(o[::-1]):
        prev = min(prev, p[i] * m / (m - rank))
        q[i] = prev
    return q


def main():
    d = D.load()
    events = S.load()["events"]
    names = d["names"]
    bot_hands = D.bot_hand_counts(d["hands"])
    bots = sorted(b for b, n in bot_hands.items() if n >= MIN_HANDS)
    bset = set(bots)
    ev_by = defaultdict(list)
    for e in events:
        if e[1] in bset:
            ev_by[(e[1], e[0])].append(e)
    rank_by = prep_rank([e for e in events if e[1] in bset and e[0] == "vpip"])
    print(f"bots with >= {MIN_HANDS} hands: {len(bots)}")
    jobs = [(b, s, m, zlib.crc32(f'{b}|{s}|{m}'.encode())) for b in bots for s in TIME_STATS for m in ("half", "parity")]
    with Pool(20, initializer=init, initargs=(dict(ev_by), rank_by, {m: i for i, m in enumerate(sorted({e[2] for e in events}))})) as pool:
        res = pool.map(run_time, jobs, chunksize=8)
        ojobs = [(b, s, zlib.crc32(f"{b}|{s}|opp".encode())) for b in bots for s in OPP_STATS]
        ores = pool.map(run_opp, ojobs, chunksize=4)
    out = []
    for fam, mode in (("time", "half"), ("control", "parity")):
        R = [r for r in res if r and r["mode"] == mode]
        q = bh([r["p_perm"] for r in R])
        bonf = 0.05 / len(R)
        sig = [(r, qq) for r, qq in zip(R, q) if qq < 0.05]
        sig_b = [r for r in R if r["p_norm"] < bonf]
        print(f"[{fam}] tests {len(R)} (bot x statistic); raw p<.05: {sum(1 for r in R if r['p_perm']<.05)} (chance alone: {0.05*len(R):.0f}); BH q<.05: {len(sig)} in {len({r['bot'] for r,_ in sig})} bots; Bonferroni (normal approx, p<{bonf:.1e}): {len(sig_b)} in {len({r['bot'] for r in sig_b})} bots")
        bots_tested = len({r['bot'] for r in R})
        print(f"   bots tested {bots_tested}; bots with >=1 BH-significant statistic {len({r['bot'] for r,_ in sig})} ({100*len({r['bot'] for r,_ in sig})/bots_tested:.0f}%)")
        by = defaultdict(list)
        for r, qq in sig:
            by[r["stat"]].append(r["delta"])
        tested_by = defaultdict(int)
        for r in R:
            tested_by[r["stat"]] += 1
        print("   by statistic (significant / tested; median |delta| of the significant, direction share second half higher):")
        for s_ in TIME_STATS:
            if tested_by[s_]:
                dl = by.get(s_, [])
                print(f"     {s_:16s} {len(dl):3d}/{tested_by[s_]:3d}" + (f"  median|delta| {np.median(np.abs(dl)):.3f}  up {sum(1 for x in dl if x>0)}/{len(dl)}" if dl else ""))
        for r, qq in zip(R, q):
            out.append(dict(family=fam, bot_id=r["bot"], name="|".join(str(x) for x in names.get(r["bot"], {}) if x), stat=r["stat"], n1=r["n1"], n2=r["n2"],
                            rate_first=round(r["rate1"], 4), rate_second=round(r["rate2"], 4), delta=round(r["delta"], 4), z=round(r["z"], 2),
                            p_perm=round(r["p_perm"], 5), p_norm=r["p_norm"], q_bh=round(float(qq), 5), significant=int(qq < 0.05)))
    R = [r for r in ores if r]
    q = bh([r["p_perm"] for r in R])
    sig = [(r, qq) for r, qq in zip(R, q) if qq < 0.05]
    print(f"[opponent identity] tests {len(R)}; raw p<.05: {sum(1 for r in R if r['p_perm']<.05)} (chance {0.05*len(R):.0f}); BH q<.05: {len(sig)} in {len({r['bot'] for r,_ in sig})} of {len({r['bot'] for r in R})} bots")
    tb = defaultdict(int); sb = defaultdict(int)
    for r in R:
        tb[r["stat"]] += 1
    for r, _ in sig:
        sb[r["stat"]] += 1
    for s_ in OPP_STATS:
        print(f"     {s_:16s} {sb[s_]:3d}/{tb[s_]:3d}")
    for r, qq in zip(R, q):
        out.append(dict(family="opponent", bot_id=r["bot"], name="|".join(str(x) for x in names.get(r["bot"], {}) if x), stat=r["stat"], n1=r["n"], n2=r["n_opponents"],
                        rate_first=round(r["rate_min"], 4), rate_second=round(r["rate_max"], 4), delta=round(r["rate_max"] - r["rate_min"], 4), z=round(r["chi2"], 2),
                        p_perm=round(r["p_perm"], 5), p_norm="", q_bh=round(float(qq), 5), significant=int(qq < 0.05)))
    with open(os.path.join(D.AN, "t6_adapt.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    # union: bots with any evidence
    tsig = {r["bot_id"] for r in out if r["family"] == "time" and r["significant"]}
    osig = {r["bot_id"] for r in out if r["family"] == "opponent" and r["significant"]}
    print(f"bots with time evidence {len(tsig)}, opponent evidence {len(osig)}, either {len(tsig | osig)}, both {len(tsig & osig)}")
    print("strongest opponent-identity results:")
    for r in sorted([r for r in out if r["family"] == "opponent" and r["significant"]], key=lambda r: r["q_bh"])[:10]:
        print("   ", r["name"][:16], r["stat"], "events", r["n1"], "opponents", r["n2"], "rate range", r["rate_first"], "-", r["rate_second"], "q", r["q_bh"])


if __name__ == "__main__":
    main()
