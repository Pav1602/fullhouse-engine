# Scorecard `base800`

Integrity: 4680 matches, 0 failed, 0 with bot errors (0 errors, 0 timeouts), 0 with a hero decision over 1 s (hero slowest 0.179 s).

Hero `skantbot8`, mode subprocess, 800 hands per match (nominal), 4680 matches, 0 failed. BB = 100 chips; intervals are 95% bootstrap over seeds.

| scenario | split | seeds | BB/100 | chips/match | top stack | sole survivor | hero bust | players left | hero bust hand | opp bust rate |
|---|---|---|---|---|---|---|---|---|---|---|
| develop_one_neutral | develop | 60 | 8.1 [5.6, 10.7] | 6517 [4515, 8579] | 29.2% [25.3, 33.3] | 15.0% [11.1, 19.2] | 62.8% [58.1, 67.2] | 1.54 [1.47, 1.62] | 203 | 0.766 |
| develop_one_tight | develop | 60 | 5.5 [2.8, 8.2] | 4406 [2256, 6569] | 26.9% [22.5, 31.4] | 8.9% [6.1, 11.9] | 62.2% [57.2, 67.5] | 2.21 [2.11, 2.31] | 214 | 0.633 |
| develop_one_loose | develop | 60 | 9.6 [6.3, 12.7] | 7651 [5076, 10124] | 30.6% [25.8, 35.0] | 20.8% [16.7, 25.0] | 62.2% [57.5, 66.9] | 1.29 [1.24, 1.34] | 174 | 0.817 |
| develop_one_aggressive | develop | 60 | 3.3 [0.2, 6.4] | 2615 [183, 5130] | 20.8% [16.4, 25.3] | 10.8% [7.8, 13.9] | 70.3% [65.0, 75.3] | 1.57 [1.49, 1.64] | 193 | 0.746 |
| validate_one_neutral | validate | 60 | 15.0 [11.3, 18.8] | 11977 [9035, 15026] | 38.6% [32.8, 44.4] | 20.8% [16.7, 25.6] | 50.3% [44.7, 56.1] | 1.59 [1.53, 1.65] | 200 | 0.782 |
| validate_one_tight | validate | 60 | 13.3 [9.8, 17.1] | 10659 [7802, 13693] | 36.9% [31.4, 42.8] | 19.4% [15.0, 24.4] | 52.5% [46.9, 58.1] | 1.84 [1.74, 1.95] | 192 | 0.726 |
| validate_one_loose | validate | 60 | 8.9 [5.4, 12.5] | 7130 [4328, 9994] | 29.7% [24.4, 34.7] | 20.6% [16.1, 25.0] | 64.4% [59.4, 69.7] | 1.29 [1.23, 1.34] | 201 | 0.814 |
| validate_one_aggressive | validate | 60 | 12.2 [8.6, 16.0] | 9747 [6884, 12839] | 32.5% [27.5, 37.8] | 21.4% [16.7, 26.7] | 55.8% [50.0, 61.4] | 1.38 [1.32, 1.45] | 197 | 0.812 |
| validate_one_nit | validate | 60 | 8.6 [6.2, 11.2] | 6915 [4985, 8934] | 34.7% [30.6, 39.2] | 8.3% [5.6, 11.1] | 52.2% [46.7, 57.5] | 2.67 [2.52, 2.83] | 223 | 0.561 |
| validate_one_maniac | validate | 60 | -0.5 [-2.9, 2.0] | -374 [-2314, 1593] | 15.3% [11.9, 18.9] | 12.5% [9.2, 15.8] | 77.8% [73.6, 81.7] | 1.15 [1.11, 1.19] | 215 | 0.815 |
| develop_mixed | develop | 60 | 6.6 [3.5, 9.8] | 5276 [2761, 7865] | 26.7% [21.9, 31.7] | 15.6% [11.7, 19.7] | 65.8% [60.6, 71.1] | 1.57 [1.49, 1.66] | 211 | 0.753 |
| validate_mixed | validate | 60 | 13.6 [10.4, 17.1] | 10914 [8344, 13697] | 35.8% [30.8, 41.1] | 22.8% [18.6, 26.9] | 55.6% [50.0, 60.8] | 1.49 [1.42, 1.57] | 212 | 0.790 |
| reference_bots | reference | 60 | 15.4 [12.9, 17.9] | 12304 [10287, 14305] | 58.3% [52.2, 64.2] | 2.5% [1.1, 4.2] | 35.0% [29.2, 40.6] | 3.08 [2.89, 3.26] | 94 | 0.514 |

**Headline**: average over scenarios 9.2 [7.9, 10.5] BB/100; worst scenario `validate_one_maniac` -0.5 [-2.9, 2.0] BB/100.
Overall (mean of scenario values): top stack 32.0%, sole survivor 15.3%, hero bust 59.0%, players left 1.74.

Errors in all bots: 0; timeouts: 0.
