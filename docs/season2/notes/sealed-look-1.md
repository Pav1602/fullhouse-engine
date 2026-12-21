# Sealed look 1 (after Gate 1): result

Plan and reading: last entry of `EXPERIMENTS.md` ("Sealed look after Gate 1"). Frozen bundles from `results/gate1/frozen/` (ev2g_debug vs skantbot8), 400 hands, six rotations, both arms on the same seeds, hero id `hero`.

## Commands (from `season2-handoff/`)
```
tools/gate1/chain_sealed.sh      # run_sealed --arm skb8, then --arm ev2g: sealed_one_station, sealed_one_trapper, seeds 301-340, subprocess, 8 workers
PYTHONPATH=. .venv/bin/python -m tools.gate1.sealed_table     # writes results/gate1/sealed_table.md
```
House run ids `sealed_sub_skb8_house`, `sealed_sub_ev2g_house`: 480 matches each, 0 failed, none re-run. Container (other worker): `sealed_skb8_sealed_field`, `sealed_ev2g_sealed_field`, scenario `sealed_field`, seeds 301-324, 144 matches each; lineups from `results/experiments/realcode/field_sealed_v0.json` (generator `make_field_sealed.py`): the six bots of the registry's sealed split, five at each table (one sits out, seed mod 6, so each appears at 20 of 24 tables): ZealousEar_PokerBot_src_bot, ZealousEar_PokerBot_finals_src_bot, luv-barnwal_crimsonbot-fullhouse-poker-bot_bot, txnujk09_fullhouse-poker-bot_bots_cfrbot_bot, txnujk09_fullhouse-poker-bot_bots_floorfix_bot, txnujk09_fullhouse-poker-bot_bots_mybot_bot (names as listed by the generator).
Container records checked by me: status ok, seats sum to zero, key `hero`, one record per (seed, rotation) (144 unique, 0 duplicates), no error in any seat, `hero_dec_ms` present in every match (host-side round trip including the pipe, an upper bound).

`SEALED_LOG.md` lines (each written before its run started; reason "Gate 1 sealed look, one run, plan in EXPERIMENTS.md"):
- 2026-12-16 04:03:07Z | sealed_one_station,sealed_one_trapper | seeds=301-340 | hands=400 | bot=skantbot8 | run=sealed_sub_skb8_house
- 2026-12-16 04:06:27Z | same scenarios and seeds | bot=ev2g_debug | run=sealed_sub_ev2g_house
- 2026-12-16 04:22:28Z | sealed_field | seeds=301-324 | hands=400 | bot=skantbot8 | run=sealed_skb8_sealed_field
- 2026-12-16 04:31:28Z | sealed_field | seeds=301-324 | hands=400 | bot=ev2g_debug | run=sealed_ev2g_sealed_field

## Table (ev2g minus skantbot8, BB/100, 95% bootstrap over seeds, 4,000 resamples)
## Sealed look 1: ev2g minus skantbot8, BB/100 [95% bootstrap over seeds]
| family | scenario | seeds | skantbot8 | ev2g | difference [95%] |
|---|---|---|---|---|---|
| house | sealed_one_station | 40 | +43.5 | +80.3 | +36.8 [+28.4, +44.9] |
| house | sealed_one_trapper | 40 | +23.9 | +83.1 | +59.3 [+50.6, +67.2] |
| container | sealed_field | 24 | +3.5 | +33.5 | +30.0 [+19.6, +40.4] |

| row | seeds | skantbot8 level | ev2g level | difference [95%] | bust skantbot8 | bust ev2g | failed |
|---|---|---|---|---|---|---|---|
| house | 40 | +33.7 | +81.7 | +48.0 [+42.3, +53.5] | 0.392 (188/480) | 0.198 (95/480) | 0 |
| container | 24 | +3.5 | +33.5 | +30.0 [+19.5, +40.5] | 0.535 (77/144) | 0.361 (52/144) | 0 |
| overall (equal-weight mean of the two families) | - | - | - | +39.0 [+32.8, +45.2] | | | |

Worst scenario: sealed_field +30.0 [+19.6, +40.4]

## ev2g counters per 100 hero hands, errors, decision time
| family | hero hands | re-raise (ev.fired) | steal (evs.fired) | free-check guard | matches w/o counters | hero errors / timeouts (ev2g; skantbot8) | worst decision s | time source |
|---|---|---|---|---|---|---|---|---|
| house | 136570 | 29.82 | 15.71 | 0.000 | 0 | 0 / 0; 0 / 0 | 0.2900 | shim |
| container | 42179 | 16.71 | 16.89 | 0.000 | 0 | 0 / 0; 0 / 0 | 0.0470 | hero_dec_ms (host round trip) |

**Reading: confirms**
(overall +39.0 [+32.8, +45.2]; scenarios below -5 with whole interval below zero: none)

## Reading
**confirms**: the overall interval (+39.0 [+32.8, +45.2]) is entirely above zero and no scenario is below -5 with its whole interval below zero (worst: sealed_field +30.0 [+19.6, +40.4]).

## Did not go as specified
`bench/scorecard.py --unseal` is the documented guarded way but only runs seeds 1..N, so it cannot run seeds 301-340. I used `tools/gate1/run_sealed.py` for the house family: same contract (refuses without `--unseal`, writes the `SEALED_LOG.md` line via the same `sealed_log` function before the first match, accepts only the two house sealed scenarios, seeds 301-340 and the two frozen bots). `bench/` was not edited. The "family" of each sealed bot is not stated beyond the names above.
