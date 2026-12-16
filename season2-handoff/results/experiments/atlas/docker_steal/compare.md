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
| A:atlas_steal | 18 | 0.500 | 0 | 0 | 0 | - | - |
| A:nlhe6-aggressive-e0 | 18 | 0.500 | 0 | 0 | 0 | - | - |
| A:nlhe6-aggressive-e1-s2 | 18 | 0.556 | 0 | 0 | 0 | - | - |
| A:nlhe6-loose-e0 | 18 | 0.222 | 0 | 0 | 0 | - | - |
| A:nlhe6-tight-e0 | 18 | 0.167 | 0 | 0 | 0 | - | - |
| A:nlhe6-tight-e1-s2 | 18 | 0.722 | 0 | 0 | 0 | - | - |
| B:atlas_base | 18 | 0.444 | 0 | 0 | 0 | - | - |
| B:nlhe6-aggressive-e0 | 18 | 0.500 | 0 | 0 | 0 | - | - |
| B:nlhe6-aggressive-e1-s2 | 18 | 0.667 | 0 | 0 | 0 | - | - |
| B:nlhe6-loose-e0 | 18 | 0.444 | 0 | 0 | 0 | - | - |
| B:nlhe6-tight-e0 | 18 | 0.222 | 0 | 0 | 0 | - | - |
| B:nlhe6-tight-e1-s2 | 18 | 0.500 | 0 | 0 | 0 | - | - |
