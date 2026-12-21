# Flop over-folding: diagnosis

Line numbers are `s9/legacy_base.py`. Develop opponents only (house neutral, tight, loose, aggressive at e0/e1, plus the reference-bot table), 240 matches x 400 hands, 8 seeds, all six seats, subprocess mode. 5,095 flop, 2,416 turn, 1,216 river decisions facing a bet. The instrumented copy is identical to the unmodified base in 60 of 60 matches (`per_hand_net`).

## 1. Trace: five flop folds
Common path: equity is a 300-sim Monte Carlo against `aggressor_likely_range` (1860-1863). Any single flop bet gives tier "medium" (1154-1156), "strong" on a paired board (1158-1161). `_narrow_range` (1201) keeps the tier's list (1026-1035) intersected with the base range, plus sets, top pair with a T+ kicker at half weight, and flush combos (1044-1080). Then `required_eq = pot_odds + 0.1015 + variance + 0.0134` (2007). Raise needs 0.7687 (2009), call needs `eq >= required_eq` (2020), else fold (2053).

|hand, board, bet/pot|range assumed|est|true vs bettor|pot odds, required|
|---|---|---|---|---|
|4h7h, Ks3s8d, .75|BTN open, medium: TT+, AJs+, AKo, KQs, 33, 88, KT/KJ half|.03|.03 (Kc9d top pair)|.300, .415: correct fold|
|2h5d, 5c9d9s, .43|LJ open, strong: JJ+, AK, 9x|.28|.00 (8h9h trips)|.231, .346: fold, estimate too high|
|JcTd, Qd4c8d, .66|BTN open, medium (above)|.28 (un-narrowed .40)|.69 (5d7h draw)|.285, .400: fold, +EV call|
|AhJc, 8h3d2s, .75|BB defend range; premium list misses it, so only 22, 33, 88, 8x half|.10 (un-narrowed .58)|.76 (QdTs air)|.300, .415: fold, +EV call|
|2d7h, 3s9s2h, .66|BTN open, medium|.30|.17 (TsTh)|.285, .399: fold by buffer, still right|

## 2. Bias (estimate minus true equity vs the bettor's real hand, flop)
Overall **-0.068** (SE .003); folds only -0.085. Mean estimate .213, true .281, un-narrowed base range .353. The estimate is too extreme: estimates under .05 are truly .15, over .60 truly .70.
- Hand class: ace high **-0.137**, top pair -0.088, nothing -0.075, middle/bottom pair -0.052, draw -0.039, overpair -0.064 (n=55), two pair+ +0.012.
- Bet size (of pot): <.45 -0.170, .45-.8 -0.065, .8-1.2 -0.012, >1.2 -0.083.
- Type: ref -0.238, aggressive -0.107, loose -0.059, neutral -0.044, tight -0.015.
- Base range: limp -0.248, BB/SB defend -0.126, open (RFI) -0.066. Tier: strong -0.130, medium -0.075.

Range, % of bettor hands (two pair+, overpair, top pair, mid/bottom pair, draw, ace high, air): assumed 20/16/25/18/6/12/2; actually bet 17/11/25/7/27/5/8. The bot never expects draws or air, which are 35% of real bets, and overweights pairs.

## 3. Price
Fold rate 6.9 per 100 hands (86% of bets faced); real events 11.2.

**Calling every folded spot loses.** Pot-odds EV (true equity against all live hands, no later streets), BB/100 [95% CI, bootstrap over matches]: neutral -7.5 [-9.3,-5.7], tight -7.7 [-9.3,-6.1], loose -5.8 [-7.4,-4.1], aggressive -3.7 [-5.5,-2.0], ref +2.7 [-0.1,5.9], all -4.4 [-5.4,-3.3]. Replay (`callflop`, same seeds), hand-matched on 2,227 identical decisions: neutral -4.9 [-8.6,-1.2], tight -6.5 [-10.6,-2.1], loose -6.1 [-10.4,-1.9], aggressive -3.7 [-7.1,0.1], ref -2.1 [-4.6,0.4], all -4.7 [-6.3,-2.9]. Whole-match totals agree but are noisy (all -8.1 [-13.9,-2.3]). 63% of forced calls fold again later.

**Selective calling is worth little.** Perfect knowledge of which folds are +EV: +5.3 BB/100 (1,125 of 4,405 folds). Achievable by correcting the estimate (rule N0 below), pot-odds EV: neutral -0.8 [-1.8,0.1], tight -0.5 [-1.0,0.0], loose +0.7 [-0.5,2.0], aggressive +1.9 [0.9,3.0], ref +4.5 [2.2,7.2], all **+1.1 [0.5,1.8]**. The real 14.5 BB/100 is not reproduced here.

## 4. Cause
Of the 1,125 +EV folds, 70% of the EV sits where the estimate is below pot odds, 30% between pot odds and the required level. Rules re-run offline (reproduce logged decisions 5,095 of 5,095), share of that EV recovered:
- N0, equity against the un-narrowed range (skip 1201): **59%**, fold rate 6.9 to 5.0.
- N1, dry-board lists on every board (1033-1035): 23%.
- N2, no "strong" tier on paired boards (1158-1161): 4%.
- Drop the 0.10 buffer alone (2007): 30%; fold rate 5.9. Both: 3.5, near the field's 3.3, but only +0.7 BB/100.
Threshold tuning cannot do it alone: 85% of folds have an estimate below pot odds. The branches at 2030 and 2046 are dead (`variance_term` > 0 always, min 8e-7; 0 of 5,095 fire).

**Verdict: mainly one upstream calculation** (range narrowing feeding 1863), with the 0.10 buffer a smaller, separate second. Replay with narrowing off on the flop (`nonarrow`): -3.5 [-8.6,1.3] BB/100, so no realised gain either.

## 5. Turn and river
|street|fold % of bets faced|folds/100 hands|bias|blanket-call EV (chips)|
|---|---|---|---|---|
|flop|86|6.9|-0.068|-96|
|turn|83|3.1|-0.082|-81|
|river|77|1.5|-0.044|-590|
Turn matches the flop (ace high -0.156, middle pair -0.116). River bias is half as large and top pair is over-estimated (+0.21, n=77); the river uses the MDF rule (1758-1778).

## 6. Unsure
House agents are not the real field; fold-rate and leak size differ. Pot-odds EV ignores later streets and implied odds. 300-sim noise is about 0.03. 824 flop decisions have tier "none" (no postflop raise found) and are unexplained. The hand-matched replay keeps only decisions identical in both arms (half). Intervals treat matches as independent.

## 7. Commands (from `season2-handoff/`)
```
.venv/bin/python experiments/flopfold/freeze_src.py; .venv/bin/python experiments/flopfold/patch_src.py
.venv/bin/python experiments/flopfold/build.py $PWD/experiments/flopfold/logs/main
.venv/bin/python experiments/flopfold/run_matches.py 8 400 base,callflop flopfold_main
.venv/bin/python experiments/flopfold/run_matches.py 8 400 nonarrow flopfold_nonarrow
cd experiments/flopfold/analysis; ../../../.venv/bin/python hindsight.py ../logs/main enriched_main.jsonl 5
../../../.venv/bin/python cf.py enriched_main.jsonl enriched_cf.jsonl 6; ../../../.venv/bin/python cfreport.py
../../../.venv/bin/python report.py enriched_main.jsonl flopfold_main:base flopfold_main:callflop flopfold_nonarrow:nonarrow
../../../.venv/bin/python direct.py ../logs/main ../logs/main_callflop flopfold_main; ../../../.venv/bin/python extra.py; ../../../.venv/bin/python trace.py
```
