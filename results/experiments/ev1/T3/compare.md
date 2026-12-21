# Paired comparison

Engine: 2026.

A = `ev1_debug`, B = `base_flags_off`; BB = 100 chips; 400 hands per match; 720 matches (0 failed).

| scope | clusters | A BB/100 [95% CI] | B BB/100 [95% CI] | A-B BB/100 [95% CI] |
|---|---|---|---|---|
| all tables | 60 | 10.0 [1.7, 19.2] | 10.4 [2.1, 19.2] | -0.4 [-6.2, 5.4] |
| table 0: defender_call,defender_call,defender_call,defender_call,defender_call | 20 | 22.5 [10.0, 36.2] | 22.5 [6.2, 40.0] | 0.0 [-13.8, 13.8] |
| table 1 (worst): defender_raise,defender_raise,defender_raise,defender_raise,defender_raise | 20 | -7.5 [-16.2, 2.5] | -5.0 [-15.0, 7.5] | -2.5 [-8.8, 2.5] |
| table 2: defender_call,defender_call,defender_raise,defender_raise,aggressor | 20 | 15.0 [-1.2, 32.5] | 13.8 [0.0, 28.8] | 1.2 [-6.2, 11.2] |

Intervals: bootstrap over (table, seed) clusters; with few clusters they are rough.

| bot | matches | bust rate | errors | timeouts | decisions | mean ms | max ms |
|---|---|---|---|---|---|---|---|
| A:aggressor | 120 | 0.900 | 0 | 0 | 1879 | 0.01 | 1.64 |
| A:defender_call | 240 | 0.846 | 0 | 0 | 6667 | 0.01 | 1.96 |
| A:defender_call_2 | 240 | 0.892 | 0 | 0 | 3609 | 0.01 | 0.52 |
| A:defender_call_3 | 120 | 0.883 | 0 | 0 | 2555 | 0.01 | 4.17 |
| A:defender_call_4 | 120 | 0.825 | 0 | 0 | 2769 | 0.01 | 0.31 |
| A:defender_call_5 | 120 | 0.875 | 0 | 0 | 1461 | 0.01 | 0.60 |
| A:defender_raise | 240 | 0.821 | 0 | 0 | 5919 | 0.01 | 2.65 |
| A:defender_raise_2 | 240 | 0.833 | 0 | 0 | 4398 | 0.01 | 0.60 |
| A:defender_raise_3 | 120 | 0.800 | 0 | 0 | 2083 | 0.01 | 1.05 |
| A:defender_raise_4 | 120 | 0.783 | 0 | 0 | 2309 | 0.01 | 0.84 |
| A:defender_raise_5 | 120 | 0.850 | 0 | 0 | 2261 | 0.01 | 1.18 |
| A:ev1_debug | 360 | 0.767 | 0 | 0 | 42261 | 1.86 | 33.37 |
| B:aggressor | 120 | 0.892 | 0 | 0 | 1603 | 0.01 | 0.30 |
| B:base_flags_off | 360 | 0.764 | 0 | 0 | 39041 | 1.54 | 34.08 |
| B:defender_call | 240 | 0.863 | 0 | 0 | 6058 | 0.01 | 0.56 |
| B:defender_call_2 | 240 | 0.892 | 0 | 0 | 3034 | 0.01 | 0.53 |
| B:defender_call_3 | 120 | 0.850 | 0 | 0 | 2381 | 0.01 | 0.47 |
| B:defender_call_4 | 120 | 0.833 | 0 | 0 | 2829 | 0.01 | 0.26 |
| B:defender_call_5 | 120 | 0.875 | 0 | 0 | 1394 | 0.01 | 0.66 |
| B:defender_raise | 240 | 0.829 | 0 | 0 | 5807 | 0.01 | 1.75 |
| B:defender_raise_2 | 240 | 0.833 | 0 | 0 | 4081 | 0.01 | 0.27 |
| B:defender_raise_3 | 120 | 0.792 | 0 | 0 | 2434 | 0.01 | 5.39 |
| B:defender_raise_4 | 120 | 0.783 | 0 | 0 | 2361 | 0.01 | 0.40 |
| B:defender_raise_5 | 120 | 0.850 | 0 | 0 | 1573 | 0.01 | 0.39 |
