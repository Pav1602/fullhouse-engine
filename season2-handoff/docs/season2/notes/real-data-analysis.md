# Real season 1 match data: format, field statistics, our bots

Source: 45 files copied to `data/real_s1/matches/` (list and hashes in `data/real_s1/MANIFEST.csv`). 44 distinct matches: `3e5185f6` appears twice (IveyBot and skantbot8 views, same hands). 24,957 hand records, 24,539 reconstructed cleanly (98.3%). Tournament names are `INTERNAL-*`; origin is not proven from the files alone.

## 1. Format (verified, not assumed)

- Top level: `match_id`, `tournament`, `round`, `status`, `started_at`, `completed_at`, `n_hands_target`, `seed`, `bots`, `hands`. `bots[]`: `bot_id`, `bot_name` (may be null), `seat`, `final_stack`, `chip_delta`, `bot_errors` (ours only). 22 further files (empty or status failed) were skipped.
- Hand: `hand_num`, `street_ended`, `pot`, `community_cards`, `action_log`, `revealed_cards`, `winners`, `my_decisions` (always empty). One match skips `hand_num` 210 to 299.
- Action: `{seat, action, amount}`. Actions: `small_blind`, `big_blind` (chips actually posted, short stacks post less), `fold`, `check`, `call`, `raise`, `all_in`. No street markers, no stacks, no button; all are rebuilt.
- **Seat numbers in `action_log` are indices into the bots still alive, in order of original seat**, not the `bots[].seat` values. Using the raw seats broke most hands until found.
- `call` amount = chips to call. `raise` amount = **raise-to total for the street**, so chips added = amount minus chips already in this street. Exception: a raise by a player whom a short all-in did not re-open betting for is a chips-added amount (23 raises; pot arithmetic confirms it). `all_in` commits the whole remaining stack; its amount field equals the street total in all but 12 cases.
- `pot` = all chips committed, uncalled bets included. `winners[]` amounts sum to `pot` (side pots and refunds appear as separate winner rows).
- Hole cards: **only at showdown** (`revealed_cards`, 2,582 of 24,957 hands, 10.3%). Never for folded or uncontested hands. `my_decisions` holds nothing.
- Stacks are not given. Tracked from 10,000 with `winners`; the tracked final stacks equal `final_stack` in 41 of 44 matches. Button: the seat before the small blind (heads-up: the small blind).
- Engine quirks, all counted: 13 hands where a `check` faces an all-in and commits nothing (the player stays in for the matched part); 3 where a 0-chip blind poster is asked to act; the log keeps going after one bot holds all chips (m44).

## 2. Loader and tests

`tools/real_logs.py`: `iter_hands()` yields a `Hand` per hand: seats (seat, bot_id, name, starting stack, original seat), button, positions, board, revealed cards, winners, and `Act` records (street, chips put in, pot before, amount to call, stack before, raise-to). `tests/test_real_logs.py`: 8 tests pass (chips conserved in every clean hand, 60,000 total; every action legal; loader on all 45 files).

Not cleanly reconstructable (`data/real_s1/hands_unreconstructable.csv`, 418 hands): m06 all 100 hands (no `winners` at all, stacks cannot be tracked); m44 259 hands (one bot holds 60,000 and the log continues); m39 52 hands from hand 700 (tracked and real busts diverge); m18 9 hands (empty winners). Statistics skip these hands and match m06.

## 3. Statistic definitions

Counted per bot id over hands where it was dealt in and the hand is clean. Money counts only on preflop actions.
- VPIP: hands with a preflop call, raise or all-in that puts chips in (posting a blind or a BB check does not count) / hands. PFR: hands with a preflop raise above the current bet / hands.
- 3-bet: opportunity is the first decision facing exactly one raise (not the opener); success is a raise. Fold to 3-bet: the opener's first decision facing two or more raises; fold / opportunities.
- C-bet: last preflop raiser, reaches the flop, acts first with nothing to call; success is a bet. Fold to c-bet: the raiser makes the first flop bet; the bot's first decision facing it; fold / opportunities.
- Went to showdown (WTSD): cards revealed / hands seeing the flop. Won at showdown (W$SD): revealed and paid / WTSD.
- Open size: first preflop raise-to in big blinds (0.1 resolution), by position at the table (SB, BTN, CO, HJ, UTG); two most common sizes with share. 3-bet size: raise-to / open raise-to (mode at 0.5 and median). Postflop bet size: opening bet chips / pot before, rounded to 0.05; top three with share.
- Free-check fold: a fold when nothing was to call, per decision with nothing to call (the BB option counts).
- Bust rate: matches ending with final stack 0 / matches. BB/100: mean net chips per dealt-in hand / 100 x 100. SE given by hands and by match.

`data/real_s1/bot_stats.csv`: 115 bots with at least 150 hands, all columns. Command: `python3 -I tools/real_stats.py`.

## 4. Field aggregates (113 bots, our two excluded; 146 distinct bot ids seen)

|stat|mean|sd|median|p10 to p90|pooled by opportunity|
|---|---|---|---|---|---|
|VPIP|0.242|0.172|0.230|0.03 to 0.47|0.236|
|PFR|0.132|0.115|0.102|0.00 to 0.29|0.123|
|3-bet|0.047|0.042|0.041|0.00 to 0.10|0.043|
|Fold to 3-bet|0.559 (90 bots)|0.388|0.646|0.00 to 1.00|0.733; bots with 10+ chances 0.829 (35)|
|Fold to c-bet|0.476|0.358|0.500|0.00 to 1.00|0.607|
|C-bet|0.461|0.300|0.478|0.00 to 0.94|0.484|
|WTSD / W$SD|0.386 / 0.540|0.226 / 0.188|0.358 / 0.542||0.301 / 0.544|

Against the third-party figures (VPIP 0.254, PFR 0.144, fold to 3-bet about 87% among the top 64): VPIP and PFR sit 0.01 below. Fold to 3-bet matches only for bots with 10 or more chances (0.83); the plain mean is 0.56 because many bots have 0 to 2 chances, and the field is wide: the sd of VPIP is 0.17 (17 bots under 0.05, 12 over 0.45). Sizing: of 118 bot-position cells with 20+ opens, 74 use one size at least 90% of the time; the commonest top size is 2.5 BB (55 cells), then 3.0 (25) and 2.0 (9). Commonest 3-bet size is 3.0x the open (30 bots), then 3.5x (13), 2.5x (12). Commonest postflop bet is 0.5 or 0.65 of the pot (12 bots each, 30+ bets). Per bot in `bot_stats.csv`. Free-check folds: **42 of 113** field bots fold at least once with checking free, 27 at least five times, 16 at least 20 times, 19 at over 10% of such spots. Biggest: Flush 265 (of 480 chances), BottomDestroyer 125 (of 174), sundubu 65 (of 69), speagle_1_13_1 54, MaximumVibes 49.

## 5. 25 most-observed opponents (`data/real_s1/top25_opponents.csv`)

F3, FC: folds / chances for fold to 3-bet and to c-bet. FF: free-check folds. Full columns (ids, 3-bet, c-bet, bust rate) in the CSV.

|bot|hands|m|VPIP|PFR|F3|FC|BB/100|FF|
|---|---|---|---|---|---|---|---|---|
|shark-v1|2183|5|.02|.02|0/3|-|-18|0|
|Roar|1604|4|.21|.20|9/11|-|-1|0|
|Black Scythe|1597|4|.81|.01|-|71/72|22|0|
|Flush|1392|3|.38|.24|13/22|12/12|-7|265|
|TheUnOrthodox|1351|4|.10|.03|0/2|1/6|-8|1|
|The Wanginator|1289|2|.06|.00|-|0/9|1|2|
|BussBot|1220|3|.51|.04|0/1|77/96|54|0|
|Equity|1217|2|.03|.03|-|-|-16|2|
|CHI|1200|2|.23|.21|16/16|12/12|18|0|
|YcL|1200|2|.28|.01|0/1|0/3|28|2|
|speagle_1_13_1|1200|2|.25|.23|19/31|8/17|39|54|
|I'mDeffoCappin|1177|2|.10|.10|0/7|-|-17|18|
|ManLike|1136|3|.03|.02|0/2|0/1|-19|8|
|MaximumVibes|1120|2|.29|.21|13/15|29/63|6|49|
|PleaseWorkINee|1120|2|.25|.06|1/2|23/31|44|2|
|BluffedMyWayHe|1107|5|.24|.06|2/5|3/14|-23|0|
|Undervalued|1037|2|.28|.27|12/22|2/7|19|0|
|Bot1|1026|5|.16|.11|7/12|7/12|-26|0|
|Darwinian_Alph|1021|2|.19|.16|12/15|2/12|3|0|
|EigenJoker|1010|2|.40|.25|13/17|13/24|3|0|
|TheQuantBot|1004|2|.09|.03|0/2|2/9|-11|9|
|TheGong|1001|4|.30|.17|15/16|4/16|-40|0|
|SevenDeuces|985|2|.40|.25|12/14|10/15|13|32|
|PotBot|940|2|.14|.10|8/9|1/12|15|1|
|BottomDestroye|933|2|.31|.20|13/18|9/9|-21|125|

Most bots appear in 2 to 5 matches; read single rates with care.

## 6. Our bots (IveyBot and skantbot8, same code; `our_bots_*.csv`)

||matches|hands|BB/100|SE by hands|SE by match|busts|
|---|---|---|---|---|---|---|
|IveyBot|14|6,308|31.4|12.0|73.4|4 of 14|
|skantbot8|13|5,363|8.2|11.6|15.9|6 of 13|
|Combined|27 bot-matches|11,671|**20.7**|8.4|39.4|10 of 27; 15 of 27 matches positive|

The two bots differ by 23 with a joint SE near 17: noise. The match-level SE is the honest one: 20.7 with SE 39 is not distinguishable from 0. Per-match values: `our_bots_by_match.csv`. Both bots fold to 3-bet 92% and 97% and to flop c-bets about 90% (field pooled 0.73 and 0.61); VPIP 0.32 and 0.28, PFR 0.21 and 0.20. Free-check folds: IveyBot 4 in 3,220 chances, skantbot8 0.

By the street where our hand ended: folded preflop 5,957 hands, -225,024 chips; folded flop 1,306, -252,697; folded turn 309, -135,606; folded river 159, -103,393; reached the end on preflop 2,164, +211,840; flop 725, +170,252; turn 192, +95,365; river 859, +481,191. Net +241,928 chips.

Largest losing situation lines (`our_bots_lines.csv`; one label per hand), then compared with the field (`our_bots_lines_vs_field.csv`):

|line|n|chips|per occurrence|vs field (BB/100)|
|---|---|---|---|---|
|flop: folded to a bet|1,302|-252,147|-194|-14.5 (we do it 11.2 times per 100 hands, field 3.3)|
|preflop fold from a blind|2,390|-131,800|-55|structural|
|river: folded to a bet|140|-79,951|-571|-5.1|
|turn: folded to a bet|232|-79,320|-342|-4.6|
|turn: called a bet|37|-36,989|-1,000|not in worst six|
|opened, re-raised: folded|159|-32,759|-206|-0.8|

**Biggest leak: folding to flop bets**, 3.4 times the field's frequency, costing 14.5 BB/100 more than the field loses on the same line. A fold is not itself an error; this says our flop continuing range is narrow.

## 7. Table dynamics (`survival_by_hand.csv`, `stack_spread.csv`, `bust_events.csv`)

Mean players alive at the start of hand k, among matches that reached k (43 matches): k=0 6.0; 25 5.3; 50 5.0; 100 4.5; 200 3.9; 300 3.5; 400 3.2; 600 2.8; 799 2.4. Share of matches heads-up: 2% at 100, 13% at 300, 35% at 600, 61% at 799. The 6-handed table is gone by hand 200 in 98% of matches. Late rows are conditional on the 18 matches that run 700+ hands.

Busts: 162 events in 43 matches (3.8 per match; 5 busts in 11 matches). Bust hand number median 145, p10 10, p90 473. By hand range: 0-49: 43; 50-99: 23; 100-199: 30; 200-399: 41; 400+: 25. First bust in a match: median hand 31. 13 of 43 matches end with a single survivor.

Spread of stacks: Gini 0.25 at hand 25, 0.46 at 100, 0.61 at 300, 0.69 at 700. The largest stack averages 1.8 x 10,000 at hand 25, 2.5x at 100, 3.3x at 300, 3.8x at 700 (top share 30%, 42%, 55%, 64%). Winner's final stack: median 40,658, p10 25,783, p90 60,000.

## 8. Commands and test output

```
cd season2-handoff
python3 -I tools/build_manifest.py          # copies files, writes MANIFEST.csv (45 files, 44 match ids)
python3 -I tools/real_logs.py               # 24957 hand records; 24539 clean; writes hands_unreconstructable.csv
python3 -I tools/real_stats.py              # every CSV and every number above (output: data/real_s1/real_stats_output.txt)
.venv/bin/python -m pytest tests/test_real_logs.py -q -s
```
Test output: `8 passed in 1.16s`. The tests also print: 13 checks facing an all-in; final stacks differ from the file in m06, m18, m39 only.
