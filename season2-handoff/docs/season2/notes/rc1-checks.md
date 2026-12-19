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

---

## ev8u (release candidate 2)

Candidate: `results/experiments/ev3/frozen/ev8u/bot.py`, 522,892 bytes, sha256 `764f5d9c5ae47b4ef4c8c3410fd95c78529c0ff546d154717dc3e066b4049bbd` (matches `frozen.sha256`; debug twin `ev8u_debug`). Checked on 19 December 2026 with the same commands as above, `PYTHONHASHSEED=0`, bot path changed. A byte copy sits at `results/experiments/rc1/pkg/ev8u/bot.py` (same hash, no `__pycache__`). Outputs are under `results/experiments/rc1/logs_u/` and `runs_u/`; the new fuzz outputs are `fuzz/v_*`. Two driver changes, no bot code: `container_drive.py` now reads the folder from env `RC_BOT` (default `ev8t`, so old commands are unchanged), and the in-process fuzz drivers read `FUZZ_BOT` / `FUZZ_DBG` (hook already in `fuzzlib.py`). New helpers: `ev8u_timing.py`, `ev8u_timing_summary.py`, `replay_compare_u.py`, `replay_compare_u2.py`. The machine was busy throughout: 1-minute load average on 28 cores is given beside each figure (3 workers at most from this job). HEAD is now `6ac5099`, which holds the `ev8u` source.

### Table

| # | Check | Result | Pass |
|---|---|---|---|
| 1 | bot.py under 5 MB; data folder | 522,892 B of 5,242,880 (10.0%); no data folder (`du -sb` of the upload folder = 522,892) | PASS |
| 2 | official validator | PASSED, 4 of 4 behavioural tests | PASS |
| 3 | contract check | static, dynamic, dynamic_2027, validator all pass (one static WARN, `unresolved_read` line 8369, informational) | PASS |
| 4 | AST scan | 0 hits for threading, multiprocessing, subprocess, pickle, socket, ctypes, importlib, eval, exec, `__import__`, `open(`, `import os`, sleep, module-level random. Same 3 seeded `Random()`, 71 `locals()`, 2 `time.time()` as `ev8t`; ONE NEW hit: `globals()` at `main.py` bot.py:8251 (`_nm_namespaces`, used by `newmatch=reset` to reset the bot's own module state; not reflection on anything else) | PASS with note |
| 5 | cold start, 10 starts, half core, twice | start to warm-up reply: run 1 (load 19) 2.35 to 17.5 s, median 2.9; run 2 (load 6.7) 1.55 to 16.6 s, median 3.1. Import 0.25 to 0.43 s (as `ev8t`), warm-up call 3 to 54 ms. Spread is container-start time on a busy host, not the bot; worst 17.5 s of 30 s allowed | PASS with note |
| 6 | peak memory, 400-hand six-player match, 768 MB limit | 24.7 MB (seed 11), 26.3 MB (two seed-31 matches); replay of 5,630 requests 28.0 MB; container fuzz 41.5 MB | PASS |
| 7 | same seed twice, identical actions | seed 31 (field of ref bots without unseeded random), two matches at the same time, 400 hands, 572 hero decisions each: reply digest `8faaa83155f398f818d9ce3e1731cfd4` twice | PASS |
| 8 | decision time, 24 container matches, half core | 9,691 decisions, p50 2 ms, p99 8, p99.9 11, max 15 ms; 0 above 1.0 s, 0 above 1.5 s, 0 errors (load 15.5 to 14.2) | PASS |
| 9 | decision time, 12 matches, quarter core | 4,887 decisions, p50 2, p99 11, p99.9 54, max 64 ms; 0 above 1.0 s, 0 above 1.5 s, 0 errors (load 16.3 to 17.7) | PASS |
| 10 | fuzz, in process (release) | seed 2: 11,260 requests (7,345 mutated), 0 failures of any code, max 0.093 s. Seed 1: 11,260 (7,408 mutated), 1 failure: `slow_1_to_2s`, 1.14 s | PASS with note (slow case below) |
| 11 | fuzz, container protocol | 450 lines (434 requests): 0 differences from in-process, 0 strict failures, 0 crashes; 22 non-request messages: 8 answered with an action, 14 (bare `hand_complete` form) still get the runner's error fold (class K2r) | PASS with note |
| 12 | fuzz, recovery after one poisoned request | 0 later errors for every mutator (28 x 1,341 clean requests) | PASS |
| 13 | K1, K2, K3 repro requests | K1 reply `all_in` (was `raise 150` below minimum); K2 request-shaped messages 0 of 2,256 unanswered (was 2,256 of 2,256); K3 sequence 0 tracker errors (was 2); second match in one process 0 of 786 tracker errors (was 481) | PASS (fixed) |
| 14 | the 1.4 s case | `log_huge` twice in a row, quadratic in `Tracker._align`; at half core in the container it takes 2.04 s: a time-out fold (section 4 below) | not a risk with the official engine (log is at most 200 entries) |
| 15 | hash and rebuild | frozen file matches `frozen.sha256`; rebuild from the working tree (HEAD `6ac5099`, `s9/` and `tools/` clean) is byte-identical | PASS |
| 16 | extra: replay of the 12 recorded matches (5,630 requests), half core | 0 errors, round trip p50 2.0 ms, p99 45.7 ms, max 60.1 ms (load 16.4); fresh process per match: 0 of 5,630 replies differ from `ev8t`; one process for all 12: 573 differ from `ev8t` (the K3 latch in `ev8t`), 0 differ between container and in-process `ev8u` | PASS |
| 17 | extra: budget manager drill | every reply legal at every ceiling down to 1e-5 s (`logs_u/budget_degrade.txt`) | PASS |
| 18 | not repeated | `pytest tests` (20 min; `ev8t` result: 9 failed, then 3 stale ones fixed; runbook has the open items); slower-machine replay at 0.125 to 0.01 CPU | not run |

### 1. Static checks

```
$ stat -c '%s bytes' results/experiments/rc1/pkg/ev8u/bot.py ; du -sb results/experiments/rc1/pkg/ev8u ; ls -A results/experiments/rc1/pkg/ev8u
522892 bytes
522892	results/experiments/rc1/pkg/ev8u
bot.py
$ .venv/bin/python sandbox/validator.py results/experiments/rc1/pkg/ev8u/       # log: logs_u/validator.txt
  preflop_call_or_fold {'action': 'raise', 'amount': 201} | postflop_can_check {'action': 'check'} | river_facing_large_bet {'action': 'call'} | short_stack_all_in_decision {'action': 'fold'}   (all 4 passed)
$ .venv/bin/python bench/contract/contract.py check results/experiments/rc1/pkg/ev8u/bot.py --hands 20     # logs_u/contract_check.txt
CONTRACT CHECK ...: PASS   [static] pass  [dynamic] pass  [dynamic_2027] pass  [official validator, informational] PASSED
$ .venv/bin/python results/experiments/rc1/ast_scan.py results/experiments/rc1/pkg/ev8u/bot.py     # logs_u/ast_scan.txt
Random()      3 hits  legacy_base.py:1165, rng.py:543, main.py:8223 (bot.py lines; all seeded)
call:globals  1 hit   main.py:8251   <- new; `_nm_namespaces()` returns [globals()] for newmatch=reset
call:locals  71 hits  legacy_base.py (debug logging)
wallclock     2 hits  legacy_base.py:2706 and :2728 (time.time, the 1.6 s guard)
```

Nothing else matched. Line numbers here are bot.py lines of the `ev8u` bundle.

### 2. Container at the real limits (`bench/container/docker`, official image, half core, 768 MB, no network, read-only)

Cold start (`RC_BOT=ev8u container_drive.py cold runs_u/cold_c0.5.json 0.5 10`, and a second run `cold_c0.5_run2.json`):

```
run 1, load 19.0: start -> warm-up reply (s) 17.487 2.471 5.154 2.885 10.742 2.679 2.354 5.558 3.060 6.540
                  import (s)                 0.319 0.386 0.408 0.416 0.423 0.429 0.408 0.346 0.385 0.337
                  warm-up decide() (s)       0.003 to 0.054
run 2, load 6.7:  start -> warm-up reply (s) 3.577 1.620 13.041 2.729 16.638 1.861 7.455 4.955 1.548 2.274
                  import (s)                 0.248 to 0.380 ;  warm-up decide() 0.003 to 0.004
```

`ev8t` gave 1.94 to 2.29 s for the same measurement (load 15 to 28), so the spread is wider now. The import and warm-up call did not change; the extra time is in the container runtime start (the container-start part is not the bot's; other jobs were starting containers on the same host). All starts are inside the 30 s allowance, the worst at 58%.

Peak memory (cgroup `memory.peak`, `drive_match.py`, official `sandbox/match.py`, ours plus the 5 reference bots, 400 hands):

```
$ BOT_CPUS=0.5 .venv/bin/python results/experiments/rc1/drive_match.py runs_u/m_c0.5_s11_r0.json 11 0 400 $PWD/results/experiments/rc1/pkg/ev8u
runs_u/m_c0.5_s11_r0.json 400 21 24.7 76.3 80a89913...  0     (400 hands, 21 hero decisions, 24.7 MB, 0 errors; load 16 to 25)
```

Same seed twice (`DET=1`, the field with no unseeded random, both matches at once):

```
$ DET=1 BOT_CPUS=0.5 drive_match.py runs_u/det_c0.5_s31_a.json 31 0 400 $PWD/.../pkg/ev8u   and   ..._b.json (same arguments)
runs_u/det_c0.5_s31_a.json 400 572 26.3 60.9 8faaa83155f398f818d9ce3e1731cfd4 0
runs_u/det_c0.5_s31_b.json 400 572 26.3 60.9 8faaa83155f398f818d9ce3e1731cfd4 0
```

Replay of the 12 recorded matches (5,630 requests) through the official runner, `RC_BOT=ev8u container_drive.py replay runs_u/replay_c0.5_u.json 0.5 0,...,11` (load 16.4): 0 errors, 28.0 MB, warm-up 6.5 s with container start. Its digest `2a7accaf...` differs from `ev8t`'s `0e7f3aa0...` for a known reason, shown by `replay_compare_u.py` and `replay_compare_u2.py` (logs `logs_u/replay_compare*.txt`): the container replay sends all 12 matches to one process, and `ev8t` latches the tracker on the second match (K3), `ev8u` resets on the new match. Fresh process per match: `ev8t` and `ev8u` give identical replies on all 5,630 requests (0 differ). One process for all 12: `ev8u` in-process equals `ev8u` in the container (0 differ), and 573 replies differ from `ev8t`, all after the first match.

### 3. Timing

`results/experiments/rc1/ev8u_timing.py`: the 720 specs of the two stored runs (`g2b_ev8t_g21c`, 432; `g2b_ev8t_g22`, 288) in stored order, every 30th kept (24 specs: 15 from g21c across `validate_field`, `validate_clones`, `validate_strong_partial`, 9 from g22 `forecast_val_v1`), the same bots, seeds, rotations, 400 hands, same `rcworker.py` docker-pool path; only the hero changes, from the `ev8t_debug` twin to the release `ev8u` folder. Records `results/runs/g2b_ev8u_timing_c05/` and `..._c025/`; summaries `logs_u/timing_c05_summary.txt`, `timing_c025_summary.txt` (command `python results/experiments/rc1/ev8u_timing_summary.py RUN_ID`). The field is `hero_dec_ms` (host round trip per hero decision, whole milliseconds, pipe included).

```
$ BOT_CPUS=0.5  .venv/bin/python results/experiments/rc1/ev8u_timing.py g2b_ev8u_timing_c05  24 3 0      # 553 s, load 15.5 at start, 14.2 at end
$ BOT_CPUS=0.25 .venv/bin/python results/experiments/rc1/ev8u_timing.py g2b_ev8u_timing_c025 12 3 0      # 385 s, load 16.3 at start, 17.7 at end
```

| setting | matches | decisions | p50 | p99 | p99.9 | max | >1.0 s | >1.5 s | >2.0 s | hero errors | load |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.5 CPU | 24 (all ok) | 9,691 | 2 ms | 8 | 11 | 15 | 0 | 0 | 0 | 0 | 15.5 to 14.2 |
| 0.25 CPU | 12 (all ok) | 4,887 | 2 ms | 11 | 54 | 64 | 0 | 0 | 0 | 0 | 16.3 to 17.7 |
| `ev8t` stored, for comparison | 720 | 305,888 | 1 ms | 6 | 8 | 60 | 0 | 0 | 0 | 0 | 15 to 28 |

The `ev8t` row uses the debug twin as hero; whole-millisecond rounding makes 1 and 2 ms indistinguishable here. Peak memory is not collected in these records (field 0); see section 2.

### 4. Fuzz drill

Commands (all with `PYTHONHASHSEED=0 FUZZ_BOT=$PWD/results/experiments/rc1/pkg/ev8u/bot.py FUZZ_DBG=$PWD/results/experiments/ev3/frozen/ev8u_debug/bot.py`; load 14 to 21):

```
$ fuzz/fuzz_run.py fuzz/v_run_rel.json 2 --passes 2          # logs_u/fuzz_rel.txt
requests total=11260 mutated=7345 control=3915 ; time max 0.093 s, p99 0.0142 s ; failure code totals: {}
$ fuzz/fuzz_run.py fuzz/v_run_dbg.json 2 --passes 2 --debug  # logs_u/fuzz_dbg.txt
requests total=11260 mutated=7345 control=3915 ; time max 0.093 s ; failure code totals: {}
   swallowed/guard counters, requests: guard.exception 209, live.tracker_error 238, live.tracker_degraded 53, guard.short_raise 122, guard.can_raise 57, guard.free_check 7, live.error 20   (identical to the earlier ev8u run `u_run_dbg.json`)
$ fuzz/fuzz_run.py fuzz/v_run_s1.json 1 --passes 2           # logs_u/fuzz_s1_rel.txt
requests total=11260 mutated=7408 control=3852 ; time max 1.140 s ; failure code totals: {'slow_1_to_2s': 1}
$ fuzz/u_t3.py                                               # logs_u/u_t3.txt ; output identical to the stored u_t3_repro.json
$ FUZZ_RECOVERY_OUT=fuzz/v_recovery_ev8u.json fuzz/recovery.py   # logs_u/recovery.txt ; identical to recovery_ev8u.json
$ fuzz/container_fuzz.py gen fuzz/v_container_lines.txt 5 450 ; RC_BOT=ev8u container_drive.py lines runs_u/container_fuzz_out.json 0.5 fuzz/v_container_lines.txt ; fuzz/container_fuzz.py check ... fuzz/v_container_fuzz_report.json
{"lines": 450, "requests": 434, "mismatch_vs_inprocess": 0, "tally": {"ok_total": 412, "bad_json_line_handled_by_runner": 16, "nonaction_msg:runner_reply=action": 8, "nonaction_msg:runner_reply=exception": 14}, "runner_died_at": null, "rc": 0, "mem_peak_mb": 41.5, "max_roundtrip_ms": 81.03}
```

(The 450 lines are identical to the `ev8t` run's: `cmp` of the two line files is clean.) Strict failures: `ev8t` had 111 (K1) in process and 3 in the container; `ev8u` has 0 and 0.

Failure classes that remain in `ev8u` (line numbers are bot.py lines of the frozen `ev8u` bundle; source `s9/` of commit `6ac5099`):

| class | what happens | smallest reproducing request | where | official engine can send it? |
|---|---|---|---|---|
| S1 quadratic tracker alignment (the slow case) | two requests in a row, each with a `match_action_log` of about 20,000 entries and no overlap between them: reply after 1.0 to 1.2 s in process, 2.04 s in the container at half core, which the runner turns into `{"action":"fold","error":"timeout"}` | `fuzz/v_slow_lines.txt` (217 lines; the last two have 20,000 entries; replay: `RC_BOT=ev8u container_drive.py lines ... 0.5 fuzz/v_slow_lines.txt`); the idea in two requests: any clean request, then two requests with 20,000-entry fake logs | `Tracker._align`, bot.py:3989-4010, the fallback loop at :4008 (`nk[:m] == pk[lp - m:]`, a slice copy for every m from `min(len(prev), len(new))` down); source `s9/tracker.py:479-498` | no: `sandbox/match.py:44` (`MATCH_LOG_MAX_ENTRIES = 200`) and `:221` (`match_log[-200:]`); same in `engine_2027/sandbox/match.py:64,304`. At 200 entries the same two-request pattern takes 2 ms |
| K4 swallowed exception becomes a fold | `action_log` None or with None entries, `min_raise_to` removed, `players` None, `your_cards` None: reply fold where the clean reply is `raise 201` (checked on `ev8u`: clean `raise 201`, `action_log` None gives `fold`, counter `guard.exception`). 209 of 7,345 mutated requests (debug build) | `fuzz/repro/K4_action_log_none.request.json` | bot.py:2713 (`sum(... for evt in game_state.get("action_log", []))` before the `try` at :2717), caught by the guard in `decide` (counter at bot.py:8400), `_fallback` bot.py:8191 | no: `engine/game.py:573` always sends a list of dicts with int amounts |
| K2r non-request message without request keys | `{"ok": true}` (bot.py:8372; also `ping` and a bare `hand_complete`); the official runner logs a `ValueError` and sends `{"action":"fold","error":"exception"}` (`sandbox/runner.py:108`). 14 of 450 container lines. Request-shaped messages with any `type` are now answered as requests (0 of 2,256 unanswered) | `fuzz/repro/K2_non_action_message.request.json` | bot.py:8372 | no: `sandbox/match.py:185,220,290` send only `warmup` and `action_request` |
| R1 (official runner, not the bot) | a JSON line that is not an object (`[1,2]`) kills the runner (`runner_died_at` 0, rc 1); re-run with `RC_BOT=ev8u container_drive.py lines runs_u/runner_nondict.json 0.5 fuzz/runner_nondict_lines.txt` | `fuzz/runner_nondict_lines.txt` | `sandbox/runner.py:99`, frozen | no |

Not failures, listed for completeness: the debug counters `live.tracker_error` (238 requests) and `live.tracker_degraded` (53) on mutated requests (bot_id changes 102, hand-number jumps 45, garbage players 35, missing player keys 26): every one recovers on the next clean request (recovery drill 0 of 1,341 per mutator). K1 is closed (reply `all_in`, `guard.short_raise` 122 times, all strictly legal). K3 is closed (`newmatch.reset` fires; 0 tracker errors on a second match).

The 1.4 s case, exactly. The known slow reply is the `log_huge` mutator (`fuzzlib.py:157-160`: 20,000 fake entries, `hand_num` = index // 5) landing right after another `log_huge` request. Found with a copy of `fuzz_run.py` that dumps the request stream when a call takes over 0.5 s (scratch, seed 1, pass 1, recording 8, request 216, hand `contract08_h0067`; the previous request had 20,000 entries too). Replayed in process three times: 1.04, 1.08, 1.08 s (the fuzz run itself saw 1.14 and 1.19 s; the earlier run saw 1.32 s; load 15 to 21). Profile of that request: 1.126 s in total, 1.081 s inside `Tracker._align` (bot.py:3989), of which 1.021 s is in the function's own slicing (`nk[:m] == pk[lp - m:]` at :4008 builds two lists of up to 20,000 tuples for each of up to 20,000 values of m: quadratic), and 0.049 s in `_norm` (40,000 calls). `_align` does not poll the budget manager, so the 0.75 s ceiling cannot stop it; the bot's own fallback then returns `check` (the clean reply was `raise 224`). One big log after a normal 200-entry log is cheap (0.025 to 0.077 s) because the overlap search is capped by `min(len(prev), len(new))`. Scaling, two consecutive non-overlapping requests of n entries each, second call, in process at load 15 (`logs_u/slow_scaling.txt`): n 200: 2 ms; 1,000: 4 ms; 5,000: 49 ms; 10,000: 202 ms; 15,000: 509 ms; 20,000: 1.02 s. Half core in the container (217-line replay of the same stream, twice, load 17.8 and 16.4): the request takes 2,040 ms and 2,048 ms and the runner replies `{"action": "fold", "error": "timeout"}` (the 2 s `ACTION_TIMEOUT`); the 216 earlier requests took at most 88 ms; 51 to 54 MB peak. The official engine caps the log at 200 entries, so the cost there is about 2 ms, 1,000 times under the 2 s limit. It would matter only if a 2027 kit sent a log of roughly 19,000 or more entries in two requests running (the container takes about twice the in-process time: 10,000 entries twice in a row would be about 0.4 s there, 20,000 about 2 s).

### 5. Hash and rebuild

```
$ sha256sum -c <(grep ev8u/bot.py results/experiments/ev3/frozen/frozen.sha256)
results/experiments/ev3/frozen/ev8u/bot.py: OK
$ U="ev_def3=v2,ev_hold=v2,ev_reraise=v13p,ev_rr4=min:ind:c,ev_rr4_sq=on,ev_steal=v3,ev_lvkeys=on,guard_can_raise=on,stack_from_game=on,eq_cal=veto,reanchor=on,newmatch=reset,anymsg=act"
$ git rev-parse --short HEAD ; git status --short s9 tools s9data      # 6ac5099 ; (empty: clean)
$ nice -n 19 .venv/bin/python tools/bundle.py --live-model --out $SCRATCH/rebuild/ev8u --flags "$U,shortraise=allin"
$SCRATCH/rebuild/ev8u/bot.py  522892 bytes  sha256 b5d7afb2be6f3017
$ sha256sum $SCRATCH/rebuild/ev8u/bot.py results/experiments/ev3/frozen/ev8u/bot.py ; cmp $SCRATCH/rebuild/ev8u/bot.py results/experiments/ev3/frozen/ev8u/bot.py
764f5d9c5ae47b4ef4c8c3410fd95c78529c0ff546d154717dc3e066b4049bbd  (both)       # cmp: no output, identical
```

(a) The bytes match: a rebuild from the current working tree (HEAD `6ac5099`, `s9/`, `s9data/`, `tools/` unchanged from HEAD) is byte-identical to the frozen file, so (b) is not needed: 0 differing decisions and 0 differing bytes. The `b5d7afb2...` that the bundler prints (and that the run-book quoted as "a different hash") is the 16-character prefix of the `content-sha256` line in the file header (line 2 of both files), not the sha256 of the file. The run-book's claim that a rebuild gives a different hash was a misreading of that line; it is corrected there.

### 6. Not repeated, and why

`pytest tests` (about 20 min, three failures were open at the last run; not part of the list for this job). Replays at 0.125 to 0.01 CPU, the 0.015 CPU warm-up, and the same-seed check at lower CPU quotas (rows 9, 11 and 14 of the `ev8t` table); not in the list for this job.

### 7. Cold start: the bot's part against the container runtime (follow-up)

`coldprobe2.py` runs inside the container (official flags) and measures from the Python process's own start (`/proc/self/stat`) to the warm-up reply ready; `coldprobe2_drive.py CPUS 10` drives it (`logs_u/coldprobe2.txt`, `runs_u/coldprobe2_c*.json`). 10 runs each.

| CPU | load | interpreter start to first line, median / max | bot import, median / max | warm-up call, max | in-process total, median / max | host wall of the whole `docker run`, median / max |
|---|---|---|---|---|---|---|
| 0.5 | 7 to 10 | 0.62 / 2.38 s | 0.33 / 0.47 s | 0.028 s | 0.94 / 2.69 s | 8.9 / 20.5 s |
| 0.25 | 7 to 9 | 0.18 / 2.50 s | 0.55 / 0.71 s | 0.003 s | 0.75 / 3.05 s | 6.6 / 17.1 s |

The bot's own part (import plus warm-up call) is 0.3 to 0.7 s; the occasional 2.4 to 2.5 s before the first line is interpreter start inside a throttled container, also not the bot; everything else in the 1.5 to 17.5 s is the container runtime starting under load. Import breakdown at half core (`python -X importtime`, `coldprobe3.py` cProfile): numpy 0.20 s, eval7 0.07 s, the bot's own module-level code about 0.06 s (all others, json, statistics, dataclasses, under 0.01 s each).
