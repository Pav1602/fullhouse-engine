# Status

Updated 21 December 2026, 03:10. Paths are relative to `season2-handoff/`. Figures are big blinds won per 100 hands (BB/100) unless stated, with 95% intervals. Notes marked local are not in the public repository. "Strong" means two rival bots our own sub-agents wrote in about twenty minutes each. "Went broke" means the bot lost its whole stack in that match.

## Bottom line

**(a) skantbot2 v1 is unchanged: the build `ev11`** (sha256 `3e6e8de231de4b12`, 9,460 lines; final test passed 20 December 23:03). To play it: `.venv/bin/python tools/play.py` (`docs/season2/PLAY.md`).

**(b) The base of v2 is decided: the crossed build**, in which our code plays one part of the hand and strong bot 2's code the rest. As one uploadable file it is `ev12a` (sha256 `b8e47c408e856c89`, 9,476 lines; `results/experiments/base2/BASE2.md`, local). Crossed build minus v1, same decks:

| Where | Result | Source |
|---|---|---|
| Real season 1 bots, container, 5 line-ups | +0.35 [-8.4, +8.8]; the three real-entrant line-ups alone -5.2 [-13.4, +2.8] | 768 matches, seeds 5901-5916 |
| Census fields (stand-ins), real and top-64 proportions | +1.5 [-6.5, +9.9] and +1.2 [-14.3, +15.3] | seeds 6201-6320 |
| Strong six-player tables | +6.9 [+2.1, +11.7] | four-entry study |
| Heads-up, 12 closest catalogue types | lost 172 of 840 matches against 283 | seeds 5601-5606, 5671-5699 |
| Heads-up, red team round 1 (aimed at v1) | went broke in 33, 22, 29 of 60 against 51, 27, 29 | seeds 6951-6980 |
| Heads-up, red team round 2 (aimed at the crossed build) | went broke in 60, 46, 44 of 80 against 65, 52, 68 (strong bot 2 whole: 48, 25, 34) | seeds 12801-12840 |
| Safety in the container | 0 errors or time-outs, slowest decision 202 ms, memory 67 MB | same 768 matches |

It is level with v1 on weak and real fields within noise, ahead at strong tables and sounder heads-up, and the calculation that two seasons of patches did not repair is about 700 lines in it against about 9,000 in our own code. Cautions: it goes broke more often than v1 on the real-entrant line-ups (112 of 384 matches against 95), and the pass on the real field rests on the reference-bot line-up. Fallback, with its trigger: our own code with the range fix (which passed its full-match test tonight, combined +16.0 [+4.7, +28.5]), if after the next build the candidate is still below v1 on the real-entrant line-ups with its interval wholly below -3.

**(c) Every build we have is beaten heads-up by bots written to beat it, and at strong six-player tables we go broke in about 90% of matches.** Simple purpose-written bots (122 to 600 lines, authors with match access only) break the crossed build in 55% to 75% of heads-up matches and v1 in over 80%. A best-response probe (`tools/lbr.py`, local) puts v1 well above the other builds it measured. The stored six-player matches show the loss at strong tables is spread over every table size, not concentrated in the two-player ending (`results/experiments/pool2/shorthanded/SHORT.md`, local). The repair is one module for one decision, specified from reading 27, which tables eighteen earlier attempts at the same calculation across two seasons (idea E111; details local).

**(d) The opponent pool is now measured by behaviour.**
- What was wrong: 134 opponents had ever been seated in day-to-day work, none of the 233 third-party development bots among them; the four tables most decisions were judged on hold 6 distinct bots; ten behaviour types were held by 0 to 4 bots (`results/experiments/pool2/coverage/COVERAGE.md`, local).
- The real field: a census of last season's real match records (52,383 hands, 158 bots; aggregate only for validation and sealed bots; logged in `SEALED_LOG.md`) found 36% of the field [28, 44] with no pool bot near it, and one style group that is 13% of the field and 41% of the identified top 64.
- Built since 22:55 on 20 December: 106 catalogue opponents for 53 behaviour types; 52 stand-ins for the 13 clusters of the real field (coverage tables only: they copy how a cluster bets, not how well, and our builds earn about +70 on them); 234 habit-grid bots; 9 red-team bots in two rounds (3 sealed; 2 still being written); five AI play sessions. Half of every set is held back for the v2 test.
- What still stands for strength: our model-written rivals sit in the clusters that dominate the identified top 64, so the two strong tables remain the yardstick.

**(e) Closed tonight by readings fixed beforehand:** one change at the shared calculation in our own code (helped against one red-team bot, cost against another; E108); a prior over the real field's clusters (predicts real bots' later actions slightly worse than plain counts; E113); strong bot 2 whole as a base (-24.6 and -38.4 on the census fields).

**(f) Tooling.** The repository root holds only living parts: last season's 369 one-off scripts, outputs and notes moved to `../archive/season1/scripts/` and `../docs/season1/` (root tests 100 passed after the move). One validator, one statistics module, one reply judge, one human seat. Still to fold: the builder (done locally), the run loader, two prepared patches to the bench, the container store switch, the two habit engines, and `season2-handoff/` into the root after v2.

**(g) Footprint**

| Item | Size | Note |
|---|---|---|
| The bot | 9,476 lines, about 0.5 MB | one file |
| Free disk | 716 GB | |
| Sandbox container store | 13 GB while container runs are active | 3.0 GB at rest; about 0.45 GB once the store is switched |
| Stored matches (`results/runs`) | 6.1 GB | |
| Older experiment data (`results/experiments`) | 21 GB | mostly raw logs of closed studies; an inventory with a deletion list is being prepared |
| Tonight's pool work | 0.9 GB | 0.7 GB of it is one worker's logs over its cap, told to trim |

## Verified

- `ev12a` plays identically to the wrapper build in 26 of 27 matches (6,441 requests; the one difference is the new conversion of a call with nothing owed into a check); both season 2 validators, the contract check and the banned-name scan pass (`results/experiments/base2/BASE2.md`, sections 1-2, local).
- Red-team figures quoted above are my own re-runs on fresh seeds, not the authors' (`results/experiments/pool2/redteam2/rerun.sh`, local).
- Tests: `pytest tests/test_play.py` 7 pass; from the repository root `pytest tests -q` 100 pass.

## Not verified

- The cause of the crossed build's deficit on the real-entrant line-ups. Likely: the new file dropped one situation of v1's rule set that fires 13.8 times a match on the real field. `ev12b` restores it; the reading is fixed in `EXPERIMENTS.md`.
- That the crossed build is sound heads-up. It is not: by the reading fixed for red team round 2 (mean share of matches lost 62.5%, line 60%) its holes count as large as round 1 found ours; on the same bots v1 is at 77.1%, so the claim is reduced to "less unsound than ours". The sealed round 2 author has not reported.
- The best-response probe as an absolute figure: it does not rank a house bot as the most exploitable, which is unexplained.
- Whether 2027 entrants resemble last season's field. No season 2 rules or kit yet.

## Waiting on Guneet

- The repository is public: keep the final build out of it, or make it private. Pav needs the bot file to play it: send it directly, or say it may be pushed.
- The organiser email (`docs/season2/organiser-email-draft.md`, local). Only you can send it.

## Next step

Read `ev12b` on the real field (32 seeds on the two worst line-ups). Write the specification of the reply module on the chosen base, trace tables first, bars fixed before runs. Write v2's test plan before any validation or held-back bot is seated: six-player weak and real fields (no worse than v1), strong tables, a heads-up leg on the held-back catalogue and sealed red-team bots, the census fields with held-back stand-ins, a best-response row, safety. Then red team round 3 against the repaired build.
