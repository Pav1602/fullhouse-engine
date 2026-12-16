# Pool qualification (15 Dec 2026)

Data: `pool/qualification.json`; raw matches `pool/qual/raw/`; scripts `pool/qual/`.

## Method
- Static screen: `ast` only, `python3 -I`, never imports pool code.
- Staging: `pool/staged/<id>/` holds byte-identical copies (entry file as `bot.py`, sibling modules or packages flat beside it, nearest `data/` dir). The sha256 of every original is in `pool/qual/staging.json` and `qualification.json`.
- Matches: 2 per bot, 200 hands, seeds 1 (bot in seat 0) and 2 (bot in seat 5), against the five organiser bots (aggressor, mathematician, ref_bot_2, shark, template). Run through the unmodified `sandbox/match.py` in Docker mode on podman (768 MB, 0.5 CPU, no network, read-only).
- `pool/qual/driver.py` monkeypatches `BotProcess.act` (latency), `PokerEngine._validate` (applied action), `BotProcess.warmup` and `BotProcess.stop` (reads the stderr pipe after exit). No vendored file is edited.
- Latency is wall-clock from stdin write to stdout read, so it includes podman I/O (reference-bot floor: 1.6 ms median). In-container compute time is not exposed.
- 12 matches at once. Another job loaded the host (load average about 57), so latencies are upper bounds.
- Incident: my first cleanup label was truncated to 50 characters, so matches of similarly named bots killed each other's containers. 31 matches were discarded (`pool/qual/raw_infra_discarded/`) and rerun with hashed labels.

## Counts (298 registry entries)
| Result | Bots |
|---|---|
| Ran clean (loaded, no errors, 200 hands both matches) | 213 |
| Ran with errors | 3 (tumbleweed `field/broken/*`: deliberate crasher, illegal-action and slow bots) |
| Failed to load | 9 |
| Skipped | 73: 62 Husky Hold'em (`get_action` interface), 11 tools or tests |
| Hung (25 min watchdog) | 0 |

Failed to load, by reason:
- 6: linxkon `bot_sohu_*` load siblings with `importlib` (banned; 5 need `/bot/semantics.py`, 1 a path outside `/bot`).
- 2: advitrocks9 `bot/bot.py` and its copy import their own `bot.features` package.
- 1: tumbleweed `field/templates` defines no `decide()` at module level.

26 bots raise on the warmup message; unpenalised, they then play normally.

## Timeouts at half a core
One bot: `broken_slow` (10 timeouts, a deliberate 2 s sleep). No other bot has a decision above 190 ms. The largest apart from `broken_slow` is 186 ms. Bots with a p99 over 50 ms: 26 of 225.

## 15 slowest (wall-clock ms, pooled; mean / p99 / max)
`broken_slow` 59/2001/2001 (deliberate). Then, all under 190 ms max: goku `generated-pool` gen_upper_04 15/163/171, gen_median_03 29/158/186, gen_upper_07 27/157/174, gen_upper_08 23/154/160, gen_median_02 25/150/162, gen_median_01 15/138/164, gen_median_04 20/127/169, gen_median_06 20/112/132, gen_upper_06 28/104/111, gen_upper_01 26/103/110, gen_upper_02 9/93/96, gen_median_08 22/90/94, gen_upper_03 13/80/83; rdimitrescu `harvey-bot` 9/111/160.

## Free-check folds, raw vs applied, VPIP
- 10 bots fold at least once when checking is free. In 9 the fold is the runner's error fold (load failure or exception): the 6 sohu bots, advitrocks9 `bot/bot`, tumbleweed `templates` and `broken_illegal`. Only `weak/random_action` folds voluntarily (6 of 16 free checks).
- Raw reply differs from the applied action in 33 bots, mostly raises clamped to the minimum or turned all-in. Highest: `broken_illegal` 9.7%, vendored aggressor 6.3%. Only `broken_illegal` sends invalid action names.
- Voluntary preflop share runs 0 (load failures) to 86%. 18 bots made under 100 decisions in total (busted early); their latency is thin.

## Data files
15 staged bots have a `data/` dir (all well under 200 MB): ZealousEar x2, advitrocks9 x9, crimsonbot, 3 rdimitrescu copies. 14 loaded and ran; the 15th failed on `bot.features`, not data. "Found" means the load succeeded; silent fallbacks (`if os.path.exists`) are not detected. For ZealousEar and the vendored template, `data/` came from the repo root.

## Static screen
- No network imports, no `eval`/`exec`/`compile`, no `os.system`, no write-mode `open`, no `ctypes`, no base64 or compressed blobs in any bot that ran. Nothing looks deliberately hostile.
- Notes: sohu bots use `importlib`/`sys.modules` (banned, not hostile). `cfr_kmeans_router` sets data tables via `globals()[name]`. 87 bots import `zlib` only for `crc32` seeding. Two Husky files call `__import__`; three do not parse (skipped).

## Cleanup
Containers labelled `fhqual=*`: none left. `docker ps -a` still shows 19 containers labelled `bench.pool=*`; another job's, not touched.

## Commands (from `season2-handoff/`)
```
python3 -I pool/qual/static_screen.py && python3 -I pool/qual/stage.py
python3 -I pool/qual/run_all.py 12     # resumable; PATH = pool/qual/bin:sandbox_local; runs driver.py per match
python3 -I pool/qual/aggregate.py      # writes pool/qualification.json
```
