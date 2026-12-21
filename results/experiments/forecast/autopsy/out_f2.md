# F2 outputs (f2_opens.py)

### fp2: 30418 hero hands, 10378 opens (steal rung 5053, other 5325), 34.12 opens per 100 hero hands; re-raised opens 2086 (6.86 per 100)
re-raised opens that match a first-in open row: 2086 of 2086 (the rest are not first-in opens, e.g. isolation raises)

Re-raised opens by type and re-raiser (per 100 hero hands; response fold cost = sum of hero net over hands where hero folded)

| type | re-raiser | count /100 | hero folds | fold cost BB/100 | mean net when folded | all responses net BB/100 |
|---|---|---|---|---|---|---|
| steal | t01_theory | 0.47 | 114 of 142 | -0.94 | -2.5 | -0.60 |
| steal | t03_rebuild | 0.21 | 61 of 64 | -0.50 | -2.5 | -0.36 |
| steal | t05_antiaggro | 0.15 | 43 of 46 | -0.35 | -2.5 | -0.23 |
| steal | t06_equity | 0.62 | 152 of 188 | -1.25 | -2.5 | -0.60 |
| steal | t08_tables | 0.40 | 109 of 123 | -0.90 | -2.5 | -0.20 |
| steal | t09_pressure | 0.53 | 130 of 160 | -1.07 | -2.5 | -1.16 |
| steal | t11_weekend_a | 0.14 | 44 of 44 | -0.36 | -2.5 | -0.36 |
| steal | t12_weekend_b | 0.10 | 30 of 31 | -0.25 | -2.5 | -0.02 |
| steal | ALL | 2.62 | 683 of 798 | -5.61 | -2.5 | -3.53 |
| other | t01_theory | 0.58 | 128 of 177 | -0.85 | -2.0 | -1.03 |
| other | t03_rebuild | 0.53 | 145 of 162 | -0.96 | -2.0 | +0.68 |
| other | t05_antiaggro | 0.20 | 50 of 60 | -0.33 | -2.0 | -0.25 |
| other | t06_equity | 1.64 | 399 of 500 | -2.64 | -2.0 | -0.79 |
| other | t08_tables | 0.61 | 164 of 185 | -1.08 | -2.0 | -0.21 |
| other | t09_pressure | 0.49 | 107 of 148 | -0.71 | -2.0 | +0.25 |
| other | t11_weekend_a | 0.12 | 32 of 35 | -0.21 | -2.0 | -0.25 |
| other | t12_weekend_b | 0.07 | 19 of 21 | -0.13 | -2.0 | +0.36 |
| other | ALL | 4.23 | 1044 of 1288 | -6.90 | -2.0 | -1.25 |

Opponent answers to our opens when still to act (counts; hero whole-hand net per answer in BB)

| type | opponent | fold | call | raise | mean net: fold / call / raise |
|---|---|---|---|---|---|
| steal | t01_theory | 988 (65%) | 373 (24%) | 166 (11%) | +1.4 / -0.3 / -1.5 |
| steal | t03_rebuild | 266 (47%) | 222 (39%) | 79 (14%) | +0.5 / +1.5 / -1.9 |
| steal | t05_antiaggro | 366 (69%) | 117 (22%) | 49 (9%) | +0.3 / +0.6 / -1.6 |
| steal | t06_equity | 1 (0%) | 1 (0%) | 248 (99%) | -2.5 / -7.0 / -1.4 |
| steal | t08_tables | 474 (55%) | 249 (29%) | 144 (17%) | +1.2 / +0.4 / -0.8 |
| steal | t09_pressure | 858 (67%) | 246 (19%) | 177 (14%) | +0.9 / -1.2 / -2.2 |
| steal | t11_weekend_a | 1141 (88%) | 105 (8%) | 46 (4%) | +0.7 / -0.6 / -2.5 |
| steal | t12_weekend_b | 1562 (96%) | 40 (2%) | 33 (2%) | +1.1 / +4.3 / -0.4 |
| other | t01_theory | 1094 (69%) | 299 (19%) | 194 (12%) | +0.8 / +0.7 / -2.0 |
| other | t03_rebuild | 361 (28%) | 735 (57%) | 192 (15%) | -0.4 / +0.3 / +1.7 |
| other | t05_antiaggro | 364 (64%) | 136 (24%) | 73 (13%) | +1.6 / +1.6 / -0.6 |
| other | t06_equity | 10 (2%) | 12 (2%) | 592 (96%) | -1.1 / +0.8 / -0.3 |
| other | t08_tables | 695 (53%) | 411 (31%) | 204 (16%) | +0.7 / +1.5 / -0.6 |
| other | t09_pressure | 1033 (73%) | 213 (15%) | 167 (12%) | +0.8 / +1.0 / -0.2 |
| other | t11_weekend_a | 1223 (90%) | 101 (7%) | 41 (3%) | +1.1 / +1.9 / -2.3 |
| other | t12_weekend_b | 1352 (95%) | 43 (3%) | 25 (2%) | +1.2 / +6.4 / +4.1 |

What-if. Pooled per-answer rates {'fold': 0.672, 'call': 0.188, 'raise': 0.139}; outcome means G (all fold) +1.20, C (called) +0.44, Rz (raised) -0.77 BB (n 5009 / 2939 / 2430).

| | opens dropped /100 hero hands | share of opens | realised net of those hands BB/100 | change BB/100 hero hands | change BB/100 scheduled hands |
|---|---|---|---|---|---|
| all | 3.28 | 10% | -1.95 | +1.71 | +0.90 |
| steal | 1.03 | | -0.98 | +0.89 | |
| other | 2.25 | | -0.98 | +0.82 | |
mean predicted value of all opens +0.59 BB; of dropped -0.43 BB

### fp4: 29079 hero hands, 8664 opens (steal rung 3376, other 5288), 29.79 opens per 100 hero hands; re-raised opens 2532 (8.71 per 100)
re-raised opens that match a first-in open row: 2532 of 2532 (the rest are not first-in opens, e.g. isolation raises)

Re-raised opens by type and re-raiser (per 100 hero hands; response fold cost = sum of hero net over hands where hero folded)

| type | re-raiser | count /100 | hero folds | fold cost BB/100 | mean net when folded | all responses net BB/100 |
|---|---|---|---|---|---|---|
| steal | t01_theory | 0.33 | 79 of 97 | -0.68 | -2.5 | -0.36 |
| steal | t03_rebuild | 0.53 | 142 of 154 | -1.22 | -2.5 | -0.97 |
| steal | t06_equity | 0.73 | 187 of 212 | -1.61 | -2.5 | -1.66 |
| steal | t08_tables | 0.36 | 95 of 106 | -0.82 | -2.5 | -0.29 |
| steal | t09_pressure | 0.75 | 161 of 219 | -1.38 | -2.5 | -0.04 |
| steal | ALL | 2.71 | 664 of 788 | -5.71 | -2.5 | -3.32 |
| other | t01_theory | 0.75 | 163 of 217 | -1.13 | -2.0 | -0.23 |
| other | t03_rebuild | 0.94 | 245 of 273 | -1.69 | -2.0 | -0.75 |
| other | t06_equity | 2.68 | 644 of 780 | -4.45 | -2.0 | +1.77 |
| other | t08_tables | 0.76 | 180 of 220 | -1.24 | -2.0 | -0.28 |
| other | t09_pressure | 0.87 | 180 of 254 | -1.24 | -2.0 | -1.27 |
| other | ALL | 6.00 | 1412 of 1744 | -9.76 | -2.0 | -0.76 |

Opponent answers to our opens when still to act (counts; hero whole-hand net per answer in BB)

| type | opponent | fold | call | raise | mean net: fold / call / raise |
|---|---|---|---|---|---|
| steal | t01_theory | 684 (64%) | 271 (25%) | 120 (11%) | +0.1 / -0.4 / -1.4 |
| steal | t03_rebuild | 371 (38%) | 437 (44%) | 178 (18%) | -0.6 / +0.8 / -1.9 |
| steal | t06_equity | 6 (2%) | 0 (0%) | 263 (98%) | +3.0 / - / -2.3 |
| steal | t08_tables | 455 (58%) | 219 (28%) | 117 (15%) | +0.4 / +0.6 / -0.9 |
| steal | t09_pressure | 993 (64%) | 334 (21%) | 233 (15%) | +0.6 / -0.2 / -0.2 |
| other | t01_theory | 1362 (62%) | 557 (25%) | 269 (12%) | +1.2 / -0.1 / -0.0 |
| other | t03_rebuild | 783 (38%) | 974 (47%) | 309 (15%) | +1.4 / +1.4 / -0.7 |
| other | t06_equity | 15 (1%) | 141 (13%) | 902 (85%) | +0.1 / +1.0 / +0.7 |
| other | t08_tables | 780 (54%) | 432 (30%) | 239 (16%) | +1.0 / +1.5 / +0.0 |
| other | t09_pressure | 1444 (73%) | 260 (13%) | 273 (14%) | +1.2 / -0.2 / -1.5 |

What-if. Pooled per-answer rates {'fold': 0.513, 'call': 0.27, 'raise': 0.216}; outcome means G (all fold) +1.15, C (called) +0.74, Rz (raised) -0.43 BB (n 2562 / 3199 / 2903).

| | opens dropped /100 hero hands | share of opens | realised net of those hands BB/100 | change BB/100 hero hands | change BB/100 scheduled hands |
|---|---|---|---|---|---|
| all | 4.47 | 15% | +0.22 | -0.99 | -0.50 |
| steal | 0.91 | | -2.08 | +2.01 | |
| other | 3.56 | | +2.30 | -3.00 | |
mean predicted value of all opens +0.52 BB; of dropped -0.23 BB

### pooled fp2+fp4: 59497 hero hands, 19042 opens (steal rung 8429, other 10613), 32.00 opens per 100 hero hands; re-raised opens 4618 (7.76 per 100)
re-raised opens that match a first-in open row: 4618 of 4618 (the rest are not first-in opens, e.g. isolation raises)

Re-raised opens by type and re-raiser (per 100 hero hands; response fold cost = sum of hero net over hands where hero folded)

| type | re-raiser | count /100 | hero folds | fold cost BB/100 | mean net when folded | all responses net BB/100 |
|---|---|---|---|---|---|---|
| steal | t01_theory | 0.40 | 193 of 239 | -0.81 | -2.5 | -0.48 |
| steal | t03_rebuild | 0.37 | 203 of 218 | -0.85 | -2.5 | -0.66 |
| steal | t05_antiaggro | 0.08 | 43 of 46 | -0.18 | -2.5 | -0.12 |
| steal | t06_equity | 0.67 | 339 of 400 | -1.42 | -2.5 | -1.12 |
| steal | t08_tables | 0.38 | 204 of 229 | -0.86 | -2.5 | -0.24 |
| steal | t09_pressure | 0.64 | 291 of 379 | -1.22 | -2.5 | -0.61 |
| steal | t11_weekend_a | 0.07 | 44 of 44 | -0.18 | -2.5 | -0.18 |
| steal | t12_weekend_b | 0.05 | 30 of 31 | -0.13 | -2.5 | -0.01 |
| steal | ALL | 2.67 | 1347 of 1586 | -5.66 | -2.5 | -3.43 |
| other | t01_theory | 0.66 | 291 of 394 | -0.98 | -2.0 | -0.64 |
| other | t03_rebuild | 0.73 | 390 of 435 | -1.32 | -2.0 | -0.02 |
| other | t05_antiaggro | 0.10 | 50 of 60 | -0.17 | -2.0 | -0.13 |
| other | t06_equity | 2.15 | 1043 of 1280 | -3.52 | -2.0 | +0.46 |
| other | t08_tables | 0.68 | 344 of 405 | -1.16 | -2.0 | -0.25 |
| other | t09_pressure | 0.68 | 287 of 402 | -0.97 | -2.0 | -0.50 |
| other | t11_weekend_a | 0.06 | 32 of 35 | -0.11 | -2.0 | -0.13 |
| other | t12_weekend_b | 0.04 | 19 of 21 | -0.06 | -2.0 | +0.19 |
| other | ALL | 5.10 | 2456 of 3032 | -8.30 | -2.0 | -1.01 |

Opponent answers to our opens when still to act (counts; hero whole-hand net per answer in BB)

| type | opponent | fold | call | raise | mean net: fold / call / raise |
|---|---|---|---|---|---|
| steal | t01_theory | 1672 (64%) | 644 (25%) | 286 (11%) | +0.8 / -0.3 / -1.5 |
| steal | t03_rebuild | 637 (41%) | 659 (42%) | 257 (17%) | -0.1 / +1.0 / -1.9 |
| steal | t05_antiaggro | 366 (69%) | 117 (22%) | 49 (9%) | +0.3 / +0.6 / -1.6 |
| steal | t06_equity | 7 (1%) | 1 (0%) | 511 (98%) | +2.2 / -7.0 / -1.9 |
| steal | t08_tables | 929 (56%) | 468 (28%) | 261 (16%) | +0.8 / +0.5 / -0.9 |
| steal | t09_pressure | 1851 (65%) | 580 (20%) | 410 (14%) | +0.7 / -0.6 / -1.1 |
| steal | t11_weekend_a | 1141 (88%) | 105 (8%) | 46 (4%) | +0.7 / -0.6 / -2.5 |
| steal | t12_weekend_b | 1562 (96%) | 40 (2%) | 33 (2%) | +1.1 / +4.3 / -0.4 |
| other | t01_theory | 2456 (65%) | 856 (23%) | 463 (12%) | +1.0 / +0.2 / -0.8 |
| other | t03_rebuild | 1144 (34%) | 1709 (51%) | 501 (15%) | +0.8 / +0.9 / +0.2 |
| other | t05_antiaggro | 364 (64%) | 136 (24%) | 73 (13%) | +1.6 / +1.6 / -0.6 |
| other | t06_equity | 25 (1%) | 153 (9%) | 1494 (89%) | -0.4 / +1.0 / +0.3 |
| other | t08_tables | 1475 (53%) | 843 (31%) | 443 (16%) | +0.9 / +1.5 / -0.3 |
| other | t09_pressure | 2477 (73%) | 473 (14%) | 440 (13%) | +1.0 / +0.3 / -1.0 |
| other | t11_weekend_a | 1223 (90%) | 101 (7%) | 41 (3%) | +1.1 / +1.9 / -2.3 |
| other | t12_weekend_b | 1352 (95%) | 43 (3%) | 25 (2%) | +1.2 / +6.4 / +4.1 |

What-if. Pooled per-answer rates {'fold': 0.603, 'call': 0.224, 'raise': 0.172}; outcome means G (all fold) +1.18, C (called) +0.60, Rz (raised) -0.59 BB (n 7571 / 6138 / 5333).

| | opens dropped /100 hero hands | share of opens | realised net of those hands BB/100 | change BB/100 hero hands | change BB/100 scheduled hands |
|---|---|---|---|---|---|
| all | 3.88 | 12% | -1.06 | +0.54 | +0.28 |
| steal | 0.97 | | -1.61 | +1.53 | |
| other | 2.91 | | +0.55 | -0.99 | |
mean predicted value of all opens +0.56 BB; of dropped -0.33 BB
