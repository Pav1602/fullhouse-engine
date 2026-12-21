# Offline preflop solver: shove-or-fold (Stage 1) and 15-30 BB raise/all-in game (Stage 2)

Code `tools/solver/` (`pfsolve.c` n=3..6, `hu.py` heads-up, `pfsolve2.c` Stage 2, `run_all.py`, `make_module.py`, `chart_check.py`, `indep_check.py`, `corpus_check.py`, `probe_build.py`, `stage2_summary.py`). Results `results/experiments/solver/` (`pushfold/`, `stage2/`, `bench/`). The bot never imports the solver; `s9/pushfold.py` embeds the tables (flag `pushfold=on`, default off).

## Stage 1: method
Blinds 0.5/1, no antes, n = 2..6 equal stacks S (blind included), S = 2..12. In turn each seat but the big blind shoves or folds; after a shove later seats call or fold; all fold: big blind takes the small blind. Strategy per (seat, history, hand class of 169). Exact chip EV at showdown.
- n = 3..6: sampled-deal game. Pools of random deals (hole cards of all n players and the board drawn without replacement, so card removal between players and board is exact in expectation): 30M deals (n = 3, 4), 15M (n = 5, 6); a second independent pool of the same size for hold-out. Winner mask for every subset of players stored per deal. CFR+ with linear averaging, 100 iterations (500 for n=4, S=8). Not guaranteed to converge for n > 2; measured.
- n = 2: 169x169 class-vs-class equity matrix, exact card-removal weights, 100,000 sampled boards per class pair (`hueq`), CFR+ 20,000 iterations. The deal-pool pipeline agrees with it (60M deals, S = 5/8/12: shove 71.85/62.67/53.15 vs 71.48/61.80/53.24; `pushfold/pool_vs_matrix_HU.txt`).
- Evaluator checked against eval7 on 2,500 random hand pairs (0 mismatches, all nine categories). Matrix equities checked with eval7 independently (`indep_check.py`): marginal hands sit within sampling error of break-even.
- Error: Monte Carlo equity noise. A second matrix (other seed) moves heads-up shares by under 0.15 pp. Tables are class-level, so card removal inside one class is exact but the strategy cannot depend on the exact suits.

## Check (a): best-response gain, big blinds per hand, worst seat (`pushfold/GAINS.md`)
| n | worst, training pool | worst, hold-out pool | limit |
|---|---|---|---|
| 2 | 1e-7 (model) | 1.3e-5 (matrix B) | 0.002 |
| 3 | 0.00087 | 0.00105 | 0.01 |
| 4 | 0.00148 | 0.00190 | 0.01 |
| 5 | 0.00191 | 0.00383 | 0.01 |
| 6 | 0.00233 | 0.00664 (S=4) | 0.01 |
Four players, S = 8 (500 iterations): 0.00006 train, 0.00087 hold-out. PASS everywhere.

## Check (b): heads-up vs published chart: FAIL on the letter (3 of 8 cells)
Source: PokerStrategy, "Nash Ranges for the Push-or-Fold Play", https://www.pokerstrategy.com/strategy/sit-and-go/1779/ (Table 1, no antes; holdemresources-generated; page says tools differ by about 0.5%). Parsed range shares reproduce the page's percentages exactly.
| S | shove mine / chart (diff) | call mine / chart (diff) |
|---|---|---|
| 5 | 71.48 / 74.06 (-2.62 FAIL) | 62.12 / 68.63 (-6.48 FAIL) |
| 8 | 61.80 / 62.59 (-0.80) | 44.93 / 48.42 (-3.47 FAIL) |
| 10 | 58.25 / 56.56 (+1.65) | 37.32 / 38.46 (-1.18) |
| 12 | 53.24 / 51.43 (+1.84) | 33.03 / 33.03 (+0.03) |
Disagreeing hands are all marginal (list in `pushfold/hu_chartcheck.json`; e.g. S=5 shove 93s, 96o, J2o, T5o; call 65s, 75s, 85s, 87o, 94s, T2s, T3s, J3o, J4o, T6o). Evidence the gap is the chart's, not the solver's: (1) the chart's pure ranges have best-response gain 0.003-0.006 BB in our model (`chart_exploit.py`; ours 0.000); (2) eval7 equities of the disputed hands are within 0.005 of break-even against either range; (3) a second source (https://pailiku.com/push-fold) agrees with ours at S = 2, 4, 5 (5 bb: 71.9 / 62.0) but is 4-5 pp lower than ours and 5 pp lower than PokerStrategy at S = 8-12. Published charts disagree with each other by more than the 2 pp bar. Stage 2 was started although this check failed on the letter.

## Four players, S = 8, shove share (first in)
First to act (3 behind) 28.4%, button 34.0%, small blind 61.7%. All other tables: `pushfold/SUMMARY.md`, compact file `pushfold/pushfold_tables.b64` (same bytes as `_PF_DATA`).

## Bot test (bars fixed in the brief)
A = `ev_reraise=v12,ev_steal=on,guard_can_raise=on,stack_from_game=on`; B = A + `pushfold=on` (debug twins, `results/experiments/solver/bundles/`). Edits: `s9/features.py` (+`_TERMINAL`: a feature listed there stops later features when it applies and agrees with the base), `tools/bundle.py` (bundles `s9/pushfold.py` for the flag), new `s9/pushfold.py`. A vs frozen `bots/variants/ev2g_fmt` on 12,260 recorded requests (37 matches): 0 differing replies (`corpus_check.py`).
Paired B minus A, seeds 101-120, 6 develop tables (4 ghost, 2 house), all rotations, 400 hands, subprocess; BB/100, 95% bootstrap over 20 seeds (`bench/analysis.txt`).
| table | B - A | counters (i) lookup/changed, (ii) lookup/changed |
|---|---|---|
| six at 8 BB | +0.05 [-0.62, +0.73] | 10236/5209, 646/200 |
| six at 10 BB | -0.15 [-0.77, +0.44] | 10811/5415, 614/186 |
| four at 8 BB | -0.75 [-1.25, -0.23] | 6372/3659, 364/111 |
| 20 BB (V5) | +0.40 [-0.08, +0.89] | 7149/4205, 425/99 |
| standard (V0) | -0.43 [-1.14, +0.19] | counters above 0 |
- P1 (three short tables pooled): -0.28 [-0.68, +0.13]: **FAIL**.
- P2 (point estimate not below -2): V5 +0.40, V0 -0.43: PASS (lower ends above -2 too).
- P3: counters above zero on every table; 0 errors, 0 timeouts, seats sum to zero in all 6,720 matches; 0 matches excluded or re-run; worst hero decision 0.179 s (V0): PASS.
Reading: Nash shove-or-fold does not beat the existing exploitative play against these opponents; with four players at 8 BB it is worse. Tests: `tests/test_pushfold.py` (10 passed).

## Stage 2: six players, 15/20/25/30 BB
Game: seats UTG, HJ, CO, BTN, SB, BB; no limping; first in: fold / raise to 2.02 BB / all-in (our build's open size: `open_size_bb` 2.0195, `s9/legacy_base.py:209`); facing the raise: fold / call / all-in; facing an all-in: fold / call. No re-raise other than all-in. Tree: 1,391 nodes (664 decision, 727 terminal), same for every S. Leaves with two or more players: **checked-down showdown** on the sampled board for the whole pot (approximation: real postflop play differs; in particular the big blind never folds to a min open here, and positional realisation is ignored). Pool 4M deals, batches of 500k, 400 iterations CFR+.
Best-response gain (BB/hand, worst seat): train / hold-out: S15 0.0064 / 0.0291; S20 0.0088 / 0.0374; S25 0.0113 / 0.0430; S30 0.0129 / 0.0487. Not converged tightly; hold-out gap is pool overfit (4M deals).
Versus our build (synthetic requests, 1326 combos per spot, cold opponent model; `stage2/SUMMARY.md`; "base" = flags off): open share UTG/HJ/CO/BTN/SB. Solved S=20: 13.0/14.8/18.4/25.0/56.9%; S=30: 15.6/-/-/27.4/61.5% (full rows in summary). Build A: 30.9/50.4/34.4/75.9/100% at every depth; base 17.0/21.1/27.8/43.3/0%. Facing one open, non-blind hero: solved folds 90%, all-in 5-8%; build A folds 0-1% (3-bets 34-41%), base folds 0-10% (calls 83%+); BB: solved calls ~100% (artifact of the checked-down leaf), SB folds 66-74%. The build never goes all-in over a raise.
Limits: leaf approximation; fixed raise size; one raise level; hold-out gains above Stage 1 levels; build probe uses a cold model, so A's steal/re-raise rungs act on priors only.

## Short-handed and deep probe (16 Dec, no solving)

Tool `tools/solver/probe_short.py`, tables `results/experiments/solver/shorthanded/SUMMARY.md` (frozen `ev3g` and the flags-off `base_noev`; 2-5 dealt in; every stack 20/50/100/200/300 BB; cold and warm). Warm means 300 scripted hands first; opponents there are my own rates (open 20%, fold 65 / call 30 / re-raise 5 to an open), not the shipped prior itself. `base` has no live model, so its cold and warm rows are identical.

Engine: only players with chips are dealt in and renumbered 0..n-1 (`sandbox/match.py:244-258`, `engine_2027/sandbox/match.py:329-339`); `players` never lists a busted seat, so `state != "busted"` in `s9/keymap.py` equals "dealt in". The position map (`s9/legacy_base.py:723-756`) and regime keys are correct for n = 2-6.

Bug (not fixed): `n_active` counts non-folded players (`legacy_base.py:1345`). At 6 players, once four have folded the hand takes the heads-up branch (`:1348`), and `field_widening` (`:560-565`) widens opens as if players had left. The heads-up first-in code only opens from the button (`:1621-1632`), so a small blind acting first folds: base opens 0% from the SB at n = 3-5. The steal rung hides it in `ev3g`.

Anomalies: (1) no depth response at all: every share is identical at 20 and 300 BB (3-bet 50% of the time to a 2 BB open at 20 BB; nothing folds to an open at any depth). (2) `ev3g` heads-up: BTN opens 95% cold and 100% warm; BB never folds (call 50, re-raise 50). Warm, it opens 100% from every seat at n = 2-4. (3) base calls 90% and never folds to a 2 BB open from any seat. Three-handed BTN: base 43%, `ev3g` 58% cold. After being re-raised it folds 97-98% at every depth.

`seated_count` (flag, default off; identity 0 of 10,405; `results/experiments/solver/bench/analyze_seated.py`): `ev6_seated_on` minus frozen `ev6`, paired, 6 rotations, 0 excluded matches. Forecast field (seeds 461-484): -2.6 [-8.7, +3.2] BB/100; by players dealt in 6-5 -1.3, 4-3 -0.5, 2 -0.7. Hero bust rate 58.3% to 60.4%, opponents 70.0% to 69.3%. Ghost tables (461-470): +0.9 [-4.4, +6.3]. Bar: neither adopt nor reject; unproven, stays off.
