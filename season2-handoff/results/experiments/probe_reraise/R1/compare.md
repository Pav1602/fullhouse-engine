# Paired comparison

Engine: 2026.

A = `P1_debug`, B = `base_flags_off`; BB = 100 chips; 400 hands per match; 240 matches (0 failed).

| scope | clusters | A BB/100 [95% CI] | B BB/100 [95% CI] | A-B BB/100 [95% CI] |
|---|---|---|---|---|
| all tables | 20 | -8.6 [-13.2, -3.8] | 15.1 [8.1, 22.3] | -23.7 [-31.6, -16.7] |
| table 0 (worst): aggressor,mathematician,ref_bot_2,shark,template | 20 | -8.6 [-13.2, -3.8] | 15.1 [8.1, 22.3] | -23.7 [-31.6, -16.7] |

Intervals: bootstrap over (table, seed) clusters; with few clusters they are rough.

| bot | matches | bust rate | errors | timeouts | decisions | mean ms | max ms |
|---|---|---|---|---|---|---|---|
| A:P1_debug | 120 | 0.600 | 0 | 0 | 26337 | 0.78 | 28.26 |
| A:aggressor | 120 | 0.800 | 0 | 0 | 19426 | 0.01 | 1.67 |
| A:mathematician | 120 | 0.233 | 0 | 0 | 59794 | 0.00 | 2.50 |
| A:ref_bot_2 | 120 | 0.508 | 0 | 0 | 79263 | 0.00 | 2.20 |
| A:shark | 120 | 0.258 | 0 | 0 | 52252 | 0.01 | 5.17 |
| A:template | 120 | 0.258 | 0 | 0 | 39544 | 0.01 | 6.74 |
| B:aggressor | 120 | 0.858 | 0 | 0 | 16213 | 0.01 | 3.71 |
| B:base_flags_off | 120 | 0.358 | 0 | 0 | 42468 | 0.83 | 21.94 |
| B:mathematician | 120 | 0.150 | 0 | 0 | 60871 | 0.00 | 0.74 |
| B:ref_bot_2 | 120 | 0.433 | 0 | 0 | 76703 | 0.00 | 8.15 |
| B:shark | 120 | 0.208 | 0 | 0 | 52329 | 0.01 | 3.96 |
| B:template | 120 | 0.217 | 0 | 0 | 39404 | 0.01 | 5.44 |
