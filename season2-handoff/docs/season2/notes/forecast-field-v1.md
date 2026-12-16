# Forecast field v1: our build against forecast bots (container)

All matches: docker-pool (official flags, no network), `--workers 4` in total, 400 hands, 2026 engine, hero key `hero`, seats sum to zero asserted, bootstrap over seeds with rotations averaged within a seed. Heroes: `ev3g_debug` (frozen, sha in `ev3/frozen/frozen.sha256`) and base = `results/gate1/frozen/ev2g_debug` (control of the real-code bench). Bot hashes: `results/experiments/forecast/SHA256.txt`. Code: `results/experiments/forecast/` (`fc.py`, `fcworker.py`, `mk_part*.py`, `fcreport.py`, `part3_report.py`); raw `matches.jsonl.gz` per run there. Split as fixed: develop t01 t03 t05 t06 t08 t09 t11 t12 + the real entrant; validation t02 t04 t07 t10 (never seated with our bot). The host was heavily loaded by other jobs (1-minute load 25-160) throughout, so all timings are upper bounds.

## Part 1: qualification (each bot vs the five reference bots, seed 1, 400 hands)
| bot | status | hands | errors (kinds) | timeouts | illegal replies | slowest decision s | peak mem MB | chips |
|---|---|---|---|---|---|---|---|---|
| t02_adaptive | ok | 400 | - | 0 | - | 0.0351 | 17.7 | 32870 |
| t03_rebuild | ok | 400 | - | 0 | - | 0.0389 | 17.3 | -10000 |
| t01_theory | ok | 400 | - | 0 | - | 0.0215 | 29.8 | 19700 |
| t04_counter | ok | 400 | - | 0 | - | 0.0449 | 16.9 | -10000 |
| t05_antiaggro | ok | 400 | - | 0 | - | 0.0042 | 16.7 | -10000 |
| t07_survivor | ok | 400 | - | 0 | - | 0.0446 | 16.6 | -10000 |
| t08_tables | ok | 400 | - | 0 | - | 0.0617 | 28.5 | 10900 |
| t09_pressure | ok | 400 | - | 0 | - | 0.0046 | 16.3 | -10000 |
| t06_equity | ok | 400 | - | 0 | - | 0.2056 | 28.2 | 30236 |
| t11_weekend_a | ok | 400 | - | 0 | - | 0.0075 | 8.8 | 23180 |
| t10_value | ok | 400 | - | 0 | - | 0.0161 | 16.4 | 15230 |
| t12_weekend_b | ok | 400 | - | 0 | - | 0.0083 | 8.6 | 25474 |
| aurelien_v2 | ok | 400 | {'timeout': 246, 'Expecting value': 6, 'Bot process died': 1, '[Errno 32] Broken pipe': 75} | 246 | - | 95.1531 | 189.7 | -1050 |

t01 and t02 were present and unchanged for 20 minutes before they were run (hashes in `SHA256.txt`). Illegal replies are judged by `fcworker.py` from request and reply (engine corrects them silently); none found. Memory = cgroup `memory.peak` of the bot's container after the match. No forecast bot logged an error (so none of the "one error per match" cases showed here).

**The real entrant (`aurelien_v2`, `bots/v2/bot.py`, read first: imports math, os.path, random, numpy only; reads `data/*.npz`) loads but is NOT qualified:** 246 of its 328 decisions timed out and the process died, with host load 160 (first run under load 92 also: 328 timeouts). A CPU probe inside the container (`cpu_probe.py`, five typical states) shows 2.5 to 9.5 CPU seconds per decision and 7.6 s of CPU to import, against a 2 s limit and 0.5 CPU; host load may inflate this but not by a factor of four. It acts as an auto-folder, so it is excluded from Parts 2 to 4 (a call by me; rerun on a quiet machine to overrule). Develop pool for Parts 2 and 4 is therefore the eight forecast bots.

## Part 2: develop forecast field (lineups `pool/scenarios/forecast_dev_v1.json`, rule in the file; seeds 101-124, all fresh)
| arm | level BB/100 [95% over seeds] | bust rate |
|---|---|---|
| ev3g | +14.4 [+5.3, +23.1] | 0.625 |
| base (ev2g) | +15.1 [+7.8, +22.2] | 0.611 |
| ev3g - base (paired) | -0.6 [-6.8, +6.0] | |

Matches 288, failed (not ok or opponent load error) 0, matches with any bot_errors entry at any seat 0 (hero entries 0), hero worst host decision 0.034 s.

Errors by bot: none

Counters per 100 hero hands (ev3g; base fires 10.79 / 16.25 / 0.00 for re-raise / steal / re-raise back):

| rung | fires /100 | rows | opponents' answer |
|---|---|---|---|
| re-raise (`ev.fired`) | 10.62 | 3229 | opener folds 57% |
| steal (`evs.fired`) | 16.61 | 5053 | responders fold 71%, all fold 57% |
| re-raise back (`ev4.fired`) | 0.80 | 244 | re-raised opponent folds 34% |

Opponents' re-raises of our opens (`ev4.trig`, ev3g): 6.86 per 100 hero hands (2086 rows); ev3g's final action was fold in 83% of them; the base logic alone would have folded in 94%.

| bot | its own mean BB/100 vs ev3g (matches) | vs base | ev3g mean with the bot (matches) | without | base mean with | without |
|---|---|---|---|---|---|---|
| t01_theory | +5.9 (84) | +1.7 (84) | +15.5 (84) | +12.9 (60) | +16.4 (84) | +13.3 (60) |
| t03_rebuild | +11.9 (96) | +11.2 (96) | +10.2 (96) | +22.8 (48) | +12.2 (96) | +20.9 (48) |
| t05_antiaggro | -10.7 (78) | -10.3 (78) | +8.3 (78) | +21.7 (66) | +15.3 (78) | +14.8 (66) |
| t06_equity | +6.5 (90) | +3.3 (90) | +13.9 (90) | +15.3 (54) | +15.4 (90) | +14.6 (54) |
| t08_tables | -7.1 (96) | -4.5 (96) | +18.5 (96) | +6.3 (48) | +17.1 (96) | +11.1 (48) |
| t09_pressure | -10.2 (96) | -3.1 (96) | +17.4 (96) | +8.5 (48) | +16.6 (96) | +12.0 (48) |
| t11_weekend_a | -8.3 (84) | -11.0 (84) | +12.1 (84) | +17.7 (60) | +11.6 (84) | +19.9 (60) |
| t12_weekend_b | -11.5 (96) | -13.0 (96) | +18.2 (96) | +6.9 (48) | +15.9 (96) | +13.4 (48) |

**Reading (corrected): the base here is `ev2g`, the previous build, not last season's bot. `ev3g` minus `ev2g` (-0.6 [-6.8, +6.0] here) measures the third rung and the two guards only; it does not test the +10 reading about last season's bot (see the `skantbot8` section below).** Both heroes bust in about 62% of matches here (real-code tables: 23-37%).

## Part 3: ladder without us (30 tables, 12 qualified forecast bots, each exactly 15 matches; `mk_part3.py`; seeds 201-230)
| rank | bot | matches | mean BB/100 [95% over matches] | busts | errors |
|---|---|---|---|---|---|
| 1 | t02_adaptive | 15 | +44.8 [+21.6, +67.1] | 2 | 0 |
| 2 | t09_pressure | 15 | +12.3 [-11.7, +39.5] | 9 | 0 |
| 3 | t08_tables | 15 | +7.7 [-22.3, +40.4] | 11 | 0 |
| 4 | t03_rebuild | 15 | +6.4 [-16.1, +32.4] | 8 | 0 |
| 5 | t01_theory | 15 | +0.8 [-17.7, +25.9] | 9 | 0 |
| 6 | t06_equity | 15 | -5.0 [-25.0, +25.0] | 13 | 0 |
| 7 | t11_weekend_a | 15 | -7.3 [-23.5, +17.1] | 11 | 0 |
| 8 | t07_survivor | 15 | -9.2 [-25.0, +15.0] | 13 | 0 |
| 9 | t12_weekend_b | 15 | -10.8 [-23.9, +4.4] | 11 | 0 |
| 10 | t05_antiaggro | 15 | -12.1 [-25.0, +10.8] | 13 | 0 |
| 11 | t04_counter | 15 | -13.7 [-24.1, -0.1] | 11 | 0 |
| 12 | t10_value | 15 | -13.8 [-22.7, -2.4] | 10 | 0 |
matches ok 30, failed 0

Top five develop bots by this ranking (t02 is validation): t09, t08, t03, t01, t06; no interval separates ranks 2 to 11 (15 matches each).

## Part 4: forecast tough table (t09, t08, t03, t01, t06; seeds 301-324)
| arm | level BB/100 [95% over seeds] | bust rate |
|---|---|---|
| ev3g | +4.2 [-3.6, +12.9] | 0.688 |
| base (ev2g) | -2.0 [-9.4, +5.8] | 0.715 |
| ev3g - base (paired) | +6.2 [+1.0, +11.2] | |

Matches 288, failed (not ok or opponent load error) 0, matches with any bot_errors entry at any seat 0 (hero entries 0), hero worst host decision 0.052 s.

Errors by bot: none

Counters per 100 hero hands (ev3g; base fires 12.63 / 11.97 / 0.00 for re-raise / steal / re-raise back):

| rung | fires /100 | rows | opponents' answer |
|---|---|---|---|
| re-raise (`ev.fired`) | 11.61 | 3375 | opener folds 61% |
| steal (`evs.fired`) | 11.61 | 3376 | responders fold 54%, all fold 39% |
| re-raise back (`ev4.fired`) | 1.07 | 312 | re-raised opponent folds 38% |

Opponents' re-raises of our opens (`ev4.trig`, ev3g): 8.71 per 100 hero hands (2532 rows); ev3g's final action was fold in 82% of them; the base logic alone would have folded in 94%.

| bot | its own mean BB/100 vs ev3g (matches) | vs base | ev3g mean with the bot (matches) | without | base mean with | without |
|---|---|---|---|---|---|---|
| t01_theory | +0.7 (144) | +4.5 (144) | +4.2 (144) | - | -2.0 (144) | - |
| t03_rebuild | +2.6 (144) | +0.9 (144) | +4.2 (144) | - | -2.0 (144) | - |
| t06_equity | -2.7 (144) | +1.9 (144) | +4.2 (144) | - | -2.0 (144) | - |
| t08_tables | -4.9 (144) | -5.2 (144) | +4.2 (144) | - | -2.0 (144) | - |
| t09_pressure | +0.2 (144) | -0.2 (144) | +4.2 (144) | - | -2.0 (144) | - |

Part 4: `ev3g` minus `ev2g` is +6.2 [+1.0, +11.2]; as in Part 2 it measures the third rung and the two guards only. "base" in the tables of Parts 2 and 4 is `ev2g`. The "with/without" columns are empty because the table is fixed.

## Item 1: `skantbot8` on the develop forecast field (seeds 101-124)
Hero `results/gate1/frozen/skantbot8` (bot.py sha256 7271dc3e..., as in `gate1/frozen/SHA256`), same lineups, seeds, match ids and rotations as Part 2; `fp2_skb8`, `fcmore.py`. 144 matches, 0 failed, 0 matches with a timeout or error at any seat (nothing to re-run).

| arm | level BB/100 [95%] | bust |
|---|---|---|
| `skantbot8` | -1.9 [-10.3, +7.3] | .660 |
| `ev3g` | +14.4 [+5.3, +23.1] | .625 |
| `ev2g` | +15.1 [+7.8, +22.2] | .611 |

Paired: `ev3g` minus `skantbot8` **+16.3 [+4.3, +27.1]**; `ev2g` minus `skantbot8` +17.0 [+6.2, +27.4]; `ev3g` minus `ev2g` -0.6.
Reading (fixed): 10 to 25 means about half of the edge is kept against this field. The interval runs from +4.3 (mostly gone) to +27.1 (mostly kept). `ev3g` adds nothing over `ev2g` here; the gain over `skantbot8` is already in `ev2g`.

## Item 2: `ev4_debug` (formula corrections) on the develop field (seeds 101-124)
Hash 8c03db8a... equals `frozen.sha256`. `fp2_ev4`: 144 matches, 0 failed, 0 with a timeout or error at any seat. Level +17.4 [+8.5, +26.4], bust .604 (`ev3g` +14.4, bust .625). **`ev4` minus `ev3g`: +3.0 [-5.5, +12.4]**: point estimate at the +3 bar, interval includes zero, so by the fixed reading the result is **unresolved**.

| rung (`ev4`) | fires /100 hero hands | rows | opponents' answer |
|---|---|---|---|
| re-raise | 14.11 | 4348 | opener folds 59% |
| steal | 14.29 | 4405 | responders fold 69%, all fold 59% |
| re-raise back | 1.11 | 343 | re-raised opponent folds 41% |
| opponents' re-raises of our opens | 6.07 | 1872 | we fold in 76% |

## Item 2b: `ev4p_debug` (pooled start rate) on the develop field (seeds 101-124)
Hash 43c045b3... equals `frozen.sha256`. `fp2_ev4p`: 144 matches, 0 failed, 0 with a timeout or error at any seat. Level +20.3 [+10.6, +30.0], bust .535. **`ev4p` minus `ev3g`: +5.9 [-4.0, +16.9]; `ev4p` minus `ev4`: +2.9 [-5.4, +11.1].** Interval includes zero: **unresolved** by the fixed reading (not below -3, not clearly above +3). Bust rates: `ev3g` .625, `ev4` .604, `ev4p` .535.

| rung (`ev4p`) | fires /100 hero hands | rows | opponents' answer |
|---|---|---|---|
| re-raise | 12.58 | 4264 | opener folds 59% |
| steal | 13.54 | 4590 | responders fold 69%, all fold 58% |
| re-raise back | 1.12 | 381 | re-raised opponent folds 47% |
| opponents' re-raises of our opens | 5.86 | 1986 | we fold in 75% |

## Item 3: `skantbot8` on the forecast tough table (seeds 301-324)
Table `t09, t08, t03, t01, t06` as Part 4. `fp4_skb8`: 144 matches, 0 failed, 0 with a timeout or error at any seat.

| arm | level BB/100 [95%] | bust |
|---|---|---|
| `skantbot8` | -13.7 [-17.9, -9.0] | .792 |
| `ev3g` | +4.2 [-3.6, +12.9] | .688 |
| `ev2g` | -2.0 [-9.4, +5.8] | .715 |

Paired: `ev3g` minus `skantbot8` **+17.9 [+8.3, +27.8]**; `ev2g` minus `skantbot8` +11.7 [+3.2, +20.2]. With the same bands as item 1, 10 to 25 is about half of the edge kept; here `ev3g` is the only build whose own level is not below zero.

## Item 4: `ev3sc_debug` (postflop stab and c-bet) on the develop field (seeds 101-124)
Hash e5f5f1f7... equals `frozen.sha256`. `fp2_ev3sc`: 144 matches, 0 failed, 0 with a timeout or error at any seat. Level +15.6 [+6.7, +24.6], bust .590. **`ev3sc` minus `ev3g`: +1.2 [-7.0, +9.8]** (measurement only).

| postflop bet | fired /100 hero hands (count) | opponents' answers fold / call / raise | fold rate |
|---|---|---|---|
| stab (turn and river) | 3.83 (1209) | 653 / 455 / 99 | 54% |
| c-bet | 0.89 (280) | 89 / 167 / 24 | 32% |
