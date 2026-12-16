# Status

Rewritten 16 December 2026, 20:35 UTC; updated at shutdown, 21:08 UTC. Gate 1 passed; Stage 2 in progress; Gate 2 not yet attempted. Paths are relative to `season2-handoff/`; notes are in `docs/season2/notes/`. Pushed to `origin season2` up to `a7d8f81`.

## Bottom line

**The reference build is still `ev3g`.** It beats last season's field by a wide margin, keeps about 40% of that edge against a field that has caught up, and goes broke too often there. **Two candidates for the next reference are frozen and under test: `ev8b` (four new pieces) and `ev8c` (the same without the audit's corrections).** Neither has yet run against last season's real entries or the validate set.

| Opponents | skantbot8 | `ev3g` | Source |
|---|---|---|---|
| Held-out validate set, last season's kind | baseline | +40.9 [37.9, 44.1] better | `gate1.md` (build `ev2g`) |
| Five real entries, tough table, container | +8.3 | +57.7 and +61.3, busts 36% and 29% | `real-code-bench-2.md` |
| Eight bots by simulated rival teams, container | -1.9, busts 66% | +14.4 [5.3, 23.1], busts 62%; paired +16.3 [4.3, 27.1] | `forecast-field-v1.md` |
| Heads-up, 300 BB each, 24 opponents | +34.8 | +57.6 [51, 64] | `format-robustness.md`, "Endgame bench" |

All figures are BB/100 with 95% intervals. What 16 December established:

- **Why it busts** (`bust-autopsy-ev3g.md`, `forecast-bust-autopsy.md`): after the flop, where its stack goes in, it believes 0.63 equity and has 0.19. Preflop all-ins are close to fair.
- **A stack's worth depends on the field** (`forecast-autopsy.md`, F1): an all-in for 100 BB breaks even at 0.62, 0.45, 0.39 by hand 50, 100, 150 against the rival bots and at 0.74, 0.62, 0.58 on last season's tough table. So no survival margin is built; the equity estimate is fixed instead.
- **Real matches are decided short-handed** (`phase-profile.md`): in 53 complete 800-hand matches 44% of hands were heads-up, 26% three-handed, and 38 ended with one bot holding everything.
- **A sparring bot written from our code took +84 from five copies of `ev3g`** (`pool/forecast/x01_counter/LEAKS.md`, local only). The repository is public.

## The pieces, each behind a flag

| Piece | Evidence | Verdict |
|---|---|---|
| Hold rule v2 (`ev6`) | bars H2 to H4 pass; realised equity 0.557 against 0.542 predicted, 221 called (`ev-engine-v3.md`) | accepted |
| Answer a re-raise by the opponent's implied range (`ev_def3=v2`, `ev7b`) | sparring bot +81 to -10 ± 22; rival field -0.3 [-5.7, 4.7] over 48 seeds (bar +3 not met); v1 lost with deep stacks | a defence, not an earner; goes in if its no-harm run passes (running) |
| Audit corrections, pooled start (`ev4p`) | rival field, with hold: +7.8 [0.2, 15.6] over 34 seeds; alone in container +5.9 [-4.0, 16.9]; reference table about -1 (`ev-formula-audit.md`) | earns six-handed; short-handed cost unknown |
| Calibrated equity at stack-risk decisions (`eq_cal=veto`, `ev6q_veto`) | rival field +6.8 [1.0, 12.4] over 96 seeds, busts 56% to 48%; heads-up 300 BB +4.0 [1, 7], +13.5 against rival bots (`eq-cal-v1.md`) | passes its bar; no-harm on last season's tables running |
| Combined `ev8a` (first three) | rival field +7.3 [-0.1, 15.0] over 36 seeds, busts 53% against 59%; heads-up 300 BB +5.0 [-2, 12] | superseded by `ev8b`, `ev8c` |
| `ev8b`, `ev8c` | first sparring bot at five copies: -25.0 (it busts 20 of 20) and -2.5 ± 26 (`mirror-x01.md`, local) | under test |

A second sparring bot, written against `ev8b`, takes +35.6 ± 25.4 from five copies, with no single line proven (`pool/forecast/x02_counter/LEAKS.md`, local). At the same table a rival bot that has not read our code makes +1.3 ± 25.6 and `ev3g` makes -9.8 ± 17.3, so that gain is knowledge of our source. One preflop rung loses money against it and is the first fix; the list is in `pool/forecast/x02_counter/NEXT_FIXES.md` (local until closed).

Rejected or parked today: a preflop commitment check (-0.6 [-2.2, 0.8]); the seat-count fix in the base logic (-2.6 [-8.7, 3.2] and +0.9 [-4.4, 6.3]: unproven, off); shove-or-fold tables (-0.28 [-0.68, 0.13]); a short-stack rule (no measurable cost to fix); bigger bets against callers (does not transfer). The two postflop bets are parked: no harm against last season's kinds (about +3, wide) but every crude opponent gains more against five copies with them, the one that raises every bet by +18.9 [3.2, 34.1] (`ev-postflop-v1.md`).

## Verified

| Claim | Evidence |
|---|---|
| skantbot8's opponent model never ran in the real event | replay reproduces 2,841 of 2,841 real decisions (`tools/replay_s1/run_all.sh`) |
| Flags off change nothing | 0 of 10,405 stored replies differ, for every build above |
| Our builds are deterministic under load | 0 time-guard hits, worst decision 0.06 s; run-to-run differences came from one opponent's set ordering, now pinned with `PYTHONHASHSEED=0` (`mirror-x01.md`, local) |
| Subprocess bench equals the container | 24 of 24 and 168 of 168 matches (`gate1.md`) |

## Not verified

- The new pieces against last season's real entries (container queue running: `ev8b`, `ev8c`, `ev8a`, `ev6`, `ev4p`, `ev7b`; bar: not below -3).
- Anything on the validate set, the validation half of the rival bots (t02, t04, t07, t10: never seated with our bot) or sealed.
- Whether the rival bots resemble real entrants: they are our own agents' guesses. Their bust rates match last season's logs.
- `ev6`, `ev7b` and `ev8a` to `ev8c` also carry the first squeezed-pot defence, which read about -2.3 on real entries; its redesign is not finished.
- The 2027 format: no rules, kit or dates published; "6/8/10 seats, 25/50/100 BB" comes from an unreviewed pull request by a personal account.

## Next

1. Choose between `ev8b` and `ev8c`: direct paired difference on the rival field, the endgame bench, the real-entry container run.
2. Gate 2 with the winner (plan, runner and fresh seeds are ready: `docs/season2/gate2-plan.md`; the plumbing check gives a paired difference of exactly zero): validate set on fresh seeds, the four validation rival bots, both sparring bots, every counter above zero. Sealed stays closed until then.
3. Second-round fixes from the second sparring bot, weighted towards habits an opponent can learn from the action log alone; then a third sparring bot.
4. A second generation of rival bots, patched after seeing league results.

## Stopped at shutdown (16 December, 21:08 UTC): how to resume

Every bench was stopped mid-queue when the machine was shut down. Finished matches are on disk; the unfinished ones re-run from the same queue files with the same seeds. Nothing below was judged on partial data except where marked interim.

| Job | State | Resume from |
|---|---|---|
| `ev8b` against `ev8c` on the rival field, with leave-one-out arms | interim at 36 seeds for `ev8a`; `ev8b`, `ev8c` arms part-run | `results/experiments/ev8/queue1.sh`, `queue2.sh`, `analyze_ev8.py` |
| Endgame bench for `ev8b`, `ev8c` | part-run; `ev8b` heads-up 300 BB reads +8.4 [3, 14] over `ev3g` on the rows stored (interim) | `results/experiments/fmt2/endgame_run.py --build <folder>` |
| Real entries in the container, six builds | part-run | `docs/season2/notes/real-code-bench-2.md`, its queue |
| `eq_cal` no-harm (Q4) and the calls-only variant | part-run | `results/experiments/eqcal/queue.txt` |
| `ev_def3` v2 no-harm (D4) and the last rival-field block | part-run; note section not yet written | `results/experiments/ev3/queue.txt` |
| Audit corrections' remaining arms, squeeze defence v2 | part-run | `results/experiments/ev4/queue.txt` |
| Pricing of the self-auditing rung (IDEAS E43) | offline analysis, unfinished | `results/experiments/rungaudit/` |
| River bet size (`ev8r`) | built and checked, not benched; bars R2 to R4 on file | `results/experiments/ev8r/frozen/` |
| Gate 2 | ready, not started; waits for one named build | `tools/gate2/run_gate2.sh <build>` |

## Blocked

Nothing.

## For Guneet

- The repository is public and a bot written from our code beat the old build badly. The ranked lists of open holes are kept out of the pushed files. Suggest keeping the final tournament build out of the public repository, or making it private before the event.
- Questions for the organisers: scoring; match length and carry-over; house bots at the tables; whether `bot_id` is stable; whether results or showdowns are sent; entering both London and Munich; a patch window and released logs; whether the 6/8/10-seat, 25/50/100 BB pull request reflects 2027.
