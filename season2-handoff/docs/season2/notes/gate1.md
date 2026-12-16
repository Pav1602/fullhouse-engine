# Gate 1: result (all three families)

Spec: last entry of `EXPERIMENTS.md`; no bar, seed range or scenario list was changed. Full machine-written table: `results/gate1/gate_table.md` / `.json` (`.venv/bin/python -m tools.gate1.gate_table`, 4,000 bootstrap resamples over seeds, fixed RNG seed).

**Result: G1 PASS, G2 PASS, G3 PASS, G4 PASS, G5 PASS.** No G2 extension applied to any scenario (none is below -5).

## Frozen copies (`results/gate1/frozen/SHA256`, equal to `bots/variants/MANIFEST.sha256`)
(ev2g `a3033ddb7cfd927fc29f1aa5d8823acdf58b561eb67b161ff59aca5102aa2989`, ev2g_debug `1663ce06beb2e5755ef0cecd6d56288de7df3b49cb381e7b1c4ae940617eb271`, skantbot8 `7271dc3e561217d69d3ac64a22b824774b656f34fb1dc781d58fff3729de7c37`).

## Commands (from `season2-handoff/`)
```
.venv/bin/python pool/scenarios/make_ghost_validate_v0.py ; .venv/bin/python tools/gate1/check_validate_ghosts.py
tools/gate1/chain_main.sh        # house + ghost, subprocess, 400 hands, 6 rotations, hero id "hero", arms skb8 / ev2g(debug) / twin
.venv/bin/python -m tools.gate1.make_ghost_sbx ; tools/gate1/chain_sbx.sh ; .venv/bin/python -m tools.gate1.sbx_compare
.venv/bin/python -m tools.gate1.gate_table
```
Container family: run by the other worker, `g1_{skb8,ev2g,twin}_validate_{field,clones,strong_partial}`, seeds 201-224 (twin 201-202). Checked by me from the records: every kept record status ok, seats sum to zero, key `hero` present, one record per (scenario, seed, rotation) (144 per arm run, 12 per twin run), no error in any seat; `g1_skb8_validate_field` also holds 8 non-ok records (container creation failures) whose specs have an ok re-run, counted once. Validate ghosts: 27 of 27 TEST ghosts, 0 FIT seats in 6,000 checked, no field-average ghost.

## Tables
## Per scenario, candidate (ev2g) minus skantbot8, BB/100 [95% bootstrap over seeds]
| family | scenario | seeds | skantbot8 | ev2g | difference [95%] |
|---|---|---|---|---|---|
| house | validate_one_neutral | 40 | +21.9 | +77.6 | +55.7 [+45.5, +66.0] |
| house | validate_one_tight | 40 | +17.6 | +57.1 | +39.5 [+31.8, +47.4] |
| house | validate_one_loose | 40 | +12.9 | +48.8 | +35.9 [+27.3, +44.8] |
| house | validate_one_aggressive | 40 | +9.1 | +73.2 | +64.1 [+54.3, +73.6] |
| house | validate_one_nit | 40 | +12.8 | +72.6 | +59.8 [+53.1, +66.7] |
| house | validate_one_maniac | 40 | -5.3 | +61.3 | +66.6 [+57.2, +75.0] |
| house | validate_mixed | 40 | +11.1 | +75.1 | +64.0 [+54.1, +73.0] |
| ghost | validate_ghost_field | 24 | +14.0 | +47.2 | +33.2 [+25.1, +42.0] |
| ghost | validate_ghost_loose | 24 | +16.0 | +44.0 | +28.0 [+22.0, +34.2] |
| ghost | validate_ghost_tight | 24 | +17.2 | +50.1 | +32.9 [+28.5, +37.9] |
| ghost | validate_ghost_aggressive | 24 | +15.0 | +49.5 | +34.5 [+26.1, +42.9] |
| container | validate_field | 24 | +17.0 | +45.3 | +28.3 [+18.4, +38.5] |
| container | validate_clones | 24 | +5.5 | +51.8 | +46.3 [+37.6, +55.0] |
| container | validate_strong_partial | 24 | +24.6 | +56.5 | +31.9 [+18.5, +46.3] |

## Families and overall
| row | seeds | skantbot8 level | ev2g level | difference [95%] | bust skantbot8 | bust ev2g | failed matches (both arms) |
|---|---|---|---|---|---|---|---|
| house | 40 | +11.5 | +66.5 | +55.1 [+51.1, +59.2] | 0.508 (853/1680) | 0.226 (379/1680) | 0 |
| ghost | 24 | +15.6 | +47.7 | +32.2 [+29.0, +35.6] | 0.311 (179/576) | 0.189 (109/576) | 0 |
| container | 24 | +15.7 | +51.2 | +35.5 [+27.9, +43.5] | 0.530 (229/432) | 0.380 (164/432) | 0 |
| overall (equal-weight mean of the three families) | - | - | - | +40.9 [+37.9, +44.1] | | | |

Pooled bust rate over all matches present: skantbot8 0.469 (1261/2688), ev2g 0.243 (652/2688).

## ev2g counters per 100 hero hands (hero hands = hands until the hero's bust, else played), errors, decision time
| family | hero hands | re-raise rung (ev.fired) | steal rung (evs.fired) | free-check guard | matches w/o counters | hero errors (matches) | timeouts | worst decision s | p99 of per-match max s | time source |
|---|---|---|---|---|---|---|---|---|---|---|
| house | 520034 | 26.57 | 18.98 | 0.000 | 0 | 0 (0) | 0 | 0.0999 | 0.0636 | shim |
| ghost | 196258 | 10.62 | 24.10 | 0.000 | 0 | 0 (0) | 0 | 0.0972 | 0.0830 | shim |
| container | 103750 | 14.42 | 23.27 | 0.000 | 0 | 0 (0) | 0 | 0.0460 | 0.0070 | hero_dec_ms (host round trip) |

skantbot8 hero errors / timeouts / worst decision s: house 0 / 0 / 0.1034; ghost 0 / 0 / 0.1254; container 0 / 0 / 0.0380
Cross-check: matches where the feature-level counts (ev_reraise, ev_steal) differ from ev.fired / evs.fired: 0.
Illegal actions: the engine coerces them silently (engine/game.py:_validate) and the match record does not carry them, so they are not counted; `bot_errors` only holds process-level errors.

## Twin check: release ev2g vs ev2g_debug, per-hand net of every seat equal
- house: 84 of 84 matches identical
- ghost: 48 of 48 matches identical
- container: 36 of 36 matches identical

## Bars (EXPERIMENTS.md, Gate 1)
- G1: **PASS** (overall +40.9 [+37.9, +44.1])
- G2: **PASS** (no scenario below -5 with its whole interval below zero)
- G3: **PASS** (validate_field: re-raise 2646 (7.10 per 100 hero hands), steal 8628 (23.14), 144 matches, 0 without counters; validate_clones: re-raise 5691 (15.65 per 100 hero hands), steal 8845 (24.33), 144 matches, 0 without counters; validate_strong_partial: re-raise 6621 (21.99 per 100 hero hands), steal 6665 (22.14), 144 matches, 0 without counters)
- G4: **PASS** (container: 432 matches, hero errors 0, timeouts 0, worst hero decision 0.046 s (hero_dec_ms (host round trip), host-side round trip incl. pipe: upper bound); illegal actions not recorded)
- G5: **PASS** (pooled bust rate ev2g 0.243 vs skantbot8 0.469, difference -22.7 points (all matches present))

Worst single scenario: validate_ghost_loose (ghost) +28.0 [+22.0, +34.2]

## Notes on the numbers
- Container decision time = `hero_dec_ms` (host-side round trip per hero decision, includes the pipe, so an upper bound; stock `decision_time` is empty in container mode). Worst 46 ms (host_decision max 0.0466 s); per-decision p99 0.007 s. House and ghost times are shim-measured inside the bot (worst 0.100 s), p99 is over per-match maxima.
- Counter totals per container scenario equal the other worker's report (ev.fired 2646 / 5691 / 6621, evs.fired 8628 / 8845 / 6665, guard 0).
- Illegal actions are coerced silently by the engine and not in the record, so not counted.
- Twin (release ev2g vs ev2g_debug, per-hand net of all seats): house 84/84, ghost 48/48, container 36/36 identical.
- Sandbox equivalence: 12 house + 12 ghost ev2g_debug matches rerun in bench `docker` mode (match k: scenario k mod n, seed 201+k, rotation k mod 6): 24/24 identical per-hand nets, 0 hero errors. Unnamed `--rm` containers, no name/label/prune removal, so no collision with the other benchmark. Ghost opponents ran as byte-checked self-contained copies (`results/gate1/ghost_sbx/`).

## Did not go as specified
1. Container lineups come from `results/experiments/realcode/field_gate1_v0.json` (other worker), because `pool/scenarios/field_v0.json` has seeds 1-120 only; their check: seeds 1-120 equal `field_v0.json` in 720 of 720 cases (not repeated by me). House scenarios are computed from (name, seed) and `ghost_validate_v0.json` has seeds 1-300: nothing similar was needed.
2. 8 container matches (g1_skb8_validate_field) failed at container creation ("Disk quota exceeded", kernel keyring) and were re-run with the same specs; each spec is counted once, using the ok record.
3. At 02:26:47 another job's `rm -rf results/runs/g1_*` deleted my first partial runs; I reran (backups in `results/gate1/backup/`). `g1_sub_skb8_ghost` has 5 duplicate lines from the killed run, deduplicated by key.
4. Ghost style vector for choosing TEST ghosts uses all 110 matches (TEST ghosts have about 125 FIT hands).
5. Overall bar G1 uses design seeds only; per-decision illegal-action counts are unavailable.
