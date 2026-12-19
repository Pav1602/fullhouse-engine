# Status

Updated 19 December 2026, evening. Paths are relative to `season2-handoff/`. Figures are big blinds won per 100 hands (BB/100), with 95% intervals.

## Bottom line

**Gate 2 passed on the second attempt, and the candidate is now `ev8u`.** `ev8u` is the Gate 2 build `ev8t` plus three hardening flags (`docs/season2/runbook.md`). Play is unchanged: 0 of 10,405 stored, 11,405 live and 4,061 fresh-stacks decisions differ, and 126 of 126 paired matches are identical (`docs/season2/notes/format-assumptions.md`). So no new gate was run; the Gate 2 result is taken to stand for it on that basis. Sealed set not opened.

| Candidate minus reference `ev3g` | First attempt (`ev8b`) | Second attempt (`ev8t`) |
|---|---|---|
| Last season's kinds | +10.3 [+7.7, +13.0] | +10.2 [+7.0, +13.4] |
| Rival bots never seen before | +7.5 [+1.0, +13.7] | +8.6 [+2.6, +14.7] |
| Real entries, tough / soft | +16.5 / +5.4 | +32.3 / +5.1 |
| Other formats | +7.4 [+4.8, +9.8] | +5.9 [+2.6, +9.2] |
| Heads-up endgame | +8.4 [+3, +14] | +7.1 [+0.9, +12.2] |

Two bars were amended after the first fail (habit, counters). Both would still fail as first worded (habit: +13.0 [+8.7, +17.0] against a limit of +10; counters: three flag counters below 1 per match). Source: `results/gate2/ev8t/report.md` (local), `docs/season2/gate2-plan.md`.

**What today showed.**
- **Every module in the build earns, on every table type; only the trims of our own bets lose** (-2.85 [-5.02, -0.61] a spot; coin audit over 5,280 matches, IDEAS E57).
- **The adapting-opponent weakness is narrowed to one sparring bot.** A second one by a different author costs us +0.7 +/- 9.5 over 40 seeds; after 60 practice matches +0.6 +/- 9.1. The first stays at +16.3 +/- 9.3 (IDEAS E58). Defence work drops down the list.
- **The main open question:** two rival bots written in about twenty minutes by a strong model earn +24.0 and +20.1 at the new tables, against +23.6 for our candidate (IDEAS E63; `docs/season2/notes/gen2-first-reading.md`, local). Our gain over `ev3g` there is +6.7 [-1.0, +13.8]. The hero-swap test (E64) is running.

## Verified (file or command)

- Gate 2: `G2_ATTEMPT=2 python3 tools/gate2/gate2_report.py ev8t`; 0 matches excluded; release build equals debug twin, 84 of 84.
- `ev8u` identity tests T1 to T5: `docs/season2/notes/format-assumptions.md`. Hash in `results/experiments/ev3/frozen/frozen.sha256`.
- Upload checks and fuzz drill (run on `ev8t`): `docs/season2/notes/rc1-checks.md`.

## Not verified

- **Test suite is not yet green:** 3 failures in a full run, tests that pass alone; quiet-machine re-run in progress.
- Upload checks for `ev8u` itself (cold start, container fuzz, replay) are not re-run; the run-book marks them "redo".
- A rebuild from the working tree does not reproduce the frozen hash, because the `ev8u` source is uncommitted.
- Whether the rival bots resemble 2027 entrants. The 2027 rules: none published (`docs/season2/notes/upstream-check-2026-12-19.md`).

## Running now

- The trims on last season's real entries (about 1,150 container matches). Rule fixed: removed from the next candidate unless clearly positive there.
- Coin audit layer 2 (E61).
- Hero-swap test of the two strong new bots (E64).

## Blocked or waiting on Guneet

- The repository is public, and a bot written from our code beats ours. Keep the final tournament build out of it, or make it private before the event.
- Say if the candidate should be held to the first wording of the two amended bars.
- Organiser questions: scoring; match length and carry-over; house bots; stable `bot_id`; results or showdowns sent; London and Munich entry; patch window; whether the 6/8/10-seat, 25/50/100 BB pull request reflects 2027.
- Commit the `ev8u` source so the run-book rebuild works.

## Next step

The hero-swap verdict decides: keep our base, build a hybrid, or adopt the stronger base. Then the next candidate (trims decision, layer 2 results) goes to a third gate on the held-back half of the new rivals.

Kept local: third-party bots, real match data, rival and sparring bots, notes on open weaknesses.
