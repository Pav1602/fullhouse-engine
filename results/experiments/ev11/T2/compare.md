# Paired comparison

Engine: 2026.

A = `ev11_debug`, B = `base_flags_off`; BB = 100 chips; 400 hands per match; 240 matches (0 failed).

| scope | clusters | A BB/100 [95% CI] | B BB/100 [95% CI] | A-B BB/100 [95% CI] |
|---|---|---|---|---|
| all tables | 20 | 14.9 [8.6, 21.2] | 15.1 [8.1, 22.3] | -0.2 [-4.2, 4.6] |
| table 0 (worst): aggressor,mathematician,ref_bot_2,shark,template | 20 | 14.9 [8.6, 21.2] | 15.1 [8.1, 22.3] | -0.2 [-4.2, 4.6] |

Intervals: bootstrap over (table, seed) clusters; with few clusters they are rough.

| bot | matches | bust rate | errors | timeouts | decisions | mean ms | max ms |
|---|---|---|---|---|---|---|---|
| A:aggressor | 120 | 0.842 | 0 | 0 | 16672 | 0.01 | 2.31 |
| A:ev11_debug | 120 | 0.342 | 0 | 0 | 44097 | 1.27 | 58.34 |
| A:mathematician | 120 | 0.175 | 0 | 0 | 60395 | 0.00 | 0.40 |
| A:ref_bot_2 | 120 | 0.400 | 0 | 0 | 78004 | 0.00 | 1.28 |
| A:shark | 120 | 0.242 | 0 | 0 | 50556 | 0.01 | 3.02 |
| A:template | 120 | 0.225 | 0 | 0 | 38681 | 0.01 | 3.48 |
| B:aggressor | 120 | 0.858 | 0 | 0 | 16213 | 0.01 | 0.73 |
| B:base_flags_off | 120 | 0.358 | 0 | 0 | 42468 | 0.72 | 31.44 |
| B:mathematician | 120 | 0.150 | 0 | 0 | 60871 | 0.00 | 0.30 |
| B:ref_bot_2 | 120 | 0.433 | 0 | 0 | 76703 | 0.00 | 0.42 |
| B:shark | 120 | 0.208 | 0 | 0 | 52329 | 0.01 | 0.48 |
| B:template | 120 | 0.217 | 0 | 0 | 39404 | 0.01 | 1.28 |
