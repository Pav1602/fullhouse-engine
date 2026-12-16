# EV engine v3: steal fix (failed), re-raising back (shipped as ev3_rr_min_ind), mirror, sticky test, squeeze (screen failed)

All runs: subprocess mode, hero id `hero`, 400 hands, all six rotations, 95% bootstrap over (table, seed) clusters, BB/100. Raw data `results/experiments/ev3/`, run ids `ev3_*`; tables `part1_table_perrank.txt`, `part2_selection.txt`, `part2_confirm.txt`, `part3_table.txt`, `part3b_table.txt`, `part4_sel_sq.txt`, `part4_sel_sqk.txt`. Tests `tests/test_ev_rungs_v3.py`: 21 passed. Flag-off equality: 0 of 10,405 recorded requests differ (ev2g flag set rebuilt from today's code, plus `ev_rr4=off`, vs `results/gate1/frozen/ev2g`; and rung-three flag set, plus `ev_squeeze=off`, plus `guard_can_raise=on,stack_from_game=on` alone, vs `frozen/ev3_rr_min_ind`).

## Part 1: why the steal does not stop
Debug build at the two mirror tables, 5 seeds (`diag_ev2g`): at hands 301-400 the steal still fires 3.35 (mirror_ev2g) and 3.04 (atlas_reraise) per 100 hands. Q believed at firing falls 0.305 -> 0.060 and 0.307 -> 0.046 (30.9 and 16.9 observations per factor by then); realised all-fold rate is 0.000 in both bands. Keys: `pf_vs_raise_{bl,nb}_{early,late}` (`s9/keymap.py:100`, filed by `s9/obs.py:179`, summed over regimes `s9/live.py:281`); Q is their product (`s9/ev_steal.py:180`).
**Cause.** The estimate does learn (Q falls to 0.05), but the value of the steal never uses it: the cell's V_cont is a fixed table taken from house and reference bots (`ev_steal.py:183`) and is positive for 71/71 firings late, so a steal "wins" even at Q near 0. The model measures folding; nothing measures what a steal actually earns at this table.
**Fix tried (`ev_steal=v2`, builds `ev3s`, `ev3s_debug`).** A per-rank record of the bot's own steals (net + blind, relative to folding); fire only if the shrinkage blend `(sum_rel + 5E)/(n + 5) > 0` (prior weight = the existing STEAL_C; `ev_steal.py:199`). Can only remove steals; empty record equals `on`.
Attempt 1 (record pooled over ranks) and attempt 2 (per rank, final):

| bar | attempt 1 | attempt 2 |
|---|---|---|
| S1 mirror_ev2g (>= +3, lower > 0) | +6.8 [1.5, 12.3] PASS | +1.7 [-2.6, 5.7] FAIL |
| S2 five crude re-raisers (>= -2) | +3.6 [1.9, 5.3] PASS | +2.0 [0.6, 3.5] PASS |
| S3a four ghosts pooled (>= -1.5) | -4.7 [-11.4, 2.0] FAIL | -1.6 [-5.6, 1.9] FAIL (by 0.1) |
| S3b house + reference (>= -1.5) | -3.5 [-7.0, -0.1] FAIL | -0.3 [-2.7, 2.2] PASS |
| shifted s=1/2/3 (>= -2), seeds 41-50 | not run | -1.8 / **-3.8** / 0.0 : s=2 FAIL |

Steal firings per 100 hero hands, hands 1-100 -> 301-400, ev2g vs attempt 2: mirror_ev2g 5.47->3.10 vs 3.93->1.62; atlas_reraise 7.15->3.65 vs 4.82->1.42; ghosts 17.3->21.2 vs 14.9->17.8; house+ref 19.0->23.4 vs 15.9->17.4. **Verdict: Part 1 fails; no further dials.** Attempt 2's bar seeds were not a clean first look (attempt 1's failure was seen on them); an exploration check on seeds 1-10 preceded it. The Part 2 builds use plain `ev2g`.

## Part 2: rung three, re-raising back (`ev_rr4`)
Trigger: preflop; our own raise re-raised by exactly one opponent, nobody else in; we may re-raise; base fold or call. Fire iff `q4*V_fold + (1-q4)*V_cont > thr` (thr 0, or the measured V_call for a base call). q4 = shrinkage `(folds + m*2)/(n + 2)` of that opponent's answers to a 4-bet that followed its own 3-bet (counted from consumed hands). V_fold, V_cont, V_call: probe/rec measurement arms `meas_probe_min`, `meas_rec` (house tables + five reference bots, seeds 1-16, `make_rr4_tables.py`), cells = Chen decile, rescaled as rung one (`s9/ev_rr4_tables.py`). Sizes over 40% of the smaller stack are all-in. c0 = 0.0121 (only AA, KK, AKs continue; `measure_c0.py`).
Selection, seeds 21-30, rule written before any arm (`part2_rule.txt`), diff vs ev2g:

| build | mirror_ev2g | crude re-raisers | worst other | mean | screen |
|---|---|---|---|---|---|
| min_ind | +46.0 | +68.2 | -0.2 (house) | 16.55 | PASS |
| x22_ind | +45.3 | +66.1 | -0.5 | 16.34 | PASS |
| min_str | +55.5 | +86.2 | -12.5 (defender_raise) | 18.09 | FAIL |
| x22_str | +51.7 | +84.8 | -22.5 (defender_call) | 14.48 | FAIL |

Structural starts fire early against defenders (who never fold). **Chosen: `ev3_rr_min_ind`** (min re-raise, indifferent start). Confirmation seeds 41-60 (build vs ev2g): mirror_ev2g +45.3 [40.8, 50.0], crude re-raisers +65.9 [59.2, 72.1] (R1 PASS); atlas_fourbet +6.5 [4.3, 8.8], defender_call 0.0, defender_raise 0.0, ghosts +2.2 [0.7, 3.7], house+ref +0.6 [-0.4, 1.7] (R2 PASS). Shifted tables (seeds 41-50, added to R2): +2.8 [0.5, 5.2], +1.3 [-1.0, 3.7], +0.5 [-1.6, 2.5] (PASS). The shifted ghosts do not raise their bluff share with s, so their re-raises are somewhat value-heavy, which should make re-raising back look worse there than against real light re-raisers.
R3: firings/100 hands by band at mirror_ev2g 3.18 / 5.16 / 6.17 / 6.66, opponent folded 0.975 when fired; atlas_fourbet 0.42 / 1.06 / 1.48 / 1.62, folded 0.867; defender tables never fired (0 of about 5,700 hands each); ghosts 0.12 -> 0.57 (folded 0.68); house 0.17 -> 0.32 (0.50). The rung rises where opponents fold and never starts where they do not.
Build: `.venv/bin/python tools/bundle.py --live-model --flags ev_reraise=v12,ev_steal=on,ev_rr4=min:ind --name ev3_rr_min_ind` (frozen copy `results/experiments/ev3/frozen/ev3_rr_min_ind`, debug twin `_debug`).

## Part 3: the mirror
`pool/scenarios/mirror_v1.json`: five copies of `ev3_rr_min_ind_debug`; hero minus control `base_flags_off` (level -14.8), seeds 1-10: atlas_fourbet +29.7 [22.7, 35.5]; defender_raise +24.8 [8.3, 43.0]; the new build itself +22.8 [14.8, 30.5]; atlas_squeeze +20.7 [12.4, 28.7]; atlas_reraise -8.4 [-11.4, -5.2]; ev2g -9.4 [-12.2, -6.2]; atlas_steal_all -10.2 [-13.0, -7.0]. Copies' decision after the hero's re-raise of their open: fold 0.28 (vs atlas_reraise) to 0.72 (vs fourbet); they re-raise back 0.68 vs atlas_reraise and 0.26 vs fourbet. Their fold rate to a re-raise-back after their own re-raise-back was not measured (no row records it). Biggest remaining hole: the four-bet habit (+29.7). Caveat: the first defender_raise arm used a wrong folder and was rerun (`BAD_m_defender_raise_load_failed.jsonl.gz` is kept, not used).

## Part 3b: sticky re-raiser (exercise of the stop-loss)
`pool/virtual/meta/sticky_reraiser`; habits measured in 24 matches (seeds 41-44): re-raises 2,255 of 2,268 first-in raises (99.4%); folded 0 of 312 re-raises-back (all calls). Five copies, seeds 41-60: new build minus ev2g **0.0 [0.0, 0.0]** (chips identical). **The rung fired 0 times** (2,129 triggers, all held by the rule: an indifferent start needs an observed fold first). Bar clause 1 (>= -3): PASS. Clause 2 (301-400 firings under a fifth of 1-100): not evaluable with zero firings; reported as **not demonstrated**. R3 therefore rests on the mirror evidence only, and the stop after firing was never exercised: no table showed the rung firing and then learning to stop. No adjustment made.

## Part 4: squeeze (`ev_squeeze`), screen failed in our pool; fails on real entries (the verdict)
Verdict (container run on real entries, `real-code-bench-2.md`, supplied by the coordinator, not run here): against rung three the tough table is +2.0 [-10.0, 14.8] for `ev4_sq` and +2.0 [-9.1, 13.5] for `ev4_sqk`; soft field +2.0 and -1.1, all intervals through zero. On the tough table only the three-player case pays (+479 and +414 chips per firing, 390 firings each); with four or more players it is about zero with huge spread. The squeeze stays in the code behind `ev_squeeze` (default off); the confirmation on seeds 81-100 was never run. Reference build without the squeeze: `ev3g` (`ev3g_debug`), flags `ev_reraise=v12,ev_steal=on,ev_rr4=min:ind,guard_can_raise=on,stack_from_game=on`, in `bots/variants/` and `results/experiments/ev3/frozen/`; 0 of 10,405 replies differ from the frozen `ev3_rr_min_ind`.
`s9/ev_squeeze.py`, trigger `keymap.sq_geometry`: one raise, at least one call, nobody re-raised, base fold or call; size 4 x the open (`next-rungs-spec.md`); Q = product over every player still in the hand (opener via `pf_own_vs_rr1`, others `pf_vs_multi_notown`), shrink weight C=2; values measured by `meas_sq_probe`/`meas_sq_rec` (`make_sq_tables.py`, Q0 = 0.6686). Start `on`: per player Q0^(1/k); `onk` (declared later at the coordinator's request): Q0^(1/2) for every k. Both builds carry `guard_can_raise=on, stack_from_game=on` (replays: these alone change 0 of 10,405 replies). Seeds 61-70 (71-80 of the `ev4_sq` run unused), vs `ev3_rr_min_ind`:

| unit | ev4_sq | ev4_sqk |
|---|---|---|
| mirror_ev2g | +19.2 [7.5, 32.7] | +10.5 [-1.7, 23.0] |
| ghosts pooled (Q1: >= +1, lower > 0) | +1.0 [-4.3, 6.7] | +2.6 [-1.3, 6.9] |
| house + reference | -0.4 [-3.5, 2.8] | +0.4 [-3.0, 3.9] |
| crude re-raisers / defender tables | 0.0 (never fires) | 0.0 |
| shifted s=1 / 2 / 3 | -0.8 / **-5.3** [-10.1, -0.6] / +1.1 | +0.1 / **-2.9** [-6.3, 0.5] / +2.6 |
| mean of unit differences | 1.66 | 1.48 |
| screen (no unit below -2) | FAIL | FAIL |

Both variants fail the fixed rule at shifted s=2, so **the rule says report and stop: no confirmation on seeds 81-100 was run, and Q1 is not met** (ghosts fail to clear zero for both). Q2 FAIL for both. Q3: the counter is above zero on mirror_ev2g, ghosts, house and shifted tables and about zero (1 firing) at defender tables; it never fires at the crude re-raiser table (a re-raiser's open is re-raised before a caller exists). Q4 PASS (0 of 10,405).
Firings by players still in the hand (k), all tables pooled; fire share = firings / triggers; net = hand chips per firing:

| k | ev4_sq: fire share, all-fold, net | ev4_sqk: fire share, all-fold, net |
|---|---|---|
| 2 | 0.234, 0.60, +113 | 0.240, 0.61, +137 |
| 3 | 0.290, 0.56, +184 | 0.204, 0.62, +290 |
| 4 | 0.397, 0.59, +98 | 0.214, 0.71, +278 |
| 5 | 0.368, 0.60, +385 | 0.183, 0.86, +753 |

`ev4_sq` fires more as players are added (0.23 to 0.37-0.40), as the coordinator expected; `ev4_sqk` does not. Net per firing is positive at every k for both and is dominated by the mirror table, so the data do not show five-way squeezes losing here. The loss is concentrated at shifted s=2, where all-fold falls to 0.34 (`ev4_sq`) and net per firing is negative.
Frozen: `results/experiments/ev3/frozen/ev4_sq/bot.py`, `ev4_sq_debug/`, `ev4_sqk/bot.py`, `ev4_sqk_debug/` (hashes in `frozen.sha256`). The container test on real entries should run both.

## What did not go as specified
Part 1 fix failed (two attempts). Mirror tables only had lineups for seeds 1-40; seeds 41+ reuse seed 1's lineup (all 40 identical). R3's stop-loss was not exercised (sticky test: zero firings). Part 3 fold rate to a re-raise-back not measured. The squeeze fails its fixed screen at shifted s=2 for both variants.
