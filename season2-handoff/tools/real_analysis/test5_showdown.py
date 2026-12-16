"""Test 5: river bets that were called: true value share (from revealed cards) vs who-won-only estimate from the first 200 hands.
Run: .venv/bin/python -I tools/real_analysis/test5_showdown.py   -> t5_bots.csv
Event = first river bet (raise action with nothing to call) that was called by someone and ended at showdown with the
bettor's and at least one other player's cards revealed.
  value (truth) = 1 if the bettor's 7-card hand beats every other revealed hand, 0.5 on a tie, else 0.
  won (observable without cards) = 1 if the bettor received chips from the pot.
Per bot: estimate = mean(won) over events in its first 200 hands of each match (needs >= MIN_EST events);
truth_heldout = mean(value) over events after hand index 200 of each match (needs >= MIN_TRUTH events);
truth_all = mean(value) over all events (overlaps the estimate window, shown for reference)."""
from __future__ import annotations

import csv
import os
import sys
from collections import defaultdict

import numpy as np
import eval7
from scipy.stats import spearmanr

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from tools.real_analysis import data as D  # noqa: E402

MIN_EST = 5
MIN_TRUTH = 15
RNG = np.random.default_rng(7)


def rank(cards, board):
    return eval7.evaluate([eval7.Card(c) for c in cards + board])


def main():
    d = D.load()
    names = d["names"]
    ev = []   # (bot, match, hand_idx_for_bot, value, won)
    idx = defaultdict(int)
    n_river_bets = n_called = n_sd = 0
    for h in d["hands"]:
        m = h["match"]
        hidx = {}
        for b, _, _ in h["seats"]:
            hidx[b] = idx[(m, b)]
            idx[(m, b)] += 1
        r = [a for a in h["acts"] if a["street"] == 3]
        bet = next((a for a in r if a["action"] == "raise" and a["cur"] == 0), None)
        if bet is None:
            continue
        n_river_bets += 1
        after = [a for a in r if a["idx"] > bet["idx"] and a["bot"] != bet["bot"]]
        if not any(a["action"] in ("call", "all_in") and a["put"] > 0 for a in after):
            continue
        n_called += 1
        rev = h["revealed"]
        if bet["bot"] not in rev or len(rev) < 2 or len(h["board"]) != 5:
            continue
        n_sd += 1
        rk = {b: rank(c, h["board"]) for b, c in rev.items()}
        mine = rk[bet["bot"]]
        others = max(v for b, v in rk.items() if b != bet["bot"])
        value = 1.0 if mine > others else (0.5 if mine == others else 0.0)
        won = float(any(b == bet["bot"] and amt > 0 for b, amt in h["winners"]))
        ev.append((bet["bot"], m, hidx[bet["bot"]], value, won))
    print(f"hands with a river bet {n_river_bets}; called {n_called}; with both hands revealed {n_sd} ({len(ev)} events)")
    allv = np.array([e[3] for e in ev]); allw = np.array([e[4] for e in ev])
    print(f"pooled: true value share {allv.mean():.3f}; bettor won share {allw.mean():.3f}; agreement of won with value>0: {np.mean((allv > 0) == (allw > 0)):.3f}")
    byb = defaultdict(list)
    for e in ev:
        byb[e[0]].append(e)
    bot_hands = D.bot_hand_counts(d["hands"])
    rows = []
    for b, L in byb.items():
        est = [e[4] for e in L if e[2] < 200]
        held = [e[3] for e in L if e[2] >= 200]
        rows.append(dict(bot_id=b, name="|".join(str(x) for x in names.get(b, {}) if x), hands=bot_hands[b], events=len(L),
                         n_est=len(est), est_won_first200=round(float(np.mean(est)), 3) if est else "",
                         n_truth_heldout=len(held), truth_heldout=round(float(np.mean(held)), 3) if held else "",
                         truth_all=round(float(np.mean([e[3] for e in L])), 3)))
    with open(os.path.join(D.AN, "t5_bots.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    def corr(pairs, label):
        x = np.array([p[0] for p in pairs]); y = np.array([p[1] for p in pairs])
        rho = spearmanr(x, y)[0]
        bs = []
        for _ in range(2000):
            i = RNG.integers(0, len(x), len(x))
            if np.ptp(x[i]) == 0 or np.ptp(y[i]) == 0:
                continue
            bs.append(spearmanr(x[i], y[i])[0])
        lo, hi = np.quantile(bs, [.025, .975])
        print(f"{label}: bots {len(x)}, Spearman rho {rho:.3f} (95% bootstrap {lo:.2f} to {hi:.2f})")
        return rho
    A = [(r["est_won_first200"], r["truth_heldout"]) for r in rows if r["n_est"] >= MIN_EST and r["n_truth_heldout"] >= MIN_TRUTH]
    corr(A, f"estimate (first 200 hands, >={MIN_EST} events) vs held-out truth (>={MIN_TRUTH} events)")
    for me, mt in ((3, 10), (8, 25)):
        A2 = [(r["est_won_first200"], r["truth_heldout"]) for r in rows if r["n_est"] >= me and r["n_truth_heldout"] >= mt]
        if len(A2) >= 8:
            corr(A2, f"  sensitivity (>={me}, >={mt})")
    B = [(r["est_won_first200"], r["truth_all"]) for r in rows if r["n_est"] >= MIN_EST]
    corr(B, "estimate vs truth over all events (overlapping, reference only)")
    # number of events available in first 200 hands
    ne = [r["n_est"] for r in rows]
    print("events per bot in first 200 hands: median", np.median(ne), "bots with >=5:", sum(1 for x in ne if x >= 5), "of", len(ne))
    # spread of truth across bots (is there anything to rank?)
    tr = [r["truth_heldout"] for r in rows if r["n_truth_heldout"] >= MIN_TRUTH]
    print("held-out true value share across bots: n", len(tr), "sd", round(float(np.std(tr)), 3), "expected sd from sampling alone", round(float(np.sqrt(np.mean(tr) * (1 - np.mean(tr)) / np.mean([r['n_truth_heldout'] for r in rows if r['n_truth_heldout'] >= MIN_TRUTH]))), 3))
    # arithmetic: reliability of an n-event estimate
    sub = [r for r in rows if r["n_truth_heldout"] >= MIN_TRUTH]
    pbar = float(np.mean([r["truth_heldout"] for r in sub]))
    nbar = float(np.mean([r["n_truth_heldout"] for r in sub]))
    var_obs = float(np.var([r["truth_heldout"] for r in sub], ddof=1))
    var_true = max(var_obs - pbar * (1 - pbar) / nbar, 0.0)
    print(f"method of moments (bots with >={MIN_TRUTH} held-out events, n={len(sub)}): var observed {var_obs:.4f}, sampling {pbar*(1-pbar)/nbar:.4f}, true sd {var_true**0.5:.3f}")
    for n in (2, 5, 10, 22, 40, 80):
        se2 = 0.25 / n
        rel = var_true / (var_true + se2) if var_true else 0
        print(f"   n={n:3d} events: reliability {rel:.2f}; best-case correlation with truth about {rel**0.5:.2f}")
    tot_hands = np.mean([min(r["hands"], 200) for r in rows])
    print("mean events per bot-match in first 200 hands:", round(float(np.mean([r["n_est"] for r in rows])), 2))


if __name__ == "__main__":
    main()
