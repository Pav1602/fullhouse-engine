# Paired comparison

Engine: 2026.

A = `skantbot8`, B = `shark`; BB = 100 chips; 400 hands per match; 480 matches (0 failed).

| scope | clusters | A BB/100 [95% CI] | B BB/100 [95% CI] | A-B BB/100 [95% CI] |
|---|---|---|---|---|
| all tables | 40 | 11.2 [6.4, 16.1] | 6.1 [2.0, 10.5] | 5.1 [-1.9, 11.7] |
| table 0 (worst): aggressor,mathematician,ref_bot_2,shark,template | 40 | 11.2 [6.4, 16.1] | 6.1 [2.0, 10.5] | 5.1 [-1.9, 11.7] |

Intervals: bootstrap over (table, seed) clusters; with few clusters they are rough.

| bot | matches | bust rate | errors | timeouts | decisions | mean ms | max ms |
|---|---|---|---|---|---|---|---|
| A:aggressor | 240 | 0.825 | 0 | 0 | 38905 | 0.01 | 1.02 |
| A:mathematician | 240 | 0.221 | 0 | 0 | 119220 | 0.00 | 3.90 |
| A:ref_bot_2 | 240 | 0.450 | 0 | 0 | 149351 | 0.00 | 9.29 |
| A:shark | 240 | 0.263 | 0 | 0 | 101392 | 0.01 | 1.76 |
| A:skantbot8 | 240 | 0.408 | 0 | 0 | 81007 | 0.72 | 39.25 |
| A:template | 240 | 0.263 | 0 | 0 | 78780 | 0.01 | 0.60 |
| B:aggressor | 240 | 0.846 | 0 | 0 | 36364 | 0.01 | 1.32 |
| B:mathematician | 240 | 0.179 | 0 | 0 | 123479 | 0.00 | 0.90 |
| B:ref_bot_2 | 240 | 0.263 | 0 | 0 | 165035 | 0.00 | 4.22 |
| B:shark | 240 | 0.267 | 0 | 0 | 105318 | 0.01 | 4.51 |
| B:shark_hero | 240 | 0.287 | 0 | 0 | 85169 | 0.01 | 7.05 |
| B:template | 240 | 0.200 | 0 | 0 | 78954 | 0.01 | 2.97 |
