# Status

Updated 20 December 2026, 07:45. Paths are relative to `season2-handoff/`. Figures are big blinds won per 100 hands (BB/100) unless stated, with 95% intervals. Notes marked local are not in the public repository. "Strong" means two rival bots we wrote in about twenty minutes each.

## Bottom line

**(a) Two gains are confirmed on fresh cards; neither is in the release candidate yet.**

| Change, against the unchanged bot on the same decks | Weak tables | Strong tables | Matches |
|---|---|---|---|
| Three kinds of decision answered by strong bot 2 (E72, rule fixed in advance) | +12.1 [+4.7, +19.3] | +6.0 [+3.2, +8.8] pooled | 3,360, 0 dropped |
| Candidate base `ev10b`: defence fix (E75), plan-priced calls, hardening, trims removed | -4.7 [-19.7, +10.2] six-handed; stand-in unit +4.3 clear | five strong +15.4 [+7.2, +23.7] | 3,040 per arm, 0 excluded |

`ev10b` pooled over all 13 units: +2.58 [+0.93, +4.23]; heads-up against 14 opponents +3.08, clear. The weak six-handed slip is not clear and gets a second look on fresh seeds before any gate. Removing the trims of our own bets, isolated on the same decks, showed no gain (-0.72 [-1.69, +0.23] pooled) and harms one stand-in unit (-2.77 [-5.40, -0.15]), so that ruling is reversed: the trims stay, and the gate build is `ev10c` (`ev10b` with the trims left in, about 15 decisions in 10,405 apart). Sources: `docs/season2/notes/blend-coin.md` section "FU: D confirmation", `docs/season2/notes/ev10-candidate.md` (both local). Running now: the first row built into one uploadable file and measured on top of `ev10b` (they overlap in one kind of decision, so the gains may not add).

**(b) In a played-out tournament the unchanged bot qualifies only if strong bots are rare, and that field is a stress case, not a forecast.** Organisers' pairing code, 60 bots, 40 rounds (E71; planning read at 8 tournaments per field, call at 24): with strong bots a tenth, a quarter and half of the field, our mean place is 5.9 [5.3, 6.5], 13.8 [11.8, 15.9] and 25.3 [21.0, 29.5], and the chance of a top-14 place 1.00, 0.63, 0.00. Swiss seating puts strong bots on our table as soon as we rise. But against last season's real top tables our strong bots are more extreme on 5 of 8 measures (raiser bets 45% of flops there, 80 to 86% at our strong tables; E79). `docs/season2/notes/swiss-scoring.md`, `real-vs-sim-table-shape.md` (local).

**(c) Where the strong-table loss is.** With one strong opponent our bot beats both strong bots in its seat; with two or more it is well behind, and the gap is there with five and six players still in. About 80% of it [44%, 170%] is lost directly to the strong bots in a few small, frequent lines, not in big pots (`docs/season2/notes/swiss-where-chips-go.md`, local). A test now running separates two causes: the bot's estimates of how an opponent responds are still near last season's values when it matters, or its sums are wrong even with the true rates (E81).

**(d) Tested today and dropped.**
- Handing the seat to another style once the table shrinks (E80): one or two strong +4.4 [-1.4, +10.6]; weak table -6.4 [-14.0, -0.3].
- The prediction that the defence fix would rescue the entering modules at strong tables (E77): failed, none of three recovered.
- Switching style by table: three searches found no signal that holds (E68 twice, E72 part C).

**(e) The release candidate is still `ev8u`** (Gate 2 passer `ev8t`, identical play). `ev10a` and `ev10b` are frozen with both validators passing, 448 tests passed, 2 expected failures.

## Verified

- Defence fix, version 2 (E75): harms on none of five no-harm units on fresh seeds; heads-up +2.4 [+1.5, +3.3]; five strong +5.0 [-0.7, +10.8] (`docs/season2/notes/defence-trace.md`, local).
- Coin audit complete, 0 matches excluded (`docs/season2/notes/coin-audit.md`, local).
- Matches that start heads-up: ours wins 0.20 and 0.18 against the two strong bots, 0.86 against last season's stand-ins (E74; 3,840 matches).
- Gate 2 and `ev8u` identity: `results/gate2/ev8t/report.md` (local); `docs/season2/notes/format-assumptions.md`. Bench fast path: 140 of 140 stored matches identical (`docs/season2/notes/bench-speed.md`).

## Not verified

- Whether 2027 entrants resemble our strong bots. No 2027 rules are published; the final stage is named a "single-elimination bracket" with no format (`engine_2027/README.md:173-174`).
- `ev10b` at weak six-handed tables (slip not clear). `ev10c` itself has played no matches yet.
- Whether the code of strong bot 2 is wholly ours to ship (provenance check is the first, blocking step of the uploadable build).
- Nothing since Gate 2 has run in the container or on validate bots; all of today is develop-stage.
- Tournament figures beyond 8 per field. An unplanned re-run of twelve sealed line-ups (no score read) is logged in `SEALED_LOG.md`.

## Running now

- Uploadable form of the three-decision rule, measured on `ev10a` and `ev10b` (fresh seeds 2561-2600 and three no-harm units).
- E81 diagnosis: estimates used against true rates, then a build handed the true rates.
- E71 tournaments 9 to 24 per field (66 of 95 done).

## Waiting on Guneet

- The repository is public and a bot written from our code beats ours: keep the final build out of it, or make it private.
- The organiser email is drafted (`docs/season2/organiser-email-draft.md`, local, 12 questions). The four that matter most: a patch window with logs released, stable bot ids, whether a bot's process carries on between matches, and what a bracket match is. Only you can send it.

## Next step

Read the uploadable-rule run by its fixed readings and settle the candidate (`ev10c` with or without the rule). Act on the E81 result: faster-moving estimates if the true rates rescue the losing modules, new terms in their sums if not. Then Gate 3 against `ev8u`, in the container, on fresh validate seeds, the held-back rival half and real entries, with bars written first: weak tables and real entries are the main bars, strong tables a no-worse bar with the gain reported.
