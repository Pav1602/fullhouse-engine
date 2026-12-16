# Paired comparison

Engine: 2026.

A = `P2_debug`, B = `base_flags_off`; BB = 100 chips; 400 hands per match; 600 matches (0 failed).

| scope | clusters | A BB/100 [95% CI] | B BB/100 [95% CI] | A-B BB/100 [95% CI] |
|---|---|---|---|---|
| all tables | 50 | 54.3 [48.3, 60.1] | 12.0 [5.8, 18.5] | 42.3 [34.5, 49.6] |
| table 0: nlhe6-neutral-e1-s2,nlhe6-neutral-e1-s1,nlhe6-neutral-e1-s1,nlhe6-neutral-e0,nlhe6-neutral-e1-s0 | 10 | 54.7 [45.3, 62.1] | 15.2 [-3.6, 34.8] | 39.5 [16.2, 59.5] |
| table 1: nlhe6-tight-e1-s1,nlhe6-tight-e0,nlhe6-tight-e1-s1,nlhe6-tight-e1-s0,nlhe6-tight-e1-s2 | 10 | 41.9 [32.0, 52.7] | 1.7 [-7.8, 12.4] | 40.2 [29.4, 50.6] |
| table 2: nlhe6-loose-e1-s0,nlhe6-loose-e1-s1,nlhe6-loose-e1-s2,nlhe6-loose-e0,nlhe6-loose-e1-s2 | 10 | 70.3 [56.2, 83.7] | 16.6 [8.3, 25.0] | 53.6 [40.1, 68.3] |
| table 3 (worst): nlhe6-aggressive-e0,nlhe6-aggressive-e1-s1,nlhe6-aggressive-e1-s0,nlhe6-aggressive-e1-s1,nlhe6-aggressive-e1-s2 | 10 | 52.5 [40.3, 64.2] | 14.7 [4.3, 25.0] | 37.8 [20.5, 51.6] |
| table 4: nlhe6-tight-e0,nlhe6-tight-e1-s2,nlhe6-aggressive-e1-s2,nlhe6-aggressive-e0,nlhe6-loose-e0 | 10 | 52.2 [38.5, 66.2] | 11.8 [-5.1, 30.2] | 40.4 [20.7, 61.1] |

Intervals: bootstrap over (table, seed) clusters; with few clusters they are rough.

| bot | matches | bust rate | errors | timeouts | decisions | mean ms | max ms |
|---|---|---|---|---|---|---|---|
| A:P2_debug | 300 | 0.287 | 0 | 0 | 104062 | 1.04 | 71.31 |
| A:nlhe6-aggressive-e0 | 120 | 0.692 | 0 | 0 | 32820 | 0.21 | 18.78 |
| A:nlhe6-aggressive-e1-s0 | 60 | 0.750 | 0 | 0 | 15310 | 0.19 | 13.21 |
| A:nlhe6-aggressive-e1-s1 | 60 | 0.633 | 0 | 0 | 18760 | 0.20 | 15.88 |
| A:nlhe6-aggressive-e1-s1_2 | 60 | 0.767 | 0 | 0 | 16367 | 0.20 | 13.75 |
| A:nlhe6-aggressive-e1-s2 | 120 | 0.758 | 0 | 0 | 33088 | 0.22 | 19.96 |
| A:nlhe6-loose-e0 | 120 | 0.800 | 0 | 0 | 32328 | 0.22 | 27.63 |
| A:nlhe6-loose-e1-s0 | 60 | 0.867 | 0 | 0 | 14977 | 0.20 | 11.53 |
| A:nlhe6-loose-e1-s1 | 60 | 0.783 | 0 | 0 | 15284 | 0.20 | 14.40 |
| A:nlhe6-loose-e1-s2 | 60 | 0.717 | 0 | 0 | 18235 | 0.20 | 9.85 |
| A:nlhe6-loose-e1-s2_2 | 60 | 0.833 | 0 | 0 | 16358 | 0.20 | 9.39 |
| A:nlhe6-neutral-e0 | 60 | 0.717 | 0 | 0 | 18236 | 0.16 | 4.30 |
| A:nlhe6-neutral-e1-s0 | 60 | 0.733 | 0 | 0 | 18370 | 0.17 | 5.15 |
| A:nlhe6-neutral-e1-s1 | 60 | 0.667 | 0 | 0 | 19415 | 0.16 | 4.57 |
| A:nlhe6-neutral-e1-s1_2 | 60 | 0.750 | 0 | 0 | 16977 | 0.16 | 6.36 |
| A:nlhe6-neutral-e1-s2 | 60 | 0.717 | 0 | 0 | 18022 | 0.17 | 4.29 |
| A:nlhe6-tight-e0 | 120 | 0.633 | 0 | 0 | 34854 | 0.19 | 15.37 |
| A:nlhe6-tight-e1-s0 | 60 | 0.483 | 0 | 0 | 19213 | 0.16 | 4.80 |
| A:nlhe6-tight-e1-s1 | 60 | 0.533 | 0 | 0 | 20463 | 0.16 | 4.34 |
| A:nlhe6-tight-e1-s1_2 | 60 | 0.667 | 0 | 0 | 17304 | 0.16 | 15.63 |
| A:nlhe6-tight-e1-s2 | 120 | 0.525 | 0 | 0 | 40393 | 0.19 | 27.69 |
| B:base_flags_off | 300 | 0.547 | 0 | 0 | 122619 | 3.35 | 97.76 |
| B:nlhe6-aggressive-e0 | 120 | 0.633 | 0 | 0 | 33568 | 0.24 | 33.98 |
| B:nlhe6-aggressive-e1-s0 | 60 | 0.617 | 0 | 0 | 19367 | 0.20 | 21.30 |
| B:nlhe6-aggressive-e1-s1 | 60 | 0.717 | 0 | 0 | 16079 | 0.23 | 21.90 |
| B:nlhe6-aggressive-e1-s1_2 | 60 | 0.750 | 0 | 0 | 15147 | 0.23 | 12.26 |
| B:nlhe6-aggressive-e1-s2 | 120 | 0.650 | 0 | 0 | 38042 | 0.25 | 18.20 |
| B:nlhe6-loose-e0 | 120 | 0.700 | 0 | 0 | 37079 | 0.25 | 36.77 |
| B:nlhe6-loose-e1-s0 | 60 | 0.783 | 0 | 0 | 15309 | 0.23 | 10.09 |
| B:nlhe6-loose-e1-s1 | 60 | 0.683 | 0 | 0 | 18010 | 0.22 | 19.59 |
| B:nlhe6-loose-e1-s2 | 60 | 0.733 | 0 | 0 | 18617 | 0.23 | 10.42 |
| B:nlhe6-loose-e1-s2_2 | 60 | 0.650 | 0 | 0 | 19487 | 0.23 | 7.31 |
| B:nlhe6-neutral-e0 | 60 | 0.600 | 0 | 0 | 19250 | 0.19 | 5.41 |
| B:nlhe6-neutral-e1-s0 | 60 | 0.650 | 0 | 0 | 20600 | 0.19 | 3.36 |
| B:nlhe6-neutral-e1-s1 | 60 | 0.600 | 0 | 0 | 17080 | 0.17 | 4.79 |
| B:nlhe6-neutral-e1-s1_2 | 60 | 0.583 | 0 | 0 | 18755 | 0.17 | 8.09 |
| B:nlhe6-neutral-e1-s2 | 60 | 0.617 | 0 | 0 | 20106 | 0.19 | 10.38 |
| B:nlhe6-tight-e0 | 120 | 0.483 | 0 | 0 | 41098 | 0.21 | 21.60 |
| B:nlhe6-tight-e1-s0 | 60 | 0.517 | 0 | 0 | 17747 | 0.18 | 20.34 |
| B:nlhe6-tight-e1-s1 | 60 | 0.367 | 0 | 0 | 21972 | 0.17 | 6.86 |
| B:nlhe6-tight-e1-s1_2 | 60 | 0.500 | 0 | 0 | 19215 | 0.17 | 8.46 |
| B:nlhe6-tight-e1-s2 | 120 | 0.475 | 0 | 0 | 40125 | 0.20 | 20.00 |
