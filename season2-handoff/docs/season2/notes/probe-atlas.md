# Probe atlas: where the money is, one crude habit at a time

Measurements of ceilings, not features. Each probe is a build-time flag in `s9/probes_atlas.py` (any hand, cards ignored; legality guard and a counter on every override; afterwards the base plays on unchanged). Paired against the unchanged bot (`atlas_base`, identical to `bots/skantbot9/bot.py`): 20 seeds, 6 seat rotations, 400 hands, six tables (five develop tables with the fixed lineups of `probe_reraise/tables.json`, plus `reference_bots`). Difference in BB/100, 95% bootstrap interval over (table, seed) clusters. Pooled = the five house tables (100 clusters). Subprocess mode, 8 matches at a time. Probes fire only where the base would act differently: the `from_*` counters in `summary.json` give the base action (steal: 38,772 base folds, 23,334 base raises of another size).

## Commands
```
.venv/bin/python tools/bundle.py --flags steal=on --name atlas_steal; same with --debug --name atlas_steal_debug   # likewise the other flags
results/experiments/atlas/run_all.sh                       # base arm once, then each probe's A arm (run_probe.py <name>); resumes finished matches
.venv/bin/python results/experiments/atlas/analyze.py [probe]   # summary.md / summary.json, or one interim row
.venv/bin/python results/experiments/atlas/steal_attempts.py steal steal_all
.venv/bin/python tools/bundle.py --flags steal=on,steal_all=on,probe_reraise=min:any --name atlas_all   # then run_probe.py all
.venv/bin/python -m bench.compare --a bots/variants/atlas_steal --b bots/variants/atlas_base --tables results/experiments/atlas/tables_mixed.json --seeds 3 --hands 200 --workers 4 --mode docker --out-dir results/experiments/atlas/docker_steal
```
`bench.compare` always runs both arms, so it cannot reuse the base arm; `run_probe.py` builds the same specs and runs one arm. Base tests: `tests/test_s9_base.py` 15 passed (run in a scratch copy so `bots/skantbot9/` was not rewritten). Collector coverage: all 720 A-arm matches of every arm carry both records.

## Atlas, ranked by pooled house gain (BB/100)
| probe | house pooled [95%] | reference_bots [95%] | fires/100h (house) | opp fold (house) | bust A/B (house) |
|---|---|---|---|---|---|
| probe_reraise (min, any hand; other worker, 40 seeds, `probe-reraise-ceiling.md`) | about +66 (+58.5 to +70.3 by table) | -23.7 [-31.6, -16.7] | 35.9 | 83% | 13% / 54% |
| steal | +11.7 [8.1, 15.4] | +31.0 [21.9, 40.0] | 41.1 | 78% | 49% / 54% |
| steal_all | +7.4 [2.8, 11.9] | +30.0 [17.5, 42.7] | 51.2 | 81% | 55% / 54% |
| stab | +1.6 [-1.2, 4.4] | +0.8 [-0.9, 2.5] | 5.0 | 48% | 55% / 54% |
| fourbet | +1.3 [-1.7, 4.3] | -13.2 [-19.2, -6.9] | 1.9 | 54% | 55% / 54% |
| cbet_small | +0.4 [-2.7, 3.5] | +0.9 [-1.4, 3.3] | 3.6 | 32% | 54% / 54% |
| isolate | +0.1 [-0.0, 0.3] | -2.7 [-8.4, 2.9] | 0.0 (14 firings) | 75% | 54% / 54% |
| squeeze | -1.3 [-4.9, 2.4] | +0.6 [-1.1, 3.1] | 1.6 | 83% | 55% / 54% |
| cbet_big | -1.4 [-4.2, 1.3] | +1.7 [-0.5, 3.7] | 3.6 | 55% | 55% / 54% |
| float | -5.3 [-8.4, -2.2] | -1.5 [-4.5, 0.8] | 4.5 | 38% | 59% / 54% |
| barrel | -10.3 [-13.6, -7.1] | +0.7 [-1.9, 2.8] | 6.7 (turn 3.6, river 3.1) | 24% | 67% / 54% |
| raise_bet | -19.4 [-23.2, -15.8] | -9.1 [-14.3, -4.4] | 7.9 | 6% | 77% / 54% |

Per-table values, opponents' call and raise rates, mean net per firing by response, and the turn/river split of `barrel` (turn +215 chips per firing, river +407, both with 23 to 24% folds) are in `results/experiments/atlas/summary.md` and `summary.json`. The probe's paired difference for `barrel` is for both streets together (one flag). The reference-table fold rates for steals are 95%; `isolate` fires 7.7 per 100 hands only on the reference table, because the house agents almost never limp.

## What goes wrong when it loses
- probe_reraise: the reference bots never fold (80% re-raise, mean -775 per attempt), so the hero busts 60% of the time.
- steal: the big blind calls 28% to 36% of the time on loose and aggressive tables and the weak hands lose when called (groups 7 to 10 average -18 to -103); 11% are re-raised at -190. Worst table: aggressive (+6.9).
- steal_all: from earlier positions more players behind re-raise (13.5% at -209), so on the aggressive table it loses (-5.1).
- isolate: almost nothing to isolate; 14 firings, no conclusion.
- squeeze: re-raised 21% of the time at -977 and called 19% at -620, which cancels the 83% first-reply folds.
- fourbet: when re-raised again (29% of firings, -893) it has put in a min-raise with nothing; on the reference table nobody folds (-13.2).
- cbet_small, cbet_big, stab: the base already bets most of these spots, so the change is small; raises against the bet cost about -1,060 a time.
- barrel: opponents call 69%, and the bet chips go into pots the weak hand loses; the hero bust rate rises from 54% to 67%.
- float: calling a flop bet with any hand and being unable to win the pot later (net -283 per flop call); bust 59%.
- raise_bet: opponents fold only 6% to a min-raise of a flop bet and re-raise or call with the better hand; bust 77%.

## Combined: atlas_all
Included by the rule (pooled interval entirely above zero): steal, steal_all, probe_reraise (min). Seeds 1 to 20 for all, same tables. House: **+68.2 [62.0, 74.2]**; sum of the three parts 83.0 [72.9, 92.9]; combined minus sum -14.8 [-22.3, -7.3]. `steal` is a subset of `steal_all` (the same 2.5 BB raise in three positions), so its gain is counted twice; without it the sum is 71.2 [63.3, 79.0] and combined minus sum is -3.0 [-8.3, 2.4]. So the gains **overlap, they do not add**: the steals add almost nothing on top of the re-raise on the house tables (their opponents' folds are used up by the re-raise's 36 attempts per 100 hands), and no significant interference. Per table combined/sum: neutral 66.9/81.3, tight 78.0/97.7, loose 60.8/83.5, aggressive 72.5/69.6, mixed 62.9/82.7. Firings per 100 hands (house): probe_reraise 35.6, steal 40.3, steal_all 10.9 beyond steal; hero bust 18% against 54% for base. Reference_bots: +3.6 [-9.2, 17.5]; the parts sum to +6.3 without steal (+37.3 with it): re-raise loses 23.7 there and the steals gain 30. Bust on the reference table 65%.

## Container check
`steal` (release build) against base on `develop_mixed`, seeds 1 to 3, 6 rotations, 200 hands, `--mode docker`, 4 workers: **-15.6 [-41.3, 8.1]**, 3 clusters, 36 matches, 0 errors. The direction is not confirmed: the interval is wide and the point estimate is negative. The same 36 specs in subprocess mode give identical chips in all 18 pairs, so the container is not the cause. The same three seeds at 400 hands in the main run average +4.2 (per seed +20.5, -11.2, +3.4); per-seed spread across the 20 seeds on this table runs from -29 to +56 with mean +12.7.

## Caveats
Opponents' response rates are over all opponent actions in the betting round after the firing until the hero acts again. The net per firing is the whole hand's result and is not a counterfactual. `isolate` has no usable firing count on the house tables. The base-arm event capture needed for point 5 of the steal request was not run.

## Interim rows

BB/100, paired against the unchanged bot, 20 seeds, 6 rotations, 400 hands. Pooled = five develop tables (100 clusters), 95% bootstrap interval.

| probe | pooled house diff | per-table diff | reference_bots diff | fires/100h (house) | opp fold / call / raise | bust A / B (house) | written |
|---|---|---|---|---|---|---|---|
| steal | 11.7 [8.1, 15.4] | neutral 9.6 [1.1, 18.8]; tight 17.5 [10.4, 24.4]; loose 12.1 [4.3, 20.5]; aggressive 6.9 [-0.1, 14.3]; mixed 12.7 [4.6, 20.9] | 31.0 [21.9, 40.0] | 41.1 | 78% / 16% / 6% | 49% / 54% | 2026-12-15 20:21 |
| cbet_small | 0.4 [-2.7, 3.5] | neutral -2.0 [-7.1, 2.6]; tight -0.7 [-4.3, 2.8]; loose 2.1 [-5.4, 9.0]; aggressive 4.8 [-2.3, 12.6]; mixed -2.0 [-11.4, 6.1] | 0.9 [-1.4, 3.3] | 3.6 | 32% / 66% / 2% | 54% / 54% | 2026-12-15 20:34 |
| barrel | -10.3 [-13.6, -7.1] | neutral -9.8 [-15.2, -5.0]; tight -9.7 [-13.7, -6.0]; loose -9.9 [-20.0, 0.1]; aggressive -10.2 [-18.2, -3.0]; mixed -12.0 [-20.4, -3.4] | 0.7 [-1.9, 2.8] | 6.7 | 24% / 69% / 7% | 67% / 54% | 2026-12-15 20:34 |

## Incident: broad kill, 2026-12-15 (UTC)

While reordering the chain I ran, in one command, `pkill -f atlas/run_all.sh`, `pkill -f atlas/run_probe.py`, then `pkill -f "bench.runner --worker"`. The last pattern matches every worker's match processes, not only mine. The exact second was not recorded. It lies between about 20:10 and 20:13:50 UTC: after my check showing `results/runs/atlas_base/matches.jsonl` at 527 lines, and before 20:13:50, when the next command rewrote `results/experiments/atlas/run_all.sh`. The command's own shell died with exit code 144.

My run ids live at that time: `atlas_base` only (the 8 in-flight matches of it were affected; it resumed by spec and finished 720/720 at 20:14:55 with 0 failed). Earlier, finished, not live: `atlas_smoke`, `atlas_steal` (6 smoke matches). Any other worker's matches that were running in that window were probably killed: a killed match writes no record, so look for missing keys or `failed` status in your `matches.jsonl` around that time and resume them. I do not know which run ids were affected.

Rule from now on: I stop only my own chain, by its process group or by the path `results/runs/atlas_`.
| stab | 1.6 [-1.2, 4.4] | neutral -1.9 [-7.8, 4.7]; tight 2.3 [-1.4, 6.3]; loose 4.2 [-2.3, 11.2]; aggressive 3.9 [-1.4, 9.0]; mixed -0.8 [-9.0, 7.2] | 0.8 [-0.9, 2.5] | 5.0 | 48% / 50% / 2% | 55% / 54% | 2026-12-15 20:40 |
| squeeze | -1.3 [-4.9, 2.4] | neutral -6.1 [-12.9, 0.9]; tight -1.5 [-6.9, 4.1]; loose 1.2 [-8.7, 12.3]; aggressive 0.6 [-6.0, 7.8]; mixed -0.6 [-9.8, 8.6] | 0.6 [-1.1, 3.1] | 1.6 | 83% / 9% / 9% | 55% / 54% | 2026-12-15 20:46 |

## Steal: per-attempt tables

Analysis only, no new matches. Script: `results/experiments/atlas/steal_attempts.py steal [steal_all]`. Files: `results/experiments/atlas/attempts_steal.csv` (78,984 firings, one row each), `break_even_steal.csv`, `steal_summary_steal.json`. Table size, positions, stacks and hole cards are rebuilt from the stored match records with `bench/decks.py:reconstruct_match`; the rebuilt hand net equals the recorded net for every firing (asserted). Hand groups are 10 Chen-score deciles of the 169 classes (group 1 best), not a published ranking.

Not available, because no hand events were stored: the hero's later actions in the hand (the column says "not recorded"), and any opponent response in the B arm (the base arm was run without the collector). Point 5's comparison against the base's own opens therefore needs a re-run of the base arm and the steal arm with event capture (about 6 minutes each at 8 workers); I did not start it.

| | house (5 tables) | reference_bots |
|---|---|---|
| attempts / hero hands | 62,106 / 151,192 | 16,878 / 30,970 |
| mean net per attempt (chips) | +72 | +106 |
| everyone folded (share, net) | 61%, +129 | 91%, +132 |
| called by one (n, net) | 16,653, +46 | 145, -265 |
| called by several | 711, +125 | 157, -43 |
| re-raised (share, net) | 10.7%, -190 | 5.9%, -205 |
| re-raise cost, BB per 100 hero hands | -8.4 | -6.6 |

- When called, net by hand group (house, group 1 to 10): +415, +152, +54, +112, -2, +6, -103, -18, -58, -68. By position: SB +29, BTN +64, CO +58. In the reference table a call is rare and costly in every position.
- Attempts per 100 hero hands by table size 6, 5, 4, 3, 2 (house): 21.9, 32.1, 51.2, 50.1, 50.0; reference: 18.8, 57.9, 71.4, 64.9, 50.0.
- Break-even (`break_even_steal.csv`, per population, group and position): the all-fold probability at which the mean of the measured branches equals folding (CO and BTN fold = 0, SB fold = -50). A blank or negative value means the steal beats folding even if the opponents always play on. Cells with fewer than 5 attempts are left out.
- Gain from base-fold hands (exact counterfactual: a base fold loses only the posted blind). House: the probe's attempts on hands the base would have folded add 9.96 BB/100 (nominal hands) of the 11.75 paired gain, 85%. The rest comes from hands the base would have raised anyway (size change only; their own net is +11.8 BB/100 but has no counterfactual, so the split is not exact). Reference: 31.56 of 31.03, the size-only hands net slightly negative. The base never calls or checks in these spots.
- Replies to the steal by type and the replier's position (first action only, house): BB folds 56% (loose) to 78% (tight), calls 18% to 36%, re-raises 4% to 8%. BTN and SB fold 86% to 92% and call about 5%. Reference: mathematician, ref_bot_2, shark and template fold 97% to 100% in every seat; `aggressor` never folds, calls about 30% and re-raises about 70%. Full table: `steal_summary_steal.json`, key `by_type_pos`.
| cbet_big | -1.4 [-4.2, 1.3] | neutral -4.0 [-7.6, -0.3]; tight -1.1 [-5.9, 3.5]; loose -2.4 [-10.0, 4.7]; aggressive 4.7 [-1.7, 11.4]; mixed -4.1 [-10.5, 2.3] | 1.7 [-0.5, 3.7] | 3.6 | 55% / 42% / 2% | 55% / 54% | 2026-12-15 20:50 |
| steal_all | 7.4 [2.8, 11.9] | neutral 9.4 [0.3, 18.3]; tight 22.8 [15.9, 29.3]; loose 4.1 [-6.4, 15.3]; aggressive -5.1 [-14.0, 3.5]; mixed 5.9 [-5.6, 16.8] | 30.0 [17.5, 42.7] | 51.2 | 81% / 13% / 6% | 55% / 54% | 2026-12-15 20:55 |

`steal_all` (same script, `attempts_steal_all.csv`, `break_even_steal_all.csv`, `steal_summary_steal_all.json`): house 71,468 attempts, mean net +58, everyone folded 58% (+133), re-raised 13.5% (-209); reference 19,459 attempts, mean net +103, everyone folded 87% (+135), re-raised 8.9% (-161). Gain from base-fold hands: 15.1 BB/100 hero hands (house), 58.6 (reference); base-raise hands are size changes only.

Collector coverage (checked after another worker's brief edit of `bench/runner.py`): for every finished arm all 720 A-arm matches carry both the counter record and the probe record (0 missing); the `BENCH_ATLAS_COLLECT` branch is still in `bench/runner.py` (now an `elif` after the other worker's `BENCH_EV_COLLECT` branch, same effect when only my variable is set).
| float | -5.3 [-8.4, -2.2] | neutral -5.6 [-11.5, 0.7]; tight -4.4 [-8.5, -0.2]; loose -2.2 [-10.5, 6.3]; aggressive -2.2 [-8.0, 3.6]; mixed -12.1 [-20.7, -3.6] | -1.5 [-4.5, 0.8] | 4.5 | 38% / 59% / 2% | 59% / 54% | 2026-12-15 20:59 |
| raise_bet | -19.4 [-23.2, -15.8] | neutral -21.7 [-30.4, -13.0]; tight -15.1 [-21.4, -9.2]; loose -17.0 [-24.8, -9.7]; aggressive -17.1 [-26.5, -8.4]; mixed -26.2 [-35.5, -18.1] | -9.1 [-14.3, -4.4] | 7.9 | 6% / 75% / 19% | 77% / 54% | 2026-12-15 21:04 |
| fourbet | 1.3 [-1.7, 4.3] | neutral -0.9 [-6.2, 4.4]; tight -2.8 [-7.4, 1.9]; loose 10.3 [2.2, 19.0]; aggressive 2.2 [-6.2, 10.4]; mixed -2.6 [-7.2, 2.0] | -13.2 [-19.2, -6.9] | 1.9 | 54% / 18% / 28% | 55% / 54% | 2026-12-15 21:09 |
| isolate | 0.1 [-0.0, 0.3] | neutral 0.0 [0.0, 0.0]; tight -0.1 [-0.3, 0.0]; loose 0.3 [-0.0, 1.0]; aggressive 0.1 [0.0, 0.2]; mixed 0.1 [0.0, 0.4] | -2.7 [-8.4, 2.9] | 0.0 | 75% / 25% / 0% | 54% / 54% | 2026-12-15 21:15 |
