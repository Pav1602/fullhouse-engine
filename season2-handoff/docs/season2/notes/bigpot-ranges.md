# Big-pot ranges from real showdown lines, and whether more clock helps

**Verdict: not worth building.** Against the fixed bar, E and R cut our bot's equity error by about a fifth (E 19.7%, R 21.5%), not a third. They also match the existing frequency model F, and R adds nothing to E. The estimate is range-limited, so more clock buys nothing.

## Setup
- Data: the 110 clean real matches of `tools/ghost/data.py:load_real`. Split by parity of the match id (`int(uuid hex,16) % 2`): FIT 57 matches, TEST 53. Both halves are used only as stated below.
- **Decision** (unit of test): player P calls a bet or raise by O on any street; both hands are shown; the hand is big (contested pot of 5,000 chips or more, or any all-in). Equity is P's hand against O alone, so a multiway call is scored pairwise. Reverse rows score O's hand against P's calling range and are used for accuracy only.
- **Line L**: street; role (bettor or caller); size bucket of the street-total bet over the pot at street start (<0.4, 0.4-0.8, 0.8-1.3, >1.3; preflop raise-to over 8 BB) or all-in; raises on the street (1 or 2+); preflop raise level (limp, open, 3-bet, 4-bet+); players still in (2 or 3+); did the player bet earlier on a postflop street. Code: `bpr_common.py:line_of`.
- **Strength** of a hand: its percentile among all hands on that board, in 10 deciles. This uses the `s9/ghost.py` strength, which counts draws; preflop uses the eq3 class order. A line's range gives each combination weight p_L(decile) divided by the combinations in the decile.
- **Selection**: tables come only from shown hands. Bets that won uncontested, or that folded to a raise, are absent, so bettor tables lean strong. I did not reweight. TEST has the same selection, so the scores show only part of the live bias. Thin cells are merged upward over a 7-level chain, dropping prior-street aggression, then players, preflop level, raises, size, role. At each level p = (counts + k p_parent)/(n + k). k_E = 5, chosen by 2-fold cross-fit on FIT over {2..300}. 84% of TEST decisions land in a full-line cell with at least 10 FIT observations, 68% with at least 30.
- **Estimators**: U uniform. F ghost ranges, population frequencies C rebuilt from my FIT only (beta 0.1, tau 0.2 from the older `fit_real.json`; a small overlap with that older split is possible). E the line table. R: p_R is proportional to max(0, p_E/rho + (1-1/rho)/10). Here rho = ((x + k r)/(n + k))/r. x/n is the player's own aggressive actions per decision (bettor line) or calls per decision facing a bet (caller line) on that street, in earlier hands of the same match only. r is the FIT field rate. The single constant is k = 300, chosen on FIT (MAE 0.1985 against 0.1988 with no adjustment). B: our bot's `eq`, by replay (`tools/replay_s1`, regime A). The module's equity functions are wrapped and the last call inside `decide` is taken. Postflop only; the `eq` is always against the aggressor range (`kind` = range for all 58). B exists for 58 of the decisions, from 10 matches (flop 22, turn 20, river 16).
- **Rule fixed before scoring TEST**: against B if it has at least 50 decisions, else against U. This was set in my working notes, not in a file. B has 58, so B applies.

## Line tables (FIT, any pot size; selected rows; full: `results/real_analysis/bpr_line_tables.csv`)
Strength percentile on the board: 0.5 is the median hand.

| street | role | size | n | mean pct | top 20% | bottom 40% |
|---|---|---|---|---|---|---|
| preflop | bettor | <=3.2 BB | 1256 | 0.73 | 0.46 | 0.08 |
| preflop | bettor | all-in | 55 | 0.86 | 0.82 | 0.04 |
| preflop | caller | all-in | 55 | 0.76 | 0.62 | 0.09 |
| flop | bettor | 0.4-0.8 | 485 | 0.68 | 0.41 | 0.16 |
| flop | bettor | all-in | 38 | 0.90 | 0.87 | 0.00 |
| river | bettor | 0.4-0.8 | 343 | 0.71 | 0.45 | 0.13 |
| river | bettor | 0.8-1.3 | 157 | 0.83 | 0.69 | 0.03 |
| river | bettor | all-in | 70 | 0.85 | 0.81 | 0.03 |
| river | caller | 0.4-0.8 | 348 | 0.61 | 0.17 | 0.17 |
| river | caller | all-in | 73 | 0.76 | 0.56 | 0.05 |

Preflop all-ins, starting-hand class, shown hands only. Median is the share of all hands at or above it.

| role | n | median hand | in top 10% | commonest |
|---|---|---|---|---|
| first shover | 33 | top 16.9% | 0.30 | KK, 22, AQo, KJo, A6o, T9s |
| re-shove | 53 | top 3.2% | 0.83 | KK 11, AA 7, QQ 4 |
| caller | 51 | top 6.6% | 0.65 | AKo 10, KK 5, AQo 3 |

## Task 2: TEST big pots
1,657 call decisions in 47 matches: preflop 491, flop 426, turn 402, river 338. 1,384 are heads-up and 197 face an all-in. Intervals are bootstrap over matches.

| MAE vs true equity | U | F | E | R | B |
|---|---|---|---|---|---|
| all 1,657 | 0.328 | 0.211 | 0.212 | 0.213 | n/a |
| B subset (58) | 0.365 | 0.289 | 0.262 | 0.256 | 0.327 |
| bettor all-in (197) | 0.351 | 0.227 | 0.221 | 0.221 | (8) 0.424 |

- Cut against U (all): E 35.2% [28.7, 40.8], R 35.0%, F 35.5%.
- **Cut against B (the bar)**: E 19.7%, with cluster CI [15.5, 24.5] and row-level CI [6.4, 32.3]. R is 21.5% [16.6, 27.3], with row-level [8.1, 34.7]. F is 11.7%. The cluster CI is optimistic because there are only 10 matches.
- E minus F is +0.0007 [-0.005, +0.008]. R minus E is +0.0007 [-0.002, +0.003].
- Mean signed error is about +0.05 for E, F and R (they overstate P's equity); B is +0.06.

Decision quality: chips won per 100 heads-up decisions by "call when estimate beats price", scored with the real cards as the equity against O's hand, with calls closed out at showdown. Only calls are in the sample, so "always call" is what was actually done.

| policy | all HU, n=1,384 | B subset, n=51 |
|---|---|---|
| always call | 64,265 [31,084; 99,345] | 157,761 [33,699; 388,353] |
| U | 72,126 [39,767; 106,176] | same |
| F | 116,566 [89,559; 150,580] | 170,601 |
| E | 112,493 [87,196; 142,903] | 201,093 [76,514; 397,024] |
| R | 111,035 [84,410; 141,213] | 201,093 |
| B | n/a | 157,761 (call share 1.00) |
| oracle | 165,545 | 253,176 |

E beats always-call by 48,228 [32,693; 66,829], and R by 46,770. In the B subset, E beats B by 43,333 [11,736; 80,346]. This is real but equals F's gain (+52,300).

## Task 3: bench cross-check
556 terminal one-opponent decisions from `survival/decisions.jsonl`, 380 with the bot's `eq`. `bpr_bench.py` rebuilds the opponent's line from the raw logs.

| MAE (380 with B) | U | E | R | B |
|---|---|---|---|---|
| all | 0.414 | 0.296 | 0.295 | 0.350 |

- E minus B is -0.054 [-0.079, -0.029], so E is not worse than B on the bench.
- R minus E is -0.001. R does not "repair" anything: bench opponents' rho has median 1.01 and 5-95% range 0.96-1.88.
- On the 76 decisions against reference bots E is 0.316, worse than U (0.181) but better than B (0.378).
- Chips per 100 decisions on the 380: actual 199,287; B 218,289; E 280,769 [199,806; 359,100]; R 280,769; oracle 420,178.

## Task 4: clock
- **Run-outs now.** `s9/legacy_base.py:239-241` sets 300 (flop), 400 (turn) and 600 (river) samples. Lines 1853-1865 pick the count and call `equity_vs_range`. The loop at 970 draws one villain combination and one run-out per sample, and polls the budget each sample. The real bot is the same: `bot_03c3db6.py:249-251, 2035-2048`.
- **Monte Carlo error at that count** (`bpr_clock.py mc`, 58 decisions, bot's own range replayed 40 times): sd 0.023 (0.028 at 300, 0.022 at 400, 0.018 at 600).
- **Noise against range:** noise MSE is 0.0006 and range MSE is 0.151 (0.4% of the error). Solving the bot's own range with 20,000 samples gives MAE 0.324; the bot's own 300-600 gives 0.327.
- **Throughput** (`taskset -c 20`, one core, load average about 16 from other jobs, so a floor): the bot's sampler runs 169k (flop), 189k (turn) and 247k (river) samples per second. Bare eval7 with two evaluations per run-out runs 352k. Half a core for one second therefore buys about 85k, 94k and 123k samples, which is 140 to 280 times today's count. Monte Carlo sd would fall to about 0.002.
- **Limited by the range, not the noise.** More clock time alone buys nothing: error stays about 0.32 on the B subset.

## Caveats
- B covers 58 decisions in 10 matches. The tests for E against B are therefore weak, though the sign is consistent (E closer in 64% of decisions).
- Showdown selection (calls that folded later are absent) probably flatters "always call".
- Equity ignores third players (273 of 1,657 are multiway) and later betting.
- Preflop all-in tables rest on 33 to 55 hands per row.

## Commands (from `season2-handoff`, 2 processes at most, `.venv/bin/python`)
```
tools/real_analysis/bpr_f.py                      # F ranges
tools/real_analysis/bpr_eq.py test; ... fit       # equity vectors
tools/real_analysis/bpr_b.py                      # B by replay
tools/real_analysis/bpr_eval.py                   # k_E, k_R on FIT
tools/real_analysis/bpr_score.py                  # TEST tables (out: results/real_analysis/bpr_score_out.txt)
tools/real_analysis/bpr_bench.py                  # bench (bpr_bench_out.txt)
tools/real_analysis/bpr_tables.py                 # line tables
tools/real_analysis/bpr_clock.py mc               # MC noise
taskset -c 20 tools/real_analysis/bpr_clock.py speed
```

## Exact pricing on bench decisions
Source: `survival/decisions.jsonl`, true equity vs the actual opponent cards, calls and folds. Priced rows are the terminal, one-opponent decisions (multiway rows have no single-opponent estimate). Value is expected chips at true equity (call = p(pot+c) - c, fold = 0) in BB per 100 hero hands dealt; intervals are bootstrap over the 10 seeds. F is **not priced**: it needs bench frequency tapes that do not exist for these matches. R equals E (rho near 1). `bpr_bench_price.py`; output `results/real_analysis/bpr_bench_price_out.txt`.

| arm, group | file / priced decisions per 100 hands | actual | E minus actual [95%] | removes (mean p) / adds (mean p) | B minus actual | oracle minus actual |
|---|---|---|---|---|---|---|
| base, house | 0.42 / 0.31 | 3.25 | +1.42 [0.20, 2.80] | 25 (0.16) / 87 (0.38) | +0.01 | +4.86 |
| **ev2, house** | 0.15 / 0.13 | 2.80 | **+0.39 [-0.52, 1.22]** | 23 (0.17) / 18 (0.31) | -0.44 [-0.79, -0.12] | +2.92 |
| base, reference | 0.76 / 0.59 | 9.33 | +11.29 [6.20, 18.30] | 1 (0.00) / 57 (0.65) | +3.44 | +12.88 |
| ev2, reference | 0.70 / 0.54 | 9.41 | +10.14 [4.99, 17.62] | 0 / 59 (0.68) | +3.42 | +11.10 |

Reference-bot gains come from turning folds into calls against opponents whose lines are wide; they are not the tested case.

Real TEST for comparison: 58 big-pot calls over 10 matches, 5.8 per match, but these are calls only, postflop, with cards known.

**Fixed reading: confirmed not worth building.** On ev2 house, E is +0.39 BB/100, below 1.5 and with an interval spanning zero.
