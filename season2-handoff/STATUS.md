# Status

Updated 21 December 2026, 06:10. Paths are relative to `season2-handoff/`. Figures are big blinds won per 100 hands (BB/100) unless stated, with 95% intervals. Notes marked local are not in the public repository. "Strong" means two rival bots our own sub-agents wrote in about twenty minutes each. "Went broke" means the bot lost its whole stack in that match. A "shadow value" is a change priced on stored decisions with the real cards, in hindsight; it is not a match result.

## Bottom line

**(a) skantbot2 v1 is unchanged: the build `ev11`** (sha256 `3e6e8de231de4b12`, 9,460 lines; final test passed 20 December 23:03). To play it: `.venv/bin/python tools/play.py` (`docs/season2/PLAY.md`).

**(b) The base of v2 stays the crossed build `ev12a`** (our code plays one part of the hand, a second bot of ours the rest; sha256 `b8e47c408e856c89`, 9,476 lines), **and we now know why it loses its stack.** Crossed build minus v1, same decks:

| Where | Result | Source |
|---|---|---|
| Real-code line-ups, while both builds are in the match | +4.87 [+0.60, +9.14] | 480 paired container matches, `results/experiments/base2/bust/BUST.md` (local) |
| The same matches, hands after the crossed build is out | -9.19 [-12.07, -6.32]; total -1.80 [-8.86, +5.19] | same |
| Went broke, those matches | 123 against 93; level in one part of the hand (36 against 35), so the whole excess is in the other, in one class of decision (35 against 10) | same; hand ids local |
| Strong six-player tables | +6.9 [+2.1, +11.7] | four-entry study |
| Heads-up, red team round 2 (aimed at the crossed build) | went broke in 60, 46, 44 of 80 against 65, 52, 68; the sealed author reports 61 of 80 on its own seeds | seeds 12801-12840; `SEALED_LOG.md` |
| Habit grid, 29 confirmed habits | v1 has six holes; the crossed build closes its two worst, shares three, has four of its own | seeds 5505-5536 |
| Last season's bust-hand battery | v1 fails 7 of 41, the crossed build 15 | `tests/test_season1_bust_hands.py` (local) |

Hand for hand the crossed build is the better player and it gives the gain back by going broke. The cause is two starting values in the second bot that were guesses: how opponents answer one kind of action (its estimate was twice what happened, and thirteen times for one sub-class), and what the rest of a match is worth (it priced going broke at about a ninth of the true value in 44 of 53 deciding hands; with the true value its choice changes in 65% of them). Its reading of its own hand is close on these tables (0.30 against 0.36 true over 3,995 decisions). Restoring the one situation the new file had dropped (`ev12b`) met neither of its readings.

**(c) Three repairs are in work, each a measurement, not a tuned number. None has a match result yet.**
1. In our own code: the largest loss class of the reply trace, traced to file and line (local). Shadow value: +21.5 [+12.3, +36.5] and +17.0 [+14.7, +20.3] at the two strong tables, level at the honest weak fields (+0.5, +0.4); reading met. It is now a flag on the builder, being measured in about 1,800 matches on fresh seeds and by fork replays (`tools/forkhand.py`).
2. The two guessed starting values: being measured on 78 container matches between 154 real-code development bots (every action and card kept), then priced in shadow. Readings fixed: drop the deciding action in at least half of the 35 busts, cost no more than 0.5 anywhere else.
3. Read the table, not the player (E118): pooled counts over all five opponents, to set every starting value by kind of table. Reading fixed: the kind of table told by hand 40 with balanced accuracy 0.85.

**(d) Closed tonight by readings fixed beforehand.** The per-opponent read of what a bet means (E116): its ceiling is real (+34.8 heads-up, +4.8 at strong tables, shadow), but four sources for its number failed (our own showdowns, a style prior, a fixed rule from the action log, a single belief for both replies). The cause is common to all four: no per-opponent count arrives inside 400 hands. Also closed: a range that widens with frequency (second failure), and `ev12b`.

**(e) The pool.** 154 of the 233 real-code development bots run in the container; three Swiss rounds between them (78 matches) finished with no bot error or time-out. Alone they sit near 49.7% of last season's real field; with the catalogue and seated pools 70.6% [63.6, 77.6], so the uncovered share falls from 36% to about 29%. A census with cards known says last season's field mostly bets honestly, the top 64 sit between our strong rivals and the house bots, and our red team and rivals are looser than the field. Six line-ups drawn from the Swiss are running now with v1 and the crossed build (finish about 08:45).

**(f) Tooling and footprint.** One bot file, about 0.5 MB. Free disk 718 GB; experiment data 16 GB after about 4 GB of raw logs of closed studies was deleted tonight; stored matches 6.1 GB; container store 15 GB while runs are active. The builder option for the crossed build is folded into the one builder (local). Still to fold: the run loader, two bench patches, the container store switch, the two habit engines, and `season2-handoff/` into the root after v2.

## Verified

- Bust trace: 328 container re-runs equal the stored matches hand for hand except two tables that do not repeat (left out); 69 of 69 decision-twin re-runs reproduce.
- Trace of our own code: 240 of 240 matches identical to the stored records; the logging twin identical to the upload on 6 of 6.
- A worker's report on three season 1 anchor decisions of the crossed build was checked hand by hand with eval7: two are real, the third was not a true equity (`results/experiments/retro/bustlog/anchors_ev12a/ANCHORS.md`, local).
- Red-team figures are my own re-runs on fresh seeds, except the sealed author's, which are its own.
- Tests: the season 2 suite ran 530 passed, 8 failed; 7 were known weaknesses of an older build on last season's bust hands and are now listed per build as expected failures (re-run: 0 failed for four builds); the eighth is below.

## Not verified

- That any of the three repairs gains chips in real matches. Everything in (c) is a shadow value or a count on stored decisions.
- Container determinism under load: `tests/test_runner.py::test_container_mode_acceptance` failed once tonight while two workers shared the container. It is re-run when the container is free; the line-up runs now under way report time-outs per bot.
- The crossed build against v1 on line-ups drawn from the real-code Swiss (running).
- Whether 2027 entrants resemble last season's field. No season 2 rules or kit yet.

## Waiting on Guneet

- The repository is public: keep the final build out of it, or make it private. Pav needs the bot file to play it: send it directly, or say it may be pushed.
- The organiser email (`docs/season2/organiser-email-draft.md`, local). Only you can send it.

## Next step

Read the three pending results against their readings. Build one v2 candidate: the base plus each repair that passes, each behind a flag. Measure it by fork replays in-process and in the container on the real-code line-ups, by matches lost and chips, against v1. Write v2's test plan before any validation or held-back bot is seated. Then red team round 3.
