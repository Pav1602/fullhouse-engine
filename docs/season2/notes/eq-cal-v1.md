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

## Call side (18 Dec): `both`, `bothq`, design A. PARKED in all forms
Code: `s9/eq_cal3.py`, behind flag values that are all off by default.
- `both` and `bothq` run `veto_calls` first; `veto_tip` and `veto_tipq` (design A) run `veto` first.
- Bundled only for those values; `eq_cal.py` and its table are unchanged.
- Tables: `s9/eq_cal3_tables.py` (`results/experiments/eqcal/mix.py write`). Tests: `tests/test_eq_cal3.py`.
- Frozen for the record (`frozen.sha256`): `ev9a` = ev8d + `both` (d93394da…), `ev9b` = ev8d + `bothq` (5e4bffb0…), each with a debug twin. `ev9c` and `ev9d` were never frozen.
- Data: ev6 develop records only (rival 421-516; ghost and house+reference 421-460; 1,296 matches). No t02, t04, t07 or t10 and no sparring match.

**Scope.**
- After the flop, the base folds facing a bet, the veto did not make that fold, and the decision is not stack-risk. The rule then calls if e >= price (owed / pot after calling).
- Margin 0. It never raises and never changes a reply that is not a fold.
- **Stack-risk:** calling would take our chips in the hand past a quarter of the hand-start stack (inv0 + owed > 0.25 S0), the veto's own trigger. There the reply stays the veto's.

### 1. Static replay (`callfit.py`, `callside_replay.txt`)
Key: own-estimate band × street × size band × bettor-frequency band × heads-up/multiway. Nested shrinkage, K = 30. Cross-fit by seed parity.
Reliability: signed −.003 pooled; bands within .035 (n ≥ 50).

| unit | calls/100 | right | BB/100 [95%] | river + all-in | stack-risk would add |
|---|---|---|---|---|---|
| rival | 4.36 | .44 | +1.12 [.39, 1.89] | −0.45 [−.81, −.09] | −0.64 |
| ghost | 3.69 | .45 | +3.18 [2.03, 4.43] | +0.30 | +0.20 |
| house+ref | 1.01 | .52 | +1.92 [1.36, 2.55] | +0.02 | +1.38 |

Rival fold rates, before → after:
- flop after calling preflop: .86 → .54, but over the pot .93 → .88;
- flop after raising preflop: .76 → .49;
- turn: .79 → .60;
- river: .80 → .76.
It still folded .88 to bets over the pot, so it was dropped before any match.

### 2. Two mixture forms (`mix.py`; `mix_report_v1.json` = both, `mix_report.json` = bothq; C = 2)
Spot S, one of six: flop bet by the preflop raiser or by another player; turn after a checked or a bet flop; river after a checked or a bet turn. Size class z: at least 1/3, 2/3 or 1 pot.
- v = the field's frequency of such a first bet given the opportunity.
- f = the bettor's frequency over every opportunity in earlier hands, shrunk to v with C_PRIOR = 2.
- e_v = true equity at non-stack-risk folds facing a bet; e_a = true equity at our decisions after an opponent checked. Both are keyed on raw equity against one random hand × street × multiway, and e_v also on size band.
- For f <= v, e = e_v. Otherwise:
  - `both`: e = (v/f) e_v + (1 − v/f) e_a;
  - `bothq`: e = e_v + (1 − v/f) q (e_a − e_v), with q = (f − v)/(1 − v).
- The mixture applies only when the bet is the street's only bet or raise and reaches a third of the pot.

| f/v | n | true | signed, e_v only | signed, `both` | signed, `bothq` |
|---|---|---|---|---|---|
| ≤1 | 11,737 | .194 | +.025 | +.025 | +.025 |
| 1-1.5 | 5,411 | .230 | +.005 | +.038 | +.009 |
| 1.5-2 | 4,146 | .232 | +.001 | +.072 | +.018 |
| >2 | 7,576 | .265 | −.042 | +.074 | −.001 |

- `both` is twice too steep. `bothq` passes the check fixed in advance (±.03 in every band).
- First-order BB/100, with the river and all-in part in brackets:
  - `both`: rival +1.87 (−0.28), ghost +6.14 (+1.07), house+ref +2.74 (−0.25);
  - `bothq`: rival +3.71 (+0.09), ghost +6.45 (+1.09), house+ref +3.07 (−0.04).
- Against f = 1 in the flop-raiser spot at pot size, both forms call .485 of the folds.
- C = 5 and C = 10 were shown, not tuned.

### 3. Sparring replay (x03 against five ev8b, 20 matches; cards re-dealt from the seed, 0 mismatches; test only)
| | `both` | `bothq` |
|---|---|---|
| signed error, f/v 1-1.5 / 1.5-2 / >2 (n 70 / 73 / 358) | +.108 / +.056 / +.025 | +.081 / +.007 / −.058 |
| calls per 100 hands | 3.16 | 2.18 |
| share right | .51 | .50 |
| BB/100 (exact part) | +3.65 (−1.02) | +2.73 (−0.92) |
| fold rate to bets of 0.85 pot or more, by hundred hands (before .89, .94, .96, .96) | .61, .63, .71, .65 | .67, .83, .83, .83 |

The bench verdict was x03's gain against five copies: ev8d +22.5, ev9a +5.7, ev9b +8.8. Most of that drop came from the copies calling each other, not x03 (0.4 to 0.6 calls on x03 per 100 hands). The five-copy table has since been retired as the deciding bar.

### 4. Realised results in play (ev9b C1 arms, rival 501-548; 94 matches run, then stopped)
Method: `c1real.py` (the standard tool now) plays the C1 specs with `ev9b_debug` and records each added call. Its records reproduced the stored ev9b per-hand nets.
Net of an added call = hero's stack after the hand minus the stack at the call; folding scores 0. The first added call of a hand carries the hand.
Interval: bootstrap over (table, seed) clusters. The bar was −1.0 BB/100.

| added calls (92 clean matches, 22.6k hands, 6.1 calls/100) | n | BB/100 [95%] | BB per call |
|---|---|---|---|
| all | 1,143 | −4.2 [−11.0, +2.5] | −0.82 |
| flop | 764 | −2.2 | −0.65 |
| turn | 306 | −1.2 | −0.85 |
| river | 73 | −0.8 | −2.59 |
| f/v ≤1 | 272 | −1.0 | −0.80 |
| f/v 1-1.5 | 192 | −0.5 | −0.60 |
| f/v 1.5-2 | 164 | −1.6 | −2.25 |
| f/v >2 | 203 | +1.1 [−0.8, +3.2] | +1.19 |
| unmixed | 312 | −2.1 | −1.54 |

At 77 matches the reading was −6.6 [−13.6, +0.2], and the run was stopped there.

Tipped against static (`tipsplit.py`, re-capture `ev9bd_x`; 92 of 94 matches reproduced exactly, since rival runs with PYTHONHASHSEED unset):

| class | n | BB per call | BB/100 [95%] |
|---|---|---|---|
| static (e_v ≥ price) | 1,094 | −0.75 | −3.6 [−10.4, +3.0] |
| tipped (e_v < price ≤ e) | 71 | −2.43 | −0.75 [−1.39, −0.21] |
| static, f/v > 2 (the one cell that pays) | 154 | +1.97 | +1.32 [−0.72, +3.66] |

What happened after the call (`aftercall.py`, re-capture `ev9bd_y`; first added call per hand, n 1,165):

| outcome | share | mean BB |
|---|---|---|
| folded on a later street | .46 | −6.5 |
| showdown won | .20 | +22.9 |
| showdown lost | .26 | −13.7 |
| won, no showdown | .08 | +12.1 |
| all | 1.00 | −0.85 |

**The first-order "upper bound" on flop and turn calls had the wrong sign in play.** The replay valued a call as p × (pot + owed) − owed, where p is the call's true equity at the decision. That treats the hand as checked down from there. In play:
- after 46% of these calls the opponents bet again and hero folded, giving up its equity after putting in more chips (−6.5 BB each, 3,475 BB in all);
- the hands that reach showdown are the ones where hero kept calling. Against honest bettors those are the hands it loses (44% won at showdown).
So equity realisation after a marginal call is well below 1, and the "bound" was not a bound. Only the river and all-in part of the replay was exact, and it was about zero.

### 5. Rulings
1. The static rule was dropped before any match: it still folded .88 to bets over the pot.
2. `both` over-predicted, so the corrected form `bothq` was built. Both were frozen as ev9a and ev9b.
3. ev9b's C1 was stopped on the realised measure: −6.6 at 77 matches against a bar of −1.0.
4. Design A (call only where the frequency tips the answer) failed in the records before any build: tipped calls lose 2.43 BB each.
5. **The call defence is parked in all forms.** The code stays behind its flag values, switched off, with the tests.
6. The realised-result measure (`c1real.py`, `c1report.py`) is now the standard no-harm evidence for any rule that adds calls or bets.
7. Next idea, from the after-call table: the loss is in how the hand is played after the call, not in the call itself.

### 6. A call as a plan: the two-bet price (offline only; `twobet.py`, `twobet.json`)
**price2** = (1 − b) price + b (c1 + c2)/(P1 + 2 c2):
- c2 = the same pot-fraction bet on the next street, capped at our remaining stack;
- b = the bettor's frequency of betting again on the next street after being called, counted from earlier hands and shrunk to the field rate (.67 rival, .62 pressure table) with weight 2.

A call "covers" when e ≥ price2. Only flop and turn calls are split, the first added call of each hand.

Sources: neither record set held full hand logs, so both were re-played deterministically with hand capture:
- rival: `c1real.py --save-hands`, `results/runs/ev8_rival_ev9bd_z`, 94 matches;
- operator's pressure table, ev9b vs adaptive x03, seeds 1401-1420 × 6 rotations: `pressrep.py`, `results/experiments/eqcal/press/`. All 120 matches reproduced the operator's per-hand stacks.

BB per call [95%], with the share followed by a later fold in brackets:

| split | rival | x03 seat (pressure) | other seats (pressure) |
|---|---|---|---|
| covers | n 528: +0.55 [−1.31, 2.55] (.42) | n 294: +3.22 [1.44, 5.01] (.27) | n 521: −1.49 [−3.08, 0.16] |
| not | n 564: −1.93 [−3.45, −0.34] (.56) | n 210: +0.68 [−0.88, 2.30] (.42) | n 544: −3.69 |
| static, covers | n 527: +0.48 | n 293: +3.20 | n 520: −1.48 |
| f/v > 2, covers | n 85: +3.56 [−2.6, 10.7] | n 92: +4.26 [1.61, 7.00] | n 114: +0.65 |

The reading fixed in advance required the "covers" group not to be negative on rival with at least 100 calls, and to be positive against the x03 seat. **Both conditions are met.**
Caveat: against the other four bots at the pressure table, "covers" is still −1.49 per call.
Not built; that waits for the coordinator.

### 7. `ev9e` = ev8b + `eq_cal=veto_plan` (the plan rule). Frozen; P1 passed on replication; P2 FAILED; REJECTED
**Rule** (`s9/eq_cal3.py`, value `veto_plan`): everything `veto` does, then at every non-stack-risk base fold facing a bet after the flop:
- e comes from the corrected mixture (`bothq`);
- on the flop and turn, call when e ≥ price2;
- on the river, call when e ≥ price.

b is the bettor's re-bet rate after being called (`eqc3_rebet_hand`), shrunk with weight 2 to the field rate `EQC3_REBET` = .641 (develop records, 18,493 chances).

Hashes: ev9e f460c175…, ev9e_debug 1b5005bf….
Checks: zeroed tables answer like frozen ev8b (0 of 10,405 differing); 14 tests pass; the validator passes.
Calls added per 100 hands on develop records (`mix.py plan`, `plan_calls.json`): rival 2.56, ghost 2.74, house+ref 0.84 (`bothq`: 4.84, 4.34, 1.50).
Fix made on the way: `mix.py` now names the `bothq` mixture explicitly. The module's default had become the plain form when the values split; `mix_report.json` was produced before that and is unaffected.

**P1** (bars fixed in advance; `pressrep.py`, `p1.sh`, `p1report.py`, `p1.json`):
- Set-up: the operator's x03p set-up, seeds 1401-1420 × 6 rotations, 2 matches at once, outputs in `results/experiments/eqcal/press/`.
- Lines-only arm: uses `press/x03_lines_instr`, the lines-only variant plus the adaptive copy's stderr fire line. Its play is unchanged: ev8b_debug against it reproduced the operator's lines-only records in 120 of 120 matches.
- Line attribution: reproduces item1's ev9b figure (3.14) exactly.

| | adaptive x03 | lines-only x03 |
|---|---|---|
| (a) added calls against x03, BB/100 [95%] | +3.89 [2.58, 5.10] (n 355, +3.16 per call) | +1.85 [0.50, 3.33] (n 304, +1.88 per call) |
| (b) chips of x03's four postflop lines from the hero seat, per 100 hero hands: ev9e / ev8b | −0.76 / 7.40, pass | 2.77 / 4.24, **fail** (bar ≤ 2.12) |
| (c) damage D ± half-width, ev9e (ev8b) | 15.3 ± 12.4 (19.6) | 3.2 ± 18.3 (9.7) |
| hero BB/100; busts of 120 | +19.0; 66 | +31.1; 52 |

- Against base-only x03, ev9e scores +34.3 BB/100 (ev8b +39.5).
- Added calls against the other four bots are about zero: +0.08 and +3.96 BB/100.

Stopped after the failed bar, as ruled. No P2 or P3.

**P1 replication** (seeds 1421-1440; `p1rep.sh`, `p1rep_report.py`, `p1rep.json`): **passed**, both bars in both arms.

| | adaptive x03 | lines-only x03 |
|---|---|---|
| (a) added calls against x03, BB/100 [95%] | +3.29 [1.77, 4.98] (n 292, +3.41 per call) | +2.78 [0.24, 5.05] (n 276, +2.85 per call) |
| (b) four postflop lines from hero: ev9e / ev8b | 1.72 / 8.22 | 2.11 / 5.79 |
| hero BB/100: ev9e / ev8b | 25.3 / 23.8 | 34.1 / 31.6 |

Pooled over 40 seeds:
- added calls against x03: +3.58 [2.55, 4.62] adaptive, +2.30 [0.83, 3.67] lines-only;
- lines from hero, ev9e / ev8b: 0.51 / 7.81 adaptive, 2.45 / 4.98 lines-only.

Where the chips go, 40 seeds (`pool40.py`, `pool40.json`). ev9e − ev8b, BB/100 ± 95% half-width:

| | adaptive | lines-only |
|---|---|---|
| hero | +0.3 ± 5.9 | +1.9 ± 7.9 |
| x03 | −3.0 ± 3.5 | −0.3 ± 3.3 |
| four rivals | +2.6 ± 6.3 | −1.6 ± 7.5 |
| hands with no added call, x03 acted | +6.3 ± 3.9 | −1.1 ± 3.8 |
| hands with no added call, x03 did not act | +1.8 ± 9.8 | +6.1 ± 10.5 |

In the hands where ev9e called, ev8b's same hand numbers were left out. Decks are seeded by hand number; counting them would charge ev8b's fold losses to the comparison.

**P2** (`p2.sh`, `p2_watch.sh`; ev9e_debug via `c1real.py --save-hands`, records `results/runs/ev8_<field>_ev9ed`):
- Seeds and hash seed: rival 501-548 with PYTHONHASHSEED unset, ghost4 and house5ref 501-520 with 0, as the stored ev8b arms.
- Load: 6 matches at once, dropped to 4 by the watchdog when load reached 27.7.
- A resumed rival run wrote 182 matches twice, identically. `c1report.py` now counts a match once.
- Paired with `analyze_ev8.py FIELD ev8b ev9ed`. Its `--seeds` option is in the docstring only; passing it crashes. The clusters intersect anyway.

| unit | realised added calls, BB/100 [95%] (n, per call) | ev9e − ev8b, BB/100 [95%] | bust rate, ev9e / ev8b |
|---|---|---|---|
| rival 501-548 | +0.06 [−2.68, 2.95] (1,849, +0.02) | −1.1 [−5.3, 3.1] | .510 / .506 |
| ghost 501-520 | +4.93 [3.23, 6.76] (4,211, +1.93) | +2.8 [−0.3, 6.0] | .127 / .121 |
| house+ref 501-520 | −1.06 [−1.96, −0.16] (2,082, −1.26) | −1.8 [−4.0, 0.4] | .119 / .121 |

**P2 FAILED** on the realised bar for house+ref (−1.06 against −1.0). The match-level bars pass on all three. Stopped after the failed bar, as ruled. No P3.

**Ruling (18 Dec): `ev9e` rejected.** It fails P2 as fixed: house+ref realised −1.06 against −1.0, with the interval clear of zero. No replication. The call side is closed for this round. `ev9e` stays frozen for the record; the value `veto_plan` stays in the code, off. No P3.

In plain terms:
- The per-call measures passed at the sparring table. The added calls against x03 made +3.58 and +2.30 BB/100 over 40 seeds, and x03's lines from the hero seat fell.
- The match-level gain for our own seat was not shown: +0.3 ± 5.9 and +1.9 ± 7.9 at the sparring table.
- On the develop units the match-level differences are a wash: −1.1, +2.8, −1.8.
- What x03 lost (about 3 BB/100, adaptive) went mostly to the four rivals, not to us.

**Close-out diagnostic: which bettors these calls lose to** (`bettorsplit.py`, `bettorsplit.json`; P2 records, no new matches).
- How it was built:
  - The bettor is the last seat to bet or raise on the call's street before hero's call.
  - Each bettor is named by its bot folder, with seat-copy suffixes removed.
  - Net is per hand, with the first added call carrying the hand.
  - Static means e_v ≥ price, the one-bet price `eqc3.price_milli`. Tipped means e_v < price.
- Every bettor was resolved, in 720 house+ref matches and 480 ghost matches.
- This is a lead for later, not a rule.

| unit / bettor | n | BB per call | total BB |
|---|---|---|---|
| house+ref, all | 2,082 | −1.26 | −2,623 |
| — static / tipped | 2,049 / 33 | −1.22 / −3.51 | −2,507 / −116 |
| `aggressor` (reference) | 206 | **+9.44** | +1,945 |
| `nlhe6-aggressive-e0` | 93 | +2.63 | +245 |
| `nlhe6-tight-e1` | 291 | **−4.47** | −1,302 |
| `nlhe6-neutral-e1` | 481 | −1.83 | −878 |
| `nlhe6-aggressive-e1` | 386 | −2.19 | −845 |
| `nlhe6-loose-e1` | 307 | −2.60 | −799 |
| `nlhe6-tight-e0` / `-loose-e0` / `-neutral-e0` | 126 / 78 / 103 | −2.82 / −3.57 / −2.60 | −355 / −278 / −268 |
| ghost, all (106 bettor bots) | 4,211 | +1.93 | +8,123 |
| — static / tipped | 4,159 / 52 | +1.97 / −1.69 | +8,211 / −88 |
| ghost, worst bettor `g_73b5f367` | 105 | −3.72 | −391 |
| ghost, best bettors `g_fa8ff3f0` / `g_e6c321ed` | 384 / 524 | +4.64 / +2.59 | +1,782 / +1,355 |

What the diagnostic shows:
- Almost all of ev9e's added calls are static: e_v alone clears the one-bet price. Tipped calls are rare (33 and 52) and lose on both units.
- On house+ref, every house family loses money to these calls. The reference `aggressor` alone pays, at +9.4 BB per call.
- The tight house bettors are the most costly per call; their bets are value-heavy.
- The ghost field pays on average, but about a dozen ghost bots make the calls lose.
- The lead: a per-bettor tightness read, not the field-level frequency.

