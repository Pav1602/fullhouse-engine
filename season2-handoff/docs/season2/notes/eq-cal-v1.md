# eq_cal v1: calibrated equity at stack-committing decisions after the flop

Code `s9/eq_cal.py` (flag `eq_cal=off|veto|veto_calls|sub`, needs `--live-model`). Table `s9/eq_cal_tables.py`. Hook `s9/legacy_base.py` `rerun_postflop_with_eq` (sub only). Bundler `tools/bundle.py` (`--eqcal-table` for experiment builds). Tests `tests/test_eq_cal.py`. Generator and evidence `results/experiments/eqcal/` (`extract.py` → `fit.py` → `analyze.py`). Frozen `results/experiments/ev3/frozen/ev6q_veto[_debug]`, `ev6q_calls[_debug]` (hashes in `frozen.sha256`). Every run: subprocess bench via `forecast/bust/driver.py` (2 workers, nice 19, `PYTHONHASHSEED=0` for every arm), 400 hands, six rotations; BB/100 = score/400; interval = 95% bootstrap over seeds.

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
Each family uses the table fitted without it: `tables/eqc_noGhost_v1.py`, `tables/eqc_noHouseRef_v1.py`. Bar: no variant below −2 (point estimate). Interval = bootstrap over the 20 seeds; house and ref are paired per (seed, rotation, table).
| unit | arm − ev6 | pairs | BB/100 [95%] | bust ev6 → arm | bust diff [95%] | overrides /100 | result |
|---|---|---|---|---|---|---|---|
| ghost | veto | 120 | +5.0 [−3.9, +14.3] | 0.208 → 0.058 | −0.15 [−0.22, −0.09] | 0.45 | pass |
| ghost | veto_calls | 120 | +9.7 [−0.6, +19.4] | 0.208 → 0.108 | −0.10 [−0.18, −0.01] | 0.20 | pass |
| house+ref | veto | 240 | **−5.5 [−14.2, +2.9]** | 0.233 → 0.258 | +0.03 [−0.05, +0.10] | 0.43 | **FAIL** |
| house+ref | veto_calls | 240 | **−6.3 [−14.9, +2.1]** | 0.233 → 0.258 | +0.03 [−0.04, +0.09] | 0.09 | **FAIL** |
| ghost | veto_calls − veto | 120 | +4.7 [−8.1, +16.0] | | | | |
| house+ref | veto_calls − veto | 240 | −0.9 [−8.4, +7.6] | | | | |
By table (house+ref): reference bots −19.0 (veto) and −12.9 (veto_calls), over 120 matches each. The five house tables average about +8 (veto) and about +0.3 (veto_calls), 24 matches each. Neither interval excludes 0. veto_calls changes only 0.09 decisions per 100 hero hands here, yet moves −6.3. On this unit, then, a tiny perturbation that cascades through the stacks has noise of about ±8 BB/100. The failure is a failed bar, not a demonstrated loss. The reference-bot result is still the one to watch: the ref family had the fewest fitting rows (about 30 triggered). Resumed run: `q4_vcalls_ghost` had 106 of 120 matches stored when the machine stopped; the other 14 and all house and ref arms ran on 18 December with the same builds and `PYTHONHASHSEED=0`. A pairing bug (house and ref share seeds, so pairs keyed on seed and rotation alone collided) was fixed in `analyze.py:48`. With the fix, Q3 is unchanged (576 pairs, +6.79).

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
veto_calls (rival, 96 seeds): triggers 3.61 per 100 (bets 2.28, calls 0.75, raises 0.29, heads-up river 0.28). Overrides 0.35, all folds (calls 0.23, heads-up river calls 0.12). Bust 0.563 → 0.498. Ghost tables: triggers 1.6-1.8 per 100, overrides 0.20-0.45. House+ref: triggers 1.3-1.5, overrides 0.09-0.43.

## Decision
Q1 and Q2 pass. Q3 passes for both arms. Q4 passes on ghost and fails on house+ref for both arms (−5.5 and −6.3; intervals include 0). `ev6q_calls` was frozen under the coordinator's rule (within 2 of veto on Q3: +1.1; Q4 against veto: ghost +4.7, house+ref −0.9 [−8.4, 7.6], a tie). It changes four times fewer decisions than veto for about the same gain on the rival field. Frozen: `ev6q_veto[_debug]`, `ev6q_calls[_debug]` (all-family table). The two bundles differ only in their flag line.

## Weakest parts
The rival family has the fewest rows (about 1,050 triggered decisions), and the rival-trained direction is the less calibrated one. River cells are noisy. The "nothing" and "weak pair" classes on paired or flush boards are coarse. Bet cuts are 70% of overrides, and the table cannot price them offline.

## veto2 (18 Dec): the FACE value read by the bettor's frequency. FAILED its band bar; not frozen
Diagnosis (`results/experiments/eqcal/diag_bettor.py`, veto emulated on ev6 records): vetoed calls were right in .73 / .80 / .72 / .66 / .62 of cases for bettor post-flop bet+raise frequency <.21 / .21-.30 / .30-.40 / .40-.50 / ≥.50 (n 120 / 173 / 134 / 41 / 55). The ghost under-.21 cell (.47 right, n 19) is spread over 13 bots, mostly river weak-pair calls that resolve 0/1: noise (about 2 SE).
Build: `eq_cal=veto2` = new module `s9/eq_cal2.py` plus table `s9/eq_cal2_tables.py` (generator `fit2.py`, frequency join `bf_rows.py`). It is bundled only for that value. `s9/eq_cal.py` and its table are unchanged, and a fresh `eq_cal=veto` bundle equals frozen `ev6q_veto` byte for byte. Bands <.30 / .30-.50 / ≥.50; the pooled row until 10 actions are observed. The value is pooled cell + band shift, shrunk band → street → class → cell (K 30). Fitted top-band shift: +0.078 (all families), +0.048 without house+ref. Tests: `tests/test_eq_cal2.py` 8 pass. With a neutral table (every band = pooled), 0 of 10,405 replies differ from frozen ev6q_veto. Reliability as Q2 (`q2_rel_veto2.txt`): pass both directions (signed +0.004 / +0.027, worst band 0.064). Calls alone: the fitted shift does not transfer to the rival field (top band +0.10 fitted, −0.02 true).
First-order value (`fo.py`, ev6 records with all cards, both rules on the same decisions; BB/100 hero hands, bootstrap over matches). Ghost and house+ref: seeds 421-460. Rival: 421-516.
| unit | veto calls+raises | veto2 calls+raises | veto2 − veto | top two bands, veto2 | bet trims (both) |
|---|---|---|---|---|---|
| rival | +3.99 [2.31, 5.53] | +3.62 [2.06, 5.14] | −0.37 [−0.92, 0.19] | +0.66, +0.23 | −4.53 [−6.37, −2.84] |
| ghost | +0.13 [−1.11, 1.27] | +0.06 [−1.18, 1.21] | −0.07 [−0.37, 0.29] | +0.33, **−0.11** | −3.21 [−5.56, −1.27] |
| house+ref | +1.32 [0.58, 2.10] | +1.37 [0.66, 2.13] | +0.04 [−0.17, 0.29] | +0.36, **−0.03** | −2.27 [−3.45, −1.18] |
Trim valuation: the base bet's callers are assumed to call the smaller bet too, then showdown with no further betting, so delta = (B − b)(1 − (m+1)p). Uncalled bets: a smaller bet also wins; a check goes to showdown. This is crude (no change in fold equity), and it is negative in every unit. That fits veto_calls (no trims) − veto = +1.1 on the rival field.
Verdict: veto2's top band is still negative at the point on ghost (−0.11, 4 vetoes) and house+ref (−0.03, 7). The band bar fails. The shift learned without the test family is too small to flip those vetoes, and on the rival field it removes good vetoes. Match runs stopped (`q3v2_veto2` 94/576 matches stored, unanalysed); the ev6 base for 441-460 on ghost, house and ref is complete.
Ruling (coordinator, 18 Dec): veto2 parked, not frozen. It changes nothing measurable against veto (−0.37, −0.07, +0.04; every interval includes 0).

## Are the trims fairly valued? (`trims.py`, `trims_summary.txt`; ev6 records, no matches)
Valuation: the opponents who called the base bet are assumed to call the trimmed bet, and the hand goes to showdown with no later betting. If everyone folded to the base bet, a smaller bet is assumed to win as well (value 0). A trim to a check loses that fold and goes to showdown against everyone still in.
| unit | reply to base bet / bet as share of stack | trims | BB per trim | BB/100 |
|---|---|---|---|---|
| rival | folded, >33% | 236 | −26.1 | −4.72 |
| rival | folded, 10-33% | 308 | −6.8 | −1.60 |
| rival | called (all sizes) | 660 | +1.7 | +0.88 |
| rival | raised (all sizes) | 105 | +11.2 | +0.90 |
| no-harm | folded, >33% | 117 | −45.0 | −2.33 |
| no-harm | folded, 10-33% | 161 | −14.0 | −1.00 |
| no-harm | called + raised | 366 | +4.4 | +0.72 |
All of the "folded" loss is trims to a check (rival 254 checks, −6.32 BB/100; the 290 smaller bets are valued 0). The checks replace bets of about 0.65 pot. Most of the loss is on the river (rival −4.1 of −4.5).
Survival: hands where hero lost ≥50 BB or busted contain a trim in 21.5% (rival) and 21.7% (no-harm) of cases. Trim hands are 0.89% and 0.25% of all hands. The figures for vetoed calls are 23.3% and 15.2%. Hero's edge over the rest of the match after surviving such a hand is 34.1 BB/100 (rival) and 90.6 (no-harm), against 30.8 and 82.8 overall.
