### Part 4: 24 seeds with all six rotations in both arms (of 24)

| arm | level BB/100 [95% over seeds] | bust rate |
|---|---|---|
| ev3g | +4.2 [-3.6, +12.9] | 0.688 |
| base (ev2g) | -2.0 [-9.4, +5.8] | 0.715 |
| ev3g - base (paired) | +6.2 [+1.0, +11.2] | |

Matches 288, failed (not ok or opponent load error) 0, matches with any bot_errors entry at any seat 0 (hero entries 0), hero worst host decision 0.052 s.

Errors by bot: none

Counters per 100 hero hands (ev3g; base fires 12.63 / 11.97 / 0.00 for re-raise / steal / re-raise back):

| rung | fires /100 | rows | opponents' answer |
|---|---|---|---|
| re-raise (`ev.fired`) | 11.61 | 3375 | opener folds 61% |
| steal (`evs.fired`) | 11.61 | 3376 | responders fold 54%, all fold 39% |
| re-raise back (`ev4.fired`) | 1.07 | 312 | re-raised opponent folds 38% |

Opponents' re-raises of our opens (`ev4.trig`, ev3g): 8.71 per 100 hero hands (2532 rows); ev3g's final action was fold in 82% of them; the base logic alone would have folded in 94%.

| bot | its own mean BB/100 vs ev3g (matches) | vs base | ev3g mean with the bot (matches) | without | base mean with | without |
|---|---|---|---|---|---|---|
| t01_theory | +0.7 (144) | +4.5 (144) | +4.2 (144) | - | -2.0 (144) | - |
| t03_rebuild | +2.6 (144) | +0.9 (144) | +4.2 (144) | - | -2.0 (144) | - |
| t06_equity | -2.7 (144) | +1.9 (144) | +4.2 (144) | - | -2.0 (144) | - |
| t08_tables | -4.9 (144) | -5.2 (144) | +4.2 (144) | - | -2.0 (144) | - |
| t09_pressure | +0.2 (144) | -0.2 (144) | +4.2 (144) | - | -2.0 (144) | - |
