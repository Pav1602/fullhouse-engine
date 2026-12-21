# Structural prior for fold-to-re-raise (offline; no bot changed)

Question: can opening width (and other cheap signals seen every orbit) predict how an opponent answers our re-raise before we pay to find out? Code `tools/oppmodel/structural_prior.py` (+ `sp_gen_mixed.py`). Target key: `pf_own_vs_rr1` (an opener facing one re-raise). Data: real FIT 77 / TEST 33 matches (same split), develop house agents (neutral/tight/loose/aggressive e0/e1 only), five reference bots. Held-out archetypes and `val.jsonl` never opened. New matches generated: 24 develop-only mixed tables (3 house agents + 2 reference bots + stand-in, 400 hands) for test d.

## 1. The relation (FIT data, bots with 10+ re-raise chances)
| population | bots | open freq p10/50/p90 | fold to re-raise (events-weighted) | Spearman open vs fold |
|---|---|---|---|---|
| real | 58 | .16/.33/.57 | .76 | **+0.45** (p<.001); by position EP/CO/BTN/SB +.35/+.49/+.49/+.33 |
| house (16 agents) | 16 | .26/.38/.46 | .82 (all .73-.88) | +0.25 (p=.36); BTN +.40, SB +.05 |
| reference | 3 of 5 | shark .02, template .01, aggressor .73 | 0, 0, 0 | n=3 (mathematician and ref_bot_2 never open: no data) |
| pooled | 77 | | | +0.39 (p=.001); house+reference +0.28 (n=19, p=.24) |

Other signals vs fold, real: open size (mean bin) -0.49, limp -0.23, 3-bet rate -0.04, fold-to-open -0.02. Against our re-raise itself (probe), house+reference 19 bots: open vs fold +0.29 (p=.23).

Form (bot-level binomial log-lik; constant / 1-c/open / logistic on logit(open) / 4 signals): real -1043.7 / -982.6 (c=.085) / -967.4 / -935.1; house -1566.9 / -1575.3 / -1565.5 / -1559.2. So "1 - c/open" with one c captures most of the real relation (60 of 76 log-lik units) and fails in house, where it is worse than a constant. In FIT the 4-signal logistic's pooled gain comes from three reference bots; 5-fold CV by match on real FIT gives limp, 3-bet and fold-to-open no gain (`sp_fit2.log`).

Who breaks it, and why (code read): **house agents** continue with a fixed share of their own opening range, because `heuristic.py` scales both by the same looseness: fold stays about 0.82 whether open is 24% or 51%. **aggressor** (`bots/aggressor/bot.py`) raises 70% at random, never folds, opens 73%. **shark/template** open only premium hands and re-raise them all (continue = open, fold 0, open 1-2%): consistent with the idea. Real exceptions (>0.2 off `1-.085/open`, 6 of 31 bots with 20+ chances): callers (137ec27a: open .17, limp .58, fold .06) and our own two bots (9fa3d814, 695ec11e: open .29, fold .94-.96).

## 2. Predictor (FIT only)
`f_prior = 1 - (1-f0[regime]) * exp(-(b1 z_open + b2 z_size))`, `z_open = ln((raises+m)/(expected raises+m))` (expected under the population mean of each first-in key, so position mix cancels), `z_size = (sum of open-size bins + m*1.376)/(opens+m) - 1.376`; posterior `(n_fold + c f_prior)/(n_rr1 + c)`, c and counts as the shipped shrinkage (per regime; checked equal to `OppModel` B2, max diff 2e-16). Zero hands: z=0, population value. Fitted on real FIT only by sequential log-loss: **SP: m=3.06, b1=0.79, b2=-0.25** (5-fold CV by match, nats/obs: open only +0.0179, open+size +0.0250, logistic form +0.012 to +0.021). **SPo** (open only, 2 numbers): m=2.11, b=0.76. With b=1 the form is exactly 1 - c/open. An equal-weight fit on all three populations (m=0.29, b=0.34) was dominated by 225 reference observations and not used; house and reference stayed out of the fit. 0.65 microseconds per prediction.

## 3. Tests (bars fixed before running)
**a. Real TEST, re-raise decision, SP minus shrinkage** (bb per 100 seat-hands, bootstrap over 33 matches; 660 opportunities, 135 with opponent seen under 50 hands):
| | all | seen <50 (own seat-hands) | seen <50 (all seat-hands) |
|---|---|---|---|
| SP | +0.43 [+0.19, +0.74] | +0.80 [-0.02, +1.68] | +0.12 [-0.00, +0.27] |
| SPo | +0.33 [+0.12, +0.60] | +0.59 [-0.34, +1.48] | +0.09 [-0.05, +0.24] |
Absolute: shrinkage +1.65, SP +2.08. **Pass** (bar -0.2); gain overall, not clear under 50 hands. Log-loss gain: +0.027 [+0.001,+0.058] nats/obs (0-25 hands +0.037 [+0.002,+0.080]).

**b. Learning by doing, reference table (119 matches; openers aggressor, shark, template, true fold 0).** Baseline reproduced exactly: KM median 9 attempts, mean 7.6, -57.0 bb, 53 censored.
| | KM median | mean attempts | mean chips |
|---|---|---|---|
| shrinkage | 9 | 7.6 | -57.0 bb |
| SP | 4 (0.44) | 4.5, ratio 0.59 [0.52,0.66] | -32.2 bb, ratio 0.57 [0.44,0.67] |
| SPo | 3 (0.33) | 4.4, ratio 0.57 | -32.8 bb, ratio 0.58 |
**Fail** (needs both at 0.50; median attempts passes, mean attempts and chips do not). Before the first attempt the prior is still .62-.64 for all three openers: a narrow opener needs about 40 first-in chances to read as narrow. Aggressor is corrected by its own responses within one attempt; shark/template take 3.4-4.2 attempts (shrinkage 6.0-6.7).

**c. House one-type tables (160 matches, 3,017 opportunities in hands 1-50, closed loop).** Share taken: shrinkage .809, SP .864; SP/shrinkage 1.068 [1.045,1.093] (per archetype 1.015-1.116). **Pass** (bar .95); hands 51-150 ratio 1.04.

**d. Mixed table (24 tables, 3 house + 2 reference, responses sampled from the probe records, seeded per hand, paired).** bb per 100 hands: shrinkage +18.8, SP +24.8, always re-raise +19.5, oracle +28.7. **SP minus shrinkage +5.93 [+2.83,+9.80]** (+593 chips per 100 hands); SPo +6.23 [+3.06,+9.91]. Responses ignore hero position.

**e. Calibration (re-raise folds after the checkpoint vs predicted at 0/25/50/100 hands seen).**
| population | realised (ordinary) | shrinkage pred | SP pred | Brier shrinkage / SP |
|---|---|---|---|---|
| real TEST | .70/.75/.76/.77 | .66/.65/.68/.68 | .66/.67/.69/.68 | .212/.195/.182/.179 vs .212/.181/.162/.153 |
| house (72 tables) | .81/.81/.82/.84 | .66/.68/.69/.71 | .66/.72/.75/.76 | .179/.178/.174/.169 vs .179/.170/.167/.161 |
| reference (20) | .48/.44/.40/.39 (includes house filler) | .66/.65/.64/.59 | .66/.62/.54/.42 | .280/.265/.267/.246 vs .280/.218/.177/.129 |
Against the probe truth (house .84; reference 0): mean absolute error house 0.18/0.16/0.15/0.14 -> 0.18/0.13/0.12/0.11; reference 0.65/0.60/0.56/0.54 -> 0.65/0.47/0.26/0.08. Real, at 50 hands, SP lower half predicts .49 and realises .58, upper .79 vs .85: ordering holds, level about 0.08 low. Within house the halves do not separate (.81 vs .83), as the code predicts.

## 4. Verdict and separating signals
Opening width is real in the real field (+0.45) and gives a free, harmless gain, but it is not the fix: median attempts halve, chips do not, and aggressor-type bots break it. Which cheap signal separates reference bots from house agents within 50 hands (bot-matches: 170 reference, 808 house): **open size** (AUC 1.00; reference >=3.4 bin i.e. 3x min-raise or larger, house <=2.25 bin), limp share (mathematician, ref_bot_2 limp, house 0), open under 6%. Open width itself: AUC 0.09 (wrong direction for aggressor). Rule "size bin>=3 or limp>=.10 or open<.06" flags 100% of reference and 0.6% of house bot-matches; thresholds were read off these tables, so it describes how those bots are coded, not future bots.

## Commands (from season2-handoff; logs in `results/oppmodel/sp_*.log`)
```
unshare --user --map-root-user --net .venv/bin/python tools/oppmodel/sp_gen_mixed.py
cd tools/oppmodel; ../../.venv/bin/python structural_prior.py cache | describe | fit2 | fit3 | verify | test_a | learn | house | mixed | calib | sep
```
