# Status

Updated 18 December 2026, 13:55 UTC. Gate 1 passed; Stage 2 in progress; **Gate 2 is running on `ev8b`, no result yet.** Paths are relative to `season2-handoff/`; notes are in `docs/season2/notes/`. Figures are big blinds per 100 hands (BB/100) with 95% intervals.

**The full story so far, in plain English, is in `PROGRESS.md`.** This page is the current state only.

## In plain words

We have a bot that beats last season's bot (skantbot8) on every field we can test. Its weak point was going broke too often against stronger opponents. A new version that fixes most of that is built and has won every test on the opponents we develop against; it is now facing the held-back opponents (Gate 2). A red-team bot that read our code can still beat it, by less than half of what it took from the old version, and we know which move it attacks first.

Names used below: `ev3g` is the current reference build. `ev8b` is the candidate (four new pieces). `ev8c` is the same without one piece (the audit's corrections). The "rival field" is eight bots our own agents wrote as stand-ins for teams that have caught up. A "sparring bot" is a red-team bot written with full knowledge of our code.

## Bottom line

| Opponents | skantbot8 | `ev3g` (reference) | `ev8b` (candidate) against `ev3g` |
|---|---|---|---|
| Held-out set of last season's kind | baseline | +40.9 [37.9, 44.1] better (measured on its predecessor `ev2g`, `gate1.md`) | Gate 2, running |
| Last season's kinds, develop tables, seeds 501-520 | | reference | stand-ins for real bots +9.9 [5.0, 14.7], busts 18.5% to 12.1%; house and reference +14.3 [10.5, 17.9], busts 20.7% to 12.1% (`results/experiments/ev8/`) |
| Five real entries from last season, tough table | +8.3 | +57.7 and +61.3 (`real-code-bench-2.md`) | +16.5 [6.4, 26.7] tough, +5.4 [-3.0, 14.3] soft; busts 28.5% to 22.9% on tough (Gate 2's third bar: met) |
| Rival field, six players | -1.9, busts 66% | +14.4 [5.3, 23.1], busts 62% (`forecast-field-v1.md`) | +8.9 [2.1, 16.1] over 48 seeds, busts 59% to 51% (`results/experiments/ev8/`) |
| Heads-up, 300 BB, 24 opponents | +34.8 | +57.6 [51, 64] | +8.4 [3, 14]; against rival bots +15.7 [6, 27] (`format-robustness.md`, "Endgame bench") |
| First sparring bot, five copies of our build | | it wins +85.8 ± 24.9 (+81.1 ± 25.5 on the first, unpinned run) | it loses 25.0 and busts in 20 of 20 (`mirror-x01.md`, local) |
| Second sparring bot (written against `ev8b`) | | | it wins +35.6 ± 25.4; a rival bot that has not read our code makes +1.3 ± 25.6 |

`ev8b` beats `ev8c` by +6.4 [0.8, 12.4] on the rival field, +4.7 [0.6, 8.7] on the stand-ins and +6.5 [3.3, 9.7] on house and reference, so by the rule fixed beforehand `ev8b` is the one build sent to Gate 2. In the endgame bench the two are about level.

## The pieces in the candidate

| Piece | What it does | Evidence | Verdict |
|---|---|---|---|
| Hold rule v2 | calls or raises a further raise by the range the raiser's frequency implies | realised equity 0.557 against 0.542 predicted (`ev-engine-v3.md`) | accepted |
| Re-raise answer v2 (`ev_def3`) | same idea when our open is re-raised | sparring bot +81 to -10; rival field -0.3 [-5.7, 4.7] | a defence, not an earner; own no-harm run still in progress |
| Audit corrections (`ev4p` flags) | fixes to the value formulas of the preflop exploits | `ev8b` minus `ev8c` +6.4 [0.8, 12.4] | in |
| Calibrated equity (`eq_cal=veto`) | corrects the bot's overrated hand strength where its stack is at risk | rival field +6.8 [1.0, 12.4] over 96 seeds, busts 56% to 48% (`eq-cal-v1.md`) | in. Alone it missed its no-harm bar on house and reference, -5.5 [-14.2, 2.9] over 20 seeds; its changed decisions cost 1.1 there and the full build reads +14.3 on the same kind of tables, so the miss is read as noise. It does fold too much to opponents who bet very often; a version that reads the bettor's frequency (`veto2`) is under test |
| Squeezed-pot defence v1 | carried by every build since `ev6` | about -2.3 on real entries | v1 loses 300 to 500 chips each time it fires against real entries. v2 missed two of its bars (-1.5 and -1.7 on real entries against a bar of -1.0), so it is not adopted; the next build carries no squeeze defence |

## Decided since the last rewrite

- **A sparring bot that never read our code found a hole from play alone (IDEAS E44).** An average bot in itself, it earned +28.5 [9.7, 47.3] from adapting at a table of five copies of `ev8b`, using lines that became usable between hands 150 and 250. Two suspected causes were priced offline and ruled out (calling more at the field's price; tighter calls before the flop: IDEAS E18, E48). A defence is being built (`eq_cal=both`); its bars are fixed (details local).
- **On last season's real entries the whole gain is the calibrated-equity piece:** `ev8a` (the same build without it) reads -1.0 on the tough table, `ev8b` +16.5.
- **That piece's trimming of our own bets loses money decision by decision** on the three fields where it can be measured (-4.5 [-6.4, -2.8] on the rival field; the part that stops calls earns +3.6). A build without the trims, `ev8d`, is frozen and under paired test, including on real entries.
- **The self-auditing exploit (IDEAS E43) is rejected.** Replayed on stored matches it saves +0.01 against the rival field and costs 2.25 against last season's kinds (`rung-audit-pricing.md`, local).
- **The hole the second sparring bot uses is priced and parked (IDEAS E46).** One preflop exploit measures the opponent's response over situations the sparring bots treat differently. Three corrections were replayed on stored matches: two save 1.1 to 2.2 against the sparring bots and cost 1.4 to 5.1 against last season's kinds; the third does nothing, because one copy of our bot uses that exploit only two or three times per opponent per match. So the five-copy table overstates the hole about fivefold (`reraise-belief-trace.md`, local).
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

- Anything on the held-out validate set, the four held-back rival bots (t02, t04, t07, t10) or sealed. That is Gate 2.
- Whether the rival field resembles real entrants: the bots are our own agents' guesses.
- The 2027 format.

## Next

1. Gate 2 on `ev8b`: seven bars in `docs/season2/gate2-plan.md`, all fixed beforehand. The hardest is +5 with the interval above zero against the four held-back rival bots. Report to `results/gate2/ev8b/`.
2. Next build, each piece only if it passes its own bar: `veto2`, squeeze defence v2, the single river bet size.
3. A third sparring bot that may not read our code and learns from play alone (being written); it shows which holes a real rival can find, and how fast. Then a second generation of rival bots.

## Running now (18 December)

Other jobs are throttled while the gate runs.

| Job | Matches at once | Files |
|---|---|---|
| Gate 2 on `ev8b` | 6, plus 3 in the container | `results/gate2/ev8b/` |
| Real entries in the container: `ev8b`, `ev8c`, squeeze v2, then four older builds | 3 | `real-code-bench-2.md` |
| Rival field to 120 seeds (`ev3g`, `ev8b`, `ev8c`) | 2 | `results/experiments/ev8/` |
| `eq_cal=veto2` bars | 2 | `results/experiments/eqcal/` |
| `ev_def3` v2 no-harm and last rival-field block | 2 | `results/experiments/ev3/` |
| The audit's remaining arms | 1 | `results/experiments/ev4/` |
| Third sparring bot (black box) | 1 | `pool/forecast/x03_blackbox/` (local) |

## Where everything is recorded

`PROGRESS.md`: everything done so far, in plain English. `EXPERIMENTS.md`: every experiment with command, seeds and result. `IDEAS.md`: every idea with its verdict. `docs/season2/notes/`: the working notes. `docs/season2/gate2-plan.md`: the next gate. Kept on this machine only: third-party bots, real match data, the rival and sparring bots (`pool/forecast/`), and the notes that list holes not yet closed.

## Blocked

Nothing.

## For Guneet

- The repository is public and a bot written from our code beats ours. Suggest keeping the final tournament build out of it, or making it private before the event.
- Questions for the organisers: scoring; match length and carry-over; house bots; whether `bot_id` is stable; whether results or showdowns are sent; entering both London and Munich; a patch window and logs; whether the 6/8/10-seat, 25/50/100 BB pull request reflects 2027.
