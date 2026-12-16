# Scorecard `base400`

Integrity: 4680 matches, 0 failed, 0 with bot errors (0 errors, 0 timeouts), 0 with a hero decision over 1 s (hero slowest 0.084 s).

Hero `skantbot8`, mode subprocess, 400 hands per match (nominal), 4680 matches, 0 failed. BB = 100 chips; intervals are 95% bootstrap over seeds.

| scenario | split | seeds | BB/100 | chips/match | top stack | sole survivor | hero bust | players left | hero bust hand | opp bust rate |
|---|---|---|---|---|---|---|---|---|---|---|
| develop_one_neutral | develop | 60 | 8.8 [4.3, 13.1] | 3513 [1718, 5258] | 26.9% [22.8, 31.4] | 1.4% [0.3, 2.8] | 53.9% [48.1, 59.7] | 2.36 [2.26, 2.45] | 141 | 0.621 |
| develop_one_tight | develop | 60 | 4.3 [0.4, 8.1] | 1723 [179, 3255] | 25.0% [20.6, 29.2] | 1.1% [0.3, 2.2] | 53.3% [48.1, 58.6] | 3.18 [3.07, 3.30] | 153 | 0.457 |
| develop_one_loose | develop | 60 | 10.4 [5.5, 15.2] | 4157 [2217, 6081] | 24.4% [20.3, 28.6] | 4.7% [2.8, 6.9] | 56.4% [51.4, 61.4] | 1.92 [1.84, 1.99] | 133 | 0.703 |
| develop_one_aggressive | develop | 60 | 2.5 [-2.2, 7.3] | 999 [-884, 2921] | 21.1% [16.9, 25.6] | 1.9% [0.6, 3.3] | 63.1% [58.1, 68.1] | 2.32 [2.21, 2.43] | 148 | 0.611 |
| validate_one_neutral | validate | 60 | 22.1 [16.0, 28.1] | 8824 [6386, 11258] | 32.8% [27.5, 38.1] | 7.5% [5.0, 10.3] | 42.8% [37.5, 48.6] | 2.29 [2.19, 2.40] | 137 | 0.656 |
| validate_one_tight | validate | 60 | 15.2 [9.9, 21.0] | 6062 [3956, 8394] | 32.5% [27.5, 37.8] | 3.6% [1.4, 6.1] | 46.1% [40.8, 51.4] | 2.81 [2.68, 2.95] | 139 | 0.545 |
| validate_one_loose | validate | 60 | 12.3 [6.5, 18.1] | 4922 [2614, 7256] | 25.3% [20.6, 30.0] | 8.9% [5.8, 11.9] | 56.4% [51.4, 61.9] | 1.78 [1.69, 1.87] | 147 | 0.732 |
| validate_one_aggressive | validate | 60 | 17.8 [12.3, 23.9] | 7128 [4910, 9571] | 28.3% [23.6, 33.3] | 9.2% [6.1, 12.5] | 47.5% [41.9, 52.8] | 1.90 [1.81, 1.98] | 131 | 0.725 |
| validate_one_nit | validate | 60 | 10.0 [6.0, 14.1] | 4004 [2383, 5645] | 32.2% [27.5, 37.2] | 0.6% [0.0, 1.4] | 41.7% [36.1, 47.2] | 3.72 [3.57, 3.88] | 145 | 0.373 |
| validate_one_maniac | validate | 60 | -1.8 [-6.3, 2.9] | -710 [-2516, 1171] | 13.3% [9.7, 17.2] | 5.0% [3.1, 7.2] | 67.2% [61.9, 72.2] | 1.66 [1.57, 1.74] | 159 | 0.734 |
| develop_mixed | develop | 60 | 8.6 [3.5, 13.6] | 3421 [1418, 5453] | 23.1% [18.6, 27.8] | 4.7% [2.5, 7.2] | 54.7% [49.7, 59.7] | 2.47 [2.36, 2.58] | 140 | 0.596 |
| validate_mixed | validate | 60 | 16.8 [11.6, 22.2] | 6715 [4646, 8890] | 28.9% [24.4, 33.6] | 5.6% [3.1, 8.1] | 46.9% [41.1, 52.2] | 2.21 [2.11, 2.33] | 150 | 0.663 |
| reference_bots | reference | 60 | 15.7 [12.2, 19.1] | 6263 [4900, 7637] | 45.8% [41.1, 50.8] | 0.3% [0.0, 0.8] | 34.4% [28.9, 40.3] | 3.71 [3.50, 3.91] | 86 | 0.389 |

**Headline**: average over scenarios 11.0 [9.1, 12.9] BB/100; worst scenario `validate_one_maniac` -1.8 [-6.3, 2.9] BB/100.
Overall (mean of scenario values): top stack 27.7%, sole survivor 4.2%, hero bust 51.1%, players left 2.49.

Errors in all bots: 0; timeouts: 0.
