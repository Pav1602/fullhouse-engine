# Ghost shift: how the edge decays when the field re-raises more and folds less

Result in one line: `ev2g` keeps a gain of at least +10 (interval above 0) up to s = 2; at s = 3 it is +6.7 [-1.0, +14.3]. No rung is "too slow" at any s. The re-raise rung switches itself nearly off by s = 3 (0.6 firings per 100 hands late) and stops paying; the steal rung keeps paying.

## Implementation (nothing fitted or `ghost_v0.json` touched)
`tools/ghostfield/make_shift.py` writes `pool/virtual/ghosts_shifted/s<0..3>/` (a shifted copy of each FIT ghost's profile file plus a stub that loads the same engine `pool/virtual/ghosts/ghost_bot.py` with that profile) and `pool/scenarios/ghost_shift_v0.json` (16 scenarios `develop_shift<s>_{field,loose,tight,aggressive}`: same ghosts and seats as the `develop_ghost_*` lineups, only the directory differs). 131 FIT ghosts, no TEST ghost. Applied to the frequency vector [fold, call, raise], k = 1,2,3,4 and m = 1.00, 0.83, 0.64, 0.45:
- keys `pf_vs_raise_{bl,nb}_{early,late}|rX` (a decision facing one open raise): raise' = min(0.35, k x raise); fold' = m x fold; call' = the rest. One key family serves both the "re-raise an open" and the "fold to a first-in raise" requests.
- keys `pf_own_vs_rr1|rX` (own open re-raised): fold' = m x fold; the freed fold mass goes to call and raise in the fitted call:raise ratio.
- Deviation: for the first family the two multipliers fix raise and fold, so call absorbs the remainder; the "split in the fitted proportion" can only hold for the second family.

**Cards.** Today the ghost ranks its hand as a percentile inside its own current range (`pool/virtual/ghosts/ghost_bot.py:297`), and the key's frequencies lay out nested slices of that ranking: top (1-beta) x raise share = value raise, then call, then a bluff-raise slice of beta x raise just above the folds (`s9/ghost.py:305-318`, used at `ghost_bot.py:302`; the range is updated by the same vector at `:306`). Raising the raise share therefore lowers the cut-off percentile: the extra re-raises come from weaker hands in step, with no change to the code. Known direction of error: beta (bluff share of raises, fitted, mostly the field's 0.15) is not raised with s, and the slices stay nested, so shifted re-raises are somewhat too value-heavy compared with a field that re-raises light.

## Check (60 ghost-only 400-hand matches per s; `tools/ghostfield/shift_check.py`)
s = 0 equals the unshifted ghosts in all 60 matches (chip deltas, per-hand nets, key counts and showdowns identical).

| s | re-raise of an open: intended / measured | fold to first-in raise: intended / measured | fold when own open re-raised: intended / measured |
|---|---|---|---|
| 0 | 5.0% / 4.8% | 76.8% / 77.2% | 70.2% / 72.6% |
| 1 | 9.7% / 10.0% | 63.8% / 62.9% | 58.3% / 57.8% |
| 2 | 13.8% / 13.9% | 49.2% / 48.4% | 44.9% / 45.6% |
| 3 | 16.8% / 16.5% | 34.6% / 32.6% | 31.6% / 31.9% |

Intended = shifted profile vectors weighted by the s = 0 decision counts; the situation mix shifts with s, hence the small gaps.

## Runs
Seeds 1-10, 4 scenarios, 6 rotations, 400 hands, subprocess, 6 parallel matches, each batch started after the 1-minute load fell under 24; 16 batches of 240 matches, 0 failed, 0 missing counters. Frozen copies: `results/experiments/shift/frozen/{base_flags_off,ev2_steal_debug,ev2_r12_debug}`, `results/gate1/frozen/ev2g_debug`. Difference = paired against the control at the same s (same decks), BB/100, bootstrap over seeds, pooled over the four scenarios. Level = arm's own BB/100.

| s | control level / bust | `ev2g` minus control (level, bust) | re-raise rung alone (`ev2_r12`) | steal rung alone (`ev2_steal`) |
|---|---|---|---|---|
| 0 | 23.6 / 32.1% | **+40.8 [+34.1, +48.8]** (64.5, 17.9%) | +23.0 [+16.5, +30.3] (46.6, 19.2%) | +14.5 [+7.5, +22.2] (38.1, 29.2%) |
| 1 | 21.7 / 37.9% | **+12.3 [+1.8, +22.5]** (33.9, 36.2%) | +9.3 [+2.3, +16.2] (31.0, 35.8%) | +4.1 [-3.2, +11.7] (25.7, 34.6%) |
| 2 | 14.7 / 43.8% | **+13.7 [+8.0, +19.5]** (28.4, 35.0%) | +5.8 [+2.8, +8.8] (20.5, 40.0%) | +8.3 [+1.4, +15.6] (23.0, 40.8%) |
| 3 | 20.7 / 41.7% | +6.7 [-1.0, +14.3] (27.4, 41.2%) | +0.7 [-3.8, +5.1] (21.4, 42.9%) | +11.0 [+6.4, +16.1] (31.7, 35.0%) |

Rung firings per 100 hero hands (hands 1-100 / 101-200 / 201-400), ghosts' fold rate when it fired, net chips per firing (`ev2g` unless noted):

| s | re-raise rung | ghost fold | net | steal rung | ghost fold | net |
|---|---|---|---|---|---|---|
| 0 | 14.1 / 13.4 / 11.9 | 75.9% | +199 | 16.5 / 23.5 / 23.6 | 80.7% | +74 |
| 1 | 10.4 / 9.5 / 8.4 | 63.6% | +90 | 13.0 / 16.7 / 15.7 | 66.5% | +43 |
| 2 | 6.1 / 3.6 / 2.2 | 47.5% | +56 | 10.9 / 11.8 / 9.0 | 52.1% | +45 |
| 3 | 3.2 / 1.4 / 0.6 | 31.9% | -66 | 9.2 / 6.6 / 3.2 | 40.3% | +54 |

(Steal alone and r12 alone behave the same: re-raise net at s = 3 is -57, steal alone +62.)

## Readings (fixed in advance)
- Too slow (rung alone below control by more than 3, whole interval below 0): at no s. Lowest points: re-raise rung +0.7 at s = 3, steal rung +4.1 at s = 1.
- Edge survives (`ev2g` at least +10, whole interval above 0): s = 0, 1, 2. Highest: **s = 2**. At s = 3, +6.7 with the interval crossing 0.
- Self-switch-off: the re-raise rung loses 80% of its firings from s = 0 to s = 3 in hands 201-400 (11.9 to 0.6) as the observed fold rate falls, but its net per firing is slightly negative at s = 3 (-66 per firing), so it stops just after it stops paying. The steal rung's net stays positive (+54).
- Odd: at s = 3 the steal rung alone (+11.0) beats `ev2g` (+6.7) with both rungs; the difference is inside the intervals, with 10 seeds.

Limits: 10 seeds; control level swings (14.7 to 23.6) because the shifted ghosts also play the control differently; ghosts are habit tables, they do not adapt to the hero. Widening in step is by construction; real light re-raisers may exploit the rung more than these value-heavy ones.

## Commands (from `season2-handoff/`)
```
.venv/bin/python -m tools.ghostfield.make_shift
results/experiments/shift/run_chk.sh ; .venv/bin/python -m tools.ghostfield.shift_check          # 60 matches per s, GHOST_BEHAV counters
results/experiments/shift/run_all.sh                                                             # 16 batches, seeds 1-10, run ids shift_<arm>_s<s>
.venv/bin/python -m tools.ghostfield.shift_analyze                                               # results/experiments/shift/summary.json
```
