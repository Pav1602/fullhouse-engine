# RC1 checks: is `ev8t` safe to upload?

Candidate: `results/experiments/ev3/frozen/ev8t/bot.py`, 510,023 bytes, sha256 `6b84a3f9e40793a70831981dc6322bd018a212db8978ef78c3c740882aacd0c3` (matches `results/experiments/ev3/frozen/frozen.sha256`). No data folder. Nothing under `s9/`, `tools/bundle.py` or any `frozen/` folder was touched. A byte copy sits at `results/experiments/rc1/pkg/ev8t/bot.py` (same hash) so containers mount a folder with no `__pycache__`. All records are under `results/experiments/rc1/` (`logs/` has every output quoted below; `runs/` the raw JSON; `fuzz/` the fuzz code, results and repros). Every run used `PYTHONHASHSEED=0`. The machine was busy with other jobs the whole time (load average 15 to 28 on 28 cores), so absolute times are pessimistic.

## Table

| # | Check | Result | Pass |
|---|---|---|---|
| 1 | bot.py under 5 MB | 510,023 B of 5,242,880 (9.7%) | PASS |
| 2 | data folder under 200 MB | no data folder (0 B) | PASS |
| 3 | official validator (`sandbox/validator.py`) | PASSED, 4 of 4 behavioural tests | PASS |
| 4 | contract check (`bench/contract/contract.py`) | static, dynamic, dynamic_2027, validator all pass | PASS |
| 5 | AST scan, every banned construct | 0 hits for threading, multiprocessing, subprocess, pickle, socket, ctypes, importlib, eval, exec, `__import__`, `compile`, `open(`, `import os`, `time.sleep`, module-level `random` | PASS |
| 6 | wall clock outside the budget manager | 2 hits, both in `legacy_base.py` (a 1.6 s late-reply guard); telemetry-only clock in `live.py` | PASS with note |
| 7 | rebuild from source reproduces the hash | yes from commit `c8f5cf1`; NOT from current HEAD or the working tree | PASS with note |
| 8 | cold start, 10 starts, half core | start to warm-up reply 1.94 to 2.29 s; import 0.30 to 0.48 s; warm-up call at most 6 ms; allowance 30 s | PASS |
| 9 | warm-up at 1/33 of the CPU (0.015) | 15.6 s | PASS |
| 10 | peak memory, 400-hand six-player matches, 768 MB limit | 24.4 to 26.3 MB over 28 matches (0.5 CPU); 43.7 MB worst (fuzz with a 20,000-entry log) | PASS |
| 11 | same seed twice gives identical actions | 3 of 3 match pairs identical; 5,630 recorded requests identical in 2 fresh containers; identical at 0.25, 0.125, 0.06, 0.03, 0.015 CPU | PASS |
| 12 | decision time, 305,888 stored container decisions | p50 1 ms, p99 6 ms, p99.9 8 ms, max 60 ms, none above 1 s | PASS |
| 13 | decision time at a quarter core, 12 matches | 4,651 decisions, p99 30 ms, max 68 ms, none above 1 s, 0 errors | PASS |
| 14 | slower machine, 5,630 real requests | no time-out and unchanged replies down to 0.015 CPU (33 times slower than the contest half core, max 794 ms). At 0.01 CPU, the lowest the runtime accepts (50 times slower): 750 requests, max 997 ms, 0 errors, one of two runs had at least one reply changed by the budget | PASS |
| 15 | budget manager degrades gracefully | at a ceiling 75,000 times shorter than real, every reply still legal, max 13 ms | PASS |
| 16 | fuzz, in process | 11,260 requests (7,345 mutated), 0 exceptions, 0 hangs, 0 over 2 s; 111 replies strictly illegal, all one class (K1) | PASS with note |
| 17 | fuzz, container protocol | 450 lines (434 requests), 0 differences from in-process, 0 crashes; 3 K1; 22 non-request messages answered with an error fold (K2) | PASS with note |
| 18 | fuzz classes | 4 in `s9/` (K1 to K4) plus 1 in the official runner (R1) | see section 4 |
| 19 | `.venv/bin/python -m pytest tests -q` | 9 failed, 404 passed, 2 xfailed (20 min under load). 5 of the 9 also fail on a clean copy of HEAD; none touches the frozen bot or the bundle's behaviour (see section 5) | FAIL (not caused by this work; does not block the upload) |

Blocks an upload: nothing in rows 1 to 17. Row 19 is red for reasons outside the bot (section 5). See "Findings" at the end of section 4 and the rebuild note in row 7.

## 1. Static checks

```
$ stat -c '%s bytes' results/experiments/rc1/pkg/ev8t/bot.py ; sha256sum results/experiments/rc1/pkg/ev8t/bot.py ; grep ev8t/bot.py results/experiments/ev3/frozen/frozen.sha256
510023 bytes
6b84a3f9e40793a70831981dc6322bd018a212db8978ef78c3c740882aacd0c3  results/experiments/rc1/pkg/ev8t/bot.py
6b84a3f9e40793a70831981dc6322bd018a212db8978ef78c3c740882aacd0c3  results/experiments/ev3/frozen/ev8t/bot.py
$ du -sb results/experiments/rc1/pkg/ev8t        # whole upload folder
510023	results/experiments/rc1/pkg/ev8t             # only bot.py, so the data folder is empty
$ .venv/bin/python sandbox/validator.py results/experiments/rc1/pkg/ev8t/    # log: logs/validator.txt
PASSED ... preflop_call_or_fold {'action': 'raise', 'amount': 201} | postflop_can_check {'action': 'check'} | river_facing_large_bet {'action': 'call'} | short_stack_all_in_decision {'action': 'fold'}
$ .venv/bin/python bench/contract/contract.py check results/experiments/rc1/pkg/ev8t/bot.py --hands 20    # log: logs/contract_check.txt
CONTRACT CHECK ...: PASS   [static] pass  [dynamic] pass  [dynamic_2027] pass  [official validator, informational] PASSED
```

The official validator (`sandbox/validator.py`, limits at lines 39 to 40; banned imports at 56 to 64) allows `import os`; CLAUDE.md bans it, so the AST scan below covers it.

AST scan (`results/experiments/rc1/ast_scan.py`, output `logs/ast_scan.txt`; it walks the whole bundle and names the `s9/` module of each hit):

```
$ .venv/bin/python results/experiments/rc1/ast_scan.py results/experiments/rc1/pkg/ev8t/bot.py
Random()      3 hits   legacy_base.py:594 random.Random(crc32 of hand seed); rng.py:63 random.Random(self.seed()); main.py:73 Random(1) in warm-up   (all seeded)
call:locals  71 hits   legacy_base.py, `_log_decision(state, branch, locals())` debug logging, no reflection on bot code
wallclock     2 hits   legacy_base.py:2135 and :2157 (time.time)
```

Nothing else matched: no `threading`, `multiprocessing`, `subprocess`, `pickle`, `socket`, `ctypes`, `importlib`, `asyncio`, `os`, `sys`, `io`, `pathlib`, `datetime`; no `eval`, `exec`, `compile`, `__import__`; no `open(` of any mode; no `time.sleep`; no `random.random()` or other module-level random; no numpy random. Imports present: `json`, `math`, `random`, `statistics`, `time`, `zlib`, `collections`, `dataclasses`, `typing`, `numpy`, `eval7` (inside a guard). Line numbers are from the c8f5cf1 source (`results/experiments/rc1/src_c8f5cf1/s9/`).

Wall clock:
- `s9/budget.py:14` the budget manager (`time.perf_counter`), ceiling 0.75 s (`s9/main.py:CEILING_S`). Branches on it: polled by the anytime loops and checked at the end of `decide` (`s9/main.py:99`).
- `s9/legacy_base.py:2135, 2157` `time.time()`: if the base took more than 1.6 s (`time_budget_sec`) the reply becomes check or fold. A second, older guard outside the budget manager. It never fired in any run here (every decision was under 0.8 s).
- `s9/live.py:127 to 148` `perf_counter` only feeds debug counters; no branch.

Rebuild (row 7). `results/experiments/ev8/build.sh` (second-to-last line) rebuilt from the working tree gives a different file:

```
$ .venv/bin/python tools/bundle.py --live-model --flags "<ev8t flags>" --out results/experiments/rc1/rebuild_working_tree_NOT_THE_CANDIDATE/ev8t
513780 bytes  sha256 bfa4e2400b05ee10...                 # working tree: 5 s9 files edited and not committed, plus s9/audit.py
$ git archive HEAD s9 s9data tools/bundle.py | tar -x -C $SCRATCH/head_src ; (cd $SCRATCH/head_src; same command)
510623 bytes  sha256 659b7b5ef922817a...                 # HEAD 9e1f254: adds the default-off trap_probe code
$ git archive c8f5cf1 s9 s9data tools/bundle.py | tar -x -C $SCRATCH/c8f_src ; (cd $SCRATCH/c8f_src; same command)
510023 bytes  sha256 6b84a3f9e40793a70...  cmp: IDENTICAL to frozen/ev8t/bot.py
```

The frozen file is reproducible, but only from commit `c8f5cf1`. Upload the frozen file, never a fresh build from HEAD.

## 2. Dynamic checks in the container

Official image `fullhouse-sandbox:latest`, official flags (`--network none --memory 768m --memory-swap 768m --cpus 0.5 --read-only --no-new-privileges --tmpfs /tmp:size=20m`, bot mounted `:ro`), through `bench/container/docker` (podman). Limits confirmed from inside the cgroup: `memory.max` 805306368, `cpu.max` 50000 100000. Drivers: `results/experiments/rc1/container_drive.py` (official `sandbox/runner.py`, own driver), `results/experiments/rc1/drive_match.py` (official `sandbox/match.py` unmodified, 6 bots: ours plus the 5 vendored reference bots).

Cold start (`container_drive.py cold ... 0.5 10`, record `runs/cold_c0.5.json`; probe `coldprobe.py` times the runner's own import path in the same limits; the read-only mount means the bot is compiled from source each time):

```
start -> warm-up reply (s): 2.222 2.295 2.239 2.255 2.000 1.941 1.961 2.142 2.233 2.025   (min 1.94, median 2.18, max 2.29)
import (s):                 0.457 0.410 0.395 0.412 0.388 0.413 0.483 0.300 0.324 0.329   (min 0.30, max 0.48)
warm-up decide() (s):       0.003 to 0.006
```

The 30 s warm-up allowance is used to under 8%. At 0.015 CPU the same warm-up takes 15.6 s (`runs/replay_c0.015_a.json`, field `warmup_s`, which includes container start).

Peak memory (cgroup `memory.peak` read before the container stops; `runs/*_c0.5_*.json`, field `mem_peak_mb`): 28 matches at 0.5 CPU, 10,870 hands, 24.4 to 26.3 MB; 12 at 0.25 CPU 24.8 to 26.1; 6 at 0.125 24.7 to 26.1; replay of 5,630 recorded requests 28.1 to 28.7; fuzz with mutated requests (log of up to 20,000 entries) 43.7 MB. Stored runs (debug build) peak 35.7 MB. The limit is 768 MB.

Determinism:
- `DET=1` field (mathematician and ref_bot_2 only: the other reference bots call unseeded `random`, so two runs of them see different opponents; verified, `grep random bots/*/bot.py`): seeds 31, 32, 33, each run twice at the same time, 400 hands, reply digests (`logs/det_*.log`): `fbaaa5ee...` x2, `feea2337...` x2, `c3f5bd7a...` x2; 652, 394 and 668 hero decisions. Identical.
- `container_drive.py replay` of the 12 recorded matches (5,630 requests) twice at 0.5 CPU: both digest `0e7f3aa025faa5fc45dd3bdca97fbe67`; the same digest at 0.25, 0.125, 0.06, 0.03 and 0.015 CPU (`logs/replay_summary.txt`).
- Container reply stream against an in-process fresh import on the same 434 requests: 0 differences (`fuzz/container_fuzz_report.json`).

## 3. Timing

Stored container runs, `results/runs/g2b_ev8t_g21c/matches.jsonl` (432 matches) and `.../g2b_ev8t_g22/matches.jsonl` (288), `python3 results/experiments/rc1/stored_timing.py` (log `logs/stored_timing.txt`). Only timing, error and illegal-count fields were read. Two cautions: (a) the hero in these runs is the `ev8t_debug` twin (`spec.bots`), not the release file; (b) the field `decision_time` is empty (`n` 0 for every bot), so the numbers are from `hero_dec_ms`, the host-side round trip per hero decision in whole milliseconds (written by `results/experiments/realcode/rcworker.py:56`; `tools/gate1/gate_table.py:187` labels it host round trip), which includes the pipe. `host_decision.hero.max_s` gives the same maxima.

| run | matches | decisions | p50 | p99 | p99.9 | max | >1.0 s | >1.5 s | >2.0 s | hero errors |
|---|---|---|---|---|---|---|---|---|---|---|
| g2b_ev8t_g21c | 432 | 192,431 | 1 ms | 6 ms | 8 ms | 60 ms | 0 | 0 | 0 | 0 |
| g2b_ev8t_g22 | 288 | 113,457 | 1 ms | 6 ms | 8 ms | 46 ms | 0 | 0 | 0 | 0 |
| both | 720 | 305,888 | 1 ms | 6 ms | 8 ms | 60 ms | 0 | 0 | 0 | 0 |

All 720 matches status ok. The hero `illegal` counter in these runs shows `call_when_free` 20 times (engine turns it into a check, `engine/game.py:395-399`); not reproduced in any run here (see class note in section 4).

Fresh stress runs, release build, official `match.py` in containers, 400 hands, six players (ours plus the five reference bots, ours in a different seat per match), `BOT_CPUS` varied (`drive_match.py`, summary `summarize_runs.py`; `logs/` and `runs/`). The hero often busts early against these reference bots, so decision counts per match are small; the replay rows below add 5,630 real requests per setting.

| setting | matches | hero decisions | p50 | p99 | p99.9 | max | >1.0 s | >1.5 s | >2.0 s | errors |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.5 CPU (contest) | 28 | 10,638 | 1.9 ms | 6.4 | 12.5 | 50 | 0 | 0 | 0 | 0 |
| 0.25 CPU | 12 | 4,651 | 1.9 ms | 30 | 59 | 68 | 0 | 0 | 0 | 0 |
| 0.125 CPU | 6 | 2,479 | 1.9 ms | 73 | 96 | 722 | 0 | 0 | 0 | 0 |

Replay of the 12 recorded real matches (5,630 requests) through the official runner in a container (`container_drive.py replay`, `logs/replay_summary.txt`; round trip per request; at low quota the tail is the kernel pausing the container for the rest of each 100 ms period, not computation):

| CPU | x slower than 0.5 | p50 | p99 | p99.9 | max | >1.0 s | >1.5 s | >2.0 s | errors | replies equal to 0.5 CPU |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.5 (twice) | 1 | 2.0 ms | 27.4 / 33.2 | 38.9 / 38.7 | 42.8 / 40.3 ms | 0 | 0 | 0 | 0 | yes |
| 0.25 | 2 | 2.3 | 76 | 82 | 87 | 0 | 0 | 0 | 0 | yes |
| 0.125 | 4 | 2.2 | 93 | 100 | 101 | 0 | 0 | 0 | 0 | yes |
| 0.06 | 8 | 2.9 | 155 | 197 | 245 | 0 | 0 | 0 | 0 | yes |
| 0.03 | 17 | 96 | 293 | 389 | 496 | 0 | 0 | 0 | 0 | yes |
| 0.015 | 33 | 190 | 592 | 697 | 794 | 0 | 0 | 0 | 0 | yes |
| 0.01 (match00 only, 750 requests, two runs) | 50 | 296 | 894 | 997 | 997 | 0 | 0 | 0 | 0 | run 2 yes (0 of 750 differ); run 1 no (digest differs, replies not stored) |

Answer to "how much slower can the organisers' machine be": the container runtime will not go below 0.01 CPU (`crun: write to cpu.max: Invalid argument` at 0.008, 800 microseconds of quota), which is 50 times slower than the half core. Down to 0.015 CPU (33 times slower) nothing times out and the replies are bit-identical, because the bot's own work is about 1 ms per decision and never reaches the 0.75 s ceiling. At 0.01 CPU the warm-up takes 19.3 and 20.1 s (30 s allowed) and the slowest decision 900 and 997 ms (limit 2,000 ms): the budget ceiling is what keeps it there (maxima 245, 496, 794, 900-997 ms at 8, 17, 33, 50 times slower: the growth flattens near 1 s). In one of the two 0.01 runs the reply stream differed from the 0.5 CPU stream (digest `a9888c5a...` against `b017d7f7...`; the second run gave `b017d7f7...`, identical; `logs/replay_c0.01_compare.txt`): at that speed the budget occasionally cuts a decision, so output depends on timing; every reply was legal and 0 requests errored. Nothing below 0.01 CPU could be tested. The warm-up grows as the CPU shrinks (2.9 to 3.9 s at 0.5 to 0.125, 7.8 s at 0.06, 10.6 s at 0.03, 15.6 s at 0.015, about 20 s at 0.01, `container_drive.py` field `warmup_s`, which includes container start), so it, not the 2 s decision limit, is the first limit a much slower machine would hit; 30 s is allowed.

Budget manager drill (`results/experiments/rc1/fuzz/budget_degrade.py`, log `logs/budget_degrade.txt`). A slower machine is emulated by shrinking the wall-clock ceiling `main.CEILING_S` (0.75 s) so every anytime loop sees `expired()` sooner; 5,630 real requests, debug build for the counters, release build for legality:

```
ceiling_s       n budget_out    differ   tmax_s   release failures
0.75         5630         0         0    0.052   none
0.1          5630         1         0    0.166   none
0.03         5630         1         0    0.092   none
0.01         5630         8         3    0.012   none
0.003        5630       564       161    0.009   none
0.001        5630      3527      1136    0.182   none
0.0003       5630      5482      1258    0.014   none
1e-05        5630      5630      1287    0.013   none
```

(`budget_out` = decisions where the budget ran out and `_fallback` ran, `differ` = replies different from the 0.75 s run.) With the budget out on every single decision all replies stay legal and fast, and 23% of replies change: play gets worse, not broken. The budget only starts to bite at a ceiling about 75 times shorter than the real one (0.01 s: 0.14% of decisions). Ceiling shrinking does not slow code that never polls the budget (tracker and opponent-model step); the container runs above cover that part for real.

## 4. Fuzz drill

Method: `results/experiments/rc1/fuzz/fuzzlib.py` (28 mutators, the oracle, the exception tracer), `fuzz_run.py` (in process), `container_fuzz.py` (container protocol), `make_repros.py` (repros). Base requests: the 12 recorded matches in `bench/contract/recordings/` (5,630 real official-engine requests) walked in order so tracker state builds up; each request is mutated with probability 0.65 (one mutator, a second with probability 0.2). Mutators: missing top-level and player keys, extra keys (including `can_raise`, `small_blind`, `big_blind`), unknown and `hand_complete`-style message types, empty or truncated or None or 20,000-entry `match_action_log`, entries with no or None or string amount and junk entries, 1 to 10 players, stacks of 0, 1, 2, 49, 99, blinds scaled by 0.01 to 100 (all chip fields), starting stacks scaled by 0.002 to 1000, `min_raise_to` above our stack, `bot_id` changing (suffix, swap, None, int, duplicate), `hand_num` jumping, going backwards, shuffled, negative, string, 10^12, and `hand_id` changing, duplicate seats, odd `seat_to_act`, our seat missing, cards in the wrong format, board and street mismatch, huge numbers (10^30, `inf`, `nan`), numbers as strings or floats or bools, inconsistent `can_check`, garbage `players`, replayed old hands.

Pass for a request: no exception escapes `decide`, no hang over 6 s, time under 2 s, reply JSON-serialisable, and when the request's legal-action fields are well formed (ints, `can_check` equal to `amount_owed == 0`, `min_raise_to >= current_bet`, stack above 0), the reply is strictly legal: `check` only if free, `call` only if owing, `raise` with an integer amount from `min_raise_to` to stack plus bet, `all_in` always.

In process (release build, `fuzz/run_rel.json`, command `PYTHONHASHSEED=0 .venv/bin/python results/experiments/rc1/fuzz/fuzz_run.py results/experiments/rc1/fuzz/run_rel.json 2 --passes 2`, log `logs/fuzz_rel.txt`):

```
requests total=11260 mutated=7345 control=3915
time max 0.065 s, p99 0.0096 s
failure code totals: {'strict:raise_when_cannot_cover_min': 111}
```

5,733 of the 7,345 mutated requests were still well formed in the legal-action fields. The 3,915 unmutated requests in the same runs: 0 failures. A first run with another seed (`fuzz/run_s1.json`, seed 1, 5,630 requests, 3,685 mutated): the same single failure code, 81 times. The same 11,260 requests through the debug twin (`fuzz/run_dbg.json`) count how often `decide` swallowed an exception: 209 requests (`guard.exception`), listed per mutator below. Clean recorded requests give 0 (`logs/clean_baseline_dbg.txt`).

| mutator | requests | well-formed | K1 failures (release) | decide() swallowed an exception (debug build, requests) |
|---|---|---|---|---|
| action_log_bad | 265 | 246 | 1 | 138 |
| blinds_scaled | 253 | 239 | 1 | 3 |
| board_street_mismatch | 265 | 254 | 0 | 0 |
| bot_id_change | 278 | 272 | 1 | 2 |
| can_check_inconsistent | 266 | 2 | 0 | 1 |
| cards_format | 278 | 272 | 0 | 2 |
| duplicate_seats | 261 | 248 | 0 | 1 |
| extra_keys | 284 | 279 | 1 | 2 |
| hand_complete_style | 264 | 1 | 0 | 0 |
| hand_num_jump | 277 | 263 | 1 | 0 |
| huge_numbers | 269 | 57 | 1 | 1 |
| log_bad_entries | 256 | 250 | 0 | 0 |
| log_empty_or_none | 274 | 264 | 1 | 0 |
| log_huge | 244 | 236 | 0 | 0 |
| log_no_amount | 242 | 236 | 1 | 1 |
| log_truncated | 255 | 243 | 0 | 0 |
| min_raise_above_stack | 232 | 223 | 47 | 3 |
| missing_key | 237 | 139 | 0 | 2 |
| missing_player_key | 248 | 241 | 2 | 3 |
| n_players | 261 | 247 | 0 | 1 |
| numeric_types | 264 | 5 | 0 | 41 |
| own_seat_missing | 235 | 229 | 0 | 2 |
| players_garbage | 255 | 244 | 1 | 1 |
| pot_zero_or_inconsistent | 280 | 270 | 0 | 0 |
| replay_old_hand | 6 | 6 | 0 | 0 |
| seat_to_act_odd | 278 | 274 | 0 | 2 |
| stacks_scaled | 269 | 256 | 10 | 1 |
| tiny_stack | 269 | 237 | 43 | 2 |
| unknown_type | 280 | 0 | 0 | 0 |
| total mutated | 7345 | 5733 | 111 | 209 |

Unmutated control requests in the same runs: 3,915, all well formed, 0 failures. Mutator is the first one applied; the request may carry a second.

Container protocol (`container_fuzz.py gen ... 5 450`, `container_drive.py lines ... 0.5`, `container_fuzz.py check`; report `fuzz/container_fuzz_report.json`): 450 lines sent to the official runner in the half-core container (434 requests, 16 deliberately invalid JSON lines), compared with an in-process replay of the same lines:

```
{"lines": 450, "requests": 434, "mismatch_vs_inprocess": 0, "tally": {"ok_total": 412, "bad_json_line_handled_by_runner": 16,
 "nonaction_msg:runner_reply=exception": 22, "strict:raise_when_cannot_cover_min": 3}, "runner_died_at": null, "rc": 0, "mem_peak_mb": 43.7, "max_roundtrip_ms": 83.51}
```

One more runner-level probe (`logs`: `runs/runner_nondict.json`): a JSON line that is not an object (`[1,2]`) kills the official runner (see R1).

Failure classes. "Official" means the vendored official engine (`engine/`, `sandbox/`, commit a80b269); "later" means `engine_2027/` (a later upstream commit, which adds blinds and stack arguments and `can_raise`, `small_blind`, `big_blind` request fields) or a format we cannot see. Source lines are from the build's source, commit `c8f5cf1` (`results/experiments/rc1/src_c8f5cf1/s9/`).

| class | what happens | smallest request (`fuzz/repro/`) | where in `s9/` | official engine can send it? |
|---|---|---|---|---|
| K1 raise below the minimum when the stack cannot cover a minimum raise | reply `{"action":"raise","amount":<stack>}` where `amount < min_raise_to`. 111 of 7,345 in process, 3 of 434 in the container, 31 of 22,452 rows of the stored real corpus `results/s9_equiv/records.jsonl.gz` (0.14%), 1 of 5,347 decisions in fresh container matches (`rc1_s61_r1_h0001`: stack 6,527, `min_raise_to` 15,401, reply raise 8,974) | `K1_raise_below_min_when_short.request.json` (first recorded preflop request with `your_stack` 150; reply raise 150) | `legacy_base.py:542-544` (`safe_raise_amount` clamps to stack plus bet after raising to the minimum) | yes, it happens in ordinary play: `engine/game.py:566` always sends `min_raise_to = current_bet + min_raise` whatever the stack. The engine repairs it: `engine/game.py:403-407` raises the amount to the minimum, sees `chips_needed >= p.stack` and makes it `all_in`. Harmless; the reply is a jam. |
| K2 non-request message gets `{"ok": true}` | any `type` other than `warmup` or `action_request` (`hand_complete`, `ACTION_REQUEST`, a trailing space, a missing type) is answered `{"ok": true}`; the official runner then logs a `ValueError` and sends `{"action":"fold","error":"exception"}` (`sandbox/runner.py:108` and `:123`). 22 of 450 container lines | `K2_non_action_message.request.json` | `main.py:86` (`return {"ok": True}`) | no. `sandbox/match.py:185` sends the warm-up and `:220,290` only `action_request`; `engine/game.py:584` builds a `hand_complete` result but the loop never forwards it. `engine_2027/sandbox/match.py:273,303,380` is the same. Only a changed engine could. If it ever sent a type we do not know, we would fold every hand. |
| K3 tracker latches a wrong hand number | one request whose `hand_id` number runs ahead (or a second match fed to the same process, numbering back at 0) makes `Tracker.update` raise `hand number went backwards` on every later request until the real numbering passes the latched one. The bot keeps replying legally, but the opponent model is not updated: debug counter `live.tracker_error` on requests 3 and 4 of the repro; second match in the same process: 481 of 786 requests (`logs/probe_second_match.txt`); after one poisoned request 444 of 1,341 clean requests with the error until the end of the window (`fuzz/recovery.json`; all other mutators recover at once) | `K3_hand_number_latch.sequence.json` (4 requests; the first has `hand_id` `contract00_h8669`) | `tracker.py:576` (`h_cur` from the `hand_id` suffix, parser `tracker.py:32-40`), `tracker.py:619` (raise), `tracker.py:442-449` (swallowed, `degraded` set) | no. `sandbox/match.py:248` numbers hands up from 0 inside one match and `:230` starts new bot processes for each match. A later kit that reuses one process for several matches, or restarts numbering, could. |
| K4 swallowed exception becomes a fold | `action_log` set to None or containing None (or `min_raise_to` removed, `players` None, `your_cards` None): an exception escapes `legacy_decide` outside its own try block and `main.decide` falls back to check or fold. With `As Ks` facing a raise the clean reply is `raise 201`, the mutated reply is `fold`. Legal, but a forced fold. 209 of 7,345 mutated requests (138 of 265 with a bad `action_log`, 41 of 264 with numbers as strings) | `K4_action_log_none.request.json` | `legacy_base.py:2142-2143` (`sum(... for evt in game_state.get("action_log", []))` before the `try` at 2146), caught at `main.py:103-108`, `_fallback` `main.py:37-46` | no. `engine/game.py:573` always sends `list(self.action_log)` of dicts, all numbers are ints. A changed engine that drops or renames `action_log` could. |
| R1 (not `s9/`) official runner dies on a non-object JSON line | `[1,2]` raises `AttributeError` at `sandbox/runner.py:99` outside the `try`; the process exits (rc 1) and the bot is dead for the rest of the match | `fuzz/runner_nondict_lines.txt` | `sandbox/runner.py:99` (frozen, official) | no. `match.py` only writes objects. Listed so nobody blames the bot. |

Worth a line each, none a failure: an empty line sends no reply (`sandbox/runner.py:85-86`), so a driver that waits for one would hang (our drivers never send one); invalid JSON gets an error fold, handled (16 of 16). `call` on a free check was seen 20 times in 305,888 stored decisions (debug build, `illegal` counter) and 0 times in 22,452 corpus rows, 5,630 recorded requests and 5,347 fresh container decisions here, so no repro; the engine turns it into a check (`engine/game.py:395-399`).

Findings for the lead (reported, not fixed):
1. Worst, by consequence: K3. If a 2027 kit reuses a process across matches or restarts hand numbering, the opponent model goes quiet for as many hands as the previous match had, with no error anywhere visible to the organisers, and play falls back to the base strategy. Nothing in the official engine does this. Test before upload once the kit appears (runbook, section 3).
2. Second: K2 (silent fold on any unknown message type). Not a risk with the official `match.py`; check against the new kit's message list.
3. K1 happens in real play and costs nothing. K4 needs a changed `action_log`.
4. The frozen file cannot be rebuilt from HEAD (row 7).

## 5. Test suite

```
$ PYTHONHASHSEED=0 nice -n 15 .venv/bin/python -m pytest tests -q -p no:cacheprovider      # log: logs/pytest.txt
9 failed, 404 passed, 2 xfailed, 7 warnings in 1204.60s (0:20:04)
FAILED tests/test_eq_cal2.py::test_dispatcher_keeps_every_other_value_and_the_flag_check
FAILED tests/test_eq_cal2.py::test_bundler_includes_eq_cal2_only_for_veto2
FAILED tests/test_eq_cal2.py::test_veto2_with_a_neutral_table_answers_like_the_frozen_veto
FAILED tests/test_eq_cal2.py::test_veto2_debug_counts_hands_and_bands_on_the_corpus
FAILED tests/test_eq_cal3.py::test_bundler
FAILED tests/test_ev_engine.py::test_defenders_behave_as_described
FAILED tests/test_ev_engine.py::test_v12_flag_uses_tables12_and_its_constant_and_v11_stays_v11
FAILED tests/test_ev_rungs_v3.py::test_steal_v2_flag_value_accepted_and_junk_rejected
FAILED tests/test_ev_rungs_v3.py::test_bundler_accepts_and_rejects_rr4_flags
```

Cause, checked: the working tree has uncommitted edits made by another job while this ran (`git status`: `s9/eq_cal.py`, `s9/ev_def3.py`, `s9/ev_engine.py`, `s9/features.py`, `s9/rng.py`, `tools/bundle.py` modified; `s9/audit.py` and `tests/test_audit.py` new), and several tests pin old flag values or bundle hashes (`eq_cal value must be off, veto, veto_calls, sub, veto_nt or veto_tr, got 'veto2'`; `DID NOT RAISE`; a bundle `content-sha256` mismatch). To separate the two, the same tests were run on a clean copy of HEAD made with `git archive HEAD` (in the scratch folder, no checkout): 5 fail there too (`test_bundler_includes_eq_cal2_only_for_veto2`, `test_eq_cal3.py::test_bundler`, `test_v12_flag_uses_tables12...`, `test_steal_v2_flag_value_accepted...`, `test_bundler_accepts_and_rejects_rr4_flags`); `test_dispatcher_keeps_every_other_value_and_the_flag_check` and `test_defenders_behave_as_described` pass on HEAD and fail only in the dirty working tree; the other two (`test_veto2_*`) were skipped on the partial copy (records missing), so unknown. All nine test the bundler or development flags, not the frozen file. `tests/test_live_model.py`, `tests/test_reanchor.py`, `tests/test_contract.py`, `tests/test_real_logs.py` and `tests/test_failure_states.py` are not in the failed list. Not fixed (out of scope: no edits under `s9/` or `tools/`).

Follow-up (test fixes, no `s9/` edits): three stale tests fixed by changing the junk value they expect to be rejected, because `v13`, steal `v3` are now valid (ev8t uses both): `tests/test_ev_engine.py:587` (`"v13"` to `"v99"`), `tests/test_ev_rungs_v3.py:128` and `:530` (`"v3"` to `"v9"`, `{"ev_steal": "v9"}`); the three now pass. Two byte-identity tests (`test_eq_cal2.py::test_bundler_includes_eq_cal2_only_for_veto2`, `test_eq_cal3.py::test_bundler`) fail because current `s9/` no longer bundles to the frozen bytes (HEAD added default-off trap_probe code in `main.py`/`features.py`); fixing needs `s9/`, left. The four working-tree-only failures (`test_dispatcher_keeps_every_other_value_and_the_flag_check`, `test_veto2_with_a_neutral_table_answers_like_the_frozen_veto`, `test_veto2_debug_counts_hands_and_bands_on_the_corpus`, `test_defenders_behave_as_described`) pass when run alone now, so they failed only while other agents were editing `s9/` (new `eq_cal` values `veto_nt`, `veto_tr`, `_AUDIT_HOOK`, `s9/audit.py`) during the 20-minute run.

`legacy_base.py:2135` sets `t0`; `:2157` replaces the computed action with check or fold if the base took over `time_budget_sec` (1.6 s, `:282`). It can change the action, not only cut work: with `m.CONFIG.time_budget_sec = 0.0` the AKs-facing-a-raise request replies `fold` (normal reply `raise 201`). Never reached in any run (slowest decision 0.997 s).
