# Status

Updated 20 December 2026, 11:50. Paths are relative to `season2-handoff/`. Figures are big blinds won per 100 hands (BB/100) unless stated, with 95% intervals. Notes marked local are not in the public repository. "Strong" means two rival bots we wrote in about twenty minutes each. "Pays" means above zero with the interval excluding zero; "harms" means below -2 with the interval excluding zero.

## Bottom line

**(a) The next candidate is not settled: one of its three changes looks like a loss at weak tables.** Fresh seeds 2561-2600, same decks in every build, 11,640 matches, 0 excluded (`docs/season2/notes/advised-build.md`, local).

| Compared on the same decks | Weak table | Strong tables, pooled | Real-entry stand-ins | House bots | Older rivals |
|---|---|---|---|---|---|
| Gate base `ev10c` against the unchanged bot | -4.7 [-11.0, +1.7] | +4.0 [+0.3, +7.9] | +1.4 [-1.5, +4.3] | -0.2 [-3.3, +3.0] | -8.1 [-16.9, +1.3] |
| Defence fix alone (E75) against the unchanged bot | +1.1 [-4.4, +6.1] | +1.5 [-2.3, +5.1] | not run | not run | not run |
| Plan-priced calls, added to the defence fix | -5.8 [-11.6, +0.2] | +2.6 [-0.6, +5.9] | not run | not run | not run |
| Three-decision rule (E72), added to `ev10c` | +5.1 [-1.6, +12.5] | +2.2 [-0.9, +5.4] | +3.1 [+0.3, +6.1] | +1.8 [-0.2, +3.7] | +0.3 [-5.4, +6.3] |

By the readings fixed before the run: the rule is "absorbed, no harm" on this base; the plan-priced calls are flagged (the same calls on a second base, same decks, are -7.9 [-15.2, -0.9] at the weak table); no unit harms clear against the unchanged bot. Running now (E83): eight builds, every combination of the three changes, on fresh seeds, each change judged averaged over the other two; a change that harms any weak field is out.

**(b) Tournament result, final at 24 tournaments per field** (organisers' pairing code, 60 bots, 40 rounds, E71; `docs/season2/notes/swiss-scoring.md`, local; re-run: `PYTHONHASHSEED=0 .venv/bin/python -m tools.swiss_report`).

| Share of the field that is strong | Top-14 chance | Top-6 chance | Mean place |
|---|---|---|---|
| 10% | 1.00 | 0.58 [0.38, 0.75] | 5.7 [5.1, 6.2] |
| 25% | 0.33 [0.17, 0.54] | 0.00 | 15.4 [14.3, 16.5] |
| 50% | 0.00 | 0.00 | 27.0 [24.6, 29.3] |

A perfect switch between our bot and strong bot 2 would place 1.8, 5.5 and 4.3 on a first-order estimate, which overstates. With only six strong bots in sixty, our bot still plays 29% of its matches, and half of those in rounds 26 to 40, against five of them: the pairing seats winners together (E82). So strong-table play counts in proportion to how well we do, even though our strong bots are more extreme than last season's real top tables (E79).

**(c) Why we lose at strong tables: not slow learning.** A build handed every opponent's true long-run rates from hand one moved the result by +1.3 [-5.4, +7.6] at one strong table and -5.3 [-9.7, -1.1] at the other (E81; 120 matches per arm, seeds 2301-2320; `docs/season2/notes/rates-vs-truth.md`, local). The estimates are not the bottleneck; the part of each sum that values a play when the opponent does not fold takes no account of who the opponent is. Heavy-tailed priors are dropped. Started instead (E85): judge each opponent separately, count the aggressive ones, and let our second bot answer while enough of them are seated. Its kill-test on stored tournament tables is running.

**(d) One file can hold both of our bots.** Identical to the bench version on 12 of 12 stored matches; with no rules, identical to the base on 10,405 stored decisions; both validators and the contract check pass; about 600 kB; no fault in 4,200 matches; the second bot's code checked against 5,308 third-party files, nothing beyond protocol boilerplate matches (`results/experiments/advised/provenance_side_by_side.md`, local).

**(e) The release candidate is still `ev8u`** (Gate 2 passer `ev8t`, identical play).

## Verified

- Defence fix, version 2 (E75): harms on none of five no-harm units on fresh seeds; heads-up +2.4 [+1.5, +3.3] (`docs/season2/notes/defence-trace.md`, local).
- Trims of our own bets stay: removal isolated on the same decks shows no gain and harms one stand-in unit (`docs/season2/notes/ev10-candidate.md`, local).
- Tested and dropped today: hand-over when the table shrinks (E80), the prediction that the defence fix rescues the entering modules (E77), heavy-tailed priors (E81).
- Gate 2 and `ev8u` identity: `results/gate2/ev8t/report.md` (local). Bench fast path: 140 of 140 stored matches identical (`docs/season2/notes/bench-speed.md`).

## Not verified

- Whether 2027 entrants resemble our strong bots. No 2027 rules are published.
- Nothing since Gate 2 has run in the container or on validate bots; all of today is develop-stage, fast path.
- The two-bot file at half a core in the container (slowest decision 189 ms in-process on a loaded machine).
- The hardened builds import `os` to cap threads. Neither validator objects, but a stricter one might; the gate build goes without it unless the container timing needs it.
- An unplanned re-run of twelve sealed line-ups (no score read) is logged in `SEALED_LOG.md`.

## Running now

- E83: the eight-build comparison (weak table 80 seeds first, then stand-in fields, then strong tables).
- E85: detector kill-test on stored tournament tables, then a build if it passes. No new matches in that job.

## Waiting on Guneet

- The repository is public and a bot written from our code beats ours at strong tables: keep the final build out of it, or make it private.
- The organiser email is drafted (`docs/season2/organiser-email-draft.md`, local, now 14 questions). The ones that matter most: a patch window with logs, stable bot ids, whether a bot's process carries on between matches, what a bracket match is, whether `import os` is allowed. Only you can send it.

## Next step

Read E83 by its fixed verdicts and freeze the candidate. Read the E85 kill-test: if the detector works and the value lines up, measure the switching build on fresh seeds at tables with 0 to 5 strong opponents and on the calm fields, then as a true arm in the tournament. Then Gate 3 against `ev8u`, in the container, on fresh validate seeds, the held-back rival half and real entries, bars written first and weighted by the tournament exposure in (b).
