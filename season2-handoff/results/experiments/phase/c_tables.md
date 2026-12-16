
### C1 first-in (hero first action, all earlier folds), eff <=30 BB, pooled bust+rec2 ghost+house
| players dealt | eff bin | position | n | fold | call(limp) | raise | all-in | open total (raise+all-in) | solver open total (S=15,20 for <=20; S=25,30 for 20-30) |
|---|---|---|---|---|---|---|---|---|---|
| 4-6 | <=20 | UTG | 129 | 0.63 | 0.00 | 0.37 | 0.00 | 0.37 | 0.12, 0.13 |
| 4-6 | <=20 | HJ | 167 | 0.44 | 0.00 | 0.50 | 0.05 | 0.56 | 0.15, 0.15 |
| 4-6 | <=20 | CO | 163 | 0.56 | 0.00 | 0.42 | 0.02 | 0.44 | 0.19, 0.18 |
| 4-6 | <=20 | BTN | 243 | 0.20 | 0.00 | 0.77 | 0.03 | 0.80 | 0.27, 0.25 |
| 4-6 | <=20 | SB | 765 | 0.14 | 0.02 | 0.84 | 0.00 | 0.84 | 0.52, 0.57 |
| 4-6 | 20-30 | UTG | 94 | 0.57 | 0.00 | 0.43 | 0.00 | 0.43 | 0.15, 0.16 |
| 4-6 | 20-30 | HJ | 158 | 0.26 | 0.00 | 0.74 | 0.00 | 0.74 | 0.16, 0.17 |
| 4-6 | 20-30 | CO | 146 | 0.63 | 0.00 | 0.37 | 0.00 | 0.37 | 0.20, 0.21 |
| 4-6 | 20-30 | BTN | 257 | 0.19 | 0.00 | 0.81 | 0.00 | 0.81 | 0.26, 0.27 |
| 4-6 | 20-30 | SB | 630 | 0.02 | 0.00 | 0.98 | 0.00 | 0.98 | 0.60, 0.61 |
| 2-3 | <=20 | BTN | 109 | 0.18 | 0.00 | 0.82 | 0.00 | 0.82 | 0.27, 0.25 |
| 2-3 | <=20 | SB | 2397 | 0.08 | 0.01 | 0.91 | 0.00 | 0.91 | 0.52, 0.57 |
| 2-3 | 20-30 | BTN | 126 | 0.22 | 0.00 | 0.78 | 0.00 | 0.78 | 0.26, 0.27 |
| 2-3 | 20-30 | SB | 1302 | 0.03 | 0.00 | 0.97 | 0.00 | 0.97 | 0.60, 0.61 |

### C2 facing one open (earlier actions: folds + one raise/all-in), eff <=30 BB, by hero seat group; opener all-in opens excluded
| players dealt | eff bin | hero | n | fold | call | re-raise below all-in | all-in | solver fold / call / all-in (mean of S=15,20 or 25,30) |
|---|---|---|---|---|---|---|---|---|
| 4-6 | <=20 | non-blind | 133 | 0.41 | 0.11 | 0.46 | 0.02 | 0.91 / 0.02 / 0.07 |
| 4-6 | <=20 | SB | 155 | 0.21 | 0.11 | 0.67 | 0.01 | 0.72 / 0.19 / 0.09 |
| 4-6 | <=20 | BB | 1154 | 0.04 | 0.17 | 0.79 | 0.01 | 0.00 / 0.93 / 0.07 |
| 4-6 | 20-30 | non-blind | 138 | 0.06 | 0.28 | 0.67 | 0.00 | 0.90 / 0.04 / 0.05 |
| 4-6 | 20-30 | SB | 197 | 0.07 | 0.10 | 0.84 | 0.00 | 0.67 / 0.27 / 0.07 |
| 4-6 | 20-30 | BB | 1002 | 0.04 | 0.14 | 0.82 | 0.00 | 0.00 / 0.93 / 0.07 |
| 2-3 | <=20 | SB | 31 | 0.03 | 0.10 | 0.87 | 0.00 | 0.72 / 0.19 / 0.09 |
| 2-3 | <=20 | BB | 1236 | 0.02 | 0.09 | 0.89 | 0.00 | 0.00 / 0.93 / 0.07 |
| 2-3 | 20-30 | SB | 52 | 0.12 | 0.02 | 0.87 | 0.00 | 0.67 / 0.27 / 0.07 |
| 2-3 | 20-30 | BB | 846 | 0.02 | 0.04 | 0.94 | 0.00 | 0.00 / 0.93 / 0.07 |

opener all-in opens (hero eff<=30): 535 of 5479 vs-open decisions

### C3 facing one open, eff <=30 BB: mean net per decision by response (BB, whole hand) and gain over folding (net + chips already posted), 95% CI over matches (only if >=30 matches)
| scope | response | n | share | mean net BB [CI] | mean gain vs fold BB [CI] | hero busted in the hand |
|---|---|---|---|---|---|---|
| all hero seats | fold | 237 | 0.05 | -0.62 [-0.73, -0.54] | +0.00 [+0.00, +0.00] | 0.000 |
| all hero seats | call | 572 | 0.12 | -0.52 [-0.99, -0.05] | +0.35 [-0.11, +0.80] | 0.009 |
| all hero seats | raise | 4125 | 0.83 | +1.96 [+1.79, +2.12] | +2.88 [+2.72, +3.03] | 0.004 |
| all hero seats | allin | 10 | 0.00 | +4.64 (<30 matches) | +5.29 | 0.100 |
| non-blind | fold | 63 | 0.23 | +0.00 (<30 matches) | +0.00 | 0.000 |
| non-blind | call | 52 | 0.19 | -0.64 (<30 matches) | -0.64 | 0.019 |
| non-blind | raise | 153 | 0.56 | +2.06 [+0.18, +3.73] | +2.06 [+0.10, +3.67] | 0.026 |
| non-blind | allin | 3 | 0.01 | +4.67 (<30 matches) | +4.67 | 0.000 |
| SB | fold | 53 | 0.12 | -0.50 (<30 matches) | +0.00 | 0.000 |
| SB | call | 40 | 0.09 | -1.64 (<30 matches) | -1.14 | 0.025 |
| SB | raise | 341 | 0.78 | +1.87 [+0.99, +2.58] | +2.37 [+1.56, +3.10] | 0.023 |
| SB | allin | 1 | 0.00 | +3.00 (<30 matches) | +3.50 | 0.000 |
| BB | fold | 121 | 0.03 | -1.00 [-1.00, -1.00] | +0.00 [+0.00, +0.00] | 0.000 |
| BB | call | 480 | 0.11 | -0.41 [-0.87, +0.08] | +0.59 [+0.08, +1.10] | 0.006 |
| BB | raise | 3631 | 0.86 | +1.96 [+1.80, +2.14] | +2.96 [+2.78, +3.11] | 0.001 |
| BB | allin | 6 | 0.00 | +4.90 (<30 matches) | +5.90 | 0.167 |

### C4 contribution per 100 of ALL hero hands (all depths); decisions with eff<=30
| set | hero hands | first-in decisions | vs-open decisions | re-raise (below all-in) vs open | re-raise per 100 hero hands | re-raise total net BB per 100 | re-raise gain vs folding BB per 100 | all vs-open total net per 100 | all first-in total net per 100 |
|---|---|---|---|---|---|---|---|---|---|
| bust_ghost | 48224 | 1073 | 686 | 481 | 1.00 | +1.94 | +2.85 | +1.67 | +1.51 |
| bust_house | 55971 | 1058 | 1141 | 903 | 1.61 | +3.15 | +4.63 | +3.06 | +0.93 |
| rec2_ghost | 96255 | 2146 | 1262 | 850 | 0.88 | +1.81 | +2.62 | +1.64 | +1.48 |
| rec2_house | 112419 | 2426 | 2390 | 1891 | 1.68 | +3.24 | +4.79 | +3.00 | +1.10 |
| pooled | 312869 | 6703 | 5479 | 4125 | 1.32 | +2.58 | +3.80 | +2.39 | +1.25 |