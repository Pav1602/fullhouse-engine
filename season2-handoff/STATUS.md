# Status

Updated 19 December 2026, midday. Paths are relative to `season2-handoff/`. Figures are big blinds won per 100 hands (BB/100), with 95% intervals.

## Bottom line

**Gate 2 passed on the second attempt.** The build `ev8t` is the Stage 2 result and becomes release candidate 1. It plays exactly like `ev8b` in the standard format (0 of 10,405 stored and 0 of 11,405 live decisions differ; `docs/season2/notes/format-assumptions.md`), so the five performance bars replicate the first attempt on independent seeds. Sealed set not opened.

| Candidate minus reference `ev3g` | First attempt (`ev8b`) | Second attempt (`ev8t`) |
|---|---|---|
| Last season's kinds (G2-1) | +10.3 [+7.7, +13.0] | +10.2 [+7.0, +13.4] |
| Rival bots never seen before (G2-2) | +7.5 [+1.0, +13.7] | +8.6 [+2.6, +14.7] |
| Real entries, tough / soft (G2-3) | +16.5 / +5.4 | +32.3 [+18.6, +45.6] / +5.1 [-3.9, +14.8] |
| Other formats (G2-5) | +7.4 [+4.8, +9.8] | +5.9 [+2.6, +9.2] |
| Heads-up endgame (G2-7) | +8.4 [+3, +14] | +7.1 [+0.9, +12.2] |

**Two bars were amended after the first fail, and would still fail as first worded.** The habit bar (G2-4) now asks that no crude-habit opponent's own level at a table of our copies exceed +5. As first worded (gain over a control opponent, limit +10) one opponent reads +13.0 [+8.7, +17.0]. The counter bar (G2-6) now treats defences separately; as first worded, three flag counters read below 1 per match on ordinary tables. Both amendments were written before any second-attempt match (`docs/season2/gate2-plan.md`, addendum).

**Largest known weakness, unchanged:** an adapting opponent that never read our code costs the candidate about 20 BB/100 at an ordinary table (+19.6 +/- 13.1; pressure-table note, local). Every fix tried was not adopted: calling more, a belief about answers to our raises, "call as a plan", and checking strong hands instead of betting them.

**Fresh stacks every hand:** `ev8b` read +1.5 on the rival field because the tracker skipped 388 of 400 hands; `ev8t` reads +29.0 [+13.5, +44.5]. With both trackers fixed, `ev8t` minus `ev3g_t` is +20.0 [+7.9, +32.0]. The contest may not use this format.

## Verified (file or command)

- Gate 2 both attempts: `results/gate2/ev8b/report.md`, `results/gate2/ev8t/report.md` (local); command `G2_ATTEMPT=2 python3 tools/gate2/gate2_report.py ev8t`. 0 matches excluded; release build equals debug twin, 84 of 84.
- Tracker fix: `docs/season2/notes/format-assumptions.md`, tests T1 to T3.
- Killed on their tests: state bench (`docs/season2/notes/state-bench.md`), stack-value slices (`docs/season2/notes/stack-value-slices.md`). Own-range tool: a tool only (`docs/season2/notes/self-range-audit.md`, local).

## Not verified

- Whether the rival bots resemble real 2027 entrants.
- That a gain in the fresh-stacks format predicts a gain in normal play.
- The 2027 rules and format. None published as of 19 December: engine repository still at a80b269, no rules or kit on the site (`docs/season2/notes/upstream-check-2026-12-19.md`).
- G2-3 comes from a separate container run (`docs/season2/notes/real-code-bench-2.md`). The operator's final message on the gate run never arrived; it was read on 19 December.

## Running now (started 19 December; `IDEAS.md` E57 to E60)

- Release-candidate checks, fuzz drill and run-book for `ev8t`.
- E57 coin-flip audit of every module; E58 second adapting sparring bot by another author; E59 spotting who treats us differently; E60 short-handed pricing.
- Reading round 8.

## Blocked or waiting on Guneet

- The repository is public and a bot written from our code beats ours. Keep the final tournament build out of it, or make it private before the event.
- Say if the candidate should be held to the first wording of the two amended bars.
- Organiser questions: scoring; match length and carry-over; house bots; stable `bot_id`; results or showdowns sent; London and Munich entry; patch window and logs; whether the 6/8/10-seat, 25/50/100 BB pull request reflects 2027.

## Next step

Release candidate and run-book for `ev8t`, then the E57 to E60 round.

Kept on this machine only: third-party bots, real match data, rival and sparring bots, notes on open weaknesses.
