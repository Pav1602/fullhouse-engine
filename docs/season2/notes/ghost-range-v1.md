# Ghost ranges v1: do action frequencies pin down hole cards?

**Verdict: the bar is not met, so the hypothesis is dead as stated.** Measure (a) passes. The equity bar in (b) fails: O cuts the mean absolute equity error by 24%, and the bar was 33%. Files: `s9/ghost.py`, `tests/test_ghost.py` (14 pass), `tools/ghost/*`, raw tables `results/ghost/tables_*.md|json`, `rows_*.pkl`, `fit_*.json`, `speed.json`, `selfcheck.json`.

## Setup
- **Bench:** 150 seeded matches (58,068 hands, 0 bot errors), mixed and one-type tables of develop house agents and the five reference bots. Hole cards from `bench/decks.py` matched the engine's showdown cards in all 14,616 revealed hands. Split by match: 105 FIT, 45 TEST.
- **Real:** the `s9data/types_v0.json` split (77 FIT, 33 TEST), showdown hands only.
- **Policy:** beta (bluff share) and tau (logistic width), thresholds calibrated so a uniform percentile reproduces the input frequencies; fixed floor 0.005.
- **Sources:** C = FIT population mean; O = player's whole-data frequency (shrunk to C, strength 3); L = `oppmodel` M, kappa 0.
- **Self-check:** players that follow the policy exactly are recovered (gain 0.65 to 2.13 nats preflop to river at tau 0.05), so the machinery works; real players are far softer.

## Fit (FIT data only, O frequencies, mean log-prob averaged over the four streets)
- **Preflop order:** all-in equity vs three random hands (eq3) wins. Street-0 log-prob is -6.977 vs -7.028 for eq1 on bench FIT, and -6.825 vs -6.862 on real FIT.
- **Bench:** beta 0.2, tau 0.2 (the shipped defaults). tau 0.05 and 0.1 are worse (-7.0 and -6.7 vs -6.68), and beta 0.8 is worse.
- **Real:** beta 0.1, tau 0.2.
- **Per-street beta:** no clear gain (2-fold held-out +0.001 and +0.003 nats on bench, +0.002 and +0.004 on real). Not used.

## (a) Gain in log-prob of the true cards over U (nats, 95% CI over matches)
| | street | C | O | L |
|---|---|---|---|---|
| bench | turn | 0.57 [0.46, 0.68] | **0.61 [0.51, 0.70]** | 0.60 [0.50, 0.70] |
| bench | river | 0.60 [0.47, 0.74] | 0.66 [0.55, 0.78] | 0.65 [0.53, 0.77] |
| real | river | 0.32 [0.24, 0.41] | 0.53 [0.46, 0.62] | 0.51 [0.44, 0.60] |

- Bench preflop gain is only 0.19 (C) to 0.21 (O).
- O gain falls with hands seen (0.76 at 0-25, 0.58 at 200+), because the population already supplies the information.
- Population frequencies do almost all the work. O minus C is only +0.04 (turn) and +0.06 (river) on bench.

## (b) Equity error: model equity minus true equity of the player facing the bet
Bench has 4,376 events, real has 1,744.

| | street | MAE U | MAE C | MAE L | MAE O | ME U | ME O |
|---|---|---|---|---|---|---|---|
| bench | all | 0.308 | 0.234 | 0.233 | 0.234 | +0.208 | +0.036 |
| real | all | 0.346 | 0.257 | 0.255 | 0.258 | | |

- **MAE reduction, O vs U:** 24% on bench (0.074, CI [0.064, 0.084]), 25% on real. By street on bench: 21% (flop), 23% (turn), 30% (river).
- **By bet/pot (bench):** 0.4-0.8 has 3,791 of the 4,376 events (MAE U 0.308, O 0.234). Above 0.8: 0.317 vs 0.231. Up to 0.4 (113 events): C is worse than U (0.278 vs 0.259).
- **Calibration:** U overstates the caller's equity by 0.21 on average; C is flat (+0.001); O and L +0.034 and +0.036. Ten-bin tables are in the `.md` files.

## Verdict
- **(i) FAIL.** O beats U on turn log-prob by 0.61 nats, which is above 0.5. But the MAE cut is 24%, not a third. Both were required.
- **(ii) FAIL, and moot.** L beats C on (a) for opponents with 50+ hands seen (+0.036 on the turn, CI [0.022, 0.050]). On (b) C minus L is 0.000 [-0.002, 0.002]. L never beats C on money error. Real is the same: +0.002 [-0.003, 0.007].
- **Practical reading:** even perfect frequencies barely improve on population frequencies. If ranges are built, use C or type frequencies; live frequencies add little.

## Where it fits badly
- **Reference bots:** aggressor, mathematician and ref_bot_2 act independently of hand strength. Preflop raise and fold hands both sit at the 50th percentile of eq1 for mathematician and ref_bot_2, and aggressor's calls and raises both sit there too. O gain is about 0, and C is negative (-0.9 for aggressor, -0.2 for mathematician and ref_bot_2).
- **Shark and template:** they raise only with the top ~1% of hands; few postflop rows, very wide intervals.
- **House agents:** they fit, better the tighter they are (tight 1.03 vs aggressive 0.61 on turn and river).

## Surprises
- A card-id/card-string mix-up made postflop updates and equity use preflop strength. The first fit (beta 0.45, 0.41 nats on the turn) was discarded and everything rebuilt; `test_postflop_update_uses_board_strength` guards it.
- tau 0.2 clearly beats sharp thresholds, even on house agents.

## Speed (single process, load average about 16, `speed.json`)

| operation | mean ms | worst ms |
|---|---|---|
| warm range update | 0.14 | 0.6 |
| cold flop or turn board strength (24 runouts) | 15.6 | 34 |
| equity vs range (board cached, 24 samples) | 0.24 | 0.45 |
| full decision (3 opponents, 2 updates each, 3 equities): flop | 17.2 | 36 |
| full decision: turn | 16.5 | 31 |
| full decision: river | 1.6 | 3.3 |

All of these are well under 150 ms. Equity error in (b) was measured with 64 runout samples on the flop and all runouts on the turn. The timings use 24 samples.

## Commands (from season2-handoff; all in tools/ghost/)
`gen_bench.py` (under `unshare --user --map-root-user --net`), `gen_preflop.py`, `build_tapes.py bench|real`, `precompute_strength.py`, `fit.py bench|real`, `evaluate.py test bench|real [--params bench]`, `evaluate.py speed`, `selfcheck.py`; tests: `.venv/bin/python -m pytest tests/test_ghost.py -q`.
Real TEST is selection-biased (showdown hands only; equity events only where both hands were shown), so compare sources with each other.
