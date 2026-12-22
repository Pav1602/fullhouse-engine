# Progress record: everything done so far, in plain English

Written 18 December 2026 for Guneet, who has been away. The current state on one page is in `STATUS.md`; this file is the whole history. Paths are relative to `season2-handoff/`. Every number comes from `STATUS.md`, `EXPERIMENTS.md`, `IDEAS.md` or the notes under `docs/season2/notes/`. Where `STATUS.md` and another file differ, `STATUS.md` wins and the difference is flagged. Intervals are 95% unless stated. In the tables, "#n" is the position of the entry in `EXPERIMENTS.md` (1 to 96, counting its headings in order); section 11 shows the coverage.

## 1. Where we are

We have a bot that beats last season's bot (skantbot8) on every test field we have built. On opponents of last season's kinds that we never built against, the Gate 1 build (`ev2g`, described below) beats skantbot8 by +40.9 big blinds per 100 hands [37.9, 44.1] (a measure explained in section 2). The current reference build (`ev3g`) is that build plus one more exploit; its own run on the held-out set is part of Gate 2. Against rival bots our own agents wrote, skantbot8 loses 1.9 and goes broke in 66% of matches. The reference build wins 14.4 [5.3, 23.1] and goes broke in 62%. A newer candidate (`ev8b`) adds a further 8.9 [2.1, 16.1] on that rival field and cuts going broke from 59% to 51%. It has not yet faced the held-back test sets (Gate 2). A red-team bot written with full knowledge of our code still beats the candidate by +35.6 ± 25.4, less than half of what it took from the older build.

## 2. Words used here

| Label | Plain meaning |
|---|---|
| BB/100 | Big blinds won per 100 hands. One big blind is 100 chips. A bot that wins 10 BB/100 over a 400-hand match gains 40 big blinds. |
| Bust rate | The share of matches in which a bot loses its whole stack and is out for the rest of the match. |
| Bar | A pass mark written down before a run. We never move a bar after seeing the result. |
| Rung | A priced exploit added on top of the base strategy. It acts only when the expected chips beat a break-even. Example: re-raise a small open when the opener is likely to fold. |
| Base / skantbot8 | Last season's bot. In our files the base is also called `base_flags_off`: the new code with every new feature switched off. |
| `ev2g` | The base plus two rungs (re-raise lone openers, steal from late position) plus a guard that never folds when checking is free. The Gate 1 candidate. |
| `ev3g` | `ev2g` plus a third rung: re-raise back when our open is re-raised. The current reference build. |
| `ev4`, `ev4p` | `ev3g` with corrections to the value formulas found by an audit; `ev4p` also pools the start rate for new opponents. |
| `ev5`, `ev5a`, `ev5b` | First defence build for two weak spots found by red-team tests. `ev5a` defends squeezed pots. `ev5b` is a first "hold ground" rule that failed. |
| `ev6` | `ev3g` plus hold rule v2: answer a further raise with the range the raiser's own frequency implies. |
| `ev7`, `ev7b` | Versions 1 and 2 of a new answer when our open is re-raised. |
| `ev8a` | Hold rule, re-raise answer v2 and the audit's corrections together. |
| `ev8b` | The current candidate: four new pieces (hold rule v2, re-raise answer v2, audit corrections, calibrated equity). |
| `ev8c` | `ev8b` without the audit's corrections. |
| `ev8r` | `ev8b` plus one river bet size for every hand. Built, not yet benched. |
| `ev3sc`, `ev3h`, `ev6q_veto` | Side builds: first postflop bets; blinds and seats read from the game; `ev6` plus the calibrated-equity veto. |
| Validate set | Opponents of last season's kinds, held back from development. Never tuned on. |
| Develop set | The opponents we build against. |
| Sealed set | Opponents nobody has tuned on. One logged look so far (`SEALED_LOG.md`). |
| House bots | Re-creations of the organisers' simple heuristic bots: tight, loose, aggressive and so on. |
| Reference bots | The five sample bots that ship with the engine. |
| Real entries | Last season's actual entrant bots, run unchanged in the container. "Tough table" and "soft field" are two mixes of them. |
| Container | The locked-down Docker sandbox that copies the real event's limits. |
| Ghost | A stand-in built from a real bot's logged habits and showdown cards. |
| Ghost unit | A test table seated with ghosts. |
| Rival field, "forecast" bots | Twelve bots our own agents wrote as guesses at teams that have caught up. Eight are for development, four are held back for validation. |
| Sparring bot | A red-team bot written by an agent that read our code and built to beat it. Its habits are kept in local files only. |
| Endgame bench | Matches played two- or three-handed with deep stacks, because real matches end that way. |
| Mirror | A table of five copies of our own build, with a crude habit in the sixth seat. It shows what beats us. |
| No-harm run | A check that a new piece does not lose chips on last season's kinds of opponents. |

After this table the text gives the plain description first and the label in brackets.

## 3. The story, stage by stage

The stages and their gates are in `KICKOFF.md` and `docs/season2/strategy.md` section 7. All work was done between 15 and 18 December 2026, so the stages overlap in time. Gate 1 passed on 16 December. A formal "Gate 0 passed" line is not recorded in the sources; the Stage 0 items below are the evidence.

### Stage 0 and Gate 0: make the test bench tell the truth

Aim: be able to trust a number. That meant rebuilding last season's game exactly, checking that our fast runner agrees with the container, finding out what last season's bot really did, and measuring it.

| What we tried | Why | What happened | Kept, dropped or pending | Evidence |
|---|---|---|---|---|
| Replayed 2,841 real decisions through skantbot8 with and without the "hand finished" message (#1) | The old bot's opponent model only learns from that message, which the published sandbox never sends | Without it the replay matches reality in 2,841 of 2,841 decisions; with it, 2,702 (95.1%). The model stayed at its defaults all event | Settled | `docs/season2/notes/replay-test-opponent-model.md` |
| Checked the paired runner gives exactly zero for a bot against itself (#2) | Paired comparison is only valid if the same seed gives the same game | 0 of 60 matches nonzero once opponents are seeded; 42 of 60 nonzero without that | Kept: all runs seed the opponents. Container runs also pin a hash seed, which the official sandbox does not (a noted deviation) | `docs/season2/notes/runner-notes.md` |
| Measured how many hands two paired matches still share (#3) and tried seat-stable decks (#15) | Busted players change who gets which cards | Only 43.5% of hands still share cards. Stable decks cut the standard error by a factor of 1.23 | Stable decks for exploring only, never for a gate | `results/stage0/runner_smoke/pairing.md`, `docs/season2/notes/bench-v2-notes.md` |
| Tried to rebuild all hole cards from the real match seeds (#4) | Would have given full real data | Seed is empty in all 107 files; a search of 1.5 million seeds found nothing | Dead. Real data has all actions but cards only at showdown | `docs/season2/notes/real-data-seed-reconstruction.md` |
| State tracker that rebuilds each hand from one bot's view (#6, #19) | The bot sees actions only, so it must rebuild streets, pots and winners itself | Zero mismatches on 12,083 hands (2026 engine) and 10,022 hands (2027 engine) | Kept | `docs/season2/notes/tracker-notes.md` |
| New bot skeleton (`skantbot9`) checked against skantbot8 (#7) | A clean base to build on | Opponent-dependent branches never left their defaults in 8,272 checks | Kept as the base | `docs/season2/notes/s9-skeleton-notes.md` |
| Ran skantbot8 and the reference bots on the 2027 engine from the open pull request (#14) | Season 2 may use it | No errors; results identical in most hands; 17 raises sent when raising was not allowed | Every bot must pass on both engines | `docs/season2/notes/bench-v2-notes.md` |
| Fast runner against the container (#28, #29, #30) | Rule of evidence: only container-equivalent results count | 200 of 200 matches identical (fast runner against container); reused containers identical in 20 of 20 | Accepted. Fast results now count | `docs/season2/notes/scorecard-baseline-house.md`, `docs/season2/notes/runner-notes.md` |
| Baseline of skantbot8 at 400 hands (#17) | The reference every later bot is judged against | 11.0 BB/100 [9.1, 12.9] on house and reference tables; worst table -1.8 [-6.3, 2.9]. 4,680 matches | Kept as the reference | `results/scorecards/base400/scorecard.md` |
| Anchor check on the soft real-entrant field (#45) and where the "+4" and "+19" figures come from (#52) | Does our pool reproduce last season's real results? | skantbot8 +41.9 [35.5, 48.8] on the develop field, not comparable to the real event's +4. The note finds the earlier "+19.0" cannot be reproduced from the stored table | Caveat kept: the pool is easier than the real event | `docs/season2/notes/anchor-check.md`, `docs/season2/notes/anchor-provenance.md` |
| Qualified last season's public bots in the container and split them into develop, validate and sealed (#28, #36) | A real-code pool instead of only house bots | 213 of 298 bots run cleanly, in 94 families: 154 develop, 28 validate, 6 sealed | Kept | `docs/season2/notes/pool-qualification.md`, `docs/season2/notes/pool-field-scenarios.md` |
| House bots: adapter and behaviour (#8, #9) and how they differ from the real field (#18) | House bots are the cheap sparring partners | The adapter matches the organisers' code in 52,012 of 52,012 decisions. House bots open the button 51% against the real field's 25% | Kept, with the warning that house tables overstate re-raise and steal gains | `docs/season2/notes/house-adapter-notes.md`, `docs/season2/notes/house-vs-real-gap.md` |
| Mined the real match files (#10, #11, #21, #22, #39) | Find how real matches end and where chips move | Mean 4.2 busts per match; 44% of chips move with three or fewer players; big pots hold 45% of chips; 409 busts studied | Short-handed play and the first 150 hands matter. Description only | `docs/season2/notes/real-data-endgame-and-deaths.md`, `docs/season2/notes/real-data-bigpot-audit.md`, `docs/season2/notes/real-data-busts-and-collectors.md` |
| Seven ideas on reading opponent programs from real play (#11) | Could we name an opponent from its actions? | Naming from bet sizes: 57% right after 40 hands. Most tests failed or were inconclusive | Demoted to a prior | `docs/season2/notes/real-data-idea-tests.md` |
| Whether aggression earned real chips (#21) | Where to look for gains | Frequent re-raisers broke even (+0.02 [-2.82, 1.77]). Steals earned +0.82 [0.43, 1.21] per attempt | Observation only | `docs/season2/notes/real-data-aggression-value.md` |

### Stage 1 and Gate 1: the first real gains

Aim: a new bot that beats skantbot8 on opponents it was never built against. We first built an opponent model, then found a simpler route: price preflop exploits by break-even and fold rate.

| What we tried | Why | What happened | Kept, dropped or pending | Evidence |
|---|---|---|---|---|
| Opponent model from action frequencies: mixture of 19 types against plain shrinkage to the population (#12, #16) | Learn each opponent quickly | Missed its bar narrowly (1 of 3 families clear). In chips the mixture adds +1.5 [-0.1, 3.2] BB/100 over shrinkage | Shrinkage ships; the mixture stays behind a flag | `docs/season2/notes/oppmodel-v1.md` |
| Wrong-prior stress test (#23); pooling across similar seats (#24) | How wrong can the prior be, can seats share evidence | Prior total capped at 5. Pooling failed two of four bars | Cap kept; pooling dropped (code behind a flag, off) | `docs/season2/notes/oppmodel-v1.md` |
| Predict fold-to-re-raise from opening width (#25) | Avoid paying to learn | Three of four bars passed; learning-by-doing bar failed narrowly | Kept as a free prior, off | `docs/season2/notes/structural-prior-reraise.md` |
| Per-opponent range model (#35) | Better equity estimates | Equity error cut only 24% against a bar of one third | Dropped as a per-opponent model | `docs/season2/notes/ghost-range-v1.md` |
| Exactly optimal pay-to-learn rule (#40) | Replace the hand-made rule | Closes 6.2% of the gap to the oracle against a bar of 15% | Dropped | `docs/season2/notes/pay-to-learn-rule.md` |
| Live opponent model inside the bot (#31) | Prove it fires in the container | 20,502 of 20,502 counts equal the engine's (2026); 17,159 of 17,159 (2027); 0 of 10,405 replies change with the switch off | Kept; it provably runs | `docs/season2/notes/live-model-integration.md` |
| Why the base over-folds to flop bets (#5, #13) | Real events showed 11.2 folds per 100 hands against 3.3 for the field | One bad range calculation, not a universal leak. Calling every flop bet loses -4.4 [-5.4, -3.3] | No patch; fix upstream later | `docs/season2/notes/flopfold-diagnosis.md` |
| Fatal hands and exact river rules on the bench (#26, #27) | Where the base loses its stack | 1,049 fatal hands cost -14.3 BB/100 [-15.5, -12.9]. River rules worth about 1 BB/100 | Description; river rules low priority | `docs/season2/notes/bench-chipflow-autopsy.md` |
| Probes: crude habits bolted on the base (#20, #32, #38) | Measure ceilings before building | Re-raising every open with any hand: +58 to +70 BB/100 on house tables. Steal +11.7 [8.1, 15.4]. Postflop bluffs zero or negative. House tables are near saturation for these plays; short-handed play needs its own bench | Preflop folds are where the money is | `docs/season2/notes/probe-reraise-ceiling.md`, `docs/season2/notes/probe-atlas.md`, `docs/season2/notes/bench-phase-decomposition.md` |
| First priced re-raise rung, then v1.1 (#33, #34) | Make the crude probe careful | v1: +8.2 [5.1, 11.3] against a bar of +40, failed. v1.1: +49.5 [44.0, 55.0] passed that bar but missed two other bars narrowly | Kept as the working first rung | `docs/season2/notes/ev-engine-v1.md`, `docs/season2/notes/ev-engine-v1.1.md` |
| Two rungs (re-raise v1.2 plus steal) on fresh seeds (#37) | Confirm before the gate | All bars passed, for example combined +62.5 [57.0, 67.6] on house tables and +35.4 [26.1, 44.7] on reference bots. Build `ev2`, later `ev2g` | Kept | `docs/season2/notes/ev-engine-v2.md` |
| Short-handed starts (#41) | Do rungs pay with two or three players left? | Crude habits pay; the careful rungs did not beat them (bar not met) | Led to a short-handed bench | `docs/season2/notes/short-handed-bench.md` |
| Run the house bots' own code to know their fold rates exactly (#42) | Possible ceiling | Oracle gain +10.07 [4.10, 15.68]; the live version +0.17 [0.00, 0.49] | Nothing ships | `docs/season2/notes/exact-simulation-ceiling.md` |
| Ghost field (#43, #51) | Stand-ins for the real field | 158 ghosts cover 69.5% of real seats. Builds against ghosts: `ev2` +40.4 [34.6, 46.2] over the base. Ghosts do not prove real-field skill | Used as a test bed | `docs/season2/notes/ghost-field-v1.md` |
| Survival-aware call rule (#46); big-pot ranges (#47, #48) | Cheaper than going broke | Survival rule +1.17 [0.45, 2.11] against a bar of 2; big-pot ranges cut equity error 19.7% to 21.5% against a bar of one third | Both parked or dropped | `docs/season2/notes/survival-rule-pricing.md`, `docs/season2/notes/bigpot-ranges.md` |
| Failure folds: what makes bots fold when checking is free (#49, #50) | Last season's bots sometimes crashed | No common trigger. Our guard changes 0 of 10,405 replies | Guard kept as a safety net | `docs/season2/notes/failure-folds.md` |
| **Gate 1**: bars fixed in advance (#44), result (#55) | Does `ev2g` beat skantbot8 on opponents it never saw? | Overall +40.9 [37.9, 44.1] BB/100. House +55.1, ghost +32.2, container +35.5. Worst scenario +28.0 [22.0, 34.2]. Bust rate 24.3% against 46.9%. All five bars passed; no errors in 432 container matches | **Gate 1 passed** | `docs/season2/notes/gate1.md`, `results/gate1/gate_table.md`, `results/gate1/independent_check.txt` |
| **Sealed look 1**: plan (#54), result (#56) | One confirming look at untouched opponents | Overall +39.0 [32.8, 45.2]; reading fixed in advance: "confirms". Nothing changed because of it | Done once; logged | `SEALED_LOG.md`, `docs/season2/notes/sealed-look-1.md` |

### Stage 2 (16 to 18 December): harden the bot against rivals that have caught up

Aim: a field that has read the same public code will not fold as much. We built harder test fields (real entries in the container, the rival field, the red-team sparring bots, the endgame bench), then added defences and exploits, each behind a bar fixed beforehand.

| What we tried | Why | What happened | Kept, dropped or pending | Evidence |
|---|---|---|---|---|
| Real entries in the container, batches A to C (#57, #59) | Rank rungs on real code, not house bots | `ev2` beats the base by +50.1 [41.8, 58.2] on the tough table, +28.8 [19.4, 38.0] on the soft field. skantbot8 itself +8.3 [0.3, 16.9] on the tough table. Crude probes: squeeze, steal and minimum re-raise pay | Next rungs chosen: squeeze, then a narrow bet | `docs/season2/notes/real-code-bench.md` |
| Ghost anchors in the container (#60) | Calibrate the ghost field | skantbot8 +19.0 [14.4, 23.7] on ghosts; a strong finalist +32.2 [26.5, 38.2] | Caveat kept | `docs/season2/notes/real-code-bench.md` |
| Mirror test (#58) | Which habits beat five copies of us | Re-raise probe +31.4 [27.1, 35.9]; four-bet +27.7 [20.5, 34.8]. Two holes: we fold 94% to a re-raise, and the steal rung does not stop when it stops working | Two holes found | `docs/season2/notes/mirror-test.md` |
| Ghost shift (#61) | How fast does the edge fall if the field fights back? | +40.8, +12.3, +13.7, +6.7 [-1.0, 14.3] at four levels of shift | Standing test bed. Edge shrinks but stays positive | `docs/season2/notes/ghost-shift.md` |
| Format drills (#62, #71) | Do 800 hands, 50 or 200 big blinds, 20 big blinds, four seats, the 2027 engine break us? | Edge holds in all; weakest at 20 big blinds (+9.2 [7.9, 10.4]). Two fixes switched on. Blinds-and-seats flags (`ev3h`) missed their bars on point estimates | Fixes kept; `ev3h` not default | `docs/season2/notes/format-robustness.md` |
| Steal shut-off fix, two attempts (#64) | Stop stealing when folds stop | Failed its bars twice | Dropped | `docs/season2/notes/ev-engine-v3.md` |
| Re-raise-back rung (#65) | Close the first mirror hole | Table of five copies of us +45.3 [40.8, 50.0]; tough table +3.3 [0.7, 6.1] | Accepted as `ev3g` | `docs/season2/notes/ev-engine-v3.md` |
| Squeeze rung (#63, #66) | Chosen next from the tough table | Real entries +2.0 [-10.0, 14.8]; shifted ghosts -5.3 [-10.1, -0.6] | Off, behind a flag | `docs/season2/notes/next-rungs-spec.md`, `docs/season2/notes/real-code-bench-2.md` |
| Split of the two remaining mirror holes (#68), defence build `ev5` (#69) | Fix the defence leaks | Squeezer's gain +22.8 to -5.6; re-raise-back gain 32.9 to 11.5. "Hold ground" rule v1 failed at crude re-raisers: -3.3 [-6.3, -0.9] | Squeezed-pot defence goes on alone (`ev5a`); hold rule revised | `docs/season2/notes/ev-engine-v3.md` |
| Diagnosis of the failed hold rule (#73) | Why it lost | Its specification was wrong (a share of the opening range was read as a share of all hands). Version 2 was built later the same day (next row) | Redone as hold v2 | `docs/season2/notes/ev-engine-v3.md` |
| Hold rule v2 accepted (#92) | Answer a raise by the range its frequency implies | Gain against five `ev3g` +28.0 [21.3, 34.6]. Realised equity 0.557 against 0.542 predicted | Accepted as `ev6` | `docs/season2/notes/ev-engine-v3.md` |
| Container test of the squeezed-pot defence (#74) | Does it cost chips on real entries? | -2.4 [-7.1, 1.8] tough; -2.3 [-6.3, 1.5] soft. Passes the bar of -3 but not adopted as is | Version 2 under test | `docs/season2/notes/real-code-bench-2.md` |
| Postflop rules from real data (#70, #72) | First postflop bets | Real data supports a heads-up bet after a checked-through street (+5.2 to +5.4). Built and partly tested; the no-harm part was not finished in the sources | Parked (STATUS: every crude opponent gains more against them) | `docs/season2/notes/real-data-postflop-exploits.md`, `docs/season2/notes/ev-postflop-v1.md` |
| Ghosts of the seven top finishers (#75) | Test against the best | `ev3g` +49.4 [41.4, 58.0] against the base's +21.7 [13.4, 30.4]; bust 27.0% against 38.9% | Measurement | `docs/season2/notes/real-data-finals-logs.md` |
| Formula audit (#76) | A wrong spec had cost us; audit all of them | Eight certain errors; the first rung's table returns 62% to 73% of what it measured | Corrections built (`ev4`, `ev4p`) | `docs/season2/notes/ev-formula-audit.md` |
| Rival field: build the twelve bots (#77), run our builds (#78, #88) | Test against teams that have read our public code | `ev3g` over skantbot8 +16.3 [4.3, 27.1]. `ev4` +3.0 [-5.5, 12.4] and `ev4p` +5.9 [-4.0, 16.9] over `ev3g`: unresolved | `ev4p` reinstated | `docs/season2/notes/forecast-field-v1.md`, `pool/forecast/KIT/README.md` |
| Autopsies of losses on the rival field (#79, #86, #80, #87) | Why we go broke | Our open is re-raised 6.9 to 8.7 times per 100 hands and we fold 82% to 83%. In busts our postflop estimate is 0.63 against a true 0.19. Rules using our own estimate do not pass | Fix the equity estimate, no survival margin | `docs/season2/notes/forecast-autopsy.md`, `docs/season2/notes/forecast-bust-autopsy.md`, `docs/season2/notes/bust-autopsy-ev3g.md` |
| Calibrated equity and veto (#93) | Fix the overrated hand strength | Rival field +6.8 [1.0, 12.4] over 96 seeds; busts 56.3% to 47.7% | In `ev8b`; no-harm run in progress | `docs/season2/notes/eq-cal-v1.md` |
| Postflop pricing, rules A and B (#81) | Defend by the bettor's frequency; charge callers | Rule A v2 +2.11 [0.06, 4.04], folded into the equity table; Rule B parked | Mixed | `docs/season2/notes/postflop-pricing.md` |
| Preflop solver, stages 1 and 2 (#82); seated-count flag (#94) | Short-stack tables; seat count | Tables are sound but the bot test fails (-0.28 [-0.68, 0.13]). Seat count -2.6 [-8.7, 3.2] | Both off | `docs/season2/notes/preflop-solver.md` |
| Phase profile (#83); endgame bench (#85, #91) | Real matches end short-handed | 38 of 53 800-hand matches end with five busts (an earlier "30 of 41" did not reproduce). Heads-up 300 BB: `ev3g` +57.6, skantbot8 +34.8. Later builds roughly level | Measurement. `ev7` was not shown to repair its losses; `ev7b` met both bars | `docs/season2/notes/phase-profile.md`, `docs/season2/notes/format-robustness.md` |
| First sparring bot (#89) and mirror bench (#90) | Find what a rival who read our code takes | Takes +81.1 ± 25.5 from five `ev3g` (first run; +85.8 ± 24.9 when re-run with the opponents' ordering pinned). Against `ev7b` and `ev8a` its level falls to about -10 (paired difference about -91) and it busts in 18 of 20 matches; against `ev8b` it loses 25.0 and busts in 20 of 20 | Bar met by `ev7b`, `ev8a`, `ev8b`, `ev8c` | `docs/season2/notes/mirror-x01.md` (local: `pool/forecast/x01_counter/LEAKS.md`) |
| Second sparring bot (#95) | Second round of red-team | +35.6 ± 25.4 against five `ev8b`. A rival bot that has not read our code makes +1.3 ± 25.6 | Still wins; the fix is to one preflop exploit's measurement of how that bot responds (trace running; details local) | local: `pool/forecast/x02_counter/LEAKS.md` |
| Research round 6 (#84); river bet size pricing (#96) | A rule for uniform river sizes | No build came out of round 6. Step 1 priced offline: one size parked pending a collector run; `ev8r` built | Pending bench | `docs/season2/notes/r6_endgame_ruin_blind_showdown.md`, `docs/season2/notes/river-size-pricing.md` |
| Scouting rehearsal (#67) | Do habits carry from stage to stage? | Ceiling of day-one knowledge +3.8 [-4.2, 12.3] BB/100 | Parked | `docs/season2/notes/scouting-rehearsal.md` |
| Bundle rebuild incident (#53) | A test fixture rebuilt builds during a run | 90 of 90 replays identical | Fixtures now build in temporary folders | `bots/variants/MANIFEST.sha256` |
| Self-auditing exploit (IDEAS E43), priced offline | Stop exploits when they stop paying | Saves +0.01 against the rival field; costs 2.25 against last season's kinds | Rejected (not an `EXPERIMENTS.md` entry) | `docs/season2/notes/rung-audit-pricing.md` |

## 4. What we learned about the game

- **The old opponent model never ran.** The real sandbox never sent the message it learns from (replay: 2,841 of 2,841; #1). Last season's result was the base strategy alone.
- **The bot goes broke too often.** On the held-out set of last season's kinds skantbot8 lost its stack in 46.9% of matches and the Gate 1 build in 24.3%; on the rival field the figures are 66% and 62% (reference build), and 51% for the candidate. Its bad calls come from an overrated hand strength: in busts it believes 0.63 and the true figure is 0.19 (#79, #86).
- **Matches are decided short-handed.** 44% of chips move with three or fewer players (#10). 38 of 53 complete 800-hand matches ended with one bot holding all the chips (#83; an earlier count of "30 of 41" did not reproduce).
- **A stack's value depends on the field.** How much a stack is worth changes with the opponents (#79). So we fit no survival margin on last season's tables.
- **House bots are not the real field.** They open and c-bet differently, so gains measured on house tables overstate (#18).
- **The money is in preflop fold equity.** Postflop bluffing probes were zero or negative (#32).
- **The edge shrinks if the field fights back.** At the third step of shift the edge is +6.7 [-1.0, 14.3] (#61).
- **Red-team bots find what crude probes find.** Against five copies of us, a re-raise-every-open habit won +31.4 (#58). The sparring bot took +81 or more from the third rung build and +35.6 from the candidate (#89, #95).
- **Specs go wrong, code does not show it.** The first hold rule failed because its specification was wrong (#73). The audit found eight more errors (#76).
- **Results move with hash order.** One match gave 19,871 to 22,831 chips depending on the order in which an opponent's code walked a set (#90); our own builds are deterministic. All new pairs run with a fixed hash seed.
- **Habits drift between stages**, so a scouting pipeline gains little (#67).
- **No season 2 rules are public yet** (`docs/season2/notes/upstream-check-2026-12-18.md`).

## 5. Ideas rejected or parked

| Idea | Why | Number |
|---|---|---|
| Naming a bot from its bet sizes (IDEAS A7, strategy 6.1) | Too slow and too coarse | 57% right after 40 hands |
| Per-opponent range model (E1) | Missed its bar | 24% against one third |
| Pooling evidence across similar seats (E10) | Failed two bars | Bar b -0.02 [-0.29, 0.29] |
| Optimal pay-to-learn (E15) | Missed bar | 6.2% against 15% |
| All-in calling rule (E13) | Interval includes zero | +1.0 (-4.3, +6.4) |
| Big-pot ranges (#47, #48) | Not worth building | +0.39 [-0.52, 1.22] |
| Survival call rule (E19) | Under bar | +1.17 [0.45, 2.11] against 2 |
| Steal shut-off fix (#64) | Failed twice | -4.7 and -1.6 on ghosts |
| Squeeze rung (#66) | Fails on real entries | +2.0 [-10.0, 14.8] |
| Push-or-fold tables (#82) | Test fails | -0.28 [-0.68, 0.13] |
| Seat-count flag (#94) | Unproven | -2.6 [-8.7, 3.2] |
| Self-auditing exploit (E43) | Fixed reading failed | +0.01 against rivals |
| Two postflop bets (E35) | Crude opponents gain more against them | +18.9 [3.2, 34.1] |
| Exact simulation of house bots (#42) | No usable gain live | +0.17 [0.00, 0.49] |
| Scouting pipeline (E30) | Ceiling too low | +3.8 [-4.2, 12.3] |
| Charge-the-callers rule B (#81) | Parked | house only +15.71 [10.89, 20.91] |
| Poisoning the table log | Rejected before testing: it would crash other bots | Not run |
| Learning strategy packs by chip reward in a match | Noise swamps differences | Not run |
| Learning raise-size response (E46) | Idea only | Untested |

## 6. Reading done

| File | One line |
|---|---|
| `docs/season2/research.md` | Overview of season 1 ("a luck-heavy ladder that rewarded field-reading") and the literature. |
| `docs/season2/notes/opponent_modelling_and_exploitation.md` | Safe exploitation line; our saved notes (not the web) say last season's winner used a model whose published thresholds are an attack surface. |
| `docs/season2/notes/solving_and_search_literature.md` | Solver families; a river solve fits in about 0.3 to 0.4 s, a turn solve does not. |
| `docs/season2/notes/evaluation_format_and_population_methods.md` | AIVAT can cut hands needed by more than ten times, but needs known strategies. |
| `docs/season2/notes/bot_competitions_and_practitioner_writeups.md` | Past contests; winners' write-ups mostly not retrievable. |
| `docs/season2/notes/sequoia_citadel_tournament.md` | A different event (60-minute builds), not like Fullhouse. |
| `docs/season2/notes/r2_action_only_inference.md` | What can be inferred from actions alone; mostly secondary sources. |
| `docs/season2/notes/r2_beating_adapters.md` | How to beat opponents that model us. |
| `docs/season2/notes/r2_contest_metas_and_twists.md` | Past rule twists in other contests. |
| `docs/season2/notes/r2_season2_test_design.md` | What the season 2 test may look like (inferred, labelled quote or guess). |
| `docs/season2/notes/r2_type_identification.md` | Identifying agent types from actions. |
| `docs/season2/notes/r2_variance_reduction_spec.md` | Variance reduction and a bench estimator spec. |
| `docs/season2/notes/r3_endgame_and_survival.md` | Calling off a 100 BB stack needs 52.8% equity with 200 hands left. |
| `docs/season2/notes/r4_shorthanded_and_exploration.md` | Beating weak bots short-handed; numbers only as good as a garbled table. |
| `docs/season2/notes/r5_population_exploits.md` | Public postflop advice is coaching opinion with no ranked data. |
| `docs/season2/notes/r5_preflop_solver_practice.md` | How practical solvers value called pots; no trustworthy 6-max table. |
| `docs/season2/notes/r6_endgame_ruin_blind_showdown.md` | Break-even equity for calls late in a match: 52.4% to 58.3%. |
| `docs/season2/notes/r7_bet_sizing_information.md` | One size per spot costs 0.05% to 0.3% of the pot against equilibrium. |
| `docs/season2/notes/r7_safe_exploitation_and_self_audit.md` | Bounding our own exploitability; stop rules. |
| `docs/season2/notes/browser_followups.md` | The portal needs sign-in; nothing readable. |
| `docs/season2/notes/verify-arxiv-2612.08993.md` | Fact-check of one cited paper; its verdict is in the file, not summarised here. |
| `docs/season2/notes/upstream-check-2026-12-18.md` | Check of the organisers' repository: no season 2 rules as of 18 December. |

## 7. Tools built

| Tool | What it does | Path |
|---|---|---|
| Bench | Paired runner, scorecards, container and subprocess modes | `bench/` |
| Container sandbox | Docker image with the real limits | `bench/container/` |
| Replay of last season | Rebuilds real decisions and replays them | `tools/replay_s1/` |
| Tracker | Rebuilds hands from one bot's view | `tests/test_tracker.py` |
| Real-data analysis | Scripts behind the real-match findings | `tools/real_analysis/` |
| Opponent model | Fits and tests the model | `tools/oppmodel/` |
| Ghost field | Stand-ins for the real field | `tools/ghostfield/`, `pool/virtual/` |
| Bot pool | Qualified public bots and scenarios | `pool/` |
| Rival field | Twelve rival bots and a kit | `pool/forecast/KIT/` |
| Sparring bots | Two red-team bots; leak lists kept local | `pool/forecast/x01_counter/`, `pool/forecast/x02_counter/` |
| Bot bundler | Builds frozen builds and debug twins | `tools/bundle.py` |
| Frozen builds | Hash-checked copies of each build | `results/experiments/ev3/frozen/` |
| Gate 1 kit | Runs and tables | `tools/gate1/` |
| Gate 2 kit | Seven bars, runner, report | `tools/gate2/` |
| Preflop solver | Offline push-or-fold tables | `tools/solver/` |

## 8. Not yet verified, and risks

- `ev8b` has not run against last season's real entries, nor its no-harm run (both running).
- Nothing on the held-out validate set, the four held-back rival bots or the sealed set for the new builds. That is Gate 2.
- The rival field is our own agents' guess at real entrants. It may not resemble them.
- The 2027 format and rules are unknown. The 2027 engine is an unverified open pull request.
- A bot written from our public code still beats the candidate (+35.6 ± 25.4).
- The container pins a hash seed that the official sandbox does not.
- The second sparring bot beats the candidate because one preflop exploit misjudges how it responds; the trace is running.
- Several intervals and commands are "not recorded" in the notes (see `EXPERIMENTS.md`).
- The repository is public. Suggest keeping the final build private (STATUS, "For Guneet").
- Weaknesses of our bot are kept in local files only: `pool/forecast/x01_counter/LEAKS.md`, `pool/forecast/x02_counter/LEAKS.md`.

## 9. What is running now and what comes next

Running (restarted after the 16 December shutdown): `ev8b` and `ev8c` no-harm units then the rival field to 120 seeds (8 at once, `results/experiments/ev8/`); real entries in the container (4, `docs/season2/notes/real-code-bench-2.md`); calibrated-equity no-harm run (`results/experiments/eqcal/`); re-raise answer v2 no-harm run (`results/experiments/ev3/`); squeeze defence v2 (`results/experiments/ev4/`); a trace of that exploit's measurement (`results/experiments/rungaudit/`).

Next, from `STATUS.md`:
1. Name the candidate after the no-harm run: `ev8b` unless it is below `ev8c` by more than 2 on last season's kinds. Extend the rival field to 120 seeds, once.
2. Gate 2 on that build: seven bars in `docs/season2/gate2-plan.md`, about 3 hours of machine time.
3. Fix that exploit's measurement; bench the river bet size (`results/experiments/ev8r/`).
4. A third sparring bot that learns only from the action log; a second generation of rival bots.

## 10. Where every record lives

| What | Where |
|---|---|
| Current state | `STATUS.md` |
| Every experiment | `EXPERIMENTS.md` |
| Every idea and verdict | `IDEAS.md` |
| Stages and gates | `KICKOFF.md`, `docs/season2/strategy.md` |
| Working notes | `docs/season2/notes/` |
| Next gate | `docs/season2/gate2-plan.md` |
| Gate 1 | `docs/season2/notes/gate1.md`, `results/gate1/` |
| Sealed look log | `SEALED_LOG.md` |
| Run results | `results/` |
| Pushed so far | `git log --oneline -8 -- season2-handoff` from the repository root; newest is `e098ace` ("candidates ev8b and ev8c, Gate 2 kit, second sparring round") |
| Kept on this machine only | third-party bots, real match data, the rival and sparring bots (`pool/forecast/`), notes that list open weaknesses |

## 11. Coverage

This record covers 96 of 96 entries in `EXPERIMENTS.md`, counted by heading. Entries named in the tables: #1 to #96 (a few share a row). Two facts are not in `EXPERIMENTS.md` and come from `STATUS.md` and `IDEAS.md`: the self-auditing exploit rejection and the squeezed-pot defence version 2 test.

## 18 December, evening

Gate 2 gave its answer. It failed on its first attempt. The candidate `ev8b` passed every bar about winning against our reference build `ev3g`, on opponents it had never met: last season's kinds +10.3, rival bots never seen before +7.5 (and fewer busts), real entries +16.5 at the tough table and +5.4 at the soft one, other formats +7.4, heads-up endgame +8.4. It failed two other bars. One of three crude-habit opponents gained +15.7 against a limit of +10. And three defence modules changed fewer than one decision per match. The sealed set stayed shut. The plan now has a "Second attempt" section. It amends the counter bar after the fail and says so openly: a defence only has to fire when its habit is being used.

The same evening we looked hard at the biggest known weakness. A sparring bot that never read our code and learns from play alone costs the candidate about 20 BB/100 at an ordinary table. We tried four fixes. Two builds that call more did not cut the damage enough. A belief that tracks how each opponent answers our own raises lost (-1.63). A "call as a plan" build passed its sparring bars but missed the no-harm bar (-1.06 against -1.0), and our own seat gained almost nothing (+0.3). Lesson: judge a defence by our own seat's damage, not by what the attacker loses.

Putting the older steal rule back lost on all three units, so the candidate's rule stays. The audit fixes stay too.

Guneet's three ideas were run. An own-range audit tool is being built. A bench with fresh stacks every hand is built. Its first reading is bad for both builds (`ev3g` -44.6, `ev8b` -9.6), and `ev8b` is far ahead of `ev3g` (+35.0). It showed that our tracker skips nearly every hand in that mode, so a fix, `ev8t`, is being built. The stack-value idea was rejected.

Still true: the repository is public, so the final build should stay out of it. Next: the second attempt at Gate 2 on fresh seeds.

## 19 December

For a reader who was away: this is the whole of 19 December, in the order it happened.

**Morning: tracker fix and Gate 2.** Guneet's fresh-stacks bench showed our opponent tracker lost track of almost every hand when stacks do not carry over. A one-flag fix gave the build `ev8t`, which plays exactly like `ev8b` in the standard format. Gate 2 was run a second time on new seeds, with two bars amended beforehand (habit and counters; both would still fail as first worded, and the files say so). The five performance bars passed again: last season's kinds +10.2, unseen rival bots +8.6, real entries +32.3 tough and +5.1 soft, other formats +5.9, endgame +7.1. Verdict: pass. The sealed set is still closed.

**Release checks.** A run of upload checks and a fuzz drill (malformed and unexpected messages) found three small faults: an illegal short raise, odd message types, and a second match in one process. Build `ev8u` fixes all three. Play is unchanged (0 of 10,405 stored, 11,405 live and 4,061 fresh-stacks decisions differ; 126 of 126 paired matches identical), so `ev8u` is release candidate 2 and the Gate 2 result is taken to stand for it. The test suite is not yet green: three tests fail in a full run and pass alone.

**What the day showed.**
- A coin-flip audit (5,280 matches) withheld each module at random inside matches. Every module earns on every table type. Only the trims of our own bets lose (-2.85 a spot).
- The adapting-opponent weakness narrowed to one bot. A second adapting bot, by a different author, did us no damage (+0.7 over 40 seeds). Even after 60 practice matches against our build it did none (+0.6).
- A detector for who treats us differently was killed: it could not separate the adapting seat from ordinary ones in 400 hands.
- Short-handed play showed no leak by position or stack. One narrower question carries on.
- Reading round 8 and the upstream check found nothing new.

**The open question.** We wrote twelve new rival bots with three models. Our gain over the old reference holds at about three quarters on them (+6.7). But two of them, each written in about twenty minutes by the strongest model, earn +24.0 and +20.1 at the same tables, against +23.6 for our candidate.

**Still running.** The trims on last season's real entries; the second layer of the coin audit; the hero-swap test (put those two bots in the hero seat on our own test tables).

**Evening.** Upload checks were repeated on `ev8u` and all pass. Then we put the two strong new rival bots into our own seat on our own test tables. On weak fields ours is clearly ahead of both, wherever the intervals clear zero. Head to head they win: a lone one of them among five copies of ours earns about +31 and +22, while one copy of ours among five of them loses about 19 and 16. Hand-by-hand accounts put the loss in three places, all decisions the bot already computes from how it expects opponents to respond. The next build therefore has to recognise which table it is at, and a plan for that is held until the audit at those tables reports. The test bench got faster with identical results (140 of 140 matches). An outside reviewer's two corrections both held up, and we had missed both: the 2027 branch already pins numeric threads, and our own first-week note already held the luck-adjustment recipe. Still running: the audit at the strong tables, our level against the number of strong opponents, the luck-adjusted scoring pilot, a free-fold cause test, and the test-suite re-run.

## 19 December, late night, to 20 December, morning

Short dated lines. Detail is in `EXPERIMENTS.md` (entries dated 2026-12-20) and the local notes named there.

- 19 Dec, night. E74: matches that start heads-up. The organisers' code has no bracket logic and their text says only "single-elimination bracket", so the format is unsettled. Against each of the two strong bots we win about one match in five (0.175 [0.100, 0.250] and 0.200 [0.125, 0.275]); against the five weak bots 0.982 and against 12 stand-ins 0.859. 3,840 matches, seeds 2601-2640 (`bracket-check.md`, local).
- 20 Dec. E75, first version: the range assumed for a bettor follows how often that player bets. Not adopted: it harms on one weak table type (older rival field, -14.71 [-26.84, -2.59] BB/100) though it pays heads-up (+2.80 [+1.69, +3.91]). Version 2 is running, read on fresh seeds only (`defence-trace.md`, local).
- 19-20 Dec. E72: a coin between our bot and each strong bot in one seat. First run 5,760 matches, 14 calls where chance gives about 0.1; the second coin keeps 8 of 15 with clear intervals, none flip. Follow-up C: no table statistic found that says when to switch. No hybrid is believed yet (`blend-coin.md`, local).
- 20 Dec. E71: played-out Swiss tournaments with the organisers' pairing code (60 bots, 40 rounds, three field mixes). Planning read at 8 tournaments per field only; the call per field is made once, at the last tournament (24). Not a decision (`swiss-scoring.md`, local).
- 19 Dec. E70: the code and last season's data settle that all six ids are in the first request and that ids are opaque; whether the real host keeps a process or ids across matches is not settled (`hand-one-facts.md`, local).
- 20 Dec. Coin audit finished (E57, E68): trims on real entries +1.10 [-4.25, +6.48] BB per spot pooled, so removed; second layer run (5,280 weak and 480 strong matches); strong-table section done; E68 curve test found no licence for any of 14 modules (`coin-audit.md`, local).
- 20 Dec. Short all-in rule checked: the 2026 engine does not ask earlier bettors to call the extra chips, the 2027 branch does; our bot gave no illegal reply on 135 requests per build (`format-assumptions.md`, local).
- 20 Dec. Reading, `own-notes-vs-live-ideas.md`: our own first-week notes already held a cap on exploit weight and a local best response probe; both were used by no idea until E76.
- 20 Dec. Reading, `reading-defence-vs-frequent-aggressors.md`: raw equity overstates what a marginal hand earns, so a call needs a plan for the later streets, not the flop price alone (sources: solver reports, mostly snippets).
- 20 Dec. Reading, `reading-safe-exploitation-and-tournaments.md`: "risk only what you have won" is not safe (Ganzfried and Sandholm 2011, Proposition 1); safe versions count what the opponent has given away, not chips won.
- 20 Dec. Reading, `heads-up-sources.md`: no published loss figure for all-in-or-fold play at 15 to 30 big blinds was found; it has to be measured here.
- 20 Dec, morning. E76 queued (local best response probe). E77 queued behind E75. E78 and E79 analyses and a reading job on short-handed play started (see `IDEAS.md`).

## 20 December, morning

Short dated lines. Detail is in `EXPERIMENTS.md` (entries dated 2026-12-20) and the local notes named there.

- E75, second version: the range follows the line of bets. Neither version harms on any no-harm table. The plan-priced one (`v2p`) goes forward: heads-up +2.37 [+1.48, +3.26] BB/100 on fresh seeds, pooled about +2.10 (`defence-trace.md`, local).
- E77: with the defence fix on, the entering modules do not recover at strong tables (none of three recovered, one partly). The strong-table loss needs another cause (`coin-audit.md`, local).
- E78: a strong table is not mainly a short-handed game. The late-table share is mixed (82% in one mix, -104% in another, intervals span everything). Most of the early gap is in hands against the strong bots (`swiss-where-chips-go.md`, local).
- E79: real top tables are calmer than our strong tables on 5 of 8 statistics (winner share 68% against 81% to 85%). Our strong tables are a stress case, not a forecast (`real-vs-sim-table-shape.md`, local).
- E80: handing the seat to strong bot 2 when the table shrinks: pooled +4.4 [-1.4, +10.6] and +3.3 [-4.0, +12.0], and a loss at the weak table. Dropped (`handover-shorthanded.md`, local).
- E72 part D: the three-decision rule holds on fresh seeds (3,360 matches). Weak table +12.1 [+4.9, +19.8]; strong pool +6.0 [+3.2, +8.8] (`blend-coin.md`, local).
- Builds: `ev10a` and `ev10b` run level or better pooled (+1.38 and +2.58), but removing the trims is not shown to help and harms one unit. The trims stay. `ev10c` (`ev10b` with the trims in) is the base for the next comparison (`ev10-candidate.md`, local).
- Single-file build of the three-decision rule passes the identity, validator, size and timing checks. On `ev10c` the rule is absorbed, no harm (weak table +5.1 [-1.6, +12.5]). Plan-priced calls are flagged at the weak table, so a larger run is needed. No unit harms against `ev8t` (`advised-build.md`, local).
- E71, final call at 24 tournaments per mix: `ev8t` P(top 6) is 0.583, 0.000 and 0.000 as the share of strong bots goes from a tenth to a half; mean rank 5.71, 15.38 and 27.00. Knowing the table is worth a place in all three mixes. The first-order arms overstate (bias check), and the strong bots are more extreme than real ones (`swiss-scoring.md`, local).
- Reading: little is published on play by player count or on fast outlier detection with counts; the figures that exist feed E81 (`reading-shorthanded-and-entry.md`, `reading-fast-detection-and-reraise-defence.md`, local).
- E81 (do the modules use opponent rates that lag the truth) is started. No result yet (`rates-vs-truth.md`, local).

## 20 December, afternoon

Short dated lines. Detail is in `EXPERIMENTS.md` (entries dated 2026-12-20) and the local notes named there.

- E81, true rates handed to the modules from hand one: strong table 1 +1.3 [-5.4, +7.6] BB/100, strong table 2 -5.3 [-9.7, -1.1]. The sums are wrong, not the learning speed (`rates-vs-truth.md`, local).
- E85, strong-opponent detector: sensitivity 0.40 at hand 40 against a bar of 0.80; failed all three fixed readings, no build made (`switch-detector.md`, local).
- E88, hand the match to the second bot when it starts heads-up: harms by its fixed reading (share won against the weak five -0.102 [-0.135, -0.073]); not adopted, parked until the organisers say what a bracket match is (`hu-start-switch.md`, local).
- E83, eight builds, all three stages (17,280 matches): defence change out, plan-priced calls out (harm at the weak table), three-decision rule in. Candidate is the rule on the hardened base: pooled weak +3.7 [+1.4, +5.9], strong pool +5.5 [+1.7, +9.2], rival unit -4.9 [-12.9, +3.1], no unit harms (`candidate-factorial.md`, local).
- The weak-table loss from plan-priced calls is mostly in ordinary matches, not from going broke (-6.98 BB/100 in total, -5.01 of it in the 370 matches where neither build goes broke).
- Reading on switching between strategies: a floor-weight mixture is the nearest published soft switch; no source gives observation counts for a live switch (`reading-switching-and-robust-response.md`, local).
- Final-test plumbing dry run: 72 matches in the container, every paired difference exactly 0.0, 0 errors, 179 matches per hour (`results/gate3/README.md`, local).
- Change of method. The inventory of hand-level proof found none of the 19 shipped parts with trace, hand index, reconciled sum and firing count together, none of the 36 dropped ideas with both a trace and a reconciled sum, and 13 unexplained contradictions (`retro/INVENTORY.md`, local). From now on every deciding result gets a hand-level trace in the original trace-table form before it is reported, and earlier decisions are traced in the ranked order.
- Running: five traces (plan-priced calls, the trims, every formula term at the strong tables, the three-decision rule, the defence change), outputs under `results/experiments/trace_*/`, results pending. The final test has started in part: the reference arm is run first and blind, before the candidate is frozen (`gate3-plan.md`).

## 20 December, late afternoon

Short dated lines. Detail is in `EXPERIMENTS.md` (entries dated 2026-12-20, afternoon) and the local notes named there.

- Trace of the trims: sign differs by field (weak table -8.19 [-13.13, -3.46], house bots +5.71 [+2.67, +8.86] BB per trim). No change (`trace_trim/`, local).
- Trace of plan-priced calls: weak table -6.98 [-10.84, -3.17], strong tables +8.62 and +13.45, gain sits in which build survives. Stays out (`trace_v/`, local).
- Two in-match corrections of those tables, on paper (E90): neither helps. Killed (`trace_trim/shadow*.out`, `trace_v/shadow_e5.out`, local).
- Ledger of the preflop formulas: strong-table error is mostly one probability, the other fields cancel. Not built; joint paper test next, bar fixed first (`trace_ledger/`, local).
- Trace of the defence change: every match-level interval includes zero. Stays out (`trace_d/`, local).
- Trace of the three-decision rule: weak table +5.49 [+1.09, +9.92], decision A +2.97, B +1.16, C -0.30. Rule stays; decision C is being decided on seven fields (`trace_r/`, local).
- Pre-freeze checks on both candidates pass in the container (0 errors, slowest 176 ms); one replay difference under heavy load is open (`ev11prep/summary.txt`, local).
- Final test: reference arm started blind at 15:19, 96 of 720 matches on the first field at 15:40 (`results/gate3/ev11/run_log.md`, local).
- Veto check on the shipped bot: small volume, no change yet (`trace_v/HAND_INDEX.md`, local).

## 20 December, evening

Short dated lines. Detail is in `EXPERIMENTS.md` (entries dated 2026-12-20, late afternoon) and the local notes named there.

- Joint correction of the preflop formulas, on paper: best version +5.4 and +3.3 at the two strong tables, -3.2 weak table, -7.7 stand-ins, -1.9 house bots, -1.0 older rivals. Bar (at least +3 at both strong tables, no worse than -1 elsewhere) missed; not built (`trace_ledger/shadow_joint*.out`, local).
- Sequential test on the answers to our raises: nothing detected by hand 80 at the fixed false-alarm rate; no threshold meets the chip bar on a second look (nearest +3.4 and +1.5). Not built (`trace_ledger/shadow_seq*.out`, local).
- Our own stack as the signal, and a cut by class of hand: no threshold meets the bar. The rules stay (`trace_ledger/shadow_stack.out`, local).
- Why the strong bots answer our raises differently: a different named cause for each bot, confirmed by swapping one input in a replay of their own code. No change from this alone (`trace_us/FINDINGS.md`, local).
- Single-hand replay tool adopted for single changed decisions: 0 failed replays of 399, 2.5 to 2.8 times the information per machine hour. It cannot see opponents reacting to how often we do something (`forkhand/validate.out`, local).
- Bust index at the strong tables: 192 and 188 hands explain 80% and 104% of the loss; a slow drain, not a few big hands; fixing the bust hands would lose chips (`trace_bust/HAND_INDEX.md`, local).
- Tournament exchange rate: 1 BB/100 at strong tables equals 2.9 / 4.7 / 7.6 BB/100 at weak tables with 10 / 25 / 50% of the field strong. Mixed-sign changes are read with it from now on (`exchange/exchange.md`, local).
- The second bot as the entry, and a hybrid: stored mean place 3.6 / 7.9 / 14.7 against our 5.7 / 15.4 / 27.0; a hybrid only pays when strong tables are almost never judged weak. Direct four-entry measurement started (`exchange/hybrid.md`, `entry4/`, local).
- Final test: reference arm house unit done (1,680 matches, 0 errors or time-outs); container units expected about 20:00 (`results/gate3/ev11/run_log.md`, local).

## 20 December, early evening

Short dated lines. Detail is in `EXPERIMENTS.md` (entries dated 2026-12-20, early evening) and the local notes named there.

- Rule follow-up: the reading fixed for dropping the flop part of the three-part rule is not met (below zero on two units, above zero with the interval excluding zero on three). All three parts stay (`trace_r/`, local).
- Candidate frozen at 17:35 (`ev11` = hardened base plus the three-part rule); candidate arm started on the reference arm's settings. Nothing read except match counts and safety counts (`results/gate3/ev11/run_log.md`, local).
- Outside checks, interim: static checks pass; the rule changes 3.60 decisions per match on 20 house matches; no slow or failed hero decision in the first 30 container matches. Three plan readings added to `gate3-plan.md`, two of them marked as made after safety counts were seen (`ev11/outside/outside_checks.md`, local).
- Stop-loss on the bluff-raise rules, on paper (E97): meets its reading (Score1 +7.01 [+3.16, +11.06]) but no better than the two earlier switches. Not built on its own (`trace_ledger/budget_shadow.out`, local).
- Reading pass on playing for tournament place: the robust bot won the rank-style ACPC division; no published size for the weighting; our own notes' "chips are all equal" lines are right inside one match only (`notes/reading-22-tournament-place.md`).
- Gift gate on paper (E98): killed at step 1; no pre-registered gift is free of false alarms on both strong designs (`giftgate/gift.md`, local).

## 20 December, evening (2)

Short dated lines. Detail is in `EXPERIMENTS.md` (entries dated 2026-12-20, evening) and the local notes named there.

- Four entries on the same seeds (1,140 matches each): our bot +64.8 / -19.5 BB/100 at non-strong / five-strong tables; strong bot 2 +48.0 / -0.8; cross 1 +69.9 / -12.6; cross 2 +41.0 / -13.9. Cross 1 beats our bot on both pooled measures (+5.0 [+0.3, +10.0] and +6.9 [+2.1, +11.7]); cross 2 is worse at weak tables. Strong bot 2 earns 48 less on the house field and goes broke in 44% of matches there against 13%. 0 hero errors (`entry4/entry4.md`, local).
- One stale value table brought up to date, measured by single-hand replay: weak table +14.69 [+3.83, +25.96], strong tables -16.46 and -12.15 BB/100. Reading fixed beforehand not met; stays out (`trace_ledger/fork_R.out`, local).
- Tournament stand-in, longer events and lower strong shares: at 40 rounds strong bot 2 as the entry reaches the top 3 in .505 of tournaments against .065 for our bot at 10% strong; the flip sits between 2.5% and 5% strong. The 40 rounds are our assumption; season 2 length is not published (`exchange/rounds/rounds.md`, local).
- Play table for humans: `tools/play.py`, 5 tests pass, `docs/season2/PLAY.md`. Being folded into last season's `bots/human_cli` at the owner's request; in progress.
- Owner: only one bot can be entered. Owner asked for a full read of last season's documents and scripts and a consolidation of tooling onto last season's; both started 18:20. One look logged at 18:07 (descriptions of the held-back bots; no code or results; candidate already frozen). Extra candidate copy for one unit started 18:26 (`results/gate3/ev11/run_log.md`, local).

## 20 December, evening (3): last season's originals and the tooling fold

Short dated lines. Detail is in `EXPERIMENTS.md` (entries dated 2026-12-20, evening) and the local notes named there.

- Season 1 deep read: four readers on the original documents and scripts, 176 conclusions with file and line (`results/experiments/retro/season1/`, local). Seven disagreements with this season sent to hand-level proof.
- Tooling folded onto last season's: one human seat (`bots/human_cli`), one statistics module and one reply judge in `harness/`, and last season's two commands now run the real protocol by handing over to the season 2 runner. 66 tests. Pushed `153e260`, `3ea5683`.
- Last season's self-compare test, run without its shortcut: not reliably zero (one run +694.8 on a table); cause is bot memory kept between matches inside a reused worker. The season 2 runner gives exactly 0.0.
- Generated files: 9,355 one-per-replay wrapper files made most of the 2.2 million lines; ignore rules cut untracked entries from 20,313 to 819; nothing deleted; delete list waits for the owner.
- Last season's opponent profile is dead in our base (0 of 17 fields fed; 15 dials inert all season). Fed as it was, it does not improve the equity number and is not surgical: stopped. The range fix alone is being measured.
- Proofs: last season's all-in rule stands (420 decisions; the three-hand "too tight" reading refuted). The re-raise override is not the cause of the bust hands (the index had selected losing hands). Last season's real busts were mostly single pots (7 of 9).
- Reading 23: an opponent faces a bet about 80 times in 400 hands but faces ours only 12 to 16 times.
- Safety item open: one candidate house match in 1,680 had a 1.028 s decision under heavy machine load; replay with CPU timing is running.

## 20 December, evening (4): what was closed, what was cleaned, where the trade sits

- Disk and machine: temp folders, package caches and 80 stopped or idle containers removed (free disk 471 GB to 511 GB); two tests that leaked temp folders fixed; a side worker that was dumping large decision logs and running containers during the final test was stopped and cleaned (6.2 GB to 0.14 GB); a load governor now pauses side replays when the machine is too busy for the final test.
- Closed by readings fixed beforehand: learning within a match how opponents answer our own bets; valuing the hands still to play when the stack is at risk (worth having only where staying at the table has positive value).
- Kept: a per-opponent count from the action log that separates our good large calls from our bad ones at weak and strong tables alike (E105).
- Probe learners: two of three cannot farm the build; the third takes about 12 BB/100 heads-up through the spread of results.
- Change of plan: no more switches for the whole style. The style difference is being split into situations by single-hand replay (E106).
- Final test at 20:05: reference half done except one unit; candidate half about a third through its three container units; verdict about 02:00.

## 20 December, night (5): v1 named, and the pool rebuilt around behaviour

- Final test finished 23:03: `ev11` passed against `ev8u` (weighted total +1.9 [+0.5, +3.4] BB/100; no errors or time-outs in 1,440 container matches). `ev11` is skantbot2 v1; `tools/play.py` now starts it by default.
- An agent playing by hand found a hole in 25 hands that the bot matches had missed. Cause on our side: the tables used day to day held too few kinds of play, and coverage was never measured with bet sizes or lines.
- Pool programme started (E107): coverage map, reading 25 (54 behaviour types), catalogue opponents in develop and held-back variants, habit grid, five red-team authors (two sealed), six AI play sessions, and the best-response probe (E76, queued since week one).
- First red-team results: two bots beat both builds heads-up on their own seeds; on fresh seeds the edge is smaller (we went broke in 48 and 43 of 80 matches). Both lose at six-player tables.
- Closed: the seat-order belief fix does not go forward alone (+0.33 [-0.29, +0.90]).
- Disk: free 725 GB; stored matches 6.1 GB (from 16 GB); the container store fell to 3.0 GB when the final test's pools ended.

## 21 December, small hours (6): what the pool was missing, and the base of v2

- The pool measured by behaviour: 134 opponents had ever been seated in day-to-day work, none of the 233 third-party develop bots among them, and the four judging tables hold 6 distinct bots. Ten behaviour types were held by 0 to 4 bots.
- Census of the real season 1 records (aggregate only for validation and sealed bots; logged): 36% of the real field has no pool bot near it; one style group is 13% of the field and 41% of the identified top 64, and our pools cover 22% of it. Stand-ins for every cluster are being built; two census fields become standing tables.
- Catalogue: 106 opponents for 53 behaviour types. Heads-up on the twelve closest types the released build lost 283 of 840 matches, the crossed build 172.
- The patch arm (one change at the shared calculation in our own code) failed two of its six bars. Hand-level why: a change at one decision is not a plan for the hand (E111).
- The range fix alone passed its full-match test (combined +15.99 [+4.69, +28.49]).
- Reading 26 (leagues and exploiters) adopted as method; red team round 2 started against the crossed build, with the reading that can kill E109 fixed beforehand.

- Consolidation: last season's 369 one-off scripts, outputs and notes left the repository root for `archive/season1/scripts/` and `docs/season1/` (65 tracked files as renames; the 304 untracked ones moved locally and stay out of git). The root now shows only the living parts. Root tests: 100 passed after the move.
- Last season's 7.9-to-7.13 changes re-tested inside this season's base (`results/experiments/retro/v79base/`, local): 9 of 10 are still alive; the two changes of one kind are worth keeping (reverting them costs up to 64 BB/100 combined); of the seven of the other kind one is better in its 7.9 form by the replay reading and goes to a full-match test only if our own code stays the base.

## 21 December, before dawn (7): why the crossed build loses its stack, and what its replies assume

- Red team round 2 (three open authors and one sealed, each with match access only, against the crossed build): on fresh seeds it went broke in 60, 46 and 44 of 80 heads-up matches (v1: 65, 52, 68; strong bot 2 whole: 48, 25, 34). The reading fixed beforehand (60%) is missed at 62.5%, so the heads-up argument for the crossed build falls; the base decision stands on strong tables, level fields and code size. The sealed author reports 61 of 80 on its own seeds (bot unopened, logged).
- Restoring the one dropped situation (`ev12b`) met neither fixed reading; the base stays `ev12a`.
- Bust trace, first part (480 paired matches on real-code line-ups): while both builds are alive the crossed build is ahead hand for hand by +4.87 [+0.60, +9.14] BB/100, and gives back 9.19 in the hands it is no longer there for. The rest of the trace is pending.
- Trace table of the crossed build's replies (552 matches, every card known): what the reply model assumes against what is true, by size and street (details local). A shadow value that widens ranges with frequency failed its reading a second time and is dropped.
- E116 (two numbers per opponent: how often, and how much it means): the ceiling is real (+34.8 BB/100 heads-up, +4.8 at strong tables on all-in pricing); learning it from our own showdowns fails (2.3 events a match); a census with cards known shows last season's real field mostly honest, the top 64 between our strong rivals and the house bots; a style rule and a fixed action-log rule both miss their readings (the second on one weak field). No rule ships. E117 follows from it: one belief for both replies, tested on stored data.
- The largest loss class sat in our own code: traced to file and line, a shadow value met its reading (+21.5 and +17.0 at the two strong tables, level at the honest weak fields), and it is now a build (a flag on the builder) being measured in real matches and by fork replays (E91).
- Habit grid confirmed: v1 has six holes; the crossed build closes its two worst, shares three and has four of its own at six-player tables.
- Real-code development bots: 154 of 233 run; Swiss rounds in the container are under way with full records kept.
- Cleaning: about 4 GB of generated raw data of closed studies deleted (list local); the play table no longer shows the minimum twice; last season's bust-hand battery runs again and lists each build's known failures (v1 7 of 41, the crossed build 15: it gets two of v1's seven right and seven others wrong).

## 21 December, morning (8): a stack is worth a curve, not a count of chips

- Three single repairs of the crossed build went to real matches, each with its reading fixed first. The repair in our own code gained +5.87 [+0.65, +10.86] at the strong tables and cost -7.25 at the weak fields; kept to its one paying class it did not repeat on fresh seeds (+1.19 [-4.28, +6.42]) and is closed. The measured answer table cost -6.37 at the weak fields whole and is closed; kept to the one part the bust trace named it is level (+0.71 [-3.96, +5.38]) and waits for its real-code leg. The price of going broke as a constant read from the kind of table is +1.58 [-2.72, +5.87] at the weak fields with 57 lost stacks against 72, and -6.97 at the strong tables.
- Why a gain of +25 per 100 hands in single-hand replays did not show in full matches: the strong opponents adapt. Once we stop giving up they do the thing we answer up to 15 points less often and with stronger hands. The replay tool is exact for the hand (176 of 176) and stands for the match only when the change leaves what opponents have seen of us alone.
- Real entrants' code, six line-ups in the container (1,152 matches, no error or time-out): the crossed build is +9.07 [+3.42, +14.98] over v1 at the four tables that look like last season's top 64 and -4.93 [-13.5, +4.5] at the two that look like the field. Both builds lose their whole stack in a fifth to a half of matches at four of the six tables and still average +27 to +85.
- That fact has a cause that can be measured. Final stack against current stack, on every unselected stored match, table strength removed: at the strong tables and heads-up a stack is worth its face value; at weak and real-code tables its value bends (a chip in a short stack is worth 2 to 3.5 chips of final stack, a chip on a large one 0.5 to 0.7). A single price of going broke does not fit (E119 closed). By the fitted curve an even-money all-in for a full stack needs 0.78 to win at hand 50, not 0.50.
- E120: weigh every outcome by that curve. One step of policy improvement on a measured value function; nothing tuned; small pots untouched. As a build on fresh seeds: +5.07 [+0.86, +9.35] at our own weak fields with 73 lost stacks against 104 of 432 (reading met); -1.97 [-8.09, +3.73] at the strong tables, being extended to 64 seeds. Its leg against real code is next in the container.
- The table read (E118), out of sample at three real-code tables: no visible harm, no gain, and the tables it reads as strong are not the ones where a hand is worth less to us. Our own results, clipped hand by hand, tell the strong tables apart by hand 100 but one lost pot flips them in a quarter of matches. A switch is built only if the curve's cost at the strong tables calls for one.
- Four changes sit behind proved switches in one copy of the second bot (all off is byte-identical to the base; each switch equals its stand-alone build in 27 of 27 identity matches); the curve is being added as a fifth.
- Pool: 154 of 233 real-code bots run clean (uncovered share of last season's field 36%% down to 29.4%%); 59 bots written by language models are staged behind a corrected adapter; a heads-up payoff table of the whole develop pool is running.
- What the red teams said still stands unrepaired: heads-up, both builds lose more than half their matches to bots written to pressure them; at six-player tables the same bots lose. A heads-up-only form of the per-opponent read is the next test (E124).
- Housekeeping: nothing was folded overnight. A manifest of finished studies' bulk data is being written; the tooling fold and the container prune are done when the container legs finish.

## 21 December, afternoon and evening (9): the second v2 candidate, five ideas closed, one tree

- First v2 candidate on real code: +12.04 [+6.70, +17.39] over the base on 478 container matches, +10.07 [+4.86, +15.46] over v1 on six more line-ups. On line-ups of model-written bots it was behind v1 (-5.45 [-12.98, +2.35]); the cause was one estimate of how often an opponent gives up to a bet, which mixed what he did in different situations.
- Second candidate: the same estimate kept by role. Against the first candidate: model-written bots +15.00 [+9.98, +20.05]; own weak fields +11.37 [+8.99, +13.58]; own strong tables +0.15 [-3.22, +3.53]; six real-code line-ups +4.62 [+1.55, +7.73]. Against v1 on real code +14.68 [+9.44, +20.01]. It is the working v2 and can be played (`tools/play.py --table 6max --bot v2c2`). Still owed: the 478 real-code ids, the exploiter regression, a red-team round, the final test.
- Closed by readings fixed beforehand: pricing survival in the opening round (three builds, best -0.39 [-3.64, +2.96] at real code); the table detector as a gate on the curve; a table-aware stack value (nothing countable beats hand number and stack size); the role split for the other two roles; the read of a player who bets first at six-player tables. The same read in two-player play stays open.
- Method lesson, twice more today: reading a pattern off the lost hands alone pointed at faults the full table of decisions did not support. Every verdict now uses all decisions, and the paired difference for causal claims.
- Tooling: one command runs the whole test battery against a stored reference; the repository was cut down and merged into one tree (697 tests pass, stored tables reproduce). Layout changed: everything now sits at the repo root (commits 6a8f989 and 7879138).

## 21 December, night, and 22 December (10): v2 declared; which build to enter is open

- Candidate 2 passed its remaining legs: exploiting bots +9.19 [+7.59, +10.82] six-player and +8.82 [+7.51, +10.11] two-player over candidate 1; 478 real-code ids +2.44 [-0.61, +5.51] over candidate 1 and +12.27 [+6.85, +17.62] over v1 (lost stacks 74 against 93 for v1).
- Red-team round 3 (three black-box authors): no new weakness against the previous candidate; two-player results level; an attempt to mislead the learning lost money for its author; a six-player attacker took no chips from the build head to head but lowered what it earns from weak players (-53.2 [-68.2, -36.4], the same for candidate 1: inherited). A first guess of the cause was wrong and was replaced by the re-test.
- Closed by readings fixed beforehand: E134 (bet thinner for value), E135 (a computed reply the build already had; the first note was wrong about that and is corrected), E133 (two-player read: -0.91 [-2.53, +0.71]; per-hand gain real, match result unmoved), E136 (opening hands).
- The validation look ran 3,312 matches on identical deals: candidate 2 minus v1 pooled +8.93 [+5.12, +12.63]; parts +16.31, +2.19, +8.28; lost stacks 347 against 389 of 1,104. Bars met. v2 = candidate 2 (`tools/play.py --table 6max --bot v2`).
- Open: in one of the three parts candidate 2 is behind candidate 1 (-10.54 [-16.48, -4.51]) and ahead in the other two (pooled +2.87 [+0.09, +5.56]). Which build is entered is not decided from this look. Held-back and sealed sets untouched.
- Process: two workers finished without reporting (11 hours and 2 hours lost); every long job now gets a done-marker that the lead waits on.

## 22 December, evening (11): the entry build is v2

- The one open point did not reproduce on develop: develop rivals +1.02 [-4.72, +6.32], own strong tables -0.95 [-3.08, +1.19] (96 further seeds), mixed strong tables +0.65 [-4.49, +5.84]; five more ideas closed on stored hands (E137 to E141), two opened (E142, E143). v2 stays the entry build; held-back opponents still unseen.
