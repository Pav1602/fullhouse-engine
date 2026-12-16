# Paired comparison

Engine: 2026.  **STABLE DECKS ON: exploration only, not the official dealing.**

A = `skantbot8`, B = `shark`; BB = 100 chips; 400 hands per match; 120 matches (0 failed).

| scope | clusters | A BB/100 [95% CI] | B BB/100 [95% CI] | A-B BB/100 [95% CI] |
|---|---|---|---|---|
| all tables | 10 | 15.3 [8.4, 23.3] | 6.3 [-0.4, 13.0] | 9.1 [-2.4, 19.8] |
| table 0 (worst): aggressor,mathematician,ref_bot_2,shark,template | 10 | 15.3 [8.4, 23.3] | 6.3 [-0.4, 13.0] | 9.1 [-2.4, 19.8] |

Intervals: bootstrap over (table, seed) clusters; with few clusters they are rough.

| bot | matches | bust rate | errors | timeouts | decisions | mean ms | max ms |
|---|---|---|---|---|---|---|---|
| A:aggressor | 60 | 0.883 | 0 | 0 | 7986 | 0.01 | 0.12 |
| A:mathematician | 60 | 0.133 | 0 | 0 | 30395 | 0.00 | 0.19 |
| A:ref_bot_2 | 60 | 0.383 | 0 | 0 | 39648 | 0.00 | 0.13 |
| A:shark | 60 | 0.200 | 0 | 0 | 26126 | 0.01 | 0.22 |
| A:skantbot8 | 60 | 0.333 | 0 | 0 | 20665 | 0.40 | 7.80 |
| A:template | 60 | 0.133 | 0 | 0 | 21154 | 0.00 | 0.19 |
| B:aggressor | 60 | 0.883 | 0 | 0 | 7636 | 0.01 | 0.11 |
| B:mathematician | 60 | 0.133 | 0 | 0 | 31214 | 0.00 | 0.14 |
| B:ref_bot_2 | 60 | 0.167 | 0 | 0 | 42406 | 0.00 | 0.10 |
| B:shark | 60 | 0.200 | 0 | 0 | 27225 | 0.01 | 0.19 |
| B:shark_hero | 60 | 0.233 | 0 | 0 | 22227 | 0.01 | 0.16 |
| B:template | 60 | 0.117 | 0 | 0 | 21187 | 0.00 | 0.15 |
