# Ghost field v1: stand-in bots for last season's real entrants

Verdict: V1 passes by a wide margin, V2 shows ghosts that call too strongly, V3 passes both bars, but V3 cannot tell profiled ghosts from field-average ghosts (control below). Do not read the V3 pass as "the ghosts reproduce the real field's skill".

Files: engine `pool/virtual/ghosts/ghost_bot.py`; profiles `pool/virtual/ghosts/profiles/<bot_id>.json`, `field.json`, `index.json`; bot stubs `pool/virtual/ghosts/bots/g_<8 hex>/bot.py` and `bots/field_avg`; builders `tools/ghostfield/`; scenarios `pool/scenarios/ghost_v0.json` (built by `pool/scenarios/make_ghost_v0.py`); tests `tests/test_ghost_bot.py`; results `results/experiments/ghostfield/`. No file under `s9/`, `bots/` or `bench/` was edited; the bench runs the ghosts as ordinary bot directories.

## What a ghost is
Per decision: `s9.tracker` rebuilds the hand, `s9.obs` names the situation key (45 decision keys). The ghost holds a range over the 1326 hands (`s9.ghost.Range`, updated by its own actions) and ranks its hand inside it: preflop by all-in equity against three random hands (eq3 table), postflop by my cheap score `board_ctx`: made-hand percentile among all holdings (eval7) plus a draw allowance `p + (1-p)*0.8*dp` (9 outs per flush draw, 4 per straight-completing rank, flop and turn only). Layers from the top: value raise, call, bluff raise (share beta of the raises), fold; check/bet keys: value bet, check, bluff bet (bluffs sit just above the folds). Logistic edges of width tau; tau is the per-bot card dependence. Frequencies per key are shrunk to the field with prior weight 5; sizes come from the bot's own histogram per family (open, re-raise preflop, bet flop, bet later, re-raise postflop, plus jam), mixed with the field's by n/(n+5); free-check folds at the bot's own rate. Randomness: `random.Random(crc32(ghost id | hand id | seat | len(action_log)))`. Measured: mean 2.1 ms per decision, p99 under 20 ms in the tests, one worst case 109 ms (GC) in 1.4 million decisions.

Profiles use FIT matches only (77 of 110; the split of `s9data/types_v0.json`). beta and tau: grid maximum likelihood over the bot's FIT showdown decisions, 20 pseudo-decisions at the field value as prior, only for bots with at least 30 FIT showdown hands (64 bots), else the field value (beta 0.15, tau 0.15). Showdown data is selected (folded bluffs are never seen), so beta is a floor.

| | count |
|---|---|
| bots with at least 300 logged hands (110 matches), our two excluded | 158 |
| of them FIT ghosts (at least 300 FIT hands) / TEST ghosts | 131 / 27 |
| real seats covered (636 seats in 110 matches) | 442 (69.5%) |
| opponent seats in our 28 matches covered | 106 of 138 (76.8%); 32 (23.2%) get the field-average ghost |

## V1 habits (700 ghost-only tables, 400 hands, every ghost 24 to 27 times; 260k hands)
Pairs = (ghost, key) with at least 50 real FIT observations; difference = total variation distance (equals the absolute difference for two-outcome keys). Bar fixed before the run.

| | median | p90 | bar |
|---|---|---|---|
| 803 pairs, 132 ghosts | 0.016 | 0.047 | 0.05 / 0.12 PASS |
| ghost sampling noise alone | 0.013 | 0.035 | |

Worst pairs have 1 to 16 ghost observations (heads-up keys). Tests of the table-level figures:

| per 400-hand table or all hands | ghosts | real |
|---|---|---|
| players losing their stack per 400-hand match | 3.53 [3.44, 3.62] | 3.2 [2.7, 3.7] (25 matches) |
| hands with pot of 50 BB or more, or an all-in | 4.1% [4.0, 4.2] | 3.8% quoted; 3.5% [3.1, 3.9] with this code, 4.0% [3.0, 5.1] for 400-hand matches |
| share of chips moved in those hands | 48.9% [48.1, 49.8] | 47.5% quoted; 47.4% [45.1, 49.7] with this code |

## V2 cards (real TEST matches: 33 matches, 2,950 shown hands; ghost tables: 54,336)
Strength = share of holdings the shown hand beats on the final board. Shown hands per 100 hands: real 19.1, ghost 20.9. Overall ghost minus real +0.028 [+0.007, +0.044]. By line (A made the last aggression, C called it, P no chips after it):

| line | n real / ghost | real | ghost | diff [95%] |
|---|---|---|---|---|
| river A | 481 / 8353 | .747 | .701 | -.045 [-.076, -.014] |
| river C | 407 / 7294 | .624 | .658 | +.034 [+.008, +.058] |
| turn C | 136 / 3094 | .542 | .630 | +.088 [+.049, +.132] |
| flop C | 128 / 3334 | .503 | .577 | +.074 [+.023, +.122] |
| preflop C (all-in called) | 332 / 6565 | .398 | .480 | +.082 [+.057, +.111] |
| river P, checked down (none-P) | 81 / 1154, 753 / 10444 | .700, .375 | .657, .381 | -.043 [-.10, +.03], +.006 [-.02, +.06] |

Reading: real callers hold weaker hands than ghost callers on every street, and real river bettors hold stronger hands than ghost bettors. The ghost calls with the right frequency but from a too-narrow middle slice, and bluffs too much on the river.

## V3 anchor (28 real matches with our bots, 30 hero seats; 6 deck seeds each = 168 matches, 105,600 target hands; subprocess mode, 6 at once, 0 bot errors)
Ghosts of the actual opponents in their actual seats, `bots/skantbot8` in each of our seats (two matches had both our bots; both seats got skantbot8), hands = real n_hands_target. Intervals: bootstrap over the 28 real matches.

| | real (logs) | ghost | ghost minus real [95%] | bar |
|---|---|---|---|---|
| hero BB/100 | 19.0 [3.6, 34.1] | 21.5 [15.4, 27.8] | +2.4 [-15.4, +19.6] | within 6: PASS |
| hero loses its stack | 40.0% (12/30) [24, 57] | 32.8% [26, 40] | -7.2 pts [-24.7, +10.3] | within 8 pts: PASS (barely) |
| opponents losing their stack per match | 3.21 [2.79, 3.61] | 3.34 [3.07, 3.58] | +0.13 [-0.25, +0.48] | |
| hero share of result from pots of 50 BB or more | 1.04 [0.65, 2.04] | 0.69 [0.56, 0.83] | | |
| hero BB/100 in big / other pots | 20.6 / -0.8 | 14.7 / +6.7 | | |

The real figure here is the logs' 19.0, not the +4 of the full event. Without the two both-bots matches: 17.8 real, 21.1 ghost.

Controls (same 168 specs, same hero): all five opponents field-average ghosts: hero 18.0 [11.5, 24.5], bust 40.6%, also passes both bars. Profiles refitted without the 28 V3 matches (only 34% of opponent seats then profiled): 15.3 [9.9, 19.7], bust 38.3%, passes. Per-match real vs ghost hero result: correlation -0.11 (Spearman -0.16, 28 matches; real per-match results are mostly noise). So the bar (±6) is tighter than the real figure's own interval (±15) and does not separate profiled from generic ghosts. V3 failed nothing, so no change was made after seeing it.

## Scenarios
`pool/scenarios/ghost_v0.json`: `develop_ghost_field`, `_loose`, `_tight`, `_aggressive`, 120 seeds each, kind `listed`, split `develop`. Table shapes from the 77 FIT matches; every lineup is five FIT ghosts (checked), no TEST-bot ghost, no `validate_` or sealed scenario was run or created. Smoke run: `python -m bench.scorecard --bot bots/skantbot8 --scenarios pool/scenarios/ghost_v0.json --only develop_ghost_field,develop_ghost_tight --seeds 2 --hands 150` ran 24 matches, 0 errors.

## Limits
Callers too strong, river bettors too weak (V2). 23% of V3 opponent seats are field-average. Profiles contain behaviour from the V3 matches (the leave-out control above addresses it). Real-side hands dealt in for the match with no `winners` in the log (m06) is approximate.

## Commands (from season2-handoff)
```
.venv/bin/python -m tools.ghostfield.build_profiles --workers 24
.venv/bin/python -m tools.ghostfield.make_v1_specs --tables 700
GHOST_STATS_DIR=results/experiments/ghostfield/v1_stats .venv/bin/python -m tools.ghostfield.run_matches results/experiments/ghostfield/v1_specs.json results/experiments/ghostfield/v1_out --workers 24
.venv/bin/python -m tools.ghostfield.v1_analyze ; .venv/bin/python -m tools.ghostfield.v2_analyze
.venv/bin/python -m tools.ghostfield.make_v3_specs
.venv/bin/python -m tools.ghostfield.run_matches results/experiments/ghostfield/v3_specs.json results/experiments/ghostfield/v3_out --workers 6
.venv/bin/python -m tools.ghostfield.v3_analyze
# controls: make_v3_specs --all-field --out ..._allfield.json ; build_profiles --exclude-matches v3_match_ids.json --out-dir pool/virtual/ghosts/profiles_noV3 --tag noV3, then make_v3_specs --profiles profiles_noV3 --bots-dir bots_noV3
.venv/bin/python pool/scenarios/make_ghost_v0.py
.venv/bin/python -m pytest tests/test_ghost_bot.py -q
```

## Our builds on ghost tables
Scenarios: the four `develop_ghost_*` in `pool/scenarios/ghost_v0.json` (FIT ghosts only), 400 hands, all 6 rotations, seeds 1-20 (part 1) and 1-10 (part 2), same decks in both arms, subprocess mode, 8 matches at a time (1-minute load was 7.9 at launch; my own matches then kept it at 35 to 45, nothing else was running). Base `base_flags_off`; bundles used as they are, `_debug` builds with the counter collectors. Difference = paired chip difference of the hero per (scenario, seed, rotation), BB/100; interval = bootstrap over seeds (10,000). 0 failed matches, 0 matches without counters in any arm (4,800 + 2,640 + 480 matches).

**Part 1** (hero bust rate, base 32.3%):

| build minus base | pooled [95%] | field | loose | tight | aggressive | bust |
|---|---|---|---|---|---|---|
| `ev2` (both rungs) | **+40.4 [34.6, 46.2]** | +41.7 [32.5, 50.7] | +34.0 [22.0, 46.0] | +42.1 [30.9, 53.1] | +43.5 [34.2, 53.7] | 18.3% |
| `ev2_steal` | +19.8 [16.2, 23.8] | +25.5 | +11.1 | +25.5 | +17.0 | 24.6% |
| `ev2_r12` (re-raise rung) | +24.1 [19.1, 29.3] | +24.0 | +26.1 | +12.4 | +33.8 | 19.0% |
| `ev2_sp` | +40.2 [33.6, 47.1] | +40.4 | +31.7 | +40.4 | +48.4 | 16.9% |

Fixed reading: `ev2` pooled +40.4, lower end 34.6 above 0: **gains against real habits** (as modelled by ghosts). The rungs add (19.8 + 24.1 = 43.9 against 40.4); `ev_sp` adds nothing (-0.2).

| `ev2` | per 100 hero hands | ghosts' response |
|---|---|---|
| re-raise rung fired (opportunities 19.7) | 12.1 | opener folds 75.5% |
| steal rung fired (opportunities 37.0) | 21.1 | blinds and others behind fold 80.7% of replies; everyone folds 66.9% |

Re-raise attempts (19,579): ghost response and hero's mean net per attempt: fold 75.5% (+309 chips), call 13.8% (-106), raise back 10.7% (-458); all attempts +169. Re-raises per match after hand 100: 27.5 (`ev2`), 29.8 (`ev2_r12`); the ghosts do not learn to stop folding.

**Part 2** (crude probes, seeds 1-10, base bust 28.1%; one row each; information only):

| probe | diff [95%] | fires/100h | ghosts fold | bust |
|---|---|---|---|---|
| `atlas_reraise` | +24.5 [18.6, 30.4] | 22.8 | 79.8% | 23% |
| `steal_all` | +16.0 [8.6, 23.4] | 55.1 | 77.9% | 30% |
| `steal` | +13.8 [6.4, 20.5] | 43.9 | 73.7% | 29% |
| `cbet_small` | +4.6 [-0.1, 9.4] | 5.1 | 46.8% | 27% |
| `cbet_big` | +4.5 [0.4, 8.3] | 5.0 | 55.9% | 27% |
| `squeeze` | +4.4 [-1.1, 9.5] | 3.2 | 83.9% | 28% |
| `raise_bet` | +0.9 [-3.6, 4.8] | 8.5 | 31.6% | 30% |
| `stab` | +0.5 [-3.3, 4.1] | 4.0 | 57.2% | 28% |
| `barrel` | +0.4 [-4.0, 4.6] | 4.1 | 50.7% | 29% |
| `value_big` | -1.0 [-3.3, 1.2] | 4.8 | 62.5% | 34% |
| `float` | -5.6 [-11.1, -0.6] | 5.2 | 56.5% | 35% |

Folder `atlas_value_big` exists, so it was run. Fold = share of opponent actions that are folds in the betting round after the firing.

**Part 3** (ghost-only tables: 80 tables x 400 hands, `pool/qual/behav.py` definitions; real = `pool/qual/real_field_stats.json`, which equals `bot_stats.csv` for the three columns it has):

| figure | ghost field | real field, all bots | real, the bots behind these ghosts |
|---|---|---|---|
| fold to re-raise | 71.8% [68.8, 74.5] | 78.1% [71.2, 83.2] | 70.9% [63.8, 76.6] |
| fold to steal | 74.6% [72.1, 76.8] | 71.5% [63.3, 79.7] | 74.9% [66.6, 82.0] |
| flop bet as raiser | 47.1% [44.0, 50.3] | 55.3% [44.8, 63.1] | 50.5% [41.8, 59.9] |
| fold to flop bet | 55.4% [51.3, 59.7] | 67.8% [57.0, 75.5] | 62.4% [52.5, 70.0] |

**Known bias (V2).** Ghost callers hold stronger hands than real callers (+0.06 strength [0.04, 0.08]) and ghosts fold less to a flop bet than the real field. So value bets (`value_big`, `cbet_big`, `stab`) and bluffs that need folds (`barrel`, `float`, `raise_bet`) are probably understated here: both are read as lower bounds. The preflop rungs rest on figures that match (re-raise fold 72% against 71%, steal fold 75% against 75% for the same bots), so the +40 is the more trustworthy part. Not shown here: whether real opponents adapt after hand 100.

Commands: `results/experiments/ghostfield/builds/run_all.sh` (arms via `python -m tools.ghostfield.builds_run`), `python -m tools.ghostfield.builds_analyze`, `GHOST_BEHAV=1 python -m tools.ghostfield.run_matches builds/part3_specs.json builds/part3_out --workers 8; python -m tools.ghostfield.part3_compare`. Raw: `results/experiments/ghostfield/builds/` (`summary.json`, `part3_result.json`, `<arm>/matches.jsonl.gz`). `tools/ghostfield/worker.py` gained the opt-in `GHOST_BEHAV` counters; nothing under `s9/`, `bots/`, `bench/` changed.
