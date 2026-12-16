### 1. Level and bust rate (96 matches, seeds 401-416)

| run | matches | level BB/100 [95% over seeds] | bust rate [95%] | mean BB/100 when surviving |
|---|---|---|---|---|
| this run (debug build, subprocess) | 96 | +6.4 [-3.9, +17.2] | 0.667 [0.573, 0.771] | +69.3 |
| container, seeds 101-124 | 144 | +14.4 [+5.3, +23.1] | 0.625 | about +80 |

Matches with a hero or any-seat error: 0.

Busts 64 (matches with a bust: 64), fatal hands (bust or loss >= half the hand-start stack) 139, big wins (gain >= half) 113.

### 2a. Busts by crossing-decision class (n=64)

| class | n | share | own eq (n) | true eq | needed eq | true<needed |
|---|---|---|---|---|---|---|
| preflop raise | 17 | 27% | - (0) | 0.42 | 0.51 | 71% |
| flop call | 10 | 16% | 0.62 (10) | 0.12 | 0.29 | 100% |
| no crossing decision | 9 | 14% | - (0) | - | - | nan% |
| turn call | 8 | 12% | 0.53 (8) | 0.17 | 0.29 | 88% |
| flop bet | 8 | 12% | 0.66 (8) | 0.35 | 0.31 | 62% |
| turn bet | 7 | 11% | 0.68 (7) | 0.11 | 0.31 | 100% |
| turn raise | 2 | 3% | 0.80 (2) | 0.48 | 0.41 | 50% |
| river bet | 1 | 2% | 0.71 (1) | 0.00 | 0.25 | 100% |
| flop raise | 1 | 2% | 0.88 (1) | 0.05 | 0.41 | 100% |
| river call | 1 | 2% | 0.29 (1) | 0.00 | 0.10 | 100% |
| paired subset (own eq present) | 38 | | 0.63 | 0.19 | | |

### 2b. All fatal hands (n=139)

| class | n | share | own eq (n) | true eq | needed eq | true<needed |
|---|---|---|---|---|---|---|
| preflop raise | 39 | 28% | 0.43 (3) | 0.36 | 0.47 | 85% |
| no crossing decision | 25 | 18% | - (0) | - | - | nan% |
| turn call | 16 | 12% | 0.54 (16) | 0.11 | 0.29 | 94% |
| turn bet | 15 | 11% | 0.67 (15) | 0.22 | 0.31 | 87% |
| flop bet | 14 | 10% | 0.62 (14) | 0.25 | 0.31 | 79% |
| flop call | 10 | 7% | 0.62 (10) | 0.12 | 0.29 | 100% |
| river call | 6 | 4% | 0.50 (6) | 0.00 | 0.28 | 100% |
| flop raise | 5 | 4% | 0.84 (5) | 0.11 | 0.41 | 100% |
| turn raise | 5 | 4% | 0.84 (5) | 0.64 | 0.42 | 20% |
| river bet | 3 | 2% | 0.80 (3) | 0.00 | 0.29 | 100% |
| preflop call | 1 | 1% | - (0) | 0.28 | 0.27 | 0% |
| paired subset (own eq present) | 77 | | 0.63 | 0.18 | | |

**Made-hand class at the decision (busts)**

| value | n | share | own eq (n) | true eq |
|---|---|---|---|---|
| top pair | 10 | 16% | 0.66 (10) | 0.23 |
| two pair | 9 | 14% | 0.72 (9) | 0.28 |
| None | 9 | 14% | - (0) | - |
| AQ/AJ/ATs/Axs | 4 | 6% | - (0) | 0.46 |
| second pair | 4 | 6% | 0.57 (4) | 0.09 |
| straight | 3 | 5% | 0.65 (3) | 0.21 |
| underpair | 3 | 5% | 0.63 (3) | 0.15 |
| low pair | 3 | 5% | 0.50 (3) | 0.14 |
| pair QQ+ | 3 | 5% | - (0) | 0.70 |
| broadway | 3 | 5% | - (0) | 0.39 |
| nothing (board pair) | 2 | 3% | 0.49 (2) | 0.08 |
| AK | 2 | 3% | - (0) | 0.29 |
| other | 2 | 3% | - (0) | 0.31 |
| pair 88-JJ | 2 | 3% | - (0) | 0.18 |
| overpair | 1 | 2% | 0.72 (1) | 0.13 |
| draw | 1 | 2% | 0.55 (1) | 0.05 |
| pair 22-77 | 1 | 2% | - (0) | 0.37 |
| trips | 1 | 2% | 0.71 (1) | 0.00 |
| nothing | 1 | 2% | 0.26 (1) | 0.01 |

**Facing (busts)**

| value | n | share | own eq (n) | true eq |
|---|---|---|---|---|
| post: no bet | 16 | 25% | 0.67 (16) | 0.22 |
| post: vs <=1 pot | 14 | 22% | 0.57 (14) | 0.08 |
| None | 9 | 14% | - (0) | - |
| pre: unopened/limp | 9 | 14% | - (0) | 0.39 |
| post: vs <=1/2 pot | 7 | 11% | 0.66 (7) | 0.33 |
| pre: vs shove | 4 | 6% | - (0) | 0.26 |
| pre: vs 3bet+ (>4bb) | 2 | 3% | - (0) | 0.76 |
| pre: vs open (<=4bb) | 2 | 3% | - (0) | 0.49 |
| post: vs >1 pot | 1 | 2% | 0.60 (1) | 0.08 |

**Hero stack at hand start (BB) (busts)**

| value | n | share | own eq (n) | true eq |
|---|---|---|---|---|
| <=10 | 19 | 30% | 0.29 (1) | 0.39 |
| 40-100 | 17 | 27% | 0.65 (14) | 0.24 |
| >100 | 15 | 23% | 0.68 (12) | 0.16 |
| 20-40 | 8 | 12% | 0.61 (7) | 0.31 |
| 10-20 | 5 | 8% | 0.53 (4) | 0.26 |

**Opponents live at the decision (busts)**

| value | n | share | own eq (n) | true eq |
|---|---|---|---|---|
| 1 | 37 | 58% | 0.63 (32) | 0.24 |
| 2 | 11 | 17% | 0.61 (5) | 0.30 |
| None | 9 | 14% | - (0) | - |
| 3 | 7 | 11% | 0.66 (1) | 0.28 |

**Preflop rung fired in the hand (busts)**

| value | n | share | own eq (n) | true eq |
|---|---|---|---|---|
| none | 49 | 77% | 0.66 (24) | 0.28 |
| ev | 8 | 12% | 0.59 (8) | 0.12 |
| evs | 6 | 9% | 0.52 (5) | 0.21 |
| ev4 | 1 | 2% | 0.79 (1) | 0.82 |

**Opponent taking the bust pot (busts)**: t06_equity 15, t01_theory 12, t03_rebuild 8, t08_tables 8, t09_pressure 7, t11_weekend_a 5, t12_weekend_b 5, t05_antiaggro 4

Same over all fatal hands: t06_equity 33, t01_theory 29, t03_rebuild 21, t08_tables 17, t09_pressure 12, t05_antiaggro 10, t11_weekend_a 9, t12_weekend_b 8

### 3a. Ten most common bust patterns (fine classes)

| # | street | action | made hand | facing | n | share | own eq (n) | true eq | needed |
|---|---|---|---|---|---|---|---|---|---|
| 1 | turn | bet | two pair | post: no bet | 3 | 5% | 0.72 (3) | 0.06 | 0.29 |
| 2 | flop | call | top pair | post: vs <=1 pot | 3 | 5% | 0.59 (3) | 0.10 | 0.29 |
| 3 | flop | bet | top pair | post: no bet | 3 | 5% | 0.72 (3) | 0.36 | 0.32 |
| 4 | preflop | raise | broadway | pre: unopened/limp | 3 | 5% | - (0) | 0.39 | 0.43 |
| 5 | preflop | raise | AQ/AJ/ATs/Axs | pre: vs shove | 2 | 3% | - (0) | 0.34 | 0.50 |
| 6 | turn | call | second pair | post: vs <=1 pot | 2 | 3% | 0.51 (2) | 0.06 | 0.31 |
| 7 | flop | call | two pair | post: vs <=1 pot | 2 | 3% | 0.67 (2) | 0.12 | 0.29 |
| 8 | preflop | raise | pair QQ+ | pre: vs 3bet+ (>4bb) | 2 | 3% | - (0) | 0.76 | 0.42 |
| 9 | flop | bet | two pair | post: no bet | 2 | 3% | 0.72 (2) | 0.48 | 0.32 |
| 10 | turn | bet | top pair | post: no bet | 2 | 3% | 0.68 (2) | 0.07 | 0.32 |

### 3a2. Ten most common bust patterns (coarse classes; used for the examples)

| # | street | action | made hand | facing | n | share | own eq (n) | true eq | needed |
|---|---|---|---|---|---|---|---|---|---|
| 1 | preflop | raise | pre other (22-77,broadway,suited conn,junk) | pre unopened/limp | 6 | 9% | - (0) | 0.36 | 0.52 |
| 2 | preflop | raise | pre strong (88-JJ,AQ/AJ/ATs/Axs) | pre vs raise/shove | 5 | 8% | - (0) | 0.33 | 0.49 |
| 3 | turn | bet | two pair | post no bet | 3 | 5% | 0.72 (3) | 0.06 | 0.29 |
| 4 | turn | call | weak pair (second/low/under) | post vs bet >1/2 pot | 3 | 5% | 0.51 (3) | 0.08 | 0.32 |
| 5 | flop | call | top pair/overpair | post vs bet >1/2 pot | 3 | 5% | 0.59 (3) | 0.10 | 0.29 |
| 6 | flop | call | weak pair (second/low/under) | post vs bet >1/2 pot | 3 | 5% | 0.61 (3) | 0.12 | 0.33 |
| 7 | preflop | raise | pre premium (QQ+,AK) | pre vs raise/shove | 3 | 5% | - (0) | 0.63 | 0.43 |
| 8 | flop | bet | top pair/overpair | post no bet | 3 | 5% | 0.72 (3) | 0.36 | 0.32 |
| 9 | turn | call | air/draw | post vs bet >1/2 pot | 2 | 3% | 0.51 (2) | 0.02 | 0.29 |
| 10 | turn | bet | weak pair (second/low/under) | post no bet | 2 | 3% | 0.61 (2) | 0.21 | 0.32 |

### 3b. Same over all fatal hands (coarse)

| # | street | action | made hand | facing | n | share | own eq (n) | true eq | needed |
|---|---|---|---|---|---|---|---|---|---|
| 1 | preflop | raise | pre other (22-77,broadway,suited conn,junk) | pre unopened/limp | 16 | 12% | - (0) | 0.33 | 0.46 |
| 2 | preflop | raise | pre strong (88-JJ,AQ/AJ/ATs/Axs) | pre vs raise/shove | 8 | 6% | - (0) | 0.33 | 0.48 |
| 3 | turn | bet | two pair | post no bet | 7 | 5% | 0.70 (7) | 0.30 | 0.31 |
| 4 | turn | call | weak pair (second/low/under) | post vs bet >1/2 pot | 6 | 4% | 0.50 (6) | 0.05 | 0.31 |
| 5 | preflop | raise | pre other (22-77,broadway,suited conn,junk) | pre vs raise/shove | 5 | 4% | 0.43 (3) | 0.24 | 0.41 |
| 6 | flop | bet | top pair/overpair | post no bet | 5 | 4% | 0.73 (5) | 0.23 | 0.32 |
| 7 | turn | bet | top pair/overpair | post no bet | 4 | 3% | 0.67 (4) | 0.11 | 0.32 |
| 8 | turn | call | top pair/overpair | post vs bet >1/2 pot | 4 | 3% | 0.58 (4) | 0.06 | 0.29 |
| 9 | river | call | weak pair (second/low/under) | post vs bet >1/2 pot | 4 | 3% | 0.52 (4) | 0.00 | 0.31 |
| 10 | flop | bet | weak pair (second/low/under) | post no bet | 4 | 3% | 0.56 (4) | 0.15 | 0.31 |

### 3c. Busts whose pot t06_equity won (coarse)

| # | street | action | made hand | facing | n | share | own eq (n) | true eq | needed |
|---|---|---|---|---|---|---|---|---|---|
| 1 | preflop | raise | pre strong (88-JJ,AQ/AJ/ATs/Axs) | pre vs raise/shove | 3 | 20% | - (0) | 0.29 | 0.51 |
| 2 | preflop | raise | pre premium (QQ+,AK) | pre vs raise/shove | 3 | 20% | - (0) | 0.63 | 0.43 |
| 3 | preflop | raise | pre other (22-77,broadway,suited conn,junk) | pre unopened/limp | 2 | 13% | - (0) | 0.48 | 0.71 |
| 4 | flop | bet | top pair/overpair | post no bet | 2 | 13% | 0.72 (2) | 0.50 | 0.32 |
| 5 | turn | bet | weak pair (second/low/under) | post no bet | 1 | 7% | 0.63 (1) | 0.23 | 0.32 |
| 6 | flop | call | weak pair (second/low/under) | post vs bet >1/2 pot | 1 | 7% | 0.67 (1) | 0.18 | 0.33 |
| 7 | preflop | raise | pre strong (88-JJ,AQ/AJ/ATs/Axs) | pre unopened/limp | 1 | 7% | - (0) | 0.56 | 1.00 |
| 8 | turn | raise | two pair | post vs bet <=1/2 pot | 1 | 7% | 0.79 (1) | 0.89 | 0.39 |

### 3c. Busts whose pot t01_theory won (coarse)

| # | street | action | made hand | facing | n | share | own eq (n) | true eq | needed |
|---|---|---|---|---|---|---|---|---|---|
| 1 | turn | bet | top pair/overpair | post no bet | 2 | 17% | 0.68 (2) | 0.07 | 0.32 |
| 2 | flop | call | air/draw | post vs bet <=1/2 pot | 1 | 8% | 0.52 (1) | 0.16 | 0.20 |
| 3 | turn | call | weak pair (second/low/under) | post vs bet <=1/2 pot | 1 | 8% | 0.41 (1) | 0.11 | 0.25 |
| 4 | flop | call | top pair/overpair | post vs bet >1/2 pot | 1 | 8% | 0.51 (1) | 0.16 | 0.29 |
| 5 | turn | bet | weak pair (second/low/under) | post no bet | 1 | 8% | 0.58 (1) | 0.19 | 0.32 |
| 6 | preflop | raise | pre other (22-77,broadway,suited conn,junk) | pre unopened/limp | 1 | 8% | - (0) | 0.10 | 0.45 |
| 7 | river | bet | set/trips/straight+ | post no bet | 1 | 8% | 0.71 (1) | 0.00 | 0.25 |
| 8 | turn | call | top pair/overpair | post vs bet <=1/2 pot | 1 | 8% | 0.57 (1) | 0.75 | 0.25 |

### 5. Candidate conditions (coarse made-hand class x facing x depth), crossing decision only

Columns: busts / fatal hands / big wins / other crossing hands whose crossing decision meets the condition. 'cost' = big wins with that crossing / busts avoided. Only conditions covering >= 3 busts; sorted by busts; ratio < 1.5 first.

| condition | busts | fatal | big wins | other hands | wins per bust |
|---|---|---|---|---|---|
| made_c=top pair/overpair | 11 | 22 | 9 | 63 | 0.82 |
| made_c=weak pair (second/low/under) | 10 | 21 | 6 | 56 | 0.60 |
| facing_c=pre unopened/limp | 9 | 22 | 6 | 19 | 0.67 |
| facing_c=pre unopened/limp & depth_c=<=20bb | 9 | 22 | 6 | 19 | 0.67 |
| facing_c=post vs bet <=1/2 pot | 7 | 10 | 10 | 29 | 1.43 |
| made_c=top pair/overpair & depth_c=20-100bb | 7 | 12 | 5 | 31 | 0.71 |
| made_c=pre strong (88-JJ,AQ/AJ/ATs/Axs) | 6 | 12 | 6 | 15 | 1.00 |
| made_c=weak pair (second/low/under) & facing_c=post vs bet >1/2 pot | 6 | 13 | 1 | 4 | 0.17 |
| made_c=weak pair (second/low/under) & depth_c=20-100bb | 6 | 9 | 3 | 31 | 0.50 |
| made_c=pre other (22-77,broadway,suited conn,junk) & facing_c=pre unopened/limp | 6 | 16 | 5 | 18 | 0.83 |
| made_c=pre other (22-77,broadway,suited conn,junk) & facing_c=pre unopened/limp & depth_c=<=20bb | 6 | 16 | 5 | 18 | 0.83 |
| made_c=pre strong (88-JJ,AQ/AJ/ATs/Axs) & facing_c=pre vs raise/shove | 5 | 8 | 5 | 14 | 1.00 |
| made_c=top pair/overpair & facing_c=post no bet | 5 | 9 | 7 | 56 | 1.40 |
| made_c=top pair/overpair & facing_c=post no bet & depth_c=20-100bb | 5 | 7 | 3 | 27 | 0.60 |
| made_c=air/draw | 4 | 5 | 1 | 35 | 0.25 |
| made_c=top pair/overpair & depth_c=>100bb | 4 | 10 | 4 | 29 | 1.00 |
| made_c=top pair/overpair & facing_c=post vs bet >1/2 pot | 4 | 11 | 2 | 4 | 0.50 |
| made_c=weak pair (second/low/under) & facing_c=post vs bet >1/2 pot & depth_c=20-100bb | 4 | 6 | 1 | 1 | 0.25 |

Totals: busts 64 (with a crossing decision 55), fatal 139, big wins 113 (with a crossing decision 109).

**All conditions.** greedy union (each rule adds >= 3 new busts, big wins per bust <= 1): (made_c=top pair/overpair) OR (made_c=weak pair (second/low/under)) OR (facing_c=pre unopened/limp) OR (made_c=pre strong (88-JJ,AQ/AJ/ATs/Axs))

Union: busts 35 of 55, fatal hands 73 of 114, big wins 26 of 109 with a crossing decision, other crossing hands 152 of 389.

**Post-flop, stack above 20 BB only.** greedy union (each rule adds >= 3 new busts, big wins per bust <= 1): (made_c=top pair/overpair) OR (made_c=weak pair (second/low/under)) OR (made_c=air/draw)

Union: busts 25 of 55, fatal hands 48 of 114, big wins 16 of 109 with a crossing decision, other crossing hands 154 of 389.
