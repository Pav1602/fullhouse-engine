# EV formula audit (16 December 2026)

The largest error is in the rule that earns most: rung one's value table does not reproduce the rows it was built from. Eight errors are certain from the code and stored data; four modelling choices need a test. This is offline re-analysis of stored runs: nothing ran in the sandbox, no bot code changed. Scripts: `.venv/bin/python results/experiments/ev_audit/<name>.py` from `season2-handoff`. `s9/obs.py` and `s9/live.py` were being edited meanwhile; line numbers are today's.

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
