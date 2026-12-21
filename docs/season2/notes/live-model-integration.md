# Live opponent model integration

Build flag `live_model` = `tools/bundle.py --live-model`. Bundles: `bots/variants/live_model/` (release), `bots/variants/live_model_debug/` (counters in `_dbg`). The default build is byte-identical to before (sha a1f3561f0d28...).

## Wiring
`s9/live.py` (new). `main._pipeline` calls `live_update(state)` inside `#@live` blocks (kept only in `--live-model` builds). One `Tracker` per bot, updated every request. Each hand the tracker has finished and holds without action ambiguity is turned into observations (`from_tracker_view` -> `observe_hand`) and counted once into `OppModel`, keyed by `bot_id`. A hand still ambiguous 8 hands after finishing is given up. The current hand is NOT fed in while played (it would double count at completion); its actions so far are in `current_hand()`. The types file is embedded as the string `TYPES_JSON`. An internal error sets `healthy=False`, bumps `live.error`, and every read returns None.

## Interface for features (`from s9.live import LIVE`)
- `LIVE.predict(bot_id, key)` -> `(probs: tuple[float], n_obs: int)` or None. `probs` follows `obs.OUTCOMES` for the key (3 outcomes fold/call-or-limp/raise for most). `n_obs` = observations of that opponent on that key.
- `LIVE.predict_pooled(key)` -> same shape; summed counts of opponents now at the table (not us) plus the "unknown" type prior.
- `LIVE.flags(bot_id)` -> `{"dead": bool, "crashes": int, "crash_chances": int, "hands": int, "obs": int}` or None.
- `LIVE.current_hand()` -> dict: `hand_num, street, me, players, positions{bot: name}, dealer, sb, bb, in_hand, all_in, stacks, bets, pot, to_act, actions (tracker's validated list), tracker_flags` or None.
- `LIVE.status()` -> `{on, healthy, errors, tracker_degraded, hands_tracked, hands_skipped, updates}`; `LIVE.keys()` -> the 58 keys.

## Truth test (tests/test_live_model.py::test_a)
8 official subprocess matches, 400 hands, refs plus house neutral/tight/loose/aggressive at e0 and e1. Truth = the same `observe_hand` over `from_engine_events` of the engine's hands, restricted to keys the model has (2 observations on a key outside the 58 are dropped by design).
- Observations compared 20,502 (all seats incl. the observer); equal 20,502; differing 0 (every bot, key, outcome).
- 2,991 engine hands: 2,215 counted; 3 flagged (0.10%: 2 incomplete, 1 unknown_stack); 773 never requested (observer busted in 3 matches, plus last hands).

## No decision change (test_b)
10,405 recorded requests: 0 differing replies base vs live (live ran: 8,335 hands tracked). `bench.compare`, 1 seed, 6 rotations, 200 hands: all six diffs exactly 0.

## Fired (test_c), debug counters
Subprocess match (observer busted after 94 tracked hands) and container match (`--mode docker`, 100 hands, 99 tracked): hands tracked and observations above 0 for all 5 opponents; container: 1,157 observations (126-215 per opponent), `opp_ge10/30/100` = 5/5/5, `live.error` 0. Counters: `live.hands_tracked`, `live.hands_flagged`, `live.obs.<family>`, `live.opp.<bot_id>`, `live.opp_ge10/30/100`, `live.error`, `live.t_track_us[_max]`, `live.t_model_us[_max]`. `bench/dbgcollect.py` now takes the max for keys ending `_max`.

## Timing and memory (test_d)
Added per decision (tracking + modelling), 1,404 recorded requests, load 33 on 28 cores: CPU mean 0.45 ms, p99 1.8 ms, worst 4.5 ms; wall worst 7.3 ms. Container match: worst track 1.7 ms, model 0.9 ms. Memory: bot RSS 40.4 MB, +0.03 MB between hands 150-300 and the last 150 of a 1,600-hand match (seed 9501: the only one of four tries where the bot survived all 1,600 hands).

## Bugs
None found in `tracker.py`, `obs.py`, `oppmodel.py`. One non-behavioural edit: `oppmodel.update_hand` imported `.obs` with a relative import in a try/except, which the bundler rejects; now one absolute `from s9.obs import observe_hand`. In my own `live.py` I fixed a range loop that ran 1e8 steps on a junk `hand_id` (`..._h99999999`); test_e now bounds update time.

## Contract and validator (test_f)
`schema_2027.json` exists, so the updated check is used (`small_blind`/`big_blind` read with `.get`). Release bundle passes validator, static, dynamic, dynamic_2027. Debug bundle passes validator and static; dynamic reports only `nondeterministic` (its counters hold wall-clock microseconds).

## Commands
```
.venv/bin/python tools/bundle.py --live-model --name live_model
.venv/bin/python tools/bundle.py --live-model --debug --name live_model_debug
.venv/bin/python -m pytest tests/test_live_model.py -q -s     # 11 passed, about 4 min
```

## Limits a feature must respect
Tested on the 2026 engine only (2027 logs applied actions; untested). `n_obs` 0 means prior, not evidence. The model lags one hand. No helper maps a decision to a key.

## Update: 2027 engine truth test and deterministic debug build
- `test_a2_live_counts_equal_engine_truth_2027`: 8 matches of 400 hands on `engine_2027/` (6, 10, 9, 6, 6, 4 and 2 players; blinds 5/10 with 180 stacks, 100/200 with 20,000, 25/50 with 5,000, 10/20 with 2,000). 17,159 observations compared, 17,159 equal, 0 differing; 2,357 hands, 1 flagged ambiguous (0.04%, `unknown_stack`), 512 never requested (observer busts). 2026 truth test unchanged and green.
- Fix in `s9/obs.py`: `from_engine_events` and `from_tracker_view` hard-coded `bb_amount` 100, so open-raise size bins (`sz_open`) were wrong at any other blind level (an open to 3 BB at 20/200 landed in bin 0/4 instead of 2). Now the largest posted blind (`_bb_amount`); `from_real_hand` (2026 files) keeps 100. Proof: `test_obs_adapters_scale_open_size_with_the_big_blind` (failed before). Limit: a short big blind that posts less than nominal reads low. No other assumption (six seats, 10,000 stacks, null amounts) found in obs.
- Debug timings now ride in reply key `_dbg_timing` (counters starting `live.t_`), merged back by `bench/dbgcollect.py`. `contract.py` drops exactly that key from the determinism comparison, only when the bot header says `debug=True` (tested: other keys and release headers still fail).
- Release and debug bundles both PASS the contract check (static, dynamic, dynamic_2027, validator). Tests now build into `results/live_model/`; fresh builds were copied into `bots/variants/live_model{,_debug}/` by atomic rename at the end.
