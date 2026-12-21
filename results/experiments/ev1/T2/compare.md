# Paired comparison

Engine: 2026.

A = `ev1_debug`, B = `base_flags_off`; BB = 100 chips; 400 hands per match; 240 matches (0 failed).

| scope | clusters | A BB/100 [95% CI] | B BB/100 [95% CI] | A-B BB/100 [95% CI] |
|---|---|---|---|---|
| all tables | 20 | 10.4 [4.0, 16.5] | 15.1 [8.1, 22.3] | -4.7 [-11.5, 2.6] |
| table 0 (worst): aggressor,mathematician,ref_bot_2,shark,template | 20 | 10.4 [4.0, 16.5] | 15.1 [8.1, 22.3] | -4.7 [-11.5, 2.6] |

Intervals: bootstrap over (table, seed) clusters; with few clusters they are rough.

| bot | matches | bust rate | errors | timeouts | decisions | mean ms | max ms |
|---|---|---|---|---|---|---|---|
| A:aggressor | 120 | 0.850 | 0 | 0 | 17740 | 0.01 | 0.23 |
| A:ev1_debug | 120 | 0.408 | 0 | 0 | 39664 | 1.23 | 22.10 |
| A:mathematician | 120 | 0.183 | 0 | 0 | 59996 | 0.00 | 0.44 |
| A:ref_bot_2 | 120 | 0.417 | 0 | 0 | 78651 | 0.00 | 0.51 |
| A:shark | 120 | 0.258 | 0 | 0 | 50423 | 0.01 | 1.74 |
| A:template | 120 | 0.242 | 0 | 0 | 38765 | 0.01 | 0.49 |
| B:aggressor | 120 | 0.858 | 0 | 0 | 16213 | 0.01 | 0.73 |
| B:base_flags_off | 120 | 0.358 | 0 | 0 | 42468 | 0.72 | 31.44 |
| B:mathematician | 120 | 0.150 | 0 | 0 | 60871 | 0.00 | 0.30 |
| B:ref_bot_2 | 120 | 0.433 | 0 | 0 | 76703 | 0.00 | 0.42 |
| B:shark | 120 | 0.208 | 0 | 0 | 52329 | 0.01 | 0.48 |
| B:template | 120 | 0.217 | 0 | 0 | 39404 | 0.01 | 1.28 |
