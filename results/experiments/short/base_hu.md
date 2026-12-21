# Base, heads-up short starts (short_base_hu, 300 matches)

BB/100 per hero hand played [95% bootstrap over (scenario, seed) clusters]; nominal = per 200 hands

| group | clusters | per hand played | per nominal hand |
|---|---|---|---|
| house pooled | 120 | 38.9 [30.6, 47.8] | 33.4 [26.2, 40.7] |
| reference_bots | 30 | 64.7 [44.3, 94.0] | 51.3 [37.5, 65.3] |
| family neutral | 30 | 35.2 [20.1, 50.2] | 31.3 [17.8, 44.5] |
| family tight | 30 | 54.3 [43.5, 65.9] | 47.8 [38.3, 57.8] |
| family loose | 30 | 43.0 [26.8, 61.6] | 36.2 [22.7, 51.1] |
| family aggressive | 30 | 22.2 [1.7, 42.3] | 18.4 [1.3, 34.7] |
| stacks 150/450 | 40 | 36.6 [23.7, 50.2] | 32.4 [20.3, 44.8] |
| stacks 300/300 | 40 | 36.7 [19.4, 53.2] | 32.2 [16.9, 47.1] |
| stacks 450/150 | 40 | 43.8 [30.4, 57.3] | 35.7 [25.5, 45.2] |

| family x stacks (BB, hero/opp) | per hand played |
|---|---|
| neutral 150/450 | 37.4 [19.2, 56.3] |
| neutral 300/300 | 49.4 [17.5, 79.5] |
| neutral 450/150 | 19.9 [-5.4, 42.0] |
| tight 150/450 | 45.4 [35.5, 56.8] |
| tight 300/300 | 60.9 [34.4, 89.8] |
| tight 450/150 | 57.8 [40.6, 74.3] |
| loose 150/450 | 49.3 [21.6, 85.7] |
| loose 300/300 | 38.4 [11.4, 70.8] |
| loose 450/150 | 41.6 [14.5, 74.0] |
| aggressive 150/450 | 13.4 [-24.4, 54.6] |
| aggressive 300/300 | -0.7 [-39.7, 29.6] |
| aggressive 450/150 | 59.9 [35.1, 92.2] |

ends: {"ended_early": 82, "hero_busted": 22, "hero_won_all": 61, "full_200": 218}

## Behaviour (heads-up hands)

| who | hands | btn_raise% | btn_limp% | btn_fold% | bb_vs_raise_n | bb_fold% | bb_call% | bb_reraise% | pfr_flop_n | pfr_flop_bet% | face_flop_n | face_flop_fold% | face_flop_call% | face_flop_raise% |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base | 50729 | 71.2 | 0.0 | 28.8 | 8459 | 7.2 | 83.7 | 9.2 | 2669 | 74.4 | 3187 | 89.0 | 9.3 | 1.7 |
| opp:aggressive | 9905 | 43.4 | 0.0 | 56.6 | 3519 | 64.7 | 27.3 | 8.1 | 1226 | 40.5 | 1092 | 52.9 | 42.7 | 4.4 |
| opp:loose | 10095 | 50.8 | 0.0 | 49.2 | 3580 | 59.3 | 33.0 | 7.7 | 1422 | 30.0 | 1358 | 48.2 | 47.3 | 4.6 |
| opp:neutral | 10674 | 38.5 | 0.0 | 61.5 | 3810 | 68.8 | 26.2 | 4.9 | 1200 | 33.5 | 1095 | 55.5 | 40.7 | 3.7 |
| opp:reference | 9502 | 5.5 | 52.4 | 42.1 | 3375 | 92.9 | 1.9 | 5.2 | 85 | 70.6 | 997 | 84.0 | 7.6 | 8.4 |
| opp:tight | 10553 | 27.0 | 0.0 | 73.0 | 3770 | 78.8 | 17.6 | 3.6 | 844 | 28.7 | 732 | 53.7 | 41.3 | 5.1 |
