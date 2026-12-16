# Paired comparison

A = `skantbot8`, B = `shark`; BB = 100 chips; 400 hands per match; 48 matches (0 failed).

| scope | clusters | A BB/100 [95% CI] | B BB/100 [95% CI] | A-B BB/100 [95% CI] |
|---|---|---|---|---|
| all tables | 4 | 9.4 [-8.5, 28.8] | 7.7 [2.4, 14.5] | 1.7 [-17.9, 21.4] |
| table 0 (worst): aggressor,mathematician,ref_bot_2,shark,template | 4 | 9.4 [-8.5, 28.8] | 7.7 [2.4, 14.5] | 1.7 [-17.9, 21.4] |

Intervals: bootstrap over (table, seed) clusters; with few clusters they are rough.

| bot | matches | bust rate | errors | timeouts | decisions | mean ms | max ms |
|---|---|---|---|---|---|---|---|
| A:aggressor | 24 | 0.875 | 0 | 0 | 2806 | 0.01 | 0.22 |
| A:mathematician | 24 | 0.125 | 0 | 0 | 12287 | 0.00 | 0.32 |
| A:ref_bot_2 | 24 | 0.417 | 0 | 0 | 16464 | 0.00 | 0.12 |
| A:shark | 24 | 0.292 | 0 | 0 | 9181 | 0.01 | 0.17 |
| A:skantbot8 | 24 | 0.417 | 0 | 0 | 7435 | 0.58 | 14.01 |
| A:template | 24 | 0.125 | 0 | 0 | 8960 | 0.01 | 0.27 |
| B:aggressor | 24 | 0.917 | 0 | 0 | 2845 | 0.01 | 0.33 |
| B:mathematician | 24 | 0.125 | 0 | 0 | 12544 | 0.00 | 0.25 |
| B:ref_bot_2 | 24 | 0.208 | 0 | 0 | 17180 | 0.00 | 0.22 |
| B:shark | 24 | 0.292 | 0 | 0 | 9498 | 0.01 | 0.25 |
| B:shark_hero | 24 | 0.250 | 0 | 0 | 8761 | 0.01 | 0.59 |
| B:template | 24 | 0.042 | 0 | 0 | 9187 | 0.01 | 0.11 |
