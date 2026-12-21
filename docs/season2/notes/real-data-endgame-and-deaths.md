# Real season 1 data: busts, endgame phases, dead seats

Data: our 44 matches plus 81 public files (two sources), de-duplicated by match id (124 ids). Excluded: 9 `failed` (6 Bouillie, 3 alikilic), 8 complete but empty (Bouillie), 1 nine-seat table (alikilic). **106 matches used**: 25 of 400 hands, 81 of 800. Six logs stop early (100 to 550 hands) while the final stacks cover the whole match: they count for busts and scores, not for timing. Chips were tracked cleanly in 93 of 106 matches; chip tables use those. Our bots appear in 28 matches. Source tables are `data/real_s1/analysis/eg_*.csv`. Hands are rebuilt with `tools/real_logs.py` unchanged; table size comes from the raw log.

## 1. Busts

|group|matches|busts per match (0..5)|mean|single survivor|entries on zero|
|---|---|---|---|---|---|
|400 hands|25|1,1,5,7,7,4|3.2|4 (16%)|80/150 (53%)|
|800 hands|81|0,0,0,10,23,48|4.5|48 (59%)|362/486 (75%)|
|all|106|1,1,5,17,30,52|4.2|52 (49%)|442/636 (70%)|

Players left at the start of hand k (mean; ended matches count their survivors):

|k|0|25|50|100|200|300|399|500|600|799|
|---|---|---|---|---|---|---|---|---|---|---|
|400|6.0|5.3|4.9|4.7|4.0|3.2|2.9|||
|800|6.0|5.2|4.8|4.1|3.2|2.8|2.3|1.9|1.7|1.55|

Busts occur at median hand 134 (800) and 120 (400); p10 11 and 6; p90 473 and 309. First bust: median hand 21 (800), 17 (400). Per-bust hands: `eg_bust_hand_numbers.csv`; curve: `eg_survival_curve.csv`.

**Colleague's count: confirmed for that set, not general.** alikilic1631 has 40 six-seat complete matches: 29 with five busts, 185/240 entries on zero (77.1%). Adding `05b3eb47` (also in our set) gives 30 of 41 and 190/246 (77.2%), which is the quoted figure. Other sources, five busts: Bouillie 10 of 22 (zero share 67%), ours 13 of 44 (64%). Length matters: alikilic is 39 of 40 matches at 800 hands. At 800 hands the single-survivor share is 29/39 alikilic, 8/13 Bouillie, 11/29 ours, so the field matters too.

## 2. Phases

|players left|hand share 400|800|chips moved 400|800|all|winner's profit won 400|800|all|
|---|---|---|---|---|---|---|---|---|
|6|.18|.08|.25|.14|.16|.11|.16|.15|
|5|.22|.13|.27|.17|.19|.25|.13|.15|
|4|.27|.17|.28|.19|.21|.35|.17|.21|
|3|.19|.28|.13|.26|.24|.16|.27|.25|
|2|.14|.34|.08|.24|.21|.14|.27|.24|

"Chips moved" = sum of players' hand gains. **With three or fewer players: 44% of chips overall (bootstrap by match 40% to 48%), 50% at 800 hands, 20% at 400; 62% of hands at 800 hands.** The winner earns 49% of final profit in those phases (54% at 800).

Heads-up: 77 of 106 matches got there. 49 ended by a bust, 27 were still heads-up at the hand limit (one more is a short log). Finished phases last a median 94 hands (quartiles 40 to 265; 800-hand matches 132). Counting unfinished ones the median is at least 182. **The heads-up chip leader won 58 of 73 (79%)**; its mean start share was 75%, so it wins about in proportion to its chips (share 50 to 60%: 7/14; 60 to 70%: 10/12; 70%+: 41/47). In 400-hand matches only 9 reached heads-up. Files: `eg_phase_shares.csv`, `eg_heads_up_phases.csv`.

## 3. How busts happen (409 of 415 busts located)

|all lengths|n|preflop all-in|postflop|aggressor|caller|stack in BB at the losing all-in, median (quartiles)|
|---|---|---|---|---|---|---|
|voluntary all-ins|344|105 (31%)|239 (69%); flop 52, turn 90, river 97|141 (41%)|203 (59%)|26.7 (9 to 66)|
|forced by a blind post|65|65|0|-|-|0.5|

The 65 are bots already bled to a stack of one blind or less (median 50 chips). Of voluntary busts, 26% went in at 10 BB or less, 26% at 10 to 30, 17% at 30 to 60, 31% above 60. 103 of 409 busts happened with all six still at the table, 45 heads-up. Types: using each bot's play in its other matches (397 entries), VPIP vs busting rho -0.08, PFR -0.06, all-in rate +0.06: nothing. By VPIP third: bust rate 74% (VPIP under .19), 57%, 63%. The first bust has mean VPIP rank 0.52 (SE 0.06, 44 matches; 0.5 = no signal). Tight bots bust more, loose ones do not. Detail: `eg_bust_events.csv`.

## 4. Scores (`eg_score_histogram.csv`)

|bin from|-10000|-5000|0|5000|10000|15000|20000|25000|30000|35000|40000|45000+|
|---|---|---|---|---|---|---|---|---|---|---|---|---|
|400|90|15|10|8|5|4|3|2|3|1|2|7|
|800|367|10|2|9|13|10|7|6|6|1|3|52|

Bin -10000 is nearly all entries at exactly -10000 (53% of 400-hand, 74.5% of 800-hand entries). The table winner takes 89% of all winnings at 800 hands (median 100%; the only positive entry in 55 of 81) and 82% at 400 (median 85%; 10 of 25). Winner profit median 49,666.

## 5. Dead seats

A fold with nothing owed: 1,333 events in 65,986 such spots (2.0%), by 60 of 282 bots. Street: preflop 345 (BB option), flop 865, turn 93, river 30. Median hand 198; 0.4% after an all-in; 2.1 players in the hand on average. Worst: Flush 265 of 480, BottomDestroyer 125/174, SevenDeuces 142/784, sundubu 65/69. Most are intermittent. Per bot: `eg_free_check_folds_by_bot.csv`; events: `eg_free_check_fold_events.csv`.

**Dead seat** = every decision from some point to the end or bust is a fold, at least five decisions, at least one free-check fold. **18 of 636 entries (2.8%): 7/150 at 400 hands, 11/486 at 800**; 15 distinct bots; 18 matches (17%): ours 14 of 44, Bouillie 3 of 22, alikilic 1 of 40. Onset hand median 34.5 (quartiles 8 to 94). 13 never made a non-fold decision, 4 died within the hand of their last action, one after 78 hands. 15 of 18 then busted. First to tenth free fold: median 106 hands (7 seats with ten), set by how rarely the BB is checked to, not by speed. They gave away 154,821 chips (median 9,400 per seat). The top collector took a median 55% of it (even split about 28%; over half in 14 of 18). Collectors played VPIP .40 vs .17 for the other live opponents in the same hands (higher in 16 of 17) and PFR .18 vs .09 (13 of 17). Per seat: `eg_dead_seats.csv`.

## 6. Our bots (28 entries with tracked chips: IveyBot 16, skantbot8 12)

|players left|hands|chips|BB/100 (95% CI by match)|
|---|---|---|---|
|6|1,640|+83,458|51 (3 to 115)|
|5|1,935|+18,563|10 (-36 to 56)|
|4|2,868|+59,850|21 (-2 to 56)|
|3|3,366|+32,751|10 (-11 to 38)|
|2|1,696|+58,215|34 (-13 to 83)|

Three-handed: 17 phases. 9 ended when an opponent busted (+35,170 in 1,219 hands); 8 ran to the hand limit (-2,419 in 2,147 hands). Heads-up: 9 phases. 5 reached the hand limit (+56,473, 1,488 hands), 3 won the match (+9,928, 76 hands), 1 busted (-8,186). Every interval includes zero. Files: `eg_our_bots_by_phase.csv`, `eg_our_bots_hu_3handed_phases.csv`.

Our free-check folds: **4 in total, all IveyBot, all one match (`6aebe735`), hands 73, 78, 83, 88**: flop fold as BB with 2 or 3 in the hand, no all-in, stack about 19,000 to 20,000, no `bot_errors`. Every fifth hand, while it played other hands normally (a raise on hand 74). That looks like a logic fold rather than a crash; the files cannot prove it. skantbot8: 0.

## 7. What separates winners

270 entries with 300+ hands, 85 matches. Spearman with final score (95% CI, bootstrap by match): VPIP .36 (.26 to .45), PFR .34 (.25 to .44), re-raise frequency .19 (.08 to .31), fold to re-raise .11 (-.02 to .24; n=174), all-in frequency -.05 (-.17 to .06). Ranked within each match: VPIP .31, PFR .36, re-raise .17 (CI includes 0), all-in -.07. Read with care: 300+ hands selects survivors, and a chip leader plays differently from a short stack. Using other-match behaviour for all entries the VPIP link is only .14.

## What this says the bot must be good at (inference)

About half the chips and 60% of hands at 800 hands are three-handed or fewer, so short-handed and heads-up play is where matches are decided, worth more than the six-handed opening. Entering heads-up with a chip lead is worth about its share. Busts mostly come postflop at 25 to 30 BB, so do not stack off with one-pair hands. Passive, tight bots lose; blind stealing from dead and passive seats pays the loosest, most aggressive player. Never fold when checking is free; a dead seat must be detected within a few hands.

## Commands

`cd season2-handoff; for q in q1 q2 q3 q4 q5; do .venv/bin/python -m tools.real_analysis.eg_$q; done` (code in `tools/real_analysis/eg_*.py`; the first run builds `_eg_cache.pkl`, 9 s). Q3 also prints Q7. Seeds: bootstrap seeds fixed in the scripts (1, 5, 7, 9).
