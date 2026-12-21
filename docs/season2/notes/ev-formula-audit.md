# EV formula audit (16 December 2026)

The largest error is in the rule that earns most: rung one's value table does not reproduce the rows it was built from. Eight errors are certain from the code and stored data; four modelling choices need a test. This is offline re-analysis of stored runs: nothing ran in the sandbox, no bot code changed. (That describes the audit; the corrections built from it on 16 to 18 December, their tests, the squeeze defence v2 and a stack-depth split are the last four sections.) Scripts: `.venv/bin/python results/experiments/ev_audit/<name>.py` from `season2-handoff`. `s9/obs.py` and `s9/live.py` were being edited meanwhile; line numbers are today's.

q is the estimated fold probability, W the pot minus our bet, cost the chips we add, break-even the fold rate where a rule is indifferent. House is the five develop tables, reference the five organiser bots.

## What each formula assumes

Every rule has one form: value = P x V_fold + (1 - P) x V_cont, fired when it beats 0 (base fold) or the value of the base's call. Both values come from tables by hand decile, rescaled by W and cost. P is a fold share from the opponent's own record, shrunk to a prior: the opener's `pf_own_vs_rr1` for `ev_reraise` (prior 0.647, weight 2), a product over the players behind for `ev_steal` (population prior, weight 5), the re-raiser's answers when raised again for `ev_rr4` (prior at the break-even).

## Findings, ranked by expected chips

| # | Class | Rule and where | Direction, rough size | Corrected formula | Cheapest test |
|---|---|---|---|---|---|
| 1 | A | `ev_reraise` values and fold baseline. `ev11/make_tables.py:71,82-87`; `ev2/make_tables12.py:22-25,33-38`; `s9/ev_engine.py:128,249-255` | Bar 0.04 to 0.19 too high in fold rate: under-fires against openers who fold between the two bars. Replay: +6.2 BB/100 house, -4.5 reference | V_fold = L x W, L = 1.00 big blind, 0.90 small blind, 0.83 button, 0.77 cutoff, 0.62 earlier. V_cont = -blind + k x cost, k averaged over populations after dividing by cost. Base-fold threshold = -blind | `rung_one_replay.py` (done, not held out); then a paired sandbox run against v12 on the v1.1 T1 and T3 tables and reference |
| 2 | B | `ev_reraise` prior. `s9/ev_engine.py:21-23,149`; `s9/ev_tables12.py:55` | Replay: +2.4 house, +0.8 reference alone; with finding 1, +8.1 and -2.8 | Prior mean = (folds of the table's other openers + 0.647 x 2) / (their answers + 2) | Same replay (done); the same paired run with a mixed table added |
| 3 | A | `ev_steal` table cells. `s9/ev_steal_tables.py:4,5,26,45,49`; `s9/ev_steal.py:194-195`; `ev2/make_steal_tables.py:48-62` | Never stops in four losing cells: -3.0 BB/100 in hands 301-400 at the two mirror tables (`develop_mirror_ev2g`, `develop_mirror_atlas_reraise`), where nobody folds to them; none expected at house | Reference V_cont pooled to the seat; house cells shrunk to the seat mean by their standard error | Rebuild; rerun v3 Part 1 (`diag_ev2g`, seeds 1-5): late steals in (3,3), (2,5), (6,5) should stop |
| 4 | B | Value of the continue branch, all rules. `s9/live.py:294`; `s9/ev_engine.py:255`; `s9/ev_steal.py:194`; `s9/ev_rr4.py:196` | Would stop cell (2,1) of finding 3 and may explain the defender_raise losses; not sized | Value = q_fold x V_fold + q_call x V_called + q_raise x V_raised | Offline: predict each table's stored V_cont from its opponents' call share; then rerun Part 1 |
| 5 | A | `ev_rr4` V_cont. `ev3/make_rr4_tables.py:66-73,76-77`; `s9/ev_rr4.py:115` | Break-even 0.52 against 0.42 measured at house: under-fires. Estimate +0.5 to +2 BB/100 at house, not measured | V_cont = k x cost, k = mean of the per-population loss per chip (-0.81) | Rebuild; rerun the Part 2 confirmation, seeds 41-60 |
| 6 | A | `ev_steal`: both blinds share one key. `s9/obs.py:182-185`; `s9/keymap.py:99-100` | Q from the small blind 0.05 to 0.15 too high. No decision flips at house; over-steals against a big blind that defends wide, not sized | Small-blind and big-blind answers in separate keys | Re-key stored hands and count flipped decisions; then the blind_caller table |
| 7 | A | `ev_rr4` all-in cost. `s9/ev_rr4.py:160-165`; `s9/ev_rr4sq.py:66-69` | Bar near 0.93 where about 0.35 is right, on the 5.9% of triggers that are forced all-in against a shorter stack. Estimate at most +0.5 BB/100 | cost = min(our total, their total) - bet; V_cont = e x (pot + their call) - (1 - e) x cost, e the equity when called | Re-score the 1,586 stored rows |
| 8 | A | `pf_own_vs_rr1` pools raise levels. `s9/obs.py:186-188,81-82`; read at `s9/keymap.py:48,192`, `s9/ev_hold.py:127` | Rung one over-fires against players who re-raise light and fold to a re-raise back; not sized | Key by the level of the player's own raise: open, re-raise, later | Replay stored hands through `obs.py` with the split; count rung-one decisions that change |
| 9 | B | `ev_rr4` start. `s9/ev_rr4.py:177-183,193-198` | Fires on 4 to 12% of house triggers | Start from a record pooled over the table, or require two answers | Sticky re-raiser and mixed tables (v3 Part 3b) |
| 10 | A | `ev_squeeze` (off). `ev3/make_sq_tables.py:66-73,76-77`; `s9/keymap.py:192` | Bar 0.67 against 0.49 measured (under-fires); callers' fold rate up to 0.18 too high (over-fires) | Per-chip values, house only until reference has rows; callers in their own key | Rebuild; rerun the Part 4 screen |
| 11 | A | `ev_rr4_sq` (off). `s9/ev_rr4sq.py:84-88,100-102` | Fires with no answer from the squeezer; not sized | Squeezer's start = Qstar / product of the callers' q; hold until the squeezer has an answer | Unit test on a crafted state |
| 12 | B | `ev_reraise` table rows. `ev11/make_tables.py:19-30` | Small; sign differs by seat | Keep rows where the base folds or calls | Rebuild from the probe rows and compare cells |

## A. Certain from the code and data

**1. Rung one's table does not reproduce its own rows.** V_fold is the house mean (reference never folds), but `ref_win` averages house and reference pots equally, and reference bots open to 5.8 big blinds against the house's 2.6. On the 147,373 house rows behind the table, the formula returns 62 to 73% of the measured V_fold (big blind: 179 against 291). V_cont is whole-hand net, so it carries the posted blind, yet it is scaled through zero by cost and averaged over populations whose cost differs threefold. A base fold is compared with 0, though folding a blind costs the blind. Break-even at house sizes, formula against measured: big blind 0.61 and 0.42, small blind 0.59 and 0.46, button 0.56 and 0.44, cutoff 0.51 and 0.43 (`rung_one_table_vs_source.py`).

The replay fits corrected constants on the P1 and R1 probe rows and re-scores the separate `ev11/rec_dev` and `rec_ref` runs (seeds 1-10), showing a rule an opener's answer only when it fires. It puts the current rule 11.4 BB/100 below the crude probe (measured: 14.3, `ev-engine-v1.1.md:20`). The reference loss is the prior clearing the lower bar once per opener that never folds. Same opponents as the fit: not held out.

**3. Five steal cells have V_cont above zero, so the rule fires at any Q.** All 120 steals after hand 300 at the two mirror tables came from cells (decile, players behind) (3,3), (2,1), (1,1), (6,5), (2,5). Four lost 200 to 250 chips each time; (1,1) won 132 (`steal_late_cells.py`). Three are noise: 93 +/- 163, 103 +/- 189, 21 +/- 108, the reference half resting on 23 to 55 rows (`steal_cell_se.py`). (2,1) is positive because house players call (finding 4).

**5.** V_cont averages the two populations equally while `ref_cost` is weighted by rows, 92% house. The table loses 1.04 to 1.29 chips per chip added in deciles 3 to 10. Measured: 0.75 house, 0.88 reference (`rr4_by_population.py`). House re-raisers fold 0.48 to 0.55 by table; three of five tables sit between the two bars.

**6.** A player's small-blind and big-blind answers share one key, yet at house the small blind folds 0.89 and the big blind 0.68 (`steal_independence.py`). From the small blind, predicted against realised all-fold at the five house tables: 0.67 to 0.84 against 0.55 to 0.79 (`steal_q_by_rank.py`).

**7.** Above 40% of the smaller stack the raise becomes our whole stack and cost is our stack, also when the opponent is shorter (1,586 of 2,244 all-in triggers, `rr4_allin_share.py`). Example: we hold 14,054, the opponent 2,707, pot 1,199: break-even 0.93; with the opponent's stack as cost and one-third equity when called, 0.35.

**8.** The key counts every answer of a player whose last raise was raised again: an open re-raised, a re-raise raised back, or two raises. `s9/ev_engine.py:21-22` reads it as the answer to a re-raise of an open. Each re-raise back by rung three adds an answer (fold 0.975 at the mirror table, `ev-engine-v3.md:33`) to the record rung one reads.

**10.** Half of every squeeze V_cont is the mean of ten reference rows over a `ref_cost` of about 970 (`rr4_groups_and_squeeze.py`). Callers are read from `pf_vs_multi_notown` (`s9/obs.py:189-190`), which mostly counts players with no chips in: house fold 0.96 for those, 0.78 for callers (`squeeze_roles.py`).

**11.** The indifference point is split evenly, m = Qstar^(1/k), and the hold applies only when nobody has an answer on record (`s9/ev_rr4sq.py:8,101`). With Qstar 0.54 and one caller the squeezer starts at 0.74; a caller with ten cold folds reads 0.96, Q is 0.71, and the rule fires with no answer from the squeezer.

## B. Need a test

**2.** 0.647 is the table's mean break-even, not a fold rate, and nothing is pooled. House openers are alike: fold 0.84, spread across opener-matches 0.067 against 0.056 expected from sampling (`rung_one_opener_homogeneity.py`). Yet 3.7 opportunities per 100 hands are held with an estimate under 0.7 (`rung_one_held_rows.py`).

**4. The continue branch is valued from a fixed table, but its value is set by whether the opponent calls or raises.** That split is counted per opponent and never read. Steal, house: re-raised -245 in deciles 2 to 10, called -23 (`steal_continue_split.py`). `ev_rr4`: a shove costs 1.00 per chip in both populations, a call 0.31 and 0.40; the gap between the house and reference V_cont is the share of calls, 37% against 20% (`rr4_by_population.py`).

**9.** With the prior at the break-even, `(folds + 2m)/(n + 2) > m` reduces to `folds/n > m`: the weight does nothing, one fold turns the rule on, one call turns it off, and with no answer it never fires. The crude probe earns +162 chips a trigger at house and -1,472 at reference, so holding is defensible.

**12.** The rows include hands the base raises (9%), which the rule never touches. Their loss per chip when the opener continues is 0.35 against 0.89 for called hands in the big blind, but 1.49 against 0.93 in the small blind (`rung_one_by_base_action.py`).

## C. Checked and sound

- Steal product (`s9/ev_steal.py:178-181`): at house the big blind folds 0.683 after a fold and 0.684 after a call; the product of seat rates is within 0.005 of the all-fold share. At reference it is 0.01 to 0.04 low, the safe side (`steal_independence.py`).
- Steal and `ev_rr4` V_fold are measured relative to folding (`ev2/make_steal_tables.py:37`; `ev3/make_rr4_tables.py:33-34`).
- `ev_rr4`: the record counts the right node, each hand once (`s9/ev_rr4.py:64-66,80`); in the structural start C0 and r are both shares of all hands (`ev3/measure_c0.py:53-59`; `s9/ev_rr4.py:185-191`), unlike `ev_hold`.
- V_call shares the baseline of the value it is compared with (`s9/ev_engine.py:250-255`).
- Probes act at every trigger: no selection by our own choice (`s9/ev_engine.py:204-205`; `s9/ev_rr4.py:145-147`; `s9/ev_squeeze.py:82-83`). No observation is counted twice (`s9/live.py:290-295`; `s9/obs.py:33`).
- Guards: opener all-in or under 6 big blinds (`s9/ev_engine.py:209,224`); two raises never trigger rung one (`s9/keymap.py:33-35`). Rung one ignores an all-in player behind the hero; rare.

Not checked: `ev_sp`, the `ev_hold` equity tables, chip scaling under `fmt_from_game`, the tracker.

## Corrections (built and tested 16 to 18 December 2026)

Each certain finding was built behind a flag, frozen with a debug twin (`results/experiments/ev3/frozen/`, `frozen.sha256`) and tested against frozen `ev3g`: same decks, six rotations, clusters of (table, seed), 10,000 bootstrap draws, bars fixed beforehand, in the subprocess bench (nothing in the Docker sandbox). **The rung-one correction is real, about +4 BB/100 in the hands rung one decides on the ghost, house and first-step shifted tables, but only C1 and C5's counters pass. C2, C3 and C4 fail: neither `ev4` nor `ev4p` is cleared to replace `ev3g`. Of the two, carry `ev4p` forward.**

| Flag | Findings | Code | Build |
|---|---|---|---|
| `ev_reraise=v13` | 1; 8 (level keys under new names, `pf_own_vs_rr1` untouched) | `s9/ev_engine.py:152,235`; `s9/ev_tables13.py`; `s9/lv_keys.py` | `ev4a` |
| `ev_reraise=v13p` | 1, 8 and 2 (prior pooled over the table's other players) | `s9/ev_engine.py:156,290` | `ev4p` = `ev4` with v13p |
| `ev_steal=v3` | 3, 6 | `s9/ev_steal.py:152`; `s9/ev_steal_tables3.py` | `ev4b` |
| `ev_rr4=min:ind:c` | 5, 7 | `s9/ev_rr4.py:67,195,218`; `s9/ev_rr4_tables2.py` | `ev4c` |
| all three | | `tools/bundle.py:206-209` | `ev4` |
| `ev_rr4_sq=v2` | 10, 11 | `s9/ev_rr4sq.py:119`; `s9/sq_pop.py` | `ev5a2` = `ev3g` + v2 |

Finding 4 was sized offline only (below). `ev_hold` was not touched.

| Bar | Result, BB/100 [95%] | |
|---|---|---|
| C1 flags off: no reply differs from `ev3g` | 0 of 10,405 in each of three comparisons | pass |
| C2 shifted step 1 at least +3, interval above zero | `ev4` +3.7 [-2.8, 10.4]; `ev4p` -2.1 [-8.9, 4.9] (40 clusters) | fail |
| C3 no harm | `ev4`: reference alone -4.9 (bar -4). `ev4p`: five-of-us mirror -2.1 (bar -2). Every other cell passes | fail |
| C4 steals in hands 301-400 at most half, total not below -1 | five `ev2g`: 3.36 to 1.85 per 100 hands, ratio 0.55, total -6.5 [-15.0, 2.0]; crude re-raisers: ratio 1.30, total +8.8 [4.7, 13.1] | fail |
| C5 every corrected rule's counter above zero on every family | yes for `ev4` and `ev4p` (`ev4_table.txt`, section C5) | pass |

Build minus `ev3g`, with the part from hands where rung one decides (`decompose.py`: an exact split by kind of hand):

| Tables (clusters) | `ev4` | rung-one part | `ev4p` | rung-one part |
|---|---|---|---|---|
| ghost, step 0 (80) | +3.2 [-1.6, 7.8] | +3.8 [1.6, 6.2] | +3.0 [-1.4, 7.5] | +3.9 [1.6, 6.3] |
| shifted step 1 (40) | +3.7 [-2.8, 10.4] | +3.9 [1.0, 6.7] | -2.1 [-8.9, 4.9] | +2.6 [-0.3, 5.5] |
| shifted step 2 (40) | +1.9 [-4.8, 8.7] | -0.7 [-3.0, 1.6] | +3.6 [-3.5, 10.8] | +0.1 [-2.5, 2.7] |
| shifted step 3 (40) | -0.7 [-6.6, 5.4] | +1.3 [-0.6, 3.5] | +1.3 [-3.8, 6.3] | +0.8 [-1.3, 2.8] |
| house (100) | +4.7 [0.3, 9.2] | +5.3 [2.4, 8.2] | +4.6 [0.1, 9.2] | +4.1 [1.0, 7.3] |
| reference (20) | -4.9 [-13.5, 3.7] | -4.5 [-7.0, -2.1] | -1.2 [-9.3, 6.6] | -2.3 [-4.5, -0.1] |
| house + reference (120) | +3.1 [-0.9, 7.2] | | +3.7 [-0.3, 7.7] | |
| mirror, five of us (20) | -1.0 [-6.0, 3.7] | +1.3 [-1.6, 4.1] | -2.1 [-8.6, 4.4] | +1.9 [-0.7, 4.7] |
| mirror, crude re-raisers (20) | +8.9 [4.1, 13.9] | +2.3 [-0.4, 5.2] | +9.5 [4.1, 15.4] | +3.0 [0.3, 6.0] |
| mirror, defender call (20) | +7.5 [0.0, 15.0] | +5.6 [-0.8, 11.7] | +10.0 [0.0, 18.8] | +6.8 [-0.1, 13.9] |
| mirror, defender raise (20) | -1.2 [-5.0, 2.5] | -2.8 [-5.2, -0.6] | -1.2 [-5.0, 2.5] | -2.7 [-4.7, -0.6] |
| mirror, sticky re-raiser (20) | +2.5 [-12.5, 15.0] | +4.5 [-2.9, 12.5] | +2.5 [-12.5, 15.0] | +5.0 [-2.5, 13.1] |
| all of the above (420) | +2.8 [0.7, 4.8] | | +2.8 [0.7, 4.8] | |

**Reading.** Half of all hands are touched by no correction and carry a standard error near 3, so C2's interval spans zero while the rung-one part is clear of it. The corrections do not explain the loss on a changed field: `ev3g` makes 63.8 on ghost tables and 43.3, 22.3, 15.8 at shifted steps 1 to 3 (seeds 701-710); the corrected rung one gives back about 4 at step 1 and nothing measurable later. On the reference table v13 does harm: those openers never fold to a minimum re-raise (0 of 1,179 fit rows) and the lower bar buys more losing probes at the 0.647 prior (226 firings against 90). The pooled prior of `ev4p` cuts that to 140 (`ev4p` minus `ev4` there +3.7 [0.8, 7.2]) at no cost over all 420 clusters (0.0 [-1.3, 1.3]). Each mirror bar rests on 20 clusters, standard error 4 to 5.

**Steal v3** does not do what finding 3 asked. Against five `ev2g` the late steals fall to 0.55 of `ev3g`'s, not half, and the total reads negative; against the crude re-raisers it steals more and gains. Weighted over all 420 clusters the steal hands of `ev4` add about +0.2.

**Each correction alone**, minus `ev3g` (ghost and house seeds 701-710, reference 701-720): total, then the part from the hands that correction decides.

| Build | ghost (40) | house (50) | reference (20) |
|---|---|---|---|
| `ev4a` v13 | +4.2 [-1.2, 9.5]; +2.7 [-0.1, 5.6] | +1.6 [-3.6, 7.2]; +2.7 [-0.8, 6.4] | -0.6 [-8.5, 7.8]; -1.8 [-3.8, 0.2] |
| `ev4b` steal v3 | -0.4 [-5.2, 4.4]; +0.4 [-1.5, 2.2] | -3.0 [-7.5, 1.3]; -1.5 [-3.3, 0.3] | -2.9 [-10.6, 4.9]; -1.1 [-4.5, 2.3] |
| `ev4c` `:c` | +0.8 [-0.6, 1.9]; +0.1 [-0.2, 0.4] | -0.2 [-1.6, 1.2]; +0.1 [-0.2, 0.4] | +7.2 [0.9, 14.7]; +0.9 [-0.1, 1.9] |

v13 carries the gain. Steal v3 alone reads zero to slightly negative. Of `:c`'s +7.2 on the reference table only +0.9 sits in the hands it decides; the rest is later hands of matches whose stacks changed. Untested next candidate: v13p and `:c` without steal v3.

**Which build.** My rule written before the data (pooled `ev4p` minus `ev4` over the shifted, ghost and reference tables) gave -0.1 [-2.2, 1.8], so `ev4`. The rule was badly made: 200 clusters where the builds cannot differ swamped 20 where they do. The deviation was recorded before the remaining arms ran (`results/experiments/ev4/choice_rule.txt`). Both builds fail one C3 cell and tie pooled, so the pick rests on the mechanism: `ev4p`.

**Finding 4 (do not build).** A third outcome predicts the stored continue value no better (RMS error by table 0.115 against 0.111 with two) and is worth -0.02 (house) and 0.00 (reference) BB/100 with the true frequencies known, +1.45 and -1.79 while learning (`results/experiments/ev4/finding4_sizing.txt`).

## Squeeze defence v2 (`ev5a2`)

The squeezer's start is 1 - C0/x from its own squeeze share x, callers are read from their own key, and nothing fires when x is at or below C0 (model in the docstring of `s9/ev_rr4sq.py`). Paired with `ev3g`, seeds 701-720 (shifted 701-710).

| Bar | Result, BB/100 [95%] | |
|---|---|---|
| Crude squeezer's gain over the base hero at most +10 | +17.5 [11.6, 23.0] against five `ev3g`; -5.3 [-8.1, -2.7] against five `ev5a2` (20 clusters each) | pass |
| Not below -2 against `ev3g` | ghost +0.6 [-0.6, 1.9] (80); house + reference -0.3 [-1.0, 0.4] (120); shifted +1.9 [0.1, 3.7] (120) | pass |
| Fires at most a quarter as often as v1 on ghost tables | 135 fires on 500 triggers against 324 on 500: ratio 0.39 | fail |

v1's count is the stored arm `results/experiments/ev3/runs/d_ev5a.jsonl.gz` (seeds 101-120), not re-run: with the same number of triggers v1 would have to fire on more than every trigger for the ratio to reach 0.25. Each fire's value over folding:

| Tables | v2 fires of triggers | chips per fire (SE) | BB/100 | v1 fires of triggers | chips per fire (SE) | BB/100 |
|---|---|---|---|---|---|---|
| ghost | 135 of 500 | +610 (160) | +0.43 | 324 of 500 | +336 (130) | +0.57 |
| five house | 78 of 325 | +357 (186) | +0.12 | 211 of 293 | +87 (139) | +0.08 |
| shifted | 637 of 1,692 | +367 (88) | +0.81 | not run | | |

v2 fires a third to two fifths as often as v1 and earns about as much in total where both were measured (the differences are inside their errors). The variant `ev5a2m` (measured prior total) read 0.48 on the ratio bar and is dropped. (My message of 18 December to the coordinator gave v1 +570 on house tables; that figure pooled in four mirror tables and was corrected the same day.)

**Ruling (coordinator, 18 December).** v2 does not pass as written and the ratio bar is not waived. The bar stood for "stops firing where it loses", and v1 lost on last season's real entries in the container (-2.4 tough, -2.3 soft). So v2 gets one test there, fixed in advance: `ev5a2_debug` against `ev3g` on the tough real-entry table and the soft field, same seeds as the stored arms. It replaces v1 in the next candidate if it reads not below -1.0 at the point on both and its fires there do not lose against folding; otherwise the squeezed-pot defence stays out of new builds until it is redesigned. That test is the container operator's; no result is in this note.

## Stack depth (from the stored records, no new matches)

Do the rung tables need a depth dimension, or a cut-off below which a short-stack rule takes over? **Neither. The measured values do not move with depth, and firings at 20 BB or less earn as much each as deep ones. The short-stack losses sit in hands where no rung fires, so a short-stack rule belongs in the base strategy.**

Fit rows on house tables by effective stack in BB (probes that act at every trigger, so nothing is selected by our own choice):

| Rung | Measure | 20 or less | 20-40 | 40-70 | over 70 | Stored |
|---|---|---|---|---|---|---|
| Rung one | rows | 8,044 | 13,609 | 27,025 | 98,695 | |
| | opener folded | 0.847 | 0.846 | 0.835 | 0.833 | |
| | fold value, x pot | 0.918 | 0.908 | 0.911 | 0.918 | 0.907 to 0.919 |
| | continue value per chip (SE) | -0.74 (0.05) | -0.74 (0.07) | -0.75 (0.06) | -0.84 (0.05) | -0.76 |
| | table error per row, chips | +4 | 0 | +1 | -5 | |
| Steal | rows | 1,570 | 2,451 | 5,461 | 37,573 | |
| | all folded | 0.567 | 0.585 | 0.570 | 0.570 | |
| | continue value, chips (SE) | -104 (16) | -95 (25) | -91 (19) | -95 (10) | -135 to -146 |
| | table error per row, chips | +16 | +17 | +20 | +22 | |
| Re-raise back | rows | 78 | 433 | 843 | 3,769 | |
| | folded | 0.564 | 0.536 | 0.533 | 0.507 | |
| | continue value per chip (SE) | -0.72 (0.21) | -0.84 (0.08) | -0.79 (0.07) | -0.73 (0.05) | -0.81 |

The steal table reads 16 to 22 chips a row low on house rows at every depth and 2 to 7 high on reference rows: its continue value blends the two populations, so this is a population effect, not depth. On the reference table nobody folds to the minimum re-raise at any depth (0 of 1,179 rows; 0 of 460 for the re-raise back).

Realised value per firing over the base action in the test arms, `ev4p`, chips (firings per 100 hands); `ev4` and `ev3g` read the same within their errors, except rung one on the reference table (`ev4` -518 at 0.64 per 100 hands over 70 BB):

| Rung, tables | 20 or less | 20-40 | 40-70 | over 70 |
|---|---|---|---|---|
| Rung one, ghost | +222 (0.83) | +190 (1.33) | +195 (2.66) | +199 (10.81) |
| Rung one, shifted | +174 (0.19) | +118 (0.40) | +102 (0.89) | +126 (4.64) |
| Rung one, house | +228 (1.78) | +233 (3.00) | +219 (5.70) | +203 (20.07) |
| Rung one, reference | -537 (0.02) | -178 (0.04) | +13 (0.03) | -333 (0.43) |
| Steal, ghost | +123 (0.74) | +135 (1.07) | +105 (2.30) | +107 (14.24) |
| Steal, shifted | +104 (0.40) | +110 (0.66) | +89 (1.43) | +97 (8.00) |
| Steal, house | +76 (0.64) | +67 (1.11) | +82 (2.11) | +66 (15.19) |
| Steal, reference | +143 (2.97) | +150 (4.35) | +138 (8.15) | +137 (17.29) |
| Re-raise back, shifted | +286 (0.04) | +440 (0.07) | +437 (0.12) | +430 (0.83) |

Size of the effect:

- A depth dimension could at most remove the table error by depth: 5 chips a row or less for rung one, inside its standard error of 4 to 5. A decision changes only when its value is within those 5 chips of the bar, so the gain is a small fraction of 1 BB/100.
- A cut-off at 20 BB would give up what the rungs earn there: 0.9 (shifted), 2.9 (ghost), 4.6 (house) and 4.3 (reference) BB/100 for `ev4p`.
- At an own stack of 20 BB or less (0.3 to 2.3% of `ev4p`'s hands) the hands where no rung fired net -6 (shifted) and -22 (reference) BB/100 at that stack; the hands where one fired net +6 and -4.
- The hero loses its whole stack in 16 to 18% of matches on ghost and house tables, 39 to 40% on shifted and 50 to 52% on the reference table, much the same under all three builds; 10 to 44% of those busts came in a hand where a rung fired. The hands not played afterwards are 11 to 13%, 25 to 26% and 42 to 44% of the match. At the hero's average rate that is 7.5 to 12.4 BB/100 forgone (26 to 27 on reference): an upper figure, and already inside every paired difference above.

One thing to watch. With `:c` the re-raise back fired on 18 of 45 asked spots at an own stack of 20 to 40 BB on the reference table (`ev3g`: 0 of 77), and busts in a hand where a rung fired rose from 6 to 16 per 120 matches (`ev4`: 18). The 25 firings of `ev4p` at an effective stack of 20 to 40 BB there made +681 chips each (SE 634) and left the hero without chips 32% of the time: too few to judge, and `ev4c` alone shows no harm on that table.

Limit. These records hold house, ghost and reference opponents. House openers fold to the minimum re-raise 83 to 85% of the time at every depth, which is why re-raising small on 80% of asked spots at 20 BB or less pays here. The forecast field's openers fold 57%; nothing in these records says the same play pays against them.

## How the corrections ran: commands, seeds, counts

- Tests: `.venv/bin/python -m pytest tests/test_ev_corrections.py` (22 passed in 99 s on 18 December, one process; C1 is `test_c1_new_flags_off_answer_exactly_like_the_frozen_ev3g`).
- One arm: `nice -n 19 .venv/bin/python results/experiments/ev4/run_arm4.py ARM results/experiments/ev3/frozen/BUILD_debug TABLES --seeds S`; 400 hands, six rotations, `PYTHONHASHSEED=0` (`bench/runner.py:256,377`); records in `results/experiments/ev4/runs/ARM.jsonl.gz`.
- Arms: `k_{ev3g,ev4,ev4p}_shift` (three shifted steps, 701-710), `_ghost` (four ghost tables, 701-720), `_house` (five house tables and `reference_bots`, 701-720), `_mir` (five mirror tables, 701-720); `k_ev4b_steal` (C4, 701-720); `a_ev4{a,b,c}` (ghost and house, 701-710) and `ar_ev4{a,b,c}` (reference, 701-720); `q_ev5a2_{ghost,house,shift}`, `q_ev5a2m_ghost`; `h_sq_*` and `h_base_*` (crude squeezer or base hero against five copies, 701-720).
- Analysis, all in `results/experiments/ev4/`: `analyze4.py` (`ev4_table.txt`, `ev4_summary.json`), `decompose.py` (`decompose.txt`), `newfires.py` (`newfires.txt`), `depth_split.py` (`depth_split.txt`).
- 13,020 matches stored. None was excluded for a seat time-out or error.
- Matches at once: 4, then 3 on 16 December. The machine was shut down at about 22:00 UTC that day with `a_ev4b` running. Resumed on 18 December at 2, and at 1 from 13:22 while Gate 2 ran; only missing matches were re-run, with the same seeds. Twice on 16 December a short read-only script of mine ran beside three matches, one over the cap then in force.
- The ghost opponents' inputs (`s9/ghost.py`, `s9/tracker.py`, `s9/obs.py`, `pool/virtual/ghosts/ghost_bot.py`) hashed the same before and after (`results/experiments/ev4/ghost_inputs.log`); every frozen bundle matches `frozen.sha256`.
