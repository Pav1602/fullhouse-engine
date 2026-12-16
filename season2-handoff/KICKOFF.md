# Kickoff

You are the lead on this project. Your compute is for thinking and coordinating: deciding, briefing, judging evidence and coming up with ideas. The reading, coding, running and generating go to sub-agents on Haiku and Sonnet, as the "How compute is spent" section of `CLAUDE.md` sets out. Have a cheap sub-agent read the files under "Read first" and brief you, then read `strategy.md` and `opponent-pool.md` yourself.

Work through the stages below without waiting for me between tasks. They are ordered by how sure the gain is, not by the calendar, so move as fast as the evidence allows. Rewrite `STATUS.md` at each gate and at the end of each session.

Stop and ask only if a gate fails twice, or before spending money, deleting data or pushing to a remote.

## Stage 0: make the bench tell the truth

**0.1 Find real data on this machine.** Search this repo, the home folder and the Windows side (`/mnt/c/Users/*/Downloads`, `Desktop`, `Documents`) for:
- match JSON files from the June 2026 event. They have top-level `match_id`, `status`, `bots` and `hands`; each hand has `hand_num`, `community_cards`, `action_log`, `revealed_cards` and `winners`;
- any skantbot decision logs (JSONL).

Report paths, counts, date range and which bots appear. If real match files exist, answer three things from them. Are bot IDs or names the same across matches? Does skantbot's play show any sign of depending on who it was facing? What are each opponent's rates: VPIP, PFR, 3-bet, fold to 3-bet, fold to c-bet, the bet sizes used, and the hands shown down by line? The parsers in github.com/TimoJanssen1/tumbleweed (`tools/read_logs/`) and github.com/txnujk09/fullhouse-poker-bot (`d1_analyze.py`) already read this format.

**0.2 Install the official engine.** Vendor github.com/uzlez/fullhouse-engine at a80b269 (`engine/`, `sandbox/`, reference bots). Move this repo's old copies under `legacy/`. Build the sandbox image the way the official `sandbox/match.py` runs it: python:3.10-slim, pinned libraries, half a core, 768 MB, no network, read-only.

**0.3 Contract test.** Write a recorder bot that saves every message it receives in a sandbox match. Derive a schema from it. Add a test that fails if any bot of ours reads a key outside that schema or depends on a message type other than `action_request` and `warmup`.

**0.4 State tracker.** A module that rebuilds, from `action_log`, `match_action_log` and `players` only: the street of every action, the pot before it, positions, who is still in, effective stacks, and who won each hand (from stack changes). Test it against the engine's own event log over at least 10,000 random hands with random bots. Zero mismatches. Cover the 200-entry cap, `all_in` entries that carry no amount, busted seats, heads-up blinds and side pots.

**0.5 Runner.** Paired design: same decks, all six seat rotations. The 2-second limit enforced. A fast in-process runner is allowed once a test shows identical decisions and results to the Docker sandbox on the same seeds over at least 200 matches.

**0.6 Pool, first version.** Follow `docs/season2/opponent-pool.md` section 1. Clone every real season 1 bot and every third-party pool listed there, unmodified, each in its own folder with its licence and source. Start `pool/registry.json`. For each bot record whether it runs in the sandbox, its time per decision on half a core, and its crash and timeout counts. Code-review the two bots not yet reviewed (Gunslinger and goku) in the same format as `finalist-bots-code-review.md`.

**0.7 Baseline and anchors.** Run skantbot8 exactly as submitted in the real sandbox, in 400-hand and 800-hand six-player matches. Report BB/100 with intervals, bust rate, and how many times each branch that depends on the opponent model fired (expected: zero). Then do the anchor check from `opponent-pool.md` section 5: under scenario A, skantbot8 should land near +4 BB/100 and goku near +7.6. Say how far off the pool is.

**Gate 0.** All tests green, tracker at zero mismatches, baseline and anchor tables written. Continue to Stage 1.

## Stage 1: the first real gains

A new bot in `bots/skantbot9/`. Each item sits behind a flag, has a counter that proves it fired, and is A/B-tested on the paired runner against the develop set, then confirmed on validate.

1. Skeleton: a budget manager that stops well inside 2 seconds on half a core; the tracker; the base strategy carried over from skantbot8's charts and equity engine; randomness seeded from something opponents cannot see.
2. A live opponent model built from `match_action_log`. Priors come from the real field statistics. Work out the table type first, then each seat. Pool the data from seats that show the same sizing signature.
3. Preflop by expected chips: steal, 3-bet and 4-bet decisions computed against each remaining player's estimated fold, call and re-raise rates.
4. Size probing: learn each opponent's fold-against-size response, as a fraction of the pot and of their stack, from small pots. Bluff just above a cut-off and bet for value just below it.
5. Bluff-raises, check-raises and floats where the model says folds are available. Stop paying off raises from bots whose raises are always value.
6. Seat value, first version: required equity for a stack-off of $(S + v_1)/(2S + v_2)$, with $v$ from hands left and estimated edge at this table. One parameter.
7. Signature table: opening size by position, 3-bet multiple and postflop bet fractions for every bot in the pool, with a classifier. Measure how many hands it takes to name each bot.

**Gate 1.** skantbot9 beats skantbot8 on the validate set with the interval clear of zero, is not worse on any scenario by more than the bar set beforehand, and every feature's counter is above zero. Write the table into `STATUS.md`, then look at the sealed set once and log it.

## Alongside, from day one: the pool

Run `docs/season2/opponent-pool.md` sections 2 to 6 as a standing workstream on sub-agents: virtual entrants, generations 0 to 2, designed populations, the scenario suite, the realism checks. Generation 0 has to pass the realism checks before later generations are trusted.

## After Gate 1

Stages 2 and 3 are in `docs/season2/strategy.md` section 7: the table-type and clone-pooled model, decisions computed against the model, the offline solver and the population-trained default, short-stack and deep-stack tables, the Mirror, twist drills, and the scouting pipeline. Write a short plan for Stage 2 into `STATUS.md` and carry on.