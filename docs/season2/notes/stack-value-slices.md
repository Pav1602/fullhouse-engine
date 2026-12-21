**Verdict: slice 1 (first 50 hands) FAILS the fixed reading; slice 2 (hero covers) FAILS it; knockouts are worth about nothing except in two cells that do not replicate across builds.**

Offline, stored records only, no matches run. Build `ev8b` (records in `results/runs/ev8_*_ev8b`, `realcode2/ev8b_dbg_*`), cross-check `ev3g`. Matches (both builds): rival develop field 720, ghost unit 480, house+reference 720, real entries tough table 144, soft field 144. Re-run: `cd season2-handoff; nice -n 19 .venv/bin/python results/experiments/stackvalue/{a_reproduce,model,d_decisions,report}.py` (`model.py --build ev8b --boots 200`; `run_all.sh` runs the three variants; `report.py ev8b` prints the tables). All figures in `results/experiments/stackvalue/*.json`.

## A. Earlier figures
Method (forecast `f1_value.py`, `a_reproduce.json`): V = mean final stack of the hero over matches in which it held a stack in a band during a hand band (first entry per match); break-even for an all-in for stack s against a cover = V(s)/V(2s) (chips-only 0.5); bootstrap over matches. Reproduced exactly (ev3g, hands 0-49, s = 90-110 BB over 160-250 BB): rival forecast fields fp2+fp4 (288 matches) **0.617 [0.517, 0.756]**; real tough table (144) **0.740 [0.663, 0.817]**. The reviewer's two numbers are right as arithmetic. They are weak as evidence: the 100 BB cell counts every match (hand 0 included, 400 hands left) while the 200 BB cell holds the 78 matches that got there, with fewer hands left.

## B. Value model
V = E[final stack] minus stack, from (hands remaining, stack, players left, hero is leader); gradient boosting, monotone in stack, every third hand. Held out (5 folds grouped by deck seed), RMSE of final stack in BB, chips-only / constant earning rate by hand block / binned averages / model; R2 of V:

| field | chips | const | binned | model | R2(V) |
|---|---|---|---|---|---|
| rival | 182 | 169 | 172 | 169 | 0.01 |
| ghost | 217 | 122 | 128 | 122 | 0.33 |
| house+ref | 242 | 102 | 103 | 97 | 0.55 |
| tough | 258 | 169 | 175 | 168 | 0.21 |
| soft | 240 | 139 | 142 | 135 | 0.30 |

State explains little beyond the hand number; on the rival field (hero busts 51%) nothing. Calibration by decile is good on ghost and house, off by 60 BB in the top decile on tough. Every number below inherits that.

## C. Break-even equity (ev8b; BB; 95% CI bootstrap over matches, model refitted each time, 200 resamples)
Bands by hand number: early 1-50, middle 51-150, late 151-400.

**C1 knockout value** (change in V, one player fewer, stack fixed):
| field | early | middle | late |
|---|---|---|---|
| rival | +25.5 [5.8, 42.5] | +11.3 [-0.6, 23.3] | -3.3 [-15.9, 7.3] |
| ghost | +1.7 [-21.8, 22.9] | -4.3 [-19.6, 8.4] | -4.8 [-10.8, 2.0] |
| house+ref | -3.9 [-25.4, 13.9] | -1.9 [-12.5, 11.1] | -0.7 [-6.2, 4.4] |
| tough | +2.3 [-36.8, 50.0] | +23.0 [-0.3, 48.0] | +29.9 [11.2, 43.7] |
| soft | -9.9 [-48.9, 20.7] | -4.3 [-34.6, 15.4] | -0.1 [-17.9, 13.4] |
Only rival-early and tough-late exclude zero. On `ev3g` records the rival cell is +0.7 and the house early cell +32.9 (ev8b -3.9): the sign moves with the build, so no knockout value is established.

**C2 call all-in, hero covers (opponent 0.5 of hero stack; chips 0.5)** and **C3 all-in for the whole stack (opponent covers; chips 0.5)**:
| field | C2 early | C2 middle | C2 late | C3 early | C3 middle | C3 late |
|---|---|---|---|---|---|---|
| rival | .48 [.43,.57] | .53 [.48,.57] | .57 [.53,.60] | .55 [.50,.60] | .62 [.58,.66] | .62 [.59,.65] |
| ghost | .56 [.45,.68] | .62 [.56,.67] | .61 [.58,.64] | .75 [.70,.81] | .77 [.75,.79] | .74 [.72,.75] |
| tough | .64 [.43,.75] | .55 [.38,.68] | .58 [.47,.69] | .78 [.69,.84] | .83 [.78,.88] | .80 [.74,.85] |
House+ref C3: .83, .85, .82; soft: .79, .83, .79. C2 at 0.25 of the stack: rival .41/.46/.54, ghost .42/.59/.57, tough .63/.44/.47 (CIs wide; sign changes by band). Full-stack subset (75-130 BB) in `bc_ev8b.json`.

## Reading, applied
Slice 1 (all-in for a full stack, hands 1-50), ev8b: rival 0.546 [0.483, 0.624] (+4.6 points, interval holds 0.5), ghost 0.738 [0.683, 0.806], tough 0.751 [0.638, 0.841]. Fails on the rival field, and on `ev3g` rival is 0.49 [0.41, 0.57]. Frequency (action logs, hero `ev3g_debug`; rival 96, ghost 288, house 360 matches): covered all-ins in hands 1-50 per match 0.54, 0.23, 0.24; at-risk decisions of half a stack or more, any cover status, 1.17, 0.73, 0.72. Ghost fails the all-in count.
Slice 2 (hero covers, C2 at 0.5): needs 5 points in one direction on all three with intervals clear. Early: rival below 0.5. Late: rival +7, ghost +11, tough +8 but tough interval holds 0.5. Fails in every band. Direction is a higher break-even, opposite to the reviewer's guess: chips won are worth less than chips lost for a bot that already earns most of the table.
Frequency, covers at half a stack or more per match by band (early/middle/late): rival 0.41/0.32/0.23, ghost 0.30/0.34/0.47, house 0.30/0.42/0.38. Covered: rival 0.76/1.29/0.54, ghost 0.43/0.48/0.32, house 0.42/0.46/0.16. Real tough has no action logs; stack-path proxy (hands lost or won of half a stack or more, `d_decisions.json`): covers 0.17/0.10/0.12, covered 0.50/0.43/0.31.

## Not established
Observational: low-stack states include the weak spots that led there. Dead money and the blind are ignored. Hypothetical opponents are mapped to the nearest real stack, and only states with 3+ players are priced (all early states; 64-76% of late). Action logs are `ev3g_debug` records, not `ev8b`; the reference bots have none. Seed-clustered intervals (`bc_ev8b_seedcluster.json`) differ little. No validate or sealed table was touched.
