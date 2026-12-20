# Status

Updated 20 December 2026, morning. Paths are relative to `season2-handoff/`. Figures are big blinds won per 100 hands (BB/100) unless stated, with 95% intervals. Notes marked local are not in the public repository.

## Bottom line

**(a) In a played-out tournament the unchanged bot qualifies only if strong bots are rare.** Organisers' own pairing code, 60 bots, 40 rounds, three fields (E71). This is a planning read at 8 tournaments per field; the call is made at 24. "Strong" means two rival bots we wrote in about twenty minutes each.

| Strong share of field | Ours: mean place | Ours: chance of top 14 | Perfect table switch | Strong bot 1 / 2 in our seat |
|---|---|---|---|---|
| 10% | 5.9 [5.3, 6.5] | 1.00 | 1.6 (estimate) | 3.3 / 7.8 (estimate) |
| 25% | 13.8 [11.8, 15.9] | 0.63 [0.25, 0.88] | 5.3 (estimate); 9.0 played out | 8.0 / 8.8 played out |
| 50% | 25.3 [21.0, 29.5] | 0.00 | 4.8 (estimate) | 9.3 / 9.6 (estimate) |

Swiss seating puts the strong bots on our table as soon as we rise: with strong bots a tenth of the field, half our matches in rounds 26 to 40 had five of them. Estimates replay each table with another bot in our seat and flatter it; played out, the switch scored 665 BB less than estimated [-1,266, -5]. Source: `docs/season2/notes/swiss-scoring.md` (local), made by `PYTHONHASHSEED=0 .venv/bin/python -m tools.swiss_report`.

**(b) One cause is found and its fix is in test (E75).** A trace of 231 folds found the fault in one shared calculation (`docs/season2/notes/defence-trace.md`, local). First version, against the bot unchanged on the same cards: tables of five strong +12.1 [+4.3, +19.9] with its position discount; matches that start heads-up against the strong bots won 0.31 to 0.41 of the time, up from about 0.18. It also lost 14.7 [2.6, 26.8] on one weak table type, so it is not adopted. Version 2 corrects a gap in the lead's brief and is read on fresh cards only.

**(c) Matches that start heads-up are a separate weakness (E74).** Ours wins 0.20 [0.13, 0.28] and 0.18 [0.10, 0.25] of them against the two strong bots, 0.86 against last season's stand-ins and 0.98 against the weak new bots (3,840 matches, 0 excluded; `docs/season2/notes/bracket-check.md`, local). The 2027 branch names a "single-elimination bracket" after the cut and does not say what a bracket match is (`engine_2027/README.md:173-174`).

**(d) Nothing measured supports switching style by table.** Three searches found no signal that holds up: the table read (E68), each module's value against the response it lives on (E68 curve test, 14 modules, none licensed), and four observables for the entry decision (E72, part C). Work goes to causes per opponent instead (E75, E77).

**(e) The candidate is still `ev8u`** (Gate 2 passer `ev8t`, identical play). Settled for the next candidate: remove the trims of our own bets (on real entries +1.10 [-4.25, +6.48] a spot, and the rule fixed beforehand said remove unless clearly positive); give the plan-priced calls a fresh paired test (they earn per spot at weak and both strong tables, +0.81 [+0.36, +1.26], +1.50, +1.96, but an earlier build of them failed its no-harm bar); add the thread-limit line and replace `globals()`.

## Verified

- Unit tests: 440 passed, 2 expected failures (`.venv/bin/python -m pytest tests/ -q`).
- Coin between two bots (E72): 15 calls on the first coin; with a second coin 8 keep their sign with both intervals clear, 7 keep the sign only, none flip (`docs/season2/notes/blend-coin.md`, local).
- Coin audit complete, 0 matches excluded: real entries 1,152, second layer 5,280, strong tables 2 x 480 (`docs/season2/notes/coin-audit.md`, local). Some modules that earn at weak tables lose at strong ones, all on the entering side.
- Gate 2 and `ev8u` identity: `results/gate2/ev8t/report.md` (local); `docs/season2/notes/format-assumptions.md`.
- Bench fast path: 140 of 140 stored matches identical (`docs/season2/notes/bench-speed.md`).

## Not verified

- Whether our strong bots resemble real top tables or 2027 entrants (E79 is comparing last season's real tables with ours). No 2027 rules are published.
- Tournament figures beyond 8 tournaments per field.
- E75 version 2, and whether the entering modules recover once it is in (E77).
- Whether strong-table losses happen six-handed or after the table has shrunk (E78).
- Open on `ev8u`: the items in (e); two malformed-input classes the official engine cannot produce (`docs/season2/notes/rc1-checks.md`, K4 and K2r).
- An unplanned re-run of twelve sealed line-ups (no score read) is logged in `SEALED_LOG.md`.

## Running now

- E75 version 2, two variants, on fresh seeds.
- E72 part D: two fixed rule sets in real matches on fresh seeds (3,360 matches).
- E71: tournaments 9 to 24 for each field.
- E78 and E79 analyses; reading on short-handed play and on opening into frequent re-raisers.

## Waiting on Guneet

- The repository is public and a bot written from our code beats ours: keep the final build out of it, or make it private.
- The organiser email is drafted (`docs/season2/organiser-email-draft.md`, local, 12 questions). The four that matter most: a patch window with logs released, stable bot ids, whether a bot's process carries on between matches, and what a bracket match is. Only you can send it.

## Next step

Judge E75 version 2 by its fixed readings. If it passes, re-run the strong-table audit on it (E77) and build the next candidate: E75, the plan-priced calls if their paired test passes, no trims, the hardening lines. If E78 shows the losses come after the table shrinks, the short-handed and heads-up module is next. Then Gate 3 against `ev8u` on fresh validate seeds, the held-back rival half and real entries, with bars written first and weighted by the table mix from E71.
