# Official engine notes (commit a80b26957db5, 24 May 2026)

M = sandbox/match.py, R = sandbox/runner.py, G = engine/game.py. Observed runs: `results/stage0/`.

## Messages sent to a bot
1. `{"type":"warmup"}` once per bot before hand 1 (M:185). Goes to `decide()` (R:103); reply discarded (M:187). skantbot8 answered `{"ok": true}` in 0.05 s.
2. `action_request` (built G:555-574): `type, hand_id, street, seat_to_act, pot, community_cards, current_bet, min_raise_to, amount_owed, can_check, your_cards, your_stack, your_bet_this_street, players[], action_log[]`. `match_action_log` is added by the runner (M:219-222).
   - `players[]` (G:63-73): `seat, bot_id, stack, state, is_folded, is_all_in, bet_this_street, hole_cards` (always null, even at showdown).
   - `action_log` (G:146, 337-338): this hand only; blinds first, then validated actions.
3. `hand_complete` (G:583-596) is never sent to bots: the loop ends at M:290. The old fork's broadcast does not exist here.

Real example (truncated; more in `results/stage0/match_skant8_samples.json`):
```json
{"type":"action_request","hand_id":"skant_h0002","street":"flop","seat_to_act":0,"pot":16672,
 "community_cards":["Th","6s","Ks"],"current_bet":0,"min_raise_to":100,"amount_owed":0,
 "can_check":true,"your_cards":["8c","Js"],"your_stack":3828,"your_bet_this_street":0,
 "players":[{"seat":0,"bot_id":"aggressor","stack":3828,"state":"active","is_folded":false,
   "is_all_in":false,"bet_this_street":0,"hole_cards":null}, "... 5 more"],
 "action_log":[{"seat":3,"action":"small_blind","amount":50}, "..."],
 "match_action_log":[{"hand_num":2,"seat":5,"bot_id":"skantbot8","action":"all_in","amount":null}, "..."]}
```

## match_action_log
- Cap: last 200 entries, M:44, sliced at M:221. Only attached to `action_request`.
- Entry `hand_num, seat, bot_id, action, amount` (M:298-304), appended after each reply, before validation.
- Values are the bot's RAW reply, not the validated action: an `all_in` entry has `amount` null unless the bot sent one (observed null); a `check` sent when facing a bet is logged as `check` though the engine records a call (G:397); a timeout/crash is logged as `fold` (R:116, 123). `raise` amount is unclamped (G:403-408).
- Blinds do NOT appear (only M:298 appends; blinds are only in per-hand `action_log`, G:337).
`seat` is the index in the hand's alive list (M:244, 250) and shifts after busts; `bot_id` is stable.

## Docker mode (M:116-134, `USE_DOCKER=true`)
```
docker run --rm -i --network none --memory 768m --memory-swap 768m --cpus 0.5 --read-only
  --no-new-privileges --user 1000:1000 --tmpfs /tmp:size=20m -v <bot_dir>:/bot:ro
  -e ACTION_TIMEOUT=2 -e BOT_PATH=/bot/bot.py -e BOT_DATA_DIR=/bot/data fullhouse-sandbox:latest
```
Defaults M:35-40. Image python:3.10-slim, `CMD python3 -u /runner.py` (sandbox/Dockerfile:17, 54). Untested here (no Docker).

## Timeouts
- Enforced inside runner.py, so identical in both modes: `decide()` on a daemon thread, `Event.wait` (R:48-71). Per call 2 s (`ACTION_TIMEOUT`, R:27, M:33), warmup 30 s (`WARMUP_TIMEOUT`, R:28, 100).
- On timeout the runner emits fold with error (R:116); the thread is not killed (R:66-67). Warmup failure is not penalised (R:95-98, 112-121).
- match.py has no wall-clock limit: `readline()` blocks (M:161), so a hung process hangs the match.
- Subprocess mode enforces time limits but not memory, CPU, network or filesystem.
- stderr is a PIPE never read (M:150): heavy stderr output could block a bot (inference, untested).

## Illegal actions and crashes
- Crash, timeout, bad JSON, missing `action`, load failure: runner replies `{"action":"fold","error":...}` (R:81, 92, 116, 123); the match.py wrapper does the same on EOF (M:170).
- `_validate` (G:383-413): unknown action name -> fold (G:391). `check` when owed -> call (G:397). `call` when free -> check (G:400). `raise` below minimum is raised to `current_bet+min_raise` (G:403-404); raise needing the whole stack becomes all_in (G:406). `all_in` uses full stack (G:411). Non-numeric amount -> 0 (G:387-389). Raises above stack are capped by `_put_in` (G:345).
- ANSWER to the free-check question: a crash or timeout is recorded as a FOLD even when `can_check` is true. `fold` is never converted to check; apply_action sets `is_folded` (G:150-152). Verified in `results/stage0/probes.txt`: BB with free option, `{"action":"fold","error":"timeout"}` -> event `fold`, player folded.

## Deck and seeding
- `PokerEngine(seed=...)`: `random.Random(seed).shuffle` (G:362-364); unseeded uses global `random.shuffle` (G:366).
- `run_match(seed=)` gives hand seed `seed*1000003 + hand_num` (M:249); CLI `--seed` (M:336). Same seed -> same decks in two matches. Verified: shark vs mathematician, seed 7, twice: identical; unseeded differs.
- Decks ignore bot identity, but who gets which cards depends on seat order and who is alive. Results repeat only if bots are deterministic: two skantbot8 matches with `--seed 1` differed (+14561, then -10000), so skantbot8 and/or aggressor use unseeded randomness. Matters for CRN.

## Seats, button, blinds, busts, pots
- Seat = index in the argument-order bot list filtered to stacks > 0 (M:244, G:103-106). `dealer` increments every hand, modulo alive count (M:251, 264); after a bust seats re-index and the button can skip or repeat.
- Blinds 50/100, stack 10,000, no antes (G:27-29). 6-max: SB = dealer+1, BB = dealer+2 (G:202, 207); UTG = after BB (G:218). Heads-up: dealer is SB and acts first preflop (G:200, 215); BB acts first postflop (G:230).
- Short blinds post what the stack allows (G:326-327). A short all-in does not reopen action (G:249-256).
- Busted bot: dropped from later hands (M:244); match ends with under 2 alive (M:245).
- Side pots from `total_invested` levels (G:480-511), folded players ineligible; odd chip to first winner (G:447-450).

## What match.py returns (M:273-283)
`run_match()` returns `match_id, bot_ids, seed, n_hands, duration_s, final_stacks, chip_delta, bot_errors, hands`. Each `hands[i]` is the engine `hand_complete` dict plus `hand_num` (M:259): `winners, showdown, revealed_cards, hand_strengths, action_log, events, final_stacks`. `events` (G:531-549) has blinds, every action with stacks, streets, showdown. Missing: hole cards of non-showdown players, and the deck. The CLI prints a table, or with `--json` a summary without `hands` (M:371-379).

## Ground truth check (S2/CLAUDE.md)
| Claim | Verdict | Evidence |
|---|---|---|
| 6 players, NLHE, 50/100, no antes, 10,000 | CONFIRMED | G:27-29 |
| Stacks carry over; busted bot dropped; score = stack - 10,000 | CONFIRMED | M:261-262, 244, 280 |
| 2 s per decision | CONFIRMED | R:27, M:33 |
| Half CPU, 768 MB | CONFIRMED (Docker only) | M:38-39 |
| Python 3.10 and the five library pins | CONFIRMED | sandbox/Dockerfile:17, 30-36 |
| Timeout, exception or illegal action is a fold | CONFIRMED (fold even if check is free) | R:116, 123; G:391 |
| bot.py up to 5 MB, data/ up to 200 MB | CONFIRMED | validator.py:38-40 |
| Banned modules and eval/exec | CONFIRMED (validator static check) | validator.py:56-63, 246 |
| No file writes, no network | Network blocked only in Docker (M:121); read-only FS in Docker (M:125); validator has no file-write rule that I found | |
| Bot gets action requests only, never hand results/showdowns/others' cards | CONFIRMED | M:290; `hole_cards` null G:72 |
| `match_action_log` last 200 with hand_num, seat, bot_id, action, amount | CONFIRMED | M:44, 298-304 |
| `{"type":"warmup"}` first, 30 s allowed | CONFIRMED | M:185, R:28 |
| skantbot8 learns only from hand_complete, never reads match_action_log | CONFIRMED (bots/skantbot8/bot.py:706; no `match_action_log` in file); official runner never sends hand_complete | M:290 |

