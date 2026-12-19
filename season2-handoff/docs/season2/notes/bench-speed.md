# Bench speed-up: in-process matches, thread pinning, a machine-wide slot cap (local note, not for the public repo)

19 December 2026. Parts A to C were built opt-in; part D (below, same day) made the fast path and the slot cap the default for new runs. Sections A3 to A5 describe the opt-in arms; since D, arm (i) needs `BENCH_FAST=0` to mean the process-per-bot path (the tools set it).
All commands run from `season2-handoff/` with `PYTHONHASHSEED=0` (`.venv/bin/python`). Machine: i7-14700KF, other runs in flight, 1-minute load 8 to 19 during the work (stated beside every timing).

## What was added
| File | What |
|---|---|
| `bench/inproc.py` (new) | `mode="inproc"`: `InProcBot`, a drop-in for `sandbox.match.BotProcess` (2026 engine). Same reply rules as `sandbox/runner.py:main`: bad reply or exception = `{"action":"fold","error":"exception"}`, a call over `ACTION_TIMEOUT` = `{"action":"fold","error":"timeout"}` applied after the call returns, load failure = `load_failed`, mount failure = `no_process`. State reaches the bot as an independent JSON-typed copy; the reply goes through json dumps/loads. `BENCH_INPROC_COPY=fast` (default) or `json`. |
| `bench/runner.py` (edited atomically, `py_compile` then `os.replace`) | 3 lines in `_worker` (install the replacement right after `import sandbox.match`, so every collector that wraps `BotProcess.act` wraps the replacement); `run_one` is now a 3-line wrapper that holds a slot (no-op unless `BENCH_SLOTS`) around the old body `_run_one`; `BENCH_ONE_THREAD=1` adds `OPENBLAS/OMP/MKL/NUMEXPR_NUM_THREADS=1` to the worker environment; `inproc` accepted as a mode (also `--mode inproc`, `BENCH_MODE=inproc`). Diff against HEAD: `git diff season2-handoff/bench/runner.py`. |
| `bench/slots.py` (new) | `BENCH_SLOTS=N`: N lock files `results/.slots/slot_0..N-1`, `fcntl.flock`; `run_one` holds one for the life of the match. Unset = off. |
| `tools/bench_equiv.py`, `tools/bench_throughput.py`, `tools/bench_slots_test.py` (new) | A3, A5, A4. |
| `tests/test_bench_inproc.py` (new) | A6: 13 tests (identity on one light and one heavy stored match, time-out, exception folds, slot limit, ...), independent of load. |

Collectors and variants under `inproc`: `BENCH_COLLECT_DBG`, `BENCH_PROBE_COLLECT`, `BENCH_ATLAS_COLLECT`, `BENCH_EV_COLLECT`, `stable_decks`, `start_stacks` all work (checked: one match each, 60 to 120 hands, `per_hand_net` and the `probe` records identical to subprocess mode: `probe_dbgcheck`, `atlas_steal`, `short_ev_ev2`, `v2_measure_stable`). Engine `"2027"` raises `RuntimeError: mode=inproc supports only engine '2026' ...` (its `BotProcess` reads byte pipes with host deadlines and sets thread caps itself). Mode `docker` / `docker-pool` unchanged. Fresh-stacks runs (`bench/reset_runner.py`) have their own `_worker` (`reset_runner.py:124`) and do not go through `bench/runner.py:_worker`; they could take the replacement with `inproc.install(M, spec)` (one line), not done.

Limits of `inproc` (documented in the module): a bot that keeps process-global state outside `random`/numpy (prints to stdout, edits `sys.path`/`sys.modules`, installs signals, sets numeric-library globals, imports a sibling module under a name another bot uses) can differ. No such bot turned up in 147 distinct bot directories (below). A time-out cannot cut a call short in-process: the call runs to its end, then is turned into the time-out fold (same decision, more wall time). Timer-driven bots (a budget loop) behave as under load either way.

## A3. Identity against the STORED records
Command: `PYTHONHASHSEED=0 nice -n 19 .venv/bin/python -m tools.bench_equiv --per-unit 20 --workers 8` (output `results/experiments/benchspeed/equiv.json`, stdout `equiv_stdout.txt`; load 11 to 14 during the run, load gate 24).
For each unit: 20 stored matches (status ok, 2026 engine, no `probe` field, no held-back id `t02 t04 t07 t10 u02 u03 u06 u08 u10 u12`, no third-party code), picked greedily to spread over rotations (all six present in every unit) and seeds (20 distinct per unit). Compared with the stored record: `per_hand_net`, `final_stacks`, `bot_errors`, and, where stored, the debug counters of every bot (except the wall-clock timings `live.t_*_us`; the debug build was re-run with `BENCH_COLLECT_DBG=1` for the 64 matches that have them).
Arms: (i) subprocess with `BENCH_ONE_THREAD=1`; (ii) `inproc`, `BENCH_ONE_THREAD=1`, state copy by JSON round trip; (iii) `inproc`, `BENCH_ONE_THREAD=1`, fast exact copy.

| unit | stored runs sampled from | matches | exact in (i) | exact in (ii) | exact in (iii) |
|---|---|---|---|---|---|
| house plus reference | `g2b_ev8t_g21h`, `ev8_house5ref_ev8b` | 20 | 20 | 20 | 20 |
| stand-ins / ghosts | `g2b_ev8t_g21g`, `ev8_ghost4_ev8b` | 20 | 20 | 20 | 20 |
| first-generation rival develop | `ev8_rival_ev8b`, `ev8t_t1_ev8t_debug` | 20 | 20 | 20 | 20 |
| sparring pressure tables (five copies plus a crude-habit bot) | `g2b_ev8t_g24b_*` (4 runs) | 20 | 20 | 20 | 20 |
| clone tables | `gen2swap_clone_*` (4 runs) | 20 | 20 | 20 | 20 |
| second-generation develop | `gen2_dev_ev8t`, `gen2swap_rival_u01`, `gen2swap_rival_u11` | 20 | 20 | 20 | 20 |
| formats (800 hands, 25 BB and 50 BB `start_stacks`, 8 seats) and 25 BB rival tables | `g2b_ev8t_g25`, `ev8u_t5_ev8u_debug` | 20 | 20 | 20 | 20 |
| **all** | | **140** | **140** | **140** | **140** |

- Mismatches: none, so there is no first differing hand to report. The plain unpinned subprocess re-run (the check for "pinning changes results") was therefore not needed: every stored record reproduces in subprocess mode with one thread, and the pinning does not change a single decision in these 140 matches.
- The stored records reproduce in the bench today (the stored result is not stale): 140 of 140.
- 147 distinct bot directories were seated (house, ghost, reference, rival, second-generation, sparring, the hero builds `ev8t`/`ev8t_debug`/`ev8b`/`ev8u_debug`); none breaks identity in-process.
- Not covered: matches containing third-party bots (container only, by rule), engine "2027" (refused), held-back ids, runs with a `probe` field (checked separately above on three matches).
- Fast copy kept: exact on all 140 and unit-tested equal to the JSON round trip (`tests/test_bench_inproc.py::test_fast_copy_equals_json_round_trip`); it falls back to the round trip for anything that is not plain JSON types. Its saving is small (107 vs 154 microseconds per request on a typical state, about 0.07 s per 400-hand match).

## A4. Slot cap
Command: `PYTHONHASHSEED=0 .venv/bin/python -m tools.bench_slots_test --slots 8 --hands 100 --specs 40` (two child processes, each `run_specs` with 20 workers, so 40 workers ask for slots; live `bench.runner --worker` processes counted from `/proc` every 0.5 s). Output `slots_test.json`: **peak 8** (17 samples, 80 of 80 matches ok). The same without `BENCH_SLOTS` (`--off`, `slots_test_off.json`): peak 40. Also `tests/test_bench_inproc.py::test_slot_limit_never_exceeded` (20 threads, 3 slots, peak exactly 3). The slot is also freed when the holder is killed (the kernel drops the lock). Not covered: `docker-pool` runs (they do not go through `run_one`). Runs launched with different N overlap on the low-numbered slot files, so use one N everywhere.

## A5. Throughput (matches per minute, old = subprocess unpinned, new = inproc + `BENCH_ONE_THREAD=1`)
Command: `PYTHONHASHSEED=0 .venv/bin/python -m tools.bench_throughput --n 48` (`throughput.json`; light/heavy/gen2 units as in A3, the same 48 stored matches in both arms, `run_one` directly, `conc` matches alive at once, cells run old/new alternately, start only when the load is under 13; brake at 26 was never reached). House again with 120 matches per cell: `--units house --n 120 --out results/experiments/benchspeed/throughput_house120.json`. In every one of the 9+3 cells the new arm's `per_hand_net` equals the old arm's (hash column in the json). Each cell is one repetition of 31 to 100 s (house: 5 to 20 s), including the ramp-up and tail of the last round, so read differences under about 15 percent as noise; the background load of other runs was 12 to 13 before every cell.

| table (48 matches) | concurrent | old / min | new / min | speed-up | peak load old | peak load new |
|---|---|---|---|---|---|---|
| light (house) | 8 | 169 | 360 | 2.1x | 15.1 | 12.3 |
| light | 16 | 251 | 580 | 2.3x | 13.3 | 13.0 |
| light | 20 | 262 | 586 | 2.2x | 18.4 | 12.8 |
| light, 120 matches | 8 | 172 | 432 | 2.5x | 18.4 | 12.4 |
| light, 120 matches | 16 | 271 | 672 | 2.5x | 22.3 | 12.7 |
| light, 120 matches | 20 | 307 | 795 | 2.6x | 20.7 | 13.5 |
| heavy (first-gen rival develop) | 8 | 36 | 41 | 1.15x | 18.9 | 13.6 |
| heavy | 16 | 47 | 54 | 1.15x | 17.2 | 15.7 |
| heavy | 20 | 52 | 59 | 1.14x | 18.5 | 16.5 |
| second-gen develop | 8 | 54 | 66 | 1.2x | 23.8 | 13.0 |
| second-gen develop | 16 | 74 | 89 | 1.2x | 22.3 | 15.0 |
| second-gen develop | 20 | 80 | 92 | 1.15x | 19.4 | 17.2 |

Reading: the gain is the start-up cost (numpy helper threads, six process starts, JSON of the log), which is nearly all of a light match and 15 to 20 percent of a heavy one (heavy and second-generation tables are dominated by the bots' own compute, which no mode removes). The lead's 660 and 167 per minute came from one repeated match; these are varied stored matches, so the heavy gain is smaller than that prototype figure (110 to 167), because the 48 tables here have a mean play time of 8 to 12 s.
Load: the new arm adds less load for more matches (peak 12 to 17 against 15 to 24).

**Recommended N: 20** for `BENCH_SLOTS`, for all subprocess and inproc matches on this machine together. Evidence: the new path still gains from 16 to 20 matches on light tables (580 to 586 on 48, 672 to 795 on 120), is flat on heavy ones (54 to 59) and second-generation (89 to 92), and the peak load stays at 13 to 17 with about 12 of other work present; the old path at 20 reaches 18 to 22 and would pass 26 when two runs share the machine. Use 12 when container pools run at the same time (their `--cpus 0.5` containers are on top). Not measured: above 20, and the effect of two real runs together.


## B. Container matches: where the time goes, and one-thread variables (measurement only; `bench/pool.py` and container defaults untouched)
Script (a scratch copy of the per-job body of `bench/runner.py:_pool_worker`, with timers around the existing `pool.acquire`, `BotProcess.warmup/act/stop`, `pool.release`; the third-party bots run only inside the officially flagged containers via `docker exec`): `results/experiments/benchspeed/container_breakdown.py`.
Command: `PYTHONHASHSEED=0 .venv/bin/python results/experiments/benchspeed/container_breakdown.py drive b1 6 2 default,threads1,default2` (6 stored `g2b_ev8t_g21c` specs: 2 `validate_clones`, 2 `validate_field`, 2 `validate_strong_partial`, seeds 125/126, two matches at a time; outputs `results/experiments/benchspeed/container_runs/b1/out_<i>_<variant>.json`, 18 matches, 0 failures). `threads1` adds `OPENBLAS/OMP/MKL/NUMEXPR_NUM_THREADS=1` to each bot's `docker exec -e` list; `default2` is a second default run, the noise baseline. Load when the jobs ran: 7 at the start, 21 to 37 after (other runs), so every second figure is a loaded-machine figure.

Mean over the 6 matches (seconds; per match: 205 to 400 hands, 1,040 to 2,050 requests):

| step | default | default (repeat) | one thread |
|---|---|---|---|
| acquire (six containers created fresh: my pool is new each job; stored runs with a warm pool show 2.0) | 9.6 | 9.0 | 8.2 |
| bare `docker exec python3 -c pass` x6, in parallel (floor of starting six runners) | 4.7 | 4.8 | 4.4 |
| the same with `import numpy` | 4.6 | 3.5 | 3.5 |
| **match total (`run_match`)** | **15.0** | 15.2 | 15.0 |
| of which: six `BotProcess` constructions | 0.0 | 0.0 | 0.0 |
| of which: warm-up loop (runner start, bot import, warm-up decide; waits one bot at a time) | 2.2 | 2.1 | 2.2 |
| of which: play (first act to last act) | 11.7 | 12.2 | 11.7 |
| of which: stop (six) | 1.05 | 0.9 | 1.1 |
| release (reset six containers) | 2.0 | 2.2 | 2.2 |

- So the 16 s match is about 2.2 s start-up (15 percent), 11.7 s play (78 percent), 1.0 s stop. In play the sum of the per-request round trips equals the play time (8.2 vs 8.3, 15.0 vs 15.1, ...), i.e. the decisions are sequential: per-bot mean round trip is 1.8 to 3.5 ms for a trivial decision (the `docker exec` pipe floor; the hero 2.7 to 3.6 ms), up to 17 to 35 ms for the slower bots (max 0.17 s anywhere), so the relay floor is about 2 to 6 s of the play phase per match and the rest is the bots' own compute.
- One thread: **no effect on anything measured.** Match time 15.0 vs 15.0 (noise between the two default runs, 15.0 vs 15.2, is larger than the difference); `per_hand_net` identical to the default run on the same seed in 6 of 6 (and default vs default repeat 6 of 6); the full reply sequence (every bot's action and amount in order) identical in 6 of 6, so **no bot's decisions change**; per-bot mean and max decision times are within noise (e.g. match 0: hero 2.7/9 ms vs 2.8/11 ms; `gen_upper_04` 9.6/113 vs 9.5/121 ms). I did not check which of the seated bots import numpy; the timing shows no sign of helper-thread cost at the `--cpus 0.5` limit either way.
- B3, cheapest change, proposal only: overlap `release` and the next `acquire` with the previous match, i.e. let a pool worker reset its six containers in a background thread while it already runs the next job on a second idle set (the pool keeps up to 14 idle containers, `pool.py:ContainerPool.max_idle`). Upper bound measured: release 2.0 s here (3.6 s in the stored runs) plus the warm-pool acquire of 2.0 s = 4 to 5.6 s of the 21.6 s per match, 18 to 26 percent. It does not touch the 2.2 s start-up, the 1.0 s stop or the 11.7 s play. Setting thread variables saves 0 s here.

## D. The fast path and the slot cap are now the default (19 December, same day)
- **D1.** `bench/runner.py:run_one`: with `mode == "subprocess"` and `BENCH_FAST` not `"0"`, a spec that `fast_path_ok` accepts (2026 engine, seed shim on, no third-party directory among the bots: `pool/candidates`, `staged`, `staged_husky`, `src`, `qual`, `adapters`) runs in-process with the four thread variables pinned; anything else (engine 2027, `shim=False`, third-party code) silently takes the old path. Collectors, `stable_decks` and `start_stacks` are all supported, so none forces a fallback. Every record from `run_one` has `runner_path`: `"inproc"` or `"subprocess"` (`"docker"` for container mode; docker-pool records say `"docker-pool"`). `mode` still says what was asked for (`"subprocess"`), so existing readers see no change. Container modes are untouched. `BENCH_FAST=0` restores the old path. Tests: `tests/test_bench_inproc.py` (15 pass; the choice of path, the three fallbacks, the default identity on a light and a heavy stored match).
- **D2.** `bench/slots.py`: `BENCH_SLOTS` unset or empty = 20, `"0"` = off, otherwise N. `run_one` (so subprocess, inproc and `docker` mode) holds a slot for the match; docker-pool matches hold one around `_PoolSlot.run` in `run_specs` (`bench/runner.py`, the task body): the pool's own code is untouched and the slot is taken after a pool worker is picked, so a waiting worker never holds containers it is not using (a pool worker's containers exist while it waits; they are idle). Not covered: `bench/reset_runner.py` (own launcher). Test: `PYTHONHASHSEED=0 .venv/bin/python -m tools.bench_slots_test --default --hands 150 --specs 60` (two `run_specs` of 20 workers, only this test's workers counted): peak 20 with the default, peak 8 with `--slots 8`, peak 40 with `--off` (`BENCH_SLOTS=0`). The earlier A4 count (8) also counted other runs' workers on the machine; the monitor now filters to its own.
- **D3. Identity through the default path** (no special environment, no `BENCH_*` set): `PYTHONHASHSEED=0 nice -n 10 .venv/bin/python -m tools.bench_equiv --per-unit 20 --workers 3 --gate 25.5 --arms d --out results/experiments/benchspeed/equiv_default.json`. Same 140 stored matches as A3 (same sample). **140 of 140 exact in every unit** (house, ghost, rival1, sparring, clone, gen2, formats 20/20 each), and `runner_path` was `inproc` for all 140 (the tool asserts it). Ran at load 24 to 27 (other runs), 548 s.
- **Before every gate** (procedure):
  1. `PYTHONHASHSEED=0 .venv/bin/python -m tools.bench_equiv --per-unit 20 --arms d` (the default path against the stored records of the units the gate uses).
  2. Any unit that is not exact: run that unit with `BENCH_FAST=0` and say so in the gate's record (`runner_path` shows which ran).
  3. Re-run step 1 after any change to `bench/inproc.py`, `bench/runner.py`, the seed shim, or a new kind of bot or collector.
- **D4. `reset_runner` (fresh-stacks runs).** Yes, the same replacement applies: its `_worker` (`bench/reset_runner.py:124`) builds bots with `M.BotProcess(...)` inside `run_match_reset` / `run_match_state` and installs only the dbg collector, so `bench.inproc.install(M, spec)` placed before the collector would take. It needs: that one call in `_worker`, the thread variables and a slot in `run_one_reset`, a `runner_path` field, and an identity run against the stored `reset_*` / `sb_*` records; not built.
