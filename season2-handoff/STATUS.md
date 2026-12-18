# Status

Rewritten 18 December 2026, 13:40 UTC. Gate 1 passed; Stage 2 in progress; Gate 2 ready but not started. Paths are relative to `season2-handoff/`; notes are in `docs/season2/notes/`. Figures are big blinds per 100 hands (BB/100) with 95% intervals.

**The full story so far, in plain English, is in `PROGRESS.md`.** This page is the current state only.

## In plain words

We have a bot that beats last season's bot (skantbot8) on every field we can test. Its weak point was going broke too often against stronger opponents. A new version that fixes most of that is built and is winning its tests; it has one more check to pass before it faces the held-back opponents (Gate 2). A red-team bot that read our code can still beat it, by less than half of what it took from the old version, and we know which move it attacks first.

Names used below: `ev3g` is the current reference build. `ev8b` is the candidate (four new pieces). `ev8c` is the same without one piece (the audit's corrections). The "rival field" is eight bots our own agents wrote as stand-ins for teams that have caught up. A "sparring bot" is a red-team bot written with full knowledge of our code.

## Bottom line

| Opponents | skantbot8 | `ev3g` (reference) | `ev8b` (candidate) against `ev3g` |
|---|---|---|---|
| Held-out set of last season's kind | baseline | +40.9 [37.9, 44.1] better (measured on its predecessor `ev2g`, `gate1.md`) | not run: this is Gate 2 |
| Five real entries from last season, tough table | +8.3 | +57.7 and +61.3 (`real-code-bench-2.md`) | running in the container |
| Rival field, six players | -1.9, busts 66% | +14.4 [5.3, 23.1], busts 62% (`forecast-field-v1.md`) | +8.9 [2.1, 16.1] over 48 seeds, busts 59% to 51% (`results/experiments/ev8/`) |
| Heads-up, 300 BB, 24 opponents | +34.8 | +57.6 [51, 64] | +8.4 [3, 14]; against rival bots +15.7 [6, 27] (`format-robustness.md`, "Endgame bench") |
| First sparring bot, five copies of our build | | it wins +85.8 ± 24.9 (+81.1 ± 25.5 on the first, unpinned run) | it loses 25.0 and busts in 20 of 20 (`mirror-x01.md`, local) |
| Second sparring bot (written against `ev8b`) | | | it wins +35.6 ± 25.4; a rival bot that has not read our code makes +1.3 ± 25.6 |

`ev8b` beats `ev8c` by +6.4 [0.8, 12.4] on the rival field, so the audit's corrections stay in. In the endgame bench the two are about level.

## The pieces in the candidate

| Piece | What it does | Evidence | Verdict |
|---|---|---|---|
| Hold rule v2 | calls or raises a further raise by the range the raiser's frequency implies | realised equity 0.557 against 0.542 predicted (`ev-engine-v3.md`) | accepted |
| Re-raise answer v2 (`ev_def3`) | same idea when our open is re-raised | sparring bot +81 to -10; rival field -0.3 [-5.7, 4.7] | a defence, not an earner; no-harm run in progress |
| Audit corrections (`ev4p` flags) | fixes to the value formulas of the preflop exploits | `ev8b` minus `ev8c` +6.4 [0.8, 12.4] | in |
| Calibrated equity (`eq_cal=veto`) | corrects the bot's overrated hand strength where its stack is at risk | rival field +6.8 [1.0, 12.4] over 96 seeds, busts 56% to 48% (`eq-cal-v1.md`) | in; no-harm run in progress |
| Squeezed-pot defence v1 | carried by every build since `ev6` | about -2.3 on real entries | to be replaced by v2 (under test) |

## Decided since the last rewrite

- **The self-auditing exploit (IDEAS E43) is rejected.** Replayed on stored matches it saves +0.01 against the rival field and costs 2.25 against last season's kinds (`rung-audit-pricing.md`, local).
- **Why the candidate still loses to the second sparring bot:** one preflop exploit holds a wrong picture of how that bot responds, and keeps it for dozens of firings although every action is visible. A trace of what it counts is running; the fix will be to the measurement (details in `rung-audit-pricing.md`, local).
- **Two postflop bets are parked:** every crude opponent gains more against them, one by +18.9 [3.2, 34.1] (`ev-postflop-v1.md`).
- **One river bet size for every hand** is built and checked, not yet benched (`results/experiments/ev8r/`).
- **Season 2 rules:** none published as of 18 December (`upstream-check-2026-12-18.md`).

## Verified

| Claim | Evidence |
|---|---|
| skantbot8's opponent model never ran in the real event | replay reproduces 2,841 of 2,841 real decisions (`tools/replay_s1/run_all.sh`) |
| Switches off change nothing | 0 of 10,405 stored replies differ, for every build above |
| Our builds are deterministic | 0 time-guard hits, worst decision 0.06 s; opponents' set ordering is pinned with `PYTHONHASHSEED=0` |
| Subprocess bench equals the container | 24 of 24 and 168 of 168 matches (`gate1.md`) |

## Not verified

- `ev8b` against last season's real entries, and its no-harm run on last season's kinds (both running).
- Anything on the held-out validate set, the four held-back rival bots (t02, t04, t07, t10) or sealed. That is Gate 2.
- Whether the rival field resembles real entrants: the bots are our own agents' guesses.
- The 2027 format.

## Next

1. Name the candidate when the no-harm run is in (rule fixed beforehand: `ev8b` unless it is below `ev8c` by more than 2 on last season's kinds). Extend the rival field to 120 seeds, once.
2. Gate 2 on that one build: seven bars in `docs/season2/gate2-plan.md`, about 3 hours of machine time.
3. Fix that exploit's measurement once the trace is in; bench the river bet size.
4. A third sparring bot that learns from the action log only, then a second generation of rival bots.

## Running now (18 December)

Restarted after the shutdown of 16 December; each job re-runs only unfinished matches on the same seeds.

| Job | Matches at once | Files |
|---|---|---|
| `ev8b`, `ev8c` no-harm units, then rival field to 120 seeds | 8 | `results/experiments/ev8/` |
| Real entries in the container: `ev8b`, `ev8c`, then four older builds | 4 | `real-code-bench-2.md` |
| `eq_cal` no-harm and calls-only variant | 4 | `results/experiments/eqcal/` |
| `ev_def3` v2 no-harm and last rival-field block | 4 | `results/experiments/ev3/` |
| Squeeze defence v2 and the audit's remaining arms | 2 | `results/experiments/ev4/` |
| Trace of that exploit's measurement | 8 matches in all | `results/experiments/rungaudit/` |

## Where everything is recorded

`PROGRESS.md`: everything done so far, in plain English. `EXPERIMENTS.md`: every experiment with command, seeds and result. `IDEAS.md`: every idea with its verdict. `docs/season2/notes/`: the working notes. `docs/season2/gate2-plan.md`: the next gate. Kept on this machine only: third-party bots, real match data, the rival and sparring bots (`pool/forecast/`), and the notes that list holes not yet closed.

## Blocked

Nothing.

## For Guneet

- The repository is public and a bot written from our code beats ours. Suggest keeping the final tournament build out of it, or making it private before the event.
- Questions for the organisers: scoring; match length and carry-over; house bots; whether `bot_id` is stable; whether results or showdowns are sent; entering both London and Munich; a patch window and logs; whether the 6/8/10-seat, 25/50/100 BB pull request reflects 2027.
