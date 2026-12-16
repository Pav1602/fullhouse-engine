# Runner notes (bench/)

## Run it
```
cd season2-handoff
.venv/bin/python -m bench.compare --a bots/skantbot8 --b bots/shark --tables tables.json --seeds 4 --hands 400 --workers 24
.venv/bin/python -m pytest tests/test_runner.py        # about 1-2 min
```
`tables.json`: list of tables, each five bot dirs; seeds 1..N. Output in `results/runs/<run_id>/`: `matches.jsonl` (spec, deltas, `bot_errors`, duration, per-hand nets, decision times), `compare.json`, `compare.md`. Container mode: `--mode docker` (or `BENCH_MODE=docker`) runs the unmodified `sandbox/match.py` with `USE_DOCKER=true` through `bench/container/docker`, a wrapper over `sandbox_local/docker` (podman) that only adds `-e PYTHONHASHSEED=0` to `docker run`. Default 10 workers. Bots are copied into the shim dir; with `/bot:ro` decision timing is not recorded (n=0), seeding is unaffected. Acceptance: the same match run twice in containers, and once as a subprocess, gave identical per-hand results (100 hands, seed 7, skantbot8 plus the five reference bots, no errors).

## Design
One worker process per match, in its own session. A watchdog kills the process group (worker and bots) after `--timeout` s (default 1800), status `timeout`; tested with a bot that hangs at import. 
Paired: A and B share engine seed and `match_id` (skantbot8 hashes `hand_id`, `bots/skantbot8/bot.py:602`). BB/100 = chips per nominal hand (BB = 100); unplayed hands after a bust count 0. Interval: bootstrap over (table, seed) clusters; rough with 4.

## Determinism
Verified: `compare(X, X)` is exactly 0 in every match: shark hero vs a table with skantbot8 (3 seeds, 6 rotations, 100 hands), skantbot8 hero vs the five reference bots (same), and skantbot8 vs itself, 10 seeds, 400 hands: 0 of 60 nonzero. Without the shim 42 of 60 were nonzero (max 36,900 chips): `aggressor` and `shark` use unseeded `random`.
Why it works: `seedshim` re-seeds `random` and `numpy.random` before every action request from (match seed, bot id, hand_id, street, action count), a pure function of the decision point. `PYTHONHASHSEED=0` is set for children.
Not controlled: wall-clock logic (skantbot8 checks/folds if a decision exceeds 1.6 s, `bot.py:2274`; never fired), unseeded private generators (`random.Random()`, `default_rng()`, `os.urandom`), timeouts under load (a fold).
`decks.py` reconstructs cards from the seed: 1,600 hands (222 showdowns) match the engine.

## Pairing caveat (measured, `pairing.md`)
The engine deals hole cards before the board, so paired matches that differ in who has busted get different boards. Smoke run, per hand, nominal 400: board identical 0.588, hero hole cards identical 0.468, both 0.435. By hand range (both): 0-49 0.60, 50-99 0.40, 100-149 0.42, 150-199 0.43, 200-249 0.42, 250-299 0.42, 300-349 0.42, 350-399 0.38. It drops in the first 100 hands, then plateaus; late bins count hands after a match ended as different.

## Throughput and timing
48 matches, 18,679 hands, 5.7 s wall on 28 cores with 24 workers = 3,271 hands/s across the machine. Decision time is measured inside the shim (decide() only): skantbot8 mean 0.6 ms, max 14 ms; reference bots under 1 ms.

## Smoke result
Command: `python -m bench.compare --a bots/skantbot8 --b bots/shark --tables results/stage0/runner_smoke/tables.json --seeds 4 --hands 400 --workers 24 --run-id stage0_runner_smoke --out-dir results/stage0/runner_smoke`
skantbot8 9.4 BB/100 [-8.5, 28.8]; shark 7.7 [2.4, 14.5]; difference 1.7 [-17.9, 21.4]. No errors or timeouts.

## Container reuse mode (`--mode docker-pool`)
Profile (`results/stage0/container_profile/summary.md`, load 50+): of 142 s for 400 hands, container start-up was 105 s, tear-down 30 s (5 s stop timeout per bot), the hands 5.9 s. Hands are not the cost; `podman run` on the vfs driver is.
How it works: each worker keeps containers started once with the official flags (`bench/pool.py`), bot tree at `/bot:ro`, generic seed shim at `/shim:ro`, `PYTHONHASHSEED=0`. A match runs the unmodified `sandbox/match.py`; only `BotProcess._start` is swapped from outside to `docker exec -i ... python3 -u /runner.py`. After a match every container is reset: kill all processes but PID 1, empty `/tmp`, `/var/tmp`, `/dev/shm`, `/run` (these three are also writable in a fresh container under `--read-only`), check both; a failed check or dead container is removed and recreated. Containers are removed on worker exit and by label from the parent. Containers are per bot directory, so no bot's container ever sees another bot's files. 2026 engine only.
Results: 20 seeded matches (60 hands) give identical chips per hand in subprocess, docker and docker-pool. Isolation test (`test_pool_isolation`) passed: no network or DNS, writes fail outside the tmpfs dirs, 1.5 GB allocation killed, `/tmp` file and a stray daemon from match 1 gone in match 2, container reused. Throughput, simultaneous run: docker 6.6, docker-pool 9.8 steady, subprocess 50 hands/s per worker. Gain here is 1.5x at load 27, larger at higher load. Timings on this machine drift 5x in minutes.
Differences from a fresh container: PID 1 is a python reaper, not the runner; the runner is an exec'd process; cgroup memory (page cache) and CPU accounting persist across matches; no decision timing is recorded. Tests: `pytest -m "not container"` skips podman tests.
