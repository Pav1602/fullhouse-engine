# Status

Rewritten 16 December 2026, about 04:50 UTC (Gate 0 closed with one caveat; Gate 1 passed and confirmed on sealed; Stage 2 started). All paths are relative to `season2-handoff/`. Notes live in `docs/season2/notes/`.

## Bottom line

**Gate 1 is passed.** On opponents it was never developed against, the new build `ev2g` beats skantbot8 by **+40.9 BB/100 [37.9, 44.1]**, and the one look at sealed opponents confirms it at +39.0 [32.8, 45.2].

`ev2g` = last season's bot + live opponent model + re-raise rung + steal rung + free-check guard (sha256 `a3033ddb`, `bots/variants/MANIFEST.sha256`; build: `.venv/bin/python tools/bundle.py --live-model --flags ev_reraise=v12,ev_steal=on --name ev2`).

| Held-out opponents | `ev2g` minus skantbot8 | Busts, skantbot8 / `ev2g` |
|---|---|---|
| House, seven validate scenarios | +55.1 [51.1, 59.2] | 50.8% / 22.6% |
| Ghosts of the 27 real bots held out from fitting | +32.2 [29.0, 35.6] | 31.1% / 18.9% |
| Real code in the container, three validate scenarios | +35.5 [27.9, 43.5] | 53.0% / 38.0% |
| **Overall (Gate 1)** | **+40.9 [37.9, 44.1]** | 46.9% / 24.3% |
| Sealed: two house scenarios | +48.0 [42.3, 53.5] | 39.2% / 19.8% |
| Sealed: the six sealed real bots, container | +30.0 [19.5, 40.5] | 53.5% / 36.1% |

- All five bars, fixed in `EXPERIMENTS.md` before any validate match, passed: overall interval above zero; worst of 14 scenarios +28.0 [22.0, 34.2] (bar: none significantly below -5); both rungs fire in every container scenario (re-raise 7.1 to 22.0 per 100 hands, steal 22.1 to 24.3); no error or timeout, slowest hero decision 0.046 s; bust rate 22.7 points lower. Table: `gate1.md`. An independent recomputation from the raw records agrees (`results/gate1/independent_check.txt`). Sealed: `sealed-look-1.md`, runs logged in `SEALED_LOG.md`.
- On develop tables against the base: five real season 1 entries (two top-five finishers) +50.1 [41.8, 58.2]; other teams' code +28.8 [19.4, 38.0] (`real-code-bench.md`); ghosts of 131 real bots +40.4 [34.6, 46.2] (`ghost-field-v1.md`).
- **The weak side, found by putting our own build at the table** (`mirror-test.md`): it folds 94% of the time when its raise is re-raised. A field of crude light re-raisers beats it by about 12 BB/100, and against five copies of us a crude always-re-raise habit earns +31 over the base. Last season's field did not do this (it re-raised about 4% of the time); next season's may.
- **Correction on record:** two updates around 01:10 on 16 December said the build lost 8.7 on the tough table. That was the lead reading another bot's seat with an ad hoc script. Tables now come only from the operators' scripts, which name the hero by key and check that seats sum to zero.

## Gate 0: closed, with one caveat

Early stage reproduced: our code made +19.0 [3.6, 34.1] in the 28 logged real matches and makes +21.5 [15.4, 27.8] against ghosts at the same tables. Late stage a few points soft: skantbot8 makes +8.3 [0.3, 16.9] on the tough table against an implied real figure of about -0.5 that is itself only known to plus or minus 8.6 (`anchor-provenance.md`). The soft real-code field (skantbot8 +41.9) is too easy and is never averaged in. Weighting ghost tables one part to the tough table three parts (the split of our own real matches), goku comes out at +7.5 against its real +7.57 (ghosts in the container +32.2 [26.5, 38.2], tough -0.7) and skantbot8 at +11.0 against +4.17 (ghosts +19.0 [14.4, 23.7], tough +8.3): one anchor on the mark, ours about 7 soft (`real-code-bench.md`).

## Verified

| Claim | Evidence |
|---|---|
| skantbot8's opponent model never updated in the real event | E001: replay reproduces 2,841 of 2,841 real decisions (`tools/replay_s1/run_all.sh`) |
| Subprocess runs equal the container | Gate 1 sample: 24 of 24 matches identical per hand for all seats (`gate1.md`); earlier 200 of 200 (`scorecard-baseline-house.md`) |
| Release and debug builds decide identically | 168 of 168 Gate 1 matches; 72 of 72 in the real-code bench |
| State tracker: zero mismatches on the 2026 and 2027 engines | `pytest tests/test_tracker.py tests/test_contract.py`: 22 passed |
| The base plays exactly as skantbot8 | 22,452 of 22,452 replies identical; `tests/test_s9_base.py`: 15 passed |
| Flags off change nothing; guard changes no other reply | 0 of 10,405 replies differ (`ev-engine-v2.md`, `failure-folds.md`) |
| Ghosts reproduce real habits | Median gap 0.016, 90th percentile 0.047 over 803 measures; `tests/test_ghost_bot.py` 16 passed |
| Pool | 213 third-party bots run clean in the container, 94 code families: 154 develop, 28 validate, 6 sealed (`pool-qualification.md`) |

Killed or parked against bars fixed in advance (`IDEAS.md`): per-opponent card ranges; an all-in calling rule; an exactly optimal pay-to-learn rule; an opening-width prior; a survival rule; spending the clock on big pots; big-pot ranges from showdowns; steering fragile bots into crashes; running the house design in our head.

## Not verified

- **How the build does once the field changes.** The mirror says where it is weak; nothing yet says how fast the edge decays as opponents re-raise more and fold less.
- **Other formats.** Everything above is six players, 10,000 chips, 400 hands, 2026 engine. A test of the 2027 engine, 800 hands, other stacks and four players is running.
- **Ghosts are habits, not programs**: ghost callers hold stronger hands than real ones and fold less to flop bets (55% against 68%), so postflop results on ghost tables read low.
- **The tough table is five entries from two authors**; three of them lose at it.
- **Season 2 rules are unpublished** (`upstream-check-2026-12-15.md`).
- Container records carry no illegal-action count, and hero decision time there is a host-side round trip (an upper bound).
- `tests/test_ev_engine.py` is flaky under machine load; cause not established. The bundles replayed 90 of 90 stored matches exactly.
- The container runs as uid 0 inside rootless podman instead of uid 1000 (`sandbox_local/README.md`).

## Stage 2 plan

Aim: keep the edge when the field and the game change. In this order, each item behind a flag with a counter and bars fixed before its run.

1. **Close what the mirror found** (running, `ev-engine-v3.md` when written): make the steal stop when it stops working; add a third rung that re-raises back when the re-raiser's measured fold rate makes it pay. Bars: at least +5 at the tables that exploit us, no worse than -2 on ghost, house and tough tables. Then look in the mirror again, and repeat until no crude habit earns +10 against five copies of the build.
2. **Format drills** (running, `format-robustness.md` when written): fix anything that breaks before adding features.
3. **Move the field**: shift the ghosts toward a 2027 guess (more re-raising, fewer folds) and measure how the edge decays. That prices adaptation speed.
4. **The next rungs, in the order crude habits rank against real entries** (`real-code-bench.md` Batch C, `next-rungs-spec.md`): first the squeeze, re-raising a raiser plus callers (crude +21.4 [9.3, 35.5] on the tough table; careful version expected +5 to +15); then a narrow bet when everyone has checked, heads-up only (crude +11.9, of which +4.3 is new; expected +2 to +5). No other postflop habit pays against real code: on the soft field none is positive and two lose more than 20.
5. **Short-handed play**: price the base's heads-up leaks (`s9/legacy_base.py:390-394`, `:2030`, `:2046`) by exact counterfactual, then fix what pays.

Deferred, with reasons: table-type and clone pooling (three tests found per-opponent learning enough before the flop; a ceiling test comes first, `IDEAS.md` E24); the offline solver (postflop habits must first show where the chips are).

Gate 2: the Stage 2 build beats `ev2g` on validate with fresh seeds (overall interval above zero, no scenario significantly below -5); no crude habit earns +10 against five copies of it; every format variant carries over; all counters above zero. Sealed stays closed until then.

## Running

Third rung (re-raising back) accepted; the reference build is now `ev3g` (`bots/variants/ev3g`, hash in `MANIFEST.sha256`): against `ev2g` +45.3 [40.8, 50.0] at the five-of-us table, +3.3 [0.7, 6.1] on the tough table of real entries, -1.5 [-4.8, 1.1] on the soft field (`ev-engine-v3.md`, `real-code-bench-2.md`). The steal fix and the squeeze both failed their bars and are off. Second mirror: crude re-raise-back hero +29.7 and crude squeeze hero +20.7 against five of the new build; both being split by situation. New on 16 December (IDEAS E29, E30): a solver for the betting before the flop, exact short-stack tables first (running); a scouting rehearsal on last season's logs (running). Format drills done (`format-robustness.md`): the edge carries to the 2027 engine, 800 hands, 50 and 200 big blinds and four players, and is weak at 20 big blinds (+9.2); two faults found (the bot never reads `can_raise`; the base assumes 10,000 starting chips, `s9/legacy_base.py:35`) are being fixed behind flags and re-run. Shifted ghosts done (`ghost-shift.md`): one step of field shift cuts the edge from +40.8 to +12.3; no rung is too slow to switch off. Real-code bench complete: 5,430 container matches, no bot error or timeout at any seat.

## Blocked

Nothing.

## For Guneet

- Nothing is committed or pushed. The whole `season2-handoff/` folder is untracked; `origin` (`Pav1602/fullhouse-engine`) is public and this folder holds the strategy, real match data and other entrants' code, so nothing goes up until you say "push".
- Questions worth putting to the organisers: how season 2 is scored; match length and whether stacks carry over; whether organiser-run house bots sit at the tables; whether `bot_id` is stable across matches; whether showdowns or results are sent to bots; whether one team may enter both London and Munich; whether there is a patch window between rounds, and whether match logs are released between rounds.

## Next step

Judge the steal fix and third rung against their bars, then the format drills. Start the shifted-ghost test when cores are free.
