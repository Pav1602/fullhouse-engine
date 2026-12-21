KILL TEST FAILED (E55): the weighted state-bench estimate is inside the standard-play interval for 2 of 5 pairs (need 4), and clear of zero with the right sign for 0 of the 3 pairs that are clear in standard play (need 3). It reached a +/-5 interval with at most 60% of the matches on 4 of 5 pairs, but the point estimates are wrong, so that saving buys nothing.

## What was built
- `bench/reset_runner.py`: `run_match_state` (a state = which seats are dealt in, their stacks, the button; restored before every hand, nobody eliminated, the others never dealt or called; the button starts at the state's seat and moves one seat a hand as in the standard loop; deck seeding as in the standard loop). Selected by `tag["state"]` in the match spec. Cap raised to 6 workers.
- `tests/test_state_runner.py` (4 passed, with the 3 reset tests): all-six state with restore off reproduces the standard runner on 6 matches (final stacks, per-hand results); start stacks equal the state's in every hand and the button visits every dealt-in seat; chips sum to zero per hand; 4-player match requests validate against `bench/contract/schema.json` (bot-id enums excluded, names are per match) and show only the 4 seats dealt in.
- `results/experiments/statebench/`: `build_states.py` and `states.json` (48 states from the stored `ev8b` rival arm, seeds 501-620, one match each, 21 of 25 cells covered = 98.3% of hero hands, stacks rounded to 5 BB, weight = cell share of hands split over its states), `run_states.py`, `analyze_states.py`, `analysis.txt`, `t1_corpus.py`.
- Builds under `results/experiments/statebench/builds/`: `ev3g_t`, `ev8c_t`, `ev8f_t`, `ev9e_t` (frozen flags plus `reanchor=on`, plus debug twins); `ev8t` is the frozen one.

## Standard play unchanged (10,405 stored requests, `t1_corpus.json`)
| build | action or amount differs | counter differences |
|---|---|---|
| ev8c_t, ev8f_t, ev9e_t | 0 | 0 |
| ev3g_t | 0 | 2,777 (live-model observation counters that the newer base files under new keys, e.g. `live.obs.pb`; no action changes) |
Current `s9` differs from each frozen bundle only by the `reanchor` lines, except `ev3g`, which also lacks later flag-gated code.

## Standard-play figures checked
Correct as given: `ev8b - ev3g` +11.4 [6.5, 16.4], `ev8c - ev3g` +5.3 [1.4, 9.4], `ev8b - ev8c` +6.0 [1.9, 10.3] (120 seeds; `ev8-combined.md:24-26`); `ev8f - ev8b` -2.5 [-8.5, 3.8] (48 seeds, `ev8-combined.md:50`); `ev9e - ev8b` -1.1 [-5.3, 3.1] (48 seeds, `eq-cal-v1.md:296`). The `ev8t` pairs use the `ev8b` figures (identical decisions).

## Result (96 matches a build: 48 states x 2 seeds, 200 hands; 0 excluded)
| pair | state bench, weighted [bootstrap over states] | standard play | matches for +/-5: bench / standard |
|---|---|---|---|
| ev8t - ev3g_t | -4.0 [-13.1, +5.0] | +11.4 [+6.5, +16.4] | 628 / 1,411 |
| ev8c_t - ev3g_t | +1.9 [-2.6, +6.8] | +5.3 [+1.4, +9.4] | 167 / 922 |
| ev8t - ev8c_t | -5.9 [-16.2, +4.4] | +6.0 [+1.9, +10.3] | 820 / 1,016 |
| ev8f_t - ev8t | +4.7 [-1.7, +11.6] | -2.5 [-8.5, +3.8] | 339 / 871 |
| ev9e_t - ev8t | +2.0 [-1.0, +5.5] | -1.1 [-5.3, +3.1] | 81 / 406 |
Inside the standard interval: ev8c_t - ev3g_t and ev9e_t - ev8t only. The first and third pairs have the wrong sign.

## Where it goes wrong
`ev8t - ev3g_t` by players dealt in: 6 in -24.8 [-51.1, -5.4] (7 states), 5 in -7.0, 4 in -2.0, 3 in +1.2, 2 in +5.2. The full-table states punish `ev8t`, and they carry 14% of the weight. Stack band 80-120 BB: -13.3. In standard play `ev8t` busts less (bust rate .506 against .632 for `ev3g`), and a restored state removes bust risk and stack building, the effects E55 listed as ignored; this bench shows they are large rather than small. Interval half-widths are 9 to 10 BB/100 for 96 matches a build, so the matches-for-+/-5 saving is real arithmetic but applies to a biased estimate.
## Not shown
Whether a different weighting (by hand-number band, or sampling states from the later phases only) fixes the bias; one sample of 48 states was run, as fixed.

## Follow-up 1: rate or occupancy? (`decompose.py`, `decompose.txt`; stored standard arms, rival seeds 501-620)
`ev8b - ev3g` = +11.4 BB/100 of a 400-hand match = rate effect (ev3g's hands x the difference in BB per hand, per cell) + occupancy effect (difference in hands x ev8b's BB per hand, plus an 'out' cell at zero rate). Cells: players dealt in x stack band. Bootstrap over 120 seeds.
| effect | BB/100 [95%] |
|---|---|
| rate (earns more per hand in the same state) | +7.6 [+4.2, +11.1] |
| occupancy (more hands in profitable states) | +3.8 [+1.9, +5.6] |
Largest cells, rate: 5 in 50-80 BB +1.21; 6 in 80-120 +1.00; 4 in over 200 +0.95; 3 in over 200 +0.89; 2 in over 200 +0.66. Largest cells, occupancy: 2 in over 200 +1.03; 3 in over 200 +0.81; 4 in 120-200 +0.44; 3 in 120-200 +0.42; 4 in 80-120 +0.36. The 'out' cell has rate zero, so surviving shows up as extra hands in the big-stack, short-handed cells, not in that cell. Answer: about two thirds comes from earning more per hand in the same states, one third from spending more hands in the profitable ones (surviving).
