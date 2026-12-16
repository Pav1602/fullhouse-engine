# Status

Rewritten 16 December 2026, about 18:15 UTC (Gate 1 passed; Stage 2 in progress). Paths are relative to `season2-handoff/`; notes live in `docs/season2/notes/`. Pushed to `origin season2` (commits `17712a4`, `922fdbf`).

## Bottom line

**The reference build is `ev3g`** (last season's bot + live opponent model + three preflop rungs + two format guards; `results/experiments/ev3/frozen/ev3g/`, hash in `bots/variants/MANIFEST.sha256`). It beats last season's field by a wide margin. What is not yet known is how it does against a field that has read the same public code, and today's work is aimed there.

| Opponents | `ev3g` level, BB/100 | Against |
|---|---|---|
| Held-out validate set (Gate 1, build `ev2g`) | +40.9 [37.9, 44.1] over skantbot8 | sealed look agrees: +39.0 [32.8, 45.2] (`gate1.md`, `sealed-look-1.md`) |
| Five real entries, tough table, container | +57.7 and +61.3 on two seed sets, busts 36% and 29% | `ev2g` +54.4; rung three adds +3.3 [0.7, 6.1] (`real-code-bench-2.md`) |
| Real entries, soft field, container | +64.0 and +69.8 | rung three -1.5 [-4.8, 1.1] |
| Ghosts of the seven known top finishers | +49.4 [41.4, 58.0], busts 27% | base +21.7, paired +27.7 [17.5, 38.1] (`real-data-finals-logs.md`) |
| Ghost field shifted one step (folds to a re-raise 58%, was 73%) | `ev2g` over base falls from +40.8 to +12.3 | `ghost-shift.md` |

Found on 16 December:

- **The rules' formulas had errors that no code test could catch** (`ev-formula-audit.md`; offline re-scoring, nothing yet run in the sandbox). Eight are certain. Rung one's value table returns 62 to 73% of the fold value in its own source rows, so its bar on an opener's fold rate is 0.04 to 0.19 too high, which is the band a shifted field moves into. Five steal cells fire at any fold rate, which is why the steal never shut off. Corrections are built behind flags and under test with bars fixed (`IDEAS.md` E33).
- **The hold rule failed through the lead's own specification error** (`IDEAS.md` E38): a share of an opponent's opening range was read as a share of all hands. Version 2 is under test.
- **The squeezed-pot defence costs about 2 against real entries** (-2.4 [-7.1, 1.8] tough, -2.3 [-6.3, 1.5] soft) although it closes the mirror hole (+22.8 to -5.6). Not adopted; a version that reads the squeezer's frequency is being built (E37).
- **First postflop evidence from real hands** (`real-data-postflop-exploits.md`): heads-up, a bet after a checked-through street gets a fold 68 to 76% of the time, worth +5.2 to +5.4 on held-out real bots; the raiser's flop bet +3.3. Both are built behind flags; at a table that never folds they stop (firings 2.71 to 0.06 per 100 hands) at a cost of -2.1 [-4.6, 0.4].
- **First test against simulated rival teams: the build still wins on average but goes broke in most matches** (`forecast-field-v1.md`; container, 24 fresh seeds, 288 matches per arm, no errors). Twelve bots were written by agents playing rival teams from public information only (`pool/forecast/`, local only; `IDEAS.md` E32). Against eight of them `ev3g` makes +14.4 [5.3, 23.1] and busts in 62% of matches; on a table of the five strongest, +4.2 [-3.6, 12.9] with 69% busts. When it survives it averages about +80, so each point of bust rate is worth about 1 BB/100. The third rung adds nothing there (-0.6 [-6.8, 6.0]). Openers fold to our re-raise 57% of the time (73% last season); our opens are re-raised 6.9 times per 100 hands and we fold 83% of those. In a league of the rival bots alone, one bot that weighs survival won by a wide margin with 2 busts in 15 matches; the rest bust in 8 to 13. Last season's bot makes -1.9 [-10.3, 7.3] there with 66% busts, so the edge over skantbot8 is +16.3 [4.3, 27.1]: about 40% of the +40.9 measured on last season's field (`results/experiments/forecast/fcmore.py fp2_skb8 fp2_ev3g`). The audit's corrections read +3.0 [-5.5, 12.4] on top (unresolved at 24 seeds).
- **A sparring bot written from our code takes +84.2 +- 24.4 from five copies of `ev3g`** (`pool/forecast/x01_counter/LEAKS.md`, local only; 117 matches). At a table with one `ev3g` and four reference bots it leaves `ev3g` on -9.0 (+52.7 with a harmless bot in that seat; 6 seeds). Its largest lines are all at nodes where we face a further raise before the flop (ranked list with file and line in that local file, kept out of the public repository until closed). The repository is public, so this is what a rival can do. Fixes: hold version 2 (accepted: 0.557 realised against 0.542 predicted equity over 221 called all-ins; build `ev6`) and the same range rule at the two other nodes (build `ev7`, under test).
- **Real matches are decided short-handed** (`phase-profile.md`): in last season's 53 complete 800-hand matches, 44% of hands were heads-up and 26% three-handed, and 38 ended with one bot holding everything. Endgame bench (`format-robustness.md`, 1,584 matches): heads-up at 300 BB `ev3g` makes +57.6 [51, 64] against +34.8 for skantbot8, three-handed +29.6 against +4.8; but against the rival bots heads-up it is level with skantbot8 and loses to the one that re-raises everything (-30 [-50, -10] at 100 BB).
- **Why it busts** (`bust-autopsy-ev3g.md`; 324 matches on last season's tables): at the decisions that commit its stack the bot believes it has 0.6 to 0.85 equity and has 0.1 to 0.4. Its own bets start 39% of busts, its raises 36%, its calls 22%; half of the preflop ones come with under 20 big blinds, where a probe shows it re-raising 40 to 80% of hands as if it were 100 deep (`results/experiments/solver/stage2/SUMMARY.md`). A margin rule is worth +9.8 and +5.5 with true equity and nothing with the bot's own estimate, so the estimate is the thing to fix (pricing running).
- **Shove-or-fold tables from the solver are sound but earn nothing against last season's pool** (-0.28 [-0.68, 0.13]; `preflop-solver.md`). Kept behind a flag.
- **Blinds and seat count now come from the game** behind `fmt_from_game` (build `ev3h`): 0 of 10,405 replies differ at the standard format; 2,739 of 2,739 rescaled requests agree; clean at 2 to 10 seats (`format-robustness.md`).

## Verified

| Claim | Evidence |
|---|---|
| skantbot8's opponent model never updated in the real event | replay reproduces 2,841 of 2,841 real decisions (`tools/replay_s1/run_all.sh`) |
| Subprocess runs equal the container; release and debug builds decide identically | 24 of 24 and 168 of 168 matches (`gate1.md`) |
| Flags off change nothing | 0 of 10,405 replies differ for every build above (`ev-engine-v3.md`, `ev-postflop-v1.md`, `format-robustness.md`) |
| Ghosts reproduce real habits | median gap 0.016 over 803 measures (`ghost-field-v1.md`) |
| The 46 match logs in a newly found entrant repository are already in our data | byte-identical, 0 new hands (`real-data-finals-logs.md`) |

## Not verified

- **Whether the forecast bots resemble real entrants.** They are our own agents' guesses. Their bust rates (60 to 87% among themselves) are in line with last season's 800-hand files (77% of entries finished on zero; being re-counted).
- **The audit's corrections.** Sized offline only (+6.2 house, -4.5 reference for the largest).
- **The 2027 format.** "6/8/10-max, 25/50/100 BB" comes from the description of an open pull request by a personal account; our `engine_2027/` is that pull request. Notes that call that account "the organisers" are unverified (`new-entrants-and-pr7-2026-12-16.md`). No rules, kit or dates are published (`upstream-check-2026-12-16.md`).
- **Short stacks.** The build is weak at 20 big blinds (+9.2); the solver's shove-or-fold tables have not reported.
- **Other blinds on house tables.** House bots carry a fixed 100-chip big blind, so only ghosts and reference bots can score them.
- Ghost callers hold stronger hands than real ones; the tough table is five entries from two authors.

## Stage 2 plan, in order

1. Stop going broke: a realistic equity estimate where a stack is at risk, a survival margin computed from the bot's own edge, and a short-stack rule (pricing and two record analyses running; `IDEAS.md` E34, E40).
2. Read the forecast field: who takes the chips and through which lines (`forecast-autopsy.md` when written), and what a rival who has read our code can take (white-box exploiter, E39).
3. Corrections from the audit (`ev4`): bars C1 to C5 on last season's tables, and at least +3 on the forecast field.
4. Short-handed play: real matches mostly end with two or three players left (E41); probe and record analysis running.
5. Postflop bets (`ev3s`, `ev3c`, `ev3sc`): no-harm and mirror bars, then the container.
6. Mirror again on the combined build.

Gate 2: the Stage 2 build beats `ev3g` on validate with fresh seeds (interval above zero, no scenario significantly below -5); no crude habit earns +10 against five copies; the edge holds on the validation half of the forecast field; every format variant carries over; all counters above zero. Sealed stays closed until then.

## Running

Container: skantbot8, `ev4` and `ev3sc` on the forecast fields. In process, each at a fixed cap: audit corrections, hold version 2, postflop bets, bust pricing phase 2, postflop pricing, white-box exploiter. Record analyses, no new matches: forecast autopsy, phase profile, short-handed probe. Research: end-games, survival, learning from stack changes. Parked until the machine frees: extra format seeds. The machine is the limit (28 cores); any match with a time-out or error is excluded and re-run.

## Blocked

Nothing.

## For Guneet

- `origin` (`Pav1602/fullhouse-engine`) is public; branch `season2` holds the bot, bench, notes and strategy. Third-party code, real match data and the forecast bots stay local.
- Questions for the organisers: scoring; match length and stack carry-over; whether house bots sit at the tables; whether `bot_id` is stable; whether results or showdowns are sent; entering both London and Munich; a patch window and released logs between rounds; and whether the 6/8/10-seat, 25/50/100 big blind pull request reflects the 2027 track.

## Next step

Read the forecast autopsy and the bust pricing, then specify the build that stops the stack-offs (equity table, survival margin, short-stack rule) and test it on the forecast field first.
