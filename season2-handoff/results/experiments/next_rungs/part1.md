## squeeze: 1144 attempts, 5.46 per 100 alive hero hands; diff vs base +21.4 [+9.3, +35.5] (12 seeds); paired delta over firing hands +11.3 per 100, over all hands +21.4; whole-hand net of firing hands +11.2 per 100
hands before first firing identical to base: 72 of 72 matches
| outcome | n | % | mean net | mean delta |
|---|---|---|---|---|
| fold | 758 | 66.3 | 633 | 592 |
| called | 285 | 24.9 | -163 | -117 |
| raised | 101 | 8.8 | -1098 | -899 |
| none | 0 | 0.0 | None | None |

by base action: {"call": {"n": 739, "net": 181.0, "delta": 184.0}, "fold": {"n": 327, "net": 431.0, "delta": 477.0}, "raise": {"n": 78, "net": 611.0, "delta": 418.0}}
by target (the player whose raise or earlier bet is being faced; for stab and cbet probes target_bot is None unless a raise exists, so the table may be empty or partial)
| target | n | fold% | called% | raised% | net fold | net called | net raised | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|---|---|
| gunslinger | 143 | 61.5 | 25.9 | 12.6 | 826 | 599 | -1500 | 493 | 2.45 |
| q1 | 191 | 66.0 | 25.1 | 8.9 | 788 | -279 | -1500 | 363 | 2.41 |
| dutch | 112 | 75.9 | 22.3 | 1.8 | 810 | 32 | -1500 | 438 | 1.7 |
| v16_ship | 393 | 61.8 | 27.5 | 10.7 | 523 | -245 | -861 | 185 | 2.52 |
| v16_sqC | 305 | 70.8 | 22.0 | 7.2 | 519 | -444 | -875 | 206 | 2.18 |

replies by bot (every reply recorded after a firing): dutch n=658 fold 85%; gunslinger n=614 fold 80%; q1 n=490 fold 96%; v16_ship n=636 fold 85%; v16_sqC n=586 fold 85%
fires per 100 alive hero hands by hand band: 
fires per 100 alive hands by band (0-99,100-199,200-299,300+): {0: 8.1, 1: 6.06, 2: 4.1, 3: 2.26}; alive hands {0: 6482, 1: 5395, 2: 4734, 3: 4343}
### squeeze / by opponents_in
| opps | n | fold% | called% | raised% | net/att | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|
| 2 | 652 | 72.4 | 20.4 | 7.2 | 357.0 | 396.0 | 8.97 |
| 3 | 310 | 62.6 | 30.0 | 7.4 | 284.0 | 262.0 | 2.82 |
| 4 | 153 | 52.9 | 31.4 | 15.7 | 174.0 | 105.0 | 0.56 |
| 5 | 29 | 37.9 | 37.9 | 24.1 | -874.0 | -1084.0 | -1.09 |

### squeeze / by street
| street | n | fold% | called% | raised% | net/att | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|
| preflop | 1144 | 66.3 | 24.9 | 8.8 | 282.0 | 284.0 | 11.26 |

### squeeze / by band
| band | n | fold% | called% | raised% | net/att | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|
| 0 | 525 | 60.0 | 29.0 | 11.0 | 258.0 | 268.0 | 4.89 |
| 1 | 327 | 70.3 | 23.5 | 6.1 | 328.0 | 238.0 | 2.7 |
| 2 | 194 | 72.2 | 17.5 | 10.3 | 288.0 | 388.0 | 2.62 |
| 3 | 98 | 74.5 | 22.4 | 3.1 | 247.0 | 308.0 | 1.05 |

### squeeze / by put_in/pot
| put_in/pot | n | fold% | called% | raised% | net/att | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|
| 0.6-0.8* | 8 | 75.0 | 12.5 | 12.5 | 758.0 | 552.0 | 0.15 |
| 0.8-1.3 | 193 | 58.5 | 32.1 | 9.3 | 285.0 | 271.0 | 1.82 |
| >=1.3 | 943 | 67.8 | 23.5 | 8.7 | 277.0 | 284.0 | 9.29 |

### squeeze / by position_full_table
| hero pos (n_players=6) | n | fold% | called% | raised% | net/att | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|
| BB | 221 | 62.9 | 27.6 | 9.5 | 464.0 | 493.0 | 3.78 |
| BTN | 70 | 42.9 | 35.7 | 21.4 | 51.0 | 84.0 | 0.21 |
| CO | 20 | 45.0 | 30.0 | 25.0 | -336.0 | -679.0 | -0.47 |
| SB | 101 | 52.5 | 34.7 | 12.9 | 76.0 | -0.0 | -0.0 |

### squeeze / by callers_in
| callers | n | fold% | called% | raised% | net/att | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|
| 0* | 1 | 100.0 | 0.0 | 0.0 | 704.0 | 654.0 | 0.02 |
| 1 | 989 | 67.2 | 23.8 | 9.0 | 277.0 | 284.0 | 9.74 |
| 2 | 142 | 59.2 | 33.1 | 7.7 | 350.0 | 334.0 | 1.65 |
| 3* | 12 | 66.7 | 25.0 | 8.3 | -142.0 | -361.0 | -0.15 |

### squeeze / by size_vs_open
| raise_to/open | n | fold% | called% | raised% | net/att | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|
| 4.0 | 1139 | 66.4 | 24.8 | 8.9 | 279.0 | 281.0 | 11.11 |
| all-in* | 5 | 40.0 | 60.0 | 0.0 | 1033.0 | 893.0 | 0.16 |

### squeeze / by base_action
| base | n | fold% | called% | raised% | net/att | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|
| call | 739 | 65.9 | 25.4 | 8.7 | 181.0 | 184.0 | 4.72 |
| fold | 327 | 65.4 | 25.4 | 9.2 | 431.0 | 477.0 | 5.41 |
| raise | 78 | 73.1 | 17.9 | 9.0 | 611.0 | 418.0 | 1.13 |

attempts per (match, opponent), zeros included (72 matches x 5 opponents): {"as_target": {"pairs": 360, "median": 1.0, "p10": 0.0, "mean": 3.18, "share_zero": 0.4}, "as_live_other_in_hand": {"pairs": 360, "median": 6.0, "p10": 1.0, "mean": 8.31, "share_zero": 0.08}, "own_replies_recorded": {"pairs": 360, "median": 6.0, "p10": 1.0, "mean": 8.29, "share_zero": 0.09}}
between-bot fold rate in own reply: {"fold_rate": {"gunslinger": 0.798, "q1": 0.963, "dutch": 0.847, "v16_ship": 0.846, "v16_sqC": 0.855}, "n": {"gunslinger": 614, "q1": 490, "dutch": 658, "v16_ship": 636, "v16_sqC": 586}, "chi2": 63.9, "dof": 4, "p": 4.38475771449146e-13}
within-bot spread across matches: {"gunslinger": {"matches_with_8+": 30, "pooled": 0.8, "sd_obs": 0.162, "sd_binomial": 0.106}, "q1": {"matches_with_8+": 28, "pooled": 0.96, "sd_obs": 0.049, "sd_binomial": 0.054}, "dutch": {"matches_with_8+": 28, "pooled": 0.85, "sd_obs": 0.159, "sd_binomial": 0.095}, "v16_ship": {"matches_with_8+": 36, "pooled": 0.85, "sd_obs": 0.092, "sd_binomial": 0.104}, "v16_sqC": {"matches_with_8+": 30, "pooled": 0.85, "sd_obs": 0.075, "sd_binomial": 0.097}}

## stab: 1093 attempts, 4.88 per 100 alive hero hands; diff vs base +11.9 [+6.7, +17.3] (12 seeds); paired delta over firing hands +7.8 per 100, over all hands +11.9; whole-hand net of firing hands +10.7 per 100
hands before first firing identical to base: 72 of 72 matches
| outcome | n | % | mean net | mean delta |
|---|---|---|---|---|
| fold | 726 | 66.4 | 398 | 305 |
| called | 338 | 30.9 | 23 | -37 |
| raised | 3 | 0.3 | 3022 | 3789 |
| none | 26 | 2.4 | 72 | 218 |

by base action: {"check": {"n": 764, "net": 167.0, "delta": 164.0}, "raise": {"n": 329, "net": 547.0, "delta": 307.0}}
by target (the player whose raise or earlier bet is being faced; for stab and cbet probes target_bot is None unless a raise exists, so the table may be empty or partial)
| target | n | fold% | called% | raised% | net fold | net called | net raised | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|---|---|
| gunslinger | 165 | 64.2 | 33.9 | 0.6 | 463 | 516 | -3715 | 356 | 2.04 |
| q1 | 45 | 57.8 | 33.3 | 0.0 | 571 | 1390 | None | 729 | 1.14 |
| dutch | 137 | 61.3 | 36.5 | 0.0 | 539 | 163 | None | 306 | 1.46 |
| v16_ship | 327 | 70.3 | 26.0 | 0.0 | 384 | -134 | None | 151 | 1.71 |
| v16_sqC | 418 | 67.0 | 31.6 | 0.5 | 326 | -294 | 6391 | 104 | 1.5 |

replies by bot (every reply recorded after a firing): dutch n=260 fold 64%; gunslinger n=290 fold 67%; q1 n=84 fold 58%; v16_ship n=333 fold 82%; v16_sqC n=440 fold 81%
fires per 100 alive hero hands by hand band: 
fires per 100 alive hands by band (0-99,100-199,200-299,300+): {0: 4.84, 1: 5.54, 2: 4.66, 3: 4.37}; alive hands {0: 6731, 1: 5779, 2: 5129, 3: 4761}
### stab / by opponents_in
| opps | n | fold% | called% | raised% | net/att | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|
| 1 | 821 | 72.7 | 24.0 | 0.1 | 300.0 | 233.0 | 6.65 |
| 2 | 205 | 51.2 | 47.8 | 1.0 | 353.0 | 194.0 | 1.38 |
| 3 | 62 | 37.1 | 62.9 | 0.0 | -104.0 | -66.0 | -0.14 |
| 4* | 4 | 25.0 | 75.0 | 0.0 | -1055.0 | -127.0 | -0.02 |
| 5* | 1 | 0.0 | 100.0 | 0.0 | -840.0 | -630.0 | -0.02 |

### stab / by street
| street | n | fold% | called% | raised% | net/att | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|
| flop | 1014 | 67.3 | 30.5 | 0.1 | 230.0 | 173.0 | 6.1 |
| turn | 79 | 55.7 | 36.7 | 2.5 | 942.0 | 638.0 | 1.75 |

### stab / by band
| band | n | fold% | called% | raised% | net/att | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|
| 0 | 326 | 65.6 | 32.2 | 0.3 | 227.0 | 220.0 | 2.49 |
| 1 | 320 | 65.3 | 32.8 | 0.3 | 315.0 | 115.0 | 1.28 |
| 2 | 239 | 61.9 | 34.3 | 0.0 | 253.0 | 256.0 | 2.12 |
| 3 | 208 | 74.5 | 22.1 | 0.5 | 347.0 | 272.0 | 1.96 |

### stab / by put_in/pot
| put_in/pot | n | fold% | called% | raised% | net/att | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|
| 0.4-0.6 | 1089 | 66.7 | 31.0 | 0.3 | 279.0 | 204.0 | 7.71 |
| 0.6-0.8* | 2 | 0.0 | 0.0 | 0.0 | 36.0 | 0.0 | 0.0 |
| <0.4* | 2 | 0.0 | 0.0 | 0.0 | 1561.0 | 2006.0 | 0.14 |

### stab / by position_full_table
| hero pos (n_players=6) | n | fold% | called% | raised% | net/att | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|
| BB | 21 | 66.7 | 23.8 | 0.0 | 232.0 | 222.0 | 0.16 |
| BTN | 128 | 54.7 | 44.5 | 0.8 | 378.0 | 340.0 | 1.51 |
| CO | 25 | 64.0 | 36.0 | 0.0 | 407.0 | -51.0 | -0.04 |
| HJ* | 11 | 63.6 | 36.4 | 0.0 | 351.0 | 125.0 | 0.05 |
| SB* | 1 | 0.0 | 0.0 | 0.0 | -193.0 | -193.0 | -0.01 |
| UTG* | 4 | 25.0 | 50.0 | 0.0 | -3122.0 | -52.0 | -0.01 |

### stab / by in_position_vs_all_live_full_table
| ip (n_players=6) | n | fold% | called% | raised% | net/att | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|
| IP vs all | 187 | 57.8 | 41.2 | 0.5 | 294.0 | 257.0 | 1.67 |
| OOP vs some* | 3 | 0.0 | 0.0 | 0.0 | -114.0 | -64.0 | -0.01 |

### stab / by base_action
| base | n | fold% | called% | raised% | net/att | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|
| check | 764 | 66.2 | 31.3 | 0.0 | 167.0 | 164.0 | 4.34 |
| raise | 329 | 66.9 | 30.1 | 0.9 | 547.0 | 307.0 | 3.51 |

attempts per (match, opponent), zeros included (72 matches x 5 opponents): {"as_target": {"pairs": 360, "median": 0.0, "p10": 0.0, "mean": 3.03, "share_zero": 0.52}, "as_live_other_in_hand": {"pairs": 360, "median": 1.0, "p10": 0.0, "mean": 3.99, "share_zero": 0.31}, "own_replies_recorded": {"pairs": 360, "median": 1.0, "p10": 0.0, "mean": 3.91, "share_zero": 0.33}}
between-bot fold rate in own reply: {"fold_rate": {"gunslinger": 0.666, "q1": 0.583, "dutch": 0.638, "v16_ship": 0.823, "v16_sqC": 0.811}, "n": {"gunslinger": 290, "q1": 84, "dutch": 260, "v16_ship": 333, "v16_sqC": 440}, "chi2": 56.3, "dof": 4, "p": 1.7390770783537503e-11}
within-bot spread across matches: {"gunslinger": {"matches_with_8+": 17, "pooled": 0.67, "sd_obs": 0.17, "sd_binomial": 0.149}, "dutch": {"matches_with_8+": 13, "pooled": 0.64, "sd_obs": 0.19, "sd_binomial": 0.144}, "v16_ship": {"matches_with_8+": 16, "pooled": 0.82, "sd_obs": 0.108, "sd_binomial": 0.107}, "v16_sqC": {"matches_with_8+": 15, "pooled": 0.81, "sd_obs": 0.114, "sd_binomial": 0.096}}

## value_big: 1198 attempts, 5.92 per 100 alive hero hands; diff vs base +5.6 [-4.4, +15.4] (12 seeds); paired delta over firing hands +20.4 per 100, over all hands +5.6; whole-hand net of firing hands +53.9 per 100
hands before first firing identical to base: 72 of 72 matches
| outcome | n | % | mean net | mean delta |
|---|---|---|---|---|
| fold | 719 | 60.0 | 556 | 110 |
| called | 371 | 31.0 | 2854 | 1184 |
| raised | 72 | 6.0 | 763 | 1070 |
| none | 36 | 3.0 | 1086 | -213 |

by base action: {"raise": {"n": 1198, "net": 1296.0, "delta": 490.0}}
by target (the player whose raise or earlier bet is being faced; for stab and cbet probes target_bot is None unless a raise exists, so the table may be empty or partial)
| target | n | fold% | called% | raised% | net fold | net called | net raised | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|---|---|
| gunslinger | 203 | 70.4 | 20.7 | 7.9 | 611 | 1679 | -5414 | 188 | 1.33 |
| q1 | 82 | 53.7 | 29.3 | 6.1 | 798 | 2487 | -7855 | -243 | -0.69 |
| dutch | 113 | 61.9 | 25.7 | 8.0 | 669 | 6563 | 8874 | 1603 | 6.29 |
| v16_ship | 246 | 58.1 | 33.7 | 6.1 | 540 | 2583 | 2586 | 279 | 2.39 |
| v16_sqC | 323 | 48.6 | 40.9 | 7.4 | 482 | 2898 | 2087 | 775 | 8.69 |

replies by bot (every reply recorded after a firing): dutch n=287 fold 76%; gunslinger n=382 fold 74%; q1 n=139 fold 67%; v16_ship n=278 fold 66%; v16_sqC n=354 fold 58%
fires per 100 alive hero hands by hand band: 
fires per 100 alive hands by band (0-99,100-199,200-299,300+): {0: 5.52, 1: 5.69, 2: 5.96, 3: 6.89}; alive hands {0: 6502, 1: 5375, 2: 4481, 3: 3863}
### value_big / by opponents_in
| opps | n | fold% | called% | raised% | net/att | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|
| 1 | 963 | 59.0 | 31.3 | 6.0 | 1241.0 | 518.0 | 17.32 |
| 2 | 191 | 62.3 | 30.9 | 6.8 | 1596.0 | 383.0 | 2.54 |
| 3 | 40 | 70.0 | 27.5 | 2.5 | 1227.0 | 383.0 | 0.53 |
| 4* | 4 | 100.0 | 0.0 | 0.0 | 878.0 | 0.0 | 0.0 |

### value_big / by street
| street | n | fold% | called% | raised% | net/att | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|
| flop | 431 | 73.3 | 21.3 | 4.9 | 1120.0 | 411.0 | 6.15 |
| river | 371 | 52.6 | 33.7 | 8.1 | 1257.0 | 475.0 | 6.12 |
| turn | 396 | 52.5 | 38.9 | 5.3 | 1524.0 | 591.0 | 8.13 |

### value_big / by band
| band | n | fold% | called% | raised% | net/att | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|
| 0 | 359 | 55.4 | 35.9 | 5.3 | 1494.0 | 120.0 | 1.5 |
| 1 | 306 | 60.8 | 29.4 | 5.9 | 1538.0 | 488.0 | 5.18 |
| 2 | 267 | 67.8 | 25.5 | 5.2 | 1313.0 | 817.0 | 7.57 |
| 3 | 266 | 57.5 | 31.6 | 7.9 | 733.0 | 665.0 | 6.14 |

### value_big / by put_in/pot
| put_in/pot | n | fold% | called% | raised% | net/att | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|
| 0.4-0.6* | 7 | 14.3 | 28.6 | 14.3 | 2877.0 | 1965.0 | 0.48 |
| 0.6-0.8* | 8 | 0.0 | 87.5 | 12.5 | 8126.0 | 3388.0 | 0.94 |
| 0.8-1.3 | 796 | 65.2 | 28.9 | 4.1 | 1036.0 | 453.0 | 12.52 |
| <0.4 | 16 | 0.0 | 62.5 | 12.5 | 3878.0 | -426.0 | -0.24 |
| >=1.3 | 371 | 53.6 | 32.9 | 9.4 | 1564.0 | 519.0 | 6.69 |

### value_big / by position_full_table
| hero pos (n_players=6) | n | fold% | called% | raised% | net/att | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|
| BB | 81 | 66.7 | 24.7 | 6.2 | 903.0 | 231.0 | 0.65 |
| BTN | 34 | 64.7 | 32.4 | 2.9 | 1691.0 | 696.0 | 0.82 |
| CO | 28 | 53.6 | 39.3 | 0.0 | 779.0 | -24.0 | -0.02 |
| HJ | 18 | 72.2 | 22.2 | 5.6 | 1562.0 | 381.0 | 0.24 |
| SB | 24 | 41.7 | 45.8 | 12.5 | 1412.0 | -218.0 | -0.18 |
| UTG | 33 | 45.5 | 42.4 | 0.0 | 2491.0 | 181.0 | 0.21 |

### value_big / by in_position_vs_all_live_full_table
| ip (n_players=6) | n | fold% | called% | raised% | net/att | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|
| IP vs all | 80 | 62.5 | 31.2 | 1.2 | 1651.0 | 375.0 | 1.04 |
| OOP vs some | 138 | 57.2 | 33.3 | 6.5 | 1193.0 | 140.0 | 0.67 |

### value_big / by base_action
| base | n | fold% | called% | raised% | net/att | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|
| raise | 1198 | 60.0 | 31.0 | 6.0 | 1296.0 | 490.0 | 20.39 |


## float: 678 attempts, 3.10 per 100 alive hero hands; diff vs base +4.1 [-2.0, +9.9] (12 seeds); paired delta over firing hands +3.5 per 100, over all hands +4.1; whole-hand net of firing hands +7.3 per 100
hands before first firing identical to base: 72 of 72 matches
| outcome | n | % | mean net | mean delta |
|---|---|---|---|---|
| fold | 181 | 26.7 | 679 | 671 |
| called | 61 | 9.0 | 253 | -239 |
| raised | 1 | 0.1 | -1407 | -1206 |
| none | 435 | 64.2 | 170 | -8 |

by base action: {"check": {"n": 180, "net": 358.0, "delta": 496.0}, "fold": {"n": 404, "net": -158.0, "delta": 22.0}, "raise": {"n": 94, "net": 2238.0, "delta": 41.0}}
by target (the player whose raise or earlier bet is being faced; for stab and cbet probes target_bot is None unless a raise exists, so the table may be empty or partial)
| target | n | fold% | called% | raised% | net fold | net called | net raised | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|---|---|
| gunslinger | 305 | 35.1 | 8.9 | 0.0 | 648 | 401 | None | 273 | 2.89 |
| q1 | 38 | 26.3 | 21.1 | 0.0 | 1044 | 364 | None | 477 | 0.63 |
| dutch | 136 | 27.9 | 11.8 | 0.7 | 768 | 397 | -1407 | 116 | 0.55 |
| v16_ship | 114 | 16.7 | 3.5 | 0.0 | 550 | -614 | None | 15 | 0.06 |
| v16_sqC | 85 | 8.2 | 7.1 | 0.0 | 487 | -373 | None | -196 | -0.58 |

replies by bot (every reply recorded after a firing): dutch n=55 fold 69%; gunslinger n=134 fold 80%; q1 n=18 fold 56%; v16_ship n=23 fold 83%; v16_sqC n=13 fold 54%
fires per 100 alive hero hands by hand band: 
fires per 100 alive hands by band (0-99,100-199,200-299,300+): {0: 2.18, 1: 2.41, 2: 3.9, 3: 4.67}; alive hands {0: 6874, 1: 5895, 2: 4928, 3: 4157}
### float / by opponents_in
| opps | n | fold% | called% | raised% | net/att | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|
| 1 | 678 | 26.7 | 9.0 | 0.1 | 311.0 | 151.0 | 3.54 |

### float / by street
| street | n | fold% | called% | raised% | net/att | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|
| flop | 435 | 0.0 | 0.0 | 0.0 | 170.0 | -8.0 | -0.12 |
| turn | 243 | 74.5 | 25.1 | 0.4 | 563.0 | 435.0 | 3.67 |

### float / by band
| band | n | fold% | called% | raised% | net/att | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|
| 0 | 150 | 26.0 | 7.3 | 0.0 | 358.0 | 20.0 | 0.11 |
| 1 | 142 | 24.6 | 12.0 | 0.0 | 557.0 | 207.0 | 1.02 |
| 2 | 192 | 26.6 | 9.4 | 0.5 | 376.0 | 167.0 | 1.11 |
| 3 | 194 | 28.9 | 7.7 | 0.0 | 30.0 | 194.0 | 1.3 |

### float / by put_in/pot
| put_in/pot | n | fold% | called% | raised% | net/att | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|
| 0.4-0.6 | 177 | 0.0 | 0.0 | 0.0 | -120.0 | -241.0 | -1.48 |
| 0.6-0.8 | 243 | 74.5 | 25.1 | 0.4 | 563.0 | 435.0 | 3.67 |
| <0.4 | 258 | 0.0 | 0.0 | 0.0 | 369.0 | 152.0 | 1.36 |

### float / by position_full_table
| hero pos (n_players=6) | n | fold% | called% | raised% | net/att | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|
| BB* | 5 | 40.0 | 0.0 | 0.0 | 174.0 | 389.0 | 0.07 |
| BTN | 25 | 36.0 | 4.0 | 0.0 | 254.0 | 504.0 | 0.44 |
| CO | 15 | 26.7 | 6.7 | 0.0 | 629.0 | -62.0 | -0.03 |
| HJ* | 9 | 11.1 | 11.1 | 0.0 | -675.0 | -592.0 | -0.18 |
| UTG* | 5 | 40.0 | 20.0 | 0.0 | 1.0 | 98.0 | 0.02 |

### float / by in_position_vs_all_live_full_table
| ip (n_players=6) | n | fold% | called% | raised% | net/att | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|
| IP vs all | 59 | 30.5 | 6.8 | 0.0 | 179.0 | 149.0 | 0.3 |

### float / by base_action
| base | n | fold% | called% | raised% | net/att | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|
| check | 180 | 76.7 | 22.8 | 0.6 | 358.0 | 496.0 | 3.1 |
| fold | 404 | 0.0 | 0.0 | 0.0 | -158.0 | 22.0 | 0.31 |
| raise | 94 | 45.7 | 21.3 | 0.0 | 2238.0 | 41.0 | 0.13 |


## cbet_big: 1081 attempts, 5.28 per 100 alive hero hands; diff vs base +4.0 [-1.9, +10.4] (12 seeds); paired delta over firing hands +2.4 per 100, over all hands +4.0; whole-hand net of firing hands +8.5 per 100
hands before first firing identical to base: 72 of 72 matches
| outcome | n | % | mean net | mean delta |
|---|---|---|---|---|
| fold | 699 | 64.7 | 320 | 130 |
| called | 364 | 33.7 | 61 | -31 |
| raised | 11 | 1.0 | -352 | -843 |
| none | 7 | 0.6 | 371 | -56 |

by base action: {"check": {"n": 312, "net": -9.0, "delta": -15.0}, "raise": {"n": 769, "net": 322.0, "delta": 97.0}}
by target (the player whose raise or earlier bet is being faced; for stab and cbet probes target_bot is None unless a raise exists, so the table may be empty or partial)
| target | n | fold% | called% | raised% | net fold | net called | net raised | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|---|---|
| gunslinger | 9 | 22.2 | 66.7 | 11.1 | 1701 | 915 | -10440 | -170 | -0.05 |
| q1 | 6 | 33.3 | 66.7 | 0.0 | 1894 | 2700 | None | 51 | 0.01 |
| dutch | 5 | 20.0 | 80.0 | 0.0 | 1776 | 5676 | None | 1912 | 0.33 |
| v16_ship | 9 | 44.4 | 33.3 | 0.0 | 1156 | -4517 | None | 91 | 0.03 |
| v16_sqC | 12 | 50.0 | 25.0 | 8.3 | 1124 | 7304 | -5251 | 1247 | 0.52 |

replies by bot (every reply recorded after a firing): dutch n=406 fold 68%; gunslinger n=437 fold 71%; q1 n=171 fold 63%; v16_ship n=169 fold 75%; v16_sqC n=165 fold 81%
fires per 100 alive hero hands by hand band: 
fires per 100 alive hands by band (0-99,100-199,200-299,300+): {0: 5.11, 1: 5.2, 2: 5.13, 3: 5.92}; alive hands {0: 6478, 1: 5553, 2: 4832, 3: 3596}
### cbet_big / by opponents_in
| opps | n | fold% | called% | raised% | net/att | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|
| 1 | 833 | 68.2 | 30.1 | 0.8 | 198.0 | 59.0 | 1.71 |
| 2 | 222 | 57.2 | 41.0 | 1.8 | 344.0 | 104.0 | 0.8 |
| 3 | 25 | 16.0 | 84.0 | 0.0 | 253.0 | 9.0 | 0.01 |
| 4* | 1 | 0.0 | 100.0 | 0.0 | -2977.0 | -2776.0 | -0.1 |

### cbet_big / by street
| street | n | fold% | called% | raised% | net/att | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|
| flop | 1081 | 64.7 | 33.7 | 1.0 | 227.0 | 65.0 | 2.43 |

### cbet_big / by band
| band | n | fold% | called% | raised% | net/att | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|
| 0 | 331 | 56.8 | 40.2 | 3.0 | 294.0 | 43.0 | 0.49 |
| 1 | 289 | 67.5 | 31.1 | 0.0 | 239.0 | 26.0 | 0.26 |
| 2 | 248 | 66.1 | 33.1 | 0.4 | 133.0 | 70.0 | 0.6 |
| 3 | 213 | 71.4 | 27.7 | 0.0 | 213.0 | 144.0 | 1.07 |

### cbet_big / by put_in/pot
| put_in/pot | n | fold% | called% | raised% | net/att | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|
| 0.4-0.6* | 4 | 0.0 | 100.0 | 0.0 | 354.0 | 199.0 | 0.03 |
| 0.6-0.8 | 1075 | 64.9 | 33.4 | 1.0 | 225.0 | 63.0 | 2.35 |
| <0.4* | 2 | 50.0 | 50.0 | 0.0 | 784.0 | 719.0 | 0.05 |

### cbet_big / by position_full_table
| hero pos (n_players=6) | n | fold% | called% | raised% | net/att | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|
| BB* | 3 | 33.3 | 33.3 | 33.3 | -491.0 | 718.0 | 0.07 |
| BTN | 24 | 50.0 | 50.0 | 0.0 | 356.0 | 126.0 | 0.11 |
| CO | 40 | 62.5 | 35.0 | 2.5 | 133.0 | 21.0 | 0.03 |
| HJ | 61 | 41.0 | 52.5 | 6.6 | -38.0 | 40.0 | 0.09 |
| SB* | 2 | 100.0 | 0.0 | 0.0 | 1496.0 | 2160.0 | 0.15 |
| UTG | 83 | 51.8 | 47.0 | 1.2 | 558.0 | -5.0 | -0.01 |

### cbet_big / by in_position_vs_all_live_full_table
| ip (n_players=6) | n | fold% | called% | raised% | net/att | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|
| IP vs all | 110 | 54.5 | 45.5 | 0.0 | 145.0 | 3.0 | 0.01 |
| OOP vs some | 103 | 46.6 | 46.6 | 6.8 | 421.0 | 118.0 | 0.42 |

### cbet_big / by base_action
| base | n | fold% | called% | raised% | net/att | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|
| check | 312 | 62.5 | 34.9 | 1.6 | -9.0 | -15.0 | -0.16 |
| raise | 769 | 65.5 | 33.2 | 0.8 | 322.0 | 97.0 | 2.59 |


## cbet_small: 1104 attempts, 5.27 per 100 alive hero hands; diff vs base +2.3 [-5.1, +9.6] (12 seeds); paired delta over firing hands +3.6 per 100, over all hands +2.4; whole-hand net of firing hands +9.0 per 100
hands before first firing identical to base: 72 of 72 matches
| outcome | n | % | mean net | mean delta |
|---|---|---|---|---|
| fold | 573 | 51.9 | 319 | 151 |
| called | 503 | 45.6 | 160 | 67 |
| raised | 14 | 1.3 | 287 | -423 |
| none | 14 | 1.3 | -524 | -766 |

by base action: {"check": {"n": 290, "net": 12.0, "delta": 32.0}, "raise": {"n": 814, "net": 315.0, "delta": 116.0}}
by target (the player whose raise or earlier bet is being faced; for stab and cbet probes target_bot is None unless a raise exists, so the table may be empty or partial)
| target | n | fold% | called% | raised% | net fold | net called | net raised | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|---|---|
| gunslinger | 8 | 0.0 | 100.0 | 0.0 | None | 590 | None | 165 | 0.05 |
| q1 | 7 | 14.3 | 71.4 | 0.0 | 2011 | 541 | None | -1492 | -0.36 |
| dutch | 6 | 16.7 | 83.3 | 0.0 | 1776 | 5212 | None | 3398 | 0.71 |
| v16_ship | 14 | 42.9 | 28.6 | 0.0 | 1182 | -4019 | None | -337 | -0.16 |
| v16_sqC | 18 | 33.3 | 38.9 | 5.6 | 1098 | 1404 | -5251 | 305 | 0.19 |

replies by bot (every reply recorded after a firing): dutch n=373 fold 54%; gunslinger n=443 fold 55%; q1 n=182 fold 48%; v16_ship n=168 fold 76%; v16_sqC n=193 fold 77%
fires per 100 alive hero hands by hand band: 
fires per 100 alive hands by band (0-99,100-199,200-299,300+): {0: 5.3, 1: 4.82, 2: 4.73, 3: 6.46}; alive hands {0: 6684, 1: 5454, 2: 4694, 3: 4100}
### cbet_small / by opponents_in
| opps | n | fold% | called% | raised% | net/att | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|
| 1 | 856 | 55.8 | 41.8 | 0.7 | 210.0 | 90.0 | 2.67 |
| 2 | 223 | 39.9 | 56.5 | 3.6 | 330.0 | 109.0 | 0.84 |
| 3 | 24 | 25.0 | 75.0 | 0.0 | 316.0 | 108.0 | 0.09 |
| 4* | 1 | 0.0 | 100.0 | 0.0 | -536.0 | -335.0 | -0.01 |

### cbet_small / by street
| street | n | fold% | called% | raised% | net/att | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|
| flop | 1104 | 51.9 | 45.6 | 1.3 | 235.0 | 94.0 | 3.59 |

### cbet_small / by band
| band | n | fold% | called% | raised% | net/att | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|
| 0 | 354 | 45.2 | 51.1 | 3.1 | 277.0 | 65.0 | 0.8 |
| 1 | 263 | 52.5 | 45.2 | 0.8 | 119.0 | -109.0 | -1.0 |
| 2 | 222 | 52.7 | 45.0 | 0.0 | 235.0 | 248.0 | 1.91 |
| 3 | 265 | 59.6 | 38.9 | 0.4 | 296.0 | 204.0 | 1.87 |

### cbet_small / by put_in/pot
| put_in/pot | n | fold% | called% | raised% | net/att | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|
| <0.4 | 1104 | 51.9 | 45.6 | 1.3 | 235.0 | 94.0 | 3.59 |

### cbet_small / by position_full_table
| hero pos (n_players=6) | n | fold% | called% | raised% | net/att | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|
| BB* | 3 | 0.0 | 66.7 | 33.3 | -112.0 | 1096.0 | 0.11 |
| BTN | 27 | 40.7 | 59.3 | 0.0 | 97.0 | -54.0 | -0.05 |
| CO | 43 | 48.8 | 48.8 | 2.3 | 186.0 | 47.0 | 0.07 |
| HJ | 57 | 33.3 | 61.4 | 5.3 | 121.0 | 185.0 | 0.37 |
| SB* | 2 | 50.0 | 50.0 | 0.0 | -526.0 | 338.0 | 0.02 |
| UTG | 82 | 36.6 | 61.0 | 2.4 | 489.0 | -62.0 | -0.18 |

### cbet_small / by in_position_vs_all_live_full_table
| ip (n_players=6) | n | fold% | called% | raised% | net/att | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|
| IP vs all | 113 | 44.2 | 55.8 | 0.0 | 112.0 | -28.0 | -0.11 |
| OOP vs some | 101 | 31.7 | 61.4 | 6.9 | 431.0 | 130.0 | 0.45 |

### cbet_small / by base_action
| base | n | fold% | called% | raised% | net/att | delta/att | delta per100 |
|---|---|---|---|---|---|---|---|
| check | 290 | 47.2 | 50.7 | 1.4 | 12.0 | 32.0 | 0.32 |
| raise | 814 | 53.6 | 43.7 | 1.2 | 315.0 | 116.0 | 3.27 |
