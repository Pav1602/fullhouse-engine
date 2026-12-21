# Scorecard and house-agent baseline (skantbot8)

Status: 400-hand baseline done; 800-hand baseline paused (machine overloaded); container equivalence done (200 of 200 identical).

## Scenarios (`pool/scenarios/house_v0.json`, code `bench/scenarios.py`, generator `pool/scenarios/make_house_v0.py`)
Split rule, fixed: DEVELOP = neutral, tight, loose, aggressive at e0, e1. VALIDATE = nit and maniac at all levels, plus neutral, tight, loose, aggressive at e2, e3. SEALED = station and trapper at all levels.
- `<split>_one_<archetype>`: five agents of one archetype from the split's allowed levels (distinct where at least five exist; the four develop archetypes have only four e0/e1 agents, so one repeats).
- `develop_mixed`, `validate_mixed`: each seat drawn independently, 40% neutral, 20% tight, 20% loose, 20% aggressive, from the split's levels.
- `reference_bots`: aggressor, mathematician, ref_bot_2, shark, template (split label `reference`).
- `sealed_one_station`, `sealed_one_trapper`: defined, never run.
The five opponents are a pure function of (scenario name, seed) (SHA-256 seeded RNG); a guard asserts every drawn agent belongs to the scenario's split. The same five face the hero in all six seats.

## Sealed protection
`python -m bench.scorecard` refuses any selected sealed scenario (by `--split` or `--only`) with exit 1 unless `--unseal "<reason>"` is given, which appends one line (UTC time, scenarios, seeds, hands, bot, run id, reason) to `SEALED_LOG.md` before running. The log has a header and no entries: no sealed scenario has been run. The equivalence tables also exclude sealed agents.

## How the scorecard runs
```
.venv/bin/python -m bench.scorecard --bot bots/skantbot8 --scenarios pool/scenarios/house_v0.json \
  --split develop,validate,reference --seeds 60 --hands 400 --workers 14 --run-id base400   # [--mode docker]
```
Per scenario and seed 1..N, six rotations (hero seat = rotation), engine seed = seed, seeded opponents (`bench/seedshim.py`). BB/100 = chips per nominal hand (bust ends the match, later hands count 0). Intervals: bootstrap over seeds. Per-match and per-hand results: `results/runs/<run_id>/matches.jsonl` (resumable); summary `results/scorecards/<run_id>/scorecard.{json,md}`, lineups in `lineups.json`.
Integrity check (every scorecard header): fails loudly (banner, exit 3) on a failed match, any bot error or timeout, or a hero decision over 1 s (subprocess mode only; container mode does not record decision time).

## 400-hand baseline (60 seeds, subprocess, 4,680 matches, 1,769,606 hands, 1,792 s wall)
Command as above. Run `base400`.

| scenario | split | seeds | BB/100 | chips/match | top stack | sole survivor | hero bust | players left | hero bust hand | opp bust rate |
|---|---|---|---|---|---|---|---|---|---|---|
| develop_one_neutral | develop | 60 | 8.8 [4.3, 13.1] | 3513 [1718, 5258] | 26.9% [22.8, 31.4] | 1.4% [0.3, 2.8] | 53.9% [48.1, 59.7] | 2.36 [2.26, 2.45] | 141 | 0.621 |
| develop_one_tight | develop | 60 | 4.3 [0.4, 8.1] | 1723 [179, 3255] | 25.0% [20.6, 29.2] | 1.1% [0.3, 2.2] | 53.3% [48.1, 58.6] | 3.18 [3.07, 3.30] | 153 | 0.457 |
| develop_one_loose | develop | 60 | 10.4 [5.5, 15.2] | 4157 [2217, 6081] | 24.4% [20.3, 28.6] | 4.7% [2.8, 6.9] | 56.4% [51.4, 61.4] | 1.92 [1.84, 1.99] | 133 | 0.703 |
| develop_one_aggressive | develop | 60 | 2.5 [-2.2, 7.3] | 999 [-884, 2921] | 21.1% [16.9, 25.6] | 1.9% [0.6, 3.3] | 63.1% [58.1, 68.1] | 2.32 [2.21, 2.43] | 148 | 0.611 |
| validate_one_neutral | validate | 60 | 22.1 [16.0, 28.1] | 8824 [6386, 11258] | 32.8% [27.5, 38.1] | 7.5% [5.0, 10.3] | 42.8% [37.5, 48.6] | 2.29 [2.19, 2.40] | 137 | 0.656 |
| validate_one_tight | validate | 60 | 15.2 [9.9, 21.0] | 6062 [3956, 8394] | 32.5% [27.5, 37.8] | 3.6% [1.4, 6.1] | 46.1% [40.8, 51.4] | 2.81 [2.68, 2.95] | 139 | 0.545 |
| validate_one_loose | validate | 60 | 12.3 [6.5, 18.1] | 4922 [2614, 7256] | 25.3% [20.6, 30.0] | 8.9% [5.8, 11.9] | 56.4% [51.4, 61.9] | 1.78 [1.69, 1.87] | 147 | 0.732 |
| validate_one_aggressive | validate | 60 | 17.8 [12.3, 23.9] | 7128 [4910, 9571] | 28.3% [23.6, 33.3] | 9.2% [6.1, 12.5] | 47.5% [41.9, 52.8] | 1.90 [1.81, 1.98] | 131 | 0.725 |
| validate_one_nit | validate | 60 | 10.0 [6.0, 14.1] | 4004 [2383, 5645] | 32.2% [27.5, 37.2] | 0.6% [0.0, 1.4] | 41.7% [36.1, 47.2] | 3.72 [3.57, 3.88] | 145 | 0.373 |
| validate_one_maniac | validate | 60 | -1.8 [-6.3, 2.9] | -710 [-2516, 1171] | 13.3% [9.7, 17.2] | 5.0% [3.1, 7.2] | 67.2% [61.9, 72.2] | 1.66 [1.57, 1.74] | 159 | 0.734 |
| develop_mixed | develop | 60 | 8.6 [3.5, 13.6] | 3421 [1418, 5453] | 23.1% [18.6, 27.8] | 4.7% [2.5, 7.2] | 54.7% [49.7, 59.7] | 2.47 [2.36, 2.58] | 140 | 0.596 |
| validate_mixed | validate | 60 | 16.8 [11.6, 22.2] | 6715 [4646, 8890] | 28.9% [24.4, 33.6] | 5.6% [3.1, 8.1] | 46.9% [41.1, 52.2] | 2.21 [2.11, 2.33] | 150 | 0.663 |
| reference_bots | reference | 60 | 15.7 [12.2, 19.1] | 6263 [4900, 7637] | 45.8% [41.1, 50.8] | 0.3% [0.0, 0.8] | 34.4% [28.9, 40.3] | 3.71 [3.50, 3.91] | 86 | 0.389 |

Integrity: 4680 matches, 0 failed, 0 with bot errors (0 errors, 0 timeouts), 0 with a hero decision over 1 s (hero slowest 0.084 s).

**Headline**: average over scenarios 11.0 [9.1, 12.9] BB/100; worst scenario `validate_one_maniac` -1.8 [-6.3, 2.9] BB/100.

Overall (mean of scenario values): top stack 27.7%, sole survivor 4.2%, hero bust 51.1%, players left 2.49.

## What stands out
- skantbot8 is positive on 12 of 13 tables. It loses only against five maniacs (-1.8 [-6.3, 2.9], not distinguishable from 0) and is near 0 against aggressive e0/e1 (2.5 [-2.2, 7.3]). Best: validate neutral (22.1).
- Develop is weaker than validate for the same archetypes (e0/e1 vs e2/e3), so the validate split is not harder.
- Tables end in busts: hero busts in 51% of matches at 400 hands (34% against reference bots, 67% against maniacs); on average 2.5 players are left at the end; sole survivor only 4.2%.
- House bots do bust: opponent bust rate 0.37 (nits) to 0.73 (maniac, loose, aggressive). Opponent bust counts over all matches: loose 3,094, neutral 3,092, aggressive 2,865, tight 2,305, maniac 1,322, nit 672.
- No bot errors or timeouts; hero slowest decision 0.084 s.

## 800-hand baseline: paused, resume command
Run `base800` was stopped at 1,271 of 4,680 matches (all status ok, kept in `results/runs/base800/matches.jsonl`) because load average exceeded 70. Resume (finished matches are skipped by spec key):
```
.venv/bin/python -m bench.scorecard --bot bots/skantbot8 --scenarios pool/scenarios/house_v0.json \
  --split develop,validate,reference --seeds 60 --hands 800 --workers 14 --run-id base800
```

## Equivalence of subprocess and container mode
**200 of 200 matches identical** (per-hand chip results for every seat, chip deltas, bot-error lists and hands played), subprocess vs container, same specs and seeds. Each match: 100 hands, skantbot8 in a random seat, other five from the 5 reference bots and the develop/validate house bots (0 to 5 reference bots per table; no sealed agents); engine seeds 1000 to 1199. All 200 ran the full 100 hands; 0 bot errors in either mode. No difference to explain. Runs: `eq_sub` (18 s wall, 14 workers), `eq_docker` (4,493 s wall, 6 workers, partly under load above 70). 20,000 hands each.
```
.venv/bin/python -m bench.equiv run --mode subprocess --run-id eq_sub --workers 14
.venv/bin/python -m bench.equiv run --mode docker --run-id eq_docker --workers 6
.venv/bin/python -m bench.equiv diff eq_sub eq_docker
```
Not done: the 6-seed container repeat of two baseline scenarios (dropped with the 800-hand baseline when the machine was overloaded). Decision times are not recorded in container mode, so the 1 s hero check applies to subprocess runs only.
