# Real-code bench 2: rung three and squeeze variants against real entries, in containers

Run from `S2` with `pool/qual/bin` and `sandbox_local` first on PATH (container shim), `rc.py` (copied from `results/experiments/realcode/`, unchanged) with `--workers 4 --run-id rc2_<arm>_<scenario>`, driver `results/experiments/realcode2/run_all.sh` (log `run_all.log`, `run_all2.log`), report `report2.py` (-> `report2.md`, `report2.json`). Scenarios `develop_strong` (TOUGH) and `develop_field` (SOFT) of `pool/scenarios/field_v0.json`; seeds 49-72, six rotations, 400 hands, docker-pool, same seeds in every arm; hero key `hero`; seats asserted to sum to zero. Intervals: 95% bootstrap over seeds (rotations averaged within a seed). Raw: `results/runs/rc2_*/matches.jsonl`, gzip copies in `results/experiments/realcode2/rc2_*/`.

Bundles (sha256 of `bot.py`, `SHA256.txt`; none edited):
- control `results/gate1/frozen/ev2g_debug` 1663ce06beb2e5755ef0cecd6d56288de7df3b49cb381e7b1c4ae940617eb271
- rung three `results/experiments/ev3/frozen/ev3_rr_min_ind_debug` b8b47fde862d0022dd61631be868206eb93dd1f4ebee6de74a73d64229e8c563
- ev4_sq `.../ev4_sq_debug` b72d0534493739356d269f80b04d0f97b508fac6de48854b9b555f8f168290d0
- ev4_sqk `.../ev4_sqk_debug` 28e18fa86551c18bb85de079dc10fd739bb721f6ced9b610b9e11aa4591f530b (present when reached; run on both tables)

Did not go as specified: the other job's load rose to 30-45 during the first rung-three TOUGH attempt (6 workers); I killed my own processes by PID and re-ran that arm with 4 workers (resume, same specs; 7 matches already done were kept; the rest re-run). Later arms: start gated on 1-minute load below 19; the load still read 20-30 at the end of some arms (other job). Final: 8 runs x 144 matches, 0 failed, 0 matches with any `bot_errors` entry at any seat, 0 counters missing. Counters: re-raise `ev.fired`, steal `evs.fired`, re-raise back `ev4.fired`, squeeze `sq.fired`; fold rates from the probe rows (`bench/evcollect.py`). "Players" in the squeeze split = hero plus live opponents at the decision; net = whole-hand chips.

## TOUGH (develop_strong), seeds 49-72, 6 rotations, 400 hands

| arm | level BB/100 [95%] | bust | seeds complete | matches (failed) | matches with any bot_errors | errors by bot | hero errors / timeouts | hero worst decision (host) |
|---|---|---|---|---|---|---|---|---|
| control | +54.4 [+38.5, +69.7] | 0.375 | 24 | 144 (0) | 0 | - | 0 / 0 | 0.074 s |
| rung three | +57.7 [+42.6, +72.6] | 0.361 | 24 | 144 (0) | 0 | - | 0 / 0 | 0.048 s |
| ev4_sq | +59.7 [+44.2, +74.4] | 0.347 | 24 | 144 (0) | 0 | - | 0 / 0 | 0.040 s |
| ev4_sqk | +59.6 [+44.1, +75.1] | 0.347 | 24 | 144 (0) | 0 | - | 0 / 0 | 0.038 s |

| difference | BB/100 [95% over seeds] | seeds |
|---|---|---|
| rung three - control | +3.3 [+0.7, +6.1] | 24 |
| ev4_sq - rung three | +2.0 [-10.0, +14.8] | 24 |
| ev4_sqk - rung three | +2.0 [-9.1, +13.5] | 24 |
| ev4_sq - control | +5.3 [-7.1, +18.4] | 24 |
| ev4_sqk - control | +5.3 [-6.4, +17.5] | 24 |

Counters per 100 hero hands and opponent fold rate when fired (re-raise: opener folds; steal: responders' first answers fold / all fold; re-raise back: re-raised opponent folds; squeeze: responders fold / all fold):

| arm | hero hands | re-raise /100 (fold) | steal /100 (resp fold / all fold) | re-raise back /100 (fold) | squeeze /100 (resp fold / all fold) | counter-missing matches |
|---|---|---|---|---|---|---|
| control | 35838 | 27.46 (81%) | 11.87 (68% / 52%) | 0.00 (-) | 0.00 (- / -) | 0 |
| rung three | 35742 | 27.97 (81%) | 12.00 (68% / 52%) | 0.33 (88%) | 0.00 (- / -) | 0 |
| ev4_sq | 36280 | 27.46 (81%) | 12.13 (69% / 54%) | 0.32 (84%) | 1.86 (80% / 55%) | 0 |
| ev4_sqk | 35750 | 27.60 (81%) | 11.86 (69% / 53%) | 0.31 (85%) | 1.59 (79% / 55%) | 0 |

Squeeze firings and mean whole-hand net chips per firing, by players still in the hand at the squeeze (hero + live opponents):

| arm | total (net) | 2 players | 3 players | 4 players | 5 players | 6 players |
|---|---|---|---|---|---|---|
| sq | 674 (+277) | 0 | 390 (+479) | 192 (-35) | 66 (+9) | 26 (+219) |
| sqk | 570 (+316) | 0 | 390 (+414) | 143 (+184) | 33 (+85) | 4 (-2688) |

## SOFT (develop_field), seeds 49-72, 6 rotations, 400 hands

| arm | level BB/100 [95%] | bust | seeds complete | matches (failed) | matches with any bot_errors | errors by bot | hero errors / timeouts | hero worst decision (host) |
|---|---|---|---|---|---|---|---|---|
| control | +65.4 [+53.8, +76.8] | 0.229 | 24 | 144 (0) | 0 | - | 0 / 0 | 0.039 s |
| rung three | +64.0 [+52.6, +74.7] | 0.243 | 24 | 144 (0) | 0 | - | 0 / 0 | 0.044 s |
| ev4_sq | +66.0 [+53.7, +77.5] | 0.236 | 24 | 144 (0) | 0 | - | 0 / 0 | 0.041 s |
| ev4_sqk | +62.8 [+51.4, +73.2] | 0.250 | 24 | 144 (0) | 0 | - | 0 / 0 | 0.043 s |

| difference | BB/100 [95% over seeds] | seeds |
|---|---|---|
| rung three - control | -1.5 [-4.8, +1.1] | 24 |
| ev4_sq - rung three | +2.0 [-3.3, +9.1] | 24 |
| ev4_sqk - rung three | -1.1 [-6.2, +4.3] | 24 |
| ev4_sq - control | +0.6 [-6.2, +8.3] | 24 |
| ev4_sqk - control | -2.6 [-10.1, +4.0] | 24 |

Counters per 100 hero hands and opponent fold rate when fired (re-raise: opener folds; steal: responders' first answers fold / all fold; re-raise back: re-raised opponent folds; squeeze: responders fold / all fold):

| arm | hero hands | re-raise /100 (fold) | steal /100 (resp fold / all fold) | re-raise back /100 (fold) | squeeze /100 (resp fold / all fold) | counter-missing matches |
|---|---|---|---|---|---|---|
| control | 42949 | 8.22 (77%) | 26.60 (82% / 73%) | 0.00 (-) | 0.00 (- / -) | 0 |
| rung three | 42563 | 8.10 (77%) | 27.06 (82% / 74%) | 0.18 (64%) | 0.00 (- / -) | 0 |
| ev4_sq | 42645 | 7.48 (75%) | 27.48 (82% / 74%) | 0.18 (56%) | 0.45 (77% / 46%) | 0 |
| ev4_sqk | 42616 | 7.50 (75%) | 27.94 (83% / 74%) | 0.18 (57%) | 0.38 (75% / 47%) | 0 |

Squeeze firings and mean whole-hand net chips per firing, by players still in the hand at the squeeze (hero + live opponents):

| arm | total (net) | 2 players | 3 players | 4 players | 5 players | 6 players |
|---|---|---|---|---|---|---|
| sq | 190 (+175) | 0 | 93 (+31) | 70 (-86) | 22 (+1388) | 5 (+1194) |
| sqk | 161 (+55) | 0 | 95 (-123) | 59 (+5) | 7 (+2886) | 0 |

T1 (rung three - control >= -3 on TOUGH and on SOFT, point estimates): PASS  [TOUGH +3.3 [+0.7, +6.1], SOFT -1.5 [-4.8, +1.1]]
T2 sq (TOUGH diff vs rung three >= +3 with lower end > 0, SOFT >= -3): FAIL  [TOUGH +2.0 [-10.0, +14.8], SOFT +2.0 [-3.3, +9.1]]
T2 sqk (TOUGH diff vs rung three >= +3 with lower end > 0, SOFT >= -3): FAIL  [TOUGH +2.0 [-9.1, +13.5], SOFT -1.1 [-6.2, +4.3]]

## ev5a against ev3g (container, fresh seeds 73-96)

Same method as above (docker-pool, 400 hands, six rotations, 24 seeds per arm, `--workers 4`, load-gated starts). Seeds 1-72 were used before on one or both tables, so 73-96 are fresh. Scored arms are the debug twins `ev5a_debug` (sha256 6ea4a486...) and `ev3g_debug` (a610a420...); plain bundles `ev5a` (6562263d...) and `ev3g` (490a76bf...); all four match `frozen.sha256`. Commands: `results/experiments/realcode2/ev5a/run_ev5a.sh`, `run_ev5a_twins.sh`; report `report_ev5a.py`/`report_ev5a.txt`; raw in the same folder. 0 failed matches, 0 matches with any `bot_errors` entry at any seat, 0 hero errors or timeouts, hero worst host-side decision 0.047 s, in all four scored runs.

| table | ev5a level (bust) | ev3g level (bust) | ev5a - ev3g BB/100 [95%] | `ev4sq` fired per 100 hero hands (rows) | answers after a firing: first answer of the re-raiser X; all responders |
|---|---|---|---|---|---|
| TOUGH | +59.0 (.306) | +61.3 (.285) | -2.4 [-7.1, +1.8] | 0.233 (94; ev3g 0) | X fold 47, call 23, raise 24; all fold 126, call 40, raise 26 |
| SOFT | +67.4 (.257) | +69.8 (.229) | -2.3 [-6.3, +1.5] | 0.132 (54; ev3g 0) | X fold 16, call 14, raise 20, all-in 4; all fold 58, call 29, raise 21, all-in 4 |

Mean whole-hand net per firing: -529 chips (TOUGH), -733 (SOFT). Hero action at firing: 92 raise and 2 all-in (TOUGH), 50 raise and 4 all-in (SOFT).

**Bar (not below -3 on each table): PASS on both** (-2.4, -2.3, point estimates; both intervals include 0 and reach below -3).

Twin check, seeds 73-75, plain vs debug, per-hand results of all six seats: TOUGH 18 of 18 identical for both bots. SOFT 14 of 18 for both bots; all differences are in seed 75 (rotations 2-5, first divergence from hand 2 to 143), with no errors. Re-running plain `ev3g` on SOFT seed 75 gave 4 of 6 matches different from the first plain run, so seed 75's lineup is not deterministic by itself; the twin is not the cause (cause in the lineup not traced).

## Builds against `ev3g` on the real entries (seeds 73-96, both tables, container)
`fcmore.py`, `report_real3.py`, `vs.py`, `sq_value.py`, queue scripts and gz copies in `results/experiments/realcode2/` (`ev8x/`). Hashes equal `frozen.sha256`. Resumed after the shutdown of 16 Dec (4 matches of `ev8c` soft that the kill had failed were re-run). All 14 arms: 144 matches, 0 matches with a time-out or error at any seat after re-run. BB/100 paired by seed [95%]; bust rate in brackets.

| build | TOUGH minus `ev3g` (bust) | SOFT minus `ev3g` (bust) | no harm (>= -3 both) | gain (tough >= +2, interval > 0) |
|---|---|---|---|---|
| `ev3g` level | +61.3 (.285) | +69.8 (.229) | | |
| `ev6` | -4.1 [-9.2, +0.6] (.326) | +0.7 [-4.2, +6.0] (.243) | no | no |
| `ev4p` | -1.9 [-11.7, +7.2] (.361) | -0.9 [-9.8, +7.5] (.229) | yes | no |
| `ev7b` | -4.3 [-9.9, +0.9] (.326) | +0.1 [-4.7, +5.0] (.264) | no | no |
| `ev8a` | -1.0 [-11.0, +9.2] (.354) | +1.9 [-7.9, +11.3] (.208) | yes | no |
| **`ev8b`** | **+16.5 [+6.4, +26.7]** (.229) | +5.4 [-3.0, +14.3] (.194) | yes | **yes** |
| **`ev8c`** | **+11.2 [+2.0, +20.2]** (.194) | +6.5 [+0.4, +13.0] (.181) | yes | **yes** |
| `ev5a2` | -1.5 [-4.2, +0.8] (.292) | -1.7 [-4.6, +0.5] (.243) | yes | no |

`ev8b` minus `ev8c`: tough +5.3 [-4.7, +16.0], soft -1.2 [-7.8, +6.2]. `ev8a` on the forecast develop field: +9.9 [+1.7, +18.6], bust .528 (level +24.4).

`eq_cal` per 100 hero hands, triggers / decisions changed: `ev8b` tough 3.56 / 1.29 (call .66/.23, raise .20/.01, bet 2.56/1.00, river hu .14/.05); `ev8b` soft 2.21 / 0.63; `ev8c` tough 3.30 / 1.13, soft 2.41 / 0.76.

Squeeze defence (`ev4sq`) fires per 100 and value per fire over folding (net + chips already in): v1 (`ev5a`, `ev6`) tough 0.23, -312 / -296 chips; soft 0.13, -517 / -486. `ev5a2` (v2): tough 0.11, +178; soft 0.05, -47. Bar for `ev5a2` (not below -1.0 at the point on both tables, per-fire value not negative): **fail** (-1.5, -1.7; soft per-fire -47). In `ev6` the squeeze fires cost about -0.7 BB/100 of its -4.1 tough difference (raw net, no counterfactual).

## `ev8d` (`ev8b` with `eq_cal=veto_calls`, no bet trims) against `ev8b`, real entries (seeds 73-96, 3 workers)
`ev8d_debug` sha256 4d8c512c... (in `frozen.sha256`). 144 matches per table, 0 failed, 0 with a time-out or error at any seat. Raw: `realcode2/ev8x/rc2_ev8d_dbg_*`.

| table | `ev8d` level (bust) | `ev8b` level (bust) | `ev8d` minus `ev8b` [95%] |
|---|---|---|---|
| tough | +73.0 (.271) | +77.8 (.229) | **-4.8 [-13.8, +3.4]** |
| soft | +75.7 (.181) | +75.1 (.194) | +0.6 [-3.1, +4.3] |

Bar (not below -2.0 at the point on both tables): **fail** on tough. The interval on tough includes zero. `eq_cal` changes per 100 hero hands in `ev8d`: tough 0.25 (calls 0.21, bets 0), soft 0.13.

Step 2 (valuing the trims decision by decision) cannot be done from these records: in the stored `ev8b` arm the hero played the trimmed action (a check), so the opponents' reply to the original bet is not in the record; the `eqcal/trims.py` method needs a base arm where the bet was played. `ev8d` plays the original bet but does not log "would have trimmed" for bets (`eqc.*` computes the calibrated value and the quarter-stack rule only for calls in `veto_calls`; bets are counted by kind only), so the fate of the would-be trimmed bets is not recoverable from this arm either. Skipped as instructed. The paired difference above is the only direct evidence: the trims, with the 1.00 trims per 100 hands in `ev8b`, are worth about +4.8 BB/100 on tough (not resolved) and nothing on soft.

## ev8t against ev3g, fresh seeds 97-120 (bar G2-3, second Gate 2 attempt)

Command: `results/experiments/realcode2/run_g23.sh` (calls `rc.py` in `docker-pool` mode, 3 workers, shim first on PATH). Plain bundles `results/experiments/ev3/frozen/ev8t` (sha256 6b84a3f9...) and `.../ev3g` (490a76bf...), no debug twin. Container only, `--network none`, `PYTHONHASHSEED=0` (set in `bench/pool.py`). Tough = `develop_strong`, soft = `develop_field`, seeds 97-120, six rotations, 400 hands. No stored ev3g arm existed for these seeds, so ev3g was run too. Run ids `rc2_g23_{ev8t,ev3g}_{develop_strong,develop_field}`; gz copies in `results/experiments/realcode2/g23/`. 144 matches per arm per table (576 total), 0 failed, 0 with a time-out or error, 0 excluded, no re-runs.

| table | ev8t minus ev3g, BB/100 [95% CI, bootstrap over seeds] | bust ev8t / ev3g |
|---|---|---|
| tough | +32.3 [+18.6, +45.6] | 0.132 / 0.361 |
| soft | +5.1 [-3.9, +14.8] | 0.174 / 0.208 |

Bar (not below -3 at the point on both tables): pass. Deliverable: `results/gate2/ev8t/g23_external.json`.
