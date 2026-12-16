# Probe: unconditional preflop re-raise, ceiling against house agents

A measurement of a ceiling, not a feature. Feature `probe_reraise` (`s9/features.py`): preflop, exactly one raise, no calls, our first action: re-raise whatever our cards. Variants: P1 = min raise, any hand; P2 = 3x the open, any hand; P3 = min raise, top 50% of hands (Chen score, 670 of 1326 combos). Everything else is the base. A = debug build of the variant (identical decisions to release, checked: paired diff exactly 0). B = `bots/variants/base_flags_off` (byte-identical to `bots/skantbot9/bot.py`). Flags off: 15 passed (see end).

## Commands
```
.venv/bin/python tools/bundle.py --flags probe_reraise=min:any --name P1      # 3x:any -> P2, min:top50 -> P3; add --debug and name P1_debug etc.
BENCH_COLLECT_DBG=1 BENCH_PROBE_COLLECT=1 .venv/bin/python -m bench.compare --a bots/variants/P1_debug --b bots/variants/base_flags_off \
  --tables results/experiments/probe_reraise/tables.json --seeds 40 --hands 400 --workers 10 --run-id probe_P1 --out-dir results/experiments/probe_reraise/P1
# P2, P3: --seeds 10 --workers 6 (cut from 40 mid-run on instruction; matches already done were reused; seeds above 10 are ignored)
# reference bots: --a bots/variants/P1_debug ... --tables .../tables_ref.json --seeds 20 --workers 6 --run-id probe_R1
.venv/bin/python results/experiments/probe_reraise/analyze.py ; .venv/bin/python results/experiments/probe_reraise/analyze2.py P1 P2 P3 R1
```
Raw: `results/experiments/probe_reraise/{P1,P2,P3,R1}/` (compare.json, matches.jsonl.gz), `attempts_<run>.csv` (one row per probe attempt), `break_even_<run>.csv`, `summary*.json`, `run_all.sh`, `run_rest.sh`. Tables: the five DEVELOP tables of `house_v0.json` with lineups drawn at seed 1 and then fixed (so "mixed" is one fixed lineup, not redrawn per seed). 6 rotations, 400 hands. Intervals: bootstrap over (table, seed) clusters.

## Paired difference, BB/100 [95%] (A minus B)
| table | P1 (40 seeds) | P2 (10 seeds) | P3 (10 seeds) | B arm (P1 / 10 seeds) |
|---|---|---|---|---|
| neutral | +68.0 [58.6, 76.9] | +39.5 [16.2, 59.5] | +19.1 [1.4, 37.4] | 8.1 / 15.2 |
| tight | +58.5 [52.1, 64.8] | +40.2 [29.4, 50.6] | +25.4 [14.5, 38.0] | 9.2 / 1.7 |
| loose | +63.6 [55.4, 71.8] | +53.6 [40.1, 68.3] | +32.4 [20.0, 45.9] | 16.9 / 16.6 |
| aggressive | +70.3 [62.1, 78.3] | +37.8 [20.5, 51.6] | +16.9 [6.6, 27.4] | 5.1 / 14.7 |
| mixed | +69.2 [60.4, 77.9] | +40.4 [20.7, 61.1] | +21.9 [7.0, 36.8] | 11.3 / 11.8 |
| size/filter contrast, same seeds | | P2 minus P1: -21.7 [-26.8, -16.5] | P3 minus P1: -40.8 [-46.9, -34.8] | |

Bust rate (A / B) and share of matches ending with the largest stack: P1 0.083-0.146 / 0.49-0.60, top stack 0.79-0.85 / 0.23-0.32; P2 0.22-0.33 / 0.50-0.60, top 0.58-0.75; P3 0.20-0.35 / same B, top 0.43-0.52. Pooled: P1 0.129 vs 0.538; P2 0.287 vs 0.547; P3 0.283 vs 0.547. Zero errors or timeouts.

## What the opponents do
| | P1 | P2 | P3 |
|---|---|---|---|
| attempts (per 100 hands the hero was still alive) | 149,182 (35.9) | 32,161 (36.1) | 16,699 (18.4) |
| opener folds | 0.827 [0.825, 0.828] | 0.832 [0.828, 0.836] | 0.833 [0.828, 0.839] |
| opener folds, among those who could answer | 0.836 | 0.839 | 0.837 |
| opener calls / raises again / all-in | 7.3% / 8.3% / 0.7% | 7.1% / 7.8% / 1.0% | 7.2% / 8.7% / 0.4% |

(Opener fold rate by table: 0.818 to 0.839, P1.) **Size does not change folding**: min (about 1.6x the open) 0.836, 3x 0.839. (An opener already all-in cannot answer: 1.1% of attempts.) Attempts per 100 hero-alive hands by players at the table, P1: 6 = 38.7, 5 = 39.6, 4 = 39.6, 3 = 37.3, heads-up = 20.6.

## Mean hero net per attempt (chips; BB = 100), P1
All 197 [192, 202]. Opener folds (82.7%) +308; calls (7.3%) -314; raises again (8.3%) -378; all-in (0.7%) -340. When re-raised again the hero folds 98.7% of the time (mean -419) and the rare continues average +2846 (n small). Those losses cancel 10% of the gross gains. Called: in position -104 (n 4,046), out of position -439 (n 6,811); by hand group (ten groups by Chen rank) -134 to -447, no clean slope (about 1,000 per group, SE about 90). Of 15,200 attempts that reached the flop or a showdown, 62% lost; mean -223 (showdowns -428).

## Break-even opener fold rate (point 3)
From measured branches: f* = -V_continue / (V_fold - V_continue). Overall P1: V_fold +308, V_continue -330, **f* = 0.52** against observed 0.83; P2 0.68 (V_continue -627); P3 0.54. P1 f* by hand group (1 strongest .. 10 weakest), cells n >= 100 (full table `break_even_P1.csv`):
| position | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| button | 0.00 | .52 | .52 | .36 | .28 | .58 | .52 | .29 | .54 | .49 |
| cutoff | .20 | .23 | .49 | .26 | .08 | .63 | .59 | .54 | .42 | .53 |
| earlier | .82 | .62 | .47 | .33 | .64 | .70 | .65 | .75 | .67 | .46 |
| small blind | .23 | .60 | .54 | .40 | .57 | .50 | .55 | .56 | .46 | .58 |
| big blind | .36 | .55 | .55 | .57 | .63 | .42 | .56 | .60 | .60 | .61 |

Cells are noisy (about 100 continues each); read them as "about 0.5 to 0.6, lower late in position", not as per-cell facts. Treat them as conditional on house-agent continue behaviour.

## Does the fold rate drift? (point 4)
Raw: 0.790 in hands 0-99, 0.849 in hands 300-399. Holding opener type, players, opener stack, opener position and hero stack in strata: P1 +0.2 points [-1.4, +2.9]; exposure bins (5-14, 15-29, 30+ prior re-raises of that opener in that match, versus 0-4): +0.2, +0.7, +0.1 points, all intervals include 0. **It is who survives, not learning.** P2 (10 seeds) shows +4.2 [+0.7, +8.2] for early/late; P3 +1.0 [-2.8, +7.6]. One nominally significant interval among the three variants is not enough to call drift, and P1 with four times the data says 0; not confirmed.

## Where the bust drop comes from (point 5)
Net swings of 20 / 50 big blinds per 100 hero-alive hands (all-in flags were not recorded, so this is a proxy). P1: losses >= 50 BB 0.22 vs 0.33 in B, wins 0.26 vs 0.61; so fewer big pots both ways, not more wins. The larger stack carries the rest. Mean hero stack at hands 50 / 100 / 200 (alive share at 200):
| | 50 | 100 | 200 |
|---|---|---|---|
| P1 arm | 13,805 | 17,616 | 26,512 (0.88) |
| B arm | 10,207 | 10,617 | 11,943 (0.60) |

The probe wins small uncontested pots early (+308, about 0.3 BB each, 36 per 100 hands), builds a stack by hand 50, then plays fewer coin-flip pots.

## Reference bots (point 6): the effect reverses
P1 vs `reference_bots` (aggressor, mathematician, ref_bot_2, shark, template), 20 seeds: A -8.6 [-13.2, -3.8], B +15.1 [8.1, 22.3], **difference -23.7 [-31.6, -16.7]**; hero bust 0.60 vs 0.36. 1,183 attempts (5.4 per 100 hero-alive hands); not one opener folded; 80% re-raised (876 raises, 67 all-ins); mean net -775 per attempt. Table `reference_bots` (one fixed lineup, one table).

## Reading
1. Against house agents unconditional re-raising is worth about +60 to +70 BB/100 at minimum size, with fold 83% and break-even 52%. That is a ceiling for a population that folds to a re-raise, nothing more.
2. Size matters negatively: 3x folds no more often and costs more when called or re-raised (V_continue -627 vs -330): about -22 BB/100.
3. The hand filter matters negatively: top50 halves the attempts and the gain (-41 BB/100); folding is hand-blind, so the weak hands' folds are free profit.
4. What goes wrong: 62% of flops seen lose; calls and re-raises cost -314 / -378 each; the reference bots never fold.
5. Limits: P2/P3 at 10 seeds show a 3x worse-than-min size ordering and the filter ordering clearly, but cannot resolve per-table differences or sub-5-point drift; the 40-seed P1 intervals are tight but cover only the house family.

Tests: `.venv/bin/python -m pytest tests/test_s9_base.py -q` with flags off: 15 passed in 42 s (run after the feature code and bundler change).
