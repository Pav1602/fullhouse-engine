# Status

Updated 20 December 2026, 20:10. Paths are relative to `season2-handoff/`. Figures are big blinds won per 100 hands (BB/100) unless stated, with 95% intervals. Notes marked local are not in the public repository. "Strong" means two rival bots our own sub-agents wrote in about twenty minutes each.

## Bottom line

**(a) skantbot2 v1 is a few hours away and can be played now.** `ev8u` is the release candidate. `ev11` (the same bot hardened, plus the three-part rule) is in its final test, read blind until both halves finish. Reference half: done except the older-rivals unit (80 of 288). Candidate half: house, stand-in and format units done (1,680 / 576 / 720 matches, 0 errors after retry); second-generation 225 of 720, real season 1 bots 168 of 432, older rivals 115 of 288. Verdict expected about 02:00 (`python results/gate3/progress.py results/gate3/ev11 candidate`). To play it: `docs/season2/PLAY.md`.

**(b) v1 cannot win a field that holds a handful of strong bots**, and only one entry per team is allowed. In a stand-in tournament of 60 bots our bot finishes first 0.2% of the time with 10% of the field strong, against 17.7% for strong bot 2 (`results/experiments/exchange/rounds/rounds.md`, local). On identical seeds our bot makes +64.8 at weak tables and -19.5 at tables of five strong bots; strong bot 2 makes +48.0 and -0.8 (`results/experiments/entry4/entry4.md`, local). So v2 is one bot, judged by tournament place.

**(c) The trade between weak and strong tables sits in one part of the hand.** Crossing the two bots by part of the hand: one part of strong bot 2 with the rest ours beats our bot at both kinds of table (+5.0 [+0.3, +10.0] and +6.9 [+2.1, +11.7]); with that part held equal, the style of the other part is worth about +12 at strong tables and -22 at weak ones (`entry4.md`). Five switches for our whole style have failed on that trade. Two more ideas were closed this evening by readings fixed beforehand: learning within the match how opponents answer our own bets (the bets it would cancel earn money, and there are too few observations per opponent; `results/experiments/retro/betfold/BETFOLD.md`, local), and valuing the hands still to play when the stack is at risk (+6.3 [2.4, 10.5] at the weak table, but -14.2 at strong tables as a blind constant and still about -8 with a per-opponent gate; `results/experiments/retro/bustcost/BUSTCOST.md`, local). Running now: the style difference in that part split into six situations by single-hand replay, to find the situations that favour one style everywhere and to test whether a per-opponent count predicts the rest (E106; `results/experiments/retro/presit/`, local).

**(d) Last season's original documents were read in full and the disagreements traced** (176 conclusions listed with file and line; `results/experiments/retro/season1/`, local). Held up: last season's rule for facing all-ins (420 decisions against the real cards); its two arithmetic fixes; its principle of judging an opponent against its own history, which reappeared in today's data (E105). Did not hold: the old runner's self-compare test (two copies of one bot gave +694.8 on one table; the season 2 runner gives exactly 0.0 on 36 matches); the per-opponent profile in our base, which nothing has fed since the event (0 of 17 fields; reviving it whole is not surgical); half of last season's regression hands, which did not use the real cards. Last season's named hands are now a standing suite (29 pass, 7 fail, 5 skipped on both builds; local). One of three probe learners takes 12.7 [6.2, 19.2] from the candidate heads-up, through the spread of results and not through wrong decisions (`results/experiments/retro/probes/PROBES.md`, local).

**(e) Tooling now builds on last season's.** One human seat (`bots/human_cli`), one statistics module (`harness/stats.py`), one reply judge (`harness/judge.py`), and last season's commands run the real protocol (`sandbox/match.py --protocol official`, `harness.cli compare --protocol official`). A lean build of the candidate removes 644 lines with 0 of 10,405 stored replies changed (`results/experiments/retro/lean/`, local).

**(f) Footprint** (to be kept in every status from now on):

| Item | Size | Note |
|---|---|---|
| The bot | 9,460 lines (lean build 8,816) | one file, about 0.4 MB |
| Free disk | 511 GB (was 471 GB) | temp folders, package caches and 80 stopped or idle containers removed; two tests that leaked temp folders fixed |
| Sandbox container store | about 50 GB while the final test runs | drops to about 0.45 GB when the store is switched after the test (4 matches byte-identical on the new store) |
| Stored matches (`results/runs`) | 16 GB | 11 GB is on a delete list, waiting for a yes |
| Generated wrapper files | 0.26 GB, about 20,000 files | on a delete list; the tool that writes them gets fixed first |

## Verified

- Tests: `pytest tests/test_play.py tests/test_human_cli.py tests/test_tracker.py tests/test_reanchor.py` 15 pass; from the repository root `pytest tests/test_stats.py tests/test_judge.py` 53 pass and `pytest tests/test_front_door.py` 6 pass.
- Final test safety so far: 0 matches with an error after retry in every finished unit. The one decision over 1 second (1.028 s) was a stall of the machine: 4 replays took 0.037 to 0.050 s of processor time (`results/experiments/retro/slowdecision/SLOW.md`, local).
- First-attempt failures in the container units are infrastructure (containers removed by another run carrying the same label, the kernel's key quota, and my own clean-up of idle pools at 19:22), none our bot's. Each is retried once.

## Not verified

- The final test of `ev11` (running, blind).
- Whether 2027 entrants resemble our strong bots; the weight of strong tables rests on our simulation.
- The probe result at six-player tables (same size, interval includes zero at 12 seeds).
- That single-hand replays add up to whole-match differences (the cross by situation checks this).

## Waiting on Guneet

- The repository is public: keep the final build out of it, or make it private. Pav needs the bot file to play it: send it directly, or say it may be pushed.
- The organiser email (`docs/season2/organiser-email-draft.md`, local). Only you can send it.
- Delete lists: 11 GB of old match records and the generated wrappers (`results/experiments/retro/STORAGE.md`, local).

## Next step

Name v1 on the final test's verdict, then switch the container store and fix the pool code (unique labels, a cap below the key quota). Read the cross by situation and build v2's base from the parts shown free: the part of strong bot 2 that is better everywhere, the situations that favour one style everywhere, and a per-opponent read only where the styles trade.
