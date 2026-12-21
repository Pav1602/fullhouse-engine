# Run-book: release candidate 2 (`ev8u`)

What is being shipped: one file, `results/experiments/ev3/frozen/ev8u/bot.py`, 522,892 bytes, no data folder.
sha256 `764f5d9c5ae47b4ef4c8c3410fd95c78529c0ff546d154717dc3e066b4049bbd`.
`ev8u` = `ev8t` (the Gate 2 build) + three hardening flags (`newmatch=reset`, `anymsg=act`, `shortraise=allin`). Play is unchanged: 0 of 10,405 stored, 11,405 live and 4,061 fresh-stacks decisions differ with the first two flags; with the third, 126 of 126 paired matches are identical in final stacks and per-hand results (`docs/season2/notes/format-assumptions.md`, T1 to T5). The Gate 2 result is taken to stand for it on that basis; there was no new gate.
Checks: `docs/season2/notes/rc1-checks.md` (the `ev8t` run, then the section "ev8u (release candidate 2)", 19 December, all passed). Raw records: `results/experiments/rc1/` (`logs_u/`, `runs_u/`, `fuzz/v_*` for `ev8u`). Bot folder: env `RC_BOT=ev8u` (`container_drive.py`), `FUZZ_BOT`/`FUZZ_DBG` (fuzz), last argument (`drive_match.py`).
All commands run from `season2-handoff/`, with `PYTHONHASHSEED=0`, and `PATH=$PWD/bench/container:$PATH` for the container ones. Other jobs share the machine: at most 3 CPU workers, look at `uptime` first, and note the load beside every timing.

## 1. Rebuild from source and confirm the hash

The upload is the frozen file; a rebuild only proves where it came from. The flags are the last three lines of `results/experiments/ev8/build.sh` (`U=...`, then `--name ev8u` with `$U,shortraise=allin`). Run from a clean copy of the commit that holds the `ev8u` source:

```
S=$(mktemp -d); git archive <ev8u commit> s9 s9data tools/bundle.py | tar -x -C $S
(cd $S && /path/to/.venv/bin/python tools/bundle.py --live-model --out $S/out/ev8u --flags "$U,shortraise=allin")
sha256sum $S/out/ev8u/bot.py results/experiments/ev3/frozen/ev8u/bot.py   # both must read 764f5d9c...
```

Rebuilt on 19 December from HEAD `6ac5099` (holds the `ev8u` source; `s9/`, `s9data/`, `tools/` clean) into a scratch folder: byte-identical to the frozen file (`cmp` silent, sha256 `764f5d9c...`). The `b5d7afb2...` the bundler prints is the prefix of the `content-sha256` header line, not the file hash; an earlier note here read it as a mismatch. The frozen file stays the only thing to upload; never upload a fresh build.

## 2. Pre-upload checklist (each is a command; expected result in brackets)

1. `sha256sum results/experiments/ev3/frozen/ev8u/bot.py` [764f5d9c...; size 522,892, limit 5,242,880; no `data/` folder].
2. `.venv/bin/python sandbox/validator.py results/experiments/rc1/pkg/ev8u/` [PASSED (passed on `ev8u` at freeze); make `pkg/ev8u/` as a byte copy of the frozen file, no `__pycache__`].
3. `.venv/bin/python bench/contract/contract.py check results/experiments/rc1/pkg/ev8u/bot.py --hands 20` [PASS on static, dynamic, dynamic_2027].
4. `.venv/bin/python results/experiments/rc1/ast_scan.py results/experiments/rc1/pkg/ev8u/bot.py` [only seeded `Random(...)`, `locals()` in debug logging, and two `time.time()` in `legacy_base.py`; no os, threading, subprocess, pickle, socket, ctypes, importlib, eval, exec, open, sleep].
5. `RC_BOT=ev8u .venv/bin/python results/experiments/rc1/container_drive.py cold results/experiments/rc1/runs_u/cold_c0.5.json 0.5 10` [done for `ev8u`: import 0.25 to 0.43 s, warm-up call at most 54 ms; start to warm-up reply 1.5 to 17.5 s in two runs on a busy host (load 19 and 7), median about 3 s, 30 s allowed. Spread is container start, not the bot].
6. `RC_BOT=ev8u .venv/bin/python results/experiments/rc1/container_drive.py replay results/experiments/rc1/runs_u/replay_c0.5_u.json 0.5 0,1,2,3,4,5,6,7,8,9,10,11` [done: 5,630 requests, 0 errors, max 60 ms, 28 MB. Digest `2a7accaf...`, not `ev8t`'s `0e7f3aa0...`, as expected: one process takes all 12 matches and `ev8t` latches its tracker (K3), `ev8u` resets. Decisions compared by `replay_compare_u.py`: fresh process per match, 0 of 5,630 differ from `ev8t`]
7. `BOT_CPUS=0.5 .venv/bin/python results/experiments/rc1/drive_match.py results/experiments/rc1/runs_u/m.json SEED ROT 400 $PWD/results/experiments/rc1/pkg/ev8u` (`DET=1`, one seed twice: identical actions) [done: peak 24.7 to 26.3 MB of 768; digest `8faaa831...` twice]. Timing: `BOT_CPUS=0.5 .venv/bin/python results/experiments/rc1/ev8u_timing.py RUN_ID 24 3 0` then `ev8u_timing_summary.py RUN_ID` [done: 9,691 decisions, p99 8 ms, max 15 ms; at 0.25 CPU 4,887 decisions, max 64 ms; load 14 to 18].
8. Set env `FUZZ_BOT` (and `FUZZ_DBG` for the debug twin) and run `fuzz/u_t3.py`, `fuzz/fuzz_run.py OUT SEED --passes 2` and `fuzz/recovery.py` [done: seed 2, 0 failures; seed 1, one slow request (`log_huge` twice in a row: 1.1 s in process, a 2 s time-out fold at half core; `Tracker._align`, quadratic, bot.py:4008; impossible with the official 200-entry log). Open, not reachable with the official engine: K4 (bad `action_log` forces a fold), K2r (message without request keys gets `{"ok": true}`), R1 (runner)]. Container half: `container_fuzz.py gen`, `container_drive.py lines`, `container_fuzz.py check` [done: 0 differences, 0 strict failures].
Open item: `ev8u` uses `globals()` at bot.py:8251 for the new-match reset; the official validator accepts it, but replace it with an explicit reset before the final freeze in case a stricter 2027 validator rejects it.
- Numeric helper threads: the official validator accepts setting `os.environ["OPENBLAS_NUM_THREADS"] = "1"` before `import numpy` (`bot.py:3199` in `ev8u`), and it leaves one thread in the container. The candidate does not need it (no heavy matrix routines; slowest container decision 15 ms). Add it only if heavier numeric code goes in, and re-check against the 2027 validator, which may reject `os`.
9. `.venv/bin/python -m pytest tests -q` (about 20 min under load) [NOT YET GREEN: after fixes 3 failures remain in a full run, three tests in `tests/test_eq_cal2.py` that pass alone; a quiet-machine re-run is in progress].

## 3. When the 2027 kit appears

First: `git -C <kit> log`, compare with `docs/season2/notes/message-schema.md`, and diff the kit's `engine/`, `sandbox/` against `engine/`, `engine_2027/`. Put the new kit in place, then regenerate the schema (`.venv/bin/python bench/contract/derive_schema.py`) and re-run checklist steps 2 to 8 against it. Then, per assumption (the audit table is in `docs/season2/notes/format-assumptions.md`; rows 4/5, 2/3 and 10 (with 7) are the three still open):

| Assumption | If the kit breaks it, you see | Test |
|---|---|---|
| Stacks chain from hand to hand (rows 1 to 3) | tracker skips hands (`live.hand_skip.self_check` high) | `tests/test_reanchor.py`; `results/experiments/reset/ev8t/t12_matches.py t2` on the debug twin; skips must be near 0 of 400 |
| Start stack is 10,000 and the standing modifier is inert (rows 4, 5, 6) | `_init_stack` not 10,000 in the probe | `results/experiments/reset/ev8t/audit_probe.py capture` then `replay`; then a match with other stacks via `bench/short_start.py` (`pool/scenarios/short_v0.json`, `tests/test_short_start.py`) |
| Six players dealt in, no one busted at hand start (rows 7 to 9) | short-handed keys read, tightness entered | `tests/test_seated_count.py`; short-handed scenarios as above; compare counters `ev.fired.*` against the standard run |
| Short-stack guards never fire (row 10) | counters `ev.held_guard`, `evs.held_short` nonzero | run the debug twin on `short_v0.json`; read them from the `dbg` field of the match record |
| 400 hands, 200-action window, blinds 50/100 (rows 11 to 14) | `match_action_log` shorter or longer than 200, blind fields appear | `tests/test_real_logs.py`, `tests/test_fmt_from_game.py`; `contract.py check` shows new keys; request fields `small_blind`, `big_blind`, `can_raise` are already read when present |
| Does the kit keep one bot process for several matches, and does it send any message type beyond `warmup` and `action_request`? | first: tracker errors for every hand of the second match (K3); second: the organisers' runner logs errors and the bot folds (K2) | process reuse: `.venv/bin/python results/experiments/rc1/fuzz/probe_k3f.py` [errors on the second match show K3]; message types: `contract.py check`, then send each extra type through `container_drive.py lines` [reply must be an action, not `{"ok": true}`]; repros in `fuzz/repro/K2_*`, `K3_*` |

The two process-level risks found by the fuzz drill are fixed in `ev8u`: a second match in one process (K3, `newmatch=reset`), and non-request messages (K2, `anymsg=act`); K1 (short raise) by `shortraise=allin`. Probe: `.venv/bin/python results/experiments/rc1/fuzz/probe_k3f.py` should show 0 tracker errors on the second match. Carrying the opponent model across matches is not in `ev8u` (IDEAS E62).

## 4. Day of the event

1. Re-read fullhousehackathon.com and the kit repository; if either changed since the last check, stop and do section 3 first.
2. Upload only the file with the hash in section 1 (and nothing else: no `data/`).
3. Right after upload, if the platform offers a practice or smoke match: read the bot's error and time-out count; target 0.
4. After round 1: look for `fold` with `error` in whatever the platform shows; the bot never crashes by design, so any error line is the platform's.
5. Keep a note of every look at sealed data in `SEALED_LOG.md`; nothing here needs it.
6. If a re-upload is allowed and a section 2 check fails, switch to the fallback below.

## 5. Fallbacks: `ev8t`, then `ev3g`

Second choice `ev8t`: `results/experiments/ev3/frozen/ev8t/bot.py`, 510,023 bytes, sha256 `6b84a3f9e40793a70831981dc6322bd018a212db8978ef78c3c740882aacd0c3`. It is the build Gate 2 passed. Use it if a section 2 check fails on `ev8u` but passes on it.
Third choice `ev3g`: `results/experiments/ev3/frozen/ev3g/bot.py`, 358,430 bytes, sha256 `490a76bf9b57606d5094b9aa01c2436899a3a3bb118fd2974c7c3026b6417eed`, the reference Gate 2 beat. Use it if the new kit changes a format row that only the newer builds lean on and the section 3 test for that row fails, or a debug dry run on the kit shows more than 5% of requests with `live.tracker_error`. A tracker-wide failure hits all three: then the choice is a judgment call for the lead (these rules are proposed here; no earlier ruling).

## 6. Where the records live

- Checks and outputs: `docs/season2/notes/rc1-checks.md` (for `ev8t`); raw `results/experiments/rc1/{logs,runs,fuzz}`; drivers `container_drive.py`, `drive_match.py`, `fuzz/fuzz_run.py`.
- Smallest failing requests: `results/experiments/rc1/fuzz/repro/` (K1 to K4).
- Source lines quoted in the checks (commit `c8f5cf1`): `results/experiments/rc1/src_c8f5cf1/s9/`.
- Gate results and plan: `docs/season2/gate2-plan.md`, `docs/season2/notes/format-assumptions.md`, `STATUS.md`, `EXPERIMENTS.md`.
- Frozen builds and hashes: `results/experiments/ev3/frozen/`, `frozen.sha256`.
