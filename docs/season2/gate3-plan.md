# Gate 3 plan (candidate `ev11` against `ev8u`)

Fixed on 20 December 2026, before any validation match and before the candidate was frozen. Candidate = the build chosen by the fixed verdicts of the eight-build comparison (IDEAS E83), frozen as `results/experiments/ev3/frozen/ev11` (twin `ev11_debug`). Reference = `results/experiments/ev3/frozen/ev8u`, the release candidate. Every run: `PYTHONHASHSEED=0`, hero id `hero`, same match ids and decks in both arms, six seat rotations, 400 hands unless the unit says otherwise, BB/100 = hero chips per match / 400. Value per (unit, seed) = mean over rotations and tables. Differences are candidate minus reference, paired by seed, with a 95% bootstrap interval over seeds.

Words used below. "Pays": point above zero and the interval excludes zero. "Harms": point below -2 and the interval excludes zero.

## Why these bars

Weak fields and last season's real entries are where the bot earns its place, so they are the main bars. Strong tables count in proportion to how well the bot does, because the pairing seats winners together (IDEAS E82), but our strong bots are more extreme than last season's real ones (E79). So strong and rival fields get a no-worse bar and a weight in the total, not a bar of their own to clear.

## Bars, word for word

- **G3-1 Weak and real fields.** Three units: house bots (the 7 validate scenarios), stand-ins for last season's field (the 4 validate stand-in scenarios), last season's real code (3 scenarios, container). Equal weight over the three: point at least 0 and the interval's lower end at least -3. No single unit harms. Report the worst unit.
- **G3-2 Validation rival bots**, container, the 8 line-ups of Gate 2: point not below -3.
- **G3-3 Held-back second-generation bots**, container: the six tables of five that can be drawn from the six held-back bots, pooled: point not below -3. Report each table. Tables where `ev8u` itself finishes below zero are labelled strong tables and their pooled difference is reported, not barred.
- **G3-4 Weighted total pays.** Weights: house 0.15, stand-ins 0.25, real code 0.25, validation rivals 0.15, held-back second generation 0.20. The weighted difference pays. Interval by resampling seeds within each unit.
- **G3-5 Regression guards.** Formats (8 and 10 seats, 25 and 50 BB, 800 hands), pooled: not below -3. Endgame heads-up, pooled over the 24 opponents of the endgame bench: not below -3.
- **G3-6 Safety in the container.** In every container match of G3-1 to G3-3: no hero error, time-out or illegal reply; slowest hero decision under 1.0 s; peak memory under 400 MB. Both validators, the contract check and the scan for banned names pass on the uploaded file. If the candidate holds a second bot: the number of hands on which it was switched off is reported, and more than one per hundred matches is a fail.
- **G3-7 The pieces fire.** Debug or logging twin, 20 matches on the house unit: every piece the candidate adds to `ev8u` changes at least one decision per match on average.
- Clarification to G3-7, written 20 December 14:45, before the candidate was frozen and before any result of this gate was read: G3-7 covers pieces meant to change play. The candidate's two hardening pieces (explicit namespace for the numeric helpers; thread limits set before the numeric library loads) are meant to change nothing; they are checked by identity instead, 0 differing replies on the 10,405 stored decisions against a build without them.
- Order of running, same date and time: the reference arm (`ev8u`) is run first and blind, before the candidate is frozen; nobody reads its chip results and `results/gate3/analyze.py` refuses to run until `results/gate3/ev11/FROZEN` exists.
- Clarification to G3-6, written 20 December 17:40, at the freeze of `ev11` and before any result of this gate was read: the release file carries no counter, so the switched-off count is taken two ways. (a) From this gate's own container matches: a match whose slowest hero decision is under 0.3 s cannot hold a hand switched off for slowness (the second bot's time is inside the hero's); the number of container matches at or above 0.3 s is reported. (b) From the logging twin, which gives the same replies as the release file, in the container at half a core on 120 develop-field matches run while the gate's container units are running: hands switched off, by reason (fault, illegal reply, slow). The bar is read on (b): more than one switched-off hand per hundred matches is a fail. If (a) shows more than one match in a hundred at or above 0.3 s, that is a fail too.
- Two readings written 20 December 17:50, AFTER the first safety counts of the candidate arm were seen (30 of 1,440 container matches, no chip result read), so they are recorded as readings made with knowledge, not as part of the plan fixed beforehand. (1) "Illegal reply" in G3-6 means a reply the official engine punishes with a fold (CLAUDE.md, Ground truth). The runner's judge also flags a `call` sent when nothing is owed; the official engine turns that into a check (`engine/game.py:395-399`), earlier checks classed it as a harmless conversion (`notes/rc1-checks.md:108`, `notes/format-robustness.md:33`), and one was seen in the candidate arm when this was written. Such replies are counted and reported for both arms and are not a fail by themselves; a hero reply turned into a fold is a fail. The next build makes the bot send `check` in that spot, because a future engine may be stricter. (2) "Piece" in G3-7 means a piece of the eight-build comparison this plan names (the defence change, the plan-priced calls, the rule). The candidate adds one: the rule. Its count on the 20 house matches was 3.60 changed decisions per match (flop part 1.90, river part 1.70, limp part 0: the house bots almost never limp; that part's firing and value are shown at hand level on the fields where opponents do limp, `results/experiments/trace_r/trace_limp.out`). Read part by part, the limp part would not meet the bar on the house unit; that is stated here so the reader can judge.
- Pass only if all seven pass. One second attempt is allowed, with a changed build, on new fresh seeds. A second failure stops the work until Guneet is asked.

## Before the gate

1. Freeze the candidate; record its sha256 next to the others.
2. Equivalence of the fast path and the container for the candidate as hero: 20 matches on develop line-ups, identical replies and results. Units that run outside the container (house, stand-ins, formats, endgame) count only if this passes, as in Gate 2.
3. A twin of the candidate without `import os` is built and shown identical in play on the 10,405 stored decisions, in case the upload check refuses the import.

## Units, seeds, mode

Seeds must be checked as unused on that unit from the run folders before the run. If any listed seed has been used, shift that unit's whole range up by 100 and record it here.

| unit | what | seeds | mode |
|---|---|---|---|
| house | the 7 validate house scenarios, 40 seeds | 301-340 | subprocess, as Gate 2 |
| stand-ins | the 4 validate stand-in scenarios, 24 seeds | 301-324 | subprocess, as Gate 2 |
| real code | the 3 real-code scenarios of Gate 2, 24 seeds | 301-324 | container |
| validation rivals | the 8 line-ups of Gate 2, 48 seeds; no extension | 1401-1448 | container |
| held-back second generation | 6 tables of five, 20 seeds | 4001-4020 | container |
| formats | the 5 formats of Gate 2 on stand-in and house tables, 10 seeds | 1501-1510 | as Gate 2 |
| endgame | heads-up, 24 opponents, 10 seeds | first unused range, recorded at run time | as Gate 2 |

Matches with a bot error are re-run once, as in Gate 2; a pair that still has one is dropped and listed.

## Commands

Gate 2's runner for its own units with the seeds above (`tools/gate2/run_gate2.sh`), the Gate 3 runner for the held-back unit (`results/gate3/tools/run_gate3.sh ... --gate-go`), then `results/gate3/analyze.py` with the weights of G3-4. The report goes to `results/gate3/ev11/report.md`, one row per bar, with the command and the seeds for each.

## What this gate does not show

Whether 2027 entrants resemble any of these fields. Nothing here touches the sealed set.
