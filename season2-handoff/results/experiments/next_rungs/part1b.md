## 1 Accounting (BB/100 = chips per hand; intervals over 12 seed clusters)
| probe | benchmark diff | paired delta, firing hands | rest (non-firing hands, after divergence) | firing hands' whole-hand net |
|---|---|---|---|---|
| squeeze | +21.4 [+9.3, +35.5] | +11.3 [+6.6, +17.8] | +10.2 [-0.7, +22.2] | +11.2 |
| stab | +11.9 [+6.7, +17.3] | +7.9 [+5.6, +10.0] | +4.1 [-0.7, +9.0] | +10.7 |
| value_big | +5.6 [-4.4, +15.4] | +20.4 [+8.0, +34.0] | -14.8 [-22.7, -6.4] | +53.9 |
| float | +4.1 [-2.0, +9.9] | +3.5 [-0.3, +7.4] | +0.6 [-6.0, +7.2] | +7.3 |
| cbet_big | +4.0 [-1.9, +10.4] | +2.4 [-0.7, +6.1] | +1.6 [-2.8, +6.5] | +8.5 |
| cbet_small | +2.3 [-5.1, +9.6] | +3.6 [-0.2, +7.3] | -1.2 [-6.5, +4.1] | +9.0 |

## 2 Squeeze replies by role
| role:bot | replies | fold % | raise % |
|---|---|---|---|
| opener:dutch | 110 | 93 | 0 |
| opener:gunslinger | 143 | 78 | 8 |
| opener:q1 | 189 | 92 | 3 |
| opener:v16_ship | 393 | 81 | 7 |
| opener:v16_sqC | 304 | 85 | 7 |
| other:dutch | 548 | 83 | 0 |
| other:gunslinger | 471 | 80 | 1 |
| other:q1 | 301 | 99 | 1 |
| other:v16_ship | 243 | 90 | 3 |
| other:v16_sqC | 282 | 87 | 7 |
opener's fold rate to the minimum re-raise of a lone open (rung one, ev2, diag_rr_develop_strong.json): gunslinger 59%, q1 95%, dutch 67%, v16_ship 89%, v16_sqC 88%
product of pooled role:bot fold rates versus realised all-fold share (in-sample): all 0.670 vs 0.663
  opponents 2: n 652, predicted 0.719, realised 0.724
  opponents 3: n 310, predicted 0.639, realised 0.626
  opponents 4: n 153, predicted 0.558, realised 0.529
  predicted in [0.47, 0.62]: n 298, predicted 0.556, realised 0.493
  predicted in [0.62, 0.68]: n 341, predicted 0.659, realised 0.648
  predicted in [0.68, 0.74]: n 358, predicted 0.695, realised 0.751
  predicted in [0.74, 0.84]: n 288, predicted 0.781, realised 0.753

## 3 Value tables by hero equity (base = check subset for the bet habits; squeeze all)
### stab (n=764, base = check)
| equity bin | n | all-fold % | V_fold (mean delta) | V_cont (mean delta, any other reply) | break-even q |
|---|---|---|---|---|---|
| <0.35 | 211 | 63 | +433 | -325 | 0.43 |
| 0.35-0.5 | 311 | 68 | +338 | -254 | 0.43 |
| 0.5-0.65 | 184 | 68 | +305 | -201 | 0.40 |
| >=0.65 | 58 | 62 | +403 | +262 | 0.00 |
| all | 764 | 66 | +359 | -220 | 0.38 |
opponents 1: n 573, all-fold 72%, V_fold +320, V_cont -76, mean delta +211, delta per 100 hands +4.19
opponents 2: n 143, all-fold 50%, V_fold +463, V_cont -319, mean delta +75, delta per 100 hands +0.37

### cbet_big (n=312, base = check)
| equity bin | n | all-fold % | V_fold (mean delta) | V_cont (mean delta, any other reply) | break-even q |
|---|---|---|---|---|---|
| <0.35 | 65 | 71 | +255 | -274 | 0.52 |
| 0.35-0.5 | 140 | 66 | +188 | -587 | 0.76 |
| 0.5-0.65 | 81 | 57 | +319 | -461 | 0.59 |
| >=0.65 | 26 | 38 | -214 | +158 | 0.00 |
| all | 312 | 62 | +214 | -397 | 0.65 |
opponents 1: n 191, all-fold 70%, V_fold +238, V_cont -492, mean delta +16, delta per 100 hands +0.11
opponents 2: n 99, all-fold 60%, V_fold +152, V_cont -294, mean delta -28, delta per 100 hands -0.10

### cbet_small (n=290, base = check)
| equity bin | n | all-fold % | V_fold (mean delta) | V_cont (mean delta, any other reply) | break-even q |
|---|---|---|---|---|---|
| <0.35 | 60 | 52 | +209 | -273 | 0.57 |
| 0.35-0.5 | 128 | 59 | +196 | -332 | 0.63 |
| 0.5-0.65 | 82 | 30 | +526 | -250 | 0.32 |
| >=0.65 | 20 | 30 | -82 | +1083 | 0.00 |
| all | 290 | 47 | +247 | -161 | 0.39 |
opponents 1: n 170, all-fold 55%, V_fold +238, V_cont -251, mean delta +16, delta per 100 hands +0.10
opponents 2: n 101, all-fold 41%, V_fold +270, V_cont -153, mean delta +18, delta per 100 hands +0.06

### squeeze (n=1144)
| equity bin | n | all-fold % | V_fold (mean delta) | V_cont (mean delta, any other reply) | break-even q |
|---|---|---|---|---|---|
| <0.35 | 73 | 62 | +217 | -325 | 0.60 |
| 0.35-0.5 | 513 | 67 | +679 | -706 | 0.51 |
| 0.5-0.65 | 485 | 66 | +580 | -11 | 0.02 |
| >=0.65 | 73 | 67 | +398 | +284 | 0.00 |
| all | 1144 | 66 | +592 | -321 | 0.35 |

## 4 Gate simulation (leave-one-seed-out; q learned from the hero's own attempts only, so it is slower than the live model, which sees every action)
squeeze, pooled V: fires 1110 of 1144 (97%); simulated delta per 100 hands +10.9 [+6.8, +16.7] versus fire-all +11.3 [+6.6, +17.8]
squeeze, V by opponents in hand: fires 1054 of 1144 (92%); simulated delta per 100 hands +10.6 [+6.6, +15.8] versus fire-all +11.3 [+6.6, +17.8]
stab (base = check), pooled V: fires 725 of 764 (95%); simulated +4.6 [+3.4, +6.0] versus fire-all +4.3 [+2.8, +6.1]
stab (base = check), V by opponents in hand: fires 701 of 764 (92%); simulated +4.8 [+3.5, +6.3] versus fire-all +4.3 [+2.8, +6.1]
stab (base = check, heads-up only), pooled V: fires 573 of 573; simulated +4.2 [+2.9, +5.5] versus fire-all +4.2 [+2.9, +5.5]
cbet_big (base = check), pooled V: fires 169 of 312 (54%); simulated -0.1 [-1.1, +0.9] versus fire-all -0.2 [-1.5, +1.2]
cbet_big (base = check), V by opponents in hand: fires 168 of 312 (54%); simulated -0.1 [-1.1, +0.8] versus fire-all -0.2 [-1.5, +1.2]
cbet_big (base = check, heads-up only), pooled V: fires 134 of 191; simulated -0.5 [-1.3, +0.1] versus fire-all +0.1 [-0.9, +1.1]
cbet_small (base = check), pooled V: fires 194 of 290 (67%); simulated +0.1 [-0.6, +0.8] versus fire-all +0.3 [-0.6, +1.2]
cbet_small (base = check), V by opponents in hand: fires 232 of 290 (80%); simulated -0.4 [-1.2, +0.4] versus fire-all +0.3 [-0.6, +1.2]
cbet_small (base = check, heads-up only), pooled V: fires 120 of 170; simulated -0.2 [-0.8, +0.4] versus fire-all +0.1 [-0.6, +0.7]