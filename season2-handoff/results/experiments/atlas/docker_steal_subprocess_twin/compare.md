# Paired comparison

Engine: 2026.

A = `atlas_steal`, B = `atlas_base`; BB = 100 chips; 200 hands per match; 36 matches (0 failed).

| scope | clusters | A BB/100 [95% CI] | B BB/100 [95% CI] | A-B BB/100 [95% CI] |
|---|---|---|---|---|
| all tables | 3 | 6.4 [-18.6, 25.6] | 22.0 [-26.7, 66.9] | -15.6 [-41.3, 8.1] |
| table 0 (worst): nlhe6-tight-e0,nlhe6-tight-e1-s2,nlhe6-aggressive-e1-s2,nlhe6-aggressive-e0,nlhe6-loose-e0 | 3 | 6.4 [-18.6, 25.6] | 22.0 [-26.7, 66.9] | -15.6 [-41.3, 8.1] |

Intervals: bootstrap over (table, seed) clusters; with few clusters they are rough.

| bot | matches | bust rate | errors | timeouts | decisions | mean ms | max ms |
|---|---|---|---|---|---|---|---|
| A:atlas_steal | 18 | 0.500 | 0 | 0 | 5418 | 2.22 | 11.58 |
| A:nlhe6-aggressive-e0 | 18 | 0.500 | 0 | 0 | 3094 | 0.16 | 0.83 |
| A:nlhe6-aggressive-e1-s2 | 18 | 0.556 | 0 | 0 | 3917 | 0.17 | 5.99 |
| A:nlhe6-loose-e0 | 18 | 0.222 | 0 | 0 | 4601 | 0.16 | 1.06 |
| A:nlhe6-tight-e0 | 18 | 0.167 | 0 | 0 | 4109 | 0.15 | 0.75 |
| A:nlhe6-tight-e1-s2 | 18 | 0.722 | 0 | 0 | 2644 | 0.15 | 0.71 |
| B:atlas_base | 18 | 0.444 | 0 | 0 | 4694 | 2.19 | 11.82 |
| B:nlhe6-aggressive-e0 | 18 | 0.500 | 0 | 0 | 3279 | 0.16 | 0.91 |
| B:nlhe6-aggressive-e1-s2 | 18 | 0.667 | 0 | 0 | 3343 | 0.16 | 0.68 |
| B:nlhe6-loose-e0 | 18 | 0.444 | 0 | 0 | 3951 | 0.16 | 0.64 |
| B:nlhe6-tight-e0 | 18 | 0.222 | 0 | 0 | 3877 | 0.15 | 0.85 |
| B:nlhe6-tight-e1-s2 | 18 | 0.500 | 0 | 0 | 3397 | 0.15 | 1.50 |
