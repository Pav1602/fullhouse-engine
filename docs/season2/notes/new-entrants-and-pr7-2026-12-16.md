# New entrant repositories and mbatv PR 7 (16 Dec 2026)

Nothing was run. Clones: `pool/src/<owner>__<repo>/`. "Computed" = my own parse of range strings, share of combos.

## Part 1. Entrant repositories

| Repo | HEAD | Licence | Bot files |
|---|---|---|---|
| noaRoblesLevy/fullhouse-poker-bot | 4f938e3 (7 Dec) | none | none (no `decide`) |
| aurelien-blanquet/Hackathon-Fullhouse | 49298d4 (13 Dec) | none | `bots/v2/bot.py` (best), `bots/v1`, `bots/v0` |
| alikilic1631/...GrandSlam- | 5e2453c (15 Nov) | none | `submission/bot.py` (v15.6), `final_submission.zip` (v15.12b), `fullhouse-engine/bots/v15_*` |
| valarccc/fullhouse-local-play | b4bc6cd (11 Oct) | MIT (root) | `fullhouse-bot-source.zip`, extracted to `pool/src/valarccc__zip_extracted/` |

**noaRoblesLevy.** No bot, only cards, evaluator and an adapter (`pokerbot/adapter.py`). README:7: "The 2027 format has not been announced yet and the organisers have said it will change." 

**valarccc.** The zip's `bot/`, `bots/`, `data/`, `engine_vendored/` are byte-identical to advitrocks9 e504793 (in the pool). New: `local_play/` web UI. The bot is a Deep CFR net with five actions: fold, call, raise 0.5x or 1.0x pot-after-call, all-in (`bot/bot.py:35, 410-430`).
- Open frequencies are in the weights. At 12 BB or less (273) a chart takes over: first in 12.4% to 41.8% of hands by seat (294-304). All-in is legal only if SPR < 4 (`bot/features.py:770,802`).
- No `match_action_log` use (no hit in `bot/`, `local_play/`); `BIG_BLIND = 100` hard-coded (bot.py:26-28). README:30: 15th in the 2026 final. Chips: it never adapts.

**aurelien v2** (`bots/v2/bot.py`) is an expected-value bot, not charts.
- Preflop: Monte Carlo (400 samples) over opponent ranges picks the raise. First-in sizes (2.5, 3, 4) BB plus one BB per limper (892); facing a raise 3x or 4x the bet (894); at 12 BB or less raise means all-in (62, 904). ROADMAP.md:70: top-30% hands raised first-in UTG 38%, CO 66%, BTN 90%.
- Re-raise, steals, squeeze: no rule. It models a re-raise as 3x and picks call or fold on average (994); fold equity against a measured folder drives steals and light 3-bets (915-1016).
- Reads `match_action_log` (1110; `_learn_from_log` 659-706, deduped). Per opponent: fold/call/raise counts by situation, a fitted call multiplier, a neural encoder over the last 96 actions (77); these set fold and re-raise odds and ranges, so they change actions.
- Own result: v2 vs v1, 18,000 paired matches: -1.5 +- 5.2 bb/match (ROADMAP.md:62).
- 2027: `SB, BB = 50, 100` (64) and 400 hands (49) hard-coded. `chipzen/bot.py` adapts v2 to another platform (rising blinds, antes; rescales the big blind to 100).
- Chips: it overrates big flop and turn calls by 15-20 bb (benchmark.md:102); other blinds or depths break its units.

**alikilic GrandSlam** (read `fullhouse-engine/bots/v15_12b/bot.py`; v15.6 is a subset). Which zip was uploaded is unclear (FINAL_SUBMISSION_README.md says v15.6; README.md says v15.12b).
- Opens (195-201, computed): UTG 12.8%, HJ 17.0%, CO 24.6%, BTN 37.0%, SB 30.3%, BB iso 13.0%; size 2.5 BB plus one per limper (449-451).
- Versus an open: 3-bet 2.6-4.7%, flat 1.8-10.7%. Versus a CO/BTN/SB steal: BB 3-bets 4.7%, calls 34.4%; SB 5.9% and 7.8% (219-226). 3-bet 3x in position, 4x out (454-456).
- Versus a 3-bet of its open (228-238, 509-520, computed): 4-bets 9% of its opening range (6% SB), calls 7-22%, folds 69-87%.
- Light 3-bets: only A5s, A4s, K5s. No squeeze (`grep -i squeeze`: none). With a fold-to-bet read above 0.6 it adds opens (569-577).
- 15 BB or less (146, 239-246): first-in jams 8.3% (UTG) to 31.2% (SB); versus a raise 6.5%.
- Postflop (960-1064): strong hands bet about 85%, medium 35%, air 18% out of position. Facing a bet, medium pairs fold 38-82% as pressure rises; air folds 100% from pressure 2.
- `match_action_log`: read, deduped (1255-1269). Tracks aggression, shove rate, fold-to-bet, bluff rate; blend at most 0.30 after 10 actions (1150-1151). Nothing for 2027: `HANDS_PER_MATCH = 400` (130), `10000.0` (1168).
- **Real data**: `prevmatches/` has 46 match files from the 2026 portal, 22,045 hands (35 Qualifier II), with action logs, showdown cards and winners. `pool/README.md` says the pool had none; this is the first.
- Chips: it folds 69-87% of opens to a 3-bet, folds medium pairs to a raise or overbet, and adapts weakly.

## What the December repositories suggest

noaRoblesLevy plans an adapter with nothing hard-coded, but has no bot. aurelien builds what the organisers hint at: reading each opponent from `match_action_log` in the match, tested on paired matches against 72 public 2026 bots; its neural and simple opponent models tie. Last season's public bots mostly used fixed charts or a net that never reads opponents; this is more opponent-centred and better measured, yet it hard-codes 2026 constants and does nothing on depth or table size.

## Part 2. mbatv/fullhouse-engine PR 7

Open since 2026-11-20; base `main` a80b269; head `hdccode/fullhouse-engine` branch `fix/engine-2027-correctness`, commit `15d3d8052643f26ddf1ea2ee842856919321b183` (first `ff5a16d`). 9 files. No comments or reviews.

**Same as `engine_2027/`?** Yes. `diff -r` of a checkout of 15d3d80 against `engine_2027/` shows no file differences (only local `tests/__pycache__`). Our `pool/src/organisers__fullhouse-engine` branch is also 15d3d80. `engine_2027/` has no `.git`; the match is by content.

**Table sizes and depths.** PR body: "adds the per-table configuration the 2027 NLHE track needs (6/8/10-max, 25/50/100 BB)." In code: `PokerEngine(small_blind, big_blind, starting_stack)`, defaults 50, 100, 10,000 (`engine/game.py:29-31`); `MAX_PLAYERS` 9 to 10 (32); `--small-blind`, `--big-blind`, `--stack` (`sandbox/match.py:433-435`, "default 10000 = 100 BB at 50/100"). Table size is not a setting: it is the bot count, 2 to 10; Swiss `table_size` stays 6. No 25, 50 or 100 BB preset exists, and the PR does not say whether blinds or stacks change (either would work). "Not in this PR": AoF, Crazy Pineapple, per-hand stack reset ("wait on the 2027 scoring decisions"). Stacks still carry over.

**Changes a bot can notice** (more in `organiser-protocol-and-engine-2027.md`):

| Area | Change |
|---|---|
| Request | new `can_raise`, `small_blind`, `big_blind` (game.py:627-629) |
| Legal actions | raise or all-in while `can_raise` is false is applied as a call (449) |
| Short all-in | earlier actors must call or fold; re-raise only if the bet grew a full raise since they acted |
| Blind all-ins | players all-in from blinds not asked; a lone active player not asked to bet; board runs out |
| Min raise, short BB, odd chips | min raise unchanged; full BB still owed; odd chip to first winner left of the button |
| `match_action_log` | applied action recorded (match.py:388-399); still 200 entries (64) |
| Limits | 2 s, 30 s warmup (35-36); host kill after +1 s (41); 768 MB, 0.5 CPU unchanged; threads pinned to 1; pids limit |
| Runner | `print` cannot corrupt the stream; during a timed-out `decide()` new requests are folded |

**Who, and merge intent.** Author `hdccode`: a personal account (created 2026-02-16, no bio, association "NONE" to mbatv); commits carry a "Co-Authored-By: Claude Opus 5.5" trailer. `hdccode` also owns `fullhouse-research-03`, which our pool stores as `organisers__fullhouse-research-03`. Nothing shows organisers wrote the PR or will merge it: no reply in 26 days; `main` is still a80b269. Read `organisers__*` and the title of `organiser-protocol-and-engine-2027.md` as "hdccode".
