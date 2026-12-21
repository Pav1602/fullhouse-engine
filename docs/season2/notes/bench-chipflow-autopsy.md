# Bench chip-flow autopsy of the base strategy (skantbot8 / `s9/legacy_base.py`)

Develop scenarios plus `reference_bots`, seeds 1-25, six seats, 400 hands, subprocess mode; validate and sealed untouched. "BB/100" = BB per 100 *nominal* hands (scorecard convention, hands after a bust count 0), so cells sum to the total. Intervals are 95% bootstrap over seeds. "house" = the five develop scenarios (750 matches), "ref" = reference bots (150 matches).

## 1. Reproduction
900 of 900 re-runs reproduce the baseline final chip counts exactly, and the per-hand net chips of every bot (`results/autopsy/repro_check.json`). 0 matches had to be re-run because of the `pkill` warning: all 900 planned specs have a complete output, no failures. Parser checks pass on 345,550 hands and 45,711 showdowns. Sample result 10.0 BB/100 (baseline for the same 900 matches: 9.98; house 8.5, ref 17.4). Hero busts in 468 of 900 (52%), median bust hand 102, mean 127.

## 2. Where chips come from and go
- **All-in pots hold 28.7% of gross winnings and 26.3% of gross losses** (house 27.4 / 26.6; ref 38.9 / 22.7). They net +4.7 of the 10.0 BB/100. All-in showdowns are not luck: equity-expected +8.5, actual +8.3, luck -0.2 [-1.1, 0.7] (n=2,599). They are bimodal: 722 with equity under 20% cost 44,301 BB, 1,209 with 80%+ earned 71,565 BB.
- Profit is made by being the **last aggressor: +48.3 BB/100 on 14.7 hands/100**. "Caller who later folds" is -33.2 on 9.4 hands/100, forced blind folds -6.6 on 30.7. By pot: pots of 50-150 BB without an all-in +7.0 [5.4, 8.7], over 150 BB all-in +4.6 [2.4, 7.0], pots under 10 BB -2.1. River showdowns +8.9.
- **Rate per 100 hands played** by table size (ALL; house; ref): 6 players 9.1 [-1.2, 19.8]; 6.3; 28.5. 4 players 14.8 [5.9, 23.8]; 14.0; 21.0. 2 players 27.9 [15.5, 39.9]; 27.7; 37.1. (5: 11.5, 3: 23.8.) The rate rises as the table shrinks; ref splits are noisy.

## 3. Fatal hands (1,049: loses half the hand-start stack or all; 468 bust the hero)
Fatal hands cost **-14.3 BB/100 [-15.5, -12.9]** (house -16.2, ref -4.6); all other hands earn +24.3. Median hero stack 48 BB, 42% under 30 BB; 47% all-in at the last chips.

| class | n | BB/100 (house / ref) |
|---|---|---|
| A ahead, unlucky (eq >= 55%) | 131 | -1.5 (-1.4 / -1.9) |
| B coin flip | 16 | -0.0 |
| C behind, correctly priced caller | 29 | -0.2 |
| **D called too light** | 276 | **-6.1 [-7.0, -5.1]** (-7.2 / -0.5) |
| E bluff into a hand that never folds | 20 | -0.1 |
| **F value bet/raise, behind the hands that call** | 305 | **-5.6 [-6.4, -4.8]** (-6.5 / -0.9) |
| G committed then folded | 232 | -0.7 |
| H forced blind, no equity | 40 | -0.0 |

Mechanism (replayed through unmodified `legacy_base.py`, 3,364 of 3,364 recorded decisions reproduced). Class D: 180 of 276 are the river MDF call at **L1780** (`eq >= 1 - 1.178*MDF`, L1763-1778); 68 are the postflop call at L2023. Class F: river value raises **L1798** (99, eq >= .614) and **L1792** (82, eq >= .750), postflop value bet L1903 (55). The bot's estimate at those decisions was 0.58 (D) and 0.72 (F); the exact equity against the hands it ran into was 0.02 and 0.03 (pot odds needed 0.24 for D). The river uses its equity "percentile vs random hands" (comment at L1766), computed against a narrowed or random range, never the opponent's actual calling range.
**Caveat, plain:** "mistake" here is hindsight against the real hands. The control table shows the river call rule is profitable on average: 1,155 river calls reaching showdown had +19 BB hindsight EV each (+6.1 BB/100), though 50% had equity below the price. So D and F are the tail of a rule that wins overall, not a proven leak. Classes E (n=20) and C (n=29) are too small to read. D and F sit almost entirely in house tables.

## 4. Big wins (1,314 hands, +5,000 or more; +30.7 BB/100 [28.2, 33.4], house 33.0, ref 19.2)
97% are showdowns where the hero was ahead (eq >= 55%) at its last chips; 15 were lucky (eq < 45%), 21 won without showdown. 74% as last aggressor (river bet alone 47%, mean win 67 BB); 26% by calling. Median hero stack 133 BB. Payers: loose/neutral/aggressive/tight 25/25/23/17%; at the reference table `aggressor` (123 of 130). The payer held two pair or better in 57%, the hero in 90%: opponents pay off river value bets with worse made hands.

## 5. Timeline
Hero stack after hands 50/100/200/400 (ALL medians): 9,586 / 9,038 / 8,498 / 0; busted 12/26/41/52%. House: 56% busted by 400; ref 30%, median 17,754. 79% of matches reach three players (house 89%, ref 32%). The hero is alive then in 356 matches (house 346; **ref only 10, too small**). Hero net before the drop to three: +22 BB per match (11.8 BB/100 hands played), after: +18 BB (25.5 BB/100). Of the 356, the hero ends with the largest stack in 185 (52%; chance level 33%); 67 (19%) bust later.

## 6. The opponents' side
2,573 opponent busts (2.86/match), all at all-in showdowns, 82% with the betting ending on the river, 8% preflop. The hero captures **23.4% [20.7, 26.1] of the chips leaving busted opponents** (house 23.3, ref 24.1). 28% of busts happen after the hero is already out; counting only busts with the hero alive it takes 34.7% [31.3, 37.9] against 29.0% for an equal split. In 43% of busts the hero folded and watched, in 27% it wins part, 2% it loses too. In pots over 50 BB the hero is still in at the end 48% of the time (41% expected for an average seat) and has put chips in beyond blinds in 72%. The hero is in the big pots; it busts early and then takes no share.

## 7. Ranked situations (every hand in one cell; frequency per 100 hands; BB/100 with interval)
Costliest: (1) call preflop, fold later: 5.9/100, -15.4 [-16.5, -14.4], house -17.8 vs ref -3.3, differs (consistent with the flop over-folding diagnosis); (2) all-in showdown with equity under 20% (hindsight): 0.2/100, -12.3 [-13.6, -11.0], house -14.4 vs ref -1.9, differs; (3) preflop raise, folds later (3-bet/4-bet fold-out): 2.1/100, -5.8 [-6.2, -5.5], no difference; (4) bet flop, folds later: 0.5/100, -3.5; (5) preflop call, showdown: 2.3/100, -2.1 (forced blind folds, -6.6, excluded). Most profitable: (1) all-in showdown with equity 80%+: 0.3/100, +19.9; (2) preflop raise, all fold: 7.4/100, +12.9 (house 13.8, ref 8.3, differs); (3) flop bet, all fold: 3.2/100, +9.4 (house 9.1, ref 11.3, differs); (4) river bet, showdown: 1.0/100, +9.2 (house 11.1, ref -0.2, differs); (5) river bet, all fold: 0.8/100, +5.1. Equity-bucket cells are hindsight. Full table below.

## Not established
Too small: reference splits (150 matches; 10 at three players); classes C, E. Hindsight equity ignores later streets for flop/turn calls and approximates side pots; bust shares split by winners' net gains. House agents are not the real field.

## Commands (from `season2-handoff/`)
```
.venv/bin/python experiments/autopsy/run_sample.py 25 6      # 900 matches -> results/autopsy/raw
.venv/bin/python experiments/autopsy/repro_check.py; .venv/bin/python experiments/autopsy/build_rows.py
.venv/bin/python experiments/autopsy/eq.py 14                 # exact equities
.venv/bin/python experiments/autopsy/flow.py; .venv/bin/python experiments/autopsy/fatal.py   # also replays decisions
.venv/bin/python experiments/autopsy/bigwin.py; .venv/bin/python experiments/autopsy/timeline.py; .venv/bin/python experiments/autopsy/situations.py
```
Per-stage tables are also in `results/autopsy/*.md`.

# Tables
## Chip flow (step 2)

**pot size x all-in** (BB per 100 nominal hands; last columns: ALL with 95% CI, hands per 100 nominal hands in ALL)

| cell | neutral | tight | loose | aggr | mixed | ref | house | ALL | ALL 95% CI | freq/100h |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 pot <10BB all-in | -0.0 | -0.0 | 0.1 | 0.1 | 0.0 | -0.0 | 0.0 | 0.0 | 0.0 [-0.0, 0.0] | 0.2 |
| 1 pot <10BB no all-in | -4.4 | -0.9 | -6.6 | -7.5 | -5.7 | 12.7 | -5.0 | -2.1 | -2.1 [-3.3, -0.8] | 49.0 |
| 2 pot 10-50BB all-in | -0.9 | -0.2 | -0.4 | 0.5 | -0.7 | 0.2 | -0.3 | -0.2 | -0.2 [-0.4, -0.1] | 0.4 |
| 2 pot 10-50BB no all-in | 1.9 | -0.6 | 1.9 | -3.5 | -0.2 | -5.5 | -0.1 | -1.0 | -1.0 [-1.9, -0.2] | 11.8 |
| 3 pot 50-150BB all-in | 0.7 | -0.7 | -0.2 | 1.3 | -0.0 | 0.7 | 0.2 | 0.3 | 0.3 [-0.4, 1.0] | 0.6 |
| 3 pot 50-150BB no all-in | 9.3 | 4.4 | 14.1 | 7.7 | 8.4 | -2.1 | 8.8 | 7.0 | 7.0 [5.4, 8.7] | 1.1 |
| 4 pot >150BB all-in | 4.1 | 0.4 | 3.5 | 0.9 | 6.7 | 11.9 | 3.1 | 4.6 | 4.6 [2.4, 7.0] | 0.7 |
| 4 pot >150BB no all-in | 1.9 | 0.5 | 1.1 | 2.6 | 2.9 | -0.5 | 1.8 | 1.4 | 1.4 [0.8, 2.1] | 0.1 |
| **total** | 12.5 | 3.0 | 13.5 | 2.1 | 11.4 | 17.4 | 8.5 | 10.0 | | |

**street betting ended x showdown** (BB per 100 nominal hands; last columns: ALL with 95% CI, hands per 100 nominal hands in ALL)

| cell | neutral | tight | loose | aggr | mixed | ref | house | ALL | ALL 95% CI | freq/100h |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 preflop no showdown | 6.6 | 8.4 | 5.2 | 3.9 | 5.7 | -4.4 | 6.0 | 4.2 | 4.2 [3.3, 5.2] | 39.6 |
| 1 preflop showdown | 1.3 | 0.2 | 1.1 | -0.3 | 1.5 | -0.2 | 0.8 | 0.6 | 0.6 [-0.0, 1.3] | 0.1 |
| 2 flop no showdown | -3.0 | -2.7 | -2.3 | -5.2 | -4.5 | 6.0 | -3.5 | -2.0 | -2.0 [-2.7, -1.1] | 8.8 |
| 2 flop showdown | 0.4 | 0.5 | -0.4 | -0.9 | -0.4 | 2.3 | -0.2 | 0.3 | 0.3 [-0.3, 0.8] | 0.0 |
| 3 turn no showdown | -4.0 | -2.9 | -3.8 | -5.4 | -2.5 | -1.0 | -3.7 | -3.2 | -3.2 [-3.7, -2.8] | 3.6 |
| 3 turn showdown | 1.3 | 0.8 | 1.6 | 1.3 | 3.0 | 2.7 | 1.6 | 1.8 | 1.8 [1.0, 2.6] | 0.1 |
| 4 river no showdown | -0.3 | -0.8 | -0.4 | -1.7 | -0.0 | -0.4 | -0.6 | -0.6 | -0.6 [-1.0, -0.1] | 2.3 |
| 4 river showdown | 10.2 | -0.6 | 12.6 | 10.3 | 8.6 | 12.3 | 8.2 | 8.9 | 8.9 [6.4, 11.7] | 9.4 |
| **total** | 12.5 | 3.0 | 13.5 | 2.1 | 11.4 | 17.4 | 8.5 | 10.0 | | |

**hero role** (BB per 100 nominal hands; last columns: ALL with 95% CI, hands per 100 nominal hands in ALL)

| cell | neutral | tight | loose | aggr | mixed | ref | house | ALL | ALL 95% CI | freq/100h |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 blind-only (no chips beyond blinds) | 2.9 | 2.8 | 2.7 | 2.4 | 2.6 | 3.5 | 2.7 | 2.8 | 2.8 [2.6, 3.0] | 6.2 |
| 1 blind-only (no chips beyond blinds) - hero folded | -6.1 | -6.1 | -6.8 | -6.0 | -5.6 | -9.0 | -6.1 | -6.6 | -6.6 [-7.0, -6.2] | 30.7 |
| 2 last aggressor | 55.5 | 43.4 | 60.2 | 50.0 | 56.3 | 24.6 | 53.1 | 48.3 | 48.3 [44.5, 52.3] | 14.7 |
| 3 caller (put chips in, not last aggressor) | -3.3 | -7.3 | -3.4 | -5.0 | -4.7 | 15.6 | -4.7 | -1.3 | -1.3 [-3.4, 0.9] | 2.9 |
| 3 caller (put chips in, not last aggressor) - hero folded | -36.5 | -29.9 | -39.3 | -39.4 | -37.1 | -17.3 | -36.4 | -33.2 | -33.2 [-35.2, -31.4] | 9.4 |
| **total** | 12.5 | 3.0 | 13.5 | 2.1 | 11.4 | 17.4 | 8.5 | 10.0 | | |

**players at table** (BB per 100 nominal hands; last columns: ALL with 95% CI, hands per 100 nominal hands in ALL)

| cell | neutral | tight | loose | aggr | mixed | ref | house | ALL | ALL 95% CI | freq/100h |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 players | 2.1 | 1.3 | 4.3 | 1.6 | 3.1 | 0.3 | 2.5 | 2.1 | 2.1 [1.2, 3.1] | 7.6 |
| 3 players | 5.4 | 0.3 | 4.0 | 1.7 | 3.3 | 0.1 | 2.9 | 2.5 | 2.5 [1.1, 3.8] | 10.3 |
| 4 players | 2.5 | 2.0 | 2.7 | 0.2 | 2.3 | 1.8 | 1.9 | 1.9 | 1.9 [0.7, 3.1] | 13.0 |
| 5 players | 0.3 | -0.0 | 1.7 | -1.9 | 1.7 | 12.5 | 0.3 | 2.4 | 2.4 [0.9, 3.9] | 20.7 |
| 6 players | 2.3 | -0.6 | 0.8 | 0.6 | 1.0 | 2.7 | 0.8 | 1.1 | 1.1 [-0.1, 2.5] | 12.4 |
| **total** | 12.5 | 3.0 | 13.5 | 2.1 | 11.4 | 17.4 | 8.5 | 10.0 | | |

**Hero rate per 100 hands played, by players at table** (ratio of totals; 95% CI bootstrap over seeds; hands = hands hero was dealt in)

| players | hands (ALL) | ALL BB/100 played [CI] | house | ref | hero VPIP-ish: share of hands with chips beyond blinds |
|---|---|---|---|---|---|
| 6 | 44559 | 9.1 [-1.2, 19.8] | 6.3 | 28.5 | 0.43 |
| 5 | 74417 | 11.5 [4.7, 17.5] | 2.5 | 22.5 | 0.35 |
| 4 | 46666 | 14.8 [5.9, 23.8] | 14.0 | 21.0 | 0.44 |
| 3 | 37201 | 23.8 [10.9, 36.1] | 24.1 | 10.5 | 0.46 |
| 2 | 27214 | 27.9 [15.5, 39.9] | 27.7 | 37.1 | 0.55 |


## Fatal hands (step 3)
**Fatal hands by class** (hero loses >= half of its hand-start stack, or its last chips). n fatal = 1049 in 150 clusters. BB/100 = chips lost per 100 nominal hands, in BB; ALL has a 95% CI (bootstrap over seeds).

| class | n ALL | share | n house | n ref | BB/100 ALL [CI] | house | ref | mean eq | mean loss BB |
|---|---|---|---|---|---|---|---|---|---|
| A ahead, unlucky (eq>=55%) | 131 | 12% | 103 | 28 | -1.5 [-1.9, -1.1] | -1.4 | -1.9 | 0.73 | 42 |
| B coin flip (45-55%) | 16 | 2% | 13 | 3 | -0.0 [-0.1, -0.0] | -0.1 | -0.0 | 0.50 | 11 |
| C behind, correctly priced caller | 29 | 3% | 26 | 3 | -0.2 [-0.4, -0.1] | -0.2 | -0.2 | 0.23 | 29 |
| D called too light | 276 | 26% | 272 | 4 | -6.1 [-7.0, -5.1] | -7.2 | -0.5 | 0.03 | 79 |
| E bluff/semi-bluff into hand that never folds | 20 | 2% | 18 | 2 | -0.1 [-0.2, -0.0] | -0.1 | -0.1 | 0.12 | 20 |
| F value bet/raise, behind the hands that call | 305 | 29% | 297 | 8 | -5.6 [-6.4, -4.8] | -6.5 | -0.9 | 0.05 | 66 |
| G committed then folded | 232 | 22% | 179 | 53 | -0.7 [-0.9, -0.5] | -0.6 | -1.1 | 0.42 | 11 |
| H forced / no equity | 40 | 4% | 34 | 6 | -0.0 [-0.0, -0.0] | -0.0 | -0.0 | 0.34 | 0 |
| **all fatal** | 1049 | 100% | 942 | 107 | -14.3 [-15.5, -12.9] | -16.2 | -4.6 | | 49 |

All hands: hero net 10.0 BB/100 (ALL); fatal hands -14.3; all other hands 24.3. Fatal hands that bust the hero: 468 of 1049; hero busts per match 0.52.

**Street on which the last chips went in x hero action**

| | n | share | mean loss BB |
|---|---|---|---|
| forced blind | 174 | 17% | 1 |
| river bet | 124 | 12% | 59 |
| river call | 97 | 9% | 77 |
| river bet (all-in) | 86 | 8% | 79 |
| river call (all-in) | 83 | 8% | 87 |
| preflop raise (all-in) | 79 | 8% | 60 |
| turn call (all-in) | 61 | 6% | 68 |
| preflop raise | 59 | 6% | 7 |
| turn bet (all-in) | 51 | 5% | 42 |
| preflop call (all-in) | 49 | 5% | 27 |
| turn bet | 40 | 4% | 32 |
| turn call | 36 | 3% | 60 |
| flop call (all-in) | 35 | 3% | 73 |
| turn raise (all-in) | 22 | 2% | 90 |
| flop bet | 20 | 2% | 10 |
| flop bet (all-in) | 12 | 1% | 8 |
| flop raise (all-in) | 11 | 1% | 94 |
| flop call | 8 | 1% | 26 |
| turn raise | 1 | 0% | 127 |
| flop raise | 1 | 0% | 20 |

**Opponent who won most (type)**

| | n | share | mean loss BB |
|---|---|---|---|
| aggressive | 265 | 25% | 51 |
| loose | 233 | 22% | 49 |
| tight | 225 | 21% | 50 |
| neutral | 219 | 21% | 56 |
| ref:aggressor | 99 | 9% | 25 |
| ref:template | 4 | 0% | 64 |
| ref:shark | 2 | 0% | 15 |
| ref:mathematician | 2 | 0% | 9 |

**Hero hole-card class**

| | n | share | mean loss BB |
|---|---|---|---|
| other offsuit | 330 | 31% | 44 |
| Axo | 177 | 17% | 50 |
| other suited | 136 | 13% | 38 |
| broadway | 133 | 13% | 39 |
| pair high (TT+) | 98 | 9% | 86 |
| Axs | 83 | 8% | 59 |
| suited connector/gapper | 36 | 3% | 40 |
| pair mid (66-99) | 33 | 3% | 39 |
| pair low (22-55) | 23 | 2% | 79 |

Hero stack at hand start (BB): median 48, quartiles 4 / 94; share under 30 BB 42%, over 100 BB 21%.
Hero was all-in when its last chips went in: 489 of 1049 (47%); showdown reached: 825 of 1049.
Equity at last chips, fatal hands that were not folded: <20%: 583, 20-45%: 87, 45-55%: 16, 55-80%: 90, >=80%: 41

Replay through s9/legacy_base.py (OLD_SEEDING, shim seeding): 3364 of 3364 recorded hero decisions in fatal hands reproduced (action and amount).

**Decision lines in s9/legacy_base.py (call site of `_log_decision` that returned the last-chip action), by class**

- A ahead, unlucky (eq>=55%) (n=131): L2017 decide_postflop x23; L1903 decide_postflop x20; L1344 decide_preflop_6max x17; L2023 decide_postflop x12; L1387 decide_preflop_6max x10; L1507 decide_preflop_6max x7
- B coin flip (45-55%) (n=16): L1344 decide_preflop_6max x3; L1387 decide_preflop_6max x2; L1718 decide_preflop_hu x2; L1903 decide_postflop x1; L2023 decide_postflop x1; L1507 decide_preflop_6max x1
- C behind, correctly priced caller (n=29): L2023 decide_postflop x14; L1344 decide_preflop_6max x9; L1387 decide_preflop_6max x4; L1507 decide_preflop_6max x1; L2017 decide_postflop x1
- D called too light (n=276): L1780 decide_river x180; L2023 decide_postflop x68; L2017 decide_postflop x20; L1730 decide_preflop_hu x6; L1344 decide_preflop_6max x2
- E bluff/semi-bluff into hand that never folds (n=20): L1821 decide_river x8; L1903 decide_postflop x5; L1982 decide_postflop x2; L1344 decide_preflop_6max x1; L1927 decide_postflop x1; L1956 decide_postflop x1
- F value bet/raise, behind the hands that call (n=305): L1798 decide_river x99; L1792 decide_river x82; L1903 decide_postflop x55; L2017 decide_postflop x19; L1718 decide_preflop_hu x10; L1387 decide_preflop_6max x8
- G committed then folded (n=232): L1344 decide_preflop_6max x40; L1903 decide_postflop x27; L2023 decide_postflop x17; L1627 decide_preflop_hu x11; L1798 decide_river x9; L1387 decide_preflop_6max x7
- H forced / no equity (n=40): 

Line labels: L1344 preflop open-raise; L1387 preflop 3-bet; L1507 preflop TIGHT_MONSTERS jam; L1627 HU preflop 3-bet; L1718 HU jam vs 4-bet; L1730 HU jam vs 5-bet; L1780 river MDF call (eq >= 1 - 1.178*MDF); L1792 river strong value raise (eq >= .750); L1798 river thin value raise (eq >= .614); L1821 river bluff (eq < .20); L1903 postflop value bet when checked to (eq >= equity_value_bet); L1927 flop c-bet; L1956 postflop bluff/c-bet branch; L1965 postflop branch 1965; L1982 postflop thin bluff; L2017 postflop raise vs bet (eq >= equity_raise_threshold); L2023 postflop call (eq >= pot odds + buffer + variance)

**Bot's own equity estimate at the last-chip decision vs the exact equity against the actual hands**

| class | n | bot estimate | exact vs actual hands | pot-odds requirement (calls) |
|---|---|---|---|---|
| A ahead, unlucky (eq>=55%) | 57 | 0.75 | 0.78 | 0.25 |
| B coin flip (45-55%) | 2 | 0.57 | 0.48 | 0.27 |
| C behind, correctly priced caller | 15 | 0.52 | 0.17 | 0.15 |
| D called too light | 268 | 0.58 | 0.02 | 0.24 |
| E bluff/semi-bluff into hand that never folds | 18 | 0.32 | 0.10 | - |
| F value bet/raise, behind the hands that call | 262 | 0.72 | 0.03 | - |
| G committed then folded | 66 | 0.61 | 0.39 | 0.31 |

**Examples** (class sorted by chips lost; picks at the 1/6, 3/6, 5/6 positions). Format: hero cards; opponents; board at the end; equity at last chips; history; decision lines.

*D called too light*

- sc_develop_mixed_s9_r4 hand 300: HERO As4h stack 224 BB vs neutral QdJs; board Ad Jh Jc Kd 7c; exact equity 0.00, pot odds needed 0.27; net -113 BB. Bot estimated eq 0.365. Lines: preflop L1404; flop L1903; flop L2023; turn L1987; turn L2023; river L1827; river L1780. History: | PREFLOP  neutral#0 raise 260 HERO call 210 aggressive#2 fold | FLOP Ad Jh Jc HERO raise 557 neutral#0 raise 2129 HERO call 1572 | TURN Ad Jh Jc Kd HERO check neutral#0 raise 2814 HERO call 2814 | RIVER Ad Jh Jc Kd 7c HERO check neutral#0 raise 6060 HERO call 6060
- sc_develop_one_tight_s4_r5 hand 38: HERO 9cJs stack 86 BB vs tight AhQh; board 7s Ac Jd 7c Th; exact equity 0.00, pot odds needed 0.35; net -71 BB. Bot estimated eq 0.5833. Lines: preflop L1404; flop L1903; turn L1903; river L1827; river L1780. History: | PREFLOP  tight#1 fold tight#2 fold tight#3 raise 227 HERO call 177 tight#0 fold | FLOP 7s Ac Jd HERO raise 497 tight#3 call 497 | TURN 7s Ac Jd 7c HERO raise 1390 tight#3 call 1390 | RIVER 7s Ac Jd 7c Th HERO check tight#3 all_in 5007 HERO call 5007
- sc_develop_one_loose_s13_r0 hand 214: HERO Kh6h stack 62 BB vs loose KdTs; board Qc Ks 7s 2h 5s; exact equity 0.00, pot odds needed 0.28; net -33 BB. Bot estimated eq 0.3217. Lines: preflop L1642; flop L2023; turn L2023; river L1780. History: | PREFLOP  loose#1 fold loose#2 raise 275 HERO call 175 | FLOP Qc Ks 7s loose#2 raise 356 HERO call 356 | TURN Qc Ks 7s 2h loose#2 raise 817 HERO call 817 | RIVER Qc Ks 7s 2h 5s loose#2 raise 1875 HERO call 1875

*F value bet/raise, behind the hands that call*

- sc_develop_one_loose_s5_r4 hand 14: HERO 6h3s stack 99 BB vs loose QsKc, loose TcKh; board 3d Ts 9h 3c Jd; exact equity 0.00; net -99 BB. Bot estimated eq 0.87. Lines: preflop L1404; flop L1987; flop L2023; turn L1903; river L1792. History: | PREFLOP  loose#5 raise 250 loose#0 fold loose#1 call 250 loose#2 fold loose#3 call 200 HERO call 150 | FLOP 3d Ts 9h loose#3 check HERO check loose#5 check loose#1 raise 622 loose#3 fold HERO call 622 loose#5 call 622 | TURN 3d Ts 9h 3c HERO raise 2574 loose#5 call 2574 loose#1 call 2574 | RIVER 3d Ts 9h 3c Jd HERO all_in 6450 loose#5 call 6450 loose#1 all_in 8415
- sc_develop_one_tight_s17_r4 hand 317: HERO 9c8d stack 96 BB vs tight TsQd; board 4s 8h 9d 3c Js; exact equity 0.00; net -58 BB. Bot estimated eq 0.8942. Lines: preflop L1642; flop L1903; turn L1903; river L1792. History: | PREFLOP  tight#2 raise 257 tight#0 fold HERO call 157 | FLOP 4s 8h 9d HERO raise 506 tight#2 call 506 | TURN 4s 8h 9d 3c HERO raise 1415 tight#2 call 1415 | RIVER 4s 8h 9d 3c Js HERO raise 3745 tight#2 call 3620
- sc_develop_one_tight_s18_r1 hand 139: HERO 4hQh stack 31 BB vs tight AsAc, tight Kd2c; board Qd Td Ts 3d 7h; exact equity 0.05; net -25 BB. Bot estimated eq 0.6125. Lines: preflop L1404; flop L1903; turn L1903; river L1827. History: | PREFLOP  tight#4 fold tight#5 fold tight#0 raise 257 HERO call 257 tight#2 fold | FLOP Qd Td Ts tight#0 check HERO raise 585 tight#0 call 585 | TURN Qd Td Ts 3d tight#0 check HERO raise 1636 tight#0 call 1636 | RIVER Qd Td Ts 3d 7h tight#0 check HERO check


**Control: every hero hand that reached showdown with chips put in, by street and action of the last chips** (hindsight against the actual hands; calls: EV of the call vs folding = eq x pot after the call - chips paid, exact on the river). Fatal = lost half the stack.

| street / action | n | mean exact eq | mean pot-odds req | calls with eq < req | hindsight EV of the call, BB each | total BB/100 nominal | of which fatal hands |
|---|---|---|---|---|---|---|---|
| preflop call | 1889 | 0.38 | 0.31 | 626 (33%) | 1.9 | 1.01 | 49 |
| preflop raise | 355 | 0.55 | - | - | - | - | 80 |
| flop bet | 1086 | 0.39 | - | - | - | - | 14 |
| flop call | 339 | 0.54 | 0.26 | 92 (27%) | 17.5 | 1.65 | 37 |
| flop raise | 56 | 0.71 | - | - | - | - | 12 |
| turn bet | 1572 | 0.42 | - | - | - | - | 76 |
| turn call | 428 | 0.52 | 0.25 | 163 (38%) | 32.4 | 3.85 | 86 |
| turn raise | 146 | 0.75 | - | - | - | - | 23 |
| river bet | 4461 | 0.52 | - | - | - | - | 194 |
| river call | 1155 | 0.47 | 0.25 | 576 (50%) | 19.1 | 6.13 | 180 |

## Big wins (step 4)
Big wins: 1314 hands (hero net >= +5000), 1184 house / 130 ref; worth 30.7 [28.2, 33.4] BB/100 nominal (house 33.0, ref 19.2). Mean win 84 BB; hero stack at hand start median 133 BB.

**How the pot ended and the hero's equity at its last chips**

| | n | share | n house / ref | mean win BB | BB/100 ALL [CI] |
|---|---|---|---|---|---|
| showdown, hero ahead (eq>=55%) | 1274 | 97% | 1144 / 130 | 84 | 29.7 [27.4, 32.4] |
| no showdown (opponents folded) | 21 | 2% | 21 / 0 | 63 | 0.4 [0.2, 0.6] |
| showdown, hero behind (eq<45%): lucky | 15 | 1% | 15 / 0 | 94 | 0.4 [0.2, 0.6] |
| showdown, coin flip (45-55%) | 4 | 0% | 4 / 0 | 156 | 0.2 [0.0, 0.4] |

**Hero's last chips: street and action (aggressive = bet/raise, passive = call)**

| | n | share | n house / ref | mean win BB | BB/100 ALL [CI] |
|---|---|---|---|---|---|
| river bet | 617 | 47% | 616 / 1 | 67 | 11.5 [10.0, 13.2] |
| river bet (all-in) | 165 | 13% | 149 / 16 | 102 | 4.7 [3.9, 5.5] |
| river call | 114 | 9% | 101 / 13 | 89 | 2.8 [2.2, 3.4] |
| turn raise (all-in) | 68 | 5% | 64 / 4 | 108 | 2.0 [1.6, 2.6] |
| preflop raise (all-in) | 66 | 5% | 46 / 20 | 112 | 2.1 [1.5, 2.6] |
| turn call (all-in) | 63 | 5% | 53 / 10 | 110 | 1.9 [1.5, 2.4] |
| river call (all-in) | 45 | 3% | 40 / 5 | 97 | 1.2 [0.9, 1.6] |
| turn bet (all-in) | 43 | 3% | 34 / 9 | 87 | 1.0 [0.7, 1.4] |
| flop call (all-in) | 31 | 2% | 13 / 18 | 96 | 0.8 [0.5, 1.2] |
| flop raise (all-in) | 26 | 2% | 18 / 8 | 108 | 0.8 [0.5, 1.1] |
| preflop call (all-in) | 22 | 2% | 13 / 9 | 105 | 0.6 [0.4, 1.0] |
| turn bet | 21 | 2% | 16 / 5 | 78 | 0.5 [0.3, 0.7] |
| turn call | 11 | 1% | 11 / 0 | 87 | 0.3 [0.1, 0.4] |
| turn raise | 9 | 1% | 8 / 1 | 91 | 0.2 [0.1, 0.4] |
| flop bet (all-in) | 9 | 1% | 0 / 9 | 74 | 0.2 [0.1, 0.3] |
| flop raise | 2 | 0% | 2 / 0 | 60 | 0.0 [0.0, 0.1] |
| flop call | 1 | 0% | 0 / 1 | 64 | 0.0 [0.0, 0.1] |
| flop bet | 1 | 0% | 0 / 1 | 99 | 0.0 [0.0, 0.1] |

**Hero role in the hand**

| | n | share | n house / ref | mean win BB | BB/100 ALL [CI] |
|---|---|---|---|---|---|
| last aggressor (got there betting/raising) | 969 | 74% | 938 / 31 | 80 | 21.5 [19.2, 23.9] |
| caller (got there calling) | 345 | 26% | 246 / 99 | 96 | 9.2 [7.9, 10.5] |

**Who pays: opponent that lost most**

| | n | share | n house / ref | mean win BB | BB/100 ALL [CI] |
|---|---|---|---|---|---|
| loose | 333 | 25% | 333 / 0 | 84 | 7.7 [5.3, 10.2] |
| neutral | 329 | 25% | 329 / 0 | 85 | 7.7 [5.6, 10.1] |
| aggressive | 301 | 23% | 301 / 0 | 84 | 7.0 [4.9, 9.6] |
| tight | 221 | 17% | 221 / 0 | 82 | 5.0 [3.4, 6.7] |
| ref:aggressor | 123 | 9% | 0 / 123 | 88 | 3.0 [1.8, 4.4] |
| ref:shark | 4 | 0% | 0 / 4 | 106 | 0.1 [0.0, 0.2] |
| ref:template | 3 | 0% | 0 / 3 | 109 | 0.1 [0.0, 0.2] |

**Hero hole-card class**

| | n | share | n house / ref | mean win BB | BB/100 ALL [CI] |
|---|---|---|---|---|---|
| other offsuit | 401 | 31% | 391 / 10 | 80 | 8.9 [7.7, 10.2] |
| pair high (TT+) | 198 | 15% | 153 / 45 | 99 | 5.5 [4.6, 6.4] |
| other suited | 179 | 14% | 172 / 7 | 84 | 4.2 [3.4, 4.9] |
| Axo | 159 | 12% | 141 / 18 | 78 | 3.4 [2.9, 4.1] |
| broadway | 152 | 12% | 136 / 16 | 79 | 3.3 [2.7, 4.0] |
| suited connector/gapper | 69 | 5% | 61 / 8 | 76 | 1.5 [1.0, 2.0] |
| Axs | 68 | 5% | 52 / 16 | 89 | 1.7 [1.2, 2.2] |
| pair mid (66-99) | 58 | 4% | 51 / 7 | 91 | 1.5 [1.0, 1.9] |
| pair low (22-55) | 30 | 2% | 27 / 3 | 94 | 0.8 [0.5, 1.1] |

**Hero final hand vs the paying opponent's final hand** (showdown big wins, n=1290)

| hero | opponent | n |
|---|---|---|
| Trips | Two Pair | 191 |
| Two Pair | Two Pair | 175 |
| Two Pair | Pair | 162 |
| Full House | Two Pair | 132 |
| Pair | Pair | 109 |
| Straight | Two Pair | 54 |
| Trips | Pair | 53 |
| Straight | Pair | 51 |
| Flush | Pair | 51 |
| Two Pair | High Card | 49 |

Opponents' chips: the paying opponent held a made hand of two pair or better in 737 of 1290 showdown big wins (57%); hero held two pair or better in 1158 (90%).

## Timeline and opponents (steps 5, 6)
**Hero stack after N hands** (chips; 0 = busted; stacks carry forward after the match ends). 10th/25th/50th/75th/90th percentile, mean, share busted, share above 10,000.

| group | N | p10 | p25 | p50 | p75 | p90 | mean | busted | above start |
|---|---|---|---|---|---|---|---|---|---|
| house (n=750) | 50 | 0 | 5030 | 9400 | 14002 | 19694 | 10100 | 12% | 46% |
| house (n=750) | 100 | 0 | 0 | 8747 | 16716 | 24767 | 10416 | 26% | 45% |
| house (n=750) | 200 | 0 | 0 | 6214 | 19955 | 32232 | 11476 | 43% | 45% |
| house (n=750) | 400 | 0 | 0 | 0 | 26925 | 42547 | 13401 | 56% | 39% |
| ref (n=150) | 50 | 0 | 3688 | 10068 | 17246 | 23673 | 11028 | 11% | 51% |
| ref (n=150) | 100 | 0 | 1238 | 10626 | 19478 | 25020 | 11549 | 23% | 55% |
| ref (n=150) | 200 | 0 | 0 | 13077 | 23022 | 28507 | 13609 | 29% | 61% |
| ref (n=150) | 400 | 0 | 0 | 17754 | 26370 | 32393 | 16949 | 30% | 67% |
| ALL (n=900) | 50 | 0 | 4782 | 9586 | 14178 | 20842 | 10255 | 12% | 47% |
| ALL (n=900) | 100 | 0 | 0 | 9038 | 17208 | 25001 | 10604 | 26% | 47% |
| ALL (n=900) | 200 | 0 | 0 | 8498 | 20564 | 31271 | 11831 | 41% | 48% |
| ALL (n=900) | 400 | 0 | 0 | 0 | 26717 | 40994 | 13992 | 52% | 44% |

**Before and after the table first drops to three players** (first hand with <= 3 alive; hero chips counted only while hero is alive)

| group | matches | reach 3 players | hero alive then | hero net before (BB/match) | after (BB/match) | BB/100 hands played before | after | hero top stack at end, of alive-at-3 |
|---|---|---|---|---|---|---|---|---|
| house | 750 | 664 (89%) | 346 | 12 | 22 | 7.7 | 25.6 | 177 of 346 = 51% |
| ref | 150 | 48 (32%) | 10 | 68 | 2 | 23.1 | 21.0 | 8 of 10 = 80% |
| ALL | 900 | 712 (79%) | 356 | 22 | 18 | 11.8 | 25.5 | 185 of 356 = 52% |

Hero busts in 468 of 900 matches (52%), mean hand 127, median 102. Hero alive at the end: 432; hero final stack above the start: 395.
Hero alive at three players: 356 matches; of these hero finishes with the largest stack in 185 (52%), busts later in 67 (19%).

## Opponents' busts (hands in which a non-hero bot loses its whole stack)

Busts: 2573 in 900 matches (2.86 per match). Chips leaving busted opponents in those hands: 2573 BB-stacks total (166832 BB).

**Share of busted opponents' chips captured by the hero** (each bust: the opponent's start-of-hand stack, split among the hand's winners in proportion to their net gain; hero share = hero gain / all winners' gains).

| set | busts | chips (BB) | hero share [95% CI] | other opponents' share | hero in hand at the end | hero wins any of it |
|---|---|---|---|---|---|---|
| ALL | 2573 | 166832 | 23.4% [20.7, 26.1] | 76.6% | 29% | 27% |
| house | 2291 | 153062 | 23.3% [20.4, 26.3] | 76.7% | 28% | 27% |
| ref | 282 | 13769 | 24.1% [17.0, 31.6] | 75.9% | 31% | 29% |

When the hero is still alive (n=1857 busts, 112515 BB): hero captures 34.7% [31.3, 37.9]; an equal split among the other seats would give 29.0%.

**Busts by the type of the bot that busts**

| bot type | busts | hero share of its chips |
|---|---|---|
| loose | 643 | 21% |
| neutral | 618 | 25% |
| aggressive | 581 | 20% |
| tight | 449 | 29% |
| ref:aggressor | 128 | 32% |
| ref:ref_bot_2 | 62 | 52% |
| ref:template | 34 | 11% |
| ref:shark | 31 | 6% |
| ref:mathematician | 27 | 1% |

**How opponents bust, by whether the hero is in the hand**

| situation | busts | share | chips BB | hero share of those chips | mean players | all-in | preflop-ended | showdown |
|---|---|---|---|---|---|---|---|---|
| hero folded / watching | 1119 | 43% | 70412 | 0% | 5.2 | 100% | 8% | 100% |
| hero already out | 716 | 28% | 54317 | 0% | 3.6 | 100% | 5% | 100% |
| hero wins (part of) it | 693 | 27% | 39438 | 99% | 4.7 | 100% | 7% | 100% |
| hero in at the end, loses too | 45 | 2% | 2665 | 0% | 5.3 | 100% | 11% | 100% |

**Bust events by players at the table and street the betting ended**

| players | busts | preflop | flop | turn | river |
|---|---|---|---|---|---|
| 6 | 774 | 77 | 37 | 97 | 563 |
| 5 | 655 | 45 | 18 | 52 | 540 |
| 4 | 605 | 25 | 13 | 35 | 532 |
| 3 | 422 | 20 | 1 | 21 | 380 |
| 2 | 117 | 8 | 1 | 2 | 106 |

**Big pots (final pot >= 50 BB): is the hero in them?**

| set | big pots with hero dealt in | hero still in at the end | expected if hero were an average seat | hero put chips in beyond blinds | hero net in those pots (BB per 100 nominal hands) |
|---|---|---|---|---|---|
| ALL | 8922 | 48% | 41% | 72% | 13.3 |
| house | 8216 | 49% | 42% | 72% | 14.0 |
| ref | 706 | 37% | 30% | 71% | 10.0 |

## Situations (step 7)
**Situation catalogue** (every hand falls in exactly one cell; value = BB per 100 nominal hands, so cells sum to the hero's total 10.0; frequency = hands per 100 nominal hands). Situations with < 0.15 hands/100 are not ranked.

**Five costliest** (excluding forced blind losses, reported below)

| situation | freq /100h (house / ref) | BB/100 ALL [CI] | house [CI] | ref [CI] | house minus ref [CI] differs? |
|---|---|---|---|---|---|
| caller: last chips preflop call -> hero folds later | 5.9 (h 7.0 / r 0.6) | -15.4 [-16.5, -14.4] | -17.8 [-18.7, -17.0] | -3.3 [-4.1, -2.6] | -14.5 [-15.7, -13.4] yes |
| ALL-IN SHOWDOWN, hero equity <20% at its last chips (hindsight) | 0.2 (h 0.2 / r 0.1) | -12.3 [-13.6, -11.0] | -14.4 [-15.6, -13.2] | -1.9 [-2.7, -1.1] | -12.5 [-14.0, -11.0] yes |
| caller: last chips preflop raise -> hero folds later | 2.1 (h 2.1 / r 1.9) | -5.8 [-6.2, -5.5] | -5.7 [-6.0, -5.3] | -6.7 [-8.3, -5.2] | 1.0 [-0.5, 2.7] no |
| caller: last chips flop bet -> hero folds later | 0.5 (h 0.6 / r 0.3) | -3.5 [-3.8, -3.2] | -3.8 [-4.1, -3.5] | -1.9 [-2.5, -1.4] | -1.9 [-2.5, -1.3] yes |
| caller: last chips preflop call -> showdown | 2.3 (h 2.7 / r 0.0) | -2.1 [-2.3, -1.9] | -2.4 [-2.7, -2.2] | -0.2 [-0.4, -0.1] | -2.2 [-2.5, -2.0] yes |

**Five most profitable**

| situation | freq /100h (house / ref) | BB/100 ALL [CI] | house [CI] | ref [CI] | house minus ref [CI] differs? |
|---|---|---|---|---|---|
| ALL-IN SHOWDOWN, hero equity >=80% at its last chips (hindsight) | 0.3 (h 0.3 / r 0.3) | 19.9 [18.2, 21.6] | 20.5 [18.6, 22.4] | 16.6 [12.4, 21.2] | 4.0 [-0.9, 8.5] no |
| aggressor: last chips preflop raise -> all others fold | 7.4 (h 7.7 / r 5.6) | 12.9 [12.2, 13.6] | 13.8 [13.1, 14.6] | 8.3 [7.3, 9.4] | 5.5 [4.2, 6.8] yes |
| aggressor: last chips flop bet -> all others fold | 3.2 (h 2.8 / r 5.3) | 9.4 [8.9, 9.9] | 9.1 [8.6, 9.6] | 11.3 [9.9, 12.6] | -2.2 [-3.6, -0.7] yes |
| aggressor: last chips river bet -> showdown | 1.0 (h 1.1 / r 0.5) | 9.2 [7.6, 10.9] | 11.1 [9.3, 13.0] | -0.2 [-0.6, 0.2] | 11.3 [9.4, 13.1] yes |
| aggressor: last chips river bet -> all others fold | 0.8 (h 0.9 / r 0.3) | 5.1 [4.6, 5.6] | 5.9 [5.5, 6.4] | 0.6 [0.5, 0.8] | 5.3 [4.8, 5.8] yes |

**Blind-only cells (forced)**

| situation | freq /100h (house / ref) | BB/100 ALL [CI] | house [CI] | ref [CI] | house minus ref [CI] differs? |
|---|---|---|---|---|---|
| blind-only, folded | 30.7 (h 27.3 / r 47.7) | -6.6 [-7.0, -6.2] | -6.1 [-6.5, -5.8] | -9.0 [-9.6, -8.4] | 2.9 [2.1, 3.6] yes |
| blind-only, no fold (BB walk/check) | 6.2 (h 5.3 / r 10.3) | 2.8 [2.6, 3.0] | 2.7 [2.4, 2.9] | 3.5 [3.0, 4.1] | -0.8 [-1.4, -0.3] yes |

**All cells with ((>= 0.15 hands/100))**, sorted by value

| situation | freq /100h (house / ref) | BB/100 ALL [CI] | house [CI] | ref [CI] | house minus ref [CI] differs? |
|---|---|---|---|---|---|
| caller: last chips preflop call -> hero folds later | 5.9 (h 7.0 / r 0.6) | -15.4 [-16.5, -14.4] | -17.8 [-18.7, -17.0] | -3.3 [-4.1, -2.6] | -14.5 [-15.7, -13.4] yes |
| ALL-IN SHOWDOWN, hero equity <20% at its last chips (hindsight) | 0.2 (h 0.2 / r 0.1) | -12.3 [-13.6, -11.0] | -14.4 [-15.6, -13.2] | -1.9 [-2.7, -1.1] | -12.5 [-14.0, -11.0] yes |
| blind-only, folded | 30.7 (h 27.3 / r 47.7) | -6.6 [-7.0, -6.2] | -6.1 [-6.5, -5.8] | -9.0 [-9.6, -8.4] | 2.9 [2.1, 3.6] yes |
| caller: last chips preflop raise -> hero folds later | 2.1 (h 2.1 / r 1.9) | -5.8 [-6.2, -5.5] | -5.7 [-6.0, -5.3] | -6.7 [-8.3, -5.2] | 1.0 [-0.5, 2.7] no |
| caller: last chips flop bet -> hero folds later | 0.5 (h 0.6 / r 0.3) | -3.5 [-3.8, -3.2] | -3.8 [-4.1, -3.5] | -1.9 [-2.5, -1.4] | -1.9 [-2.5, -1.3] yes |
| caller: last chips preflop call -> showdown | 2.3 (h 2.7 / r 0.0) | -2.1 [-2.3, -1.9] | -2.4 [-2.7, -2.2] | -0.2 [-0.4, -0.1] | -2.2 [-2.5, -2.0] yes |
| caller: last chips turn bet -> hero folds later | 0.2 (h 0.2 / r 0.1) | -2.0 [-2.2, -1.8] | -2.2 [-2.5, -2.0] | -0.7 [-1.1, -0.3] | -1.6 [-2.0, -1.1] yes |
| caller: last chips river call -> showdown | 0.2 (h 0.2 / r 0.2) | -0.7 [-1.4, -0.1] | -1.4 [-2.1, -0.8] | 2.9 [1.5, 4.7] | -4.4 [-6.2, -2.7] yes |
| caller: last chips preflop call all-in -> hero folds later | 0.3 (h 0.3 / r 0.0) | -0.6 [-0.7, -0.6] | -0.8 [-0.8, -0.7] | -0.0 [-0.0, 0.0] | -0.8 [-0.8, -0.7] yes |
| aggressor: last chips turn bet -> showdown | 0.4 (h 0.4 / r 0.4) | -0.6 [-0.9, -0.3] | -0.7 [-1.0, -0.4] | -0.1 [-0.6, 0.3] | -0.6 [-1.2, -0.0] yes |
| aggressor: last chips flop bet -> showdown | 0.3 (h 0.3 / r 0.3) | -0.6 [-0.8, -0.5] | -0.7 [-0.9, -0.5] | -0.3 [-0.5, -0.1] | -0.4 [-0.6, -0.1] yes |
| aggressor: last chips preflop raise -> showdown | 0.2 (h 0.2 / r 0.6) | -0.2 [-0.2, -0.1] | -0.1 [-0.2, -0.1] | -0.3 [-0.4, -0.3] | 0.2 [0.1, 0.3] yes |
| blind-only, no fold (BB walk/check) | 6.2 (h 5.3 / r 10.3) | 2.8 [2.6, 3.0] | 2.7 [2.4, 2.9] | 3.5 [3.0, 4.1] | -0.8 [-1.4, -0.3] yes |
| aggressor: last chips turn bet -> all others fold | 0.9 (h 1.0 / r 0.7) | 4.8 [4.4, 5.2] | 5.5 [5.1, 5.9] | 1.4 [1.2, 1.7] | 4.0 [3.6, 4.5] yes |
| aggressor: last chips river bet -> all others fold | 0.8 (h 0.9 / r 0.3) | 5.1 [4.6, 5.6] | 5.9 [5.5, 6.4] | 0.6 [0.5, 0.8] | 5.3 [4.8, 5.8] yes |
| aggressor: last chips river bet -> showdown | 1.0 (h 1.1 / r 0.5) | 9.2 [7.6, 10.9] | 11.1 [9.3, 13.0] | -0.2 [-0.6, 0.2] | 11.3 [9.4, 13.1] yes |
| aggressor: last chips flop bet -> all others fold | 3.2 (h 2.8 / r 5.3) | 9.4 [8.9, 9.9] | 9.1 [8.6, 9.6] | 11.3 [9.9, 12.6] | -2.2 [-3.6, -0.7] yes |
| aggressor: last chips preflop raise -> all others fold | 7.4 (h 7.7 / r 5.6) | 12.9 [12.2, 13.6] | 13.8 [13.1, 14.6] | 8.3 [7.3, 9.4] | 5.5 [4.2, 6.8] yes |
| ALL-IN SHOWDOWN, hero equity >=80% at its last chips (hindsight) | 0.3 (h 0.3 / r 0.3) | 19.9 [18.2, 21.6] | 20.5 [18.6, 22.4] | 16.6 [12.4, 21.2] | 4.0 [-0.9, 8.5] no |

## All-in pots

| set | all-in hands | share of gross winnings in all-in pots | share of gross losses in all-in pots | all-in net BB/100 | non-all-in net BB/100 | all-in hands per match |
|---|---|---|---|---|---|---|
| ALL | 6839 | 28.7% | 26.3% | 4.7 | 5.3 | 7.60 |
| house | 6152 | 27.4% | 26.6% | 3.0 | 5.5 | 8.20 |
| ref | 687 | 38.9% | 22.7% | 12.8 | 4.6 | 4.58 |

All-in showdowns with exact equity (n=2599): actual net 8.3 [6.1, 10.8] BB/100, equity-expected net 8.5 [6.5, 10.7], luck (actual minus expected) -0.2 [-1.1, 0.7]. Expected net = equity x contested pot minus chips in (contested pot = hero's at-risk chips + sum over opponents of min(their chips, hero's chips); at-risk = min(hero chips, biggest opponent chips)); a main-pot approximation that ignores side-pot structure among several opponents.

| equity at last chips | all-in showdowns | per 100 nominal hands | net BB total | mean net BB |
|---|---|---|---|---|
| <20% | 722 | 0.20 | -44301 | -61.4 |
| 20-45% | 211 | 0.06 | -1439 | -6.8 |
| 45-55% | 140 | 0.04 | 371 | 2.7 |
| 55-80% | 317 | 0.09 | 3723 | 11.7 |
| >=80% | 1209 | 0.34 | 71565 | 59.2 |

# River decision table (follow-up, same 900 matches, no new matches)

Each hero river state was rebuilt from the recorded events and replayed through unmodified `legacy_base.py`: 27,762 of 27,762 action classes reproduce (`experiments/autopsy/river_extract.py`, `river_tables.py`, `river_freq.py`; tables `results/autopsy/river_*.md`).

**Facing a bet (4,631: house 4,422, ref 209).** `decide_river` (L1763-1786) can only call (L1780) or fold (L1784): the hero raised facing a bet **0 times**. L1792 and L1798 are the hero's *own bets* when first to act or checked to. So the "raises" of class F are bets, and R1 as worded touches 0 decisions. On average the decisions are right: 1,156 calls net +17.2 BB each (+5.5 BB/100); the 3,475 folds would have lost 5.9 BB each as calls. Estimate vs exact: calls 0.58 vs 0.47, folds 0.04 vs 0.13.

**Worst cells (calls, n >= 20, ranked by contribution):** (1) one pair below top pair calling a first bet: n=152, -9.4 BB each, -0.40 BB/100, estimate 0.37, exact 0.19, price 0.26; (2) the same hand at 0.4-0.8 pot (n=119, -0.38, overlaps (1)); (3) top pair at 0.4-0.8 pot (n=78, -0.14). All together about 0.4 BB/100, against -6.1 for fatal class D, so D is not a weak-hand cell: it is calls of every strength running into better hands.

**Hero bets (7,737: L1792 strong 3,404, L1798 thin 1,639, L1821 bluff 2,694).** Estimates are calibrated on average (L1792 0.89 vs 0.89, L1798 0.68 vs 0.61, bluffs 0.06 vs 0.09). Raised in 5.4% (421): net -0.6 BB then (hero folds 229, calls 153) against +21.6 otherwise. Bet vs check-through: L1792 38.1 vs 28.9, L1798 14.7 vs 16.3 BB.

**Rules (BB/100 [95% CI], house; ref; later hands unchanged).** R1 0 hands. R1b (never bet the river below a straight, check through) -4.90 [-5.95, -3.84] (5,496 hands); ref +0.20 [-0.40, 0.82]. R2 +0.22 [0.06, 0.39] on 17 hands; ref 0. R3 +0.05 [0.01, 0.11] on 4 hands; ref 0. R4 = R2 (+0.22). R5, chosen on seeds 1-12 out of 432 cuts: check instead of betting thin value (L1798) with trips or worse: train +1.48 [0.82, 2.17], test (seeds 13-25) **+0.60 [0.01, 1.20]** house, ref -0.07 / -0.25 [-1.13, 0.66]. R2 and R3 barely fire: the bot rarely faces big bets or raises with a pair.

**Opponent frequencies.** House types bet 23-28% and raise 5.5-7.9% when bet into; `ref:aggressor` 67% / 73%; `mathematician` and `ref_bot_2` never bet or raise on the river; `shark` bets 15%. **Frequency range test:** against the top X% of hands (X = that type's frequency) the hero's equity in the fatal "called too light" river calls (n=180) is 0.22 against 0.24 pot odds, so the range would have folded 62% of them (exact: 100%; bot's own estimate 0.55). As a policy over all 4,631 decisions it gains **+1.30 [0.40, 2.21]** BB/100 on house tables (564 decisions changed), +0.17 [-0.36, 0.70] on ref; top 2X% gives -0.40; knowing the actual hand would give +7.73. It partly fixes the costly calls, not fully.

**Limits.** Call/check counterfactuals assume every live player matches the bet or checks through; one decision per hand changes. House bots bet fixed sizes, so other size cells are thin. Frequencies come from the same matches. `*` = under 20 decisions.

## River tables
### Facing a bet (step 1)
River decisions where the hero faced a bet or raise: 4631 (house 4422, ref 209); replay of the recorded state reproduces the action class in 100.0% of all 27762 river decisions. Hero raises facing a bet: **0** (decide_river, L1763-1786, can only call or fold).
Net = chips won or lost from the decision on, in BB; 'if call' = exact payout had the hero called (all live players match the bet, side pots handled); est = bot's equity estimate (replay), exact = hero's share vs the actual live hands, req = pot-odds requirement. `*` = fewer than 20 decisions.


**By action**

| cell | n | mean net BB | mean net if call BB | bot est | exact eq | req | total net BB/100 h |
|---|---|---|---|---|---|---|---|
| call (L1780) | 1156 | 17.2 | 17.2 | 0.58 | 0.47 | 0.25 | 5.51 |
| fold (L1784) | 3475 | 0.0 | -5.9 | 0.04 | 0.13 | 0.29 | 0.00 |

**By bet faced / pot**

| cell | n | mean net BB | mean net if call BB | bot est | exact eq | req | total net BB/100 h |
|---|---|---|---|---|---|---|---|
| <=0.4 | 140 | 27.4 | 27.9 | 0.29 | 0.65 | 0.10 | 1.07 |
| 0.4-0.8 | 3760 | 1.3 | -1.8 | 0.13 | 0.19 | 0.28 | 1.34 |
| 0.8-1.3 * | 8 | 0.0 | -1.3 | 0.00 | 0.19 | 0.34 | 0.00 |
| >1.3 | 249 | 5.3 | -3.7 | 0.27 | 0.23 | 0.31 | 0.36 |
| all-in | 474 | 20.8 | 6.7 | 0.43 | 0.30 | 0.26 | 2.74 |

**Bet or raise of the hero's own bet**

| cell | n | mean net BB | mean net if call BB | bot est | exact eq | req | total net BB/100 h |
|---|---|---|---|---|---|---|---|
| bet | 4248 | 3.6 | 0.1 | 0.16 | 0.21 | 0.28 | 4.27 |
| raise of hero's own bet | 383 | 11.6 | -2.9 | 0.36 | 0.25 | 0.29 | 1.24 |

**By the hero's made hand**

| cell | n | mean net BB | mean net if call BB | bot est | exact eq | req | total net BB/100 h |
|---|---|---|---|---|---|---|---|
| high card | 1836 | 0.1 | -4.4 | 0.01 | 0.07 | 0.28 | 0.03 |
| pair below top | 956 | -1.5 | -6.8 | 0.12 | 0.20 | 0.28 | -0.41 |
| top pair | 212 | 0.9 | -7.7 | 0.34 | 0.22 | 0.26 | 0.05 |
| overpair * | 13 | 25.3 | 20.7 | 0.45 | 0.46 | 0.25 | 0.09 |
| two pair | 994 | 2.4 | -2.7 | 0.24 | 0.28 | 0.27 | 0.67 |
| trips | 175 | 20.8 | 21.1 | 0.37 | 0.42 | 0.27 | 1.01 |
| straight | 181 | 26.6 | 27.7 | 0.73 | 0.65 | 0.28 | 1.34 |
| flush | 132 | 28.3 | 28.8 | 0.63 | 0.57 | 0.26 | 1.04 |
| full house+ | 132 | 46.3 | 39.7 | 0.69 | 0.60 | 0.26 | 1.70 |

**By the bettor's type**

| cell | n | mean net BB | mean net if call BB | bot est | exact eq | req | total net BB/100 h |
|---|---|---|---|---|---|---|---|
| aggressive | 1091 | 2.8 | -1.1 | 0.16 | 0.22 | 0.28 | 0.86 |
| loose | 1175 | 4.4 | -1.1 | 0.17 | 0.20 | 0.28 | 1.45 |
| neutral | 1182 | 3.8 | -1.2 | 0.18 | 0.20 | 0.28 | 1.25 |
| ref:aggressor | 198 | 25.8 | 26.0 | 0.27 | 0.61 | 0.15 | 1.42 |
| ref:shark * | 11 | -1.1 | -9.0 | 0.03 | 0.00 | 0.27 | -0.00 |
| tight | 974 | 2.0 | -2.0 | 0.17 | 0.18 | 0.28 | 0.54 |

**Heads-up or multiway**

| cell | n | mean net BB | mean net if call BB | bot est | exact eq | req | total net BB/100 h |
|---|---|---|---|---|---|---|---|
| heads-up | 4294 | 4.7 | 0.6 | 0.18 | 0.23 | 0.28 | 5.66 |
| multiway | 337 | -1.6 | -9.8 | 0.10 | 0.06 | 0.26 | -0.15 |

**Cross: action x bet size**

| cell | n | mean net BB | mean net if call BB | bot est | exact eq | req | total net BB/100 h |
|---|---|---|---|---|---|---|---|
| call (L1780) | 0.4-0.8 | 696 | 6.9 | 7.0 | 0.57 | 0.42 | 0.28 | 1.34 |
| call (L1780) | <=0.4 | 118 | 32.5 | 32.5 | 0.35 | 0.71 | 0.09 | 1.07 |
| call (L1780) | >1.3 | 71 | 18.4 | 18.4 | 0.76 | 0.53 | 0.29 | 0.36 |
| call (L1780) | all-in | 271 | 36.4 | 36.4 | 0.66 | 0.45 | 0.24 | 2.74 |
| fold (L1784) | 0.4-0.8 | 3064 | 0.0 | -3.8 | 0.03 | 0.14 | 0.28 | 0.00 |
| fold (L1784) | 0.8-1.3 * | 8 | 0.0 | -1.3 | 0.00 | 0.19 | 0.34 | 0.00 |
| fold (L1784) | <=0.4 | 22 | 0.0 | 2.7 | 0.00 | 0.32 | 0.17 | 0.00 |
| fold (L1784) | >1.3 | 178 | 0.0 | -12.5 | 0.08 | 0.11 | 0.32 | 0.00 |
| fold (L1784) | all-in | 203 | 0.0 | -33.1 | 0.13 | 0.11 | 0.30 | 0.00 |

**Cross: made hand x bet size**

| cell | n | mean net BB | mean net if call BB | bot est | exact eq | req | total net BB/100 h |
|---|---|---|---|---|---|---|---|
| flush | 0.4-0.8 | 73 | 14.8 | 16.0 | 0.62 | 0.55 | 0.28 | 0.30 |
| flush | <=0.4 * | 11 | 43.6 | 43.6 | 0.70 | 0.91 | 0.07 | 0.13 |
| flush | >1.3 | 24 | 12.7 | 12.3 | 0.57 | 0.50 | 0.31 | 0.08 |
| flush | all-in | 24 | 78.1 | 77.4 | 0.70 | 0.54 | 0.26 | 0.52 |
| full house+ | 0.4-0.8 | 58 | 35.7 | 35.1 | 0.71 | 0.69 | 0.29 | 0.57 |
| full house+ | <=0.4 * | 7 | 28.7 | 28.7 | 0.87 | 1.00 | 0.11 | 0.06 |
| full house+ | >1.3 * | 12 | 6.4 | -13.3 | 0.32 | 0.25 | 0.32 | 0.02 |
| full house+ | all-in | 55 | 68.4 | 57.5 | 0.72 | 0.54 | 0.25 | 1.05 |
| high card | 0.4-0.8 | 1669 | 0.0 | -3.7 | 0.01 | 0.07 | 0.28 | 0.01 |
| high card | 0.8-1.3 * | 6 | 0.0 | -0.8 | 0.00 | 0.25 | 0.34 | 0.00 |
| high card | <=0.4 | 25 | 5.7 | 5.1 | 0.06 | 0.16 | 0.12 | 0.04 |
| high card | >1.3 | 92 | 0.0 | -12.2 | 0.00 | 0.05 | 0.33 | 0.00 |
| high card | all-in | 44 | -1.8 | -20.3 | 0.08 | 0.02 | 0.31 | -0.02 |
| overpair | 0.4-0.8 * | 9 | -8.7 | -9.3 | 0.43 | 0.33 | 0.29 | -0.02 |
| overpair | all-in * | 4 | 101.9 | 88.2 | 0.48 | 0.75 | 0.16 | 0.11 |
| pair below top | 0.4-0.8 | 839 | -1.6 | -5.4 | 0.12 | 0.19 | 0.28 | -0.38 |
| pair below top | 0.8-1.3 * | 1 | 0.0 | -3.0 | 0.00 | 0.00 | 0.33 | 0.00 |
| pair below top | <=0.4 | 23 | 17.8 | 19.8 | 0.12 | 0.67 | 0.12 | 0.11 |
| pair below top | >1.3 * | 18 | 0.0 | -4.7 | 0.07 | 0.17 | 0.32 | 0.00 |
| pair below top | all-in | 75 | -6.6 | -31.6 | 0.11 | 0.08 | 0.27 | -0.14 |
| straight | 0.4-0.8 | 96 | 16.2 | 16.3 | 0.69 | 0.69 | 0.28 | 0.43 |
| straight | <=0.4 * | 3 | 25.5 | 25.5 | 0.63 | 1.00 | 0.10 | 0.02 |
| straight | >1.3 | 43 | 17.7 | 19.6 | 0.76 | 0.53 | 0.30 | 0.21 |
| straight | all-in | 39 | 61.9 | 64.6 | 0.81 | 0.63 | 0.25 | 0.67 |
| top pair | 0.4-0.8 | 146 | -3.4 | -9.5 | 0.32 | 0.21 | 0.28 | -0.14 |
| top pair | <=0.4 * | 15 | 49.9 | 49.9 | 0.27 | 0.53 | 0.08 | 0.21 |
| top pair | >1.3 * | 10 | -3.5 | -24.6 | 0.28 | 0.00 | 0.31 | -0.01 |
| top pair | all-in | 41 | -0.8 | -17.8 | 0.43 | 0.22 | 0.25 | -0.01 |
| trips | 0.4-0.8 | 117 | 12.1 | 10.3 | 0.27 | 0.36 | 0.28 | 0.39 |
| trips | <=0.4 * | 5 | 27.2 | 27.2 | 0.62 | 0.80 | 0.06 | 0.04 |
| trips | >1.3 * | 9 | 13.6 | -3.5 | 0.25 | 0.22 | 0.31 | 0.03 |
| trips | all-in | 44 | 44.4 | 54.2 | 0.62 | 0.57 | 0.26 | 0.54 |
| two pair | 0.4-0.8 | 753 | 0.8 | -1.1 | 0.20 | 0.27 | 0.28 | 0.17 |
| two pair | 0.8-1.3 * | 1 | 0.0 | -3.0 | 0.00 | 0.00 | 0.33 | 0.00 |
| two pair | <=0.4 | 51 | 32.3 | 32.9 | 0.27 | 0.76 | 0.10 | 0.46 |
| two pair | >1.3 | 41 | 1.9 | -10.1 | 0.28 | 0.22 | 0.29 | 0.02 |
| two pair | all-in | 148 | 0.4 | -21.1 | 0.40 | 0.23 | 0.26 | 0.02 |

**Cross: made hand x own bet raised**

| cell | n | mean net BB | mean net if call BB | bot est | exact eq | req | total net BB/100 h |
|---|---|---|---|---|---|---|---|
| flush | bet | 96 | 25.2 | 26.1 | 0.63 | 0.58 | 0.25 | 0.67 |
| flush | raised own bet | 36 | 36.7 | 36.0 | 0.64 | 0.53 | 0.30 | 0.37 |
| full house+ | bet | 90 | 50.2 | 49.3 | 0.75 | 0.72 | 0.26 | 1.25 |
| full house+ | raised own bet | 42 | 38.0 | 19.1 | 0.55 | 0.36 | 0.27 | 0.44 |
| high card | bet | 1740 | 0.1 | -3.8 | 0.01 | 0.08 | 0.28 | 0.03 |
| high card | raised own bet | 96 | 0.0 | -14.8 | 0.00 | 0.03 | 0.32 | 0.00 |
| overpair | bet * | 13 | 25.3 | 20.7 | 0.45 | 0.46 | 0.25 | 0.09 |
| pair below top | bet | 934 | -1.5 | -6.5 | 0.12 | 0.20 | 0.28 | -0.40 |
| pair below top | raised own bet | 22 | -1.3 | -18.4 | 0.05 | 0.18 | 0.31 | -0.01 |
| straight | bet | 124 | 30.3 | 30.4 | 0.71 | 0.71 | 0.27 | 1.04 |
| straight | raised own bet | 57 | 18.3 | 21.8 | 0.77 | 0.52 | 0.30 | 0.29 |
| top pair | bet | 192 | 1.7 | -3.7 | 0.34 | 0.24 | 0.26 | 0.09 |
| top pair | raised own bet | 20 | -6.5 | -45.3 | 0.28 | 0.00 | 0.28 | -0.04 |
| trips | bet | 153 | 21.0 | 22.7 | 0.35 | 0.43 | 0.27 | 0.89 |
| trips | raised own bet | 22 | 19.0 | 10.6 | 0.52 | 0.34 | 0.29 | 0.12 |
| two pair | bet | 906 | 2.4 | -0.8 | 0.23 | 0.29 | 0.27 | 0.60 |
| two pair | raised own bet | 88 | 2.7 | -22.1 | 0.35 | 0.20 | 0.27 | 0.07 |

**Worst cells among calls** (n >= 20, crosses of made hand with bet size, own-raise flag, table size, bettor type; ranked by total net per 100 hands; BB/100 is the cell's contribution)

| cell | n | BB/100 | mean net BB | bot est | exact eq | req |
|---|---|---|---|---|---|---|
| CALL: pair below top | bet | 152 | -0.40 | -9.4 | 0.37 | 0.19 | 0.26 |
| CALL: pair below top | heads-up | 145 | -0.39 | -9.6 | 0.37 | 0.19 | 0.26 |
| CALL: pair below top | 0.4-0.8 | 119 | -0.38 | -11.6 | 0.40 | 0.13 | 0.28 |
| CALL: pair below top | neutral | 40 | -0.17 | -15.2 | 0.40 | 0.10 | 0.28 |
| CALL: pair below top | aggressive | 40 | -0.14 | -12.5 | 0.40 | 0.17 | 0.27 |
| CALL: top pair | 0.4-0.8 | 78 | -0.14 | -6.3 | 0.47 | 0.26 | 0.28 |

### Hero bets (step 3)
Hero river bets (first to act or checked to): 7737 (house 7169, ref 568). Net = chips won or lost from the bet on, BB; 'if check' = exact payout had the hero checked and all players checked through.

**By line**

| cell | n | mean net BB | mean net if check BB | bot est | exact eq | called | raised | mean net when raised BB |
|---|---|---|---|---|---|---|---|---|
| L1792 strong value | 3404 | 38.1 | 28.9 | 0.89 | 0.89 | 49% | 5% | 9.4 |
| L1798 thin value | 1639 | 14.7 | 16.3 | 0.68 | 0.61 | 62% | 7% | -13.0 |
| L1821 bluff | 2694 | 1.4 | 1.0 | 0.06 | 0.09 | 52% | 5% | -4.6 |

**By bet size / pot**

| cell | n | mean net BB | mean net if check BB | bot est | exact eq | called | raised | mean net when raised BB |
|---|---|---|---|---|---|---|---|---|
| <=0.4 | 212 | 104.8 | 99.0 | 0.81 | 0.65 | 57% | 2% | 108.5 |
| 0.4-0.8 | 4412 | 8.8 | 8.5 | 0.31 | 0.31 | 56% | 5% | -7.4 |
| 0.8-1.3 | 3113 | 31.1 | 22.2 | 0.89 | 0.90 | 48% | 6% | 6.1 |

**By made hand**

| cell | n | mean net BB | mean net if check BB | bot est | exact eq | called | raised | mean net when raised BB |
|---|---|---|---|---|---|---|---|---|
| high card | 2441 | 1.0 | 0.5 | 0.06 | 0.08 | 53% | 4% | -3.8 |
| pair below top | 404 | 5.4 | 9.0 | 0.52 | 0.44 | 60% | 6% | -11.6 |
| top pair | 581 | 20.6 | 18.9 | 0.75 | 0.72 | 55% | 4% | -22.5 |
| overpair | 25 | 101.7 | 79.0 | 0.79 | 1.00 | 60% | 0% | - |
| two pair | 1897 | 24.5 | 21.8 | 0.73 | 0.68 | 57% | 6% | -14.0 |
| trips | 577 | 49.1 | 34.8 | 0.84 | 0.85 | 62% | 5% | -0.8 |
| straight | 850 | 23.6 | 18.1 | 0.91 | 0.94 | 36% | 8% | 9.0 |
| flush | 573 | 33.3 | 23.5 | 0.87 | 0.95 | 48% | 6% | 27.7 |
| full house+ | 389 | 62.9 | 49.7 | 0.92 | 0.90 | 41% | 12% | 15.8 |

**By responding opponent type**

| cell | n | mean net BB | mean net if check BB | bot est | exact eq | called | raised | mean net when raised BB |
|---|---|---|---|---|---|---|---|---|
| aggressive | 1524 | 20.8 | 16.3 | 0.57 | 0.57 | 59% | 4% | -16.5 |
| loose | 2056 | 19.5 | 14.9 | 0.55 | 0.57 | 56% | 6% | 0.0 |
| neutral | 1813 | 19.2 | 14.7 | 0.53 | 0.55 | 53% | 5% | -1.2 |
| none | 373 | 70.5 | 70.1 | 0.79 | 0.66 | 0% | 0% | - |
| ref:aggressor | 61 | 34.5 | 24.4 | 0.56 | 0.60 | 30% | 70% | 37.8 |
| ref:mathematician | 215 | 1.7 | 1.9 | 0.55 | 0.51 | 63% | 0% | - |
| ref:ref_bot_2 | 236 | 2.5 | 2.6 | 0.54 | 0.56 | 61% | 0% | - |
| ref:shark * | 3 | 12.3 | 4.2 | 0.43 | 0.33 | 0% | 0% | - |
| ref:template * | 1 | 0.0 | 0.0 | 0.78 | 0.00 | 0% | 0% | - |
| tight | 1455 | 14.9 | 11.7 | 0.53 | 0.50 | 51% | 7% | -6.8 |

Raised after the hero's bet: 421 of 7737 (5.4%); mean net from the bet when raised -0.6 BB (call 153, fold 229 of them), when not raised 21.6 BB.

### Rules (step 2)
Value = change in hero BB per 100 nominal hands if the rule had been applied to every river decision it touches (first firing decision per hand; the rest of the hand and all later hands unchanged; fold = 0 from that point; call/check counterfactuals exact from the cards under 'all live players match the bet / check through'). 95% CI bootstrap over seeds. n = hands touched.

| rule | house | n | ref | n |
|---|---|---|---|---|
| R1 never raise a river bet with < straight (call) | 0.00 [0.00, 0.00] | 0 | 0.00 [0.00, 0.00] | 0 |
| R1b never bet river with < straight (check through) | -4.90 [-5.95, -3.84] | 5496 | 0.20 [-0.40, 0.82] | 429 |
| R2 fold to bet >= 0.8 pot with one pair or worse | 0.22 [0.06, 0.39] | 17 | 0.00 [0.00, 0.00] | 0 |
| R3 fold to raise of own bet with < two pair | 0.05 [0.01, 0.11] | 4 | 0.00 [0.00, 0.00] | 0 |
| R4 = R1+R2+R3 | 0.22 [0.06, 0.39] | 17 | 0.00 [0.00, 0.00] | 0 |
| R4b = R4 + R1b | -4.74 [-5.76, -3.68] | 5509 | 0.20 [-0.40, 0.82] | 429 |

**R5**: best single cut chosen on seeds 1-12 (pooled house+ref, >= 40 hands touched; 432 candidate cuts searched, so the train number is optimistic): *check instead of betting the river with made hand <= trips, table any, line L1798*.

| R5 | house | n | ref | n |
|---|---|---|---|---|
| chosen-on seeds 1-12 (train) | 1.48 [0.82, 2.17] | 631 | -0.07 [-0.19, 0.04] | 51 |
| evaluated on seeds 13-25 (test) | 0.60 [0.01, 1.20] | 674 | -0.25 [-1.13, 0.66] | 67 |

### Opponent frequencies and range test (step 4)
River behaviour by opponent type (900 matches, house and reference bots; hero decisions excluded). 'open' = the opponent could bet (checked to or first to act); 'facing' = a bet or raise was in front of it.

| type | open decisions | bet freq | facing decisions | raise freq | hero eq when called by it (n) | hero eq when facing its bet (n) |
|---|---|---|---|---|---|---|
| aggressive | 12557 | 28.3% | 4474 | 5.5% | 0.54 (935) | 0.22 (1091) |
| loose | 16219 | 24.3% | 5671 | 7.6% | 0.53 (1195) | 0.20 (1175) |
| neutral | 12892 | 25.9% | 4548 | 6.9% | 0.51 (1002) | 0.20 (1182) |
| ref:aggressor | 925 | 67.4% | 88 | 72.7% | 0.61 (18) | 0.64 (198) |
| ref:mathematician | 6516 | 0.0% | 389 | 0.0% | 0.30 (139) | - |
| ref:ref_bot_2 | 10040 | 0.0% | 793 | 0.0% | 0.34 (148) | - |
| ref:shark | 3313 | 15.4% | 93 | 0.0% | - | 0.00 (11) |
| ref:template | 756 | 0.1% | 49 | 0.0% | - | - |
| tight | 10618 | 23.2% | 3481 | 7.9% | 0.47 (773) | 0.18 (974) |

**Frequency-range test.** The opponent's range is its top X% of 2-card hands on this exact board (X = its river bet frequency when the hero faces a first bet, its raise frequency when the hero faces a raise of its own bet); hero equity vs that range is compared with the pot odds.

| set | n | mean X | bot's estimate | equity vs top-X% range | exact eq vs actual hand | pot-odds req | range eq < req (would fold) | exact eq < req |
|---|---|---|---|---|---|---|---|---|
| river calls in the fatal 'called too light' hands | 180 | 0.22 | 0.55 | 0.22 | 0.00 | 0.24 | 62% | 100% |
| all hero river calls | 1156 | 0.28 | 0.58 | 0.39 | 0.47 | 0.25 | 44% | 50% |
| all hero river folds | 3475 | 0.25 | 0.04 | 0.02 | 0.13 | 0.29 | 97% | 85% |

**Policy value** (river decisions facing a bet; change in hero BB per 100 nominal hands vs what the bot did; later hands unchanged; n = decisions changed)

| policy | house | n | ref | n |
|---|---|---|---|---|
| call iff equity vs top-X% range >= pot odds | 1.30 [0.40, 2.21] | 564 | 0.17 [-0.36, 0.70] | 39 |
| same, range = top 2X% | -0.40 [-1.14, 0.36] | 734 | 0.21 [-0.43, 0.79] | 48 |
| oracle: call iff exact equity vs the actual hand >= pot odds (upper bound, not usable) | 7.73 [7.01, 8.45] | 1029 | 1.27 [0.76, 1.84] | 63 |
