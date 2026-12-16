# Seven ideas about reading opponent programs, tested on real season 1 matches

Data: our 44 matches plus the complete public ones, de-duplicated by match id: 105 matches, 52,381 clean hands (loader `tools/real_logs.py` unchanged, same exclusions as `real_stats.py`), 282 bot ids; 160 have 300+ hands (brief: about 175), 96 have 600+. Code: `tools/real_analysis/`. Tables: `data/real_s1/analysis/` (`signatures.csv`: one row per 300+ hand bot, tests 2 to 4 merged in).

## 1. Sizing signatures. Verdict: FAIL as an identifier, a coarse prior at best

Method: modal opening size (by seat), re-raise multiple and postflop bet fraction of pot per bot. Recognition: leave one match out; gallery from all other matches; query = the bot's first N hands in the held-out match.

- 137 of 160 bots have a signature (3+ of 9 fields). Strict key (all 9 modes): 136 distinct, 135 unique, but that is over-specific. Coarse key (open, re-raise, bet modes, 2+ defined): 140 bots, 122 distinct, 111 (79%) share it with no one, largest shared group 5. All three defined: 101 distinct, 77% unique. Compatibility check (agrees on every shared field, 3+ fields): 86% have no compatible twin.
- Recognition (top-1, held-out queries; SE about 0.025):

|N hands|10|20|40|80|
|---|---|---|---|---|
|queries|389|374|354|306|
|bots with any size event|76%|89%|93%|94%|
|modal-signature nearest match|12%|19%|**29%**|39%|
|distribution (naive Bayes) match|33%|46%|**57%**|67%|
|same, bots as the unit|27%|38%|50%|62%|

Kill test (under half by 40 hands): modal signatures fail (29%); the distribution matcher is on the line (57% per query, 50% per bot).

## 2. Exact arithmetic. Verdict: FAIL in general; preflop opens only

Method: each raise-to total is compared with rules: fixed BB multiple, multiple of current bet, min-raise-to or last raise, pot fractions (4 roundings, quantised to 5 to 100 chips, two pot bases), stack fraction, min-raise, all-in. Predictions are clamped to the engine's minimum raise and all-in (`docs/season2/repo-audit.md` line 11). 138 bots have 30+ raises.

- One rule explains 90%+ of all raises for 3 bots (2.2%): floor(0.5 pot), floor(0.65 pot), floor(0.7 pot). 75%+: 15 bots; 50%+: 70. Two rules: 14 bots; three: 30. Trivial all-in or min-raise bots: 0.
- One rule per situation class, 90%+: preflop open 37 of 110 (34%; 27 fixed BB multiples: 2.5 BB 9, 3 BB 7, 2.01 BB 4); preflop re-raise 4 of 19; postflop bet 8 of 110 (7%, all pot-fraction); postflop raise 2 of 14. All classes together: 13 bots (9%). 27 distinct rule-parameter pairs over 51 bot-class cases.
- Most bots size by hand or at random. Caveat: preflop pot is mostly 150, so pot rules and fixed sizes look alike there. No bar was given; I used "most bots".

## 3. Clones and templates. Verdict: INCONCLUSIVE for statistical groups; exact copies found

Method: per pair, chi-square over up to 13 rates (VPIP, PFR, open, limp, 3-bet, fold to 3-bet, c-bet, fold to c-bet, steal defence, folds and raises facing bets, postflop bet) plus size-distribution distance; guards: 30+ opportunities, SE of difference under 0.07, 7+ stats.

- Calibration kills the textbook test: the same bot in two disjoint sets of matches has median chi-square per stat 3.4 (1.0 if stable); only 16% of 56 self-splits pass. Two ids sharing a name: 0 of 6 pass. Naive chi-square: 125 of 12,373 pairs pass.
- Calibrated so a same-program split passes 75% (90%) of the time: 281 (540) pairs pass; 45 (67) groups of 2+; largest 14 (18) bots; non-inert (VPIP 5%+) largest 3 (5). Tight twins (same exact modal sizes on 2+ fields, frequencies within tolerance): 2 pairs (SigmaRunner and PotBot; TheCrystalli and Undervalued).
- Reference lookalikes among 160 bots (read `bots/*/bot.py`; `mathematician` and `ref_bot_2` are behaviourally identical, both never raise and call iff pot/owed >= 3): exact 4 (2.5%): shark-v1 (raise sizes and call rule match 100%), rookie-v1 (the template: 12 of 12 raises 3x pot), mathematician-v1 and pot_odds_pro-v1 (100% of 820 and 647 decisions). Edited copies 4 (2.5%): MXY1, Obot (shark sizes), Son of Paul, Joker (template or threshold caller, no raises). No aggressor-like bot (none never folds). In all 8 of 160 (5%).

## 4. Fold against size. Verdict: INCONCLUSIVE (borderline, depends on the definition)

Method: per bot and street class, fold or not against owed/pot and owed/stack. Adequate: 40+ decisions, 5+ folds, 5+ non-folds. Step: best split, higher fold rate on the right, 2,000-shuffle permutation test, BH q < 0.01. "Step-like" adds a jump of 0.4+ (fixed before the run); "sharp" needs left rate <= 0.10 and right >= 0.90.

- 142 adequate bots (pot axis). Step-like: 35 (25%), 39 (27%) on either axis. Step also beating a smooth logistic fit by 3+ log-likelihood: 21 (15%), 26 (18%) on either axis. Sharp: 3 (2%), 4 (3%); two of the four are reference pot-odds programs. One-fifth bar: 25% passes, 15 to 18% and 3% fail. By class (pot axis): preflop 24 of 141 step-like, postflop 14 of 107.
- Where: step-like thresholds on owed/pot: median 0.38 (10 to 90%: 0.30 to 0.59); sharp ones 0.31 to 0.345 (the 3:1 pot-odds rule; 0.333 = a half-pot bet). On the stack axis the median is 2.2% of stack (10 to 90%: 0.7% to 36%).
- Observations needed (step-like pot curves, first n chronological decisions): detected at n = 20, 40, 80, 160, 320: 34%, 58%, 72% (23/32), 86% (18/21), 100% (9/9). Threshold stays within max(0.03, 10%) of its final value after a median 105 decisions (IQR 12 to 207, 26 curves). Sharp curves: 10 decisions for 7 of 8; one needed 202. Caveat: curves were selected as step-like on the full data.

## 5. Showdown outcomes without cards. Verdict: INCONCLUSIVE, leaning FAIL

Method: event = first river bet, called, both hands revealed (eval7). Truth: bettor's hand beats all others (tie 0.5), from hands after the first 200 of each match. Estimate: bettor won, over the first 200 hands.

- 1,373 events, 171 bots. Pooled value share 0.650, bettor won 0.692; won agrees with value>0 in 98.1% of events: clean per event but rare. Median 2 events per bot in the first 200 hands (mean 4.2); 34 bots have 5+.
- Spearman rho = 0.65 (95% bootstrap -0.03 to 0.98), 9 bots (5+ estimate events, 15+ held-out events); 12 bots (3+, 10+): 0.59 (0.00 to 0.91). Overlapping version, 34 bots: 0.83 (0.63 to 0.93), circular, a ceiling only. Nominally below 0.7, but 9 bots cannot settle it.
- Arithmetic: true between-bot sd of value share about 0.115 (10 bots, noisy). Reliability of an n-event mean = 0.0132 / (0.0132 + 0.25/n): n = 5 gives 0.21 (best-case rho about 0.46); n = 22 is needed for rho 0.73.

## 6. Do bots adapt? Verdict: mostly no

Method (96 bots, 600+ hands): stratified permutation tests (10,000 draws); strata fix players at the table and seat, so a shrinking table is not read as adaptation. Time: first vs second half of each match, 13 rates. Opponent: does the response depend on who made the bet (5 rates); strata add the bet-size decile. BH 5% within each family.

- Time: 736 tests (92 bots), 36 raw p < 0.05 (37 expected by chance); BH: 3 tests in 1 bot (VADETbot: VPIP 7.3% to 0.0%, PFR and open to 0; probably its own stack, not opponents). A parity-split control gave 19 raw, 0 BH.
- Opponent identity: 320 tests (88 bots), 32 raw (16 expected); BH: 10 tests in 9 bots (10%): steal-defence fold 7 (AniBot, DiodeIon, MaximumVibes, WLOG, XYZ-V4, +ev, IveyBot), fold to preflop raise 3 (+ev, GrandSlam, BottomDestroyer). Postflop fold, re-raise, 3-bet: none.
- Controls: four fixed programs (shark-v1, mathematician-v1, pot_odds_pro-v1, rookie-v1) are not flagged. A first run with coarse size terciles flagged mathematician-v1 (q 0.038): size confounding is real. IveyBot is flagged although its opponent model is believed dead in the real sandbox (`season2-handoff/CLAUDE.md`), so opener-seat confounding likely remains: treat 9 as an upper bound.

## 7. Value of information. Verdict: PASS for fold to a steal; weak for re-raise and c-bet

Spread: beta-binomial maximum likelihood, bots with 10+ opportunities (method-of-moments check, 30+).

|rate|bots|field mean|true sd|decisions per 100 hands|hands to see 10|
|---|---|---|---|---|---|
|fold to steal|160|0.738|0.235 (MoM 0.229)|18.4|54|
|fold to re-raise|62|0.756|0.193 (MoM 0.256, 16 bots)|1.7|602|
|fold to flop c-bet|75|0.545|0.262 (MoM 0.230)|2.4|412|

Model: hero holds a pure bluff (zero equity if called) and bluffs iff EV > 0; EV(q) = q P - (1-q) B. Steal: B = 250 (median open), P = 150, 1 to 3 defenders by seat. 3-bet: B = 750, P = 400 (break-even 0.65). C-bet: B = 250 into 500 (break-even 0.33). Gain per opportunity = E[max(0, EV(q_i))] - max(0, EV(field mean)). Hero opportunities per 100 hands (this field is short-handed): steal 45.8, facing one open 27.2, c-bet 4.2.

|rate|gain/opp exact|n = 10 seen|x opps/100 x 0.25 bluff share, exact (n = 10)|
|---|---|---|---|
|steal|22.7|18.6|260 (213) chips = 2.6 (2.1) bb/100|
|re-raise|50.0|37.6|340 (256) = 3.4 (2.6) bb/100|
|c-bet|26.3|19.3|27.5 (20) = 0.28 (0.20) bb/100|

Example: steal, 22.7 x 45.83 x 0.25 = 260. The 0.25 share of spots holding a bluff candidate is my assumption, not measured; at 1.0 all figures quadruple. The model ignores opponent reaction and equity: a rough ceiling. Only steal defence can be learned inside a 400-hand match; the other two need 400 to 600 hands of one opponent, so only a class prior helps.

## Commands (from `season2-handoff`, about 3 minutes)

```
.venv/bin/python -I tools/real_analysis/data.py              # builds _cache.pkl
.venv/bin/python -I tools/real_analysis/stats.py             # builds _events.pkl
for t in test1_signatures test2_rules test3_clones test4_steps test5_showdown test6_adapt test7_value; do
  .venv/bin/python -I tools/real_analysis/$t.py > data/real_s1/analysis/out_$t.txt; done
.venv/bin/python -I tools/real_analysis/assemble.py          # merges tests 2 to 4 into signatures.csv
```
Seeds are fixed. Printed output: `data/real_s1/analysis/out_*.txt`; tables: `t1_` to `t7_*.csv` in the same folder.
