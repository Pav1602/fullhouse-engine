# The alikilic `prevmatches` logs: not finals, not new

Scripts (from `season2-handoff/`, JSON parsed as data, nothing from the repository imported or run): `results/ghost/finals/inventory.py`, `habits.py`; outputs `results/ghost/finals/{inventory,habits,strong_split}.json`; manifest `data/real_s1_prevmatches_alikilic/MANIFEST.csv` (ignored by git).

## 1-2. Inventory and overlap
| stage | matches | hands (clean) | dates |
|---|---|---|---|
| Q1 internal (`INTERNAL-Q1Extra*`) | 6 | 2,488 (2,488) | 2 Jun |
| Day 1 | 5 (3 failed) | 1,714 (947) | 3 Jun |
| Qualifier II, rounds 1-61 | 34 | 17,485 (16,034) | 3-4 Jun |

- 46 files, 45 unique matches, 21,687 unique hands (22,045 counting the `(1)` copy). **All 45 are already in `data/real_s1/public/alikilic1631__.../` with identical bytes**: new matches 0, new hands 0 (the ingest is also described in `real-data-public-sets.md`). These are Qualifier II and earlier, no finals; the latest file is 4 June 10:47.
- 6 seats, 100 to 800 hands per match (median 464); Day 1 lists 9 to 18 bots per match because busted bots are replaced. Hole cards: only at showdown (`revealed_cards`: 2,585 hands with two players shown, 124 with more); `my_decisions` empty everywhere. Owner's bot is GrandSlam (`fa8ff3f0`, Qualifier II 37th, in all 45 matches, 10,629 clean hands). Same format as our existing public files (same keys, `seed: null`).
- Loader: `tools.real_logs.reconstruct_match` on all 45: 19,469 of 21,687 hands clean (the rest are unreconstructable, mostly Day 1, as before).
- Bots: 169 ids; **55 reach 300 clean hands in these logs; all 55 have at least 300 in our 110 matches**; for 40 of them these logs are their only source, so the logs already feed 40 of our 160 ghosts.
- Known results covered (ids, hands here / in all 110): make_no_mistakes UK 4th 5,694 / 6,708; SevenDeuces UK 5th 0 / 2,162; BATNEEC UK 6th 0 / 861; Overfitted UK 9th 800 / 800; NecessarySkew UK 10th 318 / 1,584 (two ids); CallMeMaybe (international winner) 0 / 950; Tumble-Weed-Dutch (4th international) 504 / 504; Foldilocks 479; Pantheon 157; Hyperion 0 / 174 and Oxvard 0 / 260 (under 300). goku and CrimsonBot: no logs.

## 3, 5, 6. Conversion, ghosts, hero matches
Nothing to convert (identical files); the loaders pass as above. No new bot reaches 300 hands, so the existing 158 ghosts already cover them (all seven top bots below are FIT ghosts). **Not built:** finals ghost tables and the hero runs (`ev3g_debug`, seeds 501+). The premise (finals logs) does not hold, and the seven top-result bots with at least 300 hands give a develop half of three (rule: first byte of sha256(bot id) even = develop, odd = validation): develop make_no_mistakes `c313e7a1`, Overfitted `0c24979a`, BATNEEC `2ce77231`; validation Tumble-Weed-Dutch `047bba10`, NecessarySkew `2f5c5096`, SevenDeuces `9943fed9`, CallMeMaybe `d6097760`. That is too few for five-ghost tables made of real lineups. No hero match was run.

## 4. How the known top played (substitute)
Top = the seven bots above (UK top 10, the international winner, 4th international), 158 bots with at least 300 hands in the population, ours excluded. Raw shares from the decision tapes; "p" = share of 20,000 random same-size groups from the other bots whose median differs at least as much.

| measure | top median [range] | rest median [IQR] | p |
|---|---|---|---|
| open share, first in | 0.49 [0.26, 0.70] | 0.16 [0.04, 0.34] | **0.001** |
| blind fold to a late open | 0.70 [0.38, 0.89] | 0.84 [0.64, 0.93] | 0.10 |
| call-down (call share facing turn/river bets) | 0.34 [0.26, 0.73] | 0.43 [0.25, 0.55] | 0.31 |
| flop bet by the raiser | 0.45 [0.08, 0.92] | 0.51 [0.36, 0.68] | 0.47 |
| fold to a flop bet | 0.54 [0.13, 0.82] | 0.49 [0.34, 0.71] | 0.74 |
| re-raise share facing an open | 0.038 | 0.039 [0.013, 0.067] | 0.95 |
| fold to a re-raise (5 top bots with data) | 0.79 [0.59, 0.94] | 0.78 [0.63, 0.86] | 0.88 |
| raise-back share | 0.074 | 0.074 [0.03, 0.14] | 0.94 |
| share of chips moved in big pots | 0.46 [0.27, 0.72] | 0.43 [0.29, 0.52] | 0.69 |
| busts per match (3 top bots with at least 3 matches) | 0.67 | 0.67 | 1.0 |

Only the open share is beyond sampling noise: the top plays about three times as many hands first in. Blind folds are lower at the margin (p 0.10). Everything the rungs use (fold to a re-raise, re-raise share, raise-back) looks like the rest of the field. Limits: seven bots, Qualifier II-era play, and rank is from different events.

## Top-finisher ghost tables (measurement, no bar)

Tables: hero plus five of the seven FIT ghosts (make_no_mistakes c313e7a1, SevenDeuces 9943fed9, BATNEEC 2ce77231, Overfitted 0c24979a, NecessarySkew 2f5c5096, CallMeMaybe d6097760, Tumble-Weed-Dutch 047bba10); seed 501+i uses lineup i of the 21 combinations. 21 seeds, 6 rotations, 400 hands, subprocess, same decks for both arms, 0 failed matches. Intervals are bootstrap over seeds. BB/100 per hero. Scripts: `results/ghost/finals/top7_run.py`, `top7_analyze.py`; data `top7_*.jsonl.gz`, `top7_summary.json`.

| arm | level BB/100 | bust (hero at 0) |
|---|---|---|
| base | +21.7 [+13.4, +30.4] | 38.9% |
| ev3g | +49.4 [+41.4, +58.0] | 27.0% |
| ev3g minus base | +27.7 [+17.5, +38.1] | |

Rung counters for ev3g (per 100 hero hands, windows 1-100 / 101-200 / 201-400): re-raise 17.8 / 15.9 / 16.3 (6,545 firings, ghosts fold 69%, +179 chips per firing); steal 16.3 / 19.5 / 20.1 (7,393 firings, ghosts fold 79%, +50 per firing).

Ghost results at ev3g tables (BB/100, per match they sit in): SevenDeuces -22.0, Tumble-Weed-Dutch -15.0, BATNEEC -13.6, NecessarySkew -10.7, CallMeMaybe -4.9, make_no_mistakes -1.9, Overfitted -1.1. SevenDeuces gives the most chips to ev3g; Overfitted takes the most (loses least; no ghost wins chips from ev3g on average). Change in ghost result from base to ev3g: Tumble-Weed-Dutch -14.8 (largest), Overfitted -8.9, BATNEEC -6.1, make_no_mistakes -5.5, SevenDeuces -3.7, NecessarySkew -0.7, CallMeMaybe +0.9.

Caveat: ghost callers hold stronger hands than real ones (hand-strength-ranked calling) (known caveat), and the ghosts do not adapt. Treat levels as a measurement against these profiles, not a forecast.
