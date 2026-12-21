# Paired comparison

Engine: 2026.

A = `ev11_rec_debug`, B = `ev11_probe_debug`; BB = 100 chips; 400 hands per match; 120 matches (0 failed).

| scope | clusters | A BB/100 [95% CI] | B BB/100 [95% CI] | A-B BB/100 [95% CI] |
|---|---|---|---|---|
| all tables | 10 | 11.6 [2.9, 21.0] | -5.7 [-11.4, 0.2] | 17.3 [10.7, 23.8] |
| table 0 (worst): aggressor,mathematician,ref_bot_2,shark,template | 10 | 11.6 [2.9, 21.0] | -5.7 [-11.4, 0.2] | 17.3 [10.7, 23.8] |

Intervals: bootstrap over (table, seed) clusters; with few clusters they are rough.

| bot | matches | bust rate | errors | timeouts | decisions | mean ms | max ms |
|---|---|---|---|---|---|---|---|
| A:aggressor | 60 | 0.883 | 0 | 0 | 7576 | 0.01 | 0.51 |
| A:ev11_rec_debug | 60 | 0.367 | 0 | 0 | 20487 | 1.23 | 29.85 |
| A:mathematician | 60 | 0.117 | 0 | 0 | 30680 | 0.00 | 0.68 |
| A:ref_bot_2 | 60 | 0.417 | 0 | 0 | 40440 | 0.00 | 0.97 |
| A:shark | 60 | 0.183 | 0 | 0 | 26949 | 0.01 | 0.88 |
| A:template | 60 | 0.117 | 0 | 0 | 21799 | 0.01 | 3.15 |
| B:aggressor | 60 | 0.883 | 0 | 0 | 8780 | 0.01 | 2.52 |
| B:ev11_probe_debug | 60 | 0.517 | 0 | 0 | 15124 | 1.14 | 33.53 |
| B:mathematician | 60 | 0.150 | 0 | 0 | 30592 | 0.00 | 4.32 |
| B:ref_bot_2 | 60 | 0.500 | 0 | 0 | 39768 | 0.00 | 0.59 |
| B:shark | 60 | 0.267 | 0 | 0 | 26220 | 0.01 | 6.49 |
| B:template | 60 | 0.133 | 0 | 0 | 22635 | 0.01 | 1.24 |
