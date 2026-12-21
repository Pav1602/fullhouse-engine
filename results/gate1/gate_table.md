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
