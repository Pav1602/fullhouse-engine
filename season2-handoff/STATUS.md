# Status

Updated 18 December 2026, evening. Paths are relative to `season2-handoff/`. Figures are big blinds won per 100 hands (BB/100), with 95% intervals. Story: `PROGRESS.md`.

## Bottom line

**Gate 2, first attempt, failed.** Gate 2 is the check on opponents our candidate build `ev8b` had never met, with seven bars fixed beforehand. It passed all five bars that measure plain winning against the reference build `ev3g`. It failed two bars that measure something else:

- A robustness bar: against five copies of our bot, one of three crude-habit opponents gained +15.7 [+8.9, +23.8] over a normal opponent, against a limit of +10.
- A counter bar: three modules changed fewer than one decision per match. They are defences, which stay quiet when nobody attacks. The plan says openly that this bar was amended after the fail (`docs/season2/gate2-plan.md`, "Second attempt").

**What `ev8b` is worth on unseen opponents, against `ev3g`:** last season's kinds +10.3 [+7.7, +13.0]; rival bots never seen before +7.5 [+1.0, +13.7], with fewer busts (0.635 against 0.674); last season's real entries +16.5 [+6.4, +26.7] at a tough table, +5.4 [-3.0, +14.3] at a soft one; other formats +7.4 [+4.8, +9.8]; heads-up endgame +8.4 [+3, +14]. The sealed set is not opened.

**Largest known weakness, in general terms:** an adaptive opponent that never read our code and learns from play alone costs the candidate about 20 BB/100 at an ordinary table (+19.6 +/- 13.1). Each half of its play costs us about 10 to 14 alone. Four fixes were tried; none earned a place. New rule: a defence is judged on our own seat's damage, not on what the attacker loses.

## Verified (command or file)

| Claim | Evidence |
|---|---|
| Gate 2 figures above | `results/gate2/ev8b/report.md`; run with `tools/gate2/run_gate2.sh results/experiments/ev3/frozen/ev8b ...` |
| Release build equals its debug twin | 84 of 84 matches identical (same report) |
| Adaptive-opponent cost | `docs/season2/notes/mirror-x01.md`, section 9 (local) |
| Older steal rule is worse | -2.5, -1.1, -2.3 (`docs/season2/notes/ev8-combined.md`) |
| Belief fix and "call as a plan" rejected | `docs/season2/notes/exploit-lag-pricing.md` (-1.63 [-3.08, -0.40]); `docs/season2/notes/eq-cal-v1.md`, section 7 (-1.06 against a bar of -1.0) |

## Not verified

- Whether the rival bots resemble real 2027 entrants. They are our own agents' guesses.
- The real-entry figures come from a separate container run (`docs/season2/notes/real-code-bench-2.md`), not re-run by the gate.
- The 2027 rules and format. None published as of 18 December (`docs/season2/notes/upstream-check-2026-12-18.md`).

## Running now

- **Fix for the failed habit.** Priced by replay before it is built, as the plan requires.
- **Own-range tool (IDEAS E52).** Runs every card pair through our own bot to list the spots an attacker would find.
- **Tracker fix `ev8t` (IDEAS E53).** When stacks do not carry over between hands, our opponent tracker skips 386 of 400 hands, so the adaptive layer sat idle (`ev8b/bot.py:3431`, `:4119`).
- **Fresh-stacks queue.** `bench/reset_runner.py` plays every hand from full stacks. First reading, rival field: `ev3g` -44.6 [-85.0, -4.2], `ev8b` -9.6 [-51.0, +31.8], paired +35.0 [+22.2, +47.7]. The contest may not score this way.

## Blocked or waiting on Guneet

- **The repository is public.** A bot written from our code beats ours. Keep the final tournament build out of it, or make the repository private before the event.
- **Questions for the organisers:** scoring; match length and carry-over; house bots; stable `bot_id`; whether results or showdowns are sent; entering London and Munich; a patch window and logs; whether the 6/8/10-seat, 25/50/100 BB pull request reflects 2027.

## Next step

Second attempt at Gate 2: `ev8b` plus the habit fix, on seeds the first attempt did not use, other bars unchanged, G2-6 as amended. If it fails, work stops and Guneet is asked.

Records: `EXPERIMENTS.md`, `IDEAS.md`, `docs/season2/notes/`. Kept on this machine only: third-party bots, real match data, rival and sparring bots, notes on open weaknesses.
