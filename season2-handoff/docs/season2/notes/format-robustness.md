# Format robustness of `ev2g` (candidate) against `base_flags_off` (control)

Question: does the edge, and the bot's correctness, survive a changed format? Everything below was measured; nothing tuned. Unit BB/100 = chips per nominal hand / 100 (a bust ends a match and the unplayed hands count 0, as in `bench/compare.py`). Hero arms are frozen copies in `results/experiments/format/frozen/` (`ev2g_debug`, sha256 equal to `results/gate1/frozen/SHA256`; `base_flags_off`, equal to `bots/variants/MANIFEST.sha256`). Nothing under `bots/`, `s9/`, `bench/`, `engine*` was edited.

## Setup
- Tables (seeds 61-70, all rotations, subprocess mode, hero id `hero`): `develop_ghost_field/_loose/_tight/_aggressive` (ghost family) and `reference_bots`, `develop_mixed` (house family; the mixed table is the develop one). No `validate_*` or `sealed_*` scenario. 720 matches per variant (480 in V6), both arms paired on match id and seed.
- Wrapper (no `bench/` edit): `results/experiments/format/fmt_worker.py` is a copy of the flow of `bench/runner.py:_worker` and installs, from outside, (a) a wrapper on `PokerEngine._validate` that logs every hero reply the engine changed, (b) a wrapper on `BotProcess.act` (first-request evidence). Stacks use `bench/short_start.py` (equal stacks at hand 0 only). `results/experiments/format/belief/ev2g_debug/bot.py` loads the frozen debug bot unchanged and appends the bot's tracker belief (`LIVE.tr` sim of the current hand: pot, own stack, current bet, owed, min raise, seat count, all stacks) to the reply; the worker removes it before the engine sees it.
- Variant V6: four seats = the five-opponent lineup of each (table, seed) cut to three opponents by a seeded draw on (table, seed) only; hero rotates over 4 seats (not six); no empty-stack seats were needed. All other variants as specified; V1 = `engine_2027/`.
- Commands (from S2): `fmt_run.py V<n> confirm|check|main` (run ids `fmt_V<n>_confirm|check|main`), then `analyze.py` (writes `summary.json`). Load gate: 1-minute load under 24 before every batch of 36 matches (12 for V0 and part of V1), at most 6 parallel. A first driver was killed by PID after V0 and 132 V1 matches and restarted with larger batches; the run is resumable and keyed, so nothing is duplicated.

## Evidence each variant was applied (one 50-hand match each, hero arm A, ghost_field seed 61)
| var | engine file loaded | seats | stack of every seat at hand 1 | hands played | chips conserved |
|---|---|---|---|---|---|
| V0 | `sandbox/match.py` (2026), no `can_raise`/`small_blind` key in request | 6 | 10,000 | 50 | 60,000 |
| V1 | `engine_2027/sandbox/match.py`, `can_raise` and `small_blind` keys present | 6 | 10,000 | 50 | 60,000 |
| V2 | 2026 (hands = 800 in `spec`; confirm uses 50) | 6 | 10,000 | 50 | 60,000 |
| V3 | 2026 | 6 | 5,000 | 50 | 30,000 |
| V4 | 2026 | 6 | 20,000 | 50 | 120,000 |
| V5 | 2026 | 6 | 2,000 | 50 | 12,000 |
| V6 | 2026 | 4 | 10,000 | 50 | 40,000 |
V2's 800 hands: in the main runs, matches ran to 800 hands unless a bust ended them (hero hands played 182k over 360 A matches). Raw: `runs/fmt_V*_confirm/`.

## Results (pooled over 6 tables x 10 seeds = 60 clusters; 95% bootstrap over the 10 seeds)
| var | hero errors / timeouts / engine-corrected replies (A; B) | tracker belief mismatches / compared | A - B pooled | ghost | house | A level; B level | bust A; B | worst table diff | re-raise /100 (opener folds) | steal /100 (all-fold; responder fold) | max hero decision s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| V0 | 0/0/0; 0 | 0 / 13,070 | +41.3 [+36.5, +45.4] | +34.7 [+31.0, +38.8] | +54.5 [+44.3, +64.6] | 58.6; 17.3 | .20; .33 | +23.6 (loose) | 11.8 (.78) | 23.5 (.73; .85) | 0.10 |
| V1 | 0/0/**112**; 54 | 0 / 11,766 | +41.7 [+35.0, +48.1] | +37.8 [+31.1, +44.1] | +49.6 [+36.8, +61.7] | 57.1; 15.4 | .21; .33 | +31.8 (loose) | 12.3 (.78) | 23.8 (.72; .85) | 0.11 |
| V2 | 0/0/0; 0 | 0 / 15,855 | +23.8 [+20.9, +27.0] | +20.9 [+16.9, +25.0] | +29.6 [+23.0, +36.1] | 39.9; 16.1 | .23; .41 | +16.6 (field) | 10.6 (.77) | 20.4 (.72; .83) | 0.13 |
| V3 | 0/0/0; 0 | 0 / 10,897 | +24.3 [+19.9, +28.5] | +22.3 [+17.8, +27.2] | +28.4 [+19.9, +36.9] | 34.4; 10.1 | .29; .49 | +11.2 (reference_bots) | 10.4 (.77) | 19.7 (.69; .81) | 0.09 |
| V4 | 0/0/0; 0 | 0 / 13,353 | +49.2 [+42.2, +56.8] | +41.4 [+31.3, +51.6] | +64.9 [+52.8, +76.6] | 78.4; 29.1 | .14; .19 | +33.7 (tight) | 12.9 (.78) | 24.2 (.73; .86) | 0.07 |
| V5 | 0/0/0; 0 | 0 / 5,067 | **+9.2 [+7.9, +10.4]** | +10.5 [+8.0, +12.9] | +6.5 [+3.8, +9.4] | 13.2; 4.0 | .39; .67 | -3.1 (reference_bots) | 9.2 (.76) | 16.0 (.65; .77) | 0.09 |
| V6 | 0/0/0; 0 | 0 / 6,384 | +33.9 [+28.4, +39.6] | +32.4 [+26.5, +39.5] | +37.1 [+24.9, +47.5] | 44.5; 10.5 | .17; .33 | +21.1 (reference_bots) | 10.9 (.81) | 20.3 (.72; .79) | 0.09 |
Engine-corrected replies exclude benign conversions (a raise of at least the stack turned into all-in: 153-776 per variant in both arms; call when free turned into check: at most 2). Opponent errors: 0 in all runs; seats sum to zero and chips are conserved in every match; no failed or timed-out match. The tracker check is a separate 24-match (16 in V6) run with the belief wrapper, 5,067-15,855 hero decisions per variant (at least 2,000 each): zero mismatches on pot, own stack, current bet, owed, min-raise-to, seat count, all stacks, hand id; zero degraded flags; zero tracker self-check failures. The check covers `develop_ghost_field` only.

## Reading (rule fixed beforehand: difference at least +10 with interval above zero, and no error, timeout, illegal action or mismatch)
- V0 control: carries over (+41.3, matches the earlier ~40).
- V1 (2027 engine): **brittle by the rule**, on one count only: 112 hero replies (control: 54) were raise or all-in sent while `can_raise` was false; the 2027 engine turned each into a call (no chip effect seen: the logged examples are calls of 50-104 chips, or all-in replies to larger bets, late in matches when the hero held most of the chips). Edge is intact (+41.7 [+35.0, +48.1]).
- V2 (800 hands): carries over (+23.8 [+20.9, +27.0]). The number is lower per nominal hand than at 400 hands (not tested why; busted hero hands count 0, A bust .23, B .41).
- V3 (50 BB): carries over (+24.3 [+19.9, +28.5]). V4 (200 BB): carries over (+49.2). V6 (four players): carries over (+33.9; hero rotated over 4 seats).
- V5 (20 BB): **brittle**: +9.2 [+7.9, +10.4] is below +10, house family +6.5, and the reference-bot table is -3.1. No error or mismatch. The edge shrinks as depth falls (V4 +49, V0 +41, V3 +24, V5 +9), and the bust rate of both arms is large at 20 BB (.39; .67); the upper bound of any score is 10,000 chips over 400 hands = 25 BB/100.

## Causes (not fixed)
1. V1 illegal raise: the bot never reads the request key `can_raise`. `grep can_raise s9/` finds only the tracker (`s9/tracker.py`) and a comment (`s9/features.py:60`); the legal check `s9/features.py:83-103` (`legal_guard`) and `s9/main.py:29` (`_is_legal_reply`) test owed, stack and min-raise only. The engine rule is `engine_2027/engine/game.py:294-302` (no raise when no opponent is active, or the raise is not reopened). Both arms do it, so it comes from the shared base.
2. Hard-coded 10,000-chip assumptions, a candidate (not isolated) reason for the V3/V5 shrink and not a decision-level proof: `s9/legacy_base.py:35` `INITIAL_STACK = 10000`; `:1253` and `:2042` `tanh(k_standing * our_match_delta / INITIAL_STACK)` and `:2073` `our_match_delta = your_stack + invested - INITIAL_STACK`. At hand 1 the bot believes its standing is -8,000 (V5), -5,000 (V3) or +10,000 (V4) chips, so the modifier starts at -0.169, -0.107, +0.211 instead of 0 (k_standing 0.2139, `:147`) and shifts 3-bet, 4-bet and call thresholds (`standing_alpha`, `standing_beta`, `:148-149`). `:1214` `pot >= committed_pot_ratio * INITIAL_STACK` (the commitment override) is also in chips of a 10,000 start. The ev rungs use bb-based guards (`s9/ev_engine.py:47` GUARD_BB = 6) and fired in every variant, 9-13 re-raises and 16-24 steals per 100 hands, with similar opponent fold rates (re-raise opener fold .76-.81; steal all-fold .65-.73). A causal test would need a build with `INITIAL_STACK` read from the first request, not done here.

## Did not go as specified
Six rotations is four in V6. V0 and part of V1 ran with batches of 12, the rest with 36 (load gate waited each batch). The mismatch check ran on 2-4 seeds of one table family, not on all tables.

## Fixes
**Part A, disallowed raises.** 2027 (`engine_2027/engine/game.py:449-454`): a raise or all-in reply while `_can_raise` is false (`:294-302`: the seat can only call, nobody else is active, or a seat that already acted faces a short all-in without a full raise since) becomes a check if nothing is owed, an all-in call if the stack is at most the amount owed, else a call; the request carries `can_raise` (`:627`). 2026 (`engine/game.py:402-411`): no `can_raise` key and no such rule; a raise is clamped to the minimum or becomes all-in, an all-in is always applied; it never folds such a reply. Short all-ins do not reopen action there (`:244-252`), so only the first two conditions can occur. Shadow count of the 2027 rule under the 2026 engine, `fmt_V0_shadow` (720 matches, per-hand results identical to the earlier V0 runs): ev2g 901 replies in 120,970 hero hands (53 stack at most owed, 867 nobody active), control 447 in 117,798; the engine folded 0 of them and applied them as raise (A 750) or all-in. Cost 0 chips: the excess forms a side pot in which only the bettor is eligible and is returned (`engine/game.py:480-512`); this is by reading, not a separate chip computation. Under 2027: 166 per 360 ev2g matches.
Guard `guard_can_raise` (`s9/features.py` `can_raise_guard`, hook `s9/main.py:98`, counter `guard.can_raise`, default off): `tests/test_can_raise_guard.py`. Flag absent or off: 0 of 10,405 replies differ from `results/gate1/frozen/ev2g/bot.py` on the 2026 corpus (30 matches); on a 2027 corpus recorded for this (`results/experiments/format/corpus_2027.jsonl.gz`, 25,701 requests, 48 matches, 329 with `can_raise` false): flag off 0 differ; flag on 20 differ, all on `can_raise` false requests where ev2g replied raise or all-in (20 of 20), each replaced by call or check.

**Part B, starting stack.** `INITIAL_STACK = 10000` (`s9/legacy_base.py:35`) is read at `:1240` (commitment override: a pot of at least 1.0 x 10,000 stops the narrowing of the raiser's range), `:1279` and `:2068` (`tanh(k_standing * our_match_delta / INITIAL_STACK)`: preflop range multipliers for 3-bet and 4-bet, and the call threshold, scaled by the standing) and `:2101` (`our_match_delta = your_stack + invested - INITIAL_STACK`). A wrong value makes the bot believe it is ahead or behind from hand 1 (V5 -0.169, V3 -0.107, V4 +0.211 in the modifier) and moves the commitment test (a 2,000-chip stack can never reach a 10,000 pot). Flag `stack_from_game` (default off): `_latch_match_start` (`s9/legacy_base.py:49`) takes your_stack plus chips already posted at the hero's first request of hand 0 (the quantity `s9/tracker.py` `_solve_v` computes); the tracker was not used because `legacy_base` is bundled without it. A first request in a later hand keeps 10,000. Flag on at 10,000: 0 of 10,405 corpus replies differ; `fmt_V0_sfg`: 24 matches, per-hand results identical (24 of 24).
Other format constants (listed, not changed): `legacy_base.py:88-89` BIG_BLIND 100 / SMALL_BLIND 50 (decide: stack in blinds `:1326,:1601`, open sizes `:1367,:1608`, open ratios `:1392,:1638`; the 2027 `big_blind` key is unused there); `:90` STARTING_STACK (unused); `:550-552` `field_widening` fixed at 6 seats and `:732,:759` position names for n >= 6 (decide; seven or more seats mislabelled); `ev_engine.py:215`, `ev_steal.py:157`, `ev_rr4.py:151`, `probes_atlas.py:38` default blind 100 only when the key is absent (2026; no change); `ev_engine.py:47` GUARD_BB 6 and the ev tables (built from 100 BB six-seat play: decide); `ev_engine.py:49`, `ev_steal.py:40` hand-number buckets 50/300/400 (counter labels only); `obs.py:112,:235-267` blind 100 when none posted (decide, only without blinds); `tracker.py:27` window 200 (sanity bound); `features.py:42` sh_gate 2..6.

**Part C, re-run** (`ev2g_fmt_debug` = ev2g flags + both fixes, bundles `bots/variants/ev2g_fmt*`; same specs and seeds, arm N paired with the old A and B records, `fmt_V*_new`; 0 errors and timeouts in every run). N - B in BB/100 [95% interval]:
| var | N - B pooled | old A - B | reference_bots N - B | old | N - A | hero replies sent disallowed | guard firings | matches differing from A |
|---|---|---|---|---|---|---|---|---|
| V0 | +41.3 [+36.5, +45.4] | +41.3 | +38.4 [+22.1, +53.1] | +38.4 | 0.0 | n/a (2026) | 0 | 0 of 360 |
| V1 | +41.7 [+35.0, +48.1] | +41.7 | +34.1 [+18.7, +47.5] | +34.1 | 0.0 | **0** (A: 112 corrected + 54 all-in conversions) | 166 in 126 matches | 0 of 360 (replies equal the engine's own conversion) |
| V3 | +24.5 [+20.0, +28.8] | +24.3 | +11.2 [+1.4, +20.3] | +11.2 | +0.2 [-0.2, +0.7] | 0 | 0 | 10 of 360 |
| V5 | +9.2 [+8.1, +10.4] | +9.2 | -3.1 [-5.4, -1.0] | -3.1 | 0.0 [-0.1, +0.2] | 0 | 0 | 17 of 360 |
Readings: V0 per-hand results identical in 360 of 360 matches, as required. V1 fix works (count 0, +41.7 with the interval above zero). V5 stays under +10 (+9.2 [+8.1, +10.4]); the constant was not the cause: the decisions changed in 17 matches and the pooled difference moved by 0.0. V5 stands as measured, no further change; its bust rates (.39 / .67) and the 25 BB/100 ceiling are unchanged. The remaining candidates (100 BB tables for the ev rungs, chart ranges at 20 BB) were not tested. Tests: `tests/test_can_raise_guard.py` 15 passed (with `test_free_check_guard.py` 25 passed); `tests/test_s9_base.py` 15 passed. Scripts: `results/experiments/format/{fmt_run,fmt_worker,compare_new,analyze_new,record_corpus}.py`.

## Blinds and seats (`fmt_from_game`, builds `ev3h` / `ev3h_debug`)
Flag `fmt_from_game=on` (default off; `s9/fmt.py` is bundled only with the flag). `ev3h` = `ev3g` flags + the flag; `bots/variants/ev3h*`, frozen in `results/experiments/ev3/frozen/ev3h*`, hashes in `MANIFEST.sha256` and `frozen.sha256`.

**What the request carries.** 2026: no blind keys, no seat-count key; `action_log` starts with posted `small_blind` and `big_blind` entries every hand; seats = `len(players)` (alive players, seat = index in the alive list). 2027 (`engine_2027/engine/game.py:627-629`): adds `small_blind`, `big_blind`, `can_raise`; up to 10 seats (`:32`). Inference without keys: the largest posted big blind seen (`fmt.resolve`); a short big blind posts less, so the maximum is kept; no blind seen: 50/100. The start stack is already read by `stack_from_game`.

**Audit (15 items; file:line; what breaks when blinds or seats differ).**
| # | where | what | breaks at other blinds / seats | fixed by flag |
|---|---|---|---|---|
| 1 | `legacy_base.py:88-89` BIG_BLIND/SMALL_BLIND | blind constants | see 2-4 | yes (`_bb`) |
| 2 | `legacy_base.py:1326,:1601` | `stack_bb = your_stack / 100` | stack tightness (thresholds 30/80 bb) and the 40 bb jam test wrong by the blind ratio | yes |
| 3 | `:1367,:1608` | open size `int(100 * (2.02 + limpers))` | open of 202 chips at 200 blinds = 1 bb (min-raise) | yes |
| 4 | `:1392,:1638` | `open_ratio = current_bet / 100` | small-open exploit fires on every open at 200 blinds | yes |
| 5 | `:731-737`, `:758-764` position maps | `n >= 6`: offsets 6.. default LJ | with 7-10 seats the cutoff and hijack play as LJ; offset 5 plays CO | yes (`fmt.position_name`) |
| 6 | `:550` `field_widening` | cap at 6 live players | none: it counts live players, not seats; left as is | no change |
| 7 | `ev_engine.py:112-120`, `ev_rr4.py:102-109`, `ev_squeeze.py:100-111` | table value `V_call` in 100-chip chips | threshold of the call-base case wrong by the blind ratio | yes (`chip_ref`) |
| 8 | `ev_steal.py:186-196` | `V_fold` 150, `V_cont`, `V_limp` chips; record `sum_rel` in real chips | `e_val` vs record mismatch (`v_hat` sign) | yes (`chip_scale`) |
| 9 | `ev_engine.py:215`, `ev_steal.py:157`, `ev_rr4.py:151`, `ev_squeeze.py:86`, `ev_rr4sq.py:56`, `probes_atlas.py:38` | `big_blind` key, default 100 | 2026 requests at other blinds: guards (6/3/3 bb) and steal size 2.5 bb wrong | yes (features see a copy with the blinds) |
| 10 | `ev_steal_tables.py` (ranks 1-5), `ev_tables*.py` (positions) | measured at six seats | 7-10 seats: steal rank > 5 has no cell, the rung holds (safe); re-raise uses cell `earlier` | no change (by design) |
| 11 | `keymap.py:44`, `obs.py:43` `regime(n)` | r6 for n >= 5 | 8-10 seats use six-seat opponent-model keys | no change |
| 12 | `features.py:42` `sh_gate` 2..6, `pushfold.py:110` `2 <= n <= 6` | seat limits | gate and shove tables off at 7-10 seats (not in ev3g/ev3h) | no change |
| 13 | `tracker.py:27` window 200 | sanity bound | 10 seats: no `tracker_degraded` in the smoke matches | none needed |
| 14 | `legacy_base.py:35,:1244,:1279` INITIAL_STACK | start stack | fixed earlier by `stack_from_game` | (earlier) |
| 15 | `ev_engine.py:47`, `ev_steal_tables.py:56`, `ev_squeeze.py:35` guards 6/3/3 bb | bb-relative | right once item 9 gives the blind | yes |
Not exercised: `ghost.py`, `ev_hold` (no chip tables: pot-odds only), `ev_rr4sq` (uses `vf`, `vc` only: ratio, scale-free).

**Mapping of 7-10 seats.** Button, SB, BB keep their names; the two seats before the button are CO and HJ; every other seat is LJ (extra early seats play as the earliest position). 2-6 seats: unchanged.

**Tests** (`tests/test_fmt_from_game.py`, 13 tests): identity, scale (2026 corpus 1,404 requests, 2027 corpus 1,335, x2: 0 differing in action and in size to the chip, since sizes are truncated to whole chips: 201 chips at 100, 403 at 200; control without the flag: 537 of 1,404 differ), positions, blinds inference, smoke matches (2, 3, 4, 8, 10 seats; 25/50, 100/200, 500/1000; 24 hands each: no exception, no corrected illegal reply, chips conserved, `tracker_degraded` 0, max decision 0.04 s at 10 seats).

**Bench** (`results/experiments/fmt2/fmt2_run.py`, `analyze.py`, `summary.json`, raw `runs/matches.jsonl`; engine_2027, hands 400, seeds 401-410, hero seat = (seed-401) mod seats, our own house (`develop_mixed` recipe) and ghost (`develop_ghost_field` bots) tables, hero builds as debug twins; 10 seeds x 2 tables = 20 pairs per cell; 95% bootstrap; BB/100 with a bust counting 0 afterwards). Load gate 24, at most 3 matches, nice 19. Control `s` = standard format (50/100, 10,000, 6 seats): ev3h = ev3g in 20 of 20 matches, edge over base +71.2 [+50.3, +91.9].
| var | ev3h | ev3g | base | ev3h - ev3g | ev3h - base | ev3g - base |
|---|---|---|---|---|---|---|
| a 100/200, 10k, 6 | 40.9 | 39.3 | 2.6 | +1.7 [-11.0, +14.5] | +38.3 [+25.4, +50.9] | +36.6 |
| b 100/200, 20k, 6 | 47.5 | 61.5 | 9.1 | **-14.0** [-35.1, +4.0] | +38.3 [+13.5, +63.5] | +52.3 |
| c 8 seats | 47.4 | 55.7 | 15.2 | **-8.4** [-25.1, +8.3] | +32.2 [+0.2, +68.4] | +40.6 |
| d 10 seats | 32.7 | 24.5 | 11.0 | +8.1 [-20.0, +37.7] | +21.7 [-0.6, +42.4] | +13.6 |
Errors, timeouts, hero engine-corrected illegal replies: 0 in all 300 matches (benign raise-to-all-in conversions only; the base alone has 1-4 `raise_when_cannot` per variant). Chips conserved in every match. Rung counters (ev3h; ev3g): re-raise `ev.fired` 730; 803 (a), 1015; 1298 (b), 1102; 1000 (c), 969; 778 (d); steal `evs.fired` 884; 962, 1301; 1534, 1012; 1227, 925; 867; rung three `ev4.fired` 35; 24, 14; 19, 30; 9, 32; 22. Max hero decision 0.33 s.

**Bars.** Identity: PASS (0 of 10,405). Scale invariance: PASS (100% of 2,739 rescaled requests). Benches: **FAIL on the point estimates**: ev3h - ev3g is -14.0 at (b) and -8.4 at (c) (bar: not below -2), and ev3h's edge over the base at (b) is +38.3 against +71.2 at the standard format (bar: within 5). Every interval contains 0 and the cell sd is about 20-30 BB/100 with 20 pairs, so this does not show ev3h is worse; but ev3h at (b) plays the same hands as the standard format (scale invariance holds), so the standard-format edge should carry over, and the 33-point gap is more likely the noise of 20 paired matches plus busts (ev3g also drops from +71 to +52 at (b)). Not tuned, not rerun. A decision needs more seeds (the cheap next test: seeds 411-450 at (b) and (c)).

### Opponent scale check and extra seeds (coordinator follow-up)
**Opponents x2** (`results/experiments/fmt2/opp_scale.py`, `opp_scale.json`; each bot in its own process, shim-seeded, fed the first two recorded 2026 hero streams (811 requests) as recorded and with every chip amount x2; share with the same action and the same raise size in big blinds, to 2 chips):
| family | bots | requests | same in bb |
|---|---|---|---|
| reference bots (`bots/*`) | 5 | 4,055 | 100.0% (exact) |
| ghosts (`pool/virtual/ghosts/bots/g_*`, first 8) | 8 | 6,488 | 100.0% |
| house (`pool/house/nlhe6-*`, 8 develop bots) | 8 | 6,488 | **73.3%** (67.2% loose-e0 to 80.3% tight-e1) |
Cause: the house bots build their observation with `bb_chips=100` (`pool/house/<bot>/bot.py:105`, same line in all 96 bots), read by `fhr3/agents/heuristic.py:156` and `fhr3/tournament/agents.py:55` (sizes and thresholds in multiples of `bb`). At 100/200 they size and decide as if the blind were 100. Ghosts already read the game: `pool/virtual/ghosts/ghost_bot.py:206-207` takes `big_blind` from the request, else the largest posted blind. Reference bots use no blind constant. Making the house bots scale-aware = one line per bot (`bb_chips=` the request's `big_blind`, else the largest posted blind, as the ghost does), not a refit; not done.
Reading of the (b) bar: the house table is not scale-aware, so (b) house (-16.8 [-46.1, +8.7]) is a measurement only; the ghost table is scale-aware and gives -11.2 [-43.0, +12.2] (10 seeds), no better. Bars (a) and the (b) ghost number are still inside the noise of 10 seeds.

**Seeds 411-450 on (b), (c), (d): held, not finished.** Per the coordinator's priority note my queue runner was stopped; 276 of the 720 matches were already recorded (kept in `runs/matches.jsonl`, not analysed: incomplete pairs). Relaunched under `results/experiments/fmt2/gated_launch.sh`: starts only after the 1-minute load stayed below 18 for ten minutes, then 2 matches in parallel with gate 18. Pooled 50-seed table: `.venv/bin/python results/experiments/fmt2/analyze.py bcd` when `runs/matches.jsonl` has 1,020 lines. Revised bars (fixed): (c) and (d) `ev3h` minus `ev3g` not below -3 over 50 seeds; (b) only as a measurement unless opponents are scale-aware (ghost table only).

## Endgame bench
Measurement, no bar. `results/experiments/fmt2/endgame_run.py`, `endgame_analyze.py`; records `results/experiments/fmt2/endgame/` (`matches.jsonl`, `summary.json` with every interval, `excluded.jsonl`). engine_2027, 200 hands, blinds 50/100, heroes `ev3g_debug` and `results/gate1/frozen/skantbot8` on the same match ids, seeds and seat orders; 2 matches in parallel, nice 19, no load gate. Opponents: forecast develop bots t01 t03 t05 t06 t08 t09 t11 t12 (t02 t04 t07 t10 not opened), seven top-finisher ghosts (`g_2ce77231 g_047bba10 g_2f5c5096 g_9943fed9 g_d6097760 g_c313e7a1 g_0c24979a`), five reference bots, four house bots (neutral, tight, loose, aggressive, e0). Formats: HU 300 BB (30,000 chips, 10 seeds 801-810 x 2 orders), HU 100 BB (10,000, seeds 801-805), 3-handed 200 BB (20,000, seeds 801-806 x 3 orders) vs (t01,t03), (t06,t09), (g_0c24979a, g_c313e7a1: the two ghosts that lose least to ev3g in `phase-profile.md`; no strength test was run), (aggressor, shark). 1,584 matches, 0 with a time-out or error at any seat (0 re-runs), no opponent skipped. Level = BB/100 per nominal hand (a bust ends the match, later hands count 0, so HU 100 BB is capped at +50); unit = seed (mean over seat orders and opponents); 95% bootstrap over seeds.

Pooled by family (BB/100 [95%]):
| format | family | ev3g | skantbot8 | ev3g - skantbot8 |
|---|---|---|---|---|
| HU 300 BB | forecast | +30.8 [+12,+50] | +24.3 [+7,+43] | +6.5 [-2,+15] |
| HU 300 BB | ghost | +77.1 [+66,+89] | +37.0 [+26,+47] | +40.1 [+26,+53] |
| HU 300 BB | reference | +68.0 [+56,+79] | +51.3 [+39,+62] | +16.7 [+8,+26] |
| HU 300 BB | house | +63.8 [+50,+76] | +31.0 [+15,+47] | +32.8 [+21,+44] |
| HU 300 BB | all | +57.6 [+51,+64] | +34.8 [+26,+44] | +22.8 [+17,+28] |
| HU 100 BB | forecast | +15.8 [+5,+28] | +2.6 [-3,+7] | +13.2 [+0,+28] |
| HU 100 BB | ghost | +32.5 [+26,+38] | +12.4 [+7,+19] | +20.0 [+12,+27] |
| HU 100 BB | reference | +40.0 [+40,+40] | +32.0 [+29,+34] | +8.0 [+6,+11] |
| HU 100 BB | house | +41.4 [+29,+49] | +19.9 [+13,+27] | +21.5 [+12,+29] |
| HU 100 BB | all | +30.0 [+25,+34] | +14.5 [+12,+18] | +15.5 [+10,+21] |
| 3-handed 200 BB | all | +29.6 [+11,+46] | +4.8 [-8,+17] | +24.9 [+12,+38] |

| opponent | HU300 ev3g / skb8 / diff | HU100 ev3g / skb8 / diff | hero busts HU300 (ev3g;skb8) |
|---|---|---|---|
| t01_theory | -26.0 / -17.9 / -8.1 | +0.6 / -20.6 / +21.3 | 3; 2 |
| t03_rebuild | -4.5 / +15.9 / -20.4 | +3.0 / -0.6 / +3.6 | 3; 1 |
| t05_antiaggro | +90.5 / +57.9 / +32.6 | +20.0 / +16.6 / +3.4 | 1; 3 |
| t06_equity | +5.3 / +25.9 / -20.6 | -30.0 / -20.0 / -10.0 | 4; 3 |
| t08_tables | -11.4 / +4.3 / -15.7 | -0.8 / -5.3 / +4.6 | 3; 1 |
| t09_pressure | +69.2 / -4.7 / +74.0 | +38.1 / -24.5 / +62.6 | 1; 0 |
| t11_weekend_a | +39.7 / +19.6 / +20.0 | +47.2 / +29.4 / +17.8 | 0; 0 |
| t12_weekend_b | +84.0 / +93.7 / -9.7 | +48.6 / +46.1 / +2.5 | 0; 0 |
| g_2ce77231 | +74.2 / +39.3 / +34.8 | +37.4 / +22.4 / +15.1 | 0; 0 |
| g_047bba10 | +107.9 / +59.4 / +48.5 | +40.0 / +20.0 / +20.0 | 1; 0 |
| g_2f5c5096 | +95.6 / +21.1 / +74.5 | +50.0 / -6.9 / +56.9 | 2; 2 |
| g_9943fed9 | +75.9 / +57.8 / +18.1 | +49.3 / +41.7 / +7.5 | 0; 0 |
| g_d6097760 | +60.7 / +41.7 / +19.0 | +3.7 / -9.3 / +13.0 | 0; 0 |
| g_c313e7a1 | +52.3 / +15.7 / +36.6 | +17.1 / +7.7 / +9.4 | 2; 2 |
| g_0c24979a | +73.5 / +23.9 / +49.6 | +29.6 / +11.4 / +18.2 | 1; 1 |
| aggressor | +76.4 / +75.0 / +1.4 | +0.0 / -10.0 / +10.0 | 4; 5 |
| mathematician | +60.4 / +39.9 / +20.5 | +50.0 / +38.8 / +11.2 | 0; 0 |
| ref_bot_2 | +60.2 / +39.0 / +21.3 | +50.0 / +38.1 / +11.8 | 0; 0 |
| shark | +72.6 / +53.1 / +19.6 | +50.0 / +45.9 / +4.1 | 0; 0 |
| template | +70.5 / +49.7 / +20.8 | +50.0 / +47.0 / +3.0 | 0; 0 |
| nlhe6-neutral-e0 | +43.3 / +26.1 / +17.3 | +38.7 / +20.5 / +18.2 | 0; 1 |
| nlhe6-tight-e0 | +56.1 / +26.0 / +30.1 | +49.6 / +27.9 / +21.7 | 0; 0 |
| nlhe6-loose-e0 | +86.1 / +43.2 / +43.0 | +38.0 / +19.2 / +18.8 | 0; 0 |
| nlhe6-aggressive-e0 | +69.4 / +28.7 / +40.7 | +39.4 / +12.0 / +27.5 | 1; 0 |

| pair | ev3g | skantbot8 | diff | hero busts (ev3g; skb8) |
|---|---|---|---|---|
| t01_theory+t03_rebuild | -11.7 [-47,+19] | -42.7 [-68,-18] | +31.0 [-9,+62] | 6; 4 |
| t06_equity+t09_pressure | -34.7 [-72,+1] | -21.9 [-47,+4] | -12.8 [-37,+4] | 9; 9 |
| g_0c24979a+g_c313e7a1 | +106.6 [+71,+132] | +54.0 [+20,+91] | +52.7 [+18,+89] | 0; 1 |
| aggressor+shark | +58.3 [+11,+116] | +29.6 [-24,+93] | +28.7 [+17,+39] | 4; 5 |
**Flags.** Opponents that beat `ev3g` (level interval below 0): only HU 100 BB vs `t06_equity` (-30.0 [-50, -10]). Point estimates below 0, intervals through 0: HU 300 BB t01 (-26.0), t08 (-11.4), t03 (-4.5); 3-handed (t06, t09) -34.7 [-71.8, +1.0] and (t01, t03) -11.7; HU 100 BB t06 as above. So the weak spots are the forecast bots t01, t03, t06, t08, t09 pressure/equity styles, not ghosts, reference or house bots. `skantbot8` better than `ev3g` by point estimate: HU 300 BB vs t01, t03, t06, t08, t12; HU 100 BB vs t06; 3-handed (t06, t09). None has the difference interval wholly on skantbot8's side (largest: t03 -20.4 [-50.1, +5.7]; t06 -20.6 [-54.4, +8.6]). Everywhere else `ev3g` is ahead, most clearly against ghosts (+40.1 at HU 300) and house bots (+32.8). Depth: levels roughly halve from 300 BB to 100 BB (all families +57.6 to +30.0), partly the +50 cap. Hero busts at HU 300 BB: ev3g 26 of 480 matches against 21 for skantbot8, concentrated in t01, t03, t06, t08, aggressor, g_2f5c5096.

### Endgame bench: builds against `ev3g` (forecast bots only, paired)
One script for any build: `.venv/bin/python results/experiments/fmt2/endgame_run.py --workers 2 --build <folder>` (name = folder name; same match ids, seeds and seat orders as `ev3g`; 2 matches in parallel, nice 19; a match with a time-out or error at any seat is excluded and re-run) then `.venv/bin/python results/experiments/fmt2/endgame_compare.py <name>` (`endgame/compare_<name>.json`). Level BB/100 per nominal hand, unit = seed, 95% bootstrap over seeds. Reading fixed beforehand (HU 300 BB pooled difference): at least +5 with interval above 0 = repairs part of the weakness; below -2 with interval below 0 = hurts.
**`ev6`** (`results/experiments/ev3/frozen/ev6`, 276 matches, 0 excluded). Level; difference `ev6` - `ev3g`:
| opponent | HU 300 level | diff | HU 100 level | diff |
|---|---|---|---|---|
| t01 | -26.0 | 0.0 | +0.6 | 0.0 |
| t03 | -13.9 | -9.4 [-28, 0] | -7.0 | -10.0 [-30, 0] |
| t05 | +90.5 | 0.0 | +20.0 | 0.0 |
| t06 | +16.4 | +11.1 [0, +25] | -10.0 | +20.0 [0, +40] |
| t08 | -10.6 | +0.8 [0, +2] | -8.0 | -7.2 [-22, 0] |
| t09 | +69.2 | 0.0 | +29.1 | -9.0 [-27, 0] |
| t11 | +33.8 | -5.9 [-18, 0] | +47.2 | 0.0 |
| t12 | +84.0 | 0.0 | +48.6 | 0.0 |
| **pooled** | +30.4 [+12, +48] | **-0.4 [-4, +3]** | +15.1 [+6, +25] | -0.8 [-9, +5] |
3-handed 200 BB: (t01, t03) -6.9, diff +4.8 [-1, +13]; (t06, t09) +17.9, diff +52.6 [+18, +93]; pooled +5.5 [-31, +37], diff **+28.7 [+10, +48]** (`ev3g` -23.2). Hero busts (ev6; ev3g): HU 300 17; 15, HU 100 23; 22, three-handed 13; 15.
Reading: HU 300 BB pooled -0.4 [-4, +3], neither threshold met: the hold rule does not repair or hurt heads-up on average. It changes play against t03, t06, t08, t09, t11 only (a few cells with both signs); t01, t05, t12 are identical. Its clear gain is three-handed against (t06, t09). Intervals over 5-10 seeds are wide.

**`ev7`** (`frozen/ev7`, 276 matches, 0 excluded; `endgame_compare.py ev7 ev3g|ev6` -> `compare_ev7_vs_*.json`). Level; difference vs `ev3g`; vs `ev6`:
| opponent | HU 300 level | vs ev3g | vs ev6 | HU 100 level | vs ev3g | vs ev6 |
|---|---|---|---|---|---|---|
| t01 | -23.3 | +2.7 | +2.7 | -12.9 | -13.6 [-34, 0] | -13.6 |
| t03 | -28.5 | -23.9 [-60, +2] | -14.5 [-46, +3] | -24.7 | -27.7 [-66, +2] | -17.7 [-39, +2] |
| t05 | +87.8 | -2.7 | -2.7 | +20.0 | 0.0 | 0.0 |
| t06 | +7.7 | +2.4 | -8.7 [-55, +36] | **0.0 [-30, +30]** | **+30.0 [+10, +50]** | +10.0 [-20, +40] |
| t08 | -20.7 | -9.3 | -10.1 | -6.5 | -5.8 | +1.5 |
| t09 | +69.5 | +0.3 | +0.3 | +30.0 | -8.1 | +0.9 |
| t11 | +33.8 | -5.9 [-18, 0] | 0.0 | +47.2 | 0.0 | 0.0 |
| t12 | +84.0 | 0.0 | 0.0 | +48.6 | 0.0 | 0.0 |
| **pooled** | +26.3 [+11, +40] | -4.5 [-15, +6] | **-4.1 [-14, +5]** | +12.7 [+9, +16] | -3.1 [-12, +5] | -2.4 [-10, +4] |
3-handed: (t01, t03) -7.7 (vs ev3g +4.0 [+1, +6]; vs ev6 -0.8); (t06, t09) +34.8 (vs ev3g +69.5 [+13, +129]; vs ev6 +16.9 [-27, +87]); pooled +13.6, vs ev3g +36.7 [+8, +67], vs ev6 +8.1 [-16, +44]. Hero busts HU 300: ev7 24, ev6 17, ev3g 15.
Reading: HU 300 BB pooled `ev7` - `ev6` = -4.1 [-14, +5]: below -2 but the interval contains 0, so neither threshold is met (no repair shown; a loss is not shown either). The point estimate is lower against t03 (-14.5), t08, t06 and in bust count; t01 and t11 are the same or better. t06 at HU 100 BB: `ev7` 0.0 [-30, +30] against `ev3g` -30.0 [-50, -10] (difference +30.0 [+10, +50]); but `ev7` is worse than `ev3g` against t01 and t03 at HU 100 BB (-13.6, -27.7, both intervals reach 0 or +2).

**`ev7b` (version 2 of the re-raise rule), same 276 matches, no exclusions (no time-outs or errors).**
Command: `endgame_run.py --workers 2 --build results/experiments/ev3/frozen/ev7b`, then `endgame_compare.py ev7b {ev6,ev7,ev3g}`.
| Run | ev7b | vs ev6 | vs ev7 | vs ev3g |
|---|---|---|---|---|
| HU 300 pooled | +31.3 [+13, +49] | **+0.9 [-5, +8]** | +5.0 [-2, +14] | +0.5 [-7, +9] |
| HU 100 pooled | +16.1 [+7, +26] | +1.0 [-3, +5] | +3.3 [-4, +12] | +0.2 [-9, +7] |
| HU 100 t06 | -5.6 [-30, +13] | +4.4 [-26, +33] | -5.6 [-40, +33] | **+24.4 [0, +53]** |
| HU 100 t01 / t03 | +0.6 / -6.0 | +0.0 / +1.1 | +13.6 / +18.8 | 0.0 / -8.9 |
| 3-handed pooled | +22.4 [-25, +66] | +16.9 [-13, +43] | +8.8 [-19, +36] | +45.6 [+15, +79] |
Hero busts HU 300: ev7b 20, ev7 24, ev6 17, ev3g 15. Reading: `ev7b` - `ev6` at HU 300 = +0.9, above the -2 bar; t06 at HU 100 is +24.4 over `ev3g` (bar +15): both bars met. The `ev7` losses against t01 and t03 at HU 100 are gone (t01 +0.6, t03 -6.0 against -12.9 and -24.7). Bust count is still above `ev6` and `ev3g`, and no pooled interval excludes 0 except 3-handed against `ev3g`.

**`ev8a` (hold rule + re-raise v2 + audit corrections).** 276 forecast matches plus 320 wide HU 300 BB matches (ghosts, reference, house; seeds 801-810, both orders); no exclusions. Commands: `endgame_run.py --workers 2 --build .../ev8a [--wide]`, `endgame_compare.py ev8a {ev3g,ev6,ev7b}`, `endgame_wide.py ev8a ev3g`.
| Run | ev8a | vs ev3g | vs ev6 | vs ev7b |
|---|---|---|---|---|
| HU 300 forecast | +36.2 [+16,+52] | +5.4 [-6,+17] | +5.8 [-5,+17] | +4.9 [-3,+12] |
| HU 100 pooled | +12.6 | -3.2 [-15,+5] | -2.5 [-7,+3] | -3.4 [-7,0] |
| HU 100 t06 / t03 / t01 | -20.0 / -11.8 / -1.6 | +10.0 / -14.7 / -2.2 | | |
| 3-handed pooled | +3.9 | +27.0 [-17,+74] | -1.7 | -18.6 [-63,+26] |
HU 300 vs ev3g by family: forecast +5.4 [-6,+17], ghost +7.5 [-2,+20], reference +7.9 [-4,+23], house -3.4 [-18,+9], **all 24 opponents +5.0 [-2,+12]** (bar: not below -3, met). Busts 32 vs 26 (forecast 22 vs 15). Movers over 10: t06 +22.2, t12 +15.0, g_2ce77231 +10.1, g_047bba10 +31.0, g_2f5c5096 +25.7, g_d6097760 -15.2, aggressor +43.6, tight +12.6, loose -10.7, aggressive -16.5. Forecast repair bar (>= +5, interval above 0): not met (interval reaches -6).

**`ev6q_veto` (ev6 + calibrated-equity veto at stack-risking decisions).** 276 forecast + 320 wide matches, plus 320 wide matches for `ev6` (needed for the paired parent comparison); no exclusions.
| HU 300 vs ev6 | diff | busts [veto, ev6] |
|---|---|---|
| forecast | +13.5 [+6,+22] | [9, 17] |
| ghost | -2.4 [-7,+2] | [7, 7] |
| reference | -3.6 [-10,0] | [6, 4] |
| house | +5.6 [+1,+10] | [1, 2] |
| **all 24** | **+4.0 [+1,+7]** | [23, 30] |
Against `ev3g` (HU 300): forecast +13.1 [+5,+22] (busts 9 vs 15), all 24 +3.6 [0,+7] (busts 23 vs 26). HU 100 pooled +0.2 vs ev6 (-0.5 vs ev3g); 3-handed pooled +15.2 [-6,+35] vs ev6, +43.9 [+34,+54] vs ev3g. Bars: all-family difference >= -3 met; forecast busts 9 < 17 met. Gain sits in the forecast family; ghosts and reference are flat to slightly negative (aggressor -18.2 vs ev6).

**`ev8b` and `ev8c` (resumed after the 16 December shutdown).** Inventory: all 276 forecast and 320 wide matches per build were already stored (480 HU 300, 80 HU 100, 36 three-handed rows each); nothing re-run, no exclusions.
| Build | HU 300 forecast (vs ev3g) | HU 100 | 3-handed | mean of three levels | HU 300 all 24 vs ev3g | busts all 24 (build, ev3g) |
|---|---|---|---|---|---|---|
| ev8b | +46.6 (+15.7 [+6,+27]) | +14.5 (-1.3) | +21.0 (+44.2) | +27.4 | +8.4 [+3,+14] | 24, 26 |
| ev8c | +42.0 (+11.2 [+2,+20]) | +16.8 (+0.9) | +33.3 (+56.5) | +30.7 | +4.3 [0,+8] | 27, 26 |
`ev8b` minus `ev8c`: HU 300 +4.5 [-2,+11] (busts 14 vs 15), HU 100 -2.2 [-6,+2] (22 vs 19), 3-handed -12.3 [-42,+15] (11 vs 9); all 24 at HU 300 +4.1 [-1,+9]. Mean of the three levels favours `ev8c` by 3.3 (just over the 3 BB/100 tie line, driven by 3-handed noise). Both meet the no-harm bar.
