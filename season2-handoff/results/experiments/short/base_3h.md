# Base, heads-up short starts (short_base_3h, 450 matches)

BB/100 per hero hand played [95% bootstrap over (scenario, seed) clusters]; nominal = per 200 hands

| group | clusters | per hand played | per nominal hand |
|---|---|---|---|
| house pooled | 120 | 27.1 [19.0, 35.5] | 25.4 [17.9, 33.1] |
| reference_bots | 30 | 31.1 [15.1, 49.6] | 30.7 [14.9, 48.8] |
| family neutral | 30 | 34.3 [18.7, 50.2] | 32.8 [18.0, 47.8] |
| family tight | 30 | 18.5 [6.4, 31.0] | 17.9 [6.2, 29.5] |
| family loose | 30 | 38.0 [17.6, 59.5] | 33.6 [15.9, 51.0] |
| family aggressive | 30 | 18.4 [2.9, 34.8] | 17.5 [2.8, 32.5] |
| stacks 100/180/320 | 40 | 24.5 [12.7, 36.5] | 23.8 [12.4, 35.3] |
| stacks 200/200/200 | 40 | 23.3 [8.9, 37.5] | 21.6 [8.3, 34.4] |
| stacks 300/150/150 | 40 | 33.7 [16.9, 50.8] | 31.0 [15.8, 45.7] |

| family x stacks (BB, hero/opp) | per hand played |
|---|---|
| neutral 100/180/320 | 40.5 [15.9, 62.2] |
| neutral 200/200/200 | 36.5 [15.8, 55.5] |
| neutral 300/150/150 | 26.0 [-7.5, 62.1] |
| tight 100/180/320 | 13.6 [-4.9, 32.7] |
| tight 200/200/200 | 15.1 [-7.3, 36.3] |
| tight 300/150/150 | 26.6 [3.8, 48.9] |
| loose 100/180/320 | 39.3 [18.8, 62.3] |
| loose 200/200/200 | 30.4 [-12.9, 67.2] |
| loose 300/150/150 | 44.9 [6.9, 98.1] |
| aggressive 100/180/320 | 6.0 [-15.7, 27.7] |
| aggressive 200/200/200 | 11.7 [-13.5, 39.7] |
| aggressive 300/150/150 | 39.4 [7.4, 73.0] |

ends: {"ended_early": 47, "hero_busted": 85, "hero_won_all": 26, "full_200": 403}

## Behaviour (heads-up hands)

| who | hands | btn_raise% | btn_limp% | btn_fold% | bb_vs_raise_n | bb_fold% | bb_call% | bb_reraise% | pfr_flop_n | pfr_flop_bet% | face_flop_n | face_flop_fold% | face_flop_call% | face_flop_raise% |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base | 59217 | 70.7 | 0.0 | 29.3 | 3299 | 5.2 | 85.1 | 9.7 | 3069 | 77.7 | 5498 | 90.5 | 7.9 | 1.7 |
| opp:aggressive | 22776 | 42.3 | 0.0 | 57.7 | 2225 | 65.8 | 26.7 | 7.6 | 3691 | 40.7 | 1324 | 52.6 | 43.1 | 4.2 |
| opp:loose | 20678 | 51.4 | 0.0 | 48.6 | 2746 | 60.2 | 32.1 | 7.6 | 3751 | 28.8 | 1697 | 46.1 | 49.6 | 4.3 |
| opp:neutral | 22294 | 37.1 | 0.0 | 62.9 | 2074 | 68.0 | 27.2 | 4.7 | 3580 | 31.7 | 1302 | 55.1 | 41.2 | 3.7 |
| opp:reference | 22880 | 11.6 | 56.2 | 32.2 | 1925 | 99.1 | 0.1 | 0.8 | 250 | 67.2 | 2156 | 90.2 | 8.1 | 1.7 |
| opp:tight | 22939 | 27.9 | 0.0 | 72.1 | 1094 | 77.8 | 19.1 | 3.1 | 2966 | 29.5 | 752 | 59.0 | 37.5 | 3.5 |
