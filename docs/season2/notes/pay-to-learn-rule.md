# Pay-to-learn rule: should an exactly optimal rule replace the hand-made one? (offline, exact)

**Verdict: keep the current rule (A).** The bar was fixed before the runs: at the realistic horizon, C must (1) close at least 15% of the A-to-oracle gap on real TEST bots and (2) lose no more than A at p = 0. At n = 20 C closes 6.2% and loses 0.01 BB more than A at p = 0. It fails both parts. B alone is worse than A.

## Setup (all numbers reproducible from the commands below)
- Cells: the 99 (hand group, position, base action) cells of `s9/ev_tables.py` (unrescaled; V_alt = 0 for base fold, V_call for base call, cells with no V_call dropped). Weights are how often each cell occurred as an eligible lone open in the 299 house rec matches (79% base call). G > 0 in 95% of the weight; C < 0 in 0.5%.
- A: q = (folds + 0.6444*2)/(tries + 2). B: posterior mean under the fitted Beta. C: the DP. D: Thompson, the try probability is the exact Beta tail per cell. O: knows p.
- Prior: beta-binomial maximum likelihood on the 167 real FIT bots that faced at least one re-raise (2,302 re-raises, 1,643 folds). The likelihood integrates each bot's own count, so small bots count less. **Beta(0.737, 0.616)**: mean 0.545, a+b = 1.35, sd 0.32 (U-shaped). The pooled event rate is 0.714. Bots with at least 10 chances fold more (fit on those: Beta(1.63, 0.78), mean 0.677), so small-sample bots fold less.
- Truth for (i): the 23 real TEST bots with at least 10 chances, each at its measured rate (unweighted mean of totals).
- Exact evaluation: forward distribution over (tries, folds); no simulation for the tables. Units: BB. Regret = oracle total minus policy total.

## Recursion check
The recursion is correct as written (no correction): the cell is seen before the choice, not trying leaves (a, b) unchanged, and trying gives G with a+1 or -C with b+1. Checks: against an independent tree enumeration (2 cells, n <= 4, 9 start states) max difference 2.8e-14. V(a0,b0,20) = 1663.60 chips and the exact prior-integral of the forward evaluation of C = 1663.60. Simulation, 200,000 runs, seed 20260615: 1661.1 +- 5.9. The try rule reduces to "pbar*(G+C) - C > lam(f,s,n)" with lam = V(n-1) - E[V(n-1) next], so one scalar per state.

## Regret against the oracle, BB per opener (house cell mix; prior fitted on all FIT bots)
| truth | n | oracle total | A | B | C | D | C gap closed vs A |
|---|---|---|---|---|---|---|---|
| TEST bots | 5 | 7.98 | 1.68 | 2.61 | 1.91 | 3.19 | -14% |
| | 10 | 15.96 | 2.60 | 4.04 | 2.79 | 4.90 | -7% |
| | **20** | 31.92 | 3.81 | 5.95 | 3.57 | 7.04 | **+6%** |
| | 40 | 63.85 | 5.26 | 8.21 | 4.67 | 9.50 | +11% |
| p = 0.83 | 10 / 20 / 40 | 17.9 / 35.8 / 71.7 | 2.94 / 4.73 / 6.73 | 4.90 / 7.97 / 11.5 | 3.39 / 4.44 / 5.66 | 5.20 / 7.99 / 11.1 | -15 / +6 / +16% |
| p = 0 | 5 | -0.39 | 4.59 | 2.96 | 3.63 | 6.29 | +21% |
| | 10 | -0.78 | 5.53 | 3.49 | 4.39 | 8.56 | +21% |
| | **20** | -1.57 | **6.20** | 3.86 | **6.21** | 10.90 | **-0.2%** |
| | 40 | -3.13 | 6.84 | 4.39 | 7.31 | 13.12 | -7% |
| p = 0.3 | 10 / 20 | -0.01 / -0.02 | 4.04 / 5.27 | 2.71 / 3.55 | 3.77 / 5.48 | 6.28 / 9.16 | +7 / -4% |
| p = 0.5 | 10 / 20 | 1.78 / 3.56 | 1.99 / 3.23 | 1.67 / 2.91 | 2.37 / 3.72 | 3.79 / 6.25 | -19 / -15% |

Base net (no tries) is -0.095 BB per opportunity.

## Realistic horizon
At house tables an opener gives 16.3 eligible opportunities per 400-hand match on average (median 10 for openers that had any, p90 47). The base hero plays 245 of the 400 hands on average (it busts), so a hero that stays alive sees about 26 (33 per 100 hands x 4 / 5 openers). At the reference table there are 16.8 per match in total, spread over three openers: aggressor 13.6, shark 5.0, template 2.5. **Realistic column: n = 20** for house and real-field tables, fixed before reading the table above; n = 10 is the median opener and the reference-table value. C fails at n = 10 as well (-7%).

## Robustness of C (regret, BB)
| truth, n | believes n/2 | true n | believes 2n | A |
|---|---|---|---|---|
| TEST, 20 | 4.53 | 3.57 | 3.23 | 3.81 |
| p = 0.83, 20 | 6.22 | 4.44 | 3.72 | 4.73 |
| p = 0, 20 | 4.70 | 6.21 | 6.80 | 6.20 |
Wrong prior is the p = 0.83 and p = 0 rows (true bots all at one value): C is better than A at 0.83, equal at 0 for n = 20 and worse beyond. Believing a longer horizon helps against folders and hurts against a never-folder.

## Sensitivity (does the verdict depend on my choices?)
Prior from bots with 5+ or 10+ chances (`sens.txt`): C closes 18.5% and 30.8% at n = 20 on the TEST bots with 10+ chances, but loses 0.96 and 4.2 BB more than A at p = 0, and its gain disappears when the TEST set includes bots with 1+ chances (-0.3%, -22%). Reference-table cell mix, primary prior: 16.3% gap, p = 0 worse by 0.28 BB. **No prior and no cell mix passes both parts.** The gain exists only when the prior is fitted on the same selected high-count population as the test.

## Limits
Tries are the only information here; the shipped engine also learns from the opener's answers to other seats' re-raises, so real learning is faster than modelled for both A and C. Responses are assumed independent of cell. Table values are unrescaled.

## Commands (from season2-handoff; 1 process, 35 s)
```
.venv/bin/python tools/oppmodel/learn_data.py     # inputs.json: cells, Beta fits, TEST rates, horizons
.venv/bin/python tools/oppmodel/learn_eval.py check | main | robust | sens
```
Outputs in `results/experiments/learn_index/` (`check.txt`, `main.txt`, `robust.txt`, `sens.txt`). No `learn_index.py` was written (bar failed).
