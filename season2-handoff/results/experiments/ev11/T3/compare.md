# Paired comparison

Engine: 2026.

A = `ev11_debug`, B = `base_flags_off`; BB = 100 chips; 400 hands per match; 720 matches (0 failed).

| scope | clusters | A BB/100 [95% CI] | B BB/100 [95% CI] | A-B BB/100 [95% CI] |
|---|---|---|---|---|
| all tables | 60 | 7.9 [-0.4, 16.2] | 10.4 [2.1, 19.2] | -2.5 [-6.7, 1.7] |
| table 0: defender_call,defender_call,defender_call,defender_call,defender_call | 20 | 23.8 [7.5, 41.2] | 22.5 [6.2, 40.0] | 1.2 [-5.0, 8.8] |
| table 1 (worst): defender_raise,defender_raise,defender_raise,defender_raise,defender_raise | 20 | -10.0 [-18.8, 0.0] | -5.0 [-15.0, 7.5] | -5.0 [-12.5, 1.2] |
| table 2: defender_call,defender_call,defender_raise,defender_raise,aggressor | 20 | 10.0 [-3.8, 22.5] | 13.8 [0.0, 28.8] | -3.8 [-11.2, 3.8] |

Intervals: bootstrap over (table, seed) clusters; with few clusters they are rough.

| bot | matches | bust rate | errors | timeouts | decisions | mean ms | max ms |
|---|---|---|---|---|---|---|---|
| A:aggressor | 120 | 0.883 | 0 | 0 | 1789 | 0.01 | 0.17 |
| A:defender_call | 240 | 0.854 | 0 | 0 | 5855 | 0.01 | 0.98 |
| A:defender_call_2 | 240 | 0.904 | 0 | 0 | 3171 | 0.02 | 6.43 |
| A:defender_call_3 | 120 | 0.858 | 0 | 0 | 2610 | 0.01 | 0.82 |
| A:defender_call_4 | 120 | 0.842 | 0 | 0 | 2392 | 0.01 | 0.28 |
| A:defender_call_5 | 120 | 0.867 | 0 | 0 | 1174 | 0.01 | 0.59 |
| A:defender_raise | 240 | 0.800 | 0 | 0 | 5608 | 0.01 | 1.90 |
| A:defender_raise_2 | 240 | 0.838 | 0 | 0 | 4200 | 0.01 | 0.44 |
| A:defender_raise_3 | 120 | 0.792 | 0 | 0 | 2039 | 0.01 | 0.65 |
| A:defender_raise_4 | 120 | 0.783 | 0 | 0 | 2483 | 0.01 | 1.42 |
| A:defender_raise_5 | 120 | 0.842 | 0 | 0 | 1708 | 0.01 | 0.72 |
| A:ev11_debug | 360 | 0.781 | 0 | 0 | 37935 | 2.19 | 60.26 |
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
