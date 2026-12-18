# eq_cal v1: calibrated equity at stack-committing decisions after the flop

Code `s9/eq_cal.py` (flag `eq_cal=off|veto|veto_calls|sub`, needs `--live-model`). Table `s9/eq_cal_tables.py`. Hook `s9/legacy_base.py` `rerun_postflop_with_eq` (sub only). Bundler `tools/bundle.py` (`--eqcal-table` for experiment builds). Tests `tests/test_eq_cal.py`. Generator and evidence `results/experiments/eqcal/` (`extract.py` → `fit.py` → `analyze.py`). Frozen `results/experiments/ev3/frozen/ev6q_veto[_debug]` (hashes in `frozen.sha256`). Every run: subprocess bench via `forecast/bust/driver.py` (2 workers, nice 19, `PYTHONHASHSEED=0` for every arm), 400 hands, six rotations; BB/100 = score/400; interval = 95% bootstrap over seeds.

## Table (final)
Cells `EQC_DIMS` = street 3 × made-hand class 10 × band 5 × opponents' post-flop bets/raises (0..3+) 4 × multi-way 2 × re-raised pot 2 = **2,400 cells per table, two tables (FACE, BET)**, 19.6 KB. Classes: nothing, draw, weak pair, top pair weak/good kicker, overpair, two pair (both hole cards), set/trips, straight/flush, full house+; a board pair is nobody's. Band: bet faced ÷ pot before it (<.4, .4-.8, .8-1.3, ≥1.3) or "raised our bet"; for our own bets the size we add ÷ pot, or "raise over a bet". FACE target: true equity against every opponent still in; BET target: against the opponents who called or raised it. Shrinkage nested class → +street → +band → +multi-way → +aggression → full cell, weight K = 30.
Fitted on 4,479 FACE and 6,325 BET rows (ghost, house: `bust/raw2` seeds 201-212; ghost, house, ref: `postflop_pricing/base` 301-306; rival: `forecast/bust/raw` 401-416 plus new `ev6_debug` runs 451-468).

## Changes from the starting design, and why
1. **Fit only on decisions that commit more than a tenth of the hand-start stack (or trigger).** An all-rows fit was too high above 0.6 out of sample (+0.08 to +0.10 per band). That is the selection effect: a hand that puts a stack at stake is stronger than the cell's average. The filter removes the tilt in both directions, and the result held across K = 20 to 50 and thresholds of 0.10 to 0.15. Chosen with the cross-family check, so Q2 is mildly selected.
2. K = 30 (instead of 10).
3. Tried and dropped (no out-of-sample gain): flush-board flag, paired-board flag, a band of the bot's own estimate.
4. Added `veto_calls` (coordinator).

## Q1 identity: PASS
`pytest tests/test_eq_cal.py -k "corpus or frozen"`: 0 of 10,405 replies differ from frozen ev6 (fresh ev6 flags, and with `eq_cal=off`). 31 tests pass. The cell the bot computes equals the offline cell on every trigger both see (102/102 FACE, 223/223 BET, `cellcheck.py`).

## Q2 calibration (revised bar: reliability by band; `fit.py rel`)
| direction | n | signed | bands (cal − true; ≥50 rows) | own estimate signed / worst band | result |
|---|---|---|---|---|---|
| ghost+house+ref → rival | 1,054 | +0.001 | −.043 −.032 +.009 +.035 +.027 | +0.155 / +0.209 | PASS |
| rival → ghost+house+ref | 3,560 | +0.028 | −.026 +.035 +.062 +.008 +.045 | +0.177 / +0.280 | PASS |
MAE (the original bar, withdrawn): 0.285 and 0.312, own 0.27-0.40. Even an unshrunk in-sample fit reaches only 0.20 (flop) to 0.33 (river), because true equity is close to 0 or 1 late in the hand.

## Q3 rival field (table without rival records, `tables/eqc_noRival_v1.py`)
| arm − ev6 | seeds | pairs | BB/100 [95%] | bust ev6 → arm | bust diff [95%] | net on triggered hands BB/100 |
|---|---|---|---|---|---|---|
| **veto** | 421-516 | 576 | **+6.8 [+1.0, +12.4]** | 0.563 → 0.477 | −0.085 [−0.13, −0.03] | +13.9 [+4.8, +23.4] |
| veto_calls | 421-516 | 576 | +7.9 [+2.0, +13.8] | 0.563 → 0.498 | −0.064 [−0.11, −0.01] | +11.9 [+3.4, +20.8] |
| veto_calls − veto | 421-516 | 576 | +1.1 [−4.3, +6.5] | 0.477 → 0.498 | +0.021 [−0.03, +0.07] | +1.3 [−5.3, +7.8] |
| sub (v0 table) | 421-444 | 144 | −1.2 [−13.7, +10.9] | 0.500 → 0.507 | | |
**veto passes** (coordinator ruling: point estimate ≥ +5, interval above 0, fewer busts). Stopping rule: 24 seeds +(-0.1) [−14, 13]; 48: +2.0 [−6.1, 10.6]; 72: +5.7 [−1.1, 12.5]; 96: as above. veto_calls also passes, and is within noise of veto: it changes 0.35 decisions per 100 hero hands against veto's 1.49, all of them folds (calls 0.23, heads-up river calls 0.12). That suggests most of veto's gain comes from the folded calls, not the cut bets. Excluded matches: 0 in every run. Every arm on these seeds ran with `PYTHONHASHSEED=0` (set by `driver.py:11`), so no pair mixes settings. An earlier v0 table (all rows, K = 10) gave +8.5 [−2.3, 18.7] on 421-444 and was replaced by v1 after Q2. sub was not extended (coordinator: veto first). Its 24-seed run used the v0 table.

## Q4 last season's tables, seeds 421-440 (one table per seed per family, six rotations)
Q4_BLOCK

## Runs (all in `results/experiments/eqcal/`; every arm `PYTHONHASHSEED=0`, `driver.py:11`)
Jobs: `make_jobs.py ARM HERO FAMILY LO HI jobs/NAME.json`. Run: `queue.sh [queuefile]` → `driver.py jobs/NAME.json runs/NAME 2` (nice 19, 2 workers per queue; Q4 resumed on 18 Dec with two queues, 4 matches at once, completing the interrupted `q4_vcalls_ghost` match by match). Analysis: `analyze.py BASE_DIRS ARM_DIRS…` and `q4.sh`.
| arm | hero build | seeds (dirs) |
|---|---|---|
| ev6 Q3 | `ev3/frozen/ev6_debug` | 421-444 `q3_base`, 445-450 `x1_base`, 451-468 `fit_rival`, 469-498 `fit_rival2`, 499-516 `x3_base` |
| veto Q3 | `builds/q3v1_veto_debug` (noRival_v1) | 421-516 `q3v1_veto`, `x1v1_veto`, `x2v1_veto`, `x3v1_veto` |
| veto_calls Q3 | `builds/q3v1_vcalls_debug` | 421-516 `q3v1_vcalls`, `x1v1_vcalls`, `x2v1_vcalls`, `x3v1_vcalls` |
| Q4 ghost | ev6_debug / `q4_noGhost_{veto,vcalls}_debug` | 421-440 `q4_{base,veto,vcalls}_ghost` |
| Q4 house+ref | ev6_debug / `q4_noHouseRef_{veto,vcalls}_debug` | 421-440 `q4_{base,veto,vcalls}_{house,ref}` |
Results: `q3v1_96.json`, `q3vc_96.json`, `q3vc_minus_veto_96.json`, `q4_ghost.json`, `q4_houseref.json`, `q2_rel.txt`.

## Q5 (veto, rival field, 96 seeds)
Triggers per 100 hero hands: 4.13 (own bets 2.61, calls 0.96, raises 0.29, heads-up river calls 0.28). Overrides: 1.49 (bets cut or checked 1.05, calls folded 0.33, river calls 0.10, raises 0.01). Mean at triggers: own estimate 0.703, calibrated 0.551, price 0.426. Bust rate 0.563 → 0.477. Big winning hands (net ≥ half the hand-start stack): offline, the veto would change a decision in 47 of 170 (28%) of ev6's big wins (seeds 421-444; any change, including a cut bet that might still win). Big wins per 100 hero hands: 0.64 (ev6) and 0.59 (veto). First-order value of the folded calls alone on the base records: +2.8 ± 2.9 BB/100.

## Weakest parts
The rival family has the fewest rows (about 1,050 triggered decisions), and the rival-trained direction is the less calibrated one. River cells are noisy. The "nothing" and "weak pair" classes on paired or flush boards are coarse. Bet cuts are 70% of overrides, and the table cannot price them offline.
