# Busts, collectors and a calling rule, from real season 1 matches

Data and exclusions as in `real-data-endgame-and-deaths.md` (106 matches, `hands_ok` hands only, bust counts agree: 409 located, 203 callers / 141 aggressors / 65 blind-forced). Bust timing, all-in stack in BB and bust-vs-VPIP are already there; not repeated. Commands (single process each, outputs in `results/real_analysis/bust_q*_out.txt`):
`cd season2-handoff; for q in q1 q2 q3; do nice .venv/bin/python -m tools.real_analysis.bust_$q; done` (code `tools/real_analysis/bust_common.py`, `bust_q1.py`, `bust_q2.py`, `bust_q3.py`; per-bust and per-decision rows in `results/real_analysis/bust_events.csv`, `bust_collectors.csv`, `bust_q3_decisions.csv`). Intervals: 95% bootstrap over matches (Q1, Q3) or bots (Q2).

## 1. Shape of every bust

|share of busts|400-hand (72 busts, 22 matches)|800-hand (337, 78 matches)|all (409)|
|---|---|---|---|
|money in preflop (blind-forced included)|49%|40%|42% (37-46)|
|money in after the flop|51%|60%|58% (54-63)|
|forced by a blind post|19%|15%|16%|
|busting player made the last raise|35%|34%|35% (30-39)|
|busting player called|46%|50%|50% (45-54)|
|start-of-hand stack: 10 BB or less / 10-30 / 30-60 / over 60|36 / 6 / 6 / 53%|27 / 16 / 12 / 46%|29 / 14 / 11 / 47% (n=381 chip-tracked)|
|lost over half its stack in the previous 20 hands|43%|38%|39% (34-44)|

Players dealt in at the bust: 2 / 3 / 4 / 5 / 6 players = 45 / 74 / 91 / 96 / 103 busts (mean 4.3; 400-hand 4.7, 800-hand 4.3). Start stack median 50 BB (quartiles 8 and 99.5). Postflop callers are the biggest cell (148, 36%). Three numbers: **58% after the flop, 50% by calling, 39% had lost half their stack in the 20 hands before** (47% started the bust hand with over 60 BB).

## 2. Who collects

Collected = a bot's net chips (payout minus chips put in) in hands where another player busted, per 100 hands dealt in.  Share = collected / the bot's net over the same hands. 160 bots have 300+ hands, 47 have 1,000+.

|bot|hands|collected, BB per 100 hands|rank among 1,000+ hand bots|collected / total result|
|---|---|---|---|---|
|IveyBot|6,869|15.7|16 of 47|0.54|
|skantbot8|5,363|10.1|22 of 47|1.28|
|best (BussBot, +ev, Evo-Kid)|1,000-2,000|44|1-3|0.55-1.1|

Ours are upper-middle collectors. Among 68 bots with a positive total, collecting is a median 54% of it (pooled 70%). Spearman, bots with 300+ hands, collected per 100 hands vs habit, bootstrap over bots:

|habit|n bots|rho|95% interval|
|---|---|---|---|
|calling all-ins (calls / decisions facing one, 10+ faced)|33|+0.42|+0.08 to +0.71|
|calling bets of half the effective stack or more (20+ faced)|28|+0.38|+0.02 to +0.66|
|VPIP|104|+0.34|+0.15 to +0.50|
|c-bet|91|+0.31|+0.12 to +0.50|
|shoves per 100 hands|160|+0.31|+0.15 to +0.44|
|PFR / 3-bet|104|+0.19 / +0.18|both include 0|
|fold to 3-bet / fold to c-bet|84|-0.16 / -0.12|include 0|
|went to showdown, won at showdown|103|-0.06 / +0.09|include 0|

**Strongest: calling all-ins, +0.42 (+0.08 to +0.71), thin (33 bots).** The better-supported habit is loose play (VPIP +0.34, shoves +0.31). Caution: collected chips are mechanically linked to total result (rho +0.48) and chip leaders call more; association only. Against total result per hand, all-in calling is +0.18.

## 3. The calling rule, priced

**Cards are not "known" for most decisions.** Hole cards exist only at showdown (`my_decisions` is empty in every hand, `real-data-seed-reconstruction.md`). Our cards are known in the calls (we went to showdown, and so are the opponent's) and never in the folds. So the rule is priced exactly where it removes a call, and by model where it adds one.

Decisions: our two bots, 26 chip-tracked matches, 11,505 hands dealt in; facing a bet or raise whose street total is at least half the effective stack (smaller of our and the bettor's chips at street start); to_call over 0. 182 found: 119 heads-up call/fold (35 calls with both hands shown, 84 folds with ours hidden), 43 multiway (excluded: equity against one range misprices them), 20 raises, shoves or checks (the rule leaves them alone). Our preflop call share is 0 to 5%, postflop 43-45%.

Rule as specified: opponent's rate of large bets in the same situation (opening a bet, or raising) on that street in this match before this hand, shrunk to the field rate (other matches) with weight 5, gives X; range = top X% by equity against a random hand on the board; call if equity against that range beats C/(P+C) plus margin. Median X is 1.5% (p10 0.1%, p90 10%).

|margin|calls the rule removes (of 35 known)|calls it adds (expected, of 84 folds)|value, BB per 100 hands (95% CI by match)|even / odd match parity|
|---|---|---|---|---|
|**3 points**|**26 (8 won, 18 lost)**|**1.7**|**+1.0 (-4.3 to +6.4)**|-1.1 / +3.0|
|0 (sensitivity)|26|2.2|+1.0 (-4.2 to +6.4)|-1.1 / +3.0|
|6 (sensitivity)|26|1.0|+0.9 (-4.4 to +6.3)|-1.1 / +2.9|

Value = real chips on removed calls (exact: the 26 lost 7,847 chips net, +0.7 BB/100) plus modelled adds (about +3.9k chips, from 60 random hands per fold, bot assumed to call the top c share by the same equity). Nothing was chosen after seeing outcomes (rule, prior and margins fixed beforehand), so no half-split choice was needed; parity columns show instability only. The rule is nearly fold-everything.

**Calibration check (why the range is wrong).** On the 35 known calls the implied range gives our hand 0.20 equity on average; against the opponent's actual hand it was 0.44 (MC). Large bettors hold much wider hands than the top 1.5%. A variant that scores every decision by the model's own EV shows +6.9 (+3.8 to +10.7) BB/100; it contradicts the real chips and rests on that miscalibrated range, so it is not used. Our 35 calls made +99k chips (+8.6 BB/100).

**Verdict: not worth building.** +1.0 BB/100 sits on the 1 BB bar and its interval (-4.3 to +6.4) includes zero; at 119 decisions in 26 matches the data cannot resolve a gain under about 5 BB/100.

## 4. The 20 hands before a bust

Of 389 busters with 5+ hands in the window, compared with a same-hand control (another live bot, same match): 17% made an open-shove (all-in as first aggression) vs 8.5% of controls; 17% called a large bet vs 11%; 6% raised preflop in over 40% of hands (control 9%); 12% played over half their hands (control 14%); 19% played under 10% (control 15%). Mean VPIP .275 vs .286, PFR .150 vs .170. So busters were not raising every hand; they were slightly tighter, twice as likely to open-shove, a little likelier to call big, and 40% had already lost half their stack (control not computed).
