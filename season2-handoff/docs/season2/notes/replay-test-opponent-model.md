# Replay test: did skantbot8's opponent model run in the real event?

Verdict: **No. On every real decision we can test, the bot behaved exactly as if it never received `hand_complete`.** Replay A (no `hand_complete`) reproduces 2841 of 2841 real decisions, action and amount. Replay B (old-harness `hand_complete` after every hand) reproduces about 2700. Where A and B disagree (about 140 decisions), reality matches A every time. Confidence: high for these 25 matches; the limits are below.

## Setup
- Bot: `bots/skantbot8/bot.py` at commit `03c3db6` (29 May 2026, last change before the 2–3 June matches). The working tree is identical. Copy: `tools/replay_s1/bot_03c3db6.py`.
- Real files: 61 unique complete match ids across `q1 results/{iveybot,recent_matches,skantbot8/skantbot8}` (the inventory said 45; 11 of the 61 are "complete" with 0 hands). 27 bot-matches include IveyBot or skantbot8; 25 have a comparable decision.
- Message format: official `sandbox/match.py` @ a80b269 (vendored). Action requests carry `match_action_log`, capped at 200. The only broadcast is `warmup`. The old harness (`sandbox/match.py:_play_hand`) adds `hand_complete`.

## Method
1. `recon.py` drives the official `PokerEngine` (engine files are byte-identical to the old repo's) with the recorded actions. Board and known hole cards are injected. The engine builds every request field itself: pot, `players[]`, `min_raise_to`, `action_log` and the rest. The alive-player order (original seat, busted bots dropped) and the dealer (read from the small-blind seat) come from the file.
2. Validation against the files: seats, blinds, normalised actions, pot and winners agree in every kept hand. The stack chain reproduces each bot's `final_stack` in every fully kept match. In 4 matches the tail is truncated or unreliable (empty winners, seat mismatch, no SB). Hands from the first bad hand on were dropped: 30e9137e from hand 700, 50cd0a56 entirely, 930320fa and ed36423c have no decisions of ours.
3. Our cards are known only when we reached showdown: **2841 of 17889** of our decisions (16%, showdown hands only, so a biased sample). Only these are compared.
4. `hand_id` = `<match_id>_h%04d`, as in official `match.py`. My first choice, not fitted; control below.
5. A: fresh bot module per bot per match, `warmup`, then every comparable request, never `hand_complete`. B: same requests, plus `hand_complete` (engine events, `final_stacks` from the file) to the bot after every hand, as the old harness did.
6. Comparison is on the engine-normalised action (so `call` with nothing owed is `check`, and an oversize raise is `all_in`) against the file's recorded action and amount.
7. Unknown-card hands are skipped, because the bot is stateless across `decide()` calls apart from `OPPONENTS`/`PROCESSED_HANDS`, and only `hand_complete` writes those. `hand_complete` does not depend on our decisions or cards. Control: calling the bot on those hands too (placeholder cards) leaves all 2841 results identical (True).

## Results (`PYTHONHASHSEED=0`)
| | compared | exact (action+amount) | action-only | action differs |
|---|---|---|---|---|
| A: never updated | 2841 | **2841 (100.00%)** | 0 | 0 |
| B: old harness | 2841 | 2702 (95.11%) | 130 | 9 |

- Per bot, A exact: IveyBot 1533/1533 (14 matches), skantbot8 1308/1308 (13 matches); 699 hands.
- A mismatches by cause: none. B mismatches: 130 same action with a different raise size, plus 6 real-check/B-raise and 3 real-raise/B-check. All are flop, turn or river; none are preflop.
- **A and B disagree on 139 decisions** (18 matches, 89 hands; flop 75, turn 61, river 3). In all 139, A equals reality and B does not. Full list: `$OUT/main_analysis.txt`. Typical: real `raise 224`, A `224`, B `225`; real `check`, A `check`, B `raise 112`.
- Opponent-model state after each match: A has 0 profiles; B has 6.

## Controls and checks
- **Determinism:** two runs with `PYTHONHASHSEED=0` give identical decisions (True). A is exact under every hash seed 0–5. B is not hash-seed-stable: exact 2698–2702, A≠B 139–143 (seeds 0–5), and A matches reality in every A≠B case for all seeds. Cause probably set/dict ordering over bot ids; unconfirmed.
- **hand_id / RNG:** 265 decisions depend on the hand-id RNG, and A matches all 265. With wrong id formats (`match-<id>_h%04d`, `<id>_h%d`, `<id>_%d`) A falls to 90.1%, 90.6% and 90.5%. So the id format and seat numbering are confirmed, and this is not a trivial pass.
- **Speed:** `decide()` max 13 ms, so no timeout path (budget 1.6 s) is involved.
- **Own error caught:** my first run showed A at 97.5% because the first preflop request still held random engine cards (`start_hand()` builds its state before injection). Fixed; all numbers above are post-fix.

## Limits
- This shows the model's state never changed in the real event. It cannot tell whether `hand_complete` was never sent or was sent in a form the bot ignored. The result is the same either way: **the opponent model never ran.**
- Only showdown hands (16% of decisions) are compared; early-fold hands are covered only by the statelessness argument in Method step 7.
- `match_action_log` is rebuilt from normalised file actions, not the bots' raw returns. The bot never reads that key (grep: no hit).
- Real request fields are assumed equal to the official engine's `_build_state`; 2841/2841 supports this.
- Incidental finding: `update_opponents_from_log` reads `ev.get("revealed_cards")` (`bot.py:730`) but the engine's showdown event uses the key `revealed`. So `showdown_ranks` was never populated even on the old harness.

## Regenerate
```
cd season2-handoff
OUT=/tmp/replay_s1_out tools/replay_s1/run_all.sh        # about 6 min; prints every number above
# pieces: recon.py, replay.py --bot bot_03c3db6.py --out X.json [--rng-probe|--hand-id-fmt H2|--call-unknown], analyze.py X.json
```
