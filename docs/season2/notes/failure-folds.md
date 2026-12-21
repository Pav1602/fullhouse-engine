# Failure folds: what states make bots fail, and is ours safe

Paths relative to `S2`. E26 = `engine/game.py` (a80b269), E27 = `engine_2027/engine/game.py`. Raw outputs: `results/real_analysis/fail_*_out.txt`, `fail_*.csv`, `fail_*.json`.

Commands (cache dir is scratch):
```
export FAIL_CACHE=<scratch dir>
.venv/bin/python -I tools/real_analysis/fail_signatures.py   # task 1 (writes fail_bots.csv, fail_events.csv, fail_rows.pkl)
.venv/bin/python -I tools/real_analysis/fail_features.py     # tasks 2, 5 (fail_lifts.csv)
.venv/bin/python -I tools/real_analysis/fail_engine.py       # task 3 (fail_engine.json)
.venv/bin/python -I tools/real_analysis/fail_own.py 4000     # task 4 (fail_own.json)
.venv/bin/python -m pytest tests/test_failure_states.py -q   # 11 passed, 3 xfailed
```

## 1. Signatures in the real logs
Data: 106 complete 6-seat matches, 52,383 clean hands, 248,963 decisions, 282 bots (`tools/real_analysis/eg_build.py` filter). A failure-fold is a fold with nothing owed (the only failure visible: a crash or timeout facing a bet looks like an ordinary fold, so every count is a lower bound). Only 107 bot entries carry `bot_errors`: 6 timeouts, 0 exceptions (scan of all match files; 3 fall in the clean set, 1 of them is a free fold).

| bots | ever fold a free check | rate above 1 per 1,000 decisions |
|---|---|---|
| all 282 | 60 (21.3%) | 54 (19.1%) |
| 178 with 300+ decisions | 53 (29.8%) | 47 (26.4%) |
| 74 with 1,000+ decisions | 30 (40.5%) | 24 (32.4%) |

Pooled: 1,333 folds, 5.35 per 1,000 decisions (20.2 per 1,000 free-check spots). Among bots that do it: median 6.4 per 1,000, quartiles 2.6 to 43.9, max 155. 18 entries (15 bots) are dead seats (all folds from some point on); 299 folds sit inside those spans, 1,034 by 48 bots outside. Other logged signatures (6-seat, all hands): 8 actions by a player with 0 chips (6 are heads-up with a stack under 50 posting a blind all-in, see task 3), 19 checks facing a bet, 44 calls with nothing owed, 34 raises when not reopened; the engine converts these, they are not folds.

Ours: IveyBot 4 in 3,478 free spots (0.39 per 1,000 decisions); skantbot8 0 in 3,066.

| match | hand | street | state |
|---|---|---|---|
| 6aebe735 | 73 | flop | BB, 5 seated, 2 live, pot 250, stack 20,437, no all-in, limped pot |
| 6aebe735 | 78 | flop | BB, 3 live, pot 350, stack 19,632 |
| 6aebe735 | 83 | flop | BB, 2 live, pot 550, stack 19,332 |
| 6aebe735 | 88 | flop | BB, 2 live, pot 250, stack 19,182 |

## 2. What they were facing
Lift = share among failure-folds / share among all decisions of the same bots; 95% interval from 2,000 bootstrap resamples of bots. Table B = the 1,034 folds outside dead spans (48 bots); full table incl. A (all) and C (base = free spots only) in `fail_lifts.csv`.

| feature | share of folds | share of base | lift B [95%] | lift C (free-spot base) |
|---|---|---|---|---|
| street = flop | 83.3% | 16.7% | 4.97 [4.02, 6.05] | 1.83 [1.53, 2.00] |
| 2 live players | 87.7% | 54.6% | 1.61 [1.43, 1.87] | 1.01 |
| position BB | 45.9% | 27.9% | 1.65 [1.26, 2.23] | 0.86 |
| any other player all-in | 0.5% | 1.1% | 0.43 [0.08, 1.06] | 0.29 |
| acting player the only one with chips | 0.3% | 0.8% | 0.37 [0.00, 0.92] | 0.20 |
| last bet a short all-in / any bet | 0% | 0% / 22% | 0 | (none possible) |
| hand number 200+ | 49.2% | 56.2% | 0.88 [0.54, 1.10] | 0.79 |
| SPR under 2 | 3.2% | 1.8% | 1.80 [0.94, 2.57] | 1.38 |

**Fixed question: no.** Flop is the only feature near the bar (4.97, interval spans 5; pooled with dead seats 4.22 [2.76, 5.43]), and it only reflects where free checks happen: given a free-check spot, flop lift is 1.83. Nothing all-in related carries more than 0.5% of the folds. The mass sits on a few bots (top three account for 497 of 861 flop folds).

## 3. Engine check (scripted, `tools/real_analysis/fail_engine.py`, probes L1 to L9)
Q: all other live players all-in, does a player with chips get a request on later streets?

| | E26 | E27 |
|---|---|---|
| lone player with chips, later streets | **Yes.** `_advance_street` game.py:297-302 asks `_first_postflop_actor` (any `is_active`, game.py:49) and sets `_needs_to_act`; probes L1, L2: requests on turn and river | **No.** game.py:344-346 `sum(p.is_active) < 2` runs the board out; L1, L2: no request after the call |
| what the request lists | `can_check` true, `amount_owed` 0, `min_raise_to`, own stack. No action list; accepted: check, raise (to `min_raise_to` or more), all_in, fold. A bet cannot be called. No `can_raise` field | not sent |
| all-in player asked to act | Yes, heads-up only: `_utg_seat` game.py:216 returns the SB without `is_active`. L3: dealer with 30 chips gets `your_stack` 0, owed 70, can_check false (6 real cases) | No: game.py:161-163 runs it out |
| facing a shove, nobody else can act | asked, no `can_raise` | asked, `can_raise` false (game.py:298), L7 |
| short all-in (L6) | earlier actors not re-asked | re-asked, may only call or fold, `can_raise` false |

Same answer on the two engines: no. The lone-player request is 2026 only.

## 4. Our own safety
Driver `tools/real_analysis/fail_drive.py` plays hands through each engine's own match loop and `match_action_log` convention (raw reply in 2026, applied action in 2027), JSON round trip, in-process bots, eight scenario families (heads-up short blinds, partial big blinds, lone player, short all-in, side pots, random). A reply is illegal if the action is unknown, the reply is not JSON, a raise amount is not a number, or it folds with a free check. 0.5 s is the timing bar.

| bot/engine | requests | in special states | illegal | exceptions | over 0.5 s | max |
|---|---|---|---|---|---|---|
| ev2 / 2026 | 4,011 | 3,008 | 0 | 0 | 0 | 11 ms |
| ev2 / 2027 | 4,010 | 3,027 | 0 | 0 | 0 | 8 ms |
| base_flags_off / 2026 | 4,006 | 2,648 | 0 | 0 | 0 | 8 ms |
| base_flags_off / 2027 | 4,034 | 2,259 | 0 | 0 | 0 | 6 ms |

Total 16,061 engine requests (10,942 in special states: lone player, other all-in, all-in actor, short all-in, can_raise false, call only, under 1 BB) plus 6,545 mutated requests (no 2027 keys, all-in actor, call-only, lone player with nothing owed, empty log): zero failures. skantbot8 (control): 8,008 plus 3,259, zero. Converted but harmless: raises when `can_raise` is false (62 for ev2 on 2027) and raises that cannot cover the call (65 on 2026).

**Cause of IveyBot's four folds: not found in the code.** The postflop free-check block returns only check or raise (skantbot8 `bot.py:2075-2171`; `s9/legacy_base.py:1892-1988`; ev2 `bots/variants/ev2/bot.py:5184-5280`); the outer fallbacks return check when `can_check` (bot.py:2275-2284, legacy_base.py:2087-2096). 40,005 requests on E26, and the four real states rebuilt with 150 random hole-card pairs each, never fold (skantbot8, ev2, base_flags_off). What is left is a runner-side fold (timeout or exception, runner.py:116,123) or a different IveyBot build; the code of IveyBot is not in the repo (assumed equal to skantbot8). The logs cannot settle it.

**Latent bug found, still present in ev2:** the preflop heads-up branches fold without testing `can_check` (bot.py:1857, 1868, 1888, 1904, 1916, 1926; legacy_base.py:1674-1743; ev2 bundle 4966-5035; also the 6-max branches at bot.py:1623, 1636, ev2 4732, 4745). It needs a log that shows a raise while nothing is owed, which no engine-produced request did in 40,000 requests, so it is dormant. Test `test_never_fold_when_check_is_free_preflop_hu` is `xfail(strict)` for all three bots. Fix (not applied): at the head of `decide_preflop_hu`/`decide_preflop_6max`, wrap the return: if `can_check` and the action is fold, return check.

## 5. Value
No common trigger. Failure-folds happen 1.97 per 100 hands in this field, 226 chips already invested forfeited on average (mean pot 520, median 300), about 4.5 chips per hand across the table, concentrated in few bots. The lone-player state (2026 only) occurs in 0.86 of 100 hands, with a fold rate of 1.1% (3 of 275 spots) against 5.6% in other free spots: it is not a trigger. Existing key `crash|` (`s9/obs.py:159-161`, merged without flags at obs.py:84) is emitted for every nothing-owed decision and drives the dead-seat rule (`s9/oppmodel.py:299`); it already counts these folds. No new key needed.

## Free-check guard
`s9/features.py:58` `free_check_guard`, called last in `decide` at `s9/main.py:98`; flag `guard_free_check` (default on, `=off` restores the old reply); counter `guard.free_check`. Reads `can_check` (both formats; falls back to `amount_owed == 0`). `legacy_base.py`, `ev_engine.py` untouched. Tests: `tests/test_free_check_guard.py` 10 passed; `test_failure_states.py` 13 passed, 2 xfailed (skantbot8, base_flags_off: old builds); `test_s9_base` 15 passed; `test_contract` 17 passed; `test_live_model` 21 passed; `test_ev_engine` 27 passed, 1 failed (`test_defenders_behave`, order-dependent, no s9). Bundle `ev2g`: 0 of 10,405 replies differ from the same build with the guard off (original ev2 was rebuilt by test_ev_engine's fixture).
