ADOPTED as a correctness fix on the fixed reading: T1 shows no differing decision (0 of 10,405 corpus replies, 0 of 11,405 hero decisions in 24 matches) and T2 meets its target (0 of 400 hands skipped per match, target under 5). T3 is +36.9 [+9.3, +64.4] BB/100, far above the -5 alarm line.

# Format assumptions: stacks that do not carry over

## Change
Flag `reanchor=on` (default off; `s9/features.py` `reanchor_on`). `s9/tracker.py` `_start`: when the current hand's start stacks solved from the request (stack now + chips put in, `_solve_v`) disagree with the chained ones (previous start + net), the request wins for every player, chained values for players the request does not settle are dropped, carried-over "low" stacks are dropped, and the hand's actions are kept. Flag off: the old branch, a `chain_vs_request` self-check failure, runs unchanged. `s9/live.py` copies the flag onto the tracker and counts `live.reanchor` (debug builds). No format switch: in standard mode the stacks agree and nothing happens. Lost by design: any inference from stack changes across hands (who won the previous pot from chips) is not made when the chain is wrong.
Builds `ev8t` = ev8b flags + `reanchor=on`, and `ev8t_debug`; frozen in `results/experiments/ev3/frozen/ev8t[_debug]` (hashes in `frozen.sha256`). Validator: PASSED on `bots/variants/ev8t/bot.py`. Rebuild: last lines of `results/experiments/ev8/build.sh`. Tests: `tests/test_reanchor.py` (3), `tests/test_live_model.py` pass (24 in all). Records: `results/experiments/reset/ev8t/` (`t1_corpus.py`, `t12_matches.py`, `t1_report.py`, `t2_report.py`, `t3_report.py`, `audit_probe.py`, `*.json`). Bench side: `bench/dbgcollect.py` got two off-by-default env logs (`BENCH_DEC_LOG`, `BENCH_STATE_LOG`).

## T1: standard mode, ev8t_debug vs ev8b_debug, `PYTHONHASHSEED=0`
| check | requests | differing | note |
|---|---|---|---|
| stored corpus (action, amount) | 10,405 | 0 | `_dbg` counters without timing also 0 |
| 24 matches, rival 501-504, six rotations | 11,405 hero decisions | 0 | hero chips identical in all 24 |
Skip counter `live.hand_skip.self_check` per match: 0 in all 24 matches, both builds (`live.hands_flagged` mean 0.25, same). `live.reanchor` total 0.

## T2: reset mode, 12 matches each (rival 1501-1502, six rotations); standard column from T1 (24 matches)
| | ev8b reset | ev8t reset | standard (ev8b = ev8t) |
|---|---|---|---|
| hands skipped per match (of 400) | 388.2 (381-396) | **0** (0-0) | 0.25 |
| hands tracked per match | 10.8 | 398.9 | 276.8 |
| observations per opponent per match | 16.1 (min 4) | 1010 (min 648) | 424 |
| opponents with 100+ observations | 0.0 | 5.0 | 4.0 |
Rules, mean firings per match (reset ev8b / reset ev8t / standard): steal `evs.fired` 22.0 / 19.1 / 36.4; light re-raise `ev.fired` 74.2 / 31.9 / 29.8; re-raise back `ev4.fired` 0.67 / 3.42 / 1.71; hold `hold.fired` 0.08 / 1.58 / 0.25; re-raise answer `ev_def3` 1.42 / 12.9 / 1.88; calibrated-equity veto `eqc.changed` 4.83 / 5.17 / 4.04 (`eqc.view_bad` 0 in all). With a blind model the light re-raise fires on its prior at more than twice the informed rate. Standard runs are shorter (hero busts; 277 tracked hands) so per-opponent figures are not like for like.

## T3: reset mode, ev8t - ev8b, rival 1501-1508, six rotations, 48 matches per arm, none excluded
| | BB/100 [95%, t over 8 seeds] |
|---|---|
| ev8b | -9.6 [-51.1, +31.9] |
| ev8t | +27.2 [-4.0, +58.5] |
| ev8t - ev8b | **+36.9 [+9.3, +64.4]** (bootstrap [+15.6, +58.5]) |
Worst seed -5.7, worst rotation +15.7. Seeds differ in their decisions (not in decks), so this is an information figure, one field only.

## Audit (no fixes). Counter columns are per match in reset mode (ev8t_debug unless said)
| # | where (s9/) | assumption | in reset mode | counter / probe |
|---|---|---|---|---|
| 1 | tracker.py:667-722 | start stacks chain from last hand's end | broke every hand; fixed by the flag | ev8b `live.hand_skip.self_check` 388.1; ev8t 0; `live.reanchor` 389 |
| 2 | tracker.py:674-690 | a player whose chained end stack is 0 is out of the next hand | wrong membership for hands never current (hero not asked) | no counter; skips `unknown_stack` 0.08 (ev8b) / 0 (ev8t); 398.9 of 400 tracked |
| 3 | tracker.py:738, 963-967 | chip total from hand 0 conserved; solves one unknown stack | holds only because every hand sums to 60,000 | no counter; 0 skips |
| 4 | legacy_base.py:35-61, 2137-2144 | match standing = stack now + invested - start stack, start latched at hand 0 | delta is only an in-hand artefact (73 of 725 requests nonzero, max abs 201; modifier below 0.005) | probe: `_init_stack` 10,000 in 725/725 |
| 5 | legacy_base.py:1298, 2092 | standing moves 3-bet, 4-bet, call thresholds (up to +-13% to 32%) | inert | probe as 4 |
| 6 | legacy_base.py:1259 | committed pot = pot >= start stack | uses 10,000, correct | none |
| 7 | legacy_base.py:547-556, 1288-1295 | stack tightness below 80 bb, short below 30 bb | never entered at hand start (min 86.6 bb of 483 preflop requests, 0 below 80) | probe |
| 8 | legacy_base.py:561-566, 1346-1351 | field widening by players not folded; heads-up branch | always six dealt in | probe: 6 players in 725/725 |
| 9 | keymap.py:40,80,136,172,238,278; ev_def3.py:68,129; ev_hold.py:75; ev_engine.py:117 | players left = state != busted; regime keys by count | always six-handed; short-handed keys and priors never read | probe: no busted player in 725 requests |
| 10 | ev_engine.py:69, ev_steal_tables.py:56, ev_rr4.py, ev_rr4sq.py, ev_squeeze.py:35 | opponent short-stack guards (3 to 6 bb) | never fire | `ev.held_guard`, `ev4.held_guard`, `ev4sq.held_guard`, `evs.held_guard`, `evs.held_short` all 0 (standard: 0.67 and 0.17 for the steal) |
| 11 | ev_engine.py:71, ev_steal.py:51 | hand-number buckets 50/300/400 | labels of debug counters only, no decision | `ev.fired.h*` 4.9 / 19.4 / 7.6 |
| 12 | live.py:41-45, tracker.py `_CAP` 200 | 200-action window, 8-hand staleness, 60-hand keep | independent of stacks | none |
| 13 | eq_cal.py:181-193, 298-300 | needs an undoubted tracker view and start - invested = stack | held in ev8b too (view from the request) | `eqc.view_bad` 0 |
| 14 | obs.py:116, 259-264, 290 | big blind 100 when unknown | blinds known | none |
No code anywhere counts hands remaining or assumes 400 hands except row 11; no module reads `players left` for the end of the match.

## Three most dangerous rows
Row 4/5: if a format tops up to a different stack after hand 0, the standing modifier saturates and shifts three thresholds with no warning. Rows 2/3: carry-over still assumed for hands the bot did not act in, and the conserved total breaks with uneven top-ups. Row 10 (with 7): the short-stack guards and tightness never fire in reset, so those protections are untested here.

## Extension: ev8t in reset mode on all three units (`results/experiments/reset/ev8t/ext_queue.sh`, `ext_report.py`, `ext_report.txt`)
Reset mode, all rotations, PYTHONHASHSEED=0, 4 matches at once, 0 matches excluded; level = BB/100 per seed, t interval over seeds, differences paired by seed. Rival 24 seeds (1501-1524), ghost and house+ref 12 seeds (1501-1512); ev3g and ev8b arms complete on every seed.

| unit | ev8t | ev8t - ev8b | ev8t - ev3g |
|---|---|---|---|
| rival | +29.0 [+13.5, +44.5] | +27.5 [+14.1, +40.9] | +50.6 [+34.1, +67.0] |
| ghost | +80.7 [+71.3, +90.1] | +9.2 [+5.7, +12.6] | +11.6 [+6.8, +16.3] |
| house+ref | +103.6 [+98.1, +109.1] | +32.9 [+27.4, +38.5] | +44.4 [+37.8, +51.0] |
(For reference ev8b: rival +1.5, ghost +71.5, house+ref +70.7; ev3g: -21.6, +69.1, +59.2.)

Rival by seat, BB/100 (VPIP / PFR), seeds 1501-1508 as `interim_rival8.txt`:
| | SB | BB | early | HJ | CO | BTN | all: VPIP / PFR |
|---|---|---|---|---|---|---|---|
| ev8b | -23 (72/56) | -28 (51/27) | -7 (21/21) | +24 (32/29) | +25 (50/38) | -48 (79/59) | 50.8 / 38.3 |
| ev8t | +59 (67/42) | +40 (50/17) | +23 (18/18) | -13 (31/27) | +44 (50/36) | +9 (66/40) | 47.0 / 30.2 |
All 24 seeds: ev8b SB -27, BB +6, early +6, HJ +15, CO +24, BTN -15, VPIP 50.6, PFR 40.2; ev8t SB +35, BB +47, early +25, HJ +5, CO +42, BTN +19, VPIP 47.7, PFR 32.8. ev8t enters 3 points fewer hands and raises 7 points fewer preflop; the gain is in the blinds and button (loose, raise-heavy seats for ev8b with a blind model).
Caveat: one field per unit; ghost and house+ref are last season tables, 12 seeds.

## Two robustness flags, and a short-raise flag: `newmatch=reset`, `anymsg=act`, `shortraise=allin` (builds `ev8u2` and `ev8u`)
All three default off in source and change nothing when off. `ev8u2` = `ev8t` flags + `newmatch=reset` + `anymsg=act`; `ev8u` = `ev8u2` + `shortraise=allin`. Frozen in `results/experiments/ev3/frozen/ev8u2[_debug]` and `ev8u[_debug]` (hashes appended to `frozen.sha256`; build lines in `results/experiments/ev8/build.sh`). Validator passed on `ev8u`.
sha256: ev8u2 aa51b4ac…, ev8u2_debug 5f8105a3…, **ev8u 764f5d9c…**, **ev8u_debug ca1450f1…** (full values in `frozen.sha256`).

**K3** (`s9/main.py:93-215`, `decide` `:218`): at import (flag on) every module-level value is deep-copied (`_nm_snapshot`, `:117`; the bundle's one namespace, `_nm_namespaces` `:109`). A request whose hand number is lower than the last sane one, or a `warmup` after requests were answered, restores all of it in place (`_nm_restore`, `:162`) and then runs the warm-up, so the match is played as in a fresh process. A hand number is "sane" when it is within 20 of the highest `hand_num` in the request's own `match_action_log` (`_nm_sane`, `:193`); a poisoned number far ahead never latches, so one bad request cannot make later clean ones look like a new match. Tracker side: a hand number behind the latest one starts the tracker over instead of raising (`s9/tracker.py:512` `_rebase`, `:559`; `s9/live.py:117,136-141` clears the consumed-hand sets); the opponent model is kept. Restore costs 8 ms (import 0.13 s).
**K2** (`s9/main.py:93,218-232`): a message with every key of an action request (`bench/contract/schema.json`, 15 keys, none ever absent) is answered as one whatever its `type`; otherwise `{"ok": true}` as before. The flag lives in `s9/features.py:120,151`.
**K1** (`s9/features.py:124-145`, used `s9/main.py:54,256`): `{"action":"raise","amount":a}` with `a < min_raise_to` and `min_raise_to - bet >= stack` becomes `{"action":"all_in","amount":stack+bet}`, which is what `engine/game.py:403-407` makes of it.

### T1 identity (two flags: `ev8u2_debug` against `ev8t_debug`), 0 differing everywhere
| check | decisions | differing |
|---|---|---|
| corpus, action and amount (and non-timing `_dbg` counters) `u_t1_corpus.py` | 10,405 | 0 |
| live, standard loop, rival 501-504, 24 matches, against stored `dec_ev8t_debug` `u_matches.py std`, `u_t1_live.py` | 11,405 | 0 (self-check skips 0, final stacks equal in 24 of 24) |
| live, reset loop (fresh 10,000 stacks), rival 1501, six rotations, both builds `u_matches.py reset` | 4,061 | 0 |
Note: `dec_ev8t_debug` is the standard loop (seeds 501-504), not the reset loop; the reset loop was run separately as above. The first `ev8u` freeze (before the source-mode fix below) gave the same zeros; everything here was re-run on the final bytes.

### T2 two matches in one process (`u_t2_pairs.py`, `u_t2_pairs.json`)
Hero requests of six pairs of stored standard matches with different line-ups (s501_r0>s502_r1, s502_r2>s503_r3, s503_r4>s504_r5, s504_r0>s501_r1, s501_r2>s503_r0, s502_r4>s504_r3), each second match played (a) after A with a warm-up between and (b) after A with no warm-up (hand number only), against the same match in a fresh process.
| build | decisions differing from fresh (action, amount) | differing incl. every non-timing counter | tracker errors | exceptions | hands skipped (second match vs fresh) |
|---|---|---|---|---|---|
| ev8u2_debug, ev8u_debug | 0 of 12 runs of 400-ish requests each | 0 | 0 | 0 | equal to fresh (0, 2, 0, 0, 1, 0: the fresh match skips these too) |
| ev8t_debug (control, no flag) | 13 to 107 per pair | 107 to 503 | 103 to 480 in 4 of 6 pairs | 0 | 0 to 3 |
One reset seen per second match (`newmatch.reset`).

### T3 reproducing requests and the fuzz drill (`results/experiments/rc1/fuzz/u_t3.py`, `u_t3_repro.json`; `FUZZ_BOT`, `FUZZ_DBG`, `FUZZ_RECOVERY_OUT` added to `fuzzlib.py`, `recovery.py`)
| item | ev8t | ev8u |
|---|---|---|
| K1 repro reply | raise 150, judged `strict:raise_when_cannot_cover_min` | all_in 150, no failure |
| K2: 2,256 recorded requests sent as `hand_complete`, `ACTION_REQUEST`, "", `action_request `, no type, `match_end` | 2,256 answered `{"ok":true}` | 0 (the stored K2 repro lacks the request keys and still gets `{"ok":true}`, as intended) |
| K3 sequence (4 requests, first `_h8669`) tracker errors | requests 3 and 4 | none |
| fuzz seed 1, 2 passes, 11,260 requests | K1 136, slow 1 | K1 0, slow 1 (same request, `log_huge`, seq 8 idx 216, 1.4 s; ev8t shows it too at 1.1 s today: not new, not from the flags) |
| fuzz seed 2, release and debug | stored: K1 111 | 0 failures of any class |
| recovery after one poisoned request (28 mutators x 1,341 clean requests) | 444 tracker errors (`hand_num_jump`) | 0 tracker errors, 0 `live.error`, 0 exceptions, 0 illegal |
New class: none. The container-protocol fuzz was not re-run (no container here).

### T4 unit tests
`tests/test_newmatch_anymsg.py`: 8 tests, 8 passed (flag values; K2 on and off; tracker rebase vs raise; rebase inert in order; second match equal to fresh on a built bundle with and without a warm-up; flag-on bundle equal to flag-off on one match; short-raise rules). Full suite (`pytest tests -q`), before the new file and before the two fixes below (log `pytest_u_before.log`): 10 failed, 403 passed, 2 xfailed. Of the 10, eight were load failures (match workers `failed`, exit code 2, while the suite, another agent's suite and my runs shared the machine; all eight pass when re-run alone, `pytest_u_failed_rerun.log`), one was mine (`import sys`, below) and one is the known `test_ev_engine.py::test_blind_bots_behave_in_matches`. Final state, new file included (`pytest_u_after.log`): **3 failed, 418 passed, 2 xfailed** in 20 min; the 3 failures are `tests/test_eq_cal2.py` (dispatcher, neutral table, debug counts), which pass when run alone and sit in the module the other agent is editing; none is in a file or flag of this work. Two things the first runs exposed, both fixed and every build and check above re-run on the final bytes: (1) with `s9.*` modules loaded in the test process the bundle looked for its namespaces in `sys.modules`; (2) `import sys` in a release bundle fails `test_s9_base.py::test_release_never_emits_debug_key_and_has_no_file_or_stderr_io`. `_nm_namespaces` now returns the bundle's own `globals()` and `sys` is not imported (in the source tree the snapshot then reaches `main.py`'s own values only; the bundle tests cover the rest). The first freezes of `ev8u2` and `ev8u` (two earlier hash sets) are superseded.

### T5 short raise (`ev8u_debug` against `ev8t_debug`, `u_t5.py`, `u_t5.json`)
126 paired matches, same ids, seeds and decks, rival develop field, six rotations: seeds 701-714 at 10,000 (84) and 701-707 at 2,500 each = 25 BB (42). Final stacks, per-hand results of every seat and hands played identical in **126 of 126**; 0 bot errors; 35,048 hero decisions. Replies that changed form: **22** (`guard.short_raise`), in 18 matches; 10 of them in the 42 matches at 25 BB, 12 at 100 BB.

## Short all-in (a raise of less than a full raise): who is asked to call the extra chips

Claim checked: in the 2026 engine, after a short all-in, players who already bet or called on the street are not offered the extra chips. **Confirmed for 2026, fixed in the 2027 branch.** Reproduced with `results/experiments/shortallin/short_allin_repro.py` (output `repro_output.txt`, requests `requests.json`), run as `PYTHONHASHSEED=0 .venv/bin/python results/experiments/shortallin/short_allin_repro.py`. A = first bettor, B = short all-in (case b: the caller), C = third seat.

| Case | 2026 engine (`engine/game.py`) | 2027 branch (`engine_2027/engine/game.py`) | Our bot (s9, ev8u) |
|---|---|---|---|
| (a) A bets 500, B all-in 700 | A is not asked. B's 200 sits in a layer only B can win and comes back to B at showdown. If A has chips, A is then asked alone on the turn and river (owed 0) with the pot at 1,400 | A asked, owed 200, `can_raise` false; pot 1,600, one layer | Arithmetic matches (uses `amount_owed` from the request). Lone-player turn: only free checks/bets, no loss |
| (b) A bets 500, B calls, C all-in 700 | Neither A nor B asked; C's 200 returns to C (layer eligible [C]); A and B play later streets with 2,000 in the pot of which 200 is C's | A then B asked, owed 200 each, `can_raise` false | Matches; pot on later streets overstated by 200 (pot figure includes the C-only layer) |
| (c) A bets 500, B all-in 700, C behind | C asked, owes 700, then the street ends: A is never asked for the 200; layer 200 is B and C only, A cannot win it | C asked, then A asked owing 200 | Matches. Seat A gets no request to answer in 2026 |
| (d) BB 100, two limpers, shove | d1 (short, 150 total = 50 over): BB asked owing 50, limpers never asked for their 50; top layer 100 is BB and shover only. d2 (250 total = 150 over, a full raise, control): everybody reopened | d1: limpers asked, owing 50, `can_raise` false. d2: same as 2026 | d1: s9 sends `raise 150` which the engine turns into the all-in the bot meant (`shortraise` flag off); ev8u sends `all_in`. No illegal reply |

### Engine reading (file:line, `engine/game.py` 2026)
- `apply_action` removes the actor from `_needs_to_act` (147), puts chips in (`_put_in`, 344-351, which raises `current_bet` to the shover's total at 350-351), then calls `_handle_aggression` (172, 180).
- `_handle_aggression` (244-256): refills `_needs_to_act` with all other active seats only if the raise is at least `_last_aggression_size` (249-255). Otherwise the `else` at 256 leaves the set as it was: seats that had already acted stay out; seats still to act stay in (case c: C is asked, A is not).
- The next actor is the first seat in `_needs_to_act` (`_next_actor`, 258-265); an empty set ends the street (267-271). The request reports `amount_owed = current_bet - bet_this_street` (557), so C is asked for 700 in (c).
- Unmatched chips are never refunded by an action. At showdown `_compute_side_pots` (480-511) builds layers from `total_invested`; the top layer has one eligible seat and is awarded to it (441-457, 'side' in the winners list). Folding out cannot lose it: the shover is all-in. Chips are conserved in every run (`_check_invariants`, 517-525; "conserved: True" in all 12 runs).
- Case (a) quirk: the engine does not run the board out when exactly one seat still has chips. `_advance_street` asks that seat each street (297-302; `_run_it_out` only if nobody is active, 298-299). Same quirk noted in `luck-adjusted-scoring.md`.
- Raise validation (402-408): a raise below the minimum is lifted to `current_bet + min_raise`; if that covers the stack it becomes an all-in. A deep stack therefore cannot make a short raise; only a short stack can.
- 2027 branch: `_handle_aggression` (272-292) has an extra `elif raise_size > 0` branch (287) that adds every active seat with `bet_this_street < current_bet` to `_needs_to_act`; `_can_raise` (294-) denies re-raising unless the bet has grown by a full raise since that seat acted (`_acted_at_bet`, set at 209); `_validate` (449) converts a barred raise to call/check; the request carries `can_raise` (627); `_advance_street` runs the board out when fewer than two seats have chips (345). Each case above ends in the standard-rules sequence.

### Our bot
- The bot uses the engine's `amount_owed`, `current_bet`, `min_raise_to` directly everywhere checked (`s9/legacy_base.py:1342`, `1679`, `1803`, `1882`, `2453`; `s9/eq_cal.py:205-206`; `s9/features.py:327`, `341`). No place found that assumes the earlier bettor may call the extra.
- The tracker's engine mirror (`s9/tracker.py:209`, `_aggr`) reopens only on a full raise in 2026 mode and adds the 2027 branch only when `v2` is set (set by request keys, 577). Replaying all 12 reproductions through it (`short_allin_tracker.py`, `tracker_output.txt`): actor, pot, current bet, min raise and amount owed agree with the engine at every request, `can_raise` too in 2027 mode; 12 of 12 streams match.
- `callable_pot` (`s9/legacy_base.py:1331-1334`, `2048-2050`, `2076`) removes only the part of OUR owed chips beyond our own stack. It does not remove a layer only the all-in opponent can win (cases a, b under 2026 rules), so pot odds and bet sizes on later streets see a pot 200 too large. Small, and it arises only after a short all-in.
- Bot replies to the engine's requests (`short_allin_bots.py`, 135 requests each; `bots_s9.txt`, `bots_ev8u.txt`): no illegal reply, no call with nothing owed, no check while owing, no reply that tries to pay chips it was not asked for. Repaired-but-harmless: s9 sends `raise 150` with a 150 stack where the minimum is 200 (d1; the engine makes it the all-in the bot meant; `shortraise=allin` would send `all_in`, `s9/features.py:129-145`), and `raise 250` with a 250 stack in d2 (both bots); ev8u sends `all_in` in d1. The bot is never asked as A in (a) or (c), nor as the limpers or A/B in (b) and (d1), under 2026, so there is nothing to answer there.

### Is there a gain or denied decision that standard rules would not give?
Yes, in the 2026 engine only. A short all-in denies every seat that already acted its option to call the extra chips, an option worth zero or more to it, while the shover's uncovered chips come back instead of being contestable. The shover gains what they lose (zero-sum, chips conserved). It cannot fold anyone out: the earlier bet stays matched. Several short all-ins that sum to a full raise also never reopen. The 2027 branch removes this.
