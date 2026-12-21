# Paired comparison

Engine: 2026.  **STABLE DECKS ON: exploration only, not the official dealing.**

A = `skantbot8`, B = `shark`; BB = 100 chips; 400 hands per match; 480 matches (0 failed).

| scope | clusters | A BB/100 [95% CI] | B BB/100 [95% CI] | A-B BB/100 [95% CI] |
|---|---|---|---|---|
| all tables | 40 | 13.3 [9.2, 17.3] | 7.4 [4.0, 10.7] | 5.9 [0.5, 11.3] |
| table 0 (worst): aggressor,mathematician,ref_bot_2,shark,template | 40 | 13.3 [9.2, 17.3] | 7.4 [4.0, 10.7] | 5.9 [0.5, 11.3] |

Intervals: bootstrap over (table, seed) clusters; with few clusters they are rough.

| bot | matches | bust rate | errors | timeouts | decisions | mean ms | max ms |
|---|---|---|---|---|---|---|---|
| A:aggressor | 240 | 0.808 | 0 | 0 | 39664 | 0.01 | 2.92 |
| A:mathematician | 240 | 0.237 | 0 | 0 | 116816 | 0.00 | 4.14 |
| A:ref_bot_2 | 240 | 0.450 | 0 | 0 | 147492 | 0.00 | 4.31 |
| A:shark | 240 | 0.287 | 0 | 0 | 98732 | 0.01 | 5.92 |
| A:skantbot8 | 240 | 0.392 | 0 | 0 | 82335 | 0.85 | 39.82 |
| A:template | 240 | 0.250 | 0 | 0 | 78085 | 0.01 | 6.76 |
| B:aggressor | 240 | 0.863 | 0 | 0 | 35682 | 0.01 | 4.56 |
| B:mathematician | 240 | 0.163 | 0 | 0 | 123616 | 0.00 | 3.76 |
| B:ref_bot_2 | 240 | 0.229 | 0 | 0 | 166521 | 0.00 | 5.13 |
| B:shark | 240 | 0.233 | 0 | 0 | 105333 | 0.01 | 7.51 |
| B:shark_hero | 240 | 0.279 | 0 | 0 | 84719 | 0.01 | 5.79 |
| B:template | 240 | 0.208 | 0 | 0 | 78547 | 0.01 | 7.39 |
