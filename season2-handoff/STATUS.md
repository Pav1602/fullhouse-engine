# Status

Updated 19 December 2026, late night. Paths are relative to `season2-handoff/`. Figures are big blinds won per 100 hands (BB/100), with 95% intervals.

## Bottom line

**(a) Our bot is the best farmer of weak tables on the bench and loses at strong ones.** "Strong" means two new rival bots, each written in about twenty minutes. Level in our seat by number of strong opponents at the table (1,800 matches, same decks, 0 excluded; `docs/season2/notes/gen2-hero-swap.md`, local):

| Strong opponents | Ours (share of matches out of chips) | Strong bot 1 | Strong bot 2 | Better of theirs minus ours |
|---|---|---|---|---|
| 0 | +82.6 (0.17) | +33.7 | +66.2 | -16.4 [-32.4, -0.6] |
| 3 | -0.5 (0.69) | +14.4 | +7.2 | +14.9 [+2.0, +27.4] |
| 4 | -10.4 (0.81) | +6.6 | +4.3 | +17.0 [+7.0, +27.1] |
| 5 | -20.3 (0.92) | +4.0 | -0.5 | +24.3 [+16.8, +31.8] |

At a table of five of them ours is out of chips in nine matches in ten, half of those by hand 88 to 123. Against last season's real tough entries ours is still far ahead of both (their level minus ours -63.5 and -51.4), so the weakness is to the new designs, not to last season's field. In tournament terms: built to qualify, not yet to win a final.

**(b) The candidate is still `ev8u`.** Gate 2 passed on the second attempt (`ev8t`; `ev8u` plays identically: 0 differing decisions in 25,871). Candidate minus reference `ev3g`: last season's kinds +10.2 [+7.0, +13.4]; rival bots never seen before +8.6 [+2.6, +14.7]; real entries tough / soft +32.3 / +5.1; other formats +5.9 [+2.6, +9.2]; heads-up endgame +7.1 [+0.9, +12.2]. Both reworded bars are accepted: the outside reviewer withdrew the objection, because the first wording of the crude-habit bar measured the gap to a control seat our own bot was farming. On the plain question all three crude habits lose at a table of five of ours: -24.6, -5.8, -17.5 (`results/gate2/ev8t/report.md:9`, local). Upload checks pass (`docs/season2/notes/rc1-checks.md`). Sealed set not opened.

**(c) Tested tonight and dropped.**
- Reading the kind of table and switching style (E68, first form): a read fitted on one strong bot calls the other weak 95 to 100% of the time.
- Luck-adjusted scoring (E67): about 1.2 times on heavy tables, a loss on light ones, and three zero-mean checks narrowly miss zero. The plain paired difference stays the measure of record.
- Free folds as a timing artefact (E69): 1 of 1,333 such folds sits beside a recorded time-out. Our stand-ins are about 5 too soft, now quoted as a row at gates.

**(d) The bench is faster:** 2.5 times on light tables, 1.15 on heavy, 140 of 140 stored matches identical (`docs/season2/notes/bench-speed.md`).

## Verified

- Unit tests: 437 passed, 2 expected failures (`.venv/bin/python -m pytest tests/ -q`).
- Gate 2 and `ev8u` identity: `results/gate2/ev8t/report.md` (local); `docs/season2/notes/format-assumptions.md`.
- Every module earns on every weak table type; only the trims of our own bets lose (-2.85 [-5.02, -0.61] a spot; E57).
- Short all-in: last season's engine never asks players who already acted to call an all-in smaller than a full raise; the 2027 branch does. Our bot matches the engine in 12 of 12 reproductions (`format-assumptions.md`, section "Short all-in").

## Not verified

- Whether the strong rival bots resemble 2027 entrants. No 2027 rules are published.
- Which modules lose at strong tables: the coin audit there has run, readings not yet taken.
- Trims on last season's real entries: 1,152 matches run, figure not yet reported.
- An unplanned re-run of twelve sealed line-ups (old bot in the hero seat, no score read) is logged in `SEALED_LOG.md`.
- Open on `ev8u`: `globals()` for the new-match reset; two malformed-input classes the official engine cannot produce (`rc1-checks.md`, K4 and K2r); no thread-limit line yet (the 2027 branch sets the limit itself, last season's sandbox does not).

## Running now

- E72: a coin between our bot and each strong rival in one seat, pricing each kind of decision at weak and strong tables.
- E71: played-out tournaments with the organisers' pairing code, for how often we sit at each kind of table and the chance of top six.
- E70: what the code and last season's data settle about knowing the table at hand one, and a draft email for the rest.
- Coin audit readings, and each module's value against the response rate it lives on (E68, second form).

## Waiting on Guneet

- The repository is public and a bot written from our code beats ours: keep the final build out of it, or make it private.
- Three organiser answers are now the most valuable unknowns: a patch window with logs released, stable bot ids, and whether a bot's process carries on between matches. A draft email is being written (`docs/season2/organiser-email-draft.md`, local). Only you can send it.

## Next step

Design E73 from the three results above: start each match with the play that is right at a strong table, and let each farming module switch on when this table has shown the response it lives on. Then one hybrid build against `ev8t` on weak and strong develop tables, and a third gate on the held-back half, judged with the tournament weights from E71.
