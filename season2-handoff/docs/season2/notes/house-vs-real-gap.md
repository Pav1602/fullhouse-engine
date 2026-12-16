# House agents vs real field: behavioural gaps

Light analysis of cached data; no matches run. House = neutral/tight/loose/aggressive at e0/e1 only (16 agents, `results/oppmodel/fit.jsonl`, house-vs-house tables; held-out files not read). Real = `results/oppmodel/real_records.pkl` (110 matches, 52,383 clean hands from `tools/real_logs.py`): 158 bots with 300+ hands, our two excluded, 20+ opportunities per bot per family. Field mean/sd/p10/p90 are across bots, unweighted. House cells pool four agents per archetype. Reference bots: `ref.jsonl` (40 tables; aggressor busts early, 3,010 hands). Keys: `s9/obs.py`. All numbers were computed here from the logs. `*` = house cell outside the field p10-p90. Only 2 of about 150 cells are flagged, because the field spread is huge (sd 10-25 points); gaps are ranked in field sd instead (section 4).

## 1. Action frequencies (%)
| family | action | field mean | sd | p10 | p90 | n bots | neutral | tight | loose | aggr | aggressor | mathem. | ref_bot_2 | shark | template |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| first-in EP (UTG/HJ) | raise | 11 | 11 | 0.0 | 27 | 134 | 19 | 15 | 25 | 23 | 71 | 0.0 | 0.0 | 2.8 | 1.1 |
| first-in EP (UTG/HJ) | limp | 5.4 | 15 | 0.0 | 13 | 134 | 0.0 | 0.0 | 0.0 | 0.0 | 29 | 0.0 | 0.0 | 0.0 | 0.0 |
| first-in CO | raise | 19 | 19 | 0.0 | 47 | 147 | 31 | 23 | 38 | 35 | 73 | 0.0 | 0.0 | 2.1 | 1.0 |
| first-in CO | limp | 6.5 | 18 | 0.0 | 16 | 147 | 0.0 | 0.0 | 0.0 | 0.0 | 27 | 0.0 | 0.0 | 0.0 | 0.0 |
| first-in BTN | raise | 25 | 23 | 0.0 | 56 | 153 | 48 | 37 | 61* | 56 | 72 | 0.0 | 0.0 | 2.1 | 1.0 |
| first-in BTN | limp | 7.2 | 17 | 0.0 | 24 | 153 | 0.0 | 0.0 | 0.0 | 0.0 | 28 | 0.0 | 0.0 | 0.0 | 0.0 |
| first-in SB | raise | 26 | 25 | 0.0 | 66 | 148 | 39 | 26 | 50 | 43 | 73 | 0.0 | 0.0 | 2.3 | 0.7 |
| first-in SB | limp | 17 | 29 | 0.0 | 64 | 148 | 0.0 | 0.0 | 0.0 | 0.0 | 27 | 100 | 100 | 0.0 | 0.0 |
| vs raise, blinds | fold | 77 | 22 | 45 | 98 | 158 | 77 | 85 | 70 | 75 | 0.0 | 98 | 99 | 98 | 98 |
| vs raise, blinds | call | 18 | 20 | 0.0 | 47 | 158 | 17 | 12 | 22 | 18 | 29 | 2.0 | 1.3 | 0.3 | 1.4 |
| vs raise, blinds | 3bet | 5.2 | 5.7 | 0.0 | 11 | 158 | 5.2 | 3.4 | 7.3 | 6.9 | 71 | 0.0 | 0.0 | 2.1 | 0.8 |
| vs raise, non-blind | fold | 82 | 21 | 52 | 100 | 118 | 90 | 92 | 87 | 88 | 0.0 | 100 | 100 | 98 | 100 |
| vs raise, non-blind | call | 14 | 20 | 0.0 | 44 | 118 | 4.9 | 4.2 | 6.2 | 4.5 | 29 | 0.0 | 0.0 | 0.0 | 0.0 |
| vs raise, non-blind | 3bet | 3.6 | 4.8 | 0.0 | 8.1 | 118 | 4.6 | 3.6 | 6.6 | 7.4 | 71 | 0.0 | 0.0 | 1.5 | 0.0 |
| own open vs 3bet | fold | 73 | 20 | 51 | 94 | 38 | 80 | 82 | 82 | 82 | 0.0 | - | - | 0.0 | 0.0 |
| own open vs 3bet | call | 17 | 15 | 3.6 | 36 | 38 | 10 | 9.6 | 9.2 | 9.6 | 31 | - | - | 17 | 27 |
| own open vs 3bet | 4bet | 9.9 | 11 | 0.0 | 20 | 38 | 9.5 | 8.8 | 8.3 | 8.1 | 69 | - | - | 83 | 73 |
| not-own vs 2+ raises | fold | 91 | 12 | 75 | 100 | 13 | 94 | 95 | 94 | 94 | 0.0 | 100 | 100 | 99 | 96 |
| not-own vs 2+ raises | raise | 1.6 | 2.0 | 0.0 | 3.9 | 13 | 2.2 | 2.6 | 3.5 | 3.5 | 100 | 0.0 | 0.0 | 1.4 | 3.7 |
| flop bet, prev aggressor | bet | 52 | 21 | 27 | 80 | 76 | 34 | 29 | 32 | 37 | 75 | - | - | 11 | 100 |
| flop bet, non-aggr (checked to) | bet | 30 | 17 | 11 | 51 | 114 | 32 | 28 | 29 | 38 | 70 | 0.0 | 0.0 | 5.4 | 1.1 |
| flop facing bet | fold | 53 | 25 | 22 | 90 | 106 | 51 | 49 | 47 | 49 | 0.0 | 79 | 87 | 77 | 91 |
| flop facing bet | call | 41 | 23 | 10 | 71 | 106 | 43 | 45 | 48 | 46 | 29 | 21 | 13 | 23 | 4.3 |
| flop facing bet | raise | 5.9 | 8.6 | 0.0 | 15 | 106 | 6.1 | 6.0 | 5.5 | 5.4 | 71 | 0.0 | 0.0 | 0.0 | 4.3 |
| flop bettor facing raise | fold | 44 | 33 | 16 | 82 | 6 | 16 | 8.8* | 16 | 32 | 0.0 | - | - | 100 | 0.0 |
| flop bettor facing raise | raise | 20 | 13 | 6.5 | 33 | 6 | 22 | 28 | 23 | 12 | 56 | - | - | 0.0 | 50 |
| turn bet, prev aggressor | bet | 63 | 22 | 35 | 88 | 36 | 58 | 52 | 55 | 57 | 70 | - | - | 50 | 100 |
| turn bet, non-aggr (checked to) | bet | 21 | 13 | 7.5 | 35 | 112 | 25 | 23 | 23 | 31 | 71 | 0.0 | 0.0 | 3.3 | 0.0 |
| turn facing bet | fold | 48 | 23 | 21 | 79 | 70 | 45 | 39 | 40 | 40 | 0.0 | 50 | 71 | 61 | 81 |
| turn facing bet | call | 44 | 22 | 17 | 71 | 70 | 48 | 52 | 51 | 53 | 50 | 50 | 29 | 39 | 14 |
| turn facing bet | raise | 7.8 | 8.0 | 0.0 | 17 | 70 | 7.5 | 8.3 | 8.2 | 7.4 | 50 | 0.0 | 0.0 | 0.0 | 4.8 |
| river bet, prev aggressor | bet | 66 | 18 | 43 | 88 | 16 | 61 | 59 | 55 | 50 | 58 | - | - | 62 | - |
| river bet, non-aggr (checked to) | bet | 21 | 12 | 8.2 | 35 | 99 | 22 | 20 | 19 | 24 | 63 | 0.0 | 0.0 | 2.6 | 0.0 |
| river facing bet | fold | 53 | 24 | 20 | 86 | 48 | 48 | 43 | 41 | 38 | 0.0 | 23 | 73 | 27 | 56 |
| river facing bet | call | 39 | 23 | 7.9 | 69 | 48 | 44 | 51 | 51 | 56 | 31 | 77 | 27 | 73 | 44 |
| river facing bet | raise | 8.1 | 7.6 | 0.0 | 20 | 48 | 8.0 | 6.8 | 8.3 | 5.8 | 69 | 0.0 | 0.0 | 0.0 | 0.0 |
| any street facing bet | raise | 7.4 | 7.8 | 0.0 | 17 | 132 | 7.0 | 6.9 | 7.0 | 6.1 | 64 | 0.0 | 0.0 | 0.0 | 4.1 |

Opportunity counts (n) for house/ref cells, selected families:
- first-in EP (UTG/HJ): neutral 3826, tight 3830, loose 3686, aggressive 4253, aggressor 540, mathematician 2538, bot_2 2731, shark 2751, template 2745; field pooled 13607
- flop bet, prev aggressor: neutral 1371, tight 985, loose 1537, aggressive 1552, aggressor 72, mathematician 0, bot_2 0, shark 27, template 14; field pooled 6008
- flop bet, non-aggr (checked to): neutral 1900, tight 1265, loose 2095, aggressive 1843, aggressor 667, mathematician 1685, bot_2 3558, shark 1889, template 283; field pooled 16975
- flop facing bet: neutral 1094, tight 821, loose 1267, aggressive 1063, aggressor 69, mathematician 137, bot_2 205, shark 52, template 93; field pooled 8928
- turn facing bet: neutral 782, tight 556, loose 864, aggressive 754, aggressor 48, mathematician 66, bot_2 115, shark 31, template 21; field pooled 4532
- river facing bet: neutral 461, tight 385, loose 579, aggressive 536, aggressor 32, mathematician 30, bot_2 62, shark 15, template 9; field pooled 2988

| street | field median of bot medians [p10-p90 of bot medians] (n bots) | field pooled median | neutral | tight | loose | aggr | aggressor | shark | template | ours 9fa3 | ours 695e |
|---|---|---|---|---|---|---|---|---|---|---|---|
| flop | 0.60 [0.43-0.87] (115) | 0.55 | 0.67 | 0.66 | 0.66 | 0.66 | 1.00 | 0.60 | 3.00 | 0.90 | 0.90 |
| turn | 0.65 [0.50-0.90] (97) | 0.65 | 0.67 | 0.66 | 0.66 | 0.66 | 0.47 | 0.60 | 0.81 | 0.90 | 0.90 |
| river | 0.70 [0.51-1.00] (83) | 0.68 | 0.67 | 0.66 | 0.66 | 0.65 | 0.17 | 0.60 | - | 0.50 | 0.50 |

Bet size = bet / pot before the bet, first bet of the street, shoves included.

## 2. Flop-bet chain
Arithmetic (`gap_chain.py`, 60,000 seeded samples; verified on K72 rainbow: made 38.8% = 1 - (C(40,2) - 60)/C(49,2)). Hole cards uniform over 49 unseen cards. Made = pocket pair, hole card pairing the board, straight or flush. Strong draw = 4 to a flush with a hole card, or 8+ straight outs. Unpaired flops (82.9%): made 39.2% + draw 6.8% = 46.1%. Paired flops: made (improved over the board pair) 25.3% + draw 3.2% = 28.5%. Mixed q = 43.1%; for a raiser's range (top 30% of preflop hands by Chen score) q = 52.0%.
A bettor betting fraction f of hands, best first, has at most q/f of her bets pair+/draw, so at least 1 - q/f are weaker. A caller must continue at least 1/(1+s) (MDF) to stop a bet of size s with any two cards profiting; calling zero-equity bluffs profits only above s/(1+s) bluffs.

| group | c-bet f | min weak (any-two / top30) | probe f | min weak | flop size | MDF | bluff share to call | 2nd barrel f | min weak |
|---|---|---|---|---|---|---|---|---|---|
| field (bot mean) | 52% (HU pooled 49%) | 17% / 0% | 30% | 0 | .60 | 62% | 37% | 63% | 0 |
| neutral | 34% | 0 | 32% | 0 | .67 | 60% | 40% | 58% | 0 |
| tight | 29% | 0 | 28% | 0 | .66 | 60% | 40% | 52% | 0 |
| loose | 32% | 0 | 29% | 0 | .66 | 60% | 40% | 55% | 0 |
| aggressive | 37% | 0 | 38% | 0 | .66 | 60% | 40% | 57% | 0 |
| aggressor | 75% (n 72) | 43% / 31% | 70% | 38% / 25% | 1.0 | 50% | 50% | 70% | 2% / 0 |
| mathematician, ref_bot_2 | no preflop raises | - | 0/1,508; 0/3,277 | - | never bet | - | - | - | - |
| shark | 11% (n 27) | 0 | 5% | 0 | .60 | 62% | 37% | 50% | 0 |
| template | 100% (n 14) | 57% / 48% | 1% | 0 | 3.0 (few) | 25% | 75% | 100% | 42% / 35% |
| our bots | 70-74% | 38-42% / 26-30% | 30-31% | 0 | .90 | 53% | 47% | 69% | 0 |

Reading: for house agents and the typical real bot the arithmetic forces almost no weak bets (floor 0-17% against 37-40% needed), so it cannot show that calling pays against either group. It does show real raisers c-bet 1.6 times as often (52% vs 29-37%). The realised weak share of house bets is air plus ace high 13% (`flopfold-diagnosis.md` section 2), far under the 40% needed, consistent with calling losing 4.4 BB/100 there. The realised weak share of real bets is not measured (needs showdown cards).
Our fold rate to a flop bet: 9fa3d814 86.0% (n 623), 695ec11e 84.3% (n 909); bench 86% (5,095 decisions, `flopfold-diagnosis.md` sections 3 and 5). Field 53% (p10-p90 22-90; pooled 57%), house 47-51%, four of five reference bots 77-91% (aggressor 0%). We fold 70-81% (n 161) to bets of 0.4 pot or less, where MDF is 71%+.

## 3. Turn after a flop bet
Second-barrel rate: field 63%, house 52-58%, ours 69%. With the flop bettor filling with weak hands up to f1, the minimum weak share is 0 for the field, all four archetypes and our bots; only aggressor (2%) and template (42%) are forced. Turn fold to a bet: field 48%, house 39-45%, ours 73-82% (n 377).

## 4. Five largest gaps (house minus field mean, in field sd)
1. **Preflop looseness.** House opens BTN 51%, CO 32%, EP 21% vs field 25/19/11% (+1.1, +0.7, +0.9 sd). Tuned on house we face wide weak ranges, so we over-bluff and over-3-bet real openers.
2. **Flop c-bet rate.** House 33% vs field 54% HU (-0.9 sd). Tuned on house a c-bet looks rare and value-heavy, so we over-fold to real c-bets (our 85% vs field 53%).
3. **Bot-to-bot spread.** Sd across bots of fold-to-flop-bet 25 points (house agents 5), c-bet 22 (5), CO open 19 (7). 9% of real bots fold 90%+ to flop bets, 31% open the CO 5% or less, 27% limp the BTN over 5%; no house agent does any of these. Tuned on house, adaptation looks less valuable than it is.
4. **No limping or passivity.** House limps 0.0% everywhere (field mean 5-17%, SB 17%); two of five reference bots never bet. Limped and passive pots are untested, and bluffing never-bettors is never tried.
5. **Bet size.** House bets 0.66 pot at every street (p10-p90 .65-.75). Field flop bets p10-p90 .33-.90, 15% under 0.4 pot, 3% over pot (river: 14% under .4, 11% over). Tuned on house, size is uninformative, so we fold small bets as readily as big ones and under-react to river overbets.

## 5. Bet sizes
Median flop/turn/river: field 0.60/0.65/0.70 (bot-median p10-p90 .43-.87, .50-.90, .51-1.00), house 0.66 flat, ours 0.90/0.90/0.50.

## Commands (from `season2-handoff`)
```
.venv/bin/python tools/real_analysis/gap_stats.py     # results/gap/gap_stats.json
.venv/bin/python tools/real_analysis/gap_chain.py     # results/gap/gap_chain.json
.venv/bin/python tools/real_analysis/gap_table.py > results/gap/tables.md
```
Limits: HU and multiway merged in section 1; house tables are house-vs-house; reference cells with n under 50 are noise.
