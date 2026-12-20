# Status

Updated 20 December 2026, 14:50. Paths are relative to `season2-handoff/`. Figures are big blinds won per 100 hands (BB/100) unless stated, with 95% intervals. Notes marked local are not in the public repository. "Strong" means two rival bots we wrote in about twenty minutes each. "Pays" means above zero with the interval excluding zero; "harms" means below -2 with the interval excluding zero.

## Bottom line

**(a) The candidate is chosen: our bot plus the three-decision rule, nothing else.** Eight builds, every combination of three changes, fresh seeds, same decks, 17,280 matches, 0 excluded (E83; `docs/season2/notes/candidate-factorial.md`, local). Each change is averaged over the other two.

| Field | Defence change | Plan-priced calls | Three-decision rule |
|---|---|---|---|
| Weak table | -1.5 [-3.3, +0.4] | -6.2 [-8.9, -3.5] | +7.7 [+4.1, +11.5] |
| Real-entry stand-ins | +1.5 [-0.9, +3.9] | +1.7 [-1.1, +4.4] | +3.6 [+0.7, +6.4] |
| House bots | -1.2 [-5.1, +2.2] | +0.1 [-2.0, +2.2] | +1.5 [+0.5, +2.6] |
| Older rivals | +1.5 [-6.6, +9.2] | -2.0 [-7.3, +2.2] | -0.9 [-6.5, +4.2] |
| Strong tables, pooled | -0.1 [-2.9, +3.0] | +5.4 [+3.1, +7.7] | +2.0 [-0.9, +4.8] |

By the verdicts fixed before the run: defence change out (no value shown), plan-priced calls out (harm at the weak table), rule in. The candidate against the same bot without the rule: weak table +5.5 [+1.0, +9.8], stand-ins +4.7 [-0.1, +9.6], house +0.8 [-1.0, +2.5], strong tables +5.5 [+1.7, +9.2], older rivals -4.9 [-13.0, +2.9]. No field harms. Two things are not explained yet and are being traced: why plan-priced calls lose at the weak table and pay at strong tables, and whether the older-rival point is chance.

**(b) A gap in method, found by Guneet and now being closed.** Decisions were being read off match-level differences. The original bot was built by tracing real hands: the bot's own numbers at each decision next to the true values, every hand classified by cause, and the hand-level sum checked against the match result. An inventory of every idea (`results/experiments/retro/INVENTORY.md`, local) shows how far short we were: of 19 parts in the bot we would ship, none has all of trace, hand index, reconciled sum and firing count; of 36 dropped ideas, none has both a trace and a reconciled sum; 13 places where two measurements of the same thing disagree were never explained. Five traces in the original form are running, in the inventory's ranked order (see Running now). First traced number: of the 7.0 lost by plan-priced calls at the weak table, 5.0 is in matches where neither build goes broke and 2.0 is from extra busts, so it is not mainly a risk effect (same 480 match ids in both builds, `results/runs/factorial_A/matches.jsonl`, local).

**(c) The final test has started on the half that does not depend on the candidate.** Plan and bars: `docs/season2/gate3-plan.md` (seven bars, fixed before any result). The reference bot is being run first and blind on every fresh-seed field; nobody reads its results and the analysis refuses to run until the candidate is frozen. Every pre-freeze check is being run on both builds that could have been chosen, including the one risk never tested: the candidate holds two bots in one file and drops the second for a hand if it takes over 300 ms, which never happened on the fast bench but may at half a core in the real sandbox.

**(d) Tested this afternoon and not adopted.** Counting strong opponents one by one and then changing bots (E85): the detector finds 40% of them by hand 40 against a bar of 80%, so no build was made (`docs/season2/notes/switch-detector.md`, local). Handing a match that starts heads-up to our second bot (E88): it wins more chips but a smaller share of matches against weak opponents, -0.10 [-0.14, -0.07], so it is parked until the organisers say what a bracket match is (`docs/season2/notes/hu-start-switch.md`, local).

**(e) Tournament picture, unchanged** (24 tournaments per field, organisers' pairing code, E71): mean place 5.7 with 10% strong bots in the field, 15.4 with 25%, 27.0 with 50%. Winning seats us with the strong bots (E82), so strong tables count in proportion to how well we do.

**(f) The release candidate is still `ev8u`** until the final test says otherwise.

## Verified

- The eight builds: rebuilds of the two frozen ends are byte-identical; both validators pass on the six new files; 0 bot errors in 17,280 matches.
- One file can hold both bots: with no rules it is identical to the base on 10,405 stored decisions; no fault in 4,200 fast-path matches (`docs/season2/notes/advised-build.md`, local).
- Final-test plumbing: reference against itself in the container gives a difference of exactly 0.0 on all 36 pairs, no errors (`results/gate3/README.md`, local).

## Not verified

- Why any of today's results came out as they did. That is what the traces are for; until they report, (a) is a measured difference without a cause.
- The two-bot file in the container at half a core. Nothing since Gate 2 has run on validation bots; the reference arm running now is the first, and it is unread.
- Whether 2027 entrants resemble our strong bots. No 2027 rules are published.
- `import os` (used to cap threads): the final official validator allows it, an older one rejects it. A twin without it, identical in play, is being built.

## Running now

- Traces, original trace-table form, outputs under `results/experiments/trace_*/` (local): plan-priced calls (weak and strong tables); the trims in the shipped bot; every term of every formula against what really happened at the weak and strong tables; the three-decision rule (weak table and older rivals); the defence change.
- Final test, reference arm, blind. Pre-freeze checks on both possible candidates.

## Waiting on Guneet

- The repository is public and a bot written from our code beats ours at strong tables: keep the final build out of it, or make it private.
- The organiser email (`docs/season2/organiser-email-draft.md`, local, 14 questions). Most important: a patch window with logs, stable bot ids, whether a bot's process carries on between matches, what a bracket match is, whether `import os` is allowed. Only you can send it.

## Next step

Freeze the candidate as `ev11` once the pre-freeze checks pass, and start its arm of the final test. Read each trace as it lands: a change goes in or stays out only when the hand-level sum agrees with the match result and the cause is named. Then work down the rest of the inventory (hand-over rules, stack-off calls, short-handed folds), reusing the logs the first traces produce.
