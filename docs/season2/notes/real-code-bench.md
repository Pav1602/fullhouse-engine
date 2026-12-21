# Real-code bench: our bot against other entrants' code, in containers

SOFT = `develop_field`, TOUGH = `develop_strong`. All matches: `--mode docker-pool` (containers, official flags, podman shim), 400 hands, seeds in the tables, all six hero seats, `pool/scenarios/field_v0.json`. Only `develop_` scenarios in this note. Intervals: 95% bootstrap over seeds (cluster = one seed, six rotations); BB/100 = chips per nominal hand / 100. The hero is identified by the key `hero` and every analysed record was asserted to have six seat results summing to zero (`results/experiments/realcode/arc.py`, `load`).

## Method
- Driver `results/experiments/realcode/rc.py NAME BOT SCENARIO SEEDS [--only seed:rot,...]`; worker `rcworker.py` (docker-pool worker plus collectors; no shared file edited); per-firing collector `rcfire.py`. Run folder `results/runs/rc_<NAME>_<scenario>/matches.jsonl`, gzip copies `results/experiments/realcode/<NAME>_<scenario>/`.
- Hero id is `hero` in every arm and the match id `rc_<scenario>_s<seed>_r<rot>` does not depend on the arm, so every arm shares the engine seed, decks, opponents' seed shim and match id. Opponent lineups are the precomputed ones of the scenario (a function of seed only).
- Hero decision time = host-side round trip of one decision (docker exec pipe included), an upper bound; the container records no bot-side timing.
- Debug twins (`*_debug`) collect counters. Twin check, release vs debug, seeds 1-2 both tables: per-hand results identical in 24 of 24 matches for each of ev2, ev2_steal, ev2_r12 (`twin_*` runs; 72 of 72 in total).
- Determinism: `base_flags_off` re-run on TOUGH seeds 1-3 (`det_base`): identical per-hand in 18 of 18.
- Container create failures ("Disk quota exceeded", kernel keyring quota while other workers' containers were up) failed 6 matches in each of base, ev2, ev2_steal SOFT, 7 in ev2_r12 SOFT, 10 and 3 in the SOFT extension runs. They produced no result and were re-run (`*_retry`, and resume of `*_ext`) from the frozen copies. Final failed matches: 0 everywhere.
- Frozen bundles: `results/experiments/realcode/frozen/<name>/bot.py`, sha256 in `frozen/SHA256.txt` (base_flags_off 98542183..., ev2_debug 1663ce06..., ev2_steal_debug b720811f..., ev2_r12_debug 675b901..., ev2_sp_debug aeee7f1e...). Arms started before 00:30 ran from `bots/variants/`; later arms and all retries/extensions from the frozen copies.

## Batch A: anchors on TOUGH (seeds 1-24; runs `rc_A_skb8_develop_strong`, `rc_A_goku_develop_strong`)
| hero | BB/100 | bust rate | matches (failed) | matches with any bot error | third-party timeouts | hero slowest decision |
|---|---|---|---|---|---|---|
| skantbot8 | +8.3 [+0.3, +16.9] | 0.465 | 144 (0) | 0 | 0 | 0.057 s |
| goku | -0.7 [-5.7, +4.7] | 0.549 | 144 (0) | 0 | 0 | 0.039 s |

Real-event references: about +4 and about +7.6. Opponents' own mean BB/100 (vs skantbot8 / vs goku): gunslinger +5.4 / +2.2; tumbleweed_q1 -7.6 / -5.1; tumbleweeddutch +1.8 / +5.6; v16_ship -6.0 / -3.5; v16_squeeze_C_metacap -2.0 / +1.6 (intervals in `report_ab.md`, all include 0 except q1 vs skantbot8). Family check `python3 -I pool/scenarios/check_field_v0.py fullhouse-2026-goku#01`: no `develop_*` lineup holds a goku-family bot (the 250 violations are all in `validate_strong_partial`, as expected).

## Batch B: arm minus base_flags_off (`rc_base_*`, `rc_ev2*_*`; table in `report_ab.md`)
| arm | table | seeds | diff BB/100 | A / base | bust A / base | rung-one fires /100 | opener fold rate | re-raises after hand 100 /match | steal fires /100 | steal responder / all fold |
|---|---|---|---|---|---|---|---|---|---|---|
| ev2 | SOFT | 1-24 | +23.5 [+11.9, +34.1] | 76.3 / 52.9 | .208 / .243 | 7.2 | 74% | 10.5 | 26.1 | 83% / 75% |
| ev2 | SOFT | 1-48 | **+28.8 [+19.4, +38.0]** | 73.8 / 45.1 | .205 / .281 | 8.1 | 75% | 13.4 | 26.6 | 83% / 75% |
| ev2 | TOUGH | 1-24 | +41.4 [+28.5, +54.2] | 51.5 / 10.1 | .410 / .472 | 27.2 | 82% | 38.5 | 12.9 | 69% / 56% |
| ev2 | TOUGH | 1-48 | **+50.1 [+41.8, +58.2]** | 56.6 / 6.5 | .361 / .493 | 26.7 | 81% | 39.5 | 12.2 | 69% / 55% |
| ev2_steal | SOFT | 1-24 | +16.6 [+3.6, +29.1] | 69.5 / 52.9 | .278 / .243 | 0 | - | 0 | 24.1 | 83% / 74% |
| ev2_steal | TOUGH | 1-24 | +7.1 [-0.1, +14.6] | 17.2 / 10.1 | .438 / .472 | 0 | - | 0 | 10.3 | 69% / 50% |
| ev2_r12 | SOFT | 1-24 | +6.8 [-2.9, +15.6] | 59.6 / 52.9 | .188 / .243 | 8.2 | 74% | 14.8 | 0 | - |
| ev2_r12 | TOUGH | 1-24 | +46.3 [+34.5, +58.0] | 56.4 / 10.1 | .319 / .472 | 27.9 | 83% | 49.3 | 0 | - |

Extension rule fired for ev2 on both tables (24-seed half-widths 11.1 and 12.8) and was run before the lead's waiver arrived; every 24-seed interval of ev2 is wholly on the passing side, so the verdicts are the same on 24 and 48 seeds. Verdicts, judged on the 48 rows:
- **B1 PASS**: ev2 minus base SOFT +28.8 [+19.4, +38.0] (bar +5, lower end above 0).
- **B2 PASS**: TOUGH +50.1 [+41.8, +58.2] (bar -3).
- **B3 PASS**: single rungs +16.6 / +7.1 (steal SOFT/TOUGH), +6.8 / +46.3 (re-raise SOFT/TOUGH), all above -5.
Integrity, Batches A and B: every run 0 failed after re-runs, 0 bot errors or timeouts in any bot (third-party timeout rate 0 in every arm), hero slowest decision under 0.1 s. The bundles are the debug twins; counters present in every A-arm match (0 missing).

## Bundle rebuild at 00:18:41
`bots/variants/ev2*` were rebuilt in place by another worker's fixture; its verification shows the rebuilt debug twins reproduce stored pre-rebuild matches exactly (30 of 30 each). Estimated match starts (run start plus wall time of earlier matches in the same pool slot; the records carry no start time): started after the rebuild: all `ev2_r12` matches (TOUGH 144, SOFT 144 incl. 7 retried), 113 of 150 `ev2_steal` SOFT matches, the retries and the extensions (frozen copies). Matches in the five minutes around it: 102 (`ev2_steal` SOFT), with 0 hero errors or timeouts. `ev2_steal` SOFT before/after: +30.9 [+7.3, +57.3] (37 matches) / +15.1 [-1.3, +29.9] (107 matches), same sign, intervals overlap. Twins run after the rebuild equal the debug arms run before it in 12 of 12 matches per (arm, table) for all three arms.

## Why skantbot8 and base_flags_off differ on TOUGH
`base_flags_off` is skantbot8's decision logic with a different random number stream by design (`s9/rng.py`; `docs/season2/notes/s9-skeleton-notes.md` lines 6 and 8); a bundle built with `--old-seeding` gives exactly zero paired difference against skantbot8 (`tests/test_s9_base.py:113`). Not re-run here. Same final chips in 51 of 144 matches (mostly both busted), identical per-hand results in 3 of 144, first divergence within the first 20 hands in most matches. Not the hero's name or run id: every hero is `hero` with the same match ids, a `base_flags_off` re-run is identical in 18 of 18, and all feature arms and the base arm share the opponents' seed shim (same engine seed, opponent ids, hand ids); differences come from the hero's own decisions.

## What the re-raise rung earns on the tough table, by opponent
Source: `diag_rr.py` -> `diag_rr_develop_strong.json`; probe rows of `ev2` (48 seeds, 19,624 re-raises) and `ev2_r12` (24 seeds, 11,168). Attempt net = whole-hand chips, no counterfactual. BB/100 over all hero hands.
| opponent | attempts | fold / call / raise back | mean net: fold / call / raise | net BB/100 | fold rate first vs second half of attempts |
|---|---|---|---|---|---|
| gunslinger | 2,918 | 59% / 29% / 12% | +411 / -222 / -601 | +4.2 | 68% -> 50% (falls) |
| tumbleweed_q1 | 3,746 | 95% / 3% / 2% | +359 / -145 / -650 | +16.6 | 96% -> 96% |
| tumbleweeddutch | 3,915 | 67% / 30% / 2% | +360 / -346 / -650 | +6.5 | 73% -> 63% (falls) |
| v16_ship | 4,655 | 89% / 6% / 5% | +249 / -297 / -364 | +11.8 | 87% -> 91% |
| v16_squeeze_C | 4,390 | 88% / 7% / 5% | +248 / -305 / -362 | +10.6 | 85% -> 91% |
All five opponents give a positive total. By hands 1-100 / 101-200 / 201-400: attempts per 100 hero hands 32.6 / 27.0 / 21.0, fold rate 78% / 81% / 85%, mean net +182 / +193 / +179 chips: the rung thins out but does not stop; against gunslinger the fold rate falls from 61% to 52% over the match and against dutch stays near 65%. Mean attempts per (match, opener) 15.4 (median 10, max 103), 15% of pairs still attempt after hand 300. The attempts' own net is +49.7 BB/100 (ev2) and +50.7 (ev2_r12) against ev2 minus base +50.1 and +46.3: the attempts' net explains about all of the difference (0.99 and 1.09), the base's own results on those hands being close to zero in total. The earlier reading that ev2 loses on TOUGH came from taking the first seat of each record as ours (lead's correction); on the hero key ev2 gains +50.

## Invalid: ghost-table anchors in the container (first attempt)
`results/runs/rc_A4_{skb8,goku}_develop_ghost_*_INVALID` (and the copies under `results/experiments/realcode/`) are void: the ghost opponents import `ghost_bot.py`, `profiles/` and `s9/` from outside the mounted `/bot` folder, fail to load in the container (`load_failed` on every decision) and fold every hand, so the runs measure nothing. Folders renamed, not deleted. Rule from now on: a match in which any opponent has load errors counts as failed, and every table reports the number of matches with any `bot_errors` entry at any seat.

## Batch C: crude probes against base, TOUGH half (develop_strong, seeds 1-12, 72 matches per probe, information only)
Runs `rc_c_<probe>_develop_strong` from frozen debug twins (`frozen/atlas_<probe>_debug`; `atlas_value_big`, `atlas_bb_defend` are new ungated builds, `tools/bundle.py --flags value_big=on --name atlas_value_big` and `--debug ..._debug`; `atlas_reraise` = P1, minimum re-raise, any hand). Base = `base_flags_off` seeds 1-12 of the Batch B base arm (same specs). Fire rate from the probe's own counter; opponent response rates over all opponent actions after a firing in the same betting round. Hero bust rate probe / base. 0 failed matches and 0 matches with any `bot_errors` entry (any seat) in every probe run.
| probe | diff BB/100 [95%] | fires /100 hero hands | opp fold / call / raise | bust probe / base | per-firing rows |
|---|---|---|---|---|---|
| float | +4.1 [-2.0, +9.9] | 3.1 | 74/25/0% | .43/.49 | 678 |
| value_big | +5.6 [-4.4, +15.4] | 5.9 | 68/27/5% | .47/.49 | 1,198 |
| cbet_small | +2.3 [-5.1, +9.6] | 5.3 | 60/39/1% | .44/.49 | 1,104 |
| stab | **+11.9 [+6.7, +17.3]** | 4.9 | 74/26/0% | .35/.49 | 1,093 |
| cbet_big | +4.0 [-1.9, +10.4] | 5.3 | 71/28/1% | .49/.49 | 1,081 |
| barrel | +0.3 [-7.0, +8.3] | 4.4 | 31/62/7% | .49/.49 | 882 |
| raise_bet | -5.7 [-14.0, +1.9] | 5.1 | 25/57/18% | .61/.49 | 917 |
| squeeze | **+21.4 [+9.3, +35.5]** | 5.5 | 86/11/3% | .38/.49 | 1,144 |
| fourbet | +0.7 [-10.2, +12.4] | 1.9 | 64/16/20% | .57/.49 | 366 |
| isolate | +0.7 [+0.0, +1.8] | 0.04 | 80/10/10% | .49/.49 | 8 |
| steal | **+16.2 [+6.2, +27.3]** | 32.2 | 64/29/7% | .38/.49 | 6,841 |
| steal_all | **+22.8 [+9.3, +35.8]** | 43.9 | 66/27/7% | .40/.49 | 8,154 |
| minimum re-raise (P1) | **+51.8 [+29.7, +72.9]** | 43.4 | 84/11/5% | .33/.49 | 7,986 |
| bb_defend | +0.0 [+0.0, +0.0] | 0.04 | - | .49/.49 | 10 |
`bb_defend` fired 10 times, all in one match (seed 12, rotation 4, hands 77-99, 3 to 4 players): the ungated probe is dead at a full table, so its row says nothing about the habit (cause not traced: probably the all-others-folded test counts the small-blind post). `isolate` fired 8 times. Per-firing rows (match key, hand, probe, street, hole cards, board, pot before, amount owed, chips put in, target seat and bot, players, net and showdown flag) are in `results/experiments/realcode/attempts_<probe>.csv` (collector `rcfire.py`, host side, no bot touched; `net` = hero's whole-hand result).

## Ghost anchors in the container, redone with self-contained ghosts
Copies: `results/experiments/realcode/ghosts_selfcontained/<g_xxxx>/` (89 ghosts of seeds 1-10 of the four `develop_ghost_*` scenarios; script `make_ghost_sc.py`, adapted from `tools/gate1/make_ghost_sbx.py`; byte copies of `ghost_bot.py`, profile, `field.json`, `s9/`, only `bot.py` differs; nothing written under `pool/`); scenario file `ghost_sc_v0.json` (same lineups, copy paths). Equivalence: 12 matches with skantbot8 (4 scenarios x seeds 1-3, one rotation each) in subprocess on the original ghosts (`rc_eq_orig_*`) against docker-pool on the copies (`rc_eq_sc_*`): per-hand nets of all six seats identical in 12 of 12, 0 matches with any `bot_errors` entry.
Anchors (`rc_A5_{skb8,goku}_develop_ghost_*`, seeds 1-10, 6 rotations, 400 hands; 240 matches each, 0 failed, 0 matches with any `bot_errors` entry at any seat; hero slowest decision 0.043 s / 0.056 s):
| hero | pooled BB/100 | bust (mean) | field | loose | tight | aggressive |
|---|---|---|---|---|---|---|
| skantbot8 | +19.0 [+14.4, +23.7] | 0.29 | +15.7 [+7.6, +23.7], .30 | +15.7 [+10.9, +18.8], .40 | +28.8 [+16.0, +40.8], .13 | +15.8 [+8.5, +23.4], .33 |
| goku | +32.2 [+26.5, +38.2] | 0.33 | +33.4 [+19.6, +47.4], .30 | +38.9 [+29.5, +48.4], .32 | +26.7 [+16.9, +36.3], .30 | +30.0 [+17.4, +42.9], .40 |
(cells: BB/100 [95% over 10 seeds], bust rate.) Ghost tables are soft for both heroes, like `develop_field`, and goku beats skantbot8 here although it does not on TOUGH.

## Batch C: SOFT half (develop_field, seven postflop probes, seeds 1-12, 72 matches each; preflop probes dropped on the lead's instruction)
0 failed, 0 matches with any `bot_errors` entry at any seat. Per-firing rows (both tables together) in `attempts_<probe>.csv`: float 1,516; value_big 2,453; cbet_small 2,388; stab 1,911; cbet_big 2,223; barrel 2,848; raise_bet 1,930; squeeze 1,144; fourbet 366; isolate 8; steal 6,841; steal_all 8,154; reraise 7,986; bb_defend 10.
| probe | diff BB/100 [95%] | fires /100 | opp fold / call / raise | bust probe / base |
|---|---|---|---|---|
| float | -7.0 [-16.4, +3.0] | 3.9 | 27/68/5% | .26/.21 |
| value_big | -5.5 [-12.8, +2.0] | 5.8 | 36/53/11% | .26/.21 |
| cbet_small | +0.8 [-8.7, +9.5] | 5.8 | 21/77/3% | .25/.21 |
| stab | -6.1 [-19.0, +4.9] | 3.8 | 27/69/4% | .25/.21 |
| cbet_big | -3.8 [-13.5, +4.7] | 5.2 | 32/64/4% | .25/.21 |
| barrel | **-20.1 [-33.5, -6.7]** | 10.1 | 14/78/8% | .40/.21 |
| raise_bet | **-25.9 [-34.1, -18.7]** | 5.6 | 8/73/19% | .50/.21 |
Postflop bluff-type habits gain nothing on TOUGH (stab +11.9 is the exception) and lose on SOFT: opponents there call 53-78% and barrel/raise_bet bust the hero more.

## Totals (all container runs of this note, ghost-invalid excluded)
66 run ids, 5,430 ok matches, 0 matches with any `bot_errors` entry at any seat, 0 timeouts at any seat; 25 matches failed once on container creation (kernel keyring quota under load) and were all re-run with the same spec. The stock `decision_time` is n:0 in container mode; the worker records host-side per-decision round trip (`hero_dec_ms`, `host_decision`), hero worst 0.071 s in any run.
