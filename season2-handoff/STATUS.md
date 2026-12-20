# Status

Updated 20 December 2026, 16:00. Paths are relative to `season2-handoff/`. Figures are big blinds won per 100 hands (BB/100) unless stated, with 95% intervals. Notes marked local are not in the public repository. "Strong" means two rival bots we wrote in about twenty minutes each. "Pays" means above zero with the interval excluding zero; "harms" means below -2 with the interval excluding zero.

## Bottom line

**(a) Six hand-by-hand traces are in, and they overturned three of this morning's readings.** Each trace re-ran the stored matches with a logging copy of the bot (of about 6,100 re-run matches all but one reproduce their stored result exactly on the first pass, and that one did on a second), then split the difference between two builds into the hands where they acted differently while still holding identical cards, and everything after. About nine tenths of a match-level difference turns out to be hands played after the two builds have drifted apart: noise. Read at hand level:

| Change | Weak table | Older rivals | Strong table 1 | Strong table 2 | Reading |
|---|---|---|---|---|---|
| Three-decision rule | +3.8 from its three decisions | +1.9 | being split | being split | two decisions carry it, the third is at or below zero on both |
| Defence change | +3.05 [+1.50, +4.64] | +2.40 [-0.46, +5.16] | -1.01 [-2.72, +0.66] | -2.34 [-4.20, -0.26] | earns against weak bots, loses against strong: stays out |
| Plan-priced calls | -3.39 [-4.73, -2.07] | not run | +0.57 | -0.85 | loses at the weak table; the strong-table gain seen this morning is not from the calls: stays out |
| Trims (in the shipped bot), per trim in BB | -8.2 [-13.1, -3.5] | -4.2 [-8.5, +0.2] | not run | not run | house bots +5.7 [+2.7, +8.9], stand-ins -2.6 [-6.5, +1.2]: no change, about 1 to 2 BB/100 at stake either way |

The match-level table in the previous status said the defence change did nothing at the weak table and that plan-priced calls paid at strong tables. Both were drift. Outputs: `results/experiments/trace_{r,d,v,trim,ledger}/HAND_INDEX.md` (local).

**(b) One cause sits behind three of them.** The trims, the plan-priced calls and one veto in the shipped bot each read our chance of winning from a table averaged over the fields it was fitted on, and use it against every opponent. The tables are right on those fields and wrong on the newer weak and strong bots, in opposite directions. Two ways of letting the bot correct the tables during a match were tested on the logged hands and both failed for lack of showdowns in 400 hands (E90).

**(c) The largest strong-table lever found so far is in the preflop formulas.** Every term of every preflop value formula was set against what really happened, on six fields (`results/experiments/trace_ledger/TERMS.md`, local; parts add to 1e-10). At the strong tables nearly all of the error is in one probability, and the reason is that the strong bots answer our raises differently from the way they answer each other. At the weak and calm fields that probability and a second table are both off, in opposite directions, and cancel, so prediction matches outcome there by accident. Learning the probability from the answers to our own raises, on paper: +6.50 [+5.39, +7.80] and +4.41 [+1.23, +7.25] at the two strong tables, but -2.2 to -13.8 on the other four fields because of the second table. So it is not built as it stands; the joint correction is on paper now, with its bar fixed first (at least +3 at both strong tables, no worse than -1 anywhere). First-order figures: later hands are taken as they happened.

**(d) The candidate is not frozen yet, on purpose.** Its sandbox checks passed: at half a core, 20 container matches per build, no errors or time-outs, slowest decision 160 ms, 99th percentile 91 ms, peak memory 51 MB, the second bot never dropped, and the fast bench matches the container on 20 of 20 matches (`results/experiments/ev11prep/summary.txt`, local). Two questions decide what gets frozen and both are due within hours: whether the rule keeps its third decision, and whether the preflop correction survives its paper test. The reference half of the final test is the slower job in any case (seven fields, first field 96 of 720 matches after 20 minutes), so nothing waits on this. Running the final test on a build I expect to replace would spend the held-back bots for nothing.

**(e) Tournament picture, unchanged** (24 tournaments per field, organisers' pairing code, E71): mean place 5.7 with 10% strong bots in the field, 15.4 with 25%, 27.0 with 50%. Winning seats us with the strong bots (E82), which is why (c) matters most.

**(f) The release candidate is still `ev8u`** until the final test says otherwise.

## Verified

- Hand-level method: logging copies reproduce stored results in every re-run match; inside the same-cards window both builds hold identical cards (0 violations); the parts add to the match total exactly.
- Candidate in the sandbox at half a core, as in (d). Both official validators and the contract check pass; a copy without `import os` plays identically on 10,405 stored decisions.
- Final-test plumbing: split-arm dry run, 66 pairs, every difference exactly 0.0 (`results/gate3/ev11/run_log.md`, local).

## Not verified

- One replay check failed: under heavy machine load (25 or more) the same file gave different replies on 4 of 10,405 decisions in one pass of several. It did not recur in 20 further replays. The base bot has a wall-clock cap on one simulation loop (`s9/legacy_base.py:2157`), present in the reference build too, which is the likely cause; not proven.
- The rule's extra busts on the older rivals: 17 matches where only the candidate goes broke against 6 the other way (p = 0.035), mostly not in hands where the rule acted. Being traced.
- Anything in (c) beyond first order: a dropped raise changes the hands after it. A tool that replays a single changed hand from an identical state is being built to measure that.
- Whether 2027 entrants resemble our strong bots. No 2027 rules are published.

## Running now

- Final test, reference arm, blind (counts only are read).
- Rule: per-decision split at the strong tables and calm fields; bust trace; two-decision variant.
- Preflop formulas: joint paper test; a code read of the strong bots to name why they answer us differently.
- Single-hand replay tool; a reading pass on the four questions the traces raised.

## Waiting on Guneet

- The repository is public and a bot written from our code beats ours at strong tables: keep the final build out of it, or make it private.
- The organiser email (`docs/season2/organiser-email-draft.md`, local, 14 questions). It matters more after (b): if logs are released and bot ids are stable, the right table per opponent can be worked out between matches. Only you can send it.

## Next step

Decide the candidate from the two open questions in (d), freeze it as `ev11`, and run its arm of the final test beside the reference arm. Then the remaining inventory items (hand-over rules, stack-off calls, short-handed folds), each by hand index and reconciled sum.
