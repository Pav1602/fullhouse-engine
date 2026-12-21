# Paired comparison

Engine: 2026.

A = `ev11_debug`, B = `base_flags_off`; BB = 100 chips; 400 hands per match; 1200 matches (0 failed).

| scope | clusters | A BB/100 [95% CI] | B BB/100 [95% CI] | A-B BB/100 [95% CI] |
|---|---|---|---|---|
| all tables | 100 | 60.0 [55.5, 64.5] | 10.5 [6.5, 14.5] | 49.5 [44.0, 55.1] |
| table 0 (worst): nlhe6-neutral-e1-s2,nlhe6-neutral-e1-s1,nlhe6-neutral-e1-s1,nlhe6-neutral-e0,nlhe6-neutral-e1-s0 | 20 | 50.6 [41.8, 59.4] | 12.0 [1.2, 23.3] | 38.6 [25.3, 51.7] |
| table 1: nlhe6-tight-e1-s1,nlhe6-tight-e0,nlhe6-tight-e1-s1,nlhe6-tight-e1-s0,nlhe6-tight-e1-s2 | 20 | 51.8 [43.7, 60.3] | 4.7 [-1.0, 10.7] | 47.1 [38.8, 55.5] |
| table 2: nlhe6-loose-e1-s0,nlhe6-loose-e1-s1,nlhe6-loose-e1-s2,nlhe6-loose-e0,nlhe6-loose-e1-s2 | 20 | 74.5 [65.8, 83.5] | 14.5 [7.8, 21.4] | 60.0 [50.7, 70.0] |
| table 3: nlhe6-aggressive-e0,nlhe6-aggressive-e1-s1,nlhe6-aggressive-e1-s0,nlhe6-aggressive-e1-s1,nlhe6-aggressive-e1-s2 | 20 | 62.1 [50.4, 72.2] | 5.8 [-2.3, 14.1] | 56.3 [40.5, 69.8] |
| table 4: nlhe6-tight-e0,nlhe6-tight-e1-s2,nlhe6-aggressive-e1-s2,nlhe6-aggressive-e0,nlhe6-loose-e0 | 20 | 61.2 [51.3, 71.2] | 15.6 [5.2, 26.4] | 45.6 [32.6, 58.1] |

Intervals: bootstrap over (table, seed) clusters; with few clusters they are rough.

| bot | matches | bust rate | errors | timeouts | decisions | mean ms | max ms |
|---|---|---|---|---|---|---|---|
| A:ev11_debug | 600 | 0.220 | 0 | 0 | 244855 | 1.71 | 61.85 |
| A:nlhe6-aggressive-e0 | 240 | 0.713 | 0 | 0 | 69713 | 0.14 | 9.06 |
| A:nlhe6-aggressive-e1-s0 | 120 | 0.758 | 0 | 0 | 34986 | 0.14 | 5.70 |
| A:nlhe6-aggressive-e1-s1 | 120 | 0.742 | 0 | 0 | 31665 | 0.15 | 5.84 |
| A:nlhe6-aggressive-e1-s1_2 | 120 | 0.733 | 0 | 0 | 32649 | 0.15 | 5.26 |
| A:nlhe6-aggressive-e1-s2 | 240 | 0.779 | 0 | 0 | 65565 | 0.15 | 14.12 |
| A:nlhe6-loose-e0 | 240 | 0.750 | 0 | 0 | 67597 | 0.15 | 7.57 |
| A:nlhe6-loose-e1-s0 | 120 | 0.900 | 0 | 0 | 27543 | 0.16 | 8.54 |
| A:nlhe6-loose-e1-s1 | 120 | 0.792 | 0 | 0 | 32334 | 0.16 | 8.71 |
| A:nlhe6-loose-e1-s2 | 120 | 0.767 | 0 | 0 | 34268 | 0.16 | 10.88 |
| A:nlhe6-loose-e1-s2_2 | 120 | 0.758 | 0 | 0 | 36064 | 0.16 | 6.15 |
| A:nlhe6-neutral-e0 | 120 | 0.683 | 0 | 0 | 36882 | 0.15 | 13.85 |
| A:nlhe6-neutral-e1-s0 | 120 | 0.692 | 0 | 0 | 38659 | 0.16 | 17.46 |
| A:nlhe6-neutral-e1-s1 | 120 | 0.650 | 0 | 0 | 34224 | 0.15 | 5.42 |
| A:nlhe6-neutral-e1-s1_2 | 120 | 0.683 | 0 | 0 | 34225 | 0.15 | 13.99 |
| A:nlhe6-neutral-e1-s2 | 120 | 0.600 | 0 | 0 | 40070 | 0.16 | 9.34 |
| A:nlhe6-tight-e0 | 240 | 0.600 | 0 | 0 | 78346 | 0.14 | 24.57 |
| A:nlhe6-tight-e1-s0 | 120 | 0.500 | 0 | 0 | 37784 | 0.15 | 5.80 |
| A:nlhe6-tight-e1-s1 | 120 | 0.517 | 0 | 0 | 42128 | 0.14 | 6.49 |
| A:nlhe6-tight-e1-s1_2 | 120 | 0.675 | 0 | 0 | 36072 | 0.14 | 5.54 |
| A:nlhe6-tight-e1-s2 | 240 | 0.583 | 0 | 0 | 77295 | 0.14 | 19.34 |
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
