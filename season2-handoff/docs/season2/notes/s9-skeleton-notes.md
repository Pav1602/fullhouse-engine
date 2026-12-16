# s9 skeleton notes

## Layout
`s9/` is the package; `tools/bundle.py` builds it into one `bots/skantbot9/bot.py`.
- `budget.py` wall-clock budget (`remaining()`, `expired()`; ceiling 0.75 s). Monte Carlo loops in the base poll it; Python cannot preempt a thread, so slow code must poll.
- `rng.py` private stream: seed = splitmix64 mix of our hole cards from every hand seen, hand id (FNV-1a), decision counter. No `hash()`.
- `counters.py` `fired(name)`; debug build returns counts of one decision in a `_dbg` reply key. Release drops that code (`_dbg` absent from the file).
- `legacy_base.py` skantbot8 logic. Differences: `_log_decision` no-op (no file write, no stderr); `OPPONENTS`/`update_opponents_from_log` replaced by `opp_profile_for()` (None), `is_maniac()`/`is_calling_station()` (False), `is_unknown()` (True); `OLD_SEEDING` switch in `get_hand_rng`; `decide` renamed `legacy_decide`; MC loops poll the budget (identical unless it is spent).
- `main.py` `decide()`: warmup, guard, rng advance, tracker (guarded, only with `--with-tracker`), base, legality and budget check, fallback (check if free, else base, else fold).
- `tracker.py` belongs to another worker. Default builds leave it out: its bundle fails the contract check (reads `big_blind`, `small_blind`, line ~2802).

## Build and test
```
.venv/bin/python tools/bundle.py [--debug] [--old-seeding] [--with-tracker] [--out PATH]
.venv/bin/python -m pytest tests/test_s9_base.py -q          # ~35 s
.venv/bin/python tools/record_s8.py                           # 72 matches -> results/s9_equiv/records.jsonl.gz
.venv/bin/python tools/make_s8_debug.py; .venv/bin/python tools/run_s8_debug.py
```
Counters out of the sandbox: `bench/dbgcollect.py` wraps `sandbox.match.BotProcess.act`, pops `_dbg`, sums per bot; `bench/runner.py` enables it with `BENCH_COLLECT_DBG=1` (`dbg` in `matches.jsonl`). The engine ignores extra reply keys (`game.py:_validate` reads `action`, `amount`; match.py only looks for `error`).

## Opponent-dependent branches (skantbot8 line numbers)
Default = what runs when no statistics ever arrive. All defaults hold in 12 x 400 hands: 8,272 evaluations, 0 non-default.

| Line | Statistic | Default | Would change |
|---|---|---|---|
| 826, 1503, 2054 | maniac: raw VPIP>.439, PFR>.476, 6+ hands | False | open range cut to 66+,AJs+,KQs,AQo+ (1515); no 4-bet bluff (1653); no value raise (2192) |
| 838, 2064 | station: VPIP>.384, PFR<.197, 8+ hands | False | no c-bet bluff (2104), no barrel (2114), no bluff (2152) |
| 850, 2073 | hands seen < 6 | unknown, always | +0.0134 equity needed to call (2190) |
| 1367-1383 | bet/pot vs own mean bet size, 30+ hands, 5+ bets | skipped | narrow aggressor range to "strong" at 1.5x |
| 1405-1413 | re-raise rate when facing a bet | 0/0 gives w=1 | widens narrowed range toward base |
| 1509, 1581, 1663, 1693 | 3-bet rate (prior .10) | none | call threshold x(1-.081 max(0,tb-.10)) |
| 1643 | 3-bet rate | none | 4-bet frequency x(1+.066 max(0,tb-.10)) |
| 2059, 2080, 2194 | VPIP (prior .30) | none | value size x(1+k max(0,vpip-.35)) |
| 2098 | fold to c-bet, dry/wet | none | c-bet frequency x(1+k(fold-.5)) |
| 2116-2125, 2158 | fold to 2nd/3rd barrel; showdown strength | none | bluff and barrel frequency |
| 2144 | postflop aggression factor < .267 | none | thin value raise out of position |
| 2220 | aggression factor | none | call threshold x(1+.378(af-1)) |

## Other findings
- Postflop profile (2056-2059) is the first live non-folded opponent in seat order, not the aggressor, so multiway stats attach to the wrong player.
- `our_match_delta` (2256) sums raise-to totals as if they were increments; wrong in 201 of 22,452 recorded decisions (median 50, max 763 chips). It feeds only the standing tweaks (tanh of delta/10,000).
- Cold-start caution is always on, so it is a constant, not a feature.
- Four-bet sites (1643, 1663) and 1653 were never reached in 12 matches.
