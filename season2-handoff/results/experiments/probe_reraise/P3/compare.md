# Paired comparison

Engine: 2026.

A = `P3_debug`, B = `base_flags_off`; BB = 100 chips; 400 hands per match; 600 matches (0 failed).

| scope | clusters | A BB/100 [95% CI] | B BB/100 [95% CI] | A-B BB/100 [95% CI] |
|---|---|---|---|---|
| all tables | 50 | 35.1 [30.0, 40.4] | 12.0 [5.8, 18.5] | 23.1 [16.8, 29.5] |
| table 0: nlhe6-neutral-e1-s2,nlhe6-neutral-e1-s1,nlhe6-neutral-e1-s1,nlhe6-neutral-e0,nlhe6-neutral-e1-s0 | 10 | 34.3 [25.3, 44.2] | 15.2 [-3.6, 34.8] | 19.1 [1.4, 37.4] |
| table 1: nlhe6-tight-e1-s1,nlhe6-tight-e0,nlhe6-tight-e1-s1,nlhe6-tight-e1-s0,nlhe6-tight-e1-s2 | 10 | 27.1 [20.0, 34.4] | 1.7 [-7.8, 12.4] | 25.4 [14.5, 38.0] |
| table 2: nlhe6-loose-e1-s0,nlhe6-loose-e1-s1,nlhe6-loose-e1-s2,nlhe6-loose-e0,nlhe6-loose-e1-s2 | 10 | 49.0 [35.1, 63.5] | 16.6 [8.3, 25.0] | 32.4 [20.0, 45.9] |
| table 3 (worst): nlhe6-aggressive-e0,nlhe6-aggressive-e1-s1,nlhe6-aggressive-e1-s0,nlhe6-aggressive-e1-s1,nlhe6-aggressive-e1-s2 | 10 | 31.6 [21.1, 40.7] | 14.7 [4.3, 25.0] | 16.9 [6.6, 27.4] |
| table 4: nlhe6-tight-e0,nlhe6-tight-e1-s2,nlhe6-aggressive-e1-s2,nlhe6-aggressive-e0,nlhe6-loose-e0 | 10 | 33.6 [22.7, 45.6] | 11.8 [-5.1, 30.2] | 21.9 [7.0, 36.8] |

Intervals: bootstrap over (table, seed) clusters; with few clusters they are rough.

| bot | matches | bust rate | errors | timeouts | decisions | mean ms | max ms |
|---|---|---|---|---|---|---|---|
| A:P3_debug | 300 | 0.283 | 0 | 0 | 135746 | 2.22 | 62.42 |
| A:nlhe6-aggressive-e0 | 120 | 0.683 | 0 | 0 | 32368 | 0.17 | 9.83 |
| A:nlhe6-aggressive-e1-s0 | 60 | 0.733 | 0 | 0 | 16746 | 0.15 | 2.10 |
| A:nlhe6-aggressive-e1-s1 | 60 | 0.650 | 0 | 0 | 16880 | 0.16 | 4.40 |
| A:nlhe6-aggressive-e1-s1_2 | 60 | 0.717 | 0 | 0 | 15395 | 0.16 | 5.35 |
| A:nlhe6-aggressive-e1-s2 | 120 | 0.675 | 0 | 0 | 37050 | 0.18 | 10.36 |
| A:nlhe6-loose-e0 | 120 | 0.708 | 0 | 0 | 37777 | 0.20 | 14.25 |
| A:nlhe6-loose-e1-s0 | 60 | 0.783 | 0 | 0 | 15933 | 0.19 | 12.17 |
| A:nlhe6-loose-e1-s1 | 60 | 0.767 | 0 | 0 | 16221 | 0.19 | 9.00 |
| A:nlhe6-loose-e1-s2 | 60 | 0.700 | 0 | 0 | 18545 | 0.19 | 7.32 |
| A:nlhe6-loose-e1-s2_2 | 60 | 0.800 | 0 | 0 | 17076 | 0.19 | 14.87 |
| A:nlhe6-neutral-e0 | 60 | 0.567 | 0 | 0 | 19733 | 0.21 | 12.70 |
| A:nlhe6-neutral-e1-s0 | 60 | 0.683 | 0 | 0 | 18535 | 0.20 | 13.00 |
| A:nlhe6-neutral-e1-s1 | 60 | 0.533 | 0 | 0 | 19019 | 0.19 | 13.33 |
| A:nlhe6-neutral-e1-s1_2 | 60 | 0.683 | 0 | 0 | 16614 | 0.19 | 10.65 |
| A:nlhe6-neutral-e1-s2 | 60 | 0.633 | 0 | 0 | 19620 | 0.20 | 14.09 |
| A:nlhe6-tight-e0 | 120 | 0.517 | 0 | 0 | 41419 | 0.18 | 14.48 |
| A:nlhe6-tight-e1-s0 | 60 | 0.450 | 0 | 0 | 18473 | 0.18 | 21.98 |
| A:nlhe6-tight-e1-s1 | 60 | 0.400 | 0 | 0 | 21428 | 0.18 | 13.54 |
| A:nlhe6-tight-e1-s1_2 | 60 | 0.467 | 0 | 0 | 19295 | 0.18 | 16.46 |
| A:nlhe6-tight-e1-s2 | 120 | 0.508 | 0 | 0 | 40737 | 0.19 | 9.23 |
| B:base_flags_off | 300 | 0.547 | 0 | 0 | 122619 | 2.90 | 67.37 |
| B:nlhe6-aggressive-e0 | 120 | 0.633 | 0 | 0 | 33568 | 0.18 | 10.21 |
| B:nlhe6-aggressive-e1-s0 | 60 | 0.617 | 0 | 0 | 19367 | 0.16 | 2.41 |
| B:nlhe6-aggressive-e1-s1 | 60 | 0.717 | 0 | 0 | 16079 | 0.17 | 3.46 |
| B:nlhe6-aggressive-e1-s1_2 | 60 | 0.750 | 0 | 0 | 15147 | 0.17 | 4.00 |
| B:nlhe6-aggressive-e1-s2 | 120 | 0.650 | 0 | 0 | 38042 | 0.20 | 28.74 |
| B:nlhe6-loose-e0 | 120 | 0.700 | 0 | 0 | 37079 | 0.21 | 10.53 |
| B:nlhe6-loose-e1-s0 | 60 | 0.783 | 0 | 0 | 15309 | 0.20 | 26.13 |
| B:nlhe6-loose-e1-s1 | 60 | 0.683 | 0 | 0 | 18010 | 0.20 | 8.01 |
| B:nlhe6-loose-e1-s2 | 60 | 0.733 | 0 | 0 | 18617 | 0.21 | 14.16 |
| B:nlhe6-loose-e1-s2_2 | 60 | 0.650 | 0 | 0 | 19487 | 0.21 | 7.80 |
| B:nlhe6-neutral-e0 | 60 | 0.600 | 0 | 0 | 19250 | 0.21 | 12.42 |
| B:nlhe6-neutral-e1-s0 | 60 | 0.650 | 0 | 0 | 20600 | 0.22 | 19.37 |
| B:nlhe6-neutral-e1-s1 | 60 | 0.600 | 0 | 0 | 17080 | 0.19 | 26.08 |
| B:nlhe6-neutral-e1-s1_2 | 60 | 0.583 | 0 | 0 | 18755 | 0.20 | 18.81 |
| B:nlhe6-neutral-e1-s2 | 60 | 0.617 | 0 | 0 | 20106 | 0.22 | 39.98 |
| B:nlhe6-tight-e0 | 120 | 0.483 | 0 | 0 | 41098 | 0.19 | 25.64 |
| B:nlhe6-tight-e1-s0 | 60 | 0.517 | 0 | 0 | 17747 | 0.19 | 16.18 |
| B:nlhe6-tight-e1-s1 | 60 | 0.367 | 0 | 0 | 21972 | 0.18 | 8.56 |
| B:nlhe6-tight-e1-s1_2 | 60 | 0.500 | 0 | 0 | 19215 | 0.19 | 10.54 |
| B:nlhe6-tight-e1-s2 | 120 | 0.475 | 0 | 0 | 40125 | 0.19 | 20.72 |
