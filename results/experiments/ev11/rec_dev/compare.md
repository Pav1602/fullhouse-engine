# Paired comparison

Engine: 2026.

A = `ev11_rec_debug`, B = `ev11_probe_debug`; BB = 100 chips; 400 hands per match; 600 matches (0 failed).

| scope | clusters | A BB/100 [95% CI] | B BB/100 [95% CI] | A-B BB/100 [95% CI] |
|---|---|---|---|---|
| all tables | 50 | 12.0 [5.8, 18.5] | 76.0 [71.3, 80.5] | -64.0 [-70.9, -56.7] |
| table 0: nlhe6-neutral-e1-s2,nlhe6-neutral-e1-s1,nlhe6-neutral-e1-s1,nlhe6-neutral-e0,nlhe6-neutral-e1-s0 | 10 | 15.2 [-3.6, 34.8] | 79.6 [73.0, 86.3] | -64.4 [-83.4, -43.1] |
| table 1: nlhe6-tight-e1-s1,nlhe6-tight-e0,nlhe6-tight-e1-s1,nlhe6-tight-e1-s0,nlhe6-tight-e1-s2 | 10 | 1.7 [-7.8, 12.4] | 60.0 [48.5, 70.8] | -58.4 [-70.1, -46.4] |
| table 2 (worst): nlhe6-loose-e1-s0,nlhe6-loose-e1-s1,nlhe6-loose-e1-s2,nlhe6-loose-e0,nlhe6-loose-e1-s2 | 10 | 16.6 [8.3, 25.0] | 86.5 [76.4, 96.9] | -69.9 [-80.4, -58.4] |
| table 3: nlhe6-aggressive-e0,nlhe6-aggressive-e1-s1,nlhe6-aggressive-e1-s0,nlhe6-aggressive-e1-s1,nlhe6-aggressive-e1-s2 | 10 | 14.7 [4.3, 25.0] | 75.1 [67.0, 83.0] | -60.5 [-72.7, -47.0] |
| table 4: nlhe6-tight-e0,nlhe6-tight-e1-s2,nlhe6-aggressive-e1-s2,nlhe6-aggressive-e0,nlhe6-loose-e0 | 10 | 11.8 [-5.1, 30.2] | 78.6 [72.6, 85.0] | -66.8 [-87.9, -46.1] |

Intervals: bootstrap over (table, seed) clusters; with few clusters they are rough.

| bot | matches | bust rate | errors | timeouts | decisions | mean ms | max ms |
|---|---|---|---|---|---|---|---|
| A:ev11_rec_debug | 300 | 0.547 | 0 | 0 | 122619 | 2.86 | 61.56 |
| A:nlhe6-aggressive-e0 | 120 | 0.633 | 0 | 0 | 33568 | 0.17 | 7.31 |
| A:nlhe6-aggressive-e1-s0 | 60 | 0.617 | 0 | 0 | 19367 | 0.16 | 6.12 |
| A:nlhe6-aggressive-e1-s1 | 60 | 0.717 | 0 | 0 | 16079 | 0.17 | 4.29 |
| A:nlhe6-aggressive-e1-s1_2 | 60 | 0.750 | 0 | 0 | 15147 | 0.17 | 4.92 |
| A:nlhe6-aggressive-e1-s2 | 120 | 0.650 | 0 | 0 | 38042 | 0.18 | 6.65 |
| A:nlhe6-loose-e0 | 120 | 0.700 | 0 | 0 | 37079 | 0.18 | 19.67 |
| A:nlhe6-loose-e1-s0 | 60 | 0.783 | 0 | 0 | 15309 | 0.18 | 7.19 |
| A:nlhe6-loose-e1-s1 | 60 | 0.683 | 0 | 0 | 18010 | 0.17 | 6.16 |
| A:nlhe6-loose-e1-s2 | 60 | 0.733 | 0 | 0 | 18617 | 0.18 | 5.00 |
| A:nlhe6-loose-e1-s2_2 | 60 | 0.650 | 0 | 0 | 19487 | 0.18 | 4.36 |
| A:nlhe6-neutral-e0 | 60 | 0.600 | 0 | 0 | 19250 | 0.17 | 6.63 |
| A:nlhe6-neutral-e1-s0 | 60 | 0.650 | 0 | 0 | 20600 | 0.18 | 20.44 |
| A:nlhe6-neutral-e1-s1 | 60 | 0.600 | 0 | 0 | 17080 | 0.15 | 7.14 |
| A:nlhe6-neutral-e1-s1_2 | 60 | 0.583 | 0 | 0 | 18755 | 0.16 | 5.11 |
| A:nlhe6-neutral-e1-s2 | 60 | 0.617 | 0 | 0 | 20106 | 0.17 | 11.10 |
| A:nlhe6-tight-e0 | 120 | 0.483 | 0 | 0 | 41098 | 0.15 | 9.47 |
| A:nlhe6-tight-e1-s0 | 60 | 0.517 | 0 | 0 | 17747 | 0.15 | 5.95 |
| A:nlhe6-tight-e1-s1 | 60 | 0.367 | 0 | 0 | 21972 | 0.15 | 9.29 |
| A:nlhe6-tight-e1-s1_2 | 60 | 0.500 | 0 | 0 | 19215 | 0.15 | 5.82 |
| A:nlhe6-tight-e1-s2 | 120 | 0.475 | 0 | 0 | 40125 | 0.16 | 11.19 |
| B:ev11_probe_debug | 300 | 0.130 | 0 | 0 | 119771 | 1.27 | 40.79 |
| B:nlhe6-aggressive-e0 | 120 | 0.750 | 0 | 0 | 33629 | 0.14 | 12.24 |
| B:nlhe6-aggressive-e1-s0 | 60 | 0.800 | 0 | 0 | 16478 | 0.14 | 7.24 |
| B:nlhe6-aggressive-e1-s1 | 60 | 0.733 | 0 | 0 | 16912 | 0.15 | 7.26 |
| B:nlhe6-aggressive-e1-s1_2 | 60 | 0.767 | 0 | 0 | 16005 | 0.15 | 5.31 |
| B:nlhe6-aggressive-e1-s2 | 120 | 0.775 | 0 | 0 | 33112 | 0.15 | 10.69 |
| B:nlhe6-loose-e0 | 120 | 0.817 | 0 | 0 | 31858 | 0.15 | 9.20 |
| B:nlhe6-loose-e1-s0 | 60 | 0.850 | 0 | 0 | 15044 | 0.15 | 4.77 |
| B:nlhe6-loose-e1-s1 | 60 | 0.867 | 0 | 0 | 15631 | 0.15 | 6.17 |
| B:nlhe6-loose-e1-s2 | 60 | 0.833 | 0 | 0 | 15798 | 0.15 | 5.90 |
| B:nlhe6-loose-e1-s2_2 | 60 | 0.783 | 0 | 0 | 16739 | 0.15 | 4.52 |
| B:nlhe6-neutral-e0 | 60 | 0.717 | 0 | 0 | 18778 | 0.15 | 5.64 |
| B:nlhe6-neutral-e1-s0 | 60 | 0.783 | 0 | 0 | 18353 | 0.15 | 7.93 |
| B:nlhe6-neutral-e1-s1 | 60 | 0.717 | 0 | 0 | 17502 | 0.14 | 6.98 |
| B:nlhe6-neutral-e1-s1_2 | 60 | 0.750 | 0 | 0 | 16651 | 0.14 | 6.39 |
| B:nlhe6-neutral-e1-s2 | 60 | 0.750 | 0 | 0 | 17561 | 0.15 | 9.19 |
| B:nlhe6-tight-e0 | 120 | 0.600 | 0 | 0 | 36379 | 0.14 | 7.76 |
| B:nlhe6-tight-e1-s0 | 60 | 0.450 | 0 | 0 | 19802 | 0.14 | 7.39 |
| B:nlhe6-tight-e1-s1 | 60 | 0.567 | 0 | 0 | 20056 | 0.14 | 4.06 |
| B:nlhe6-tight-e1-s1_2 | 60 | 0.667 | 0 | 0 | 17017 | 0.14 | 5.17 |
| B:nlhe6-tight-e1-s2 | 120 | 0.575 | 0 | 0 | 39391 | 0.14 | 8.65 |
