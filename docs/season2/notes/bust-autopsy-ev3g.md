# Bust autopsy of ev3g (develop ghost + house tables)

Hero `ev3g_debug` (frozen, unchanged) run through a seed shim identical to `bench/seedshim.py` plus a `_log_decision` hook (`results/experiments/bust/lib.py:hooked_shim_source`). 324 matches: 4 ghost + 5 house develop tables x deck seeds 201-206 x 6 rotations, 400 hands, subprocess mode. Ghost lineups exist only for lineup-seeds 1-120, so ghost deck seed s uses lineup s-200 (fresh decks, reused lineups). `reference_bots` not run; no third-party bots. Cards and decks come from the engine object itself (`worker.py` wraps `_play_hand`). Hero busts in **69 of 324 (21.3%)**, not 36%: this mix is softer than the tough table. Runs: first 251 matches under the old load gate, the rest and everything after at 2 in parallel, `nice -n 19`, no gate. Matches with any seat error or timeout: **0 excluded** (every output checked, `driver.py`). Controls: 24 unforced re-runs, 24 identical final stacks (re-runs are deterministic).

Definitions. Fatal hand: hero loses >= half its hand-start stack, or busts (194 hands, 60 per 100 matches, 69 busts). Crossing decision: the hero's first action in that hand after which its chips in the hand exceed 25% of its hand-start stack (189 of 194; 5 have none). True equity: vs the actual live hands, exact if <= 2 board cards to come, else 2,500 boards. Needed equity: c/(pot+c) for calls; for bets/raises the same price if called once. Bot equity: the `eq` local at the last `_log_decision`, present for 159 of 189.

## 1. Classes (full tables: `classes.md`)
| class | fatal /100 matches | busts /100 | share of busts | mean true eq | mean eq needed | true < needed |
|---|---|---|---|---|---|---|
| preflop raise/shove (half under 20 BB) | 9.6 | 5.6 | 26% | 0.33 | 0.53 | 81% |
| turn bet | 14.8 | 4.0 | 19% | 0.16 | 0.32 | 85% |
| flop bet | 6.8 | 4.0 | 19% | 0.29 | 0.31 | 73% |
| flop call | 4.9 | 2.5 | 12% | 0.28 | 0.32 | 75% |
| turn call | 8.0 | 1.9 | 9% | 0.13 | 0.30 | 88% |
| flop raise | 3.4 | 1.5 | 7% | 0.40 | 0.44 | 64% |
| all own bets / raises / calls | 26 / 15 / 17 | 8.3 / 7.7 / 4.6 | 39% / 36% / 22% | 0.18 / 0.31 / 0.16 | | |

Module: 36% of busts cross at base line L5687 (postflop value bet, `decide_postflop`), 20% at L5807 (postflop call), 10% at L5801 (postflop raise vs bet); `ev_rr4` 4%, `ev_steal` 3%, `ev_reraise` 1%. The bot's own estimate at postflop crossings is 0.6-0.85 against true 0.1-0.4. Hindsight caveat: true equity is against the cards that were there; the earlier autopsy found the same rules profitable on average.

## 2. Match-level price of the committed stack (`cf_tables.md`)
All 189 hands re-run with the cautious alternative at the crossing decision (fold when it was a call; check, or call when facing a bet, in place of its own bet/raise); all 189 reached the decision with the expected action and stack. Selection is on outcome (fatal hands only), so these overstate any rule. Mean change in final score, BB per hand [95% CI over matches]:
| class | n | change | hero busts after (orig) |
|---|---|---|---|
| all | 189 | +81.6 [+57.4, +108.0] | 43% (66%) |
| call (flop 16, turn 26, river 11) | 54 | +100 to +164 (flop call +163.5 [+79.8, +253.2]; turn call +117.7 [+33.4, +202.1]) | 15-35% |
| own bet (turn 48, flop 22, river 15) | 85 | +60.3 / +98.2 / +68.3 | 27-55% |
| raise over a bet | 50 | +49.9 [+17.0, +92.5]; preflop raise +51.5 [+6.0, +111.6] | 68% |
Per 400-hand match, one forced fold per fatal hand = +81.6 BB over 189 hands in 324 matches, i.e. about +12 BB/100 hands if applied only in hindsight-selected hands: an upper bound, not a rule.

## 3. Future value (`fv_tables.md`)
F = mean (final score - stack at hand start), hero alive. Pooled, F for a 50-150 BB stack is 17-24k chips at 5-6 players and 7k at 2 players; ghost and house differ. Break-even equity to call off a covered 100 BB stack heads-up (V(x) = x + F, chips-only 0.500), all players left, 95% CI over matches:
| family | h=50 | h=150 | h=250 | h=350 |
|---|---|---|---|---|
| pooled | 0.767 [0.69, 0.84] | 0.735 [0.62, 0.85] | 0.635 [0.48, 0.82] | 0.479 [0.30, 0.61] |
| ghost | 0.772 | 0.665 | 0.558 | 0.451 |
| house | 0.745 | 0.761 | 0.831 | 0.614 |
Cells beyond hand 250 are thin (intervals reach 0.3-1.0); treat as a shape: about 0.75 early, falling to about 0.5 by hand 350.

## 4. Rules priced at match level (`rule_tables.md`)
Required equity = break-even with V(x) = x + F(hand block, stack bucket, players left); F cross-fitted by seed parity (a match uses F from the other parity). Scope (a): calls leaving > 25% of the start stack in the pot; (b): post-flop bets/raises/shoves with the same test; veto = fold / check-or-call. Matches with no veto are identical by construction (not re-run; first veto matched the pre-screen in all 451 re-runs). BB/100 vs the original, 324 matches, 95% CI over (table, seed):
| rule | equity used | pooled | ghost | house | bar |
|---|---|---|---|---|---|
| (a) calls | true (ceiling) | +9.76 [+6.24, +13.24] | +5.42 | +13.23 | pass |
| (a) calls | bot's `eq` (46 matches touched) | +1.01 [-1.63, +3.57] | -0.64 | +2.32 | fail |
| (b) raises/shoves | true | +5.47 [+2.40, +8.59] | +5.50 | +5.44 | pass |
| (b) raises/shoves | bot's `eq` (88 touched) | +1.73 [-0.04, +3.60] | +4.35 | -0.37 | fail |
With the bot's own equity the vetoed decisions carry true equity 0.42 (a) and 0.50 (b) against the bot's 0.52 / 0.61: the bot rarely sees the bad spots. Not evaluated: any estimate better than the bot's current `eq` (the ceiling shows the gain is there); `eq` missing at 30 of 189 crossings means no veto.

## Not established
Tough-table bust rate (36%) was not reproduced; family F is noisy; no sealed or validate table was touched; the debug twin is assumed decision-identical to `ev3g`.

## Commands (from S2; `.venv/bin/python`)
`results/experiments/bust/`: `make_jobs.py`-style records via `driver.py jobs_record.json raw 2` (seeds 201-206); `classify.py raw`; `report_classes.py`; `make_jobs.py cf` + `driver.py jobs_cf.json cf 2`; `analyze_cf.py cf`; `fv_report.py`; `make_jobs.py rules` + `driver.py jobs_rule_<a|b>_<true|bot>.json rules 2`; `analyze_rules.py rules`.

## Phase 2: can a better estimate recover the ceiling? (priced without survival margin unless stated)

Design: 324 matches (seeds 201-206), each re-run from the same seed with one override; E1/E4/E5 tables fitted on the other family only (ghost priced with house-fit, house with ghost-fit); CI over (table, seed). Excluded time-out/error matches: 0. Scope cut by the coordinator: E1c, E2, E3, (b2) alone and all other margin versions were dropped, or are only what had already finished. The coordinator also took the calibration-table test to the rival field. Files: `results/experiments/bust/` (`bands.md`, `an3.txt`, `rule3_tables.md`, `fit_e5.py`, `e5.py`, `make_jobs3.py`, `analyze3.py`).

**Signed error (estimate minus true equity) by estimated band** (`bands.md`). The bot's estimate is too high everywhere on (a): +0.17 to +0.28 above 0.4. E1 on (a) is about right below 0.4 (-0.01) and still +0.11, +0.23, +0.27 in the 0.4-0.6, 0.6-0.8 and 0.8+ bands. E5 is the same (+0.14, +0.25, +0.30) and, with only 249 first-bet spots, is no better. On the E5 subset the overall signed error is E1 +0.069, E5 +0.089 on (a); E1 -0.065, E5 -0.055 on (b) (n=95). E1 on (b)/(d) overall +0.08/+0.09. E4 on (c): overall +0.009; -0.29 under 0.2, -0.07 at 0.2-0.4, +0.11 at 0.4-0.8. Why E1 and E5 look alike: E5's cell is (street, bettor frequency, size ratio, strength decile), strength by percentile on the board; E1's is (hand class, street, aggression, size, HU/multiway, bot-equity band). Neither sees the line's range directly; the 0.6+ over-estimates are the same hands (top-pair-type holdings facing committed money). E5 covers only the first bet faced (about 70% of (a), 8% of (b), 0% of (d)); E1 covers all.

**Match-level price, BB/100 [95% CI], no margin** (pooled; ghost; house):
| variant | pooled | ghost | house | vetoes/100 hands |
|---|---|---|---|---|
| (c) E4 | -0.63 [-2.2, +0.8] | -1.08 | -0.27 | 0.11 |
| (a) E1 | +2.32 [+0.0, +4.6] | +2.34 | +2.31 | 0.08 |
| (a) E5 | +2.07 [+0.5, +3.8] | +1.78 | +2.31 | 0.07 |
| (b) E1 | +0.13 [-0.8, +1.1] | -1.04 | +1.07 | 0.07 |
| (b) E5 | +0.36 (4 matches) | | | 0.00 |
| (d) E1 (check) | +0.35 [-0.4, +1.4] | -0.41 | +0.96 | 0.05 |
| (a)+(b2)+(d), E1 | +1.56 [-1.2, +4.3] | -0.88 | +3.52 | 0.15 |
| (a)+(b2)+(d)+(c), E1/E4 | -0.29 [-3.4, +2.6] | -2.71 | +1.65 | 0.26 |
| same, with survival margin | +4.35 [+0.2, +8.7] | +1.97 [-4.2, +8.4] | +6.25 [+0.8, +12.5] | 0.66 |
(d) with E5: no scope (E5 applies to first bet faced only). Bar (+3 each direction, CI above zero, no family below -1): no version passes. Part (1) alone does not clear it; the margin adds about +4.6 on the combination. The true-equity ceiling for (a)+(b)+(c) with margin was +19.9 (phase 2 `rule2_tables.md`), so E1 plus margin recovers about 22%.

**Preflop rung split of the Phase 1 busts:** re-raise rung fired in the hand: 32% of busts, true equity at the committing decision 0.15 (bot 0.66); steal rung only: 12%, 0.20 (0.76); no rung: 57%, 0.24 (0.69).

**What a build would need:** one table, not two. Dimensions: street (3) x bettor bet-frequency band (4) x size band (4) x made-hand class (8) x HU/multiway (2) x bot-equity band (6) is too many; use the E5 chain (street, frequency, size, strength decile) with class and equity band as later levels, about 480 to 4,000 cells depending on levels, shrinkage k = 5 to 8 along a drop-order chain, shipped as a flat array of 5-digit floats (about 20-60 KB) in `data/`. The union experiment (E5 cell x class, 3,840 cells) did not beat E5 or E1 on error (0.323 vs 0.314/0.323 MAE), so extra dimensions are not justified by this data; the calibration needs more bust-class samples (committing decisions are 1-2% of decisions).
