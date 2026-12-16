# Short-handed starts: bench, consistency check, gated crude probes, careful rungs

Only `develop_short_*` scenarios (develop opponents, plus the five reference bots). No validate, no sealed. No tuning after seeing results. Unit: BB per 100 hands (BB = 100 chips). Intervals: 95% bootstrap over (scenario, seed) clusters.

## Stage 1: harness
**Starting unequal stacks.** `sandbox/match.py:run_match` gives every bot 10,000 (`stacks = {bid: STARTING_STACK}`), while `PokerEngine.__init__` already accepts per-seat `starting_stacks`. Smallest wrapper, no vendored edit: `bench/short_start.py` subclasses `PokerEngine` and replaces `starting_stacks` for hand 0 only (`hand_id` ends `_h0000`); later hands get the stacks the unmodified loop carries over. `MatchSpec.start_stacks` (default None, key unchanged) selects it; the runner recomputes `chip_delta` against the scenario stacks. 2026 engine only.
**Wrapper test** (`tests/test_short_start.py`, passed): scripted bots (legal, below-minimum, check-while-owing, call-when-free, all-in) through the unmodified `run_match`, equal 10,000 stacks, 2, 3 and 6 players, with busts: every request (blinds, legal-action fields, seats) and every hand record (events, pots, payouts, final stacks) is identical to the unmodified engine. Unequal stacks: hand 0 equals `PokerEngine(starting_stacks=...)` driven the same way; chips conserved; stacks carry over; sub-blind stack handled.
**Scenarios** `pool/scenarios/short_v0.json` (`make_short_v0.py`): 30 scenarios named `develop_short_{hu,3h}_<family>_<stacks>`; families neutral, tight, loose, aggressive (opponents alternate levels e0/e1 by seed) and `reference`; 200 hands; every hero seat rotation (2 or 3).
**Stacks changed.** Real entries of the base in full matches (`results/experiments/short/entry_stacks.json`): heads-up biggest/smallest 426/173 BB (hero mean 342), matches the list (300/300, 450/150, 150/450). Three-player entries are a ladder, median 319/180/95 BB, smallest stack under 100 BB in 54% of entries. I replaced 100/250/250 by 100/180/320; kept 200/200/200 and 300/150/150.

### 1c Consistency check (base `base_flags_off`, heads-up, 10 seeds, 300 matches, 0 errors)
| group | BB/100 per hand played | in full matches (last opponent) |
|---|---|---|
| house pooled | 38.9 [30.6, 47.8] | 33 to 36 |
| tight | 54.3 [43.5, 65.9] | +41 |
| loose | 43.0 [26.8, 61.6] | +38 |
| aggressive | 22.2 [1.7, 42.3] | +28 |
| neutral | 35.2 [20.1, 50.2] | +33 |
| reference_bots | 64.7 [44.3, 94.0] | - |
Pooled figure is inside 15 to 55: gate passed. Per stack list: 450/150 43.8, 300/300 36.7, 150/450 36.6. Three-handed base (not requested): house 27.1 [19.0, 35.5] against 16 in full matches.

### 1d Heads-up behaviour (engine events, `short_stats`; % of cases)
| who | button raise/limp/fold | BB vs raise: fold/call/re-raise | flop bet after raising | facing flop bet: fold/call/raise |
|---|---|---|---|---|
| base | 71.2 / 0.0 / 28.8 | 7.2 / 83.7 / 9.2 | 74.4 | 89.0 / 9.3 / 1.7 |
| neutral | 38.5 / 0.0 / 61.5 | 68.8 / 26.2 / 4.9 | 33.5 | 55.5 / 40.7 / 3.7 |
| tight | 27.0 / 0.0 / 73.0 | 78.8 / 17.6 / 3.6 | 28.7 | 53.7 / 41.3 / 5.1 |
| loose | 50.8 / 0.0 / 49.2 | 59.3 / 33.0 / 7.7 | 30.0 | 48.2 / 47.3 / 4.6 |
| aggressive | 43.4 / 0.0 / 56.6 | 64.7 / 27.3 / 8.1 | 40.5 | 52.9 / 42.7 / 4.4 |
| reference | 5.5 / 52.4 / 42.1 | 92.9 / 1.9 / 5.2 | 70.6 (n=85) | 84.0 / 7.6 / 8.4 |
**Plainly wrong:** the base folds 89% of the time facing a flop bet (3,187 cases). In `s9/legacy_base.py` `decide_postflop` the fold is the fall-through at line 2052 after `required_eq = pot_odds + buffer + variance_term` (line 2007); in a 47-decision in-process check (`results/experiments/short/hu_diag.py`, scratch, small sample) mean equity vs the narrowed range was 0.15 against 0.40 required. The two softer call branches (lines 2030, 2046) need `variance_term <= 0`, which was above zero in all 47 decisions, so they appear dead. Also it folds 28.8% on the button: exactly the combos outside `HU_BTN_OPEN_FREQS` (lines 390-394; 28.4% of combos). **Hyphen-range parser bug: not present**: `_expand_to_freq_dict` (line 263) expands "22-99" and "A2s-A8s"; `HU_BB_CALL_FREQS` has 108 classes; size asserts at lines 408-424 guard it.

## Stage 2: gated crude probes (`sh_gate=3`)
`FLAGS["sh_gate"]=N` (`s9/features.py`, `apply_features`) disables every feature when more than N players are in the match (`len(state["players"])`). Absent flag: no extra code runs. **Gate-off proof:** existing `bots/variants/atlas_steal` vs a fresh build of the current sources with `steal=on`, no gate: 0 differing replies on at least 5,000 requests (6-, 3-, 2-handed games; test asserts count). Gated variant equals base on every request with more than 3 players and differs at 3 or fewer. New probes in `s9/probes_atlas.py`: `bb_defend`, `value_big` (base `raise` only, not jams; two pair or better by seven-card category, so a board-only two pair counts). Variants `bots/variants/sh_*` and `sh_*_debug` (`build_variants.sh`; existing folders untouched). `fourbet` was dropped from the chain on the coordinator's instruction (not run). In short starts at most 3 players are always in, so the gate is always open here; it matters only in full matches.

Paired against base, 10 seeds, all rotations, subprocess, 750 matches each (`probes_summary.md`). Differences BB/100 nominal hands; fires = per 100 hero hands played; opp fold = share of opponent actions after a firing that were folds.
| probe | HU house | HU ref | 3h house | 3h ref | worst family HU / 3h | fires HU house (ref) | fires 3h house (ref) | opp fold% HU, 3h house |
|---|---|---|---|---|---|---|---|---|
| steal_all | +8.1 [4.0, 12.1] | +10.5 [-8.4, 27.0] | +22.6 [16.6, 28.9] | +43.4 [25.5, 59.2] | aggr -1.1 / aggr +15.2 | 50.0 (50.0) | 46.4 (55.4) | 67, 75 |
| reraise (min, any) | +32.0 [24.8, 39.3] | -2.3 [-16.7, 12.7] | +72.5 [64.4, 80.7] | -9.8 [-28.4, 10.1] | tight +19.5 / +60.1 | 19.9 (2.0) | 33.4 (3.4) | 86, 89 |
| cbet_small | -0.1 [-3.2, 3.2] | +5.0 [0.0, 15.0] | +0.7 [-2.2, 3.7] | +0.5 [-3.6, 6.4] | loose -3.4 / -2.6 | 6.4 | 3.4 | 33, 31 |
| cbet_big | +2.6 [-0.2, 5.5] | +5.0 [0.0, 15.0] | +0.9 [-1.9, 3.7] | +2.3 [-4.2, 7.5] | tight -3.5 / loose -3.9 | 6.4 | 3.4 | 60, 57 |
| stab | -0.2 [-0.9, 0.3] | 0.0 | -1.2 [-5.2, 2.3] | -2.5 [-12.2, 6.7] | aggr -1.1 / loose -7.0 | 0.3 | 2.9 | 26, 40 |
| barrel | -8.4 [-12.4, -4.4] | +7.4 [1.6, 18.1] | -15.2 [-20.3, -10.3] | +1.5 [-5.0, 5.7] | loose -13.6 / -23.2 | 6.9 | 6.6 | 26, 24 |
| float | +5.6 [1.0, 10.3] | -5.9 [-21.8, 9.5] | -1.4 [-6.4, 3.4] | -10.3 [-21.7, -1.0] | tight -0.6 / -6.4 | 3.9 | 4.0 | n/a |
| bb_defend | +0.0 [0.0, 0.1] | 0.0 | +0.2 [0.0, 0.5] | 0.0 | - | 0.02 (30 firings in 136k hands) | | n/a |
| value_big | +6.2 [3.1, 9.5] | +0.4 [0.2, 0.7] | +5.5 [0.8, 10.2] | +2.9 [-4.1, 10.4] | tight -0.1 / aggr -2.2 | 5.4 (5.0) | 6.3 (4.0) | 50, 47 |
Reading: the minimum re-raise and the steal gain on house tables and lose or break even on the reference bots (they do not fold: 0% fold to the re-raise). `barrel` loses on every house family. `bb_defend` is dead (base almost never folds the big blind to a raise of 2.5 BB or less). `value_big` is small but positive on house tables, and `float` heads-up only. Reference cells are one lineup per seed with wide intervals. A arms are the debug builds (same decisions as release; counters).

## Careful rungs from a short start
Builds as shipped, not gated, existing debug twins (`bots/variants/ev2_debug`, `ev2_r12_debug`, `ev2_steal_debug`, not rebuilt); same scenarios, seeds and base arm; `run_ev2.sh`, `analyze_ev.py`, `ev_summary.md`. Bar fixed in advance: more than 10 BB/100 behind the crude probe, house tables, HU or 3h, interval clear of zero => "tables need a player-count dimension".
| rung | vs base HU house | HU ref | 3h house | 3h ref | vs crude HU house | HU ref | 3h house | 3h ref |
|---|---|---|---|---|---|---|---|---|
| ev2_r12 (vs gated reraise) | +31.4 [24.8, 38.1] | -0.3 [-1.0, 0.0] | +67.2 [59.0, 75.6] | +2.5 [-0.9, 8.3] | -0.7 [-3.8, 2.7] | +2.0 [-13.0, 16.4] | -5.3 [-7.9, -2.7] | +12.2 [-7.4, 31.0] |
| ev2_steal (vs gated steal_all) | +8.2 [4.5, 11.7] | +20.7 [13.8, 31.4] | +16.1 [10.6, 21.8] | +48.2 [36.8, 58.5] | +0.0 [-1.9, 2.2] | +10.2 [0.1, 25.2] | -6.5 [-11.0, -2.2] | +4.8 [-6.5, 17.7] |
| ev2 (both rungs) | +39.7 [32.7, 46.7] | +20.5 [13.6, 31.2] | +83.6 [74.7, 92.8] | +46.2 [33.5, 57.3] | n/a | | | |
Firings per 100 hero hands by what the base would have done (house; HU / 3h): re-raise rung fires over base call 14.7 / 25.2 and base fold 1.0 / 2.6 (base raise: 0); opener folds 85.5% / 86.7% when fired (reference: 7 and 21 firings, 0% fold). Steal rung fires only over base fold: 13.3 / 22.1 on house (reference 13.6 / 30.1); all players behind fold 66.4% / 66.4% (reference 98.8% / 96.7%). Crude probes fire 50 per 100 (steal_all) and 19.9 / 33.4 (re-raise).
**Verdict: bar not met.** Heads-up the careful rungs match their crude probes (-0.7 and 0.0). Three-handed they are 5.3 and 6.5 behind with intervals below zero, but less than 10 behind, so "tables need a player-count dimension" is not triggered, and no rung was changed. The three-handed shortfall is a candidate for a later look, not an action. Note the careful rung earns about +31 heads-up here, like the crude probe (+32), unlike the +19 vs +31 in full matches; the full-match gap is not reproduced from a cold short start.

## Commands (from S2)
```
.venv/bin/python pool/scenarios/make_short_v0.py
.venv/bin/python -m pytest tests/test_short_start.py -q
.venv/bin/python results/experiments/short/run_short.py --b bots/variants/base_flags_off --arms B --mode hu --seeds 10 --run-id short_base_hu --stats   # and --mode 3h, short_base_3h
results/experiments/short/build_variants.sh; results/experiments/short/run_all.sh; results/experiments/short/run_ev2.sh
.venv/bin/python results/experiments/short/analyze_base.py short_base_hu; .../analyze_probes.py; .../analyze_ev.py
```
Caveats: bots start cold (no history); heads-up and three-handed cells at 10 seeds are modest; per-family worst cells have wide intervals; the in-process check behind the postflop-fold claim is 47 decisions.
