# When in a match the features earn their gain: phases by players left

Read-only analysis of stored records; no new matches; only `develop_*` tables and `reference_bots` are read.

Reproduce (about 1 min, 1 process): `.venv/bin/python tools/bench_analysis/phases.py` -> `results/experiments/phases/phases.json`, `phases.md` (the tables below).

## Inputs and pairing
Each arm is paired with the base arm of the same run (or `atlas_base`), match by match on (table, seed, rotation), same lineup and hero seat. Hero = `tag.hero`. The 6 smoke matches (100 hands) of `atlas_steal` are excluded.
| arm | arm run(s) | base run(s) | seeds x 6 rotations | paired | dropped |
|---|---|---|---|---|---|
| P1 | `probe_P1`, `probe_R1` | same runs, arm B | 40 (develop), 20 (reference) | 1200 + 120 | 0 |
| steal | `atlas_steal` | `atlas_base` | 20 | 600 + 120 | 0 |
| atlas_all | `atlas_all` | `atlas_base` | 20 | 600 + 120 | 0 |
| ev11 | `ev11_T1`, `ev11_T2` | same runs, arm B | 20 | 600 + 120 | 0 |

Develop base records are identical across runs on all 1,440 overlapping keys. Reference base differs between `atlas_base` and `probe_R1`/`ev11_T2`: `match_id` is `cmp_t5_*` in atlas runs and `cmp_t0_*` elsewhere, and the seed shim seeds the reference bots' random from it. Reference arms are therefore paired only inside their own run. The reference table is one lineup, 20 seeds: wide intervals, and phases 3 and 2 rarely occur.

## Definitions
Players in the match at hand h = seats with stack above 0 at the start of h (stack = 10,000 + cumulative net before h). Hero hands in phase k = hands where the hero is alive and k players are alive. BB/100 = net chips per hero hand in the phase (BB = 100). Intervals: 95% bootstrap over seeds (2,000 resamples, all tables of a seed together). "-" means no data.

Decomposition (per match, BB). For phase k, mean net per match = p·h·s·rho, with p = share of matches where the hero is alive when phase k begins, h = hero hands per such match, s = mean hero stack at entry, rho = (net per hero hand in phase) / s. Gain in phase k = product(arm) - product(base), split exactly by Shapley (average over all 24 orders of switching p, h, s, rho from base to arm). Parts: (a) rho at 6 players; (b) rho at 5, 4, 3, 2; (c) p, h, s in all phases (arriving more often, staying longer, arriving richer). a + b + c = total exactly (total/4 reproduces the earlier notes: P1 +66, atlas_all +68.2, ev11 +49.5 BB/100). The rate parts share cross terms with stack and arrival; brackets give the range from "exposure at base" to "exposure at arm".

## Findings
- The edge is present at six players: develop, P1 73 BB/100 vs base 2, atlas_all 80 vs 7, ev11 54 vs 7, steal 18 vs 7. It is not a late-game effect ; about the same per hand in each phase (P1 +71, +75, +86, +82, +31 from 6 down to 2).
- Gain by part (develop): most of it lands after the first knock-out, because six-player hands are about 20% of hands at a stack of 10k, while later hands are played with 16k-47k. Part (a) is 16-17% of the total for P1 and atlas_all, 13% for ev11, 12% for steal; (c) is 30-33% for the first three, 13% for steal.
- Arriving: hero still in at the 3-player phase: base 52%, P1 88%, atlas_all 84%, ev11 80%, steal 56%. Knock-outs are not faster (by hand 100, 1.3 opponents out in base, 1.1-1.2 with P1/atlas_all).
- Reference table: P1 and atlas_all lose heavily at six players (-156, -225 BB/100); atlas_all wins +84 to +100 from five players down and totals +15 [-37, 71]; P1 totals -95 [-127, -69]. steal gains only after the first knock-out (a = -8, b = +135). ev11 is flat (-1 [-16, 18]).
- Base: near zero at six players (2-7 BB/100), best heads-up (33); see Item 4.

Limits: a rate per phase pools stack depths, and arms reach phases in different subsets of matches.

## Table 1: per phase, cell = share of hero hands / BB per 100 hero hands [95% CI over seeds] / mean entry stack / hero in at phase start (of matches in which the phase occurs; of all matches)

### develop

| arm | 6 players | 5 | 4 | 3 | 2 |
|---|---|---|---|---|---|
| base-20 (seeds 1-20, = atlas_base = ev11 B) | 20% / 7 [-8,22] / 10.0k / 100% of 100% | 22% / 14 [2,25] / 12.3k / 84% of 98% | 22% / 19 [5,32] / 16.2k / 67% of 96% | 21% / 16 [3,27] / 23.1k / 52% of 86% | 14% / 36 [23,49] / 34.2k / 43% of 56% |
| steal | 20% / 18 [2,34] / 10.0k / 100% of 100% | 20% / 22 [12,33] / 13.0k / 84% of 97% | 23% / 34 [20,46] / 17.1k / 69% of 97% | 20% / 56 [40,76] / 24.9k / 56% of 89% | 17% / 49 [29,70] / 36.0k / 54% of 63% |
| atlas_all | 22% / 80 [67,92] / 10.0k / 100% of 100% | 21% / 99 [89,110] / 17.4k / 89% of 98% | 21% / 120 [108,132] / 26.5k / 83% of 98% | 18% / 129 [122,136] / 36.7k / 84% of 92% | 18% / 72 [61,83] / 47.2k / 86% of 76% |
| ev11 | 19% / 54 [41,66] / 10.0k / 100% of 100% | 19% / 77 [64,88] / 14.8k / 89% of 96% | 22% / 90 [82,100] / 22.1k / 81% of 97% | 22% / 93 [85,104] / 30.5k / 80% of 89% | 18% / 55 [44,63] / 42.5k / 80% of 62% |
| base-40 (P1's B) | 22% / 2 [-9,12] / 10.0k / 100% of 100% | 21% / 18 [8,28] / 12.0k / 83% of 98% | 22% / 18 [9,27] / 16.4k / 66% of 96% | 21% / 16 [5,27] / 23.1k / 53% of 87% | 13% / 33 [22,45] / 33.3k / 44% of 55% |
| P1 | 20% / 73 [65,80] / 10.0k / 100% of 100% | 21% / 92 [85,100] / 16.1k / 93% of 98% | 21% / 104 [98,110] / 24.1k / 89% of 97% | 23% / 98 [93,103] / 33.1k / 88% of 91% | 16% / 64 [57,71] / 44.0k / 89% of 63% |

### reference

| arm | 6 players | 5 | 4 | 3 | 2 |
|---|---|---|---|---|---|
| base-R (= probe_R1 = ev11_T2 B) | 15% / 22 [-14,73] / 10.0k / 100% of 100% | 70% / 23 [17,28] / 14.3k / 76% of 99% | 12% / 11 [-3,21] / 22.0k / 47% of 60% | 3% / 16 [-5,22] / 28.7k / 23% of 36% | - |
| P1 | 14% / -156 [-206,-104] / 10.0k / 100% of 100% | 74% / 2 [-5,9] / 12.2k / 50% of 99% | 12% / 5 [-10,11] / 14.8k / 21% of 74% | 1% / 9 [-7,25] / 22.2k / 6% of 43% | - |
| ev11 | 14% / 14 [-19,57] / 10.0k / 100% of 100% | 68% / 22 [17,28] / 14.0k / 75% of 99% | 16% / 21 [8,42] / 20.4k / 50% of 60% | 3% / 20 [15,23] / 35.0k / 23% of 32% | 0% / 24 [24,24] / 54.4k / 5% of 18% |
| base-A (atlas_base) | 14% / 17 [-17,63] / 10.0k / 100% of 100% | 74% / 20 [16,25] / 13.0k / 80% of 98% | 9% / 17 [4,35] / 22.8k / 42% of 59% | 3% / 10 [-3,20] / 27.4k / 19% of 35% | - |
| steal | 13% / -6 [-51,51] / 10.0k / 100% of 100% | 67% / 79 [73,85] / 13.4k / 73% of 100% | 11% / 94 [79,104] / 38.7k / 59% of 95% | 6% / 72 [47,92] / 44.8k / 57% of 74% | 3% / 69 [65,72] / 50.2k / 50% of 38% |
| atlas_all | 13% / -225 [-286,-168] / 10.0k / 100% of 100% | 62% / 84 [72,93] / 11.4k / 47% of 100% | 13% / 100 [84,125] / 38.2k / 34% of 99% | 7% / 88 [72,113] / 44.4k / 41% of 75% | 5% / 68 [62,72] / 50.0k / 40% of 39% |

## Table 3: windows, BB per 100 hero hands [CI], and opponents knocked out (mean per match)

### develop

| arm | hands 1-100 | 101-200 | 201-400 | out by 100 | out by 200 |
|---|---|---|---|---|---|
| base-20 (seeds 1-20, = atlas_base = ev11 B) | 11 [-2,25] | 21 [10,32] | 20 [10,29] | 1.38 | 2.19 |
| steal | 25 [10,40] | 36 [27,47] | 44 [33,54] | 1.39 | 2.27 |
| atlas_all | 91 [80,102] | 105 [94,115] | 103 [97,109] | 1.13 | 2.17 |
| ev11 | 62 [50,75] | 91 [81,101] | 75 [68,81] | 1.24 | 2.25 |
| base-40 (P1's B) | 7 [-2,15] | 20 [12,27] | 21 [15,28] | 1.31 | 2.11 |
| P1 | 81 [75,86] | 100 [93,107] | 85 [82,88] | 1.12 | 2.11 |

### reference

| arm | hands 1-100 | 101-200 | 201-400 | out by 100 | out by 200 |
|---|---|---|---|---|---|
| base-R (= probe_R1 = ev11_T2 B) | 22 [1,46] | 18 [10,25] | 22 [19,24] | 0.92 | 1.15 |
| P1 | -64 [-96,-35] | -1 [-13,9] | 7 [3,10] | 0.82 | 1.07 |
| ev11 | 17 [-1,36] | 24 [12,36] | 21 [19,23] | 0.91 | 1.15 |
| base-A (atlas_base) | 15 [-4,36] | 19 [11,27] | 22 [19,24] | 0.88 | 1.10 |
| steal | 39 [12,65] | 80 [72,86] | 84 [77,90] | 0.88 | 1.07 |
| atlas_all | -48 [-100,-2] | 91 [81,106] | 92 [85,100] | 0.82 | 1.14 |

## Table 2: gain per match in BB (A minus paired base), Shapley split; 95% CI over seeds; brackets after a and b: range when the rate effect is taken with exposure at base / at arm

| arm | group | paired matches | a: rate at 6 | b: rate at 5..2 | c: arrival, duration, stack | total |
|---|---|---|---|---|---|---|
| P1 | develop | 1200 | 44 [35,54] (40..49) | 132 [117,146] (90..175) | 88 [79,97] | 264 [246,282] |
| P1 | reference | 120 | -61 [-86,-39] (-77..-44) | -32 [-45,-20] (-42..-24) | -2 [-14,13] | -95 [-127,-69] |
| steal | develop | 600 | 6 [3,9] (6..6) | 35 [23,47] (34..36) | 6 [2,10] | 47 [33,61] |
| steal | reference | 120 | -8 [-17,-0] (-9..-8) | 135 [107,161] (132..134) | -2 [-15,10] | 124 [88,158] |
| atlas_all | develop | 600 | 44 [28,59] (37..51) | 144 [123,163] (101..184) | 85 [69,98] | 273 [238,303] |
| atlas_all | reference | 120 | -72 [-96,-49] (-94..-50) | 129 [94,169] (173..91) | -42 [-81,-7] | 15 [-37,71] |
| ev11 | develop | 600 | 26 [14,38] (24..28) | 112 [93,130] (85..140) | 60 [47,71] | 198 [167,224] |
| ev11 | reference | 120 | -3 [-13,6] (-4..-3) | 3 [-5,13] (3..4) | -1 [-8,5] | -1 [-16,18] |

## Item 4: base arm, two players left, hero one of them (all unique base matches)

| group | matches | seeds | hero in heads-up | HU BB/100 [CI] | HU hands per match | HU hands per HU match | holds all chips at end (of HU matches / of all) |
|---|---|---|---|---|---|---|---|
| develop | 1200 | 40 | 24.1% | 33.4 [22.3,44.7] | 34.2 | 142 | 0.17 / 0.043 |
| reference | 120 | 20 | 0.0% | n/a | 0.0 | n/a | n/a / 0.000 |

Base share of hero hands with 3 or fewer players (all unique base matches): develop 34.8%; reference 3.1%

## All probes by phase

Command: `.venv/bin/python tools/bench_analysis/phases.py --probes` (about 1 min; writes `results/experiments/phases/probes.{json,md}`). Pooled develop tables only, each atlas arm (`atlas_<probe>`, 20 seeds x 6 rotations x 5 tables = 600 matches) paired with `atlas_base` on (table, seed, rotation), lineup checked, 0 dropped. Reference table not analysed here.

**Direction only.** Within-phase differences are not paired like-for-like: the two arms enter a phase with different stacks and different surviving opponents, and reach it in different matches. Only the three-part split (and the totals) are paired match by match, with the formula above. Intervals are over seeds.

Firings per 100 hands come from the per-firing `hand_num` in each arm's `probe` list; its length equals the `dbg` counter for every arm except `isolate`, whose list is empty (only a total counter, 2,311 firings; per-phase firings not recorded). `isolate` also shows no change in results in any phase (all differences within 1 BB/100): it fires but almost never changes the outcome. `steal` fires 22 per 100 hands at six players and about 50 short-handed (blinds are posted more often), so part of its short-handed gain is exposure.

- Positive with an interval clear of zero at 3 players: `steal` +41 [23, 62], `steal_all` +35 [18, 53]. At 2 players: `stab` +17 [1, 35] (fires only 0.2 per 100 hands there, so this is probably noise on a single clear interval among 22). No other 2-player difference is clear of zero.
- Lose six-handed, not short-handed: `float` (-11 [-20,-3] at 6, -15 at 5; +3 [-13, 18] at 2) and `barrel` (-18 at 6; -3 [-22, 15] at 2, though -15 [-26,-5] at 3). `raise_bet` loses in every phase (-42 to -24).
- `steal` gains at 6 as well (+11 [5, 17]), so it is not a short-handed-only habit; its larger part is (b).

### Probes: within-phase difference (probe minus base), BB per 100 hero hands [95% CI over seeds], pooled develop tables

| probe | matches | 6 | 5 | 4 | 3 | 2 |
|---|---|---|---|---|---|---|
| steal | 600 | 11 [5,17] | 8 [-4,19] | 15 [3,25] | 41 [23,62] | 13 [-2,27] |
| steal_all | 600 | 9 [-1,18] | 13 [-5,30] | 7 [-7,21] | 35 [18,53] | 5 [-9,20] |
| stab | 600 | -4 [-10,1] | -1 [-10,8] | 1 [-9,10] | 6 [-9,19] | 17 [1,35] |
| squeeze | 600 | 0 [-8,10] | -1 [-15,12] | -7 [-19,4] | 5 [-9,21] | -6 [-20,10] |
| cbet_small | 600 | -2 [-7,3] | -1 [-7,5] | -3 [-11,4] | 5 [-5,15] | 6 [-8,19] |
| cbet_big | 600 | 0 [-6,6] | -4 [-11,2] | -2 [-10,5] | -4 [-11,4] | -1 [-12,9] |
| float | 600 | -11 [-20,-3] | -15 [-26,-5] | -7 [-20,5] | -3 [-19,16] | 3 [-13,18] |
| barrel | 600 | -18 [-25,-11] | -22 [-33,-11] | -16 [-31,-3] | -15 [-26,-5] | -3 [-22,15] |
| raise_bet | 600 | -42 [-52,-32] | -39 [-52,-27] | -35 [-49,-21] | -34 [-54,-12] | -24 [-45,-5] |
| fourbet | 600 | 2 [-3,7] | 6 [-2,15] | 2 [-6,10] | 2 [-12,14] | -1 [-17,14] |
| isolate | 600 | -0 [-0,0] | 0 [-0,1] | -0 [-1,1] | 0 [-0,1] | 1 [-0,1] |

Levels, probe / base BB per 100 hero hands:

| probe | 6 | 5 | 4 | 3 | 2 |
|---|---|---|---|---|---|
| steal | 18 / 7 | 22 / 14 | 34 / 19 | 56 / 16 | 49 / 36 |
| steal_all | 16 / 7 | 27 / 14 | 26 / 19 | 50 / 16 | 41 / 36 |
| stab | 3 / 7 | 13 / 14 | 20 / 19 | 21 / 16 | 53 / 36 |
| squeeze | 7 / 7 | 13 / 14 | 12 / 19 | 21 / 16 | 31 / 36 |
| cbet_small | 5 / 7 | 13 / 14 | 15 / 19 | 20 / 16 | 42 / 36 |
| cbet_big | 7 / 7 | 10 / 14 | 16 / 19 | 12 / 16 | 35 / 36 |
| float | -5 / 7 | -1 / 14 | 12 / 19 | 13 / 16 | 39 / 36 |
| barrel | -12 / 7 | -8 / 14 | 2 / 19 | 0 / 16 | 33 / 36 |
| raise_bet | -35 / 7 | -25 / 14 | -16 / 19 | -18 / 16 | 12 / 36 |
| fourbet | 9 / 7 | 20 / 14 | 21 / 19 | 17 / 16 | 35 / 36 |
| isolate | 7 / 7 | 14 / 14 | 19 / 19 | 16 / 16 | 37 / 36 |

Firings per 100 hero hands in the phase (from per-firing `hand_num` in the arm records):

| probe | 6 | 5 | 4 | 3 | 2 |
|---|---|---|---|---|---|
| steal | 21.9 | 32.1 | 51.2 | 50.1 | 50.0 |
| steal_all | 51.4 | 52.0 | 51.3 | 50.8 | 50.0 |
| stab | 7.4 | 6.6 | 5.0 | 4.1 | 0.2 |
| squeeze | 2.9 | 2.1 | 1.4 | 0.9 | 0.0 |
| cbet_small | 3.0 | 3.1 | 3.0 | 3.0 | 6.7 |
| cbet_big | 2.9 | 3.1 | 3.0 | 3.0 | 6.9 |
| float | 4.9 | 4.8 | 4.5 | 4.1 | 4.3 |
| barrel | 6.5 | 6.3 | 6.6 | 6.9 | 7.3 |
| raise_bet | 8.2 | 8.0 | 7.7 | 8.0 | 7.1 |
| fourbet | 2.1 | 1.9 | 1.7 | 1.7 | 2.4 |
| isolate | not recorded (only a total counter; the per-firing list is empty) | | | | |

Split of gain per match (BB, probe minus base, [95% CI]):

| probe | a: rate at 6 | b: rate at 5..2 | c: arrival | total |
|---|---|---|---|---|
| steal | 6 [3,9] | 35 [23,47] | 6 [2,10] | 47 [33,61] |
| steal_all | 4 [-0,9] | 22 [4,39] | 4 [-1,9] | 30 [10,50] |
| stab | -2 [-5,1] | 9 [0,19] | -1 [-3,1] | 6 [-5,17] |
| squeeze | 0 [-4,5] | -4 [-18,10] | -1 [-4,1] | -5 [-21,11] |
| cbet_small | -1 [-4,2] | 3 [-6,12] | -0 [-2,2] | 2 [-8,12] |
| cbet_big | 0 [-3,3] | -5 [-12,2] | -1 [-3,1] | -5 [-15,4] |
| float | -6 [-9,-1] | -11 [-21,-0] | -5 [-8,-2] | -21 [-31,-11] |
| barrel | -9 [-13,-5] | -27 [-39,-15] | -6 [-8,-3] | -41 [-53,-29] |
| raise_bet | -20 [-25,-15] | -55 [-67,-44] | -3 [-9,3] | -78 [-89,-66] |
| fourbet | 1 [-2,4] | 4 [-8,16] | -0 [-2,3] | 5 [-8,19] |
| isolate | -0 [-0,0] | 0 [-0,1] | -0 [-0,0] | 0 [-0,1] |

### Base only: result with 2 players left, by entry stack and last opponent family (all unique base develop matches; CI over matches where n >= 10)

| entry stack (BB) | last opponent | HU matches | HU hands | BB/100 [CI] | holds all at end |
|---|---|---|---|---|---|
| <150 | aggressive | 14 | 1930 | 42 [2,79] | 0 |
| <150 | loose | 7 | 1185 | 32 | 0 |
| <150 | neutral | 8 | 989 | 43 | 0 |
| <150 | tight | 1 | 173 | 47 | 0 |
| 150-300 | aggressive | 15 | 2372 | 24 [-18,83] | 2 |
| 150-300 | loose | 49 | 8796 | 27 [3,52] | 3 |
| 150-300 | neutral | 15 | 2205 | 59 [10,122] | 1 |
| 150-300 | tight | 11 | 1959 | 19 [-2,37] | 0 |
| >300 | aggressive | 49 | 6775 | 28 [7,52] | 9 |
| >300 | loose | 49 | 7179 | 38 [19,60] | 19 |
| >300 | neutral | 30 | 3275 | 33 [14,57] | 7 |
| >300 | tight | 41 | 4144 | 41 [27,57] | 9 |

Base heads-up cells are small (matches per cell 1 to 49); `tight` and `<150` cells have fewer than 15 matches and wide intervals. Last opponent family is taken from the bot ids of the lineup (the `mixed` table contains several families).
