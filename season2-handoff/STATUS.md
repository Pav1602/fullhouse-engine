# Status

Updated 21 December 2026, 15:48. Paths are relative to `season2-handoff/`. Figures are big blinds won per 100 hands (BB/100) unless stated, with 95% intervals. Notes marked local are not in the public repository. "Strong tables" are two tables of rival bots our own sub-agents wrote. "Went broke" means the bot lost its whole stack in that match. "Real code" means last season's entrants' published bots, run only in the container. Every entry below has its command and seeds in `EXPERIMENTS.md` under the same date.

## Bottom line

**(a) skantbot2 v1 is unchanged: the build `ev11`** (sha256 `3e6e8de231de4b12`, 9,460 lines). To play it: `.venv/bin/python tools/play.py` (`docs/season2/PLAY.md`).

**(b) The base of v2 stays the crossed build `ev12a`** (sha256 `b8e47c408e856c89`, 9,476 lines). New this morning, base minus v1 on six tables of real code (1,152 container matches, seeds 14101-14116, no error or time-out):

| Tables | v1 | Base | Difference | Went broke, v1 / base |
|---|---|---|---|---|
| Four that look like last season's top 64 | +65.0 | +74.1 | **+9.07 [+3.42, +14.98]** | 117 / 109 of 384 |
| Two that look like the field | +62.0 | +57.1 | -4.93 [-13.5, +4.5] | 68 / 72 of 192 |

Reading fixed beforehand (no worse than -3 at the top-64-like tables): better. The larger fact is the last column: both builds lose the whole stack in a fifth to a half of matches at four of the six tables and still average +27 to +85, because a stack that survives ends with most of the chips.

**(b2) First v2 candidate (base + value-of-stack curve + the narrowed answer table), read 13:11.** Real entrants' code in the container, 478 paired matches: **+12.04 [+6.70, +17.39]** over the base and **+9.83 [+4.37, +15.41]** over v1; lost stacks 77 (base 123, v1 93). Our own weak fields on fresh seeds: +0.55 [-2.88, +3.98], lost stacks 161 against 198 of 864; strong tables -1.08 [-6.93, +4.86]. Part of the real-code gain is in-sample (one six-number table was measured on that population); two out-of-sample legs are queued. Of the 77 remaining lost stacks 34 come from one untouched part of the hand at even odds; the next build prices those by the curve (E122). Command: `python3 -m harness.cli compare --protocol ab` (new today; reproduces the curve study's table exactly).

**(b3) The candidate's further legs, read 15:48.** Six more real-code line-ups (container, 576 matches per arm): **+10.07 [+4.86, +15.46]** over v1, ahead in both groups (top-64-like +10.80 [+3.90, +17.72], field-like +8.60 [+0.69, +16.46]); lost stacks 155 against 185. Against 18 of our own exploiting bots: +6.7 [+4.3, +9.2] over the base, no new weakness. **Against line-ups of model-written bots it is NOT ahead of v1: -5.45 [-12.98, +2.35], lost stacks 104 against 89**; cause being traced. Not verified: which step from v1 loses there. The candidate can be played: `tools/play.py --table 6max --bot v2c1`.

**(c) Five single changes to the base went to real matches overnight, each with its reading fixed first.**

| Change | In-process result against the base | State |
|---|---|---|
| First repair, in our own code (full, then kept to its one paying class) | strong tables +5.87 [+0.65, +10.86], then +1.19 [-4.28, +6.42] on fresh seeds; weak fields -7.25, then -1.45 with one field at -3.63 [-6.79, -0.45] | closed; the strong opponents adapt to it within a match |
| Measured answer table, whole | weak fields -6.37 [-14.06, +1.11] | closed |
| Measured answer table, the one part the bust trace named | weak fields +0.71 [-3.96, +5.38]; heads-up +4.36 BB per match [-3.84, +12.50] | reading met; container leg queued |
| Price of going broke as a constant read from the kind of table | weak fields +1.58 [-2.72, +5.87], went broke 57 against 72; strong tables -6.97 [-13.93, -0.01]. Real code in the container (478 matches): +2.39 [-1.30, +5.98], went broke 100 against 123 | closed as a constant: the deciding reading (interval above zero at real code) is not met |
| Value-of-stack curve (E120, below) | weak fields **+5.07 [+0.86, +9.35]**, went broke 73 against 104 of 432; strong tables -2.35 [-5.53, +0.91] on 64 seeds. Real code in the container (478 matches): **+3.59 [-1.05, +8.13]**, went broke 101 against 123 | weak-field reading met, real-code reading not met on its own; together about +4.3 [+1.2, +7.4]; kept in the first v2 candidate, which is being tested whole |

**(d) The lead of the night: at most tables the value of a stack is a curve, not a count of chips (E120).** Measured on every unselected stored match of the base, table strength removed (`results/experiments/v2/priors/VALUE_CURVE.md`, local): at weak and real-code tables a chip in a short stack is worth 2 to 3.5 chips of final stack and a chip on top of a large one 0.5 to 0.7. On the final fit (all six real-code line-ups) an even-money all-in for a full stack needs 0.78 to win at hand 50 and 0.74 at hand 100, not 0.50 (interval at hand 50 on the interim fit: 0.74 to 0.83). At the strong tables and heads-up it is 0.50. The score is the final stack, so the build should weigh each outcome by the curve. This is one step of policy improvement on a measured value function; nothing in it is tuned. It was defined after seeing the data, so it is tested only on fresh seeds: weak fields 14501-14524 (must gain with its interval above zero and fewer lost stacks, or it is closed), strong tables 14401-14416, then the stored real-code matches. First result (09:40): the weak-field reading is met, row above.

**(e) Closed overnight by readings fixed beforehand:** the per-opponent read of what a bet means (E116); the price of going broke as one number (E119: a line does not fit where it matters); a rule by kind of hand for stack commitments in our own code's part of the hand; a mixture model for the table read (no better). The table read itself (E118) does no visible harm at three real-code tables (+0.05 [-0.88, +1.19]) and shows no gain there, and the tables it reads as strong are not the ones where a hand is worth less to us (117 against 106 at one table), so it cannot be what switches the curve off. Our own results, clipped hand by hand, tell the strong tables from real code well by hand 100 (AUC 0.97) but one lost pot still flips them in a quarter of matches (`results/experiments/v2/priors/OWN_READ.md`, local): not good enough alone.

**(f) The pool.** 154 of the 233 real-code development bots run clean in the container (58 families); alone they sit near 49.7% [41.3, 57.3] of last season's field, and with the rest of our pool the uncovered share falls from 36% to 29.4%. One census cluster has no bot and four have only weak ones. A heads-up payoff table of the whole develop pool is running at low priority (what the best exploiter takes from each opponent against what we take). 62 bots written by language models (a public benchmark) had never run because their adapter was faulty (raise sizes, street numbering, end-of-hand calls); it is corrected and tested, 59 are staged, and they wait for the container.

**(g) Tooling and footprint.** One bot file, about 0.6 MB. Free disk 665 GB; experiment data 11 GB and stored matches 3.9 GB after 8.6 GB of regenerable bulk data of closed studies was deleted at 10:08 (manifest and list local). The container store stands at 76 GB while a container leg runs: 183 live containers at about 415 MB each, because the store in use copies the whole image for every container. It empties when the legs end; the switch to a layered store, studied and not yet run, is done after the three paired legs so that they all run on the same set-up. **No tooling was folded overnight.** Still to fold: the run loader, two bench patches, the container store switch, the two habit engines, and `season2-handoff/` into the root; the builder also carries a local patch for a build that is now closed. This is done when the container legs finish and before any new study, because running workers import that code. The remaining large items (small-file masses of closed studies, about 2.3 GB) are to be packed, not deleted. The replay tool (`tools/forkhand.py`) is exact per hand (176 of 176 first changed hands equal the full-match difference) and stands for a whole match only when the change leaves what opponents have seen of us alone.

## Verified

- Real-code line-ups: the logging twin equals the plain base hand for hand; the container acceptance test passed twice after the runs.
- Four changes in one copy of the second bot behind switches: all off is byte-identical to the base; each switch equals its stand-alone build in 27 of 27 identity matches; the table read inside the bot equals the stored computation on 7,927 hands (`results/experiments/v2/c/C.md`, local).
- The curve's headline figure moves by 0.015 when seat order is controlled and by 0.02 or less between the three-line-up and six-line-up fits; fitted on odd seeds it predicts even seeds better than a line at hands 50 to 300.

## Not verified

- That the curve gains at real code, or what it costs at the strong tables. Its one match result is in-process, at our own weak fields.
- The heads-up weakness every red-team author used: both builds lose more than half their heads-up matches to those bots, and both repairs aimed at it were closed overnight. A heads-up-only form of the per-opponent read (E124) is the next test.
- Any single change at real code: the three container legs are queued behind one another.
- How to tell the two kinds of table apart inside a match. Neither the opponents' public actions nor our own results does it well enough alone; whether it is needed depends on what the curve costs at the strong tables.
- Whether 2027 entrants resemble last season's field. No season 2 rules or kit yet.

## Waiting on Guneet

- The repository is public: keep the final build out of it, or make it private. Pav needs the bot file to play it: send it directly, or say it may be pushed.
- The organiser email (`docs/season2/organiser-email-draft.md`, local). Only you can send it.

## Next step

Read the curve build against its second reading (real code, in the container, about 11:30). If it holds: repeat the step on the new build's own value function (E121), the same utility in our own code's part of the hand (a third of lost stacks happen there; hindsight ceiling about 2), a two-witness test for the kind of table if the strong-table cost calls for one, and one v2 candidate assembled behind the proved switches. Then v2's test plan, written before any validation or held-back bot is seated, and red team round 3.
