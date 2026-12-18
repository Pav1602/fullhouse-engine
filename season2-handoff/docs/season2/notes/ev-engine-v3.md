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

## Where the two remaining mirror holes come from (measurement only)
Hero minus control `base_flags_off` on the same deals, five copies of `ev3_rr_min_ind_debug`, seeds 1-10 (60 matches), new per-hand rows (`h_*` arms, `BENCH_HAND_ROWS`; chips unchanged from the Part 3 arms), `analyze_holes.py`, `holes_table.txt`. Contribution = sum over the set of (hero net - control net on the same hand) per nominal hand = BB/100; the sets partition the hands, so they add to the level difference.

**atlas_fourbet, +29.7 [22.7, 35.5]:**

| set | hands | BB/100 | hero mean net | control, same hands | by band 1-100 / 101-200 / 201-300 / 301-400 |
|---|---|---|---|---|---|
| (a) copy's light re-raise (rung one fired), hero re-raised back | 470 | 9.7 | +424 | -70 | 16.1 / 8.7 / 7.4 / 6.5 |
| (b) copy's ordinary re-raise (rung did not fire), hero re-raised back | 436 | 12.1 | +695 | +32 | 3.6 / 15.5 / 13.3 / 15.8 |
| (c) every other hand | 18,459 | 8.0 | -8 | -18 | 4.9 / 23.9 / 4.5 / -1.5 |

Copies facing the hero's re-raise-back: (a) fold 1.000, call 0, all-in 0; (b) fold 0.828, all-in 0.170, call 0. Light re-raises sent at the hero (rung one fired), per (match, copy): 78 of 300 pairs sent any; median 5, worst 19; by band 195 / 103 / 95 / 87; in hands 301-400 median 0, worst 8; the median last firing is hand 217.
**Reading:** (a) is mostly a learning cost (halves after the first hundred hands, 16.1 to 6.5) but does not reach zero in 400 hands; (b) is a steady leak, 3.6 to 15.8, because the copies have no rule that learns to stop folding strong re-raises to a 4-bet. Chips come from the copies folding (or shoving 17%, and losing) to the 4-bet; the control hero loses -70 on the same (a) hands.

**atlas_squeeze, +20.7 [12.4, 28.7]:**

| set | hands | BB/100 | hero mean net | control, same hands | by band |
|---|---|---|---|---|---|
| (s) hero squeezed | 1,686 | 31.4 | +422 | -24 | 41.8 / 40.4 / 24.3 / 19.1 |
| (c) every other hand | 17,969 | -10.7 | -32 | -18 | -2.7 / -0.7 / -21.7 / -17.6 |

First answers to the squeeze: opener fold 0.891, raise 0.069, all-in 0.011, call 0.024; callers fold 1.000 (call 0). Hero's mean net: all fold (89.1% of squeezes) +571; opener continued (10.9%) -809. Squeezes by band 472 / 509 / 406 / 299.
**Reading:** a steady leak, not a learning cost: no copy rule answers a squeeze, so the opener keeps folding 89%; the gain per hundred hands falls from 41.8 to 19.1 as squeezes get rarer (472 to 299) and is partly paid back on other hands (-10.7); the cause of that fall was not measured.

## ev5: rung three in squeezed pots (`ev_rr4_sq`) and holding ground (`ev_hold`), seeds 101-120
Both on top of `ev3g`, default off, counters `ev4sq.*` / `hold.*` in the debug build. Builds `ev5` (both), `ev5a` (`ev_rr4_sq=on`), `ev5b` (`ev_hold=on`) and `_debug` twins, `bots/variants/` and `results/experiments/ev3/frozen/`. Code `s9/ev_rr4sq.py`, `s9/ev_hold.py`, `s9/ev_hold_tables.py`, `keymap.rr4sq_geometry` / `hold_geometry`; tests in `tests/test_ev_rungs_v3.py`. Tables `ev5_table.txt`.
**A `ev_rr4_sq`.** We opened, one or more called, one opponent re-raised, base FOLD: rung three's formula, minimum size and `ind` start, but Q = q(squeezer) x product of q(caller still in); callers' q from `pf_vs_multi_notown`; the indifference point is split over the k factors as Qstar^(1/k), so with nothing observed the rule holds. No new constant.
**B `ev_hold`.** We re-raised, the opener re-raised back, nobody else in, base FOLD: f = the opener's raise share facing a re-raise of its open (`pf_own_vs_rr1` counts, shrunk with the prior weight 2 toward the population prior's raise share); e = our class's all-in equity against the strongest f share of hands (table: 169 classes x 14 values of f, eval7, 1,500 random deals per ordered class pair, order = equity against a random hand; sampling SE at most 0.006 at f = 0.02, 0.003 at f = 0.10, 0.001 at f = 1.0; card removal in the class weights is not corrected, so error is larger for pairs at small f; checks: AA 0.854 and 72o 0.346 against a random hand); shove iff e x final pot > chips still to put in (call when the opponent is all in). No fold-equity term.

| bar | result | verdict |
|---|---|---|
| H1 squeezer's gain over base hero, five `ev5a` (reference: five `ev3g`), at most +10 | +22.8 [17.2, 28.1] -> **-5.6 [-8.5, -3.1]** | PASS |
| H2 re-raise-back hero's gain, five `ev5b`; fall >= 6, interval above 0 | +32.9 [26.4, 39.3] -> +11.5 [6.6, 16.6]; fall **21.4 [12.8, 30.6]** | PASS |
| H3 `ev5` minus `ev3g`, none below -2 | see below; crude re-raisers **-3.3 [-6.3, -0.9]** | **FAIL** |
| H4 flag off = frozen `ev3g` | 0 of 10,405 replies differ; counters above zero | PASS |

H3 per unit: ghosts +2.3 [-0.5, 5.0]; house + reference -2.0 [-4.6, 0.7] (point -1.98); mirror ev2g +5.2 [0.7, 9.2]; crude re-raisers -3.3 [-6.3, -0.9]; defender_call 0.0; defender_raise +23.8 [10.0, 40.0]; sticky 0.0; shifted s=1/2/3 (seeds 101-110) +3.5 / +9.5 / +6.6. One unit below -2, so by the rule **I stop; no rule was changed**. Added measurement (not a fix): `ev5a` alone minus `ev3g` at the crude re-raisers is 0.0 [0.0, 0.0] and `ev5b` alone is -3.3 [-6.3, -0.9], so the loss comes from `ev_hold`.
H4 counters, firings per 100 bots' hands (opponents' answers when fired): `ev4sq` at five `ev5a` copies against the crude squeezer 1.16 (all fold 0.90); `hold` at five `ev5b` copies against the crude re-raiser 1.40 (opponent folded 0.97); `ev5` hero over the H3 tables `ev4sq` 0.16 (all fold 0.63), `hold` 0.14 (re-raiser folded 0.31, called 0.45); on shifted tables 0.44 and 0.23.

## ev_hold diagnosis (D1, D2), run `h_ev5b_crude`, seeds 101-120

Command: `run_arm3.py h_ev5b_crude results/experiments/ev3/frozen/ev5b_debug develop_mirror_atlas_reraise --seeds 101-120`; table by `analyze_d1.py` (`d1_table.txt`). Per-hand rows added by `h_` arms.

| node | firings | mean f | mean real obs behind f | opponent answer (fold / call) | predicted e | realised wins when called | net per firing | BB/100 |
|---|---|---|---|---|---|---|---|---|
| (i) we re-raised an open, opener raised again | 10 | 0.167 | 12.0 | 0.10 / 0.90 | 0.558 (0.567 called) | 0 of 9 | -10,155 | -1.97 |
| (ii) re-raise-back / fourth raise | 0 | | | | | | | |
| (iii) other | 0 | | | | | | | |

(The first version of `analyze_d1.py` put all ten in (ii) because it counted our own shove as the earlier raise; the sequences printed from the per-hand rows show raise, our raise, raise, our all-in in every case.)

- Nodes (ii) and (iii) cannot fire: `keymap.hold_geometry` requires the live actions to be exactly [opponent raise, our raise, opponent raise] with nobody calling. So the premise "f is borrowed from a different node" does not hold: f comes from `pf_own_vs_rr1` (the opener's answer to a re-raise of its own open) and the firing is that same node's "raise" answer.
- n_obs behind f: 0-1 in 2 firings, 1-4 in 1, 5-19 in 4, 20+ in 3. Net relative to folding: about -9,300 to -10,200 in every band except the 20+ band's one fold (+2,165). Well-observed firings lose as heavily as thin ones.
- Opponent called all-in in 9 of 10 and we won none. If the true equity were 0.567 the chance of 0 of 9 is 0.433^9 = 0.0005. So the loss is realised equity far below e at node-matched, observed firings, not a wrong node.
- The opponent (`atlas_reraise`) is a skantbot8 build with a probe min-raise; its continuing range after a re-raise is its own equity-threshold logic, not the top-f share of hands. Its answer to a shove is an almost-always call (0.90). Both assumptions of the rule (range = strongest f share, always calls) are thus met, and equity is still far lower: the likely cause is that a range that continues over a re-raise is stronger than "the strongest f share by equity against a random hand" implies at this table (it 4-bets only hands that clear its own thresholds), i.e. the order of hands, not f.
- D2: f starts at the model's population prior raise share for `pf_own_vs_rr1|<regime>` (unknown type): 0.162 for 5-6 players, 0.131 for 3-4, 0.076 for 2 (alpha[2]/sum, `s9/ev_hold.py:78-79`); shrink weight `C_PRIOR = 2.0` (`s9/ev_tables.py:56`, imported at `s9/ev_hold.py:18`); `f = (raises + m*C)/(answers + C)` at `s9/ev_hold.py:80`.
- Verdict on the plan: the diagnosis points elsewhere (equity at matched, well-observed firings), so hold v2 was not built. ev6 and ev6b were not made.

D3 (house + reference pooled, minus `ev3g`, seeds 101-120, `analyze_d34.py`): `ev5a` -0.8 [-2.1, +0.4]; `ev5b` -1.6 [-4.1, +0.9]; `ev5` -2.0 [-4.6, +0.7].
D4 (`ev5a` minus `ev3g`): ghosts +1.1 [-0.6, +2.7]; house + reference -0.8; mirror ev2g +6.3 [+3.5, +9.2]; crude re-raisers, defender_call, defender_raise, sticky 0.0 (no firings); shifted s=1/2/3 +1.0 / +2.9 / 0.0. None below -2.

## hold v2 (`ev_hold=v2`): range = f x o, card-removal table; `ev6b`, `ev6`; seeds 121-140 (shifted 121-130)

Cause (coordinator's): f is a share of Y's opens, not of all hands. v2: x = f * o, o = Y's open-raise share from model key `pf_first_b<k>` (k = players still to act behind Y when it opened, capped at 4; `s9/ev_hold.py` `_hd_open_key`; key rule `s9/obs.py:174-178`, no regime in the key), shrunk like f (`C_PRIOR`, population prior raise share; `_hd_f`). Y opened from the big blind or key unseen: no action (`hold.no_open`). e from `s9/ev_hold_tables2.py` (`make_hold_table_v2.py`): card removal, grid 0.005 .. 1.0, SE <= 0.003. Price formula, trigger, no fold-equity term unchanged. Builds: `ev6b` = ev3g + `ev_hold=v2`; `ev6` = ev3g + `ev_rr4_sq=on` + `ev_hold=v2`; frozen with debug twins, hashes in `MANIFEST.sha256` and `frozen.sha256`.

Checks. Table vs direct eval7 (40,000 draws), 20 pairs incl. KK/QQ at 0.02/0.04, AKo at 0.03/0.10: max |diff| 0.0062, none outside 0.01 (`hold_table2_check.txt`). Flags off: pytest 30 passed (`pytest_ev6.log`), 0 of 10,405 replies differ from frozen ev3g. New tests: open key and x; with no observation at either node v2 still shoves AA, KK, QQ, JJ at the prior-only x = 0.030 in the 10,000-stack test state (price alone: pot odds of the final pot, no fold equity), nothing else.

Replay of the 10 losing firings (D1 run re-run with shadow counters, `h_ev5bs_crude`): (our / Y's cards, f, o, x, e1 -> e2): A9o/AA .258 .118 .030 .495->.278 no; 99/KK .083 .125 .010 .491->.189 no; AKo(Ks Ac)/KK .265 .180 .048 .644->.435 no; AQo/AA .162 .183(no obs) .030 .553->.366 no; TT/AA .102 .301 .031 .560->.379 no; QQ/KK .139 .237 .033 .674->.597 SHOVES; 55/AA .253 .525 .133 .489->.420 no; TT/AKs .162 .248 .040 .596->.465 SHOVES; 99 (Y folded, +2,165) .077 .416 .032 .483->.291 no; TT/KK .166 .271 .045 .598->.473 SHOVES. 7 of 10 no longer shove, 3 do and lose (all dominated or flips).

Bars (`ev6_table.txt`, `analyze_ev6.py`). H2 PASS: gain vs five ev3g 28.0 [21.3, 34.6], vs five ev6b 14.0 [8.2, 19.8], fall 14.0 [5.5, 22.5]. H3 PASS on all 10 units (ev6 - ev3g): ghosts +1.2, house+ref +0.2, mirror ev2g +1.6, crude re-raisers +0.1, defender_call 0.0, defender_raise +11.2, sticky 0.0, shifted s=1/2/3 +4.6/+3.6/+6.9. H4 PASS: hold.fired 351 (u6_ev6 hero), 287 (shifted), 1322 (copies in the fb arm); firings 0.004 to 0.13 per 100 hero hands on the house/ghost tables, 0.14-0.25 on shifted tables, 1.44 at defender_raise. Range model, pooled over all tables: 638 firings, opponent folded 136, 221 called with a showdown, realised win share 0.557 against predicted e 0.542 (v1 at the crude table: 0 of 9 against 0.567).
Matches with any time-out or error: 0 of 5,640 in the arms used (the pre-cap arms ran at 4 workers, the rest at 2).

## ev_def3: the answer to a re-raise of our open (`ev7` = v1, `ev7b` = v2)

Code `s9/ev_def3.py` (rung three, `ev_rr4`, is called from it and stays silent otherwise: `ev_rr4.py` `_EV4_CALLING`/`_EV4_LAST`), tests in `tests/test_ev_rungs_v3.py` (`test_def3_*`), analysis `results/experiments/ev3/analyze_ev7.py`, `analyze_def3_bands.py`. Builds `frozen/ev7` (v1 with cases A, B, C; the first A/B-only build is kept as `ev7_ab`), `frozen/ev7b` (v2); debug twins; hashes in `bots/variants/MANIFEST.sha256`.

**v1.** Trigger: our open (base or steal) re-raised once by Y, everyone else folded, base FOLD. x = Y's re-raise share facing one open, key `pf_vs_raise_<bl|nb>_<late|early>|<regime>` (`obs.py:174-178`; shrunk with C_PRIOR to the population prior); g = Y's fold rate to a raise back (`ev_rr4._EV4_OBS`, shrunk to `RR4C_P0` 0.2573). Case A (Y all-in or under half the effective stack behind): call iff e(x) * final > cost. Case B: all-in iff g * pot + (1 - g) * (e(x(1 - g)) * final - cost) > 0. Case C (our open re-raised, we raised back, Y raised again): x * j range, j from Y's own record of re-raising when its re-raise is raised back (`_EV4_OBS2`, same ingest as rung three's fold record, prior = model's `pf_own_vs_rr1` raise share). e from `s9/ev_hold_tables2.py` (card removal).

**Why v1 failed with depth** (`def3_bands_v1.txt`, 371 firings, seeds 141-164, called with showdown 64: realised 0.398, predicted 0.485). By the hero's depth: 40 BB or less 0.300 vs 0.389 (10 called), 40-100 BB 0.467 vs 0.468 (15), over 100 BB 0.397 vs 0.516 (39); by observations behind x: under 6 0.500 vs 0.481 (30), 6-15 0.250 vs 0.508 (18), over 15 0.375 vs 0.467 (16). Depth is the weak signal, thin evidence is not supported. The coordinator's endgame bench then showed `ev7` below `ev6` at 300 BB heads-up (-4.1 [-14, +5]).

**v2 (`ev_def3=v2`, `ev7b`).** x and j use the Wilson lower bound at z = 0.674 on the shrunk counts; g stays the shrunk mean. Case A unchanged. Case B only when the effective all-in is at most 4 times Y's raise-to. Case B2 (deeper): a value raise at rung three's size when e(cautious x) >= 0.55, whatever g is; otherwise pass to rung three and the base. Case C with the cautious x and j.

**Bars for `ev7b` (ev7b minus ev6; hero "hero"; all six rotations; 95% bootstrap over (table, seed) clusters).** Hash-seed: `hashseed_settings.txt`.
- D1 PASS. `pytest -k flag_off_answers_like_frozen_ev6` (`pytest_def3_ev7b.log`): all EV flags off + `ev_def3=off` vs frozen `ev3g`: 0 of 10,405 stored replies differ; ev6 flags + `ev_def3=off` vs frozen `ev6`: 0 of 10,405.
- D2 FAIL by the strict bar. Pooled over every `ev7b` arm (`f9_ev7b`, `f9b_ev7b`, `f9c_ev7b`, `u7_ev7b`, `us7_ev7b`, `x01_ev7b`; 6,668 firings, cases B 1,333, B2 4,669 (not scored: not all-in), A 501, C 165): called with showdown 822, realised 0.546, predicted 0.457, gap +0.088 [+0.056, +0.121] (bar: within 0.08). Bands: 40 BB or less 0.626 vs 0.453 (261 called, gap +0.174, outside); 40-100 BB 0.551 vs 0.481 (117, +0.071); over 100 BB 0.497 vs 0.454 (444, +0.043). The model understates the equity (conservative), most at the shallow end. By observations: under 6 +0.083 (97), 6-15 +0.080 (253), over 15 +0.093 (472). `def3_bands_v2.txt`.
- D3 PASS (second clause). Crude re-raise-everything hero (`bots/variants/atlas_reraise_debug`) minus `base_flags_off` at the same table, seeds 141-160, five copies of `ev6` vs five of `ev7b`: -5.6 [-9.4, -2.4] vs -4.3 [-8.2, -1.5]; fall -1.3 [-4.3, +1.9]. Both gains are below zero. Arms `d3_cr_ev6/_ev7b`, `d3_base_ev6/_ev7b`; hash-seed unset.
- D4 FAIL on one unit. Seeds 141-160 (shifted 141-150), hash-seed 0, `u7_ev7b`/`u7_ev6`/`us7_*`: ghosts +0.7 [0.0, +1.4]; house + reference -0.1 [-1.3, +1.1]; mirror ev2g +11.8 [+6.0, +17.5]; crude re-raisers +20.5 [+14.6, +26.8]; defender_call 0.0; **defender_raise -5.0 [-12.5, +2.5] (bar -2: FAIL)**; sticky 0.0; reference alone -0.1 [-6.8, +6.7] (bar -4); shifted s=1/2/3 +1.6, +3.7, -0.6. At defender_raise the rule fired 197 times (B2 94, B 86, C 17), net +573 per firing, but when answered Y raised again in 98 of 148; the value raise at rung three's size is re-raised there.
- D5 NOT MET. Forecast develop field (`pool/scenarios/forecast_ev7_v0.json`, lineups by `forecast_dev_v1`'s rule), hero `ev7b_debug` vs `ev6_debug`, seeds 141-212 (72), hash-seed unset for 141-188 and 0 for 189-212, same setting in both arms of each block: -0.5 [-4.5, +3.3] (24 seeds +2.1 [-4.8, +9.7]; 48 seeds -0.3 [-5.7, +4.7]). Bust rate 0.604 vs 0.604. Hands 1-100: +1.7 [-7.2, +8.7]; trigger hands: +1.7 [-1.5, +4.9]. The first (A/B only) `ev7` over 24 seeds was +7.9 [+1.1, +15.3], bust 0.542 vs 0.618, but its 371 firings are the version that fails at depth.
- D6 (measured by another worker, mirror bench): sparring bot +81.1 vs five `ev3g`, +61.6 vs five `ev6`, -10.0 +/- 21.6 vs five `ev7b`.
Matches with a time-out or error: 0 in every arm above. Runs interrupted by the 16 December shutdown (`u7_ev7b` onward) were re-run from scratch with the same seeds and setting.
