# Big pots and stack-offs in real season 1 matches

Data: 106 matches (set and exclusions of `real-data-endgame-and-deaths.md`), 52,383 clean hands. Cards are seen only at showdown. Pot = contested pot (uncalled excess removed); big = 50 BB or more. Tables `data/real_s1/analysis/bigpot_*.csv`, code `tools/real_analysis/bigpot_*.py`.

## 1. Concentration

|pot type|hands|share of hands|share of chips won (= lost), 95% CI by match|
|---|---|---|---|
|50 BB or more|1,218|2.3%|45.0% (42 to 48)|
|any player all-in|1,372|2.6%|32.6% (30 to 36)|
|all-in, 2+ alive at the end|886|1.7%|29.9%|
|big or all-in|1,969|3.8%|47.5% (45 to 50)|
|big, no all-in|597|1.1%|14.9%|

Per 100 hands by players dealt in (6/5/4/3/2): big pots 5.3 / 3.6 / 2.5 / 1.8 / 1.2; any all-in 6.0 / 3.9 / 3.2 / 2.0 / 1.2; all-in and contested 4.2 / 2.7 / 2.0 / 1.3 / 0.6. Busts (409): of 344 voluntary ones, 30.5% went all-in preflop (CI 25 to 35), flop 15%, turn 26%, river 28%; 65 more were forced by a blind (41.6% preflop if counted).

## 2. Preflop all-ins that reached showdown

Only 176 hands (316 shown hands, 18 re-shoves). Ranking: equity against a random hand, 169 classes; top X% = share of the 1,326 combos up to and including the hand (AA 0.5%, TT 2.3%, AKo 5.7%, 22 48%). Stack buckets use the 93 chip-tracked matches.

|role|stack of first shover (BB)|n|median hand|90% of shown hands inside|
|---|---|---|---|---|
|first shove|<15|71|top 12.5%|top 48%|
|first shove|15 to 40|9|4.5%|27%|
|re-shove|all|17|4.2%|18%|
|first shove|40 to 100|42|3.5%|14.5%|
|first shove|>100|41|3.5%|56%|
|caller|<15|49|36.7%|66%|
|caller|15 to 40|5|11.6%|46%|
|caller|40 to 100|22|3.9%|66%|
|caller|>100|37|6.6%|34%|

All stacks: shovers median 5.7% (p75 22.6%, p90 47.8%); callers 16.9% (42.8%, 66.2%). By table size (6-5 / 4-3 / heads-up): shover median 4.2 / 6.6 / 22.6% (n 83/73/20); caller 12.5 / 18.4 / 22.9%. Commonest: KK, AKo, AA (shovers 19, 13, 11); KK, AQo, AKo (callers 9, 5, 5). Weakest seen (1 to 3 each): shovers 42s, 84s, 65s; callers 83o, 84o, 87o (3). Outside the top half of hands: 8% of shoves, 19% of calls. **Selection:** a shove is seen only if called to showdown, a call only if someone shoved. Bots cannot see cards, so the bias is mostly toward bots that get called, not toward strong hands; shoves that won uncontested are unseen. Cells under 20 are anecdotes.

## 3. Equity when the money went in

886 showdown hands, 1,798 player-events. Equity = pot share over runouts (exact after the flop, 20,000 samples preflop). Check: heads-up pre-river equity bands 0.09/0.30/0.50/0.70/0.91 won 8%/26%/61%/76%/92%. The 510 river events have equity equal to the result, so quality is read from the 1,288 pre-river events. Last aggressor = aggressor, others callers.

Field: aggressors 0.575 mean equity, callers 0.413: callers are behind on average.

Per bot (`bigpot_bot_equity_preriver.csv`): 39 bots have 8+ pre-river events (679 events). Sd of bot mean equity 0.109 observed, 0.074 after removing noise. Best: BussBot 0.72, +ev 0.71, Breaker 0.69; worst: Meridian 0.27, AgroHunter 0.31. Luck (actual minus expected chips per clean event) has sd 2,700 across bots: noise (skantbot8 -5.7k on 7 events).

Spearman with mean match score, bots as unit, 95% bootstrap by bot:

|measure|8+ pre-river events (n=39)|5+ (n=87)|
|---|---|---|
|equity, all roles|+0.52 (0.23 to 0.74)|+0.56 (0.39 to 0.71)|
|VPIP|+0.44 (0.17 to 0.63)|+0.31|
|all-in frequency|-0.10|-0.27|

Equity relates to results but is **not shown stronger than VPIP**: intervals overlap, and dropping each bot's own busting all-in (outcome-selected) cuts it to +0.32 against VPIP +0.43 (n=38).

## 4. Postflop called bets and shoves at showdown

Unit: the last aggression on a street by a showdown player, called (5,221). Size = street total over pot at street start; large = 0.75 pot or more. Air = hole cards add nothing to the board.

|callers of large bets or shoves|n|air|air+draw|weak pair|mid pair|top pair+|two pair+|caller won|
|---|---|---|---|---|---|---|---|---|
|flop|637|24%|13%|15%|11%|28%|9%|34%|
|turn|608|13%|11%|21%|12%|22%|20%|31%|
|river|632|17%|0|22%|11%|20%|30%|29%|

Callers hold air or a weak pair 39% (river) to 52% (flop, with draws): the field calls lightly. When a large river bet or shove was called, the bettor held air only **7%** (33 of 491; Wilson 5 to 9%) for bets of 0.75 pot or more and 4% for shoves (5 of 131); air or weak pair 16% and 10%; the bettor lost the showdown 24% and 30%. River bets under 0.75 pot are air 18%. Folded bluffs are invisible, so the all-bets bluff share is higher.

## 5. Who shoves, who calls

Per 100 table hands: 1.1 preflop and 2.0 postflop all-ins, 2.6 decisions facing one. Per bot (194 with 150+ hands) median: preflop 0.10, postflop 0.43, facing 0.56 per 100. Continue rate when facing an all-in: preflop 24.6% (751 decisions), postflop 63.4% (621).

|beta-binomial, field bots|mean per 100|true sd (raw sd)|true p10 / p50 / p90|
|---|---|---|---|
|preflop all-in|0.32|0.46 (0.67)|0.00 / 0.14 / 0.87|
|postflop all-in|0.60|0.60 (0.81)|0.06 / 0.42 / 1.39|
|continue vs all-in (32 bots, 10+ faced)|35%|19 pts (23)|11 / 33 / 62%|

Top preflop shover: 5.1 per 100. To see 5 events of one bot at the median takes about 890 hands (facing an all-in), 1,160 (postflop all-ins) and 5,000 (preflop all-ins). Within one match only a coarse type is learnable; a class prior must carry. Ours continued against 17 of 47 (IveyBot) and 8 of 45 (skantbot8) all-ins; field 38%.

## 6. Our bots in big pots

116 big showdown pots (IveyBot 67, skantbot8 49); mean equity at the money-in point 0.653 (aggressor 56 hands 0.78, +200.5k; caller 60 hands 0.54, +84.0k). Rules fixed first: caller "too loose" if equity against the field's shown range on the same line (street, size bin) is under price minus 0.03; aggressor "too thin" if under 0.47 against the field's calling range.

|verdict|n|chips|
|---|---|---|
|won or chopped, decision fine|75|+526.0k|
|behind and correctly priced|35|-211.3k|
|ahead and unlucky|1|-23.3k (skantbot8, set against two pair, 91%)|
|call too loose|4|-10.8k (river calls with one pair or air, IveyBot)|
|bet or shove too thin|1|+3.9k|

Totals, both bots: big pots +252.4k over 295 hands (showdown +284.5k in 116, won without showdown +39.2k in 11, folded -71.3k in 168); small pots -10.4k over 11,937 hands. All profit (+242.0k) is in big pots. Costliest recurring patterns (not proven errors): (1) marginal bluff-catch calls with air or one pair, equity within 0.12 of the price, on turn or river: 11 hands, -32.8k, 3 won (4 below price); (2) flop or turn stack-offs with air or a non-top pair, either role: 12 hands, -29.9k, 3 won. Both are small against +284k.

## 7. Stack-off guidance (calling a first shove, EV from equity against the shown range)

Break-even equity 49.6% (100 BB), 48.8% (30 BB). "100 BB" range = shown shoves over 40 BB (n=96); "30 BB" = 40 BB or less (n=80, mostly under 15 BB, so probably wider than a true 30 BB range). `bigpot_q7_call_ev.csv`.

|hand|equity at 100 BB|EV (BB)|equity at 30 BB (≤40)|EV (BB)|
|---|---|---|---|---|
|AA / KK / QQ|0.82 / 0.70 / 0.60|+66 / +42 / +21|0.84 / 0.76 / 0.67|+21 / +17 / +11|
|JJ / TT / 99|0.54 / 0.50 / 0.47|+10 / +1 / -6|0.63 / 0.59 / 0.57|+9 / +6 / +5|
|AKs / AKo / AQs|0.53 / 0.49 / 0.46|+6 / -1 / -7|0.61 / 0.58 / 0.55|+7 / +5 / +4|
|KQs / ATo / 66|0.39 / 0.38 / 0.40|-21 / -24 / -19|0.51 / 0.49 / 0.50|+1 / 0 / +1|

Profitable calls: **100 BB: AA to TT and AKs, 2.6% of combos** (bootstrap 1.4 to 3.9%). **30 BB (≤40): AA to 66, AKs to A9s, KQs, AKo to ATo, 9.5% of combos** (4.7 to 11.2%); the 9-hand 15 to 40 BB subset gives 88+, AKs-AJs, AKo (5%). Selection as in section 2.

Measurable behaviour that moves the range: (a) shover's own preflop shove rate. Above 40 BB, shovers with 1+ shove per 100 hands showed 47% of hands outside the top 20% (n=19); those under 0.3 per 100 showed none (n=26, median top 2%). Widen against 1+ per 100, call QQ+/AK only against under 0.3. Below 40 BB the rate barely matters (33 to 38% outside the top 20%). (b) Shoves under 15 BB are wide (median top 12%). (c) Heads-up shoves: median top 23%. Callers' own continue rate did not predict their shown hands. First shoves get called 27% (under 15 BB), 18% (15 to 40), 38% (40 to 100), 34% (over 100).

Postflop: callers are light (section 4), so value-bet and value-shove top pair or better; a called large river bet or shove is air only 4 to 7% of the time, so fold one pair to it unless the opponent is a measured heavy postflop shover (above 1.4 per 100, top decile).

## Where the sample is too small

Preflop all-in showdowns (176 hands; 15 to 40 BB cells 9 and 5; 17 re-shoves). Our bots: 116 pots, 6 flagged hands. Per-bot equity: 39 bots, 1 to 5 matches each. Section 7 ranges: 96 and 80 shown shoves.

## Commands

```
cd season2-handoff
for q in q1 q2 q3 q4 q5 q6 q7; do nice .venv/bin/python -m tools.real_analysis.bigpot_$q; done
```
Single process; first run builds a cache (2 min). Seeds fixed in the scripts.
