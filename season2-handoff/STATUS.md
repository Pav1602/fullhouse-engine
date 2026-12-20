# Status

Updated 20 December 2026, 23:20. Paths are relative to `season2-handoff/`. Figures are big blinds won per 100 hands (BB/100) unless stated, with 95% intervals. Notes marked local are not in the public repository. "Strong" means two rival bots our own sub-agents wrote in about twenty minutes each.

## Bottom line

**(a) skantbot2 v1 is named: it is the build `ev11`** (sha256 `3e6e8de231de4b12`, 9,460 lines). It passed the final test against the earlier release candidate `ev8u` at 23:03. To play it: `.venv/bin/python tools/play.py` (`docs/season2/PLAY.md`).

| Final test, `ev11` minus `ev8u` | Difference | Bar |
|---|---|---|
| Weak and real fields (house 1,680 matches, stand-ins 576, real season 1 bots 432) | +2.3 [+0.8, +3.8] | pass |
| Validation rivals (288) | +0.7 [-3.6, +5.0] | pass |
| Held-back generated rivals (720) | +0.7 [-2.5, +4.0] | pass |
| Weighted total | +1.9 [+0.5, +3.4] | pass |
| Other formats (720) / endgame (480) | +3.3 [+1.4, +5.3] / +7.1 [+3.7, +10.5] | pass |
| Safety, 1,440 container matches | 0 errors or time-outs; slowest decision 0.875 s; memory 59 MB; 0 hands with the second bot switched off | pass, see below |

Re-run: `python results/gate3/analyze.py results/gate3/ev11 --weights results/gate3/weights_gate.json` (4,896 pairs, 0 dropped; report in `results/gate3/ev11/report.md`, local). The gain is small: v1 is a slightly better `ev8u`. Worst table: one of the eight validation-rival tables, -7.4 [-14.3, -0.8] on 6 seeds. Two bars rest on readings written after safety and firing counts were seen and before any chip result (`docs/season2/gate3-plan.md`, local, lines 22-23): the script marks the safety row FAIL because the bot sent `call` with nothing owed 32 times (`ev8u`: 31), which the engine plays as a check (`engine/game.py:398-399`), never a fold; and one of the three parts of the new rule did not fire against the house bots (the rule as a whole changed 3.6 decisions per match). The next build sends `check`.

**(b) v1 is a six-player farming bot with known holes, and the opponent pool did not cover enough kinds of play to show them.** Three findings from this evening, details local:
- An agent playing by hand found in 25 hands a hole that thousands of bot matches had missed, because no opponent in the day-to-day tables plays that way (`results/experiments/retro/playsession/SESSION.md`).
- Two red-team bots, written in about 12 minutes each with match access only, reported large heads-up wins over both builds on their own seeds. My re-run on 40 fresh seeds (6901-6940, both seat orders) shows a smaller edge: `ev11` went broke in 48 of 80 matches against one and 43 of 80 against the other (`results/experiments/pool2/redteam/R3_check/`). At six-player tables both red-team bots went broke in 9 of 12 matches and v1 won.
- v1 cannot win a field that holds a handful of strong bots: first place 0.2% of the time in a stand-in tournament with 10% strong, against 17.7% for strong bot 2 (`results/experiments/exchange/rounds/rounds.md`).

**(c) The pool is being rebuilt around coverage of behaviour, not head count.** It held 287 bots (233 for development), but day-to-day work seated a handful of our own stand-ins, coverage was measured by frequencies only (no bet sizes, no lines across streets), and nothing was written to beat our bot. Started at 22:55, all running unless marked:
- A coverage map of every development opponent on about 30 behaviours, with the empty cells listed (`results/experiments/pool2/coverage/`).
- Reading 25, done: 54 behaviour types from public bots, other contests, language-model play and human play, each with a rule that can be scripted (`docs/season2/notes/reading-25-field-behaviours.md`, local). No season 2 rules or kit yet.
- The 54 types as runnable opponents, two variants each (one to develop on, one held back), each proved to show its habit, then our bot marked against all of them (`results/experiments/pool2/catalogue/`).
- A habit grid: about 240 combinations of simple habits against our bot, the worst 25 confirmed (`results/experiments/pool2/habits/`).
- Five red-team authors (two sealed, numbers only) and six AI play sessions in set styles (`results/experiments/pool2/redteam*/`, `play/`).
- A best-response probe: how much a competent opponent can take from the bot, with no need for the right opponent in the pool (idea E76, queued since the first week; `tools/lbr.py` when it lands).

**(d) Closed this evening by readings fixed beforehand:** correcting a wrong belief about seat order (wrong on a fifth of decisions at six-player tables, but the fix alone moved +0.33 [-0.29, +0.90]; `results/experiments/retro/position/POSITION.md`, local); learning how opponents answer our own bets; valuing the hands still to play when the stack is at risk. One fix passed its replay test and is in a full-match test now (E100, combined +11.8 [+3.7, +20.7] by replay; `results/experiments/revive_profile/REVIVE.md`, local).

**(e) Tooling builds on last season's.** One human seat, one statistics module (`harness/stats.py`), one reply judge (`harness/judge.py`); last season's commands run the real protocol and this season's pools (`harness.cli compare --protocol official --pool develop --seed-start K`); old play scripts and the duplicate queue folder retired. In hand: one validator, one builder. Prepared, not yet run: moving 369 finished one-off scripts and outputs out of the repository root (`../archive_plan/`, local).

**(f) Footprint**

| Item | Size | Note |
|---|---|---|
| The bot | 9,460 lines (lean build 8,816) | one file, about 0.4 MB |
| Free disk | 725 GB (was 471 GB this afternoon) | |
| Sandbox container store | 3.0 GB (was about 50 GB during the final test) | drops to about 0.45 GB when the store is switched |
| Stored matches (`results/runs`) | 6.1 GB (was 16 GB) | 251 old runs deleted, list in `results/experiments/retro/DELETED.md` (local) |
| Tonight's pool work | 22 MB | workers are capped at 150 to 300 MB each |

## Verified

- Final test: both arms complete, every unit at its expected count, frozen checksums unchanged (`sha256sum results/experiments/ev3/frozen/ev11/bot.py`).
- Every flagged reply of our bot in the container matches is a `call` with nothing owed (31 and 32; counted from `results/gate3/ev11/*/records_g3_*.jsonl`).
- Outside checks: both season 2 validators, the contract check and the banned-name scan pass on the release file; the logging twin had 0 hands switched off in 120 matches (`results/gate3/ev11/outside/outside_checks.md`, local).
- Tests: `pytest tests/test_play.py` 5 pass; from the repository root `pytest tests/test_front_door.py tests/test_stats.py tests/test_judge.py` 63 pass.

## Not verified

- The red-team bots' own figures (their seeds; my fresh-seed re-run is smaller, and one of the two edges is within noise).
- Whether the three kinds of hole share one cause. If they do, one fix at the shared calculation must close all three.
- Whether 2027 entrants resemble our strong bots or our red-team bots.
- The release file contains one `import os` (it sets thread limits before the numeric library loads). The season 2 validators accept it; last season's older validator rejects it. A twin without it exists.

## Waiting on Guneet

- The repository is public: keep the final build out of it, or make it private. Pav needs the bot file to play it: send it directly, or say it may be pushed.
- The organiser email (`docs/season2/organiser-email-draft.md`, local). Only you can send it.

## Next step

Read the coverage map, the habit grid, the catalogue table and the best-response probe as they land; add every bot that beats us to the development pool and keep the held-back half sealed. Write v2's test plan with a heads-up leg, a wide-field leg and a best-response row before any validation bot is seated. Then build v2 from the pieces already shown: the range fix if its full-match test holds, the part of strong bot 2 that is better everywhere, and one fix at the shared calculation for the holes.
