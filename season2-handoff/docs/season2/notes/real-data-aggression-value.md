# Did aggression earn real chips in season 1? Re-raises and seven other plays, from real hands

Data: 106 matches, 52,383 clean hands (loader `tools/real_logs.py` unchanged). Our two bots are removed as actors, and attempts whose first responder is ours are dropped (they fold 92 to 97% to re-raises). Net = acting bot's whole-hand stack change in big blinds, blinds included; "net vs fold" adds chips already committed at the decision. Intervals: 95% bootstrap over matches (1,000 resamples, seed 7). Only existing logs were read.

## Bottom line

1. **No bot re-raises "any hand".** Re-raises per chance (30+ chances): median 0.04, top decile 0.10 or more, maximum 0.31 (Lyra, 16 attempts); the largest sample, make_no_mistakes, is 0.14 (270 of 1,964). The bench policy (1.0) is far outside the data.
2. **Raw average re-raise: +2.2 BB per attempt [1.1, 3.4], n = 2,064. Frequent re-raisers (top decile, 18 to 22 bots, n = 640 to 788): +0.0 to +0.5 [-2.4, 1.8].** By frequency tercile the net falls: low +8.4, middle +5.5, high +1.2. Good cards explain most of the raw average.
3. **The money comes from the immediate fold; continued hands give it back.** Frequent re-raisers: 75% fold out for +2.9 BB each, 25% continue for -8.7 BB each. Break-even fold rate is 0.75, the field's rate. At the bench's 0.83 this gives about +0.9 per attempt (rough, assuming the continuation loss holds).
4. Aggression frequency correlates weakly with results (rho 0.2 for re-raise, steal, raise over limpers).

## 1. Plays, definitions, sample sizes

Chances are by non-our actors, attempts in brackets. "Frequent" = the bot's own frequency is in the top decile among bots with enough chances (30 for plays 1, 2, 6; else 15); cuts in `agg_t0_thresholds.csv`.

|play|definition (first decision of that bot)|chances (attempts)|
|---|---|---|
|1 re-raise|facing exactly one raise, no caller, no limper|39,398 (2,213)|
|2 steal|first in, CO, BTN or SB (BTN when heads-up)|76,684 (20,421)|
|3 raise over limpers|no raise yet, one or more limpers|12,453 (2,153)|
|4 squeeze|facing one raise and one or more callers|3,833 (174)|
|5 four-bet|the opener, facing one re-raise|2,454 (247)|
|6 flop bet by last preflop raiser|first flop decision, nothing to call|6,786 (3,158)|
|7 turn / river bet after a called bet|first decision, nothing to call, own single bet called on the street before|3,115 (2,004) / 1,742 (1,205)|
|8 raise over a flop bet|facing exactly one flop bet|5,683 (535)|

Responses: the opener's (plays 1, 5), the 3-bettor's (5) or the next player to act. "Folded out" = everyone else folded on that street and the hand ended.

## 2. Net per attempt, all eight plays (BB; `agg_t1_overview.csv`, `agg_t2_decomp.csv`)

|play|n|net, all actors|share folded out|net folded / continued|frequent n (bots)|net, frequent actors|net vs fold, frequent|
|---|---|---|---|---|---|---|---|
|1 re-raise|2,064|2.20 [1.06, 3.43]|0.72|3.13 / -0.26|640 (18)|0.02 [-2.82, 1.77]|0.84|
|2 steal|19,819|1.00 [0.76, 1.27]|0.57|1.23 / 0.70|7,563 (22)|0.82 [0.43, 1.21]|1.10|
|3 over limpers|2,100|0.87 [-0.13, 1.94]|0.38|1.54 / 0.45|445 (14)|-0.04 [-2.00, 1.51]|0.71|
|4 squeeze|162|2.40 [-2.28, 7.01]|0.52|5.53 / -0.98|39 (8)|5.51 [-1.97, 13.23]|6.36|
|5 four-bet|224|8.92 [0.18, 17.35]|0.41|11.23 / 7.31|40 (6)|-0.55 [-30.92, 23.44]|2.77|
|6 flop c-bet|2,848|4.87 [3.81, 6.05]|0.55|3.73 / 6.24|428 (7)|2.64 [0.95, 3.65]|5.36|
|7 turn bet|1,899|6.57 [4.25, 8.95]|0.35|6.87 / 6.41|110 (5)|6.11 [0.64, 11.62]|11.75|
|7 river bet|1,161|10.04 [6.98, 13.61]|0.36|13.70 / 8.00|130 (2)|1.18 [-6.83, 15.07]|10.72|
|8 raise over flop bet|478|3.73 [-2.09, 9.97]|0.33|6.70 / 2.25|85 (10)|-1.65 [-10.06, 11.11]|1.05|

Too small to conclude: squeeze, four-bet, flop raise (frequent n under 100, intervals span zero), river bet (2 frequent bots). Only steal and flop c-bet are clearly positive for frequent actors.

## 3. Play 1, the re-raise

By size (multiple of the open; `agg_t4_p1_size.csv`; opener fold rate is the field's, see section 5):

|size|n all|net all|n top tercile|net top tercile|n frequent|net frequent|
|---|---|---|---|---|---|---|
|up to 2.2|124|-4.53 [-12.5, 1.3]|52|-0.28 [-12.2, 6.4]|48|-1.93 [-18.3, 3.4]|
|2.2 to 3|728|2.55 [0.73, 4.40]|388|1.19 [-1.17, 3.42]|163|-0.44 [-5.9, 4.7]|
|3 to 4|817|2.09 [0.08, 4.04]|549|0.92 [-1.53, 2.73]|390|0.44 [-3.4, 2.8]|
|above 4|325|3.93 [-0.06, 8.20]|240|2.10 [-0.69, 4.62]|30|3.08 [1.93, 4.92]|
|all-in|70|3.71 [-1.10, 10.51]|27|1.23 [-8.2, 14.0]|9|-9.34 [-22.6, 1.6]|

No size separates itself for frequent actors; above 4 (n = 30) and all-in (n = 9) are too small.

Splits (all / frequent): 5-6 players +1.39 / -0.34, 3-4 +2.66 / -0.81, heads-up +2.49 / +1.11; BB +2.04 (n 1,268), SB +3.34 (493), BTN -0.29 (213). By opener response: fold (75%) +2.93; call (15%) +5.24 all but +0.88 frequent (n 97); raise again (10%) -8.00 all and **-28.7 [-52.5, -10.9] frequent (n 43)**.

Very frequent cut (`agg_t18_p1_vfreq.csv`): freq 0.14 and up, 7 bots, 175 attempts: -1.97 [-12.3, 2.9], net when continued -15.0.

Opener type (leave-one-out fold rate, `agg_t7_p1_opener_class.csv`): against openers folding 80% or more (n = 1,138; frequent 412) frequent re-raisers made +2.02 [0.86, 3.03]; 50 to 80% (frequent n = 117) -0.64 [-6.7, 3.6]; under 50% (n = 36) +0.30 [-10, 11]. Only the 80%+ class has enough data.

## 4. Confound handling, three ways

(a) Frequency terciles (`agg_t3_terciles.csv`; net low / middle / high): re-raise 8.4 / 5.5 / 1.2; steal 4.4 / 0.9 / 0.9; flop c-bet 5.8 / 5.5 / 4.1; over limpers -1.6 / 1.2 / 1.0; turn bet 5.5 / 5.1 / 8.3. (b) Fold versus continued: see tables; frequent re-raisers gain 2.16 per attempt from folds and lose 2.14 from continued hands. (c) Frequent actors with match bootstrap: overview table. One bot (make_no_mistakes) is 270 of 640 frequent re-raises.

## 5. Response side (`agg_t10_response.csv`, `agg_t11_response_by_size.csv`)

Fold / raise again / call of the first responder. Spread = true sd of fold rate across bots (beta-binomial, bots with 10+ responses). Flat = share of bots (15+ responses) whose fold is flat in size (likelihood-ratio test of a logistic fit, p at least 0.05).

|play|responses|fold|raise again|call|true sd|bots tested|flat, of bots with variation|
|---|---|---|---|---|---|---|---|
|1 re-raise|2,050|0.75|0.10|0.15|0.19 (50 bots)|36|31 of 33 (94%); 3 never or always fold|
|2 steal|19,792|0.74|0.06|0.20|0.20 (176)|159|106 of 128 (83%)|
|3 over limpers|2,100|0.68|0.04|0.28|0.29 (53)|34|20 of 28 (71%)|
|4 squeeze|162|0.72|0.10|0.18|too few|1|no test|
|5 four-bet|218|0.43|0.38|0.19|too few|1|no test|
|6 flop c-bet|2,779|0.57|0.05|0.37|0.26 (64)|38|26 of 36 (72%)|
|7 turn bet|1,896|0.36|0.09|0.56|0.20 (56)|32|25 of 31 (81%)|
|7 river bet|1,147|0.35|0.08|0.56|0.19 (32)|17|14 of 17 (82%)|
|8 flop raise|473|0.34|0.21|0.46|0.27 (8)|5|2 of 4 |

Field fold rate to a re-raise by size: up to 2.2 0.67 (n 123), 2.2 to 3 0.75 (721), 3 to 4 0.77 (814), above 4 0.76 (324), all-in 0.75 (68). The within-bot test has weak power at 15 to 30 responses, so "flat" means "no detectable dependence". Bots differ (true sd 0.19): a mean of 0.75 hides openers at 0.3 and at 1.0.

## 6. Did aggression pay across bots? (`agg_t12_spearman.csv`, `agg_t13_top10.csv`)

Bots with 300+ hands and enough chances; result = chips per hand = BB per 100 hands; intervals bootstrap over bots. Nine tests: only the steal passes a Bonferroni cut (p under 0.0056).

|play|bots|Spearman rho|95% CI|
|---|---|---|---|
|re-raise|154|0.20|[0.04, 0.35]|
|steal|157|0.23|[0.08, 0.38]|
|over limpers|113|0.25|[0.06, 0.43]|
|squeeze|72|0.07|[-0.17, 0.31]|
|four-bet|46|0.16|[-0.12, 0.44]|
|flop c-bet|63|0.18|[-0.08, 0.42]|
|turn bet|48|0.13|[-0.16, 0.40]|
|river bet|19|0.08|[-0.40, 0.54]|
|flop raise|87|0.03|[-0.17, 0.24]|

A modest positive link for preflop aggression, none measurable for the rest. It does not show that aggression pays: stronger bots may just open and re-raise more.

Ten most frequent re-raisers (30+ chances):

|bot id|name|chances|attempts|freq|net/attempt|overall BB/100|
|---|---|---|---|---|---|---|
|a636d362|Lyra|52|16|0.31|4.73|149.7|
|33127409|gems_VC2|177|51|0.29|-0.41|48.8|
|2b9693d5|jew|136|37|0.27|3.03|139.7|
|48a94c8c|RAASCLART_BOMBACLART_BLUDCLART|65|13|0.20|3.48|-41.6|
|95c73c54|Evo-Kid|97|16|0.16|-21.69|39.6|
|0594747f|Foldilocks|165|27|0.16|5.34|-20.9|
|482ea98c|Elendil|68|11|0.16|(n/a)|32.3|
|52469292|Moneymaker|117|17|0.15|-23.35|-100.3|
|c313e7a1|make_no_mistakes|1,964|270|0.14|1.18|11.8|
|2a48080d|PokeyDokey v3.3|68|9|0.13|-12.06|-57.0|

Six of ten earn a positive overall result. Only gems_VC2, Foldilocks and make_no_mistakes have 25+ attempts (-0.4, +5.3, +1.2 per attempt); the rest are anecdotes.

## 7. Opportunities per 100 hands and rough ceiling (`agg_t14_ceiling.csv`)

Ceiling = chances per 100 hands per seat (weighted by seat-hands) times frequent-actor net per attempt. Rough: it assumes every chance earns the frequent actors' average (marginal attempts earn less, per the terciles); rows overlap, so do not add them.

|play|chances/100: 5-6 / 3-4 / 2 players|frequent net/attempt|ceiling BB/100, net [CI]|ceiling BB/100, vs fold [CI]|all-actor ceiling (selection)|
|---|---|---|---|---|---|
|1 re-raise|23.5 / 23.6 / 22.1|0.02|0.5 [-55, 42]|19.5 [-38, 59]|51.2|
|2 steal|31.3 / 55.2 / 50.0|0.82|37.1 [19, 56]|50.0 [30, 68]|45.4|
|3 over limpers|8.6 / 7.1 / 5.5|-0.04|-0.3 [-14, 11]|5.2 [-9, 17]|6.4|
|4 squeeze|3.8 / 1.9 / 0|5.51|12.5 [-5, 31]|14.4 [-2, 35]|5.4|
|5 four-bet|1.4 / 1.3 / 1.8|-0.55|-0.8 [-39, 35]|4.0 [-34, 43]|12.9|
|6 flop c-bet|3.7 / 4.0 / 4.8|2.64|10.6 [4.5, 15]|21.5 [17, 25]|19.5|
|7 turn bet|1.5 / 1.8 / 2.8|6.11|11.3 [0.5, 20]|21.6 [11, 32]|12.1|
|7 river bet|0.9 / 1.0 / 1.5|1.18|1.2 [-9, 15]|11.0 [7, 27]|10.3|
|8 flop raise|2.7 / 3.3 / 4.9|-1.65|-5.5 [-37, 30]|3.5 [-27, 41]|12.6|

The bench figure (+65 BB/100) matches the all-actor re-raise ceiling here (+51), which is selection-inflated. The frequent-actor ceiling is 0.5 [-55, 42] net and 19.5 [-38, 59] over folding: not separable from zero. Whether the bench uses the same accounting is unchecked. The steal is the one play frequent actors clearly profit from (+0.8 net, +1.1 over fold), because there are 45 chances per 100 hands.

## 8. What would punish a bot that re-raises every open (`agg_t16_punishers.csv`)

- **The continued hands, not a few named bots.** 25% of re-raises are not folded; frequent re-raisers lose 7 to 9 BB per attempt there (15 BB at frequency 0.14+). 15% are calls (and the field calls down: it folds only 35 to 36% to turn and river bets) and 10% raise back (-8.0 all actors, -28.7 frequent).
- Of 58 openers with 8+ observed re-raises: 4 (7%) raise back 20% or more (Evo-twenty, Bot1, Yunfei_8, CallMeMaybe); 7 (12%) call 40% or more (Evo-twenty, CallMeMaybe, jew, Quad Erat Demonstrandum, all_the_love, speagle_1_12, slop3); 9 (16%) fold under half. Their pooled net per re-raise was positive (+6 to +17 BB): selection, and too few hands to read.
- Table size does not matter much; the spread of opener fold rates does: only the 80%+ folders pay frequent re-raisers.

## 9. Caveats

- Only showdown cards are known, so card strength cannot be controlled; own frequency is the proxy. One bot holds 42% of frequent re-raise attempts.
- Selection runs both ways: low-frequency means are inflated by strong hands; high-frequency bots may be weak.
- Net is whole-hand chips, not split by street; the first responder defines the response.
- The frequent cuts (top decile, then 0.14) came from frequency alone, but I looked at both. Bot id = one program across matches.

## Commands

```
cd season2-handoff
.venv/bin/python -I tools/real_analysis/agg_extract.py     # 164,285 opportunity rows -> data/real_s1/analysis/agg_events.csv (7 s)
.venv/bin/python -I tools/real_analysis/agg_analyze.py     # 18 tables agg_t*.csv + agg_output.md (6 s)
```
Spot check: four hands (two re-raises, two later-street bets) traced by hand against the raw action log; positions, sizes and net matched.
