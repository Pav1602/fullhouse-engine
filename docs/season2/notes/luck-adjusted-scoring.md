# Luck-adjusted scoring: does subtracting zero-mean luck terms cut the matches needed? (local note, 19 December 2026)

Code and raw outputs: `results/experiments/luck/` (all commands run from `season2-handoff/`, `PYTHONHASHSEED=0`, `.venv/bin/python`, at most 3 workers, load gate 24.5, nothing in `bench/`, `engine/`, `sandbox/` edited).
Units: "light" = house-table gate unit `g2b_ev8t_g21h` (ev8t) against its reference arm `g2b_ref_ev3g_g21h` (ev3g), 7 scenarios x 6 rotations; "heavy" = first-generation rival develop field `ev8_rival_ev8b` (ev8b) against `ev8_rival_ev3g` (ev3g), one family, 6 rotations. Pairing key (scenario, seed, rotation); a seed is used only if all six rotations are present in both arms.

**Size actually run (the machine was loaded 24 to 30 by other jobs for most of the session, so the stored sets were not replayed in full):** light 6 seeds x 7 scenarios x 6 rotations x 2 arms = 504 matches (of 1,680 per arm stored); heavy 20 full seeds (251 matches replayed, 21 seeds partly) of 120 stored. Every ratio below comes from these, so they are noisy; the interval on the heavy ratio is given.

Statistic: BB/100 = chips per hand (BB = 100 chips), as `tools/gate2/gate2_report.py:val`. Interval method: the gate-2 method (unit = seed, mean over rotations, seeds resampled within each family, overall = equal-weight mean of families, percentile bootstrap, 4,000 resamples, RNG seed 20261216). SE = SD of the bootstrap means; the coefficient b is refitted inside every resample. "ratio" = (adjusted SE / raw SE)^2 = share of matches needed. "cv" = the same with b fitted leaving one seed out (honest, out of sample).

## 3. The number that matters: paired difference (candidate minus reference), BB/100

| unit | raw | (a) all-in alone | (b) street alone | (c) deal alone | (a)+(b)+(c), b fitted | (a), b = 1 | (a)+(b), b = 1 |
|---|---|---|---|---|---|---|---|
| light, ev8t - ev3g, 6 seeds x 7 scen. | +9.88, SE 2.98, CI [4.0, 15.8] | +11.54, SE 2.91; ratio 0.95 (cv 1.02) | +9.08, SE 2.95; 0.98 (1.00) | +9.83, SE 2.93; 0.96 (0.97) | +10.64, SE 2.85; **0.91 (0.98)** | +11.77, SE 3.00; 1.02 (1.02) | +10.30, SE 2.93; 0.97 (0.97) |
| heavy, ev8b - ev3g, 20 seeds | +7.25, SE 4.52, CI [-1.7, 16.0] | +3.56, SE 4.11; 0.82 (0.84) | +7.02, SE 3.69; 0.66 (0.69) | +7.53, SE 4.54; 1.01 (1.03) | +4.07, SE 3.69; **0.67 (0.58)** | +4.62, SE 4.08; 0.81 (0.80) | +4.50, SE 3.34; 0.54 (0.54) |

Fitted b, paired difference, all three: light a 0.93, b 0.64, c 15.1; heavy a 1.14, b 1.68, c -1.3 (c is in chips-per-hand units, hence large). (c) alone gives nothing in paired mode (ratio about 1), as the r2 spec says (same cards in both worlds cancel); I report it but the (a)+(b) columns are the usable ones.
Uncertainty of the ratio itself (`ratio_ci_out.txt`, seeds resampled, leave-one-seed-out b): heavy all three 0.58, 95% [0.30, 1.44]; heavy (a)+(b) 0.57 [0.29, 1.47]; light all three 0.98 [0.81, 1.23]. Held-out check (spec test 4, below): heavy 0.49 and 0.88 on the two folds.
**Fixed reading: adopt on the point estimate (heavy 0.67 <= 0.71 with all valid terms, 0.58 out of sample), not killed (light 0.91 / 0.98 is above 0.87 but heavy is not). The evidence is weak: the ratio's own interval is [0.30, 1.44] with 20 seeds, and the light unit shows almost no gain (crowded CRN there: same decks already cancel most luck).** A bigger heavy run is needed before the bench changes.

Hero level (not paired), same layout, ratio (cv): light ev8t all three 0.71 (0.66), a+b b=1 0.60 (0.61); light ev3g 0.85 (0.88), 0.82 (0.83); heavy ev8b 0.39 (0.49), 0.61 (0.61); heavy ev3g 1.10 (1.04), 0.82 (0.83). Raw levels: light ev8t +80.39 (SE 2.59), ev3g +70.50 (2.85); heavy ev8b +25.77 (5.44), ev3g +15.01 (3.93). Full table: `results/experiments/luck/report_stage1.txt`; per-term values `analysis.json`.

## 4. Does the adjustment move the answer? (adjusted minus raw paired difference)
| unit | (a) | (b) | all three | (a)+(b), b=1 |
|---|---|---|---|---|
| light | +1.66 [+0.09, +3.82] | -0.80 [-2.52, +0.20] | +0.76 [-1.82, +3.48] | +0.42 [-1.73, +2.60] |
| heavy | -3.69 [-9.39, +1.05] | -0.23 [-7.04, +5.72] | -3.18 [-11.81, +4.50] | -2.75 [-7.78, +2.39] |
All adjusted differences lie inside the raw interval (light all three +10.64 in raw [4.0, 15.8]; heavy +4.07 in raw [-1.7, 16.0]). The shift is the realised luck difference between the two arms and is nonzero by chance (heavy: the candidate arm had +2.7 BB/100 of all-in luck, see item 1), so the adjusted difference is the better estimate; its direction is unchanged (positive) on both units. The one shift whose interval excludes zero is light (a), the same term flagged in item 1.

## 1. Validity: mean of each term per match, BB/100, 95% interval (seed-clustered bootstrap, 2,000 resamples)
| unit / group | (a) all-in | (b) street | (c) deal |
|---|---|---|---|
| light hero (504 matches) | +0.24 [-1.55, +1.89] | +0.13 [-1.17, +1.43] | -0.03 [-0.11, +0.06] |
| light other seats | -0.05 [-0.37, +0.32] | -0.03 [-0.28, +0.23] | -0.02 [-0.06, +0.03] |
| light paired difference of terms | **-1.89 [-3.86, -0.04]** | +1.47 [-0.39, +3.37] | +0.00 [-0.03, +0.04] |
| heavy hero (251) | **+1.61 [+0.08, +3.24]** | +0.23 [-1.95, +2.30] | -0.05 [-0.14, +0.04] |
| heavy other seats | **-0.32 [-0.64, -0.02]** | -0.05 [-0.46, +0.35] | -0.02 [-0.09, +0.04] |
| heavy paired difference of terms | +2.68 [-0.53, +5.85] | +0.55 [-2.97, +3.95] | +0.02 [-0.04, +0.07] |
Sum over all six seats of (a) and of (b): 0 to 1e-13 per hand (conservation; the pooled interval is vacuous, so the per-seat rows are the test). Per bot (heavy, 9 bots, seed-clustered z): max |z| a 1.95, b 2.36 (2 bots over 1.96), c 1.16. Light has one repeated bot (hero); the opponents differ by scenario, with 6 seeds none reaches the 8-seed floor I set for a per-bot test.
Three intervals just exclude zero: heavy hero (a) (lower end +0.08), heavy other seats (a) (the mirror of the same hands, hero's gain is the field's loss), light paired (a) (upper end -0.04). That is 2 independent exclusions among about 18 reported intervals at the 5% level (about 1 expected by chance), each by a hair. I looked for a bug and found none (see "code check" below), so I keep all three terms and say "valid by construction, three borderline intervals, unresolved by more data". If a larger run keeps (a) off zero the term is wrong in some case I did not think of; then drop (a) and keep (b).
Code check, independent of the bots (`resim_a.py`): redraw the cards still to come uniformly from the unseen pool, 100 draws per stored all-in hand, and average (a): 108 hands, 3,240 draws, mean hero (a) -23 chips per hand-with-all-in with SE 39 (z -0.6; per-hand terms are in the thousands of chips), i.e. zero within error (`resim_a_out.txt`; 20 matches, 30 draws per hand: a coarse check). The code does what the derivation says.
Match accounting: `deck_mismatch` 0 in all 755 matches (hole cards and board rebuilt from the engine's seeded shuffle agree with the engine's own record for every hand); model payout against engine payout at all-in points differs by at most 1.33 chips (odd chips).

## 2. Hero level per build: see the "Hero level" line under item 3 and `report_stage1.txt` (raw level with SE, each term alone, all three, b fitted and b = 1 for (a), ratio of squared SEs).
Fitted b for the hero level and paired difference are printed there as well.

## Replay check
Every one of the 755 replayed matches (504 light, 251 heavy) reproduced the stored `final_stacks` and `per_hand_net` exactly: 755 of 755 (`done_light.jsonl`, `done_heavy.jsonl`, fields `final_ok`, `phn_ok`). T4 pilot, 240 more replays: 240 of 240.

## 5. Cost (seconds per match, one core)
Terms (a)(b)(c) with exact enumeration for one or two cards to come and 5,000 sampled boards (generator seeded by crc32 of the hand id) for the flop "before" and for pre-flop all-ins: light 1.6 s, heavy 2.2 s. Plain match on the same unit: stored subprocess wall 2.9 s (light) and 9.3 s (heavy); in-process replay about 1.8 s and 5.7 s. Extra cost therefore about +55% (light) and +23% (heavy) of a plain subprocess match, before counting any saving. Hands to rebuild the deal for the terms need no extra match.

## Spec adoption (docs/season2/notes/r2_variance_reduction_spec.md)
- Folded players' cards are dead in every expectation (the pool excludes every dealt hole card), as the spec says. My (a) and (b) are its T1 and T2 with the enumeration done per street, not only at all-in; the all-in point is the first street boundary where at most one player with chips is left and nobody with chips is short of the largest stake (the engine still asks that lone player to act on later streets, and after a short all-in it never asks the earlier raiser to call the difference, `engine/game.py:_handle_aggression`); the actual outcome there is the model payout on the actual board, so the term has mean zero whatever the bots do, even if a bot folds afterwards.
- (c) is skipped in the paired columns that carry the reading's meaning ("(a)+(b)") and reported separately.
- Per-street scale fitted on pilot seeds only and applied to held-out seeds: done in `heldout.py` (below).
- The four proof tests: 1 ran, at 6 and 21 seeds, not the spec's 200 seeds x 6 rotations (per street and per bot id, not per seat position); 2 ran (negative control); 3 not run as 200 replicates (the paired difference of a run with itself is exactly 0 by construction, since terms are a function of the stored match); 4 ran as a two-fold pilot/held-out split.
  - Test 1, per street, per bot, cluster = seed (`heldout_out.txt`): heavy max |z| a 1.95, b flop 2.37, b turn 3.00 (one bot), b river 2.17; 5 of 36 bot-by-term tests over 2 (1.8 expected). Light (hero only): a 0.27, flop 2.05, turn 0.33, river 0.42.
  - Test 2, bad value table (`terms.RANK_MAP`: a fixed pseudo-random bijection on hand scores, so "who wins" is nonsense but the term is still a function of the cards only): mean stays at zero (heavy max |z| 2.08; light 1.9), as it must. Variance rose (heavy (a)+(b) held-out ratio 1.10 and 2.27; light 0.98 and 1.13), as the spec predicts for a bad value function.
  - Test 4, per-street scales fitted on the first half of the seeds, applied to the second and the reverse (variance ratio of the seed-level paired difference on the held-out half): heavy (a) 0.91 / 0.80; (a)+per-street (b) 0.49 / 0.88; light (a) 1.34 / 0.91; (a)+(b) 1.16 / 0.90.


## Commands
```
export PYTHONHASHSEED=0
# replay + terms (one process per match): results/experiments/luck/driver.py STAGE [UNIT CAP]; worker.py is the per-match worker
.venv/bin/python results/experiments/luck/driver.py 1            # light 6 seeds, heavy 20 seeds (then 'driver.py 2 heavy 40' was stopped after 1 seed)
.venv/bin/python results/experiments/luck/analyze.py             # items 1-4 -> analysis.json   (LUCK_B=4000 default)
.venv/bin/python results/experiments/luck/report.py              # tables
.venv/bin/python results/experiments/luck/ratio_ci.py            # interval on the ratio
.venv/bin/python results/experiments/luck/recompute_streets.py heavy [bad]   # per-street terms, negative control; then heldout.py
.venv/bin/python results/experiments/luck/resim_a.py
```

## T4 pilot (second stage; spec T4 = hero's showdown result replaced by its average over same-actions holdings)
Pilot: first 10 seeds x 6 rotations x 2 arms per unit = 120 matches each. Light: scenario `validate_mixed`, seeds 141 to 150 (ev8t vs ev3g). Heavy: seeds 501 to 510 (ev8b vs ev3g). Not run: `gen2_dev_ev8t` (no time).
Method (`t4_worker.py`, `driver_t4.py`): the match is replayed in process; the hero's whole message stream is recorded; a fresh copy of the hero is fed that stream (acceptance: its replies equal the recorded ones) and at each hand where the hero is in at showdown, `os.fork()` once per candidate holding (technique of `tools/selfrange/replay.py`); a child stops at the first decision whose action differs (class, and the amount for a raise: exact, the 10% tolerance of replay.py is not used because a tolerance biases the set). Candidates: not on the board, not any other player's hole cards (folded too). Full set is about 660 holdings; too slow (about 13 ms per fork), so Y = the hero's actual holding plus 99 others drawn without replacement by a generator seeded by crc32 of the hand id. With the actual holding in Y the term (actual payout minus mean payout over the holdings of Y that keep the same actions, against the actual opponents' cards, board and stakes, same pot, side pots handled) has mean zero exactly by exchangeability (no weights needed, and no self-normalising bias). Payout = the model payout of item 1.
Checks: replay 240 of 240 matches reproduce the stored final stacks and per-hand nets; hero acceptance 52,776 of 52,776 requests (light) and 50,516 of 50,516 (heavy); actual holding passes its own replay in every hand (0 failures). Per match: 18.8 (light) and 17.0 (heavy) hands used; holdings kept |P| = 12.7 and 15.0 of 100.
Proof, mean of T4 (hero, BB/100, per match, cluster = seed): light +0.49 [-1.83, +2.50]; heavy -0.54 [-1.74, +0.85]. Both contain zero.

Share of matches needed (ratio of squared SE; second figure = leave-one-seed-out b), "ab" = (a)+(b), b fitted:
| | light hero ev8t | light hero ev3g | light paired | heavy hero ev8b | heavy hero ev3g | heavy paired |
|---|---|---|---|---|---|---|
| T4 alone | 1.18 / 1.12 | 0.97 / 0.88 | 1.10 / 1.06 | 1.10 / 1.00 | 1.13 / 1.12 | 0.87 / 0.97 |
| (a)+(b) | 0.76 / 0.70 | 1.16 / 1.25 | 1.55 / 1.15 | 0.35 / 0.50 | 0.50 / 0.46 | 0.55 / 0.56 |
| (a)+(b)+T4 | 0.78 / 0.72 | 1.22 / 1.20 | 1.53 / 1.13 | 0.31 / 0.44 | 0.56 / 0.46 | 0.51 / 0.54 |
(10 seeds per arm: the shares carry roughly +-0.3.) T4 adds nothing visible to (a)+(b) on either unit.
Cost per match (T4 only): light +21.1 s next to a plain match of 2.9 s (stored subprocess) or 1.8 s (in process); heavy +19.4 s next to 9.3 s or 5.7 s.
Fixed reading, paired difference, share x (1 + extra / plain): light 1.53 x (1 + 21.1/2.9) = 12.7 (out of sample 9.4; in-process plain 19.3 / 14.3); heavy 0.51 x (1 + 19.4/9.3) = 1.58 (out of sample 1.68; in-process 2.24 / 2.38). All above 1.0: **T4 is not worth it on either unit** at 100 holdings per hand. Limits: a 100-holding subsample (about 13 holdings kept), 10 seeds, no second-generation table; the full set was not tried, and the T4-alone shares of about 1 say that at this subsample the hero-holding luck at showdown is small next to what (a)+(b) already remove.
Commands: `.venv/bin/python results/experiments/luck/driver_t4.py` (T4_K=100), `.venv/bin/python results/experiments/luck/analyze_t4.py` (`analysis_t4.json`).
