# EV engine v1: `ev_reraise`

Bars were fixed in the brief before any run; nothing was tuned after a result. Result: **T1 fails, T2 fails, T3 passes, T4 passes, T5 passes.**

## The rule as implemented (`s9/ev_engine.py`, helper `s9/keymap.py`, data `s9/ev_tables.py`)
- Trigger: preflop; exactly one opponent raised; no call or re-raise; hero has not acted; the base decision is FOLD; the opener has chips behind (an all-in opener is not an opportunity); hero can re-raise.
- Action: minimum legal re-raise (all-in if that is the whole stack). Base plays on after that.
- Fire iff `p_fold >= break_even`. `p_fold` = opener's fold probability in `pf_own_vs_rr1|<r2/r4/r6>`, counts plus the "unknown" type prior (total 4), no mixture, no pooling. `LIVE.predict` returns the 19-type mixture, so the feature reads counts and prior from `LIVE.model` (read-only).
- Break-even: P1 table cell (hand group = Chen deciles of 169 classes; position from the blinds in `action_log`), rescaled: V_fold x W/ref_win, V_cont x cost/ref_cost, break-even = -V_cont/(V_fold-V_cont); W = pot minus hero's bet, cost = re-raise-to minus hero's bet, ref_* = probe means in the cell. At probe sizes it returns the table value (tested, 50 cells). It is rescaled always, not only when sizes differ, so there is no cut-off dial.
- Helper: `keymap.answer_keys(state, "reraise_vs_opener")` builds keys with `obs.model_key`/`obs.regime`. Test: of 710 hero re-raises in recorded matches (2 to 6 players), 698 keys equal the key `obs.py` records for the opener (r2/r4/r6 all seen); 12 the opener never acted again; 0 differ.

## Stack-depth finding (`results/experiments/ev1/stack_depth*.py`, 149,182 attempts)
Hero stack depth does not matter (net +186 to +215 per attempt from under 10 BB up). Opener starting stack does: under 5 BB net is -76 to 0 (fold rate 0 to 1%); 5 BB +33 (fold .33); 6 BB +164 (.74); 8 BB+ about +240. Single guard: hold back if the opener started with under 6 BB. It fired 5 times in T1 (4 in T1 counters, 1 in T2).

## Results (A = `ev1_debug`, B = `base_flags_off`, seeds 1-20, 6 rotations, 400 hands, all 0 failed; 1200/240/720 matches, all ok and all with counters and collector records)
| test | result | bar | verdict |
|---|---|---|---|
| T1 develop tables pooled | +8.2 BB/100 [5.1, 11.3] (A 18.7, B 10.5) | at least +40, lower end above +30 | FAIL |
| T1 vs `P1_debug` (stored P1 run, same specs, 600 pairs) | -55.6 [-61.0, -50.3] | not worse than -5 | FAIL |
| T2 reference bots | -4.7 [-11.5, +2.6] | lower end above -3 | FAIL |
| T3 defender_call x5 | 0.0 [-13.8, 13.8] | point at least -3.75 | pass |
| T3 defender_raise x5 | -2.5 [-8.8, 2.5] | same | pass |
| T3 mixed (2+2+aggressor) | +1.3 [-6.3, 11.3] | same | pass |
| T3 firing rate late/early | opportunities in hands 301-400: 0, 13, 0 (hero mostly busted); pooled 0/13 vs early 335/1557 (21.5%) | under 25% of early | pass, thin |
| T4 flag off vs fresh live_model build | 0 of 10,405 replies differ | at least 10,000 | pass |
| T5 docker, 100 hands | `ev.opp` 16, `ev.fired` 16 (seed 9402) | above 0 | pass |

T1 per table: neutral +11.6, tight +9.0, loose +11.6, aggressive +8.8, mixed +0.15.

Other numbers. T1 firings per 100 hero hands 5.6 (opportunities 5.8); opener folded 84.8% of 8,556 firings (call 557, raise 677, all-in 63); mean predicted fold at fire 0.79, mean break-even 0.52. Model data: fewer than 5 observations: 3,083 opportunities, 2,787 fired (fold rate 81.6%); 5 or more: 5,860, 5,769 fired (86.4%). Held by rule 383, by guard 4. Bust rate hero: A 0.490, B 0.538 (T1); A 0.408 vs B 0.358 (T2); A 0.767 vs B 0.764 (T3). T2: 0.9 firings per 100 hands, opener never folded in 291 firings (all raised or called); the model fired 279 times on prior only (fewer than 5 observations) and stopped late (rate 22% in hands 1-50, 15% in 301-400). T3: 1.9 firings per 100 hands, nearly all in hands 1-50, fold rate 0 in 344.

## What went wrong
1. T1: the design fires only where the base already folds. The crude probe re-raised every open (base calls and raises too) and gained +66; the base-fold subset is a small share. In the mixed table the base almost never folds to a lone raise (0.16 opportunities per 100 hands), so the gain there is zero. Firing is almost always on (91-98% of opportunities), because the prior fold probability (about 0.65) exceeds most break-evens (mean 0.52); the break-even table is noisy (not monotone in hand group).
2. T2: the prior is too optimistic for reference bots (they rarely fold to re-raises). It took about 280 losing re-raises to learn this, because the model sees an opener only after hero re-raises it.
3. Not an error in code: T5 seed 9401 failed because hero lost its whole stack in 19 hands before any opportunity; seeds 9402 and 9403 passed (both reported).

## Checks
Pytest: `test_s9_base.py` 15 passed; `test_live_model.py` 21 passed (run from a copy that skips rewriting identical bundle files, so shared `bots/variants/live_model` was not touched); `test_ev_engine.py` 9 passed. The shared `live_model/bot.py` now differs from a fresh default build (another worker rebuilt it); it still gives 0 differing replies. Collector hooks in `bench/runner.py` were present; coverage 100% per table. No pkill-related failures: 0 matches re-run.

## Files changed outside new files
`tools/bundle.py` (ev_reraise bundling block), `bench/runner.py` (`BENCH_EV_COLLECT` branch), new `bench/evcollect.py`.

## Commands (from season2-handoff)
```
.venv/bin/python results/experiments/ev1/make_tables.py
.venv/bin/python tools/bundle.py --live-model --flags ev_reraise=on --name ev1          # also ev1_off (=off), ev1_debug (--debug)
results/experiments/ev1/run_all.sh          # T1, T2, T3
.venv/bin/python results/experiments/ev1/analyze.py
.venv/bin/python results/experiments/ev1/t5_docker.py 9402
.venv/bin/python -m pytest tests/test_ev_engine.py -q -s
```
Raw: `results/experiments/ev1/` (`summary.json`, `T1..T3/compare.{json,md}`, `matches.jsonl.gz`).
