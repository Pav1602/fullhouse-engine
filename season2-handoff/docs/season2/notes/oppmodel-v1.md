# Opponent model v1 (offline)

Files: `s9/obs.py` (observations + three adapters), `s9/oppmodel.py` (model), `tools/oppmodel/{gen_house,fit_types,select_dials,evaluate,house_check,common}.py`, `s9data/types_v0.json`, `tests/test_oppmodel.py` (7 pass). Data: 110 real matches with hands (the loader's 45+81 files, deduped by match id; 52,383 clean hands, not 124), split by match with seed 20261215: FIT 77 / TEST 33 (37.0k / 15.4k hands). TEST was used only by `evaluate.py`.

## Keys: 58 (50 in the type likelihood, 8 prediction-only)
Observations per 100 real FIT hands (merged model keys):
- Preflop first-in by players behind: b1 64.6, b2 58.4, b3 39.7, b4+ 33.9 (fold/limp/raise). No flags (behind already encodes table size).
- Facing one raise, by regime (r6/r4/r2): blind vs late open 17.9/40.0/12.6; blind vs early open 7.3 (r6 only); non-blind vs late 5.6/4.9; non-blind vs early 9.3 (r6).
- Own raise facing re-raise: 2.2/2.7/1.3. Not-own facing 2+ raises: 2.4/1.4. Limped pots: BB option 3.2/6.2/3.0, other 7.8/4.7.
- Postflop (heads-up | multiway): c-bet flop 13.2|1.4, turn+river 11.6|0.2; probe flop 32.2|5.4, late 40.3|5.1; facing bet by pot size (<=0.4 / 0.4-0.8 / >0.8) flop 2.9/11.3/4.4 | 0.7/1.3/0.4, turn+river 2.2/10.1/4.3 | 0.3/0.7/0.3; bet then raised 1.6 (flop), 1.8 (late) HU only.
- Prediction-only (not double counted): call share of stack, four buckets, streets merged: 30.1/3.1/1.0/1.0 HU.
- Sizes (own outcome bins): opening raise in BB 52.6, re-raise multiple preflop 6.4 and postflop 3.7, bet/pot flop 19.4 and later 17.5. Crash signature (fold with nothing owed): 124 chances per 100 hands, 2.5 folds.
- Merges, from counts on FIT: turn and river joined; bets above 1.3 pot (0.3/100) joined to 0.8-1.3; second re-raise own-key (0.07/100) joined to first; stack-share keys joined across streets; pot flag dropped preflop, regime flag dropped postflop and for sizes. The exact opening amount is kept as bins (2.5 BB and 3 BB each have their own bin). Four stack-share buckets and four pot buckets exist; 0.8+ is the sparsest.

## Types: 19
- 9 real clusters (hard-EM mixture of Dirichlet-multinomials over 188 bots with 60+ FIT hands; k chosen by 4-fold held-out log-likelihood over FIT matches, k=1..10: -124813 at k=1, best -124347 at k=9, flat after 4). Sizes 2-65 bots; two big clusters hold 127 of 188 bots.
- 4 house archetypes (neutral, tight, loose, aggressive at e0/e1, 4 agents each). The spec says eight; the other four are validate/sealed and kept out.
- 5 reference bots (one type each, concentration fixed at 60: one bot cannot give a spread). 1 unknown (population mean, total 4).
- Priors are set by hand: real 0.6 (by cluster size), house 0.15, reference 0.10, unknown 0.15.

## Results on TEST (log-loss, nats; hands seen of that opponent <= 50; 95% bootstrap over 33 matches)
| family | n | B0 | B1 | B2 | M | MT (kappa 1) | B2-M |
|---|---|---|---|---|---|---|---|
| fold to late open from blinds | 1255 | .756 | .808 | .700 | .674 | .674 | +.026 [.009,.043] |
| fold to re-raise (own raise) | 180 | 1.064 | 1.022 | 1.044 | .986 | .975 | +.058 [-.047,.154] |
| fold to flop bet | 546 | .878 | .994 | .851 | .831 | .836 | +.020 [-.001,.037] |

Other families <=50 hands (B2-M): first-in +.038 [.022,.053]; other preflop facing +.037 [.023,.050]; sizes +.047 [.028,.065]; postflop bet/check -.000 [-.008,.008]; other postflop facing +.018 [-.008,.042]. By hands seen (all keys): 0-10 +.023 [.013,.034]; 10-25 +.028 [.018,.037]; 25-50 +.022 [.013,.030]; 50-100 +.010 [.003,.016]; 100-200 -.001 [-.011,.006]; over 200 -.004 [-.011,.001]. Past 100 hands B1 and B2 match M.
Bots never in FIT (418/180/168 rows): late-open fold +.024 [.004,.047]; flop bet +.003 [-.026,.031]; re-raise -.011 [-.27,.20] (0-10 hands: +.24 [-.06,.51]).

## Verdict against the bar
**Fails, narrowly.** M beats B2 with the interval clear of zero on one of the three families (fold to a late open from the blinds). Flop bet: +.020 with the lower end at -.001. Re-raise: point estimate favours M but only 180 rows. For unseen bots only the late-open family clears. Across all preflop and size keys and all hands-seen buckets up to 100, M clearly beats B2, so the mixture is worth keeping; the bar as written was not met.

## Calibration (fold probability, 10 bins, hands <= 50)
Expected calibration error, B2 vs M: late open .047 vs .041; re-raise .198 vs .123; flop bet .064 vs .051. With all hands: .010/.017, .049/.037, .033/.028. M is calibrated within noise at 0.4-0.95; it over-predicts folds at the low end (predicted .29, observed .09; predicted .33, .22) for the late open. Re-raise bins hold 1-60 rows each and are noisy. Verdict: usable, not sharp.

## Table pooling and dials
FIT-only selection (types refit on 80% of FIT, replay the other 20%): tempering 1.0 beat 0.5 and 0.25; kappa 0 beat 0.5, 1, 2 (<=50 hands 0.5824 vs 0.5845 at kappa 1). So the selected kappa is 0 (pooling off); MT above uses kappa 1 only for display. On real TEST pooling is neutral to slightly harmful (flop bet +.020 -> +.015). Real tables mix types, so pooling has nothing to exploit.
House check (60 tables of agents outside fitting: nit and maniac e0-e3, other archetypes e2-e3; 400 hands): M beats B2 from about 15 hands of a seat (cumulative B2-M +.005 at 15-20, interval clear of zero at 30: +.007 [.002,.012]; at 5 hands it is behind: -.008). One-type tables: pooling (kappa 0.5-2) gains +.004 to +.005 nats per observation in the first 25 hands ([.0015,.007] and [.003,.007]) and nothing after; mixed tables +.006 at 0-10 hands, slightly negative after 100.

## Surprises
- Most of the gain is in the first 25 hands and is mostly preflop; postflop check/bet is not predicted better than population.
- B1 (own counts, flat prior) is worse than B0 below 25 hands and best past 200: the mixture's value is early, not late.
- 188 real bots form two big clusters (62 and 65 bots); the small clusters are extreme bots (e.g. never-fold, never-raise).
- Pooling does nothing on real tables; the free-check-fold fast path fired rarely (crash loss .042 vs .041 for B2).

## Commands (from season2-handoff)
```
unshare --user --map-root-user --net .venv/bin/python tools/oppmodel/gen_house.py fit   # also ref, val
.venv/bin/python tools/oppmodel/fit_types.py            # ~8 min
.venv/bin/python tools/oppmodel/select_dials.py
.venv/bin/python tools/oppmodel/evaluate.py --kappa 1 --temper 1
.venv/bin/python tools/oppmodel/house_check.py
.venv/bin/python -m pytest tests/test_oppmodel.py -q
```
Speed: 300 observations + end of hand 2.5 ms (about 0.3 ms for a typical hand), one prediction 20 microseconds. The adapter test (loader file, engine events, tracker view on a real engine match) passes.

## Decision value (chips)
`tools/oppmodel/decision_value.py` (one process, 10 s; no refit; TEST only scored, nothing chosen on it). Every real TEST spot where the opponent really faced it is a bluff chance; bluff iff predicted fold probability exceeds break-even; fold equity only (called bluff loses the bet), so these are lower bounds, equal in method for all predictors. Steal = real first-in raise from late position, opponents = players behind (product of predicted folds; real outcome: nobody behind continued), win 1.5 / risk 2.5 bb, break-even .625 (6,034 spots). Re-raise = the real opener facing a re-raise (660), S = his real raise, win S+1.5, risk 3S. Flop = heads-up pot, preflop raiser bets 0.4-0.8 pot, opponent = caller (560), break-even .375. Real open/bet sizes differ from the standard ones, so outcomes are approximate. ORACLE = fold frequency over the whole TEST match (includes the instance itself, a ceiling). MT uses kappa 1. 15,419 TEST hands. bb per 100 hands of the table [95% bootstrap over 33 matches]:

| | ALWAYS | B0 | B2 | M | ORACLE | M-B2 | B2-B0 | ORACLE-M |
|---|---|---|---|---|---|---|---|---|
| steal | -13.4 | 0.8 | 10.7 | 10.8 | 12.8 | +0.04 [-0.6,0.6] | +9.9 [5.8,14.9] | +2.1 [1.3,3.1] |
| re-raise | 3.5 | 3.9 | 5.4 | 6.7 | 9.6 | +1.30 [0.2,2.5] | +1.4 [0.2,2.8] | +2.9 [1.8,4.5] |
| flop bet | 5.7 | 5.7 | 7.0 | 7.2 | 9.2 | +0.17 [-0.6,1.2] | +1.3 [0.7,2.1] | +2.1 [0.7,3.7] |
| overall | -4.2 | 10.4 | 23.1 | 24.6 | 31.6 | +1.5 [-0.1,3.2] | +12.7 [8.4,17.4] | +7.1 [4.8,9.8] |

Overall MT-B2 +1.6 [0.05,3.3]. Per opportunity overall: B2 0.49, M 0.52 (M-B2 +0.03 [0.00,0.07]), ORACLE 0.67. Share of the ALWAYS-to-ORACLE gap captured: B0 41%, B1 73%, B2 76%, M 80%, MT 81%. By hands seen (overall, M-B2): 0-25 +0.60 [0.16,1.16] (B2 -0.35, M +0.25); 25-100 +0.09 [-0.5,0.8]; over 100 +0.82 [-0.5,2.4]. Never in FIT: +0.16 [-0.6,0.9]. Bluff rate overall: B2 48%, M 50%, ORACLE 47%; fold rate when bluffing: B2 .77, M .77, ORACLE .83 (all spots .56). Break-even shifted -0.05 / +0.05, overall M vs B2: 23.3 vs 21.6 / 24.9 vs 24.3.

Reading: nearly all value comes from shrinkage to the population (B2-B0 +12.7). The mixture adds about 1.5 bb/100 table hands, interval touching zero, concentrated in the re-raise spot and in the first 25 hands of an opponent; it adds nothing for unseen bots or in steals and flop bets. Roughly 7 bb/100 remains to ORACLE.

## Wrong-prior stress test
`tools/oppmodel/stress_prior.py` (1 process, 7 s; log `results/oppmodel/stress_prior.log`, all numbers `stress_prior.json`). Priors from FIT only. A = prior from the most-folding half of FIT bots per situation, scored on TEST spots whose oracle fold probability is below the TEST median; B = reverse; C = mean of the four house types, all spots; D = matched. Values are bb per 100 SEAT-hands (table value divided by 3.25 players); A and B cover half the spots each, so a whole field that is wrong doubles them. Spots per seat per 100 hands: steal 12.0, re-raise 1.3, flop bet 1.1. Value, then loss against matched prior c=fit [95% over 33 matches]:

| predictor | A | B | C | D |
|---|---|---|---|---|
| ALWAYS / NEVER | -9.9 / 0 | 8.6 / 0 | -1.3 / 0 | -1.3 / 0 |
| ORACLE | 0.9 | 8.8 | 9.7 | 9.7 |
| M (as fitted) | -0.7 | 8.3 | 7.6 | 7.6 |
| B2 c=2 | -1.6 (-0.6 [-0.9,-0.2]) | 7.2 (-1.0 [-1.4,-0.7]) | 7.3 (+0.2) | 7.5 (+0.35 [0.1,0.7]) |
| B2 c=5 | -2.6 (-1.5) | 6.3 (-1.8) | 7.0 (-0.1) | 7.0 (-0.1) |
| B2 c=20 | -4.4 (-3.3) | 4.5 (-3.6) | 6.0 (-1.1) | 6.1 (-1.0) |
| B2 c=50 | -6.2 (-5.1 [-6.7,-3.7]) | 3.0 (-5.2) | 5.3 (-1.8) | 5.5 (-1.6) |
| B2 c=fit (2.5-4.4) | -2.1 (-1.05 [-1.4,-0.7]) | 6.9 (-1.3 [-1.7,-0.9]) | 7.1 (0.0) | 7.1 |
| pool c=fit q=80 / 20 / 5 | -2.2 / -2.3 / -2.5 | 6.9 / 6.8 / 6.8 | 7.1 / 7.0 / 6.4 | 7.0 / 6.9 / 6.6 |
| B2own (learns only from own bluffs) | -2.4 | 0.0 | 6.0 | 4.3 (-2.8 [-4.3,-1.5]) |

By period (B2 c=fit, seat value): A -8.3 / -1.5 / -0.8 (hands 1-50 / 51-150 / 151+); B 2.4 / 4.6 / 8.9; D 1.4 / 5.5 / 9.2. Cumulative loss against D, bb per match from one seat: A 2.9 by hand 50, 3.8 by 150, 4.9 at the end; B 2.3 / 4.1 / 6.0 (c=50: 5.6 / 12 / 24).

1. Smallest totals lose least. c=1-2 and the fitted 2.5-4.4 lose 0.6-1.3 under A and B, ~0 under C, and c=2 even gains 0.35 under D; c=5 already doubles the loss, c=50 costs 5. Ship the fitted total, capped at 5 (c=2 is better on TEST but was read off TEST).
2. Pooling does not pay under a wrong prior: q=80 changes A by -0.05 and B by 0; q=5-20 hurts. Under the matched prior q=80 costs 0.07, q=20 0.16, q=5 0.5. Leave it off.
3. Worst case, recommended c, one seat, 400 hands: 4.2 bb [3.0,5.7] (A) or 5.1 [3.6,6.8] (B) against the matched prior on half the spots; about 8-10 bb if the whole field is wrong. Against doing nothing, A costs 8.5 bb (17 whole-field); M costs 2.8, because its types include low-folders.
4. Learning needs others' actions. Observations per 100 table hands from others' play: steal 72.7, re-raise 5.0, flop 14.7; one seat's own spots, 12.0 / 1.3 / 1.1 per 100 seat-hands, so alone it would see 3-13 times fewer. B2own never bluffs under B (prior below break-even) and never learns: 0.0 against 6.9.

## Kin pooling
Option `kin_pi0` in `s9/oppmodel.py` (off by default; tests `tests/test_oppmodel.py` 10 pass, with `test_live_model.py` 31 pass). Per pair of seats, a running log Bayes factor "same strategy" vs "independent", summed over non-aux keys, both under the population prior (mean x fitted total); w_ij = sigmoid(logit(pi0) + log BF); prediction uses own counts plus sum_j w_ij x counts of j, so w = 0 is exactly B2. Cost at ten players: median 0.63 ms per hand with 15 observations, 0.90 ms with 25 (p90 1.4); shrinkage alone 0.25 ms. Code `tools/oppmodel/kin_pool.py`; logs `results/oppmodel/kin_*.log`. Extra bench matches generated: 72 (48 one-type, 24 develop_mixed; `kin_gen.py`, develop agents only); existing `fit.jsonl`, `ref.jsonl` reused (ref matches 1-20 FIT, 21-40 TEST).

**Fitted pi0 = 0.1** (grid .002-.5; log-loss gain over B2 per observation: real FIT -0.0001, develop house +0.0097, reference +0.0088; real alone prefers .01). No tempering or cap in the shipped option. A `kin_temper` argument exists (default 1.0): I tried 0.5, 0.25 and 0.1 after bars b and c failed; none rescued them (reference table median 7 attempts at best), so it stays at 1.

| bar | result (kin minus shrinkage, bb per 100 seat-hands, 95% over matches) | verdict |
|---|---|---|
| a real TEST | all +0.02 [-0.07,+0.12]; hands 1-50 -0.03 [-0.46,+0.39] | pass on the point estimate; interval does not exclude -0.2 early |
| b homogeneous (48 one-type + 20 reference tables), steal+flop | 1-50 -0.02 [-0.29,+0.29]; 51-150 -0.13 [-0.41,+0.14]; steal alone -0.06 / -0.08, flop +0.04 / -0.05 | FAIL |
| c reference table, attempts / chips to correct side of 0.52 | shrinkage: Kaplan-Meier median 9 attempts (mean 7.6, 53 of 119 matches never get there), -57 bb; kin: 6 (mean 6.7, 25 never), -50 bb | FAIL (needs half; got 0.67) |
| d develop_mixed (24 tables) | all +0.69 [+0.37,+1.04] | pass |

House one-type tables: both models start on the correct side (0 attempts); error after 5 attempts .13-.15 vs .13.
Where it does gain: re-raise responses, hands 51-150, +0.49 [0.12,0.83] on homogeneous tables, +0.61 [0.01,1.23] on mixed.

(d) mean w, same-archetype vs different-archetype pairs: 25 hands .25 vs .21; 50: .40 vs .37; 100: .58 vs .50; 200: .68 vs .49. Separation shows only around 200 hands.
(e) Calibration: same-archetype truth is not predicted (50 hands: w below 0.1 pairs are 81% same archetype, w above 0.9 pairs 83%). Same-bot-id truth ranks correctly but is over-confident: w above 0.9 holds 17% (50 hands) and 15-18% (200) true copies, w below 0.1 holds 0-2%. Different seeds of one archetype are not "the same strategy" once counts grow. Real TEST pairs: mean w .05 at 50 hands, .03 at 200 (3% above 0.5), so real tables are correctly left alone.

Why (c) fails: the five reference bots differ in every other key (mean w at that table .15-.23), so ordinary hands cannot show that they share "never folds to a re-raise". Verdict: keep it off. Next: share evidence per key (or per key family) so similarity in opening play is not required.
