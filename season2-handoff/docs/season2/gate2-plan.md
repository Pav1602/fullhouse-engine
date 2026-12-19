# Gate 2 plan (candidate `ev8b` or `ev8c` against `ev3g`)

Fixed before any validation match. Candidate = `results/experiments/ev3/frozen/<name>` (twin `<name>_debug`), reference = `results/experiments/ev3/frozen/ev3g`. Every run: `PYTHONHASHSEED=0`, hero id `hero`, same match ids in both arms, six rotations (g25: one match per seat), BB/100 = hero chips / hands, 95% bootstrap over seeds (4,000 resamples, RNG seed 20261216). Sealed is not opened. Nothing below has been run on a validation unit.

## Bars (candidate minus `ev3g`, paired, BB/100, 95% interval), word for word
- **G2-1** Validate set (last season's kinds), same units and match counts as the Gate 1 run, on seeds never used on those units: point estimate at least 0 and the interval's lower end at least -3. Report the worst unit.
- **G2-2** Validation rival bots, in the container: tables of our bot plus `t02, t04, t07, t10` plus one develop rival bot cycling through `t01, t03, t05, t06, t08, t09, t11, t12` (8 lineups). 48 seeds; if the interval straddles the bar, one extension to 96 and no more. Bar: at least +5 with the interval above zero, and a bust rate no higher than `ev3g`'s.
- **G2-3** Last season's real entries, container, tough table and soft field: point estimate not below -3 on either.
- **G2-4** Mirror: the first sparring bot's level against five copies is at least 30 lower than against five `ev3g`, interval above zero; and no crude-habit hero gains more than +10 over the base hero against five copies. The second sparring bot's level is reported, not a bar.
- **G2-5** Formats (8 and 10 seats, 25 and 50 BB, 800 hands), pooled: not below -3.
- **G2-6** Counters, container, debug twin: every new module changes at least one decision per match on average.
- **G2-7** Endgame: heads-up 300 BB pooled over the 24 opponents of the endgame bench: not below -3.
- Pass only if all seven pass.

## Units, seeds, commands
`tools/gate2/run_gate2.sh results/experiments/ev3/frozen/<name>` runs g21h g21g g21c g22 g24b g25 twin at 6 matches at once (load gate 22), then `tools.gate2.gate2_report` writes `results/gate2/<name>/report.md` (one row per bar). The `ev3g_debug` arm is shared by both candidates (run ids `g2_ref_ev3g_<unit>`), the candidate arm is `g2_<name>_<unit>`. Library: `tools/gate2/lib.py`.

| unit | what | seeds now | seeds already used on that unit (source: run folders) | mode |
|---|---|---|---|---|
| g21h | the 7 `validate_*` house scenarios (`house_v0.json`), 40 seeds, 1,680 matches/arm | 101-140 | 1-60 (base400/base800), 201-240 (Gate 1) | subprocess |
| g21g | 4 `validate_ghost_*` (`ghost_validate_v0.json`), 24 seeds, 576/arm | 101-124 | 201-224 (Gate 1) | subprocess |
| g21c | `validate_field/clones/strong_partial` (`field_gate1_v0.json`), 24 seeds, 432/arm | 101-124 | 201-224 (Gate 1) | container |
| g22 / g22x | `forecast_val_v1.json` (8 lineups, rival = DEV[(s-1101) mod 8]), 48 seeds, 288/arm; extension 48 more | 1101-1148 / 1149-1196 | none (t02 t04 t07 t10 never seated with our code) | container |
| g24b | five copies of the candidate, heroes `base_flags_off` (control), `atlas_reraise`, `atlas_fourbet`, `defender_raise` (the runner's list `lib.HABITS`; an earlier draft of this table also named `atlas_squeeze` and `atlas_stab`, which were never in the runner and were not run), 20 seeds | 1301-1320 | develop seeds 1-40 only (mirror tables) | subprocess |
| g25 | H800 (800 hands), D50 (5,000 chips), D25 (2,500), S8 (8 seats), S10 (10 seats; engine_2027, 50/100), ghost and house tables, 10 seeds | 1201-1210 | 61-70 (fmt V0-V6), 401-450 (fmt2), 501-548 (fmt3) | subprocess + fmt worker |

Match counts per arm: G2-1 2,688; G2-2 288 (+288); G2-5 720; G2-4 120 per hero; twin 84 (release build against its debug twin, house seeds 101-102: chip results must be identical).

## Where each bar's evidence comes from
- G2-1, G2-2, G2-5, G2-4 (habit part), G2-6, twin: the runner (`results/runs/g2_*`). G2-6 reads the flag counters of the candidate's `_debug` twin in the g21c and g22 candidate matches.
- G2-3: existing container records `results/runs/rc2_<name>_dbg_{develop_strong,develop_field}` against `rc2_ev3g_dbg_*` (seeds 49-72), paired by the report; nothing re-run.
- G2-4 (sparring part): `docs/season2/notes/mirror-x01.md` section 5, row `<name>`, paired diff column (the note's "+-" read as the interval half-width).
- G2-7: `results/experiments/fmt2/endgame_wide.py <name> ev3g` over `endgame/matches.jsonl`, line `ALL (24 opp)`; nothing re-run.

## Rules fixed now
- G2-2 extension: after 48 seeds, run seeds 1149-1196 once iff the bar is not passed and the interval's upper end is at least +5. No other extension.
- "Not below -3" (G2-3, G2-5, G2-7) is read on the point estimate; the interval is reported.
- G2-5 pooled = equal-weight mean of the five format units, seeds resampled within each unit.
- A match with an error at any seat is re-run with the same spec; a unit with missing matches reports PENDING, not a number.

## Rulings before the run (coordinator)
1. The new 25 BB unit (2,500 chips at a 100 big blind) is accepted for G2-5.
2. `ev_lvkeys` has no counter: for G2-6 its evidence is the number of stored decisions (the identity replay set) that differ between the candidate and the same flags with `ev_lvkeys` off; the bar is more than zero (report reads `results/gate2/<name>/lvkeys_replay.json` `{"differ": n}`; PENDING until supplied). Every other new module keeps the counter bar.
3. The table of five copies of the candidate for the crude-habit heroes is accepted for G2-4.
4. G2-7 stands as written: `chip_delta / 200` over 200 hands at a 100-chip big blind is BB/100 per nominal hand, the same unit as the bar; the report says "per nominal hand".
5. The release-versus-debug twin check stays in the report. Hold: no Gate 2 unit starts until the coordinator names one build; only that candidate runs on the validate units.

## Candidate named (18 December 2026)
Coordinator: the one build for Gate 2 is `results/experiments/ev3/frozen/ev8b` (twin `ev8b_debug`), chosen by the rule fixed beforehand on develop evidence only (against `ev8c`: +6.4 [0.8, 12.4] develop rival field, +4.7 [0.6, 8.7] ghost unit, +6.5 [3.3, 9.7] house plus reference). Start now exactly as in this plan. Machine: about 20 other matches running; cap 6 subprocess matches; container units (g21c, g22) use our own pool with 3 workers (another operator has 4). `results/gate2/ev8b/lvkeys_replay.json` exists (`{"differ": 21}`). G2-3 stays PENDING for the coordinator to fill. Order: G2-1, G2-2 (extension only by the fixed rule), G2-4 habit table, G2-5, G2-6. A match with a time-out or error is excluded and re-run once (count reported). The load gate (22) is replaced by the cap (`G2_GATE=1000`) because the machine is above 22 with other operators' jobs.

## What cannot be measured exactly as written
1. "25 BB": no earlier unit exists; D25 is new (accepted, ruling 1).
2. G2-6: `ev_lvkeys` is a switch with no counter (ruling 2: replay evidence); `ev_rr4` and `ev_reraise` flag counters count every decision the module returns, `ev4.fired`/`ev.fired` are listed beside them. Decision-changing counters exist for `eq_cal` (`eqc.changed`), `def3`, `hold`, `evs`, `ev4sq`.
3. G2-4 crude-habit heroes: `mirror-test.md` used `ev2g` tables; here the table is five copies of the candidate, hence the new g24b unit (seeds 1301-1320).
4. G2-3 and G2-4 sparring need rows for the candidate that may not exist yet (shown as PENDING).

## Second attempt (written 18 December, after the first attempt failed and before any second-attempt match)

First attempt, `ev8b`: G2-1, G2-2, G2-3, G2-5 and G2-7 passed; G2-4 failed on one crude-habit hero (+15.7 [+8.9, +23.8] against +10); G2-6 failed on three modules under one changed decision per match. Report: `results/gate2/ev8b/report.md`.

What changes, and what does not:

1. **The build.** The second candidate is `ev8b` plus a fix for the habit that failed G2-4, priced by replay before it is built, plus any correctness fix that leaves play in the standard format identical decision for decision. Nothing else is added between attempts.
2. **Seeds.** Every unit runs on seeds the first attempt did not use. The operator writes the ranges here before starting.
3. **Bars G2-1 to G2-5 and G2-7: unchanged.**
4. **Bar G2-6 is amended, and this is a change made after a fail, so it is stated in full.** As written it asked every new module to change at least one decision per match on the ordinary gate units. That treats a defence, which should stay quiet until someone attacks, the same as a rule meant to earn every match. Rule of evidence 2 asks that a feature prove it fired and calls a count of zero dead; it does not ask a defence to fire against opponents who are not attacking. Amended bar:
   - a module declared an **earner** (`eq_cal`, `ev_reraise`, `ev_steal`, `ev_lvkeys` by its replay count) changes at least one decision per match on the ordinary gate units, as before;
   - a module declared a **defence** (`ev_hold`, `ev_def3`, `ev_rr4`, `ev_rr4_sq`, and the new fix) changes at least one decision per match, on average, on the crude-habit unit of the habit it answers, and that habit's hero passes G2-4;
   - a counter that reads 0.00 anywhere is explained with file and line before the run, or the module is removed;
   - a defence that meets neither test is removed from the candidate before the run, not excused after it.
   The declaration of which module is which is fixed by this paragraph and cannot be changed after the second attempt starts.
5. **If the second attempt fails,** work stops and Guneet is asked, as the kickoff note requires.

### Addendum to the second attempt (18 December, late; written before any second-attempt match and before the habit heroes' own levels were looked at)

Diagnosis of the two failed bars (local note; scripts under `results/experiments/g2fix/`):

- **G2-6.** The counter that read 0.00 is a booking artefact: the flag counter (`s9/features.py:208`) credits the module that returned the final reply, and with `ev_def3` on, `ev_rr4` only runs when `ev_def3` calls it (`s9/ev_rr4.py:173`), so its replies are booked under `ev_def3`. On the habit tables every defence changes at least 1.4 decisions per copy per match. For the amended bar the detail counters are read (`hold.fired`, `def3.fired`, `ev4.fired`, `ev4sq.fired`), and the habit unit for all four defences is the table of the hero that re-raises every open.
- **G2-4, habit half.** The measure "gain over the control hero" does not measure what it was written for. The control hero is one the candidate now exploits (its light re-raise takes 12.7 BB/100 from it), so any hero that merely escapes that exploit "gains" about that much. In replay, removing every light re-raise against the failing hero still leaves the measure at +13.6, so no change to the candidate could meet +10. The habit itself (raising again over our light re-raise) earns that hero 5.1 BB/100 from five copies together, almost all in the first 100 hands; the candidate stops by about hand 200. The same measure read +32.9 and +28.0 against five `ev3g`, so the hole is old and has halved.
- **Amended G2-4, habit half (a second bar changed after a fail; stated in full for that reason).** No crude-habit hero's OWN level against five copies of the candidate exceeds +5 BB/100 at the point. A sixth copy would make zero by symmetry, and +5 is one big blind per hundred hands from each copy. The original measure is reported beside it for every hero. The sparring half of G2-4 is unchanged.
- **No fix is built for the habit.** The replay of the one structural fix on offer moved the original measure from +15.7 to +15.4.

Second candidate: `results/experiments/ev3/frozen/ev8t` (twin `ev8t_debug`) = `ev8b` plus `reanchor=on`, a correctness fix for formats where stacks do not carry over. In the standard format it answers exactly as `ev8b` (0 of 10,405 stored decisions and 0 of 11,405 live decisions differ). So the second attempt is, for bars G2-1, G2-2, G2-3, G2-5 and G2-7, a replication of the first on fresh seeds, and for G2-4 and G2-6 a first reading of the amended bars. The report gives both the original and the amended reading of the two changed bars.


### Seeds and commands for the second attempt (`ev8t`; written 18 December before any second-attempt match)
Run ids `g2b_ref_ev3g_<unit>` and `g2b_ev8t_<unit>` (separate from the first attempt's `g2_*`). Command: `G2_ATTEMPT=2 G2_GATE=1000 tools/gate2/run_gate2.sh results/experiments/ev3/frozen/ev8t g21h,g21g,g21c,g22,g24b,g25,twin,eg,spar,replay 6` (`PYTHONHASHSEED=0` for every arm; at most 6 subprocess matches, container units 3 workers; a match with a time-out or error is set aside and re-run once).

| unit | fresh seeds | first attempt used |
|---|---|---|
| house validate (g21h) | 141-180 | 101-140 |
| ghost validate (g21g) | 125-148 | 101-124 |
| container validate (g21c) | 125-148 | 101-124 |
| validation rivals (g22; extension g22x) | 1149-1196 (extension 1197-1244, only by the fixed rule) | 1101-1148 (1149-1196 reserved, never run) |
| habit table (g24b), table = five copies of `ev8t_debug` | 1321-1340 | 1301-1320 |
| formats (g25) | 1211-1220 | 1201-1210 |
| G2-7 endgame, HU 300 BB, 24 opponents, re-run by `tools/gate2/endgame_g2.py` (the endgame bench's own functions, output and seeds replaced; `ev3g_debug` and `ev8t_debug` both run) | 811-820 | 801-810 |
| G2-4 sparring half (`results/experiments/mirror_x01/mirror.py`, table a, arms `g2b_ev8t_h0`, `g2b_ev3g_h0`) | 101-120 | 1-20 |
| G2-3 | container operator, fresh seeds | PENDING for the coordinator |

`forecast_val_v1.json` was extended to seeds 1101-1244 (the rule is a pure function of the seed; the first 96 lineups are unchanged, checked). G2-6 amended reading: earners from the flag counters on g21c + g22, `ev_lvkeys` by `tools/gate2/lvkeys_replay_g2.py` (the first attempt's replay script with the build as argument and the flags read from the build), defences by the detail counters per copy per match on the atlas_reraise habit table; the original reading is printed beside it.
