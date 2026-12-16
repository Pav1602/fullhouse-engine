# Scorecard `sc_smoke`

Hero `skantbot8`, mode subprocess, 100 hands per match (nominal), 24 matches, 0 failed. BB = 100 chips; intervals are 95% bootstrap over seeds.

| scenario | split | seeds | BB/100 | chips/match | top stack | sole survivor | hero bust | players left | hero bust hand | opp bust rate |
|---|---|---|---|---|---|---|---|---|---|---|
| develop_one_tight | develop | 2 | 32.0 [-12.3, 76.4] | 3203 [-1231, 7637] | 41.7% [16.7, 66.7] | 0.0% [0.0, 0.0] | 8.3% [0.0, 16.7] | 5.33 [5.17, 5.50] | 15 | 0.117 |
| reference_bots | reference | 2 | 43.9 [8.8, 78.9] | 4385 [879, 7891] | 41.7% [16.7, 66.7] | 0.0% [0.0, 0.0] | 8.3% [0.0, 16.7] | 4.83 [4.67, 5.00] | 54 | 0.217 |

**Headline**: average over scenarios 37.9 [-1.8, 77.6] BB/100; worst scenario `develop_one_tight` 32.0 [-12.3, 76.4] BB/100.
Overall (mean of scenario values): top stack 41.7%, sole survivor 0.0%, hero bust 8.3%, players left 5.08.

Errors in all bots: 0; timeouts: 0.
