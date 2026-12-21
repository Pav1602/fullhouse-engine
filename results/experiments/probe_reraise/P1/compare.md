# Paired comparison

Engine: 2026.

A = `P1_debug`, B = `base_flags_off`; BB = 100 chips; 400 hands per match; 2400 matches (0 failed).

| scope | clusters | A BB/100 [95% CI] | B BB/100 [95% CI] | A-B BB/100 [95% CI] |
|---|---|---|---|---|
| all tables | 200 | 76.0 [73.5, 78.5] | 10.1 [7.3, 13.0] | 65.9 [62.1, 69.6] |
| table 0: nlhe6-neutral-e1-s2,nlhe6-neutral-e1-s1,nlhe6-neutral-e1-s1,nlhe6-neutral-e0,nlhe6-neutral-e1-s0 | 40 | 76.1 [70.2, 81.8] | 8.1 [1.8, 14.9] | 68.0 [58.6, 76.9] |
| table 1 (worst): nlhe6-tight-e1-s1,nlhe6-tight-e0,nlhe6-tight-e1-s1,nlhe6-tight-e1-s0,nlhe6-tight-e1-s2 | 40 | 67.7 [61.2, 74.1] | 9.2 [5.0, 13.4] | 58.5 [52.1, 64.8] |
| table 2: nlhe6-loose-e1-s0,nlhe6-loose-e1-s1,nlhe6-loose-e1-s2,nlhe6-loose-e0,nlhe6-loose-e1-s2 | 40 | 80.5 [74.7, 86.0] | 16.9 [10.3, 23.3] | 63.6 [55.4, 71.8] |
| table 3: nlhe6-aggressive-e0,nlhe6-aggressive-e1-s1,nlhe6-aggressive-e1-s0,nlhe6-aggressive-e1-s1,nlhe6-aggressive-e1-s2 | 40 | 75.4 [70.4, 80.3] | 5.1 [-1.3, 11.6] | 70.3 [62.1, 78.3] |
| table 4: nlhe6-tight-e0,nlhe6-tight-e1-s2,nlhe6-aggressive-e1-s2,nlhe6-aggressive-e0,nlhe6-loose-e0 | 40 | 80.5 [76.6, 84.6] | 11.3 [4.6, 18.1] | 69.2 [60.4, 77.9] |

Intervals: bootstrap over (table, seed) clusters; with few clusters they are rough.

| bot | matches | bust rate | errors | timeouts | decisions | mean ms | max ms |
|---|---|---|---|---|---|---|---|
| A:P1_debug | 1200 | 0.129 | 0 | 0 | 486746 | 0.95 | 55.66 |
| A:nlhe6-aggressive-e0 | 480 | 0.696 | 0 | 0 | 143583 | 0.16 | 22.39 |
| A:nlhe6-aggressive-e1-s0 | 240 | 0.771 | 0 | 0 | 72554 | 0.16 | 6.87 |
| A:nlhe6-aggressive-e1-s1 | 240 | 0.708 | 0 | 0 | 67921 | 0.17 | 14.27 |
| A:nlhe6-aggressive-e1-s1_2 | 240 | 0.758 | 0 | 0 | 66821 | 0.17 | 6.52 |
| A:nlhe6-aggressive-e1-s2 | 480 | 0.802 | 0 | 0 | 135438 | 0.17 | 9.40 |
| A:nlhe6-loose-e0 | 480 | 0.794 | 0 | 0 | 133907 | 0.18 | 20.20 |
| A:nlhe6-loose-e1-s0 | 240 | 0.796 | 0 | 0 | 67431 | 0.20 | 13.44 |
| A:nlhe6-loose-e1-s1 | 240 | 0.858 | 0 | 0 | 61818 | 0.19 | 7.61 |
| A:nlhe6-loose-e1-s2 | 240 | 0.821 | 0 | 0 | 66892 | 0.19 | 14.14 |
| A:nlhe6-loose-e1-s2_2 | 240 | 0.771 | 0 | 0 | 69102 | 0.19 | 15.61 |
| A:nlhe6-neutral-e0 | 240 | 0.717 | 0 | 0 | 72302 | 0.19 | 48.79 |
| A:nlhe6-neutral-e1-s0 | 240 | 0.775 | 0 | 0 | 65292 | 0.19 | 9.74 |
| A:nlhe6-neutral-e1-s1 | 240 | 0.729 | 0 | 0 | 68068 | 0.18 | 17.66 |
| A:nlhe6-neutral-e1-s1_2 | 240 | 0.721 | 0 | 0 | 68845 | 0.18 | 10.42 |
| A:nlhe6-neutral-e1-s2 | 240 | 0.750 | 0 | 0 | 71926 | 0.19 | 18.47 |
| A:nlhe6-tight-e0 | 480 | 0.608 | 0 | 0 | 152247 | 0.16 | 13.75 |
| A:nlhe6-tight-e1-s0 | 240 | 0.579 | 0 | 0 | 74859 | 0.17 | 22.26 |
| A:nlhe6-tight-e1-s1 | 240 | 0.558 | 0 | 0 | 81034 | 0.17 | 16.74 |
| A:nlhe6-tight-e1-s1_2 | 240 | 0.658 | 0 | 0 | 71920 | 0.17 | 15.12 |
| A:nlhe6-tight-e1-s2 | 480 | 0.625 | 0 | 0 | 154349 | 0.17 | 20.33 |
| B:base_flags_off | 1200 | 0.538 | 0 | 0 | 504457 | 2.94 | 90.55 |
| B:nlhe6-aggressive-e0 | 480 | 0.606 | 0 | 0 | 151771 | 0.19 | 20.54 |
| B:nlhe6-aggressive-e1-s0 | 240 | 0.562 | 0 | 0 | 79306 | 0.18 | 15.74 |
| B:nlhe6-aggressive-e1-s1 | 240 | 0.717 | 0 | 0 | 65801 | 0.19 | 28.26 |
| B:nlhe6-aggressive-e1-s1_2 | 240 | 0.650 | 0 | 0 | 69915 | 0.19 | 16.64 |
| B:nlhe6-aggressive-e1-s2 | 480 | 0.644 | 0 | 0 | 153132 | 0.20 | 12.30 |
| B:nlhe6-loose-e0 | 480 | 0.690 | 0 | 0 | 146126 | 0.21 | 18.12 |
| B:nlhe6-loose-e1-s0 | 240 | 0.775 | 0 | 0 | 66005 | 0.23 | 11.83 |
| B:nlhe6-loose-e1-s1 | 240 | 0.679 | 0 | 0 | 72665 | 0.22 | 11.65 |
| B:nlhe6-loose-e1-s2 | 240 | 0.671 | 0 | 0 | 76654 | 0.23 | 17.07 |
| B:nlhe6-loose-e1-s2_2 | 240 | 0.738 | 0 | 0 | 73067 | 0.23 | 40.53 |
| B:nlhe6-neutral-e0 | 240 | 0.654 | 0 | 0 | 73692 | 0.21 | 39.45 |
| B:nlhe6-neutral-e1-s0 | 240 | 0.662 | 0 | 0 | 75066 | 0.22 | 12.32 |
| B:nlhe6-neutral-e1-s1 | 240 | 0.600 | 0 | 0 | 71783 | 0.20 | 14.66 |
| B:nlhe6-neutral-e1-s1_2 | 240 | 0.546 | 0 | 0 | 73548 | 0.20 | 28.87 |
| B:nlhe6-neutral-e1-s2 | 240 | 0.625 | 0 | 0 | 77005 | 0.22 | 16.63 |
| B:nlhe6-tight-e0 | 480 | 0.494 | 0 | 0 | 166903 | 0.18 | 12.97 |
| B:nlhe6-tight-e1-s0 | 240 | 0.533 | 0 | 0 | 77919 | 0.19 | 13.02 |
| B:nlhe6-tight-e1-s1 | 240 | 0.379 | 0 | 0 | 87642 | 0.18 | 12.75 |
| B:nlhe6-tight-e1-s1_2 | 240 | 0.417 | 0 | 0 | 81471 | 0.18 | 14.74 |
| B:nlhe6-tight-e1-s2 | 480 | 0.477 | 0 | 0 | 167360 | 0.19 | 18.79 |
