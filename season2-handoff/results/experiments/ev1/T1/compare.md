# Paired comparison

Engine: 2026.

A = `ev1_debug`, B = `base_flags_off`; BB = 100 chips; 400 hands per match; 1200 matches (0 failed).

| scope | clusters | A BB/100 [95% CI] | B BB/100 [95% CI] | A-B BB/100 [95% CI] |
|---|---|---|---|---|
| all tables | 100 | 18.7 [14.2, 23.2] | 10.5 [6.5, 14.5] | 8.2 [5.1, 11.3] |
| table 0: nlhe6-neutral-e1-s2,nlhe6-neutral-e1-s1,nlhe6-neutral-e1-s1,nlhe6-neutral-e0,nlhe6-neutral-e1-s0 | 20 | 23.6 [13.0, 34.4] | 12.0 [1.2, 23.3] | 11.6 [1.6, 21.1] |
| table 1: nlhe6-tight-e1-s1,nlhe6-tight-e0,nlhe6-tight-e1-s1,nlhe6-tight-e1-s0,nlhe6-tight-e1-s2 | 20 | 13.7 [7.2, 19.9] | 4.7 [-1.0, 10.7] | 9.0 [4.9, 13.1] |
| table 2: nlhe6-loose-e1-s0,nlhe6-loose-e1-s1,nlhe6-loose-e1-s2,nlhe6-loose-e0,nlhe6-loose-e1-s2 | 20 | 26.1 [14.8, 36.9] | 14.5 [7.8, 21.4] | 11.6 [2.5, 19.8] |
| table 3: nlhe6-aggressive-e0,nlhe6-aggressive-e1-s1,nlhe6-aggressive-e1-s0,nlhe6-aggressive-e1-s1,nlhe6-aggressive-e1-s2 | 20 | 14.6 [4.7, 25.0] | 5.8 [-2.3, 14.1] | 8.8 [2.1, 15.9] |
| table 4 (worst): nlhe6-tight-e0,nlhe6-tight-e1-s2,nlhe6-aggressive-e1-s2,nlhe6-aggressive-e0,nlhe6-loose-e0 | 20 | 15.7 [5.3, 26.5] | 15.6 [5.2, 26.4] | 0.2 [0.0, 0.4] |

Intervals: bootstrap over (table, seed) clusters; with few clusters they are rough.

| bot | matches | bust rate | errors | timeouts | decisions | mean ms | max ms |
|---|---|---|---|---|---|---|---|
| A:ev1_debug | 600 | 0.490 | 0 | 0 | 260330 | 3.16 | 79.36 |
| A:nlhe6-aggressive-e0 | 240 | 0.633 | 0 | 0 | 71396 | 0.17 | 11.78 |
| A:nlhe6-aggressive-e1-s0 | 120 | 0.750 | 0 | 0 | 34871 | 0.16 | 10.69 |
| A:nlhe6-aggressive-e1-s1 | 120 | 0.683 | 0 | 0 | 34247 | 0.18 | 5.05 |
| A:nlhe6-aggressive-e1-s1_2 | 120 | 0.725 | 0 | 0 | 31653 | 0.18 | 42.76 |
| A:nlhe6-aggressive-e1-s2 | 240 | 0.679 | 0 | 0 | 72238 | 0.18 | 12.56 |
| A:nlhe6-loose-e0 | 240 | 0.729 | 0 | 0 | 73528 | 0.19 | 8.43 |
| A:nlhe6-loose-e1-s0 | 120 | 0.775 | 0 | 0 | 30737 | 0.19 | 9.37 |
| A:nlhe6-loose-e1-s1 | 120 | 0.783 | 0 | 0 | 33129 | 0.18 | 6.11 |
| A:nlhe6-loose-e1-s2 | 120 | 0.683 | 0 | 0 | 39667 | 0.19 | 4.38 |
| A:nlhe6-loose-e1-s2_2 | 120 | 0.750 | 0 | 0 | 36378 | 0.19 | 10.87 |
| A:nlhe6-neutral-e0 | 120 | 0.617 | 0 | 0 | 37414 | 0.20 | 32.57 |
| A:nlhe6-neutral-e1-s0 | 120 | 0.608 | 0 | 0 | 41241 | 0.21 | 14.63 |
| A:nlhe6-neutral-e1-s1 | 120 | 0.642 | 0 | 0 | 35683 | 0.18 | 16.14 |
| A:nlhe6-neutral-e1-s1_2 | 120 | 0.717 | 0 | 0 | 32825 | 0.19 | 24.70 |
| A:nlhe6-neutral-e1-s2 | 120 | 0.633 | 0 | 0 | 38480 | 0.21 | 14.35 |
| A:nlhe6-tight-e0 | 240 | 0.471 | 0 | 0 | 85420 | 0.17 | 11.47 |
| A:nlhe6-tight-e1-s0 | 120 | 0.475 | 0 | 0 | 38003 | 0.16 | 4.74 |
| A:nlhe6-tight-e1-s1 | 120 | 0.408 | 0 | 0 | 44555 | 0.16 | 10.48 |
| A:nlhe6-tight-e1-s1_2 | 120 | 0.575 | 0 | 0 | 38194 | 0.16 | 10.83 |
| A:nlhe6-tight-e1-s2 | 240 | 0.487 | 0 | 0 | 79526 | 0.17 | 26.60 |
| B:base_flags_off | 600 | 0.538 | 0 | 0 | 248293 | 2.64 | 65.88 |
| B:nlhe6-aggressive-e0 | 240 | 0.621 | 0 | 0 | 71694 | 0.17 | 8.80 |
| B:nlhe6-aggressive-e1-s0 | 120 | 0.558 | 0 | 0 | 40397 | 0.16 | 20.75 |
| B:nlhe6-aggressive-e1-s1 | 120 | 0.733 | 0 | 0 | 32151 | 0.18 | 15.91 |
| B:nlhe6-aggressive-e1-s1_2 | 120 | 0.708 | 0 | 0 | 30931 | 0.18 | 8.47 |
| B:nlhe6-aggressive-e1-s2 | 240 | 0.679 | 0 | 0 | 73103 | 0.18 | 21.04 |
| B:nlhe6-loose-e0 | 240 | 0.700 | 0 | 0 | 73676 | 0.19 | 7.39 |
| B:nlhe6-loose-e1-s0 | 120 | 0.758 | 0 | 0 | 31714 | 0.19 | 6.19 |
| B:nlhe6-loose-e1-s1 | 120 | 0.692 | 0 | 0 | 36189 | 0.19 | 12.40 |
| B:nlhe6-loose-e1-s2 | 120 | 0.667 | 0 | 0 | 39846 | 0.19 | 12.32 |
| B:nlhe6-loose-e1-s2_2 | 120 | 0.717 | 0 | 0 | 36750 | 0.19 | 10.22 |
| B:nlhe6-neutral-e0 | 120 | 0.683 | 0 | 0 | 35097 | 0.21 | 10.33 |
| B:nlhe6-neutral-e1-s0 | 120 | 0.642 | 0 | 0 | 40024 | 0.21 | 12.24 |
| B:nlhe6-neutral-e1-s1 | 120 | 0.608 | 0 | 0 | 34062 | 0.19 | 20.46 |
| B:nlhe6-neutral-e1-s1_2 | 120 | 0.583 | 0 | 0 | 35686 | 0.19 | 10.89 |
| B:nlhe6-neutral-e1-s2 | 120 | 0.608 | 0 | 0 | 39234 | 0.21 | 9.46 |
| B:nlhe6-tight-e0 | 240 | 0.450 | 0 | 0 | 86571 | 0.16 | 12.04 |
| B:nlhe6-tight-e1-s0 | 120 | 0.508 | 0 | 0 | 37184 | 0.17 | 5.60 |
| B:nlhe6-tight-e1-s1 | 120 | 0.308 | 0 | 0 | 45529 | 0.16 | 6.50 |
| B:nlhe6-tight-e1-s1_2 | 120 | 0.467 | 0 | 0 | 39593 | 0.16 | 12.25 |
| B:nlhe6-tight-e1-s2 | 240 | 0.479 | 0 | 0 | 80996 | 0.17 | 19.34 |
