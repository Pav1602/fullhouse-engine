### Part 2: 24 seeds with all six rotations in both arms (of 24)

| arm | level BB/100 [95% over seeds] | bust rate |
|---|---|---|
| ev3g | +14.4 [+5.3, +23.1] | 0.625 |
| base (ev2g) | +15.1 [+7.8, +22.2] | 0.611 |
| ev3g - base (paired) | -0.6 [-6.8, +6.0] | |

Matches 288, failed (not ok or opponent load error) 0, matches with any bot_errors entry at any seat 0 (hero entries 0), hero worst host decision 0.034 s.

Errors by bot: none

Counters per 100 hero hands (ev3g; base fires 10.79 / 16.25 / 0.00 for re-raise / steal / re-raise back):

| rung | fires /100 | rows | opponents' answer |
|---|---|---|---|
| re-raise (`ev.fired`) | 10.62 | 3229 | opener folds 57% |
| steal (`evs.fired`) | 16.61 | 5053 | responders fold 71%, all fold 57% |
| re-raise back (`ev4.fired`) | 0.80 | 244 | re-raised opponent folds 34% |

Opponents' re-raises of our opens (`ev4.trig`, ev3g): 6.86 per 100 hero hands (2086 rows); ev3g's final action was fold in 83% of them; the base logic alone would have folded in 94%.

| bot | its own mean BB/100 vs ev3g (matches) | vs base | ev3g mean with the bot (matches) | without | base mean with | without |
|---|---|---|---|---|---|---|
| t01_theory | +5.9 (84) | +1.7 (84) | +15.5 (84) | +12.9 (60) | +16.4 (84) | +13.3 (60) |
| t03_rebuild | +11.9 (96) | +11.2 (96) | +10.2 (96) | +22.8 (48) | +12.2 (96) | +20.9 (48) |
| t05_antiaggro | -10.7 (78) | -10.3 (78) | +8.3 (78) | +21.7 (66) | +15.3 (78) | +14.8 (66) |
| t06_equity | +6.5 (90) | +3.3 (90) | +13.9 (90) | +15.3 (54) | +15.4 (90) | +14.6 (54) |
| t08_tables | -7.1 (96) | -4.5 (96) | +18.5 (96) | +6.3 (48) | +17.1 (96) | +11.1 (48) |
| t09_pressure | -10.2 (96) | -3.1 (96) | +17.4 (96) | +8.5 (48) | +16.6 (96) | +12.0 (48) |
| t11_weekend_a | -8.3 (84) | -11.0 (84) | +12.1 (84) | +17.7 (60) | +11.6 (84) | +19.9 (60) |
| t12_weekend_b | -11.5 (96) | -13.0 (96) | +18.2 (96) | +6.9 (48) | +15.9 (96) | +13.4 (48) |
