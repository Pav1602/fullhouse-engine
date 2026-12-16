Matches 324 (ghost 144, house 180); hero busts 69 (21.3%); fatal hands 194 (busts 69); no crossing decision 5

**By class (crossing decision: street, own bet / call / raise over a bet)**

| class | fatal /100 matches | busts /100 matches | share of busts | mean S0 BB | mean true eq | mean bot eq (n) | mean eq needed (price) | share eq<needed |
|---|---|---|---|---|---|---|---|---|
| preflop raise | 9.6 | 5.6 | 26% | 54 | 0.33 | 0.43 (2) | 0.53 | 0.81 |
| turn bet | 14.8 | 4.0 | 19% | 104 | 0.16 | 0.69 (48) | 0.32 | 0.85 |
| flop bet | 6.8 | 4.0 | 19% | 78 | 0.29 | 0.67 (22) | 0.31 | 0.73 |
| flop call | 4.9 | 2.5 | 12% | 103 | 0.28 | 0.65 (16) | 0.32 | 0.75 |
| turn call | 8.0 | 1.9 | 9% | 137 | 0.13 | 0.58 (26) | 0.30 | 0.88 |
| flop raise | 3.4 | 1.5 | 7% | 171 | 0.40 | 0.84 (11) | 0.44 | 0.64 |
| turn raise | 2.5 | 0.6 | 3% | 167 | 0.12 | 0.84 (8) | 0.46 | 0.88 |
| no_decision | 1.5 | 0.6 | 3% | 1 | - | - (0) | - | - |
| river bet | 4.6 | 0.3 | 1% | 118 | 0.07 | 0.82 (15) | 0.32 | 0.93 |
| preflop call | 0.3 | 0.3 | 1% | 43 | 0.52 | - (0) | 0.26 | 0.00 |
| river call | 3.4 | 0.0 | 0% | 134 | 0.00 | 0.63 (11) | 0.32 | 1.00 |

**By decision type**

| class | fatal /100 matches | busts /100 matches | share of busts | mean S0 BB | mean true eq | mean bot eq (n) | mean eq needed (price) | share eq<needed |
|---|---|---|---|---|---|---|---|---|
| bet | 26.2 | 8.3 | 39% | 99 | 0.18 | 0.71 (85) | 0.32 | 0.84 |
| raise | 15.4 | 7.7 | 36% | 98 | 0.31 | 0.80 (21) | 0.50 | 0.78 |
| call | 16.7 | 4.6 | 22% | 124 | 0.16 | 0.61 (53) | 0.31 | 0.85 |
| none | 1.5 | 0.6 | 3% | 1 | - | - (0) | - | - |

**Class x stack depth**

| class | fatal /100 matches | busts /100 matches | share of busts | mean S0 BB | mean true eq | mean bot eq (n) | mean eq needed (price) | share eq<needed |
|---|---|---|---|---|---|---|---|---|
| deep >=20BB turn bet | 14.8 | 4.0 | 19% | 104 | 0.16 | 0.69 (48) | 0.32 | 0.85 |
| deep >=20BB flop bet | 6.5 | 3.7 | 17% | 80 | 0.30 | 0.68 (21) | 0.32 | 0.71 |
| short <20BB preflop raise | 5.2 | 2.8 | 13% | 6 | 0.26 | 0.43 (2) | 0.57 | 1.00 |
| deep >=20BB preflop raise | 4.3 | 2.8 | 13% | 112 | 0.41 | - (0) | 0.48 | 0.57 |
| deep >=20BB flop call | 4.9 | 2.5 | 12% | 103 | 0.28 | 0.65 (16) | 0.32 | 0.75 |
| deep >=20BB turn call | 8.0 | 1.9 | 9% | 137 | 0.13 | 0.58 (26) | 0.30 | 0.88 |
| deep >=20BB flop raise | 3.4 | 1.5 | 7% | 171 | 0.40 | 0.84 (11) | 0.44 | 0.64 |
| deep >=20BB turn raise | 2.5 | 0.6 | 3% | 167 | 0.12 | 0.84 (8) | 0.46 | 0.88 |
| short <20BB no_decision | 1.5 | 0.6 | 3% | 1 | - | - (0) | - | - |
| deep >=20BB river bet | 4.6 | 0.3 | 1% | 118 | 0.07 | 0.82 (15) | 0.32 | 0.93 |
| deep >=20BB preflop call | 0.3 | 0.3 | 1% | 43 | 0.52 | - (0) | 0.26 | 0.00 |
| short <20BB flop bet | 0.3 | 0.3 | 1% | 15 | 0.21 | 0.51 (1) | 0.27 | 1.00 |
| deep >=20BB river call | 3.4 | 0.0 | 0% | 134 | 0.00 | 0.63 (11) | 0.32 | 1.00 |

**By module / base line**

| class | fatal /100 matches | busts /100 matches | share of busts | mean S0 BB | mean true eq | mean bot eq (n) | mean eq needed (price) | share eq<needed |
|---|---|---|---|---|---|---|---|---|
| L5687 decide_postflop | 20.4 | 7.7 | 36% | 98 | 0.20 | 0.70 (66) | 0.32 | 0.82 |
| L5807 decide_postflop | 13.0 | 4.3 | 20% | 124 | 0.19 | 0.61 (42) | 0.31 | 0.83 |
| L5801 decide_postflop | 5.9 | 2.2 | 10% | 169 | 0.28 | 0.84 (19) | 0.45 | 0.74 |
| L5128 decide_preflop_6max | 1.9 | 1.2 | 6% | 2 | 0.30 | - (0) | 0.83 | 1.00 |
| L5291 decide_preflop_6max | 1.5 | 1.2 | 6% | 105 | 0.27 | - (0) | 0.43 | 0.60 |
| L5411 decide_preflop_hu | 0.9 | 0.9 | 4% | 101 | 0.52 | - (0) | 0.47 | 0.67 |
| ev_rr4 | 0.9 | 0.9 | 4% | 26 | 0.26 | - (0) | 0.45 | 1.00 |
| ev_steal | 1.5 | 0.6 | 3% | 5 | 0.20 | - (0) | 0.44 | 1.00 |
| none | 1.5 | 0.6 | 3% | 1 | - | - (0) | - | - |
| L5576 decide_river | 4.6 | 0.3 | 1% | 118 | 0.07 | 0.82 (15) | 0.32 | 0.93 |
| ev_reraise | 1.2 | 0.3 | 1% | 8 | 0.23 | 0.43 (2) | 0.41 | 1.00 |
| L5711 decide_postflop | 0.9 | 0.3 | 1% | 43 | 0.14 | 0.40 (3) | 0.27 | 1.00 |
| L5502 decide_preflop_hu | 0.9 | 0.3 | 1% | 170 | 0.54 | - (0) | 0.52 | 0.33 |
| L5171 decide_preflop_6max | 0.6 | 0.3 | 1% | 30 | 0.38 | - (0) | 0.46 | 0.50 |
| L5740 decide_postflop | 0.3 | 0.0 | 0% | 76 | 0.72 | 0.48 (1) | 0.22 | 0.00 |
| L5564 decide_river | 3.4 | 0.0 | 0% | 134 | 0.00 | 0.63 (11) | 0.32 | 1.00 |
| L5514 decide_preflop_hu | 0.3 | 0.0 | 0% | 162 | 0.82 | - (0) | 0.54 | 0.00 |

**Family x type**

| class | fatal /100 matches | busts /100 matches | share of busts | mean S0 BB | mean true eq | mean bot eq (n) | mean eq needed (price) | share eq<needed |
|---|---|---|---|---|---|---|---|---|
| house bet | 16.4 | 5.9 | 28% | 100 | 0.19 | 0.69 (53) | 0.32 | 0.83 |
| ghost raise | 6.5 | 4.0 | 19% | 97 | 0.33 | 0.79 (10) | 0.43 | 0.76 |
| house call | 10.5 | 3.7 | 17% | 121 | 0.12 | 0.61 (34) | 0.32 | 0.91 |
| house raise | 9.0 | 3.7 | 17% | 98 | 0.30 | 0.81 (11) | 0.55 | 0.79 |
| ghost bet | 9.9 | 2.5 | 12% | 98 | 0.16 | 0.73 (32) | 0.31 | 0.84 |
| ghost call | 6.2 | 0.9 | 4% | 130 | 0.22 | 0.62 (19) | 0.30 | 0.75 |
| none | 1.5 | 0.6 | 3% | 1 | - | - (0) | - | - |