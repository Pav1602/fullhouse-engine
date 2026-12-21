# Paired comparison

Engine: 2026.

A = `skantbot8`, B = `shark`; BB = 100 chips; 400 hands per match; 120 matches (0 failed).

| scope | clusters | A BB/100 [95% CI] | B BB/100 [95% CI] | A-B BB/100 [95% CI] |
|---|---|---|---|---|
| all tables | 10 | 10.5 [0.7, 20.9] | 10.2 [2.8, 18.1] | 0.3 [-13.6, 14.0] |
| table 0 (worst): aggressor,mathematician,ref_bot_2,shark,template | 10 | 10.5 [0.7, 20.9] | 10.2 [2.8, 18.1] | 0.3 [-13.6, 14.0] |

Intervals: bootstrap over (table, seed) clusters; with few clusters they are rough.

| bot | matches | bust rate | errors | timeouts | decisions | mean ms | max ms |
|---|---|---|---|---|---|---|---|
| A:aggressor | 60 | 0.850 | 0 | 0 | 7678 | 0.01 | 0.13 |
| A:mathematician | 60 | 0.150 | 0 | 0 | 30145 | 0.00 | 0.16 |
| A:ref_bot_2 | 60 | 0.400 | 0 | 0 | 40625 | 0.00 | 0.10 |
| A:shark | 60 | 0.267 | 0 | 0 | 24848 | 0.01 | 0.20 |
| A:skantbot8 | 60 | 0.367 | 0 | 0 | 20283 | 0.43 | 10.60 |
| A:template | 60 | 0.133 | 0 | 0 | 21332 | 0.01 | 0.72 |
| B:aggressor | 60 | 0.900 | 0 | 0 | 7502 | 0.01 | 0.21 |
| B:mathematician | 60 | 0.133 | 0 | 0 | 31351 | 0.00 | 0.33 |
| B:ref_bot_2 | 60 | 0.200 | 0 | 0 | 42620 | 0.00 | 0.34 |
| B:shark | 60 | 0.300 | 0 | 0 | 26440 | 0.01 | 0.17 |
| B:shark_hero | 60 | 0.200 | 0 | 0 | 22148 | 0.01 | 0.32 |
| B:template | 60 | 0.067 | 0 | 0 | 22365 | 0.01 | 0.29 |
