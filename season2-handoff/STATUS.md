# Status

Updated 20 December 2026, 16:50. Paths are relative to `season2-handoff/`. Figures are big blinds won per 100 hands (BB/100) unless stated, with 95% intervals. Notes marked local are not in the public repository. "Strong" means two rival bots we wrote in about twenty minutes each. Mean place is out of 60 bots; lower is better.

## Bottom line

**(a) We have been weighing our tests the wrong way for this tournament.** A fast stand-in for the tournament simulation, built from the stored matches and reproducing the stored placings without tuning (5.76 / 14.6 / 27.6 against 5.71 / 15.4 / 27.0), gives the exchange rate: one BB/100 at tables full of strong bots is worth about 3 BB/100 at weak tables when a tenth of the field is strong, about 5 at a quarter, about 8 at a half (`results/experiments/exchange/exchange.md`, local; `tools/swiss_surrogate.py`). Going broke decides it: we go broke in about 87% of strong-table matches, and ten points off that is worth 6 to 8 BB/100 there. As the bot stands, the chance of first place is about 0.2% at best once a tenth of the field is strong. The bar used until now, "no harm on any field", rejects exactly the trades this tournament rewards.

**(b) Our own second bot would place better than our bot as the entry, if a tenth or more of the field is strong.** Stand-in simulation (the stored tournaments themselves give 5.7 / 15.4 / 27.0 for our bot and 3.6 / 7.9 / 14.7 for strong bot 2):

| Share of field that is strong | Our bot | Strong bot 2 alone | Perfect hybrid |
|---|---|---|---|
| 10% | 5.75 | 3.98 | 3.39 |
| 25% | 14.57 | 8.24 | 7.49 |
| 50% | 27.62 | 14.64 | 14.15 |

At all-weak tables we earn +85 against its +32 to +58 and go broke 9% of the time against its 31 to 37%; at all-strong tables we make -16 to -18 and go broke 90%, it makes about +3 and goes broke 66% (`results/experiments/exchange/hybrid.md`, local). A hybrid that plays as us at weak tables adds about half a place, and only if it almost never takes a strong table for a weak one. Caveats: "strong" is our guess at 2027 entrants; the simulation shifts stored results and replays nothing; with no strong bots in the field ours is the better entry. A direct measurement of four entries on the same seeds is running (our bot, strong bot 2, and the two crosses by street).

**(c) Why we go broke at strong tables** (bust index in the original form, 360 matches, all reproduce exactly; `results/experiments/trace_bust/HAND_INDEX.md`, local). The hands that bust us are mostly not mistakes: in the three largest groups the bot's own numbers are on the right side of the truth in 96% or more of decisions and those decisions earn overall. The stack is gone before the bust hand: median 100 BB a hundred hands earlier, 20 to 30 BB at the bust. So the loss is a style of play, not a bug (which part of the game: local file), which is why (b) is the direction.

**(d) The hand-level traces of this afternoon stand** (previous status, same day 16:00): the three-decision rule's gain sits in two of its decisions; the defence change earns against weak bots and loses against strong, the wrong way round under (a), so it stays out; plan-priced calls stay out; trims unchanged. Since then, one family of rules earns heavily on the weak and calm fields and loses at the two strong tables (figures local); the cause of the strong-table loss is named from the strong bots' own code; five ways of letting the bot tell the tables apart during a match failed on the bar set for them, and three of those are worth re-reading under (a) (`results/experiments/trace_ledger/`, `results/experiments/trace_us/FINDINGS.md`, local).

**(e) New measuring tool.** `tools/forkhand.py` replays any single changed hand from an identical state, so every changed hand is measured cleanly, not only the first per match. Same bot on both sides: 0 differences and 50 of 50 forced replays identical. On the trims it reproduces the first-hand figures match for match and gives about 2.5 times the information per machine hour.

**(f) Two lines from here.** Safe line, unchanged: the rule-only candidate goes through the final test as written; its sandbox checks passed and the reference half of the test finishes about 20:00. New line: an entry judged by tournament place, starting from (b). Neither waits on the other.

**(g) The release candidate is still `ev8u`** until a test says otherwise.

## Verified

- Stand-in simulation reproduces the stored placings inside their own 95% bands, and the share of our matches at all-strong tables (0.31 / 0.21 / 0.29 against 0.29 / 0.21 / 0.28).
- All re-run matches behind (c) and (d) reproduce stored results exactly (about 6,500).
- Candidate at half a core in the sandbox: no errors or time-outs, slowest decision 160 ms (`results/experiments/ev11prep/summary.txt`, local).

## Not verified

- (b) by direct play: running. Whether strong bot 2 holds up on last season's real code and the stand-ins is not known; it has never been the hero there.
- Where strong bot 2's code came from, line by line, before it could be entered: being checked.
- Whether 2027 entrants resemble our strong bots. No 2027 rules are published.
- One replay check failed under heavy machine load (4 of 10,405 decisions, once); likely a wall-clock cap in the base bot, not proven.

## Running now

- Four entries on the same seeds, seven fields. Final test, reference arm, blind.
- The rule: per-decision split at strong tables, bust trace, two-decision variant.
- A build with one stale value table brought up to date, measured with the replay tool.

## Waiting on Guneet

- **Which entry, and how many.** If two entries are allowed, the natural pair is our bot (best if the field is like last season's) and the tournament-weighted one (best if a tenth or more is strong). If only one, it turns on what you expect the field to be.
- The repository is public: keep the final build out of it, or make it private.
- The organiser email (`docs/season2/organiser-email-draft.md`, local, 14 questions): entries per team, a patch window with logs, stable bot ids, what a bracket match is. Only you can send it.

## Next step

Read the four-entry measurement. If it confirms (b), build the tournament-weighted entry from the second bot outward, adding our own decisions only where they pay at hand level under the exchange rate in (a), and write its test plan before any validation bot is seated.
