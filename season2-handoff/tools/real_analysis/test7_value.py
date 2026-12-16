"""Test 7: value of knowing an opponent's fold rate (fold to steal, fold to re-raise, fold to flop c-bet).
Run: .venv/bin/python -I tools/real_analysis/test7_value.py   -> t7_rates.csv, t7_value.csv
Spread of the true rate: beta-binomial maximum likelihood over bots with >= 10 opportunities (and a method-of-moments check with >= 30).
Value model (explicit, deliberately simple): hero holds a pure bluff (zero equity if called) and decides bluff / give up.
  EV(q) = q * P - (1 - q) * B   (P = dead money won when the opponent folds, B = chips risked)
  Field-average strategy: bluff iff EV(mean rate) > 0.   Informed: bluff iff EV(opponent's own rate) > 0.
  Gain per opportunity = E_over_opponents[ max(0, EV(q_i)) ] - max(0, EV(q_mean)) ; with n observed opportunities the informed hero uses the
  beta posterior mean and is paid the TRUE EV.
"""
from __future__ import annotations

import csv
import os
import sys
from collections import defaultdict

import numpy as np
from scipy.optimize import minimize
from scipy.special import betaln, gammaln

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from tools.real_analysis import data as D, stats as S  # noqa: E402

MIN_HANDS = 300
RNG = np.random.default_rng(11)
RATES = {"steal_def_fold": "fold to a steal", "f3": "fold to a re-raise (opener vs 3-bet)", "fcb": "fold to a flop c-bet"}


def bb_fit(k, n):
    def nll(p):
        a, b = np.exp(p)
        return -float((gammaln(n + 1) - gammaln(k + 1) - gammaln(n - k + 1) + betaln(k + a, n - k + b) - betaln(a, b)).sum())
    best = None
    for a0, b0 in ((1, 1), (0.5, 0.5), (3, 1), (1, 3)):
        r = minimize(nll, np.log([a0, b0]), method="Nelder-Mead", options=dict(xatol=1e-6, fatol=1e-9, maxiter=4000))
        if best is None or r.fun < best.fun:
            best = r
    a, b = np.exp(best.x)
    return float(a), float(b), float(best.fun)


def main():
    d = D.load()
    ev = S.load()["events"]
    bot_hands = D.bot_hand_counts(d["hands"])
    names = d["names"]
    hands_total = sum(bot_hands.values())
    bots = {b for b, n in bot_hands.items() if n >= MIN_HANDS}
    cnt = {s: defaultdict(lambda: [0, 0]) for s in list(RATES) + ["t3", "cb", "rfi_open"]}
    steal_pos = defaultdict(int)
    for e in ev:
        s, b = e[0], e[1]
        if s in cnt and b in bots:
            cnt[s][b][0] += e[4]
            cnt[s][b][1] += 1
        if s == "rfi_open" and e[7] in ("CO", "BTN", "SB"):
            steal_pos[e[7]] += 1
    # all-bot opportunity counts per 100 hands (hero perspective: the opportunities hero has per 100 of its own hands)
    allc = defaultdict(int)
    for e in ev:
        allc[e[0]] += 1
    opps100 = {"steal": 100 * sum(steal_pos.values()) / hands_total, "t3": 100 * allc["t3"] / hands_total, "cb": 100 * allc["cb"] / hands_total}
    print(f"hands (bot-hands) {hands_total}; hero opportunities per 100 hands: steal attempts {opps100['steal']:.2f} (CO {100*steal_pos['CO']/hands_total:.2f}, BTN {100*steal_pos['BTN']/hands_total:.2f}, SB {100*steal_pos['SB']/hands_total:.2f}); "
          f"facing one open raise (3-bet chance) {opps100['t3']:.2f}; c-bet chances {opps100['cb']:.2f}")
    # typical sizes from data
    opens, pots_cb = [], []
    for h in d["hands"]:
        for a in h["acts"]:
            if a["street"] == 0 and a["action"] == "raise" and a["cur"] == 100 and a["n_aggr"] == 0:
                opens.append(a["raise_to"])
            if a["street"] == 1 and a["action"] == "raise" and a["cur"] == 0:
                pots_cb.append(a["pot"])
    open_med = float(np.median(opens)); pot_flop = float(np.median(pots_cb))
    print(f"median open raise-to {open_med:.0f}; median flop pot at a first flop bet {pot_flop:.0f}")
    rows, fits = [], {}
    for s, label in RATES.items():
        k = np.array([v[0] for v in cnt[s].values()], float); n = np.array([v[1] for v in cnt[s].values()], float)
        ids = [b for b in cnt[s]]
        keep = n >= 10
        a, bq, nll = bb_fit(k[keep], n[keep])
        mu = a / (a + bq)
        sd_true = float(np.sqrt(a * bq / ((a + bq) ** 2 * (a + bq + 1))))
        keep30 = n >= 30
        p = k[keep30] / n[keep30]
        var_obs = float(np.var(p, ddof=1)); samp = float(np.mean(p * (1 - p) / n[keep30]))
        sd_mom = float(np.sqrt(max(var_obs - samp, 0)))
        opp_per100_defender = 100 * float(n.sum()) / sum(bot_hands[b] for b in ids) if ids else 0
        hands_for_10 = 10 / (opp_per100_defender / 100) if opp_per100_defender else float("inf")
        print(f"{label}: hands of one opponent needed to see 10 of its decisions: {hands_for_10:.0f}")
        print(f"{label}: bots with >=10 opps {int(keep.sum())}; mean opps {n[keep].mean():.1f}; pooled rate {k.sum()/n.sum():.3f}; beta-binomial mean {mu:.3f}, true sd {sd_true:.3f} (alpha {a:.2f}, beta {bq:.2f}); "
              f"MoM (>=30 opps, {int(keep30.sum())} bots): observed sd {np.sqrt(var_obs):.3f}, sampling var {samp:.4f}, true sd {sd_mom:.3f}; defender opportunities per 100 of its hands {opp_per100_defender:.1f}")
        fits[s] = (a, bq, mu)
        for b, kk, nn in zip(ids, k, n):
            rows.append(dict(stat=s, bot_id=b, name="|".join(str(x) for x in names.get(b, {}) if x), succ=int(kk), opps=int(nn), rate=round(kk / nn, 4) if nn else ""))
    with open(os.path.join(D.AN, "t7_rates.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    # ---- value
    N = 400000
    def gain(sample_q, ev_fn, mean_q, n_obs=None, post=None):
        """sample_q: array of true q (shape (N,) or (N, k)); returns (informed value, field value)."""
        true_ev = ev_fn(sample_q)
        field = max(0.0, float(ev_fn(mean_q)))
        if n_obs is None:
            inf = np.maximum(0.0, true_ev).mean()
        else:
            # observe n_obs trials of each defender, posterior mean with the field beta prior
            a, b = post
            qs = sample_q if sample_q.ndim == 2 else sample_q[:, None]
            k = RNG.binomial(n_obs, qs)
            qhat = (a + k) / (a + b + n_obs)
            ev_hat = ev_fn(qhat if sample_q.ndim == 2 else qhat[:, 0])
            inf = float(np.where(ev_hat > 0, true_ev, 0.0).mean())
        return inf, field
    open_sz = open_med
    three_bet = 3 * open_sz
    pot_after_open = 150 + open_sz
    ev_3bet = lambda q: q * pot_after_open - (1 - q) * three_bet
    bet = 0.5 * pot_flop
    ev_cb = lambda q: q * pot_flop - (1 - q) * bet
    out = []
    tot_pos = sum(steal_pos.values())
    scen = []
    a, bq, mu = fits["steal_def_fold"]
    steal_val = []
    for pos, ndef in (("CO", 3), ("BTN", 2), ("SB", 1)):
        w = steal_pos[pos] / tot_pos
        q = RNG.beta(a, bq, size=(N, ndef))
        mean_q = np.full(ndef, mu)
        def evf2(qq, ndef=ndef):
            qq = np.asarray(qq)
            pa = qq.prod(axis=-1)
            return pa * 150.0 - (1 - pa) * open_sz
        res = {}
        for nobs in (None, 20, 10, 5):
            inf, field = gain(q, evf2, mean_q, n_obs=nobs, post=(a, bq))
            res[nobs] = (inf - field, inf, field)
        steal_val.append((pos, w, res))
    def wavg(i_obs):
        return sum(w * r[i_obs][0] for _, w, r in steal_val)
    table = []
    for nobs in (None, 20, 10, 5):
        table.append(("steal", nobs, wavg(nobs), opps100["steal"]))
    a, bq, mu = fits["f3"]
    q = RNG.beta(a, bq, size=N)
    for nobs in (None, 20, 10, 5):
        inf, field = gain(q, ev_3bet, mu, n_obs=nobs, post=(a, bq))
        table.append(("re-raise (3-bet)", nobs, inf - field, opps100["t3"]))
    a, bq, mu = fits["fcb"]
    q = RNG.beta(a, bq, size=N)
    for nobs in (None, 20, 10, 5):
        inf, field = gain(q, ev_cb, mu, n_obs=nobs, post=(a, bq))
        table.append(("flop c-bet", nobs, inf - field, opps100["cb"]))
    # break-evens
    print(f"break-even fold rates: steal (one defender) {open_sz/(150+open_sz):.2f}; 3-bet {three_bet/(pot_after_open+three_bet):.2f}; c-bet half pot {bet/(pot_flop+bet):.2f}")
    print(f"field means: steal {fits['steal_def_fold'][2]:.3f}, f3 {fits['f3'][2]:.3f}, fcb {fits['fcb'][2]:.3f}")
    print("stat, opponent observations n (None = exact), gain per opportunity (chips, pure bluff), hero opportunities per 100 hands, chips per 100 hands if every opportunity held a bluff candidate, if a quarter did")
    for s, nobs, g, o in table:
        print(f"  {s:18s} n={str(nobs):4s} gain/opp {g:7.2f}  x {o:5.2f} opps/100 = {g*o:7.1f} chips/100 hands (upper) ; x0.25 = {g*o*0.25:6.1f}  ({g*o*0.25/100:.2f} bb/100)")
        out.append(dict(stat=s, n_observed=("exact" if nobs is None else nobs), gain_per_opportunity=round(g, 3), opps_per_100=round(o, 2),
                        chips_per_100_upper=round(g * o, 2), chips_per_100_quarter_bluffs=round(g * o * 0.25, 2)))
    with open(os.path.join(D.AN, "t7_value.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    for pos, w, r in steal_val:
        print(f"  steal from {pos}: share {w:.2f}; exact-knowledge gain {r[None][0]:.1f}; field EV {r[None][2]:.1f}; informed EV {r[None][1]:.1f}")


if __name__ == "__main__":
    main()
