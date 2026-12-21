# River solver feasibility benchmark (heads-up NLHE, pure Python + numpy)

Machine: Intel(R) Xeon(R) Processor @ 2.30GHz, 2 logical cores visible, run single-threaded (OMP/OPENBLAS/MKL threads = 1). numpy 2.5.3; eval7 installed fine (treys not needed). Scripts in /home/claude/bench_river/: rsolver.py (solver), test_correct.py, bench_solver.py, run_all.py, part1_and_3.py, results_part2.json.

## Setup
Pot P = 1000, effective stack S = 2000, each player already has 500 in the pot. Win = +(500 + opponent's extra chips), lose = -(500 + own extra chips), tie = 0 (zero-sum). Tree (OOP first; indentation = depth; the all-in raise is only offered when the bet is not already all-in):

```
root: OOP to act (4 actions)
  : IP to act (4 actions)
    : showdown for 500 each way
    : OOP to act (3 actions)
      : OOP folds (loses 500)
      : showdown for 1000 each way
      : IP to act (2 actions)
        : IP folds (loses 1000)
        : showdown for 2500 each way
    : OOP to act (3 actions)
      : OOP folds (loses 500)
      : showdown for 1500 each way
      : IP to act (2 actions)
        : IP folds (loses 1500)
        : showdown for 2500 each way
    : OOP to act (2 actions)
      : OOP folds (loses 500)
      : showdown for 2500 each way
  : IP to act (3 actions)
    : IP folds (loses 500)
    : showdown for 1000 each way
    : OOP to act (2 actions)
      : OOP folds (loses 1000)
      : showdown for 2500 each way
  : IP to act (3 actions)
    : IP folds (loses 500)
    : showdown for 1500 each way
    : OOP to act (2 actions)
      : OOP folds (loses 1500)
      : showdown for 2500 each way
  : IP to act (2 actions)
    : IP folds (loses 500)
    : showdown for 2500 each way
```
12 decision nodes, 33 nodes in total. Algorithm: CFR+ (regrets floored at zero, alternating player updates, linear averaging weight t). One "iteration" = one traversal for each player. All per-hand quantities are numpy vectors. Showdown terminals use ranks sorted once, cumulative sums of opponent reach, and a 52 x N per-card cumulative sum to remove opponent combos sharing a card. Fold terminals use inclusion-exclusion with per-card sums. Combos with zero weight in BOTH ranges are dropped before solving (N = combos left; N = 1081 when none are dropped).

## Part 1: hand ranking
eval7.evaluate on 5 board + 2 hole cards for all 1,081 non-colliding combos: **0.42 ms median** over 20 random boards (min 0.33, max 0.50). Negligible.

## Part 2: correctness
(a) Fast terminal values vs the brute-force 1081 x 1081 dense matrix (sign of rank difference times no-shared-card mask; 6 random boards, 3 random range vectors each, showdown and fold values): **max abs difference 6.2e-13**.
(b) Exact best response (per-hand maximisation over the full tree against the average strategy). Exploitability = sum of both players' best-response gains, as % of pot (each range normalised to sum 1; the common "half of this" convention would give half these figures). It falls steadily towards zero in every test below. Median of 5 random boards each.

| Ranges | N | ms/iter (wall) | ms/iter (CPU) | expl% @25 | @50 | @100 | @200 | @500 |
|---|---|---|---|---|---|---|---|---|
| random 300-600 combos each, random weights | 782 | 3.95 | 3.94 | 3.93 | 1.32 | 0.56 | 0.227 | 0.060 |
| both uniform, all combos | 1081 | 5.63 | 5.62 | 3.52 | 1.22 | 0.48 | 0.199 | 0.060 |
| strength-shaped (OOP medium, IP polarised) | 1081 | 5.29 | 5.25 | 6.22 | 1.78 | 0.59 | 0.205 | 0.051 |
| random, cut to top 250 weights each | 441 | 2.37 | 2.36 | 4.11 | 1.35 | 0.57 | 0.227 | 0.062 |
| uniform, cut to 250 each (arbitrary 250, ties) | 250 | 1.51 | 1.51 | 3.32 | 1.17 | 0.43 | 0.164 | 0.038 |
| strength-shaped, cut to top 250 | 500 | 2.69 | 2.68 | 4.80 | 1.22 | 0.31 | 0.078 | 0.012 |

## Part 2: time to reach exploitability thresholds (sum of both BR gains, % of pot), 1 core
Checked every 5 iterations, best-response time excluded from the clock. Median of 5 boards; all 5 of 5 boards reached both thresholds in every row.

| Ranges | iters to <1% | wall / CPU s to <1% | iters to <0.3% | wall / CPU s to <0.3% (worst-of-5 wall) |
|---|---|---|---|---|
| random 300-600 | 65 | 0.259 / 0.258 | 165 | 0.652 / 0.649 (0.68) |
| uniform all | 60 | 0.337 / 0.334 | 140 | 0.789 / 0.789 (0.92) |
| strength-shaped | 75 | 0.402 / 0.401 | 160 | 0.870 / 0.869 (0.93) |
| random, top 250 | 65 | 0.154 / 0.154 | 165 | 0.386 / 0.385 (0.42) |
| uniform, 250 | 60 | 0.091 / 0.090 | 135 | 0.208 / 0.207 (0.21) |
| strength-shaped, top 250 | 60 | 0.163 / 0.162 | 105 | 0.293 / 0.290 (0.32) |

Half a core: double all times (an assumption, not measured). Doubled, <1% takes about 0.5 to 0.8 s for full ranges and 0.2 to 0.33 s for 250-combo ranges; <0.3% takes about 1.3 to 1.8 s for full ranges and 0.4 to 0.8 s for 250-combo ranges. That leaves little of the 2 s for ranking, range updates, import and process overhead.

## Part 3: turn subgame (ESTIMATE, not implemented)
Measured: the same solver on a tiny river tree (check or bet 0.75P or all-in; fold/call/all-in raise; 21 nodes, so slightly bigger than specified because my builder always allows an all-in open) costs 3.5 ms/iter at N = 1081 uniform (0.17% exploitability after 200 iterations). A turn game with 46 river cards needs one such river subgame per card (N about 1035) for each turn leaf that reaches the river (check-check, bet-call, check-bet-call, about 3 pots). Estimate per turn iteration: 46 x 3 x about 3.3 ms, roughly 0.45 s with full ranges and roughly 0.2 s with 250-combo ranges, on one core; double on half a core. About 60+ iterations are needed for ~1%, so tens of seconds. A full turn solve is not feasible in 0.5 s; only a few iterations, coarse hand buckets or far fewer combos would fit. This is a scaling estimate from river timings, not a measured turn solve; turn-level bookkeeping is excluded and the "3 pots" count is a guess.

## What is and is not verified
Verified: fast terminal values match brute force to 6e-13; exploitability (my own exact BR) falls in all 6 setups and is under 0.1% by 500 iterations; timings repeated over 5 boards per setup.
Not verified: the BR code was not cross-checked against an independent solver or known game value; ranges are synthetic (random or hand-shaped), not real game ranges; the 250-cut of uniform ranges picks an arbitrary 250; half-core doubling is an assumption; machine is a shared cloud Xeon so timings are noisy; memory not measured (arrays are small); Part 3 is an estimate only; solves assume the opponent range is known (no range-estimation error, no safe-subgame or re-solving issues).
