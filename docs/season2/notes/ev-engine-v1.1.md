# EV engine v1.1: `ev_reraise` (fold and call conversions, measured values, shrinkage-only prediction)

Bars fixed in the brief; nothing tuned after a result. **T1 fails (second condition), T2 passes, T3 fails (one table), T4 passes, T5 passes.**

## What changed from v1 (`s9/ev_engine.py`, `s9/live.py`, `s9/ev_tables.py`, `bench/evcollect.py`)
- Trigger: lone open, hero can re-raise, opener not all-in and started with at least 6 BB, base FOLD or CALL (base raises untouched).
- Values per cell (hand group x position), `make_tables.py`: V_fold and V_cont from the stored probes P1 (house, 40 seeds, 147,373 usable attempts) and R1 (reference bots, 20 seeds, 1,179), opener at least 6 BB and able to answer; V_call = the base's mean hand net when it calls (rec runs below). Equal weight on the two populations; a population cell under 10 observations uses that population's position mean; a population with no call at a position is dropped for that cell (30 cells, house only). V_fold is house only (reference bots never fold). FOLD fires iff q*V_fold+(1-q)*V_cont > 0; CALL iff > V_call (rescaled as v1; V_call not). FOLD compares with 0, so the blind already posted is ignored (conservative for SB/BB).
- q: `LIVE.predict(bot, key, mode="shrink", m=M_PRIOR, c=2)` = (folds + m*c)/(answers + c), that opener's own answers to a re-raise after it opened, regimes summed; no mixture, prior or pooling. **M_PRIOR = 0.6444**, computed (the brief expected about 0.52): equal weight with the reference bots lowers V_cont to about -560 (house -348, reference -778), so base-FOLD break-evens average 0.64.
- Flag `ev_reraise`: `on`, `off`, `rec` (record only), `probe` (P1 plus recording). Counters as in the brief.

## Measurement runs (`run_rec.sh`; 10 seeds, 6 rotations, 400 hands, develop tables + reference bots, 6 workers)
`ev11_rec_debug` (base plays, every lone open recorded with its base action) and `ev11_probe_debug` (P1). `check_equiv.py`: the probe arm equals stored P1/R1 on 360 of 360 matches and the rec arm equals the stored base arm on 360 of 360 (hero chip delta identical), so the stored attempts and the new base records describe the same hands.
House vs reference bots: V_cont -348 vs -778; V_call -6.6 vs -30.4 per call. Reference cells hold 5-60 observations: noisy.

## Results (A = `ev11_debug`, B = `base_flags_off`; seeds 1-20, 6 rotations, 400 hands; 0 failed; every A match has its counter record)
B arms are the stored ev1 B arms (identical specs, reused: 600/120/360 matches); the crude-probe reference is the stored P1 A arm (same specs, 0 mismatches).
| test | result | bar | verdict |
|---|---|---|---|
| T1 five develop tables | +49.5 [44.0, 55.0] BB/100 (A 60.0, B 10.5) | at least +40, lower end above +30 | pass |
| T1 vs crude probe P1 | -14.3 [-18.6, -10.1] | not worse than -10 | **FAIL** |
| T2 reference bots | -0.2 [-4.2, +4.6]; re-raises per match after hand 100: mean 0.42 (max 3) | point at least -6; at most 2 | pass |
| T3 defender_call / defender_raise / mixed | +1.25 [-5.0, 8.8] / **-5.00** [-12.5, 1.3] / -3.75 [-11.3, 3.8] | each at least -3.75 | defender_raise **FAIL** |
| T4 flag off | 0 of 10,405 replies differ from a fresh `live_model` build (`rec` build also 0; on 87, information) | 0 on 10,000+ | pass |
| T5 docker, 100 hands, seed 9501 | `ev.opp` 41, `ev.fired` 33 | above 0 | pass |

| | T1 | T2 | T3 |
|---|---|---|---|
| firings per 100 hero hands: FOLD / CALL / total | 4.71 / 20.72 / 25.43 | 0.34 / 0.27 / 0.61 | 0.15 / 1.95 / 2.10 |
| of which q from prior only | 0.91 | 0.40 | 0.91 |
| opportunities per 100 (FOLD / CALL) | 5.29 / 27.06 | 5.07 / 1.31 | 12.84 / 16.10 |
| opener fold rate when fired (FOLD base / CALL base) | 0.839 (0.850 / 0.837), n 48,601; prior-only 0.724 | 0.0 (0 / 0), n 215 | 0.0 (0 / 0), n 357 |
| mean q at fire; mean answers seen | 0.79; 21.9 | 0.54; 0.8 | 0.48; 1.3 |
| hero bust rate A / B | 0.220 / 0.538 | 0.342 / 0.358 | 0.781 / 0.764 |
T1 per table (neutral, tight, loose, aggressive, mixed): +38.6, +47.1, +60.0, +56.3, +45.6. T2: 136 firings in 1,164 opportunities in hands 1-50, 8 in 133 in hands 301-400. T3: no firing after hand 300; the defender_raise table fired 2.2 per 100 hands and no opener ever folded.

## T6 (information; `analyze_rec.py`, `t6.json`; house tables, BB/100 hero hands)
- Converting base RAISES to a minimum re-raise: +0.15 (3.2 base raises per 100 hands; mean hand net 226.7 base vs 229.5 probe). Reference bots: +2.0 on 0.34 raises per 100 (3 cells). About nothing.
- Folding the hands the base calls at a loss (V_call < 0 cells; 26.4 eligible calls per 100 hands): +12.2 against 0, +8.3 net of the blind a fold costs. By position (vs 0 / blind-adjusted): SB 5.9 / 3.9, button 2.6, cutoff 1.0, BB 1.8 / 0.0, earlier 0.8. Cells chosen on seeds 1-5 and scored on 6-10 give +0.9 (reverse +2.5): most of it is cell noise.
- Base shares facing a lone open (fold / call / raise), all house tables: BB .10 / .80 / .10, SB .29 / .62 / .09, button .26 / .68 / .06, cutoff .23 / .70 / .07, earlier .18 / .77 / .05. By table, call share in BB / SB / button: neutral .78 / .54 / .60, tight .73 / .42 / .49, loose .80 / .64 / .69, aggressive .81 / .62 / .71, mixed .90 / .89 / .90; reference bots .51 / .00 / .03.
- By open size (house): under 2.634 BB (73% of lone opens; the house bots open to 2.5 BB) .02 / .89 / .09; 2.634-3.5 BB .67 / .26 / .08; reference bots (opens of 3.5 BB and more) .75 / .20 / .05.
- Why the base calls so much: `s9/legacy_base.py:1391-1396` (6-max; heads-up copy 1633-1637). For an open under `small_open_threshold_bb` = 2.634 BB (line 163) a hand with no chart entry gets `call_freq = 1` when `_equity_heuristic` (lines 839-853, never below 0.30) is at least pot odds / `small_open_call_boost` (1.73, line 165), i.e. 0.16-0.22. Always true, so every hand calls a 2.5 BB open (groups 3-9: 97.7-98.1%, group 10: 96.6%); line 1401 executes it. Only BB has a call chart (`THREEBET_CALL_FREQS`, line 349; BB vs button 46% of combos); SB and cutoff have none.

## Reading
1. Most of the +49.5 is conversion of calls (20.7 of 25.4 firings per 100 hands). The crude probe still leads by 14.
2. Against reference bots it stops (0.4 late re-raises per match). Against `defender_raise` it pays for about two firings per 100 hands in early hands and no opener folds.

## Commands (from season2-handoff)
```
.venv/bin/python tools/bundle.py --live-model --debug --flags ev_reraise=rec --name ev11_rec_debug     # probe -> ev11_probe_debug
results/experiments/ev11/run_rec.sh ; .venv/bin/python results/experiments/ev11/check_equiv.py
.venv/bin/python results/experiments/ev11/make_tables.py        # writes s9/ev_tables.py (M_PRIOR 0.6444)
.venv/bin/python tools/bundle.py --live-model --flags ev_reraise=on --name ev11   # ev11_off (=off), ev11_debug (--debug)
results/experiments/ev11/run_tests.sh ; (cd results/experiments/ev11 && ../../../.venv/bin/python analyze.py && ../../../.venv/bin/python analyze_rec.py)
PATH=bench/container:sandbox_local:$PATH .venv/bin/python results/experiments/ev11/t5_docker.py 9501
.venv/bin/python -m pytest tests/test_ev_engine.py -q -p no:warnings        # 13 passed
```
Also `test_live_model.py` (scratch copy, shared folders untouched): 20 passed, 1 failed, `test_a2_live_counts_equal_engine_truth_2027`: 9,547 observations compared, all equal, 0 differing, below its 10,000 threshold (observer survival; decisions of the shared and fresh `live_model` builds agree on 10,405 requests). Raw: `results/experiments/ev11/`.
