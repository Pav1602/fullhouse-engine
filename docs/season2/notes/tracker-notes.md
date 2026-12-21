# Tracker notes (`s9/tracker.py`)

## Design
- Input: one bot's `action_request` stream. `update()` never raises (sets `degraded`).
- `match_action_log` windows (200 entries) are aligned by longest overlap; only new entries are read.
- `_Sim` re-implements the engine's validate/put_in/aggression/street rules per hand, keyed on `bot_id`. Start stacks come from the previous hand, else from the request (stack plus chips already put in). Blinds come from `small_blind`/`big_blind` keys, else the blind entries of `action_log`; nothing assumes 50/100, 10,000 or 6 players (2 to 10 work).
- Every request is checked against the replay (pot, bets, stacks, flags, actor, can_raise); failures are `self_check_failures` and must be zero.

## Cannot be known from one bot's view
- Showdown payouts show only in the next request's stacks. With no request in the next hand and a stack possibly shorter than a blind (or hand 0 with no request), the hand is `ambiguous`; combined totals are still given. Example: observer folds, two players go all-in and one busts, next hand is a walk for the observer: who busted is unknown until a later request.
- Hands after the observer's last request (own bust, match end) are unobserved; the last hand's tail is `incomplete`.

## Test
`S2/.venv/bin/python -m pytest -s tests/test_tracker.py` (about 2 min). Official `run_match` in subprocess mode, `tests/helpers/chaos_bot.py` (garbage actions and amounts, exceptions); both engines.

Raw summary (this run, both engines, 4 matches in parallel, 114 s):
```
2026: matches=58 engine_hands=12083 observer_hand_views=64933 complete=34376
      MISMATCHES: (none)  ambiguous actions 0.064% (22), results incl. actions 0.186%
      update mean=0.171 ms p99=1.065 ms worst=199 ms (GC pause)
2027: matches=56 engine_hands=10022 observer_hand_views=65513 complete=28107
      MISMATCHES: (none)  ambiguous actions 0.117% (33), results incl. actions 0.302%
      update mean=0.164 ms p99=0.884 ms worst=68 ms (GC pause)
22 passed (tests/test_tracker.py + tests/test_contract.py)
```
Ambiguous causes: unknown stacks after an unresolved showdown (next hand has no request and a stack may be shorter than a blind) and hand 0 with no request.

## 2027 engine
One code path; the engine is detected from the messages (`can_raise`, `small_blind` or `big_blind` present), read with `.get`/`in`, never by subscript. Run: same pytest command (2027 matches use `engine_2027/` with blinds 5/10 to 100/200, stacks 180 to 20000, 2 to 10 players; 56 matches, 10,022 hands).
Causes of the 39 selfcheck, 7 action_street, 7 free_check_fold, 7 to_call failures of the first 2027 run:
- Short all-in re-owing (`_handle_aggression`, game.py:287-302): a short all-in now puts earlier actors who owe more back in `needs_to_act` (they may call or fold, not re-raise). Example m21 hand 21: BB b4 (250) shoots all-in 250 over b0's raise to 200; b0 must act again (fold, preflop). The 2026 rules ended the street, so the fold landed on the flop with to_call 0 (a false free fold). Example m15 hand 4: b0 all-in 150 over b3's call of 100; b3 must call 50 more.
- Also handled: `current_bet` is the nominal big blind when the BB posts short; blinds that leave no decision (run-out with no request, hands with zero log entries, detected from hand-number gaps); `can_raise` false converts raise or all-in (checked against each request's `can_raise`); the log holds the applied action, so raw replies are unknown (`raw_mismatch` is None); all-in amounts are known even with unknown stacks.
Not reconstructible in 2027: raw replies (a raise turned into a call looks like a call), and hands with zero actions are visible only as a gap in hand numbers (a lost window makes them ambiguous).
