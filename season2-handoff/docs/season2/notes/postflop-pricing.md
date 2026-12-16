# Postflop rules priced by exact counterfactual (Rule A defend by bettor frequency, Rule B charge the callers)

Pricing only; no bot code or frozen bundle changed. Full tables: `results/experiments/postflop_pricing/analysis.txt`.

## Method
Hero = frozen `ev3g`. Tables: 4 develop ghost, 5 develop house (one-type x4, mixed), reference bots; 6 seeds (301-306) x 6 rotations x 400 hands = 360 baseline matches, 117,067 hero hands (ghost lineups exist for seeds 1-120 only, so seed s uses the lineup of seed ((s-301) mod 120)+1 with new decks). The plan was 16 seeds; the machine capped it at 6.
Counterfactual (`pp_worker.py`, own copy of the `sandbox/match.py` hand loop, engine and bots unmodified): at each decision a rule changes, the hero is still sent the request, but its reply is replaced; base play follows; the hero's chips for that hand are compared with the baseline's. Every hand starts from the baseline state (all stacks reset). One changed decision per pass: pass k deviates at the k-th changed decision of a hand; pass 3 (0.3% to 2%) is dropped. The match log is kept as played (resetting it to the baseline's was tried: 9% of later hands diverged, 7% prefix mismatch). Fidelity: 94.7% (A2) to 99.6% (Bc) of untouched hands identical to baseline; rows whose prefix differed or whose deviation was not reached are dropped (A1 180 of 2,203, A2 343 of 3,282, B 18 of 616, Bc 9 of 956).
Errors: 0 matches had an error or time-out in 8 passes plus the baseline (none re-run).
BB/100 = sum of chip differences / hero hands dealt. Interval: 95% bootstrap over (table, seed) clusters (not seeds alone; 6 seeds are too few), 4,000 resamples. Pooled = ghost 4 + house 5 + ref 1 tables by hands.
Rule A inputs: the bettor's bet frequency in its spot (cbet/probe x flop/late) from completed hands (`s9/obs.py` counts), shrunk with weight 2 (`C_PRIOR`) to the population rate of the other seed half. A1: equity vs the best share of hands equal to f (ghost strength). A2: table of true equity (vs the bettor's actual hand) by street, f band, size band, hero strength decile; fit on one seed parity, priced on the other, both ways; pooling chain, k=5. Rule applies to the first bet faced, hero not yet aggressive on the street; only fold/call replies change. Rule B: candidates {base, pot, 1.5 pot, all-in}; call rate per opponent from `fb_` counts shrunk (weight 2) to the real-field curve fold = .33+.32 x bet/pot; hero equity vs the top-q range; subsets for multiway. Excluded per the coordinator: hero flop bets as preflop raiser and bets after a checked-through street. Rule B was priced on house tables only (machine cap).

## Results (BB/100 [95%]; changed decisions per 100 hands; mean chips per changed decision)
| rule | pooled | ghost | house | ref |
|---|---|---|---|---|
| A1 top-share range | +1.64 [-0.41, 3.54] (1.72; 95) | +1.61 [-1.14, 4.44] | +2.27 [-0.90, 5.25] (1.54; 147) | -2.14 [-3.87, -0.67] |
| A2 calibration table | **+2.11 [0.06, 4.04]** (2.51; 84) | +1.87 [-1.38, 4.95] | +2.72 [-0.10, 5.55] (2.26; 120) | -0.30 [-1.19, 0.83] |
| B measured | not run | not run | +15.71 [10.89, 20.91] (1.04; 1,503) | not run |
| Bc crude | not run | not run | +2.76 [0.90, 4.29] (1.65; 167) | not run |

By street / players in pot (pooled A2; house B):
| | flop | turn | river | 2 players | 3 | 4+ |
|---|---|---|---|---|---|---|
| A1 pooled | +0.94 | +0.58 | +0.12 | +1.80 | -0.21 | +0.06 |
| A2 pooled | -0.58 | +0.79 | +1.90 [1.16, 2.69] | +3.26 [1.47, 5.03] | -1.09 [-1.57, -0.62] | -0.06 |
| B house | +3.82 | +8.73 | +3.16 | +14.74 | +1.29 | -0.32 |
| Bc house | -0.39 | +0.46 | +2.70 | +2.91 | -0.14 | -0.01 |

A by bet size (pooled; house in brackets), A1 / A2: under half pot -0.16 / -0.49 [-0.92]; half to three-quarters +1.56 / +1.19 [+2.54]; over three-quarters +0.24 / +1.42 [+1.10]. A2 by base action: call to fold +1.55 [house +4.06], fold to call +0.56 [house -1.34].
B house by chosen size: all-in 14.31 [9.45, 19.46] (315 of 616 changes), pot 1.20 [0.55, 1.92], 1.5 pot 0.19 [-0.19, 0.73].

## Verdicts against the fixed bars
- **A1: closed at +1.64** (pooled below 2, interval includes 0; ref -2.14).
- **A2: meets the bar, barely** (+2.11, lower end 0.06; house +2.72 is above -1). Not robust: it is a heads-up, river and over-half-pot effect (HU +3.26, river +1.90, three-way -1.09, flop -0.58); the ref table is flat.
- **B measured: bar met on house tables only (+15.7), pooled not run, so the bar is not evaluated.** 14.3 of the 15.7 comes from choosing all-in against house callers, who do not fold more to bigger bets; the real field does (+0.32 fold per pot), so this number does not transfer. The pot-size and 1.5-pot choices alone are worth +1.4. Crude Bc (pot, pot, 1.5 pot) +2.76 [0.90, 4.29] on house, nearly all river (+2.70).

## Caveats
Six seeds. Opponent pools carry the known ghost-caller bias. Replays are exact for the deviated hand and first-order for the sum of rows (rules applied one decision per hand). Later hands of a replayed match see the changed history (about 4% prefix drop). Rows with pass 3 dropped: A1 4, A2 4, B 10, Bc 26. A1/A2 equities use 100 sampled flop run-outs.

## Commands (from `season2-handoff/`, `nice -n 19 .venv/bin/python`, 1 process)
`pp_run.py base 301 316` (stopped at seed 306), `pp_extract.py 2`, `pp_rules.py`, `chain.sh` (`pp_run.py cf RULE PASS`, `PP_LOG=keep`), `pp_analyze.py`. Scripts and data: `results/experiments/postflop_pricing/`.
