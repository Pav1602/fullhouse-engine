## Batch A: anchors on develop_strong (seeds 1-24, 6 rotations, 400 hands, docker-pool)

| hero | BB/100 [95% over 24 seeds] | bust rate | matches (failed) | matches with any bot error | third-party timeouts | hero slowest decision (host round trip) |
|---|---|---|---|---|---|---|
| skantbot8 | +8.3 [+0.3, +16.9] | 0.465 | 144 (0) | 0 | 0 | 0.057 s |
| goku (clarkechong) | -0.7 [-5.7, +4.7] | 0.549 | 144 (0) | 0 | 0 | 0.039 s |

Opponents' own mean result, BB/100 (mean over matches; interval over seeds):

| opponent | vs skantbot8 | vs goku |
|---|---|---|
| TimoJanssen1_tumbleweed_bots_gunslinger_bot | +5.4 [-3.7, +15.3] | +2.2 [-3.9, +8.8] |
| TimoJanssen1_tumbleweed_bots_tumbleweed_q1_bot | -7.6 [-13.5, -1.4] | -5.1 [-12.8, +3.1] |
| TimoJanssen1_tumbleweed_bots_tumbleweeddutch_v21_bot | +1.8 [-9.2, +14.2] | +5.6 [-4.5, +16.5] |
| linxkon_hellopockerFH_hero_bots_bot_v16_ship_bot | -6.0 [-11.5, +0.1] | -3.5 [-9.9, +3.2] |
| linxkon_hellopockerFH_hero_bots_bot_v16_squeeze_C_metacap_bot | -2.0 [-7.8, +4.9] | +1.6 [-4.2, +7.7] |

skantbot8 vs base_flags_off on the same 144 matches (develop_strong): identical final chips in 51 of 144, identical per-hand results in 3 of 144.

## Batch B: arm minus base_flags_off (seeds 1-24; extension to 1-48 for base and ev2 where noted)

| arm | table | seeds | diff BB/100 [95%] | A / base BB/100 | bust A / base | rung-one fires /100 | opener fold rate when fired | re-raises after hand 100 per match | steal fires /100 | steal responder fold / all-fold | matches failed (A, base) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ev2 (both rungs) | SOFT | 1-24 (24) | +23.5 [+11.9, +34.1] (half-width 11.1) | 76.3 / 52.9 | 0.208 / 0.243 | 7.2 | 74% | 10.5 | 26.1 | 83% / 75% | 0, 0 |
| ev2 (both rungs) | SOFT | 1-48 (48) | +28.8 [+19.4, +38.0] (half-width 9.3) | 73.8 / 45.1 | 0.205 / 0.281 | 8.1 | 75% | 13.4 | 26.6 | 83% / 75% | 0, 0 |
| ev2_steal (steal only) | SOFT | 1-24 (24) | +16.6 [+3.6, +29.1] (half-width 12.8) | 69.5 / 52.9 | 0.278 / 0.243 | 0.0 | - | 0.0 | 24.1 | 83% / 74% | 0, 0 |
| ev2_r12 (re-raise only) | SOFT | 1-24 (24) | +6.8 [-2.9, +15.6] (half-width 9.2) | 59.6 / 52.9 | 0.188 / 0.243 | 8.2 | 74% | 14.8 | 0.0 | - / - | 0, 0 |
| ev2 (both rungs) | TOUGH | 1-24 (24) | +41.4 [+28.5, +54.2] (half-width 12.8) | 51.5 / 10.1 | 0.410 / 0.472 | 27.2 | 82% | 38.5 | 12.9 | 69% / 56% | 0, 0 |
| ev2 (both rungs) | TOUGH | 1-48 (48) | +50.1 [+41.8, +58.2] (half-width 8.2) | 56.6 / 6.5 | 0.361 / 0.493 | 26.7 | 81% | 39.5 | 12.2 | 69% / 55% | 0, 0 |
| ev2_steal (steal only) | TOUGH | 1-24 (24) | +7.1 [-0.1, +14.6] (half-width 7.3) | 17.2 / 10.1 | 0.438 / 0.472 | 0.0 | - | 0.0 | 10.3 | 69% / 50% | 0, 0 |
| ev2_r12 (re-raise only) | TOUGH | 1-24 (24) | +46.3 [+34.5, +58.0] (half-width 11.7) | 56.4 / 10.1 | 0.319 / 0.472 | 27.9 | 83% | 49.3 | 0.0 | - / - | 0, 0 |

Extension rule (ev2 half-width above 10): fired SOFT=True TOUGH=True (24-seed half-widths 11.1, 12.8); the verdicts use the 48-seed rows where it fired.
- B1 (ev2 minus base on SOFT >= +5, lower end > 0): +28.8 [+19.4, +38.0] -> **PASS**
- B2 (ev2 minus base on TOUGH >= -3): +50.1 [+41.8, +58.2] -> **PASS**
- B3 (each single rung, each table >= -5, point estimates): ev2_steal SOFT +16.6 [+3.6, +29.1]; ev2_steal TOUGH +7.1 [-0.1, +14.6]; ev2_r12 SOFT +6.8 [-2.9, +15.6]; ev2_r12 TOUGH +46.3 [+34.5, +58.0] -> **PASS**

ev2_steal SOFT split by estimated match start vs 00:18:41 (start = run start + wall of earlier matches in the same slot; retry run excluded from 'before/after' only if absent): before: 37 matches, diff +30.9 [+7.3, +57.3]; after: 107 matches, diff +15.1 [-1.3, +29.9]

Rebuild census (estimated starts): ev2/develop_field: 294 matches, 150 started after, 0 in the +-5 min window (hero error/timeout in 0); ev2/develop_strong: 288 matches, 144 started after, 0 in the +-5 min window (hero error/timeout in 0); ev2_steal/develop_field: 150 matches, 113 started after, 102 in the +-5 min window (hero error/timeout in 0); ev2_r12/develop_field: 144 matches, 144 started after, 0 in the +-5 min window (hero error/timeout in 0); ev2_r12/develop_strong: 144 matches, 144 started after, 0 in the +-5 min window (hero error/timeout in 0); base/develop_field: 294 matches, 150 started after, 0 in the +-5 min window (hero error/timeout in 0); base/develop_strong: 288 matches, 144 started after, 0 in the +-5 min window (hero error/timeout in 0)
