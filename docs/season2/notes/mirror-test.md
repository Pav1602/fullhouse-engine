# Mirror test: what beats a table of us, and how we do at tables that adopted one habit

All matches subprocess mode, 400 hands, six rotations, develop scenarios only (`pool/scenarios/mirror_v0.json`, made by `pool/scenarios/make_mirror_v0.py`: `develop_mirror_<x>` = five copies of frozen bundle x plus the hero). BB/100 = hero chips / 400 nominal hands / 1 (BB = 100 chips). Paired per (seed, rotation) against the control hero; interval = 95% bootstrap over the 20 seeds (10,000 resamples). Every record asserted: status ok, seats sum to zero, `bot_errors` empty (0 errors in all 31 arms plus 3 re-runs). Hero bust = hero final stack 0.

## Commands and seeds
```
python3 pool/scenarios/make_mirror_v0.py
results/experiments/mirror/smoke.sh        # 20 hands, seed 1, 7 tables x 6 rotations: 42 matches, 0 failed, ids ev2g, ev2g_2..ev2g_5 kept apart
results/experiments/mirror/run_all.sh      # first arms; run_all2.sh finished the chain (load rule, 4 workers). Arms: results/experiments/mirror/runs/<id>.jsonl.gz, run folders results/runs/mir_<id>
results/experiments/mirror/run_opp.sh      # 5-seed re-run, seeds 1-5, opponents = frozen/ev2g_debug
.venv/bin/python results/experiments/mirror/analyze.py ; .venv/bin/python results/experiments/mirror/analyze_opp.py   # summary.json, summary_opp.json, analysis_out.txt
```
Seeds 1-20 (A, B), 1-5 (re-run). Frozen copies in `results/experiments/mirror/frozen/` (all 34, full list `frozen.sha256`); sha256 prefixes: ev2g a3033ddb7cfd, ev2g_debug 1663ce06beb2, base_flags_off 985421834836, atlas_reraise 7d3595692cc6 (= P1, identical file), atlas_reraise_debug 6ef5ee245700, atlas_steal_all ae75010c09df, atlas_fourbet 496f12a3ffcc, atlas_fourbet_debug 0889b1faa5af, defender_call 3dc5cf7637a0, defender_raise c5f05d20df87, skantbot8 7271dc3e5612. Hero arms used the `_debug` twins of the atlas probes (counters); the opponents are release builds.

## Part A: hero vs five ev2g, minus control hero base_flags_off (control level -18.9 [-20.9, -16.7], bust 0.725)
| hero | diff [95%] | level | bust | fires/100 hero hands | opp fold share to firing | hole |
|---|---|---|---|---|---|---|
| min re-raise (atlas_reraise) | +31.4 [27.1, 35.9] | 12.5 | 0.158 | 16.3 | 0.943 | HOLE |
| fourbet | +27.7 [20.5, 34.8] | 8.8 | 0.442 | 4.6 | 0.940 | HOLE |
| ev2g_debug | +15.5 [11.1, 19.6] | -3.4 | 0.408 | rr 13.2, steal 3.9 | | HOLE |
| defender_raise | +13.9 [3.9, 24.2] | -5.0 | 0.867 | no counters | | HOLE |
| squeeze | +8.3 [4.7, 12.5] | -10.5 | 0.517 | 3.7 | 0.963 | no |
| stab | +4.8 [1.3, 8.5] | -14.1 | 0.658 | 2.4 | 0.923 | no |
| defender_call | +3.9 [-2.8, 11.7] | -15.0 | 0.933 | no counters | | no |
| barrel / skantbot8 | +1.9 [-0.9, 4.7] each | -17.0 | 0.700 / 0.717 | 1.1 / - | | no |
| float, raise_bet, cbet_small, isolate, cbet_big, value_big | +0.4 to +1.5, all intervals include 0 | -17.4 to -18.5 | 0.71-0.78 | 0.0-3.8 | | no |
| bb_defend | -0.9 [-3.3, 1.7] | -19.8 | 0.758 | 0.1 | | no |
| steal | -6.0 [-8.2, -4.0] | -24.9 | 0.992 | 26.8 | 0.454 | no |
| steal_all | -6.1 [-8.3, -4.1] | -25.0 | 1.000 | 45.9 | 0.573 | no |

Holes by the fixed reading: min re-raise, fourbet, defender_raise (and our own build). Opponent fold share = first reply of each ev2g after the firing, same street, all preflop for these; every responder folded in 84.4% (re-raise) and 92.1% (fourbet) of firings. For defender_raise no firing counter exists; in the 5-seed re-run the ev2g folded to its lone opens 70.3% (n = 976).
Opponent side, re-run (ev2g_debug x5, per 100 opponent hands, hands 1-100 vs 301-400): re-raise firings 11.1 -> 13.9 (vs re-raise hero), 10.6 -> 12.7 (fourbet), 11.2 -> 16.4 (defender_raise): they do not fall. Steal firings 5.1 -> 3.0, 4.7 -> 3.6, 4.4 -> 3.7: they fall.

## Part B: ev2g_debug minus base_flags_off at tables of five copies of x
| table x | diff [95%] | ev2g / base level | bust ev2g / base | re-raise per 100h, 1-100 / 301-400 | steal per 100h, 1-100 / 301-400 | opp fold when fired: re-raise opener / steal all-fold, responder | holds up |
|---|---|---|---|---|---|---|---|
| ev2g | +15.5 [11.1, 19.6] | -3.4 / -18.9 | .408 / .725 | 12.5 / 14.2 | 5.2 / 3.3 | .896 / .001, .517 | yes |
| atlas_reraise | +8.9 [5.5, 12.2] | -11.5 / -20.5 | .475 / .775 | 9.1 / 11.2 | 6.2 / 3.0 | .870 / .001, .635 | yes |
| atlas_steal_all | +70.6 [59.5, 82.1] | 71.9 / 1.3 | .283 / .608 | 18.4 / 41.1 | 1.3 / 0.0 | .968 / .000, .136 | yes |
| atlas_fourbet | -1.5 [-6.6, 3.8] | -12.0 / -10.6 | .742 / .733 | 4.8 / 2.4 | 5.1 / 2.4 | .030 / .009, .086 | yes |
| defender_call | +7.5 [-10.0, 25.0] | 28.8 / 21.2 | .642 / .692 | 0.4 / - | 1.1 / - | 0 (n=22) / 0 (n=63) | yes (wide) |
| defender_raise | +7.9 [-6.8, 23.8] | 1.2 / -6.6 | .825 / .875 | 0.5 / - | 1.1 / - | 0 (n=29) / 0 (n=62) | yes (wide) |
| base_flags_off | +18.3 [9.4, 26.9] | 19.9 / 1.6 | .458 / .558 | 9.0 / 18.9 | 5.4 / 3.1 | .915 / .009, .078 | yes |

"Holds up" (interval not wholly below -5) is met at all seven tables; at the two defender tables the interval is about 35 BB/100 wide and says little. Symmetry check at the five-ev2g table: ev2g level -3.4 [-6.9, -0.1], not zero (interval just excludes 0); the hero is the debug build with a different id, so a small identity or seat effect is possible; I did not isolate it. At the control table the base hero is +1.6 [-3.6, 6.4].

## Part C: six of us vs control (hero base_flags_off, five base_flags_off)
| | players left at hand 100 / 200 / 300 / 400 | hero bust | all-seat bust | chip share in big hands* |
|---|---|---|---|---|
| six of us (hero ev2g_debug) | 5.26 / 4.69 / 4.17 / 3.74 | .408 | .376 | .179 |
| control | 4.38 / 3.42 / 2.87 / 2.60 | .558 | .567 | .271 |

*Proxy: hands whose total net transfer (sum of positive per-hand nets) is >= 5,000 chips, share of all chips transferred; pot sizes are not stored.
Hero ev2g re-raises / steals per 100 hero hands by band 1-100, 101-200, 201-300, 301-400: six of us 12.5, 12.9, 13.4, 14.2 / 5.2, 3.4, 3.4, 3.3.

## Did not go as specified
- Control-table firings: base_flags_off has no counters, so the hero comparison there is not available; the stand-in is ev2g_debug at that table (re-raise 9.0, 11.9, 15.8, 18.9; steal 5.4, 3.6, 3.5, 3.1).
- "Defender bot types": only two exist (defender_call, defender_raise); blind_caller/raiser were not used.
- Opponent counters were collected in a separate 5-seed re-run (3 habits), not the main arms. defender_raise has no firing counter.
- Machine load: the first arms ran at 8 and then 5 workers; after the coordinator's instruction (4 workers, wait for load < 22) the rest did, except `A_steal_all`, already running at 5. Matches all completed.
- Top three habits taken as the three profitable habit probes/defenders (min re-raise, fourbet, defender_raise); ev2g_debug is the opponents' own build.
