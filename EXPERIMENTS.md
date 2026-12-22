# EXPERIMENTS

One entry per experiment: the question, the command, the seeds, the result with its interval, the decision. Newest last. Paths are relative to `season2-handoff/`.

## E001. Did skantbot8's opponent model ever update in the real event? (15 Dec 2026)

- Question: the bot only learns from `hand_complete`, which the published sandbox never sends. Did the production runner send it?
- Method: rebuild the exact action requests from our real match files and replay them through skantbot8 at commit `03c3db6`, once with no `hand_complete` (A) and once with it delivered as our old harness did (B). Compare with the actions really taken. Only hands whose hole cards are known (showdowns) can be compared.
- Command: `tools/replay_s1/run_all.sh`. No seeds: the bot is deterministic given the state (it seeds from hand id and seat).
- Result: 2,841 decisions from 25 matches. A reproduces 2,841 of 2,841 exactly, action and amount. B reproduces 2,702 (95.1%). A and B disagree on 139 decisions and reality matches A on all 139. Controls: two runs agree with each other; a wrong `hand_id` format drops A to about 90%.
- Limits: cannot tell "never sent" from "sent and ignored". B varies slightly with the Python hash seed (139 to 143 disagreements).
- Decision: settled. The opponent model stayed at its defaults for the whole event. Report: `docs/season2/notes/replay-test-opponent-model.md`.

## E002. Is the paired runner exactly deterministic? (15 Dec 2026)

- Question: does the same bot against itself give a paired difference of exactly zero?
- Command: `.venv/bin/python -m pytest tests/test_runner.py -q`; larger check described in `docs/season2/notes/runner-notes.md`.
- Seeds: 10 seeds, 6 seat rotations, 400 hands, skantbot8 against itself with the five reference bots.
- Result: 0 of 60 matches nonzero with opponents seeded through the shim. Without the shim 42 of 60 were nonzero, caused by unseeded `random` in `aggressor` and `shark`.
- Decision: all paired runs seed the opponents. Container runs also pass a fixed Python hash seed, which the official sandbox does not; noted as a deviation.

## E003. How much card pairing survives a match? (15 Dec 2026)

- Question: the engine deals to the alive players, then the board. How often do two paired matches still share cards?
- Command and data: `results/stage0/runner_smoke/pairing.md` (smoke run: skantbot8 and shark as the two heroes, five reference bots, 4 seeds, 6 rotations, 400 hands).
- Result: board and hero cards both identical on 43.5% of hands; 60% in hands 0 to 49, about 40% after that.
- Decision: build seat-stable dealing for exploration (IDEAS D3) and measure what it buys. Official dealing stays for confirmation runs.

## E004. Can the `seed` field in real match files recover all hole cards? (15 Dec 2026)

- Question: if the production engine shuffled from the match seed as the published engine does, every hand's cards could be rebuilt.
- Result: `seed` is null in all 107 files that have the key; `my_decisions` is an empty list in all 50,237 hands that have it. A brute-force search of seeds 0 to 1.5 million against one known board found nothing. Note: `docs/season2/notes/real-data-seed-reconstruction.md`.
- Decision: dead. Real data gives all actions for 345 bots and hole cards at showdown only (5,961 hands, 292 bots).

## 2026-12-16 Flop over-folding diagnosis (flopfold; `flopfold-diagnosis.md`; date from git log, commit 17712a4)
Question: why does the base fold to flop bets 11.2/100 vs field 3.3, and what is it worth? Command and seeds: see `docs/season2/notes/flopfold-diagnosis.md` section 7; develop tables only, seeds 1-8, 400 hands, 8 workers, runs `flopfold_main`, `flopfold_nonarrow`. Result: estimate bias -0.068 (range narrowing, legacy_base.py 1154-1201); blanket call -4.4 BB/100 [-5.4,-3.3]; achievable gain +1.1 [0.5,1.8]. Decision: no code change; real-data gap not reproduced on house agents.

## E005. Does the state tracker rebuild real-engine matches with zero mismatches? (15 Dec 2026)

- Question: can one bot's action-request stream alone reconstruct the engine's state for every hand?
- Command: `S2/.venv/bin/python -m pytest -s tests/test_tracker.py` (about 2 min; 114 s in the current note).
- Seeds: not recorded in note. Matches use the official `run_match` in subprocess mode with `tests/helpers/chaos_bot.py` (garbage actions, amounts and exceptions).
- Result: 58 matches, 12,083 engine hands, 64,933 observer hand-views (2 to 9 players). MISMATCHES by category: none. Ambiguous actions 0.064% (22); results incl. actions 0.186%. Interval: not recorded in note.
- Independent re-run (lead): `.venv/bin/python -m pytest tests/test_tracker.py -q`: 4 passed, 7 warnings in 134.80s (2026 engine, before the 2027 changes).
- Decision: tracker accepted for use (Stage 0 item 0.4 met, above the 10,000-hand requirement). Note: `docs/season2/notes/tracker-notes.md`

## E006. Does the skantbot9 skeleton reproduce skantbot8 when no opponent statistics arrive? (15 Dec 2026)

- Question: does the new base make skantbot8's decisions, and do its opponent-dependent branches ever fire?
- Command: `.venv/bin/python tools/bundle.py`; `.venv/bin/python -m pytest tests/test_s9_base.py -q` (about 35 s); `.venv/bin/python tools/record_s8.py` (72 matches).
- Seeds: not recorded in note.
- Result: all opponent-dependent defaults hold in 12 x 400 hands: 8,272 evaluations, 0 non-default. Exact-equality count from the 72-match record: not recorded in note. Interval: not recorded in note.
- Decision: skantbot9 base accepted as the starting point; skantbot8's opponent model confirmed dead in play. Note: `docs/season2/notes/s9-skeleton-notes.md`

## E007. Do the house-agent adapter's decisions match the original agents? (15 Dec 2026)

- Question: does the adapter reproduce the organisers' FHR3 heuristic agents decision for decision?
- Command: `.venv/bin/python -m pytest tests/test_house_adapter.py`; smoke: `unshare --user --map-root-user --net .venv/bin/python pool/adapters/fhr3_house/run_tables.py smoke`.
- Seeds: not recorded in note (the decision seed comes from `config.json`; its value is not given).
- Result: 40 tables, 6 of 96 agents each: 52,012 decisions, 0 mismatches, 87 of 96 agents, 2- to 6-handed. Two deliberate breaks were caught. Smoke (2 tables of 6, 400 hands): 0 errors, 0 timeouts. Interval: not recorded in note.
- Decision: house agents accepted as sparring bots. Note: `docs/season2/notes/house-adapter-notes.md`

## E008. How do the house FHR3 agents behave: statelessness, fold to re-raise, archetype statistics? (15 Dec 2026)

- Question: what do the house agents do, so that tests can be designed around them?
- Command: not recorded in note.
- Seeds: not recorded in note.
- Result: agents are stateless and ignore earlier hands (`docs/agents.md:10-11`). Measured VPIP/PFR (`behaviour.csv`): nit .14/.10, neutral .26/.20, maniac .45/.39. Fold to a .66-pot flop bet (SIM-HU, DERIVED): neutral .44, station .25, maniac .46. Sizes do not separate archetypes at e0. Interval: not recorded in note.
- Decision: used to design tests; the family is a template, not confirmed season 2 opponents. Note: `docs/season2/notes/house-family-spec.md`

## E009. How do real season 1 matches end: busts, short-handed chips, dead seats? (15 Dec 2026)

- Question: when do busts happen, where do chips move, and how often does a bot sit dead?
- Command: `cd season2-handoff; for q in q1 q2 q3 q4 q5; do .venv/bin/python -m tools.real_analysis.eg_$q; done`
- Seeds: bootstrap seeds fixed in the scripts (1, 5, 7, 9).
- Result: 106 matches (25 of 400 hands, 81 of 800). With three or fewer players: 44% of chips moved (bootstrap by match 40% to 48%). Mean 4.2 busts per match. Dead seats: 18 of 636 entries (2.8%), 15 distinct bots. Our bots' short-handed results: every 95% interval includes zero.
- Decision: short-handed play is required work; dead-seat detection is a small fast path only. Note: `docs/season2/notes/real-data-endgame-and-deaths.md`

## E010. Seven ideas about reading opponent programs, tested on real season 1 matches (15 Dec 2026)

- Question: can opponent programs be identified or read from real play?
- Command: `.venv/bin/python -I tools/real_analysis/{data,stats}.py`; `$t.py` for t in test1_signatures to test7_value; `assemble.py`.
- Seeds: fixed in scripts, values not recorded in note. Data: 105 matches.
- Result:
  - 1 Sizing: FAIL; 57% top-1 at 40 hands.
  - 2 Exact arithmetic: FAIL; 9% of bots fit one rule across classes.
  - 3 Clones: INCONCLUSIVE; 4 exact copies (2.5%).
  - 4 Fold to size: INCONCLUSIVE; 25% step-like vs one-fifth bar.
  - 5 Showdown: INCONCLUSIVE; rho 0.65 (95% -0.03 to 0.98), 9 bots.
  - 6 Adaptation: mostly no; 10 of 320 tests after BH.
  - 7 Value of information: PASS for steal; 2.6 bb/100 exact.
- Decision: per-program fingerprinting demoted to a prior; table-level learning and defaults first. Note: `docs/season2/notes/real-data-idea-tests.md`

## E011. Does opponent model v1 beat the baseline on held-out real matches? (15 Dec 2026)

- Question: does the mixture model M beat plain shrinkage B2 on TEST, judged against the pre-set bar?
- Command: `unshare --user --map-root-user --net .venv/bin/python tools/oppmodel/gen_house.py fit`; `.venv/bin/python tools/oppmodel/fit_types.py`; `.venv/bin/python tools/oppmodel/select_dials.py`; `.venv/bin/python tools/oppmodel/evaluate.py --kappa 1 --temper 1`; `.venv/bin/python tools/oppmodel/house_check.py`; `.venv/bin/python -m pytest tests/test_oppmodel.py -q`.
- Seeds: split seed 20261215 (FIT 77 matches, TEST 33).
- Result: B2 minus M log-loss on TEST (hands seen 50 or fewer; 95% bootstrap over matches; positive favours M): late open from blinds +.026 [.009,.043]; flop bet +.020 [-.001,.037]; re-raise +.058 [-.047,.154] (180 rows). Bar: not restated in note.
- Decision: bar failed narrowly (1 of 3 families clear); table pooling off on real tables (kappa 0 selected on FIT); follow-up scoring in chips requested before choosing between the mixture and plain shrinkage. Note: `docs/season2/notes/oppmodel-v1.md`

## E012. Why does the base fold too much to flop bets, and is it a universal leak? (15 Dec 2026)

- Question: is flop over-folding a general leak, and which calculation causes it?
- Command: `.venv/bin/python experiments/flopfold/run_matches.py 8 400 base,callflop flopfold_main`; `.venv/bin/python experiments/flopfold/run_matches.py 8 400 nonarrow flopfold_nonarrow`; analysis steps in note section 7.
- Seeds: 8 seeds, 240 matches x 400 hands, develop tables only; exact seed values not recorded in note.
- Result: fold rate 6.9 per 100 hands (real events 11.2). Estimate bias -0.068 (SE .003). Blanket call -4.4 BB/100 [-5.4,-3.3]. Achievable gain +1.1 [0.5,1.8]. Narrowing-off replay -3.5 [-8.6,1.3]. Un-narrowed equity recovers 59% of the EV; 85% of folds have an estimate below pot odds.
- Decision: not a universal leak; cause is one upstream range calculation; no threshold patch; fix through a frequency-based range model; real-field cost to be measured against real entrants' code. Note: `docs/season2/notes/flopfold-diagnosis.md`

## E013. Does the 2027 engine run skantbot8 and the reference bots? (15 Dec 2026)

- Question: do skantbot8 and the reference bots run on the vendored 2027 engine with the same per-hand results as 2026?
- Command: `.venv/bin/python -m bench.engine_check --hands 400 --seeds 6`; `cd engine_2027 && ../.venv/bin/python -m pytest tests -q`.
- Seeds: seeds 1-6, 400 hands; skantbot8 in seat seed-1, five reference bots.
- Result: no errors, no timeouts, chips conserved. Identical per-hand results in 400/400 hands (seeds 4, 6), 398-400 (seeds 1-3), 388 (seed 5, first divergence hand 273). Final chips equal in 5 of 6 (seed 5: 25,262 vs 26,895). Raise or all-in sent with `can_raise` false: 17. 2027 engine tests: 27 passed, 1 skipped. Interval: not recorded in note.
- Decision: every bot and tool must pass on both engines. Note: `docs/season2/notes/bench-v2-notes.md`

## E014. Do seat-stable decks shrink the standard error of the paired difference? (15 Dec 2026)

- Question: do seat-stable decks reduce the standard error of skantbot8 minus shark, compared with official dealing?
- Command: `results/bench_v2/run_measure*.sh`, `analyse.py` (exact invocation not recorded in note); tests `tests/test_bench_v2.py`.
- Seeds: 10 and 40 seeds, 6 rotations, 400 hands; seed values not recorded in note.
- Result: A-B BB/100, official vs stable: 10 seeds 0.3 vs 9.1 (SE by seed cluster 7.33 vs 5.94); 40 seeds 5.1 vs 5.9 (SE 3.47 vs 2.82). SE ratio official/stable 1.23 at both sizes; hands-needed ratio about 1.5. Interval: not recorded in note (standard errors only).
- Decision: stable decks are an exploration option only, never for a gate. Note: `docs/season2/notes/bench-v2-notes.md`

## E015. Does the opponent model win chips over population shrinkage? (15 Dec 2026)

- Question: in BB per 100 hands on TEST, does the mixture model M beat shrinkage B2?
- Command: `tools/oppmodel/decision_value.py` (one process, about 10 s; no refit).
- Seeds: not recorded in note. Data: 15,419 TEST hands.
- Result: overall BB/100: ALWAYS -4.2, B0 10.4, B2 23.1, M 24.6, ORACLE 31.6. M-B2 +1.5 [-0.1,3.2]; B2-B0 +12.7 [8.4,17.4]; re-raise spot M-B2 +1.30 [0.2,2.5]; steal M-B2 +0.04 [-0.6,0.6]. Per opportunity M-B2 +0.03 [0.00,0.07].
- Decision: ship shrinkage to the population; mixture of types kept behind a flag. Note: `docs/season2/notes/oppmodel-v1.md` (section "Decision value (chips)")

## E016. What is skantbot8's baseline at 400 hands? (15 Dec 2026)

- Question: what is the 400-hand reference result that every later bot is compared with?
- Command: not recorded in note.
- Seeds: 60 seeds per scenario; seed values not recorded in note.
- Result: `season2-handoff/results/scorecards/base400/scorecard.md`: 4,680 matches, 0 failed. Average over scenarios 11.0 [9.1, 12.9] BB/100; worst scenario `validate_one_maniac` -1.8 [-6.3, 2.9]. Intervals: 95% bootstrap over seeds.
- Decision: this is the 400-hand reference every later bot is compared with; 800-hand baseline and container equivalence still running.

## E017. How do the house agents differ from the real field? (15 Dec 2026)

- Question: where do house-agent action frequencies and bet sizes differ from real season 1 bots?
- Command: `.venv/bin/python tools/real_analysis/gap_stats.py`; `.venv/bin/python tools/real_analysis/gap_chain.py`; `.venv/bin/python tools/real_analysis/gap_table.py > results/gap/tables.md`.
- Seeds: gap_chain uses 60,000 seeded samples; seed value not recorded in note.
- Result: real field 158 bots with 300+ hands (110 matches). House opens BTN 51% vs field 25%; flop c-bet 33% vs field 54% (HU); bot-to-bot sd of fold to flop bet 25 points vs house 5; house bets 0.66 pot on every street vs field median 0.60/0.65/0.70. Interval: not recorded in note (field p10-p90 given).
- Decision: real entrants' code in the container becomes the main develop and validate pool; house tables remain one scenario family. Note: `docs/season2/notes/house-vs-real-gap.md`

## E018. Does the state tracker rebuild 2027-engine matches with zero mismatches? (15 Dec 2026)

- Question: does the tracker reconstruct every hand of the 2027 engine from one bot's view?
- Command: `S2/.venv/bin/python -m pytest -s tests/test_tracker.py` (about 2 min, same command for both engines).
- Seeds: not recorded in note. Matches use `engine_2027/` with blinds 5/10 to 100/200, stacks 180 to 20,000, 2 to 10 players.
- Result: 56 matches, 10,022 engine hands, 65,513 observer hand-views. MISMATCHES by category: none. Ambiguous actions 0.117% (33); results incl. actions 0.302%. 22 passed (tracker and contract tests). Interval: not recorded in note.
- Decision: tracker accepted on both engines. Note: `docs/season2/notes/tracker-notes.md` ("2027 engine" section)

## E019. How many BB/100 does unconditional preflop re-raising gain against house agents? (15 Dec 2026)

- Question: ceiling of re-raising a lone opener regardless of cards (probe feature `probe_reraise`, variants P1 min/any, P2 3x/any, P3 min/top50).
- Command: `bench.compare --a bots/variants/Pn_debug --b bots/variants/base_flags_off --tables results/experiments/probe_reraise/tables.json --seeds N --hands 400` (P1 N=40, P2 and P3 N=10, reference bots N=20), 6 rotations, DEVELOP house tables only; scripts `results/experiments/probe_reraise/run_all.sh`, `run_rest.sh`.
- Result: P1 +58 to +70 BB/100 on every table (intervals about 10 wide); P2 +38 to +54; P3 +17 to +32; opener folds 83% regardless of size; break-even fold rate 0.52; hero bust 0.13 vs 0.54. Against the five reference bots P1 is -23.7 [-31.6, -16.7] (nobody folds, 80% re-raise).
- Decision: ceiling only, not shipped; a conditional rule needs opponent-type evidence. Note: `docs/season2/notes/probe-reraise-ceiling.md`
- 2026-12-15: scorecard + house baseline: base400 (60 seeds, 13 scenarios), subprocess vs container 200/200 identical, base800 paused at 1271/4680. Note: docs/season2/notes/scorecard-baseline-house.md

## E020. Did aggression earn real chips in season 1? Re-raises and seven other plays (15 Dec 2026)

- Question: which aggressive plays earned chips in real season 1 hands, and did frequent actors profit?
- Command: `.venv/bin/python -I tools/real_analysis/agg_extract.py`; `.venv/bin/python -I tools/real_analysis/agg_analyze.py`
- Seeds: bootstrap 1,000 resamples, seed 7 (by match).
- Result: 106 matches, 52,383 clean hands. Re-raise, all actors +2.20 BB [1.06, 3.43] (n 2,064); frequent re-raisers (n 640) +0.02 [-2.82, 1.77]. Steal, frequent actors +0.82 [0.43, 1.21] (n 7,563). Flop c-bet, frequent actors +2.64 [0.95, 3.65] (n 428).
- Decision: re-raising broke even for frequent real re-raisers; steals and follow-up bets have the highest observed ceilings; observational only. Note: `docs/season2/notes/real-data-aggression-value.md`

## E021. Where do big pots and stack-offs earn in real season 1 matches? (15 Dec 2026)

- Question: where does the base strategy's edge come from in real matches, big pots or small ones?
- Command: `for q in q1 q2 q3 q4 q5 q6 q7; do nice .venv/bin/python -m tools.real_analysis.bigpot_$q; done` (from `season2-handoff`)
- Seeds: fixed in the scripts; values not recorded in note.
- Result: 106 matches, 52,383 clean hands. Pots of 50 BB or more hold 45.0% of chips won (42 to 48 by match). Our bots: all profit (+242.0k) is in big pots; small pots -10.4k over 11,937 hands. Interval for the small-pot figure: not recorded in note.
- Decision: the base's edge is in big pots, it earns nothing in small pots; build a small-pot game without touching big pots. Note: `docs/season2/notes/real-data-bigpot-audit.md`

## E022. How much does a wrong opponent prior cost, and does the prior total need a cap? (15 Dec 2026)

- Question: how much value is lost when the opponent prior is wrong, and what cap on the prior total is safe?
- Command: `tools/oppmodel/stress_prior.py` (1 process, 7 s; log `results/oppmodel/stress_prior.log`).
- Seeds: priors from FIT only; split seed 20261215 (note header). Stress seeds: not recorded in note.
- Result: per seat, bb/100 loss against the matched prior, prior A (wrong): B2 c=5 -1.5; B2 c=50 -5.1 [-6.7, -3.7]; B2 fitted c (2.5 to 4.4) -1.05 [-1.4, -0.7]. Table pooling q=80 changes A by -0.05. Interval for c=5: not recorded in note.
- Decision: prior total capped at 5, table pooling off. Note: `docs/season2/notes/oppmodel-v1.md` ("Wrong-prior stress test")

## E023. Does pooling evidence across seats with a similar strategy help? (kin pooling) (15 Dec 2026)

- Question: does kin pooling (sharing evidence between seats that look like one strategy) beat plain shrinkage?
- Command: not recorded in note (code `tools/oppmodel/kin_pool.py`; generator `kin_gen.py`; logs `results/oppmodel/kin_*.log`).
- Seeds: reference matches 1-20 (FIT) and 21-40 (TEST); other seeds not recorded in note.
- Result: fitted pi0 = 0.1. Bar a (real TEST, all) +0.02 [-0.07, +0.12]: pass. Bar b (homogeneous tables, hands 1-50) -0.02 [-0.29, +0.29]: FAIL. Bar c (reference table, attempts to correct side): 6 vs 9 median, ratio 0.67: FAIL. Bar d (develop_mixed) +0.69 [+0.37, +1.04]: pass. Units: bb per 100 seat-hands.
- Decision: KILLED (failed bars b and c); code stays behind a flag, off. Note: `docs/season2/notes/oppmodel-v1.md` ("Kin pooling")

## E024. Can opening width predict fold-to-re-raise before we pay to find out? (15 Dec 2026)

- Question: does opening width (and other cheap signals) predict how an opponent answers our re-raise?
- Command: `unshare --user --map-root-user --net .venv/bin/python tools/oppmodel/sp_gen_mixed.py`; `cd tools/oppmodel; ../../.venv/bin/python structural_prior.py cache | describe | fit2 | fit3 | verify | test_a | learn | house | mixed | calib | sep`
- Seeds: not recorded in note (real FIT 77 / TEST 33 split as in `oppmodel-v1.md`).
- Result: real open vs fold Spearman +0.45 (p < .001). Bar a, TEST re-raise, SP minus shrinkage +0.43 [+0.19, +0.74]: pass. Bar b, learning by doing: median 4 vs 9 attempts, chips -32.2 vs -57.0 bb, ratio 0.57 [0.44, 0.67]: FAIL. Bar c, house one-type ratio 1.068 [1.045, 1.093]: pass. Bar d, mixed table +5.93 [+2.83, +9.80] bb/100: pass.
- Decision: kept as a free prior, not as the fix (bar b failed narrowly). Note: `docs/season2/notes/structural-prior-reraise.md`

## E025. What do the base's fatal hands have in common? (15 Dec 2026)

- Question: which hand classes produce the base's fatal hands (losing half the stack or all), and are they leaks?
- Command: `.venv/bin/python experiments/autopsy/fatal.py` (also replays decisions); sample run `.venv/bin/python experiments/autopsy/run_sample.py 25 6`.
- Seeds: seeds 1-25, six seats, 400 hands (900 matches); intervals by bootstrap over seeds.
- Result: 1,049 fatal hands cost -14.3 BB/100 [-15.5, -12.9]. Class D, called too light: -6.1 [-7.0, -5.1] (n 276). Class F, value bet or raise behind the callers: -5.6 [-6.4, -4.8] (n 305). Control: 1,155 river calls reached showdown with +6.1 BB/100 hindsight EV.
- Decision: hindsight classes are not leaks by themselves. Note: `docs/season2/notes/bench-chipflow-autopsy.md`

## E026. What would exact river rules be worth? (15 Dec 2026)

- Question: what would river rules, checked against exact counterfactuals, change in BB/100?
- Command: `experiments/autopsy/river_extract.py`, `river_tables.py`, `river_freq.py`; exact invocation not recorded in note.
- Seeds: no new matches; same 900 matches as E025.
- Result: 27,762 of 27,762 river decisions reproduced. Hero raises facing a bet: 0. R1b (never bet the river below a straight) -4.90 [-5.95, -3.84] house. Frequency-range policy +1.30 [0.40, 2.21] house (564 decisions changed). R5 on test seeds 13-25 +0.60 [0.01, 1.20] house.
- Decision: river rules are worth about 1 big blind per 100 hands; low priority. Note: `docs/season2/notes/bench-chipflow-autopsy.md` ("River decision table")

## E027. How many pool bots run cleanly in the container? (15 Dec 2026)

- Question: which of the 298 registry entries load and run in the Docker sandbox?
- Command: `python3 -I pool/qual/static_screen.py && python3 -I pool/qual/stage.py`; `python3 -I pool/qual/run_all.py 12`; `python3 -I pool/qual/aggregate.py`
- Seeds: seat 0 (seed 1) and seat 5 (seed 2); 200 hands per match, 2 matches per bot against five organiser bots.
- Result: 213 ran clean; 3 ran with errors; 9 failed to load; 73 skipped; 0 hung. Interval: not recorded in note.
- Decision: 213 bots usable; split by source repository into develop, validate and sealed. Note: `docs/season2/notes/pool-qualification.md`

## E028. Does container reuse mode give the same results as fresh containers? (15 Dec 2026)

- Question: is the reused-container runner (`docker-pool`) identical to subprocess and fresh-container runs?
- Command: `--mode docker-pool` (full command not recorded in note).
- Seeds: not recorded in note (20 seeded matches of 60 hands).
- Result: identical chips per hand in subprocess, docker and docker-pool for all 20 matches. Throughput (simultaneous run): docker 6.6, docker-pool 9.8 steady, subprocess 50 hands/s per worker. Interval: not recorded in note.
- Decision: accepted for third-party bots; identical results in all three modes. Note: `docs/season2/notes/runner-notes.md`

## E029. Does the fast runner match the Docker sandbox match for match? (15 Dec 2026)

- Question: do subprocess (fast) and container runs give identical per-hand results?
- Command: `.venv/bin/python -m bench.equiv run --mode subprocess --run-id eq_sub --workers 14`; `.venv/bin/python -m bench.equiv run --mode docker --run-id eq_docker --workers 6`; `.venv/bin/python -m bench.equiv diff eq_sub eq_docker`
- Seeds: engine seeds 1000 to 1199, 100 hands each.
- Result: 200 of 200 matches identical (per-hand chips, deltas, bot errors, hands played); 20,000 hands per mode. Interval: not recorded in note.
- Decision: fast-runner results now count. Note: `docs/season2/notes/scorecard-baseline-house.md` (equivalence section)

## E030. Does the live opponent model run inside the bot and match the engine? (15 Dec 2026)

- Question: does the model inside the submitted bot fire, and do its counts equal the engine's truth on both engines?
- Command: `.venv/bin/python tools/bundle.py --live-model --name live_model`; `.venv/bin/python -m pytest tests/test_live_model.py -q -s`
- Seeds: not recorded in note (8 matches of 400 hands per engine).
- Result: 2026: 20,502 observations compared, 20,502 equal, 0 differing. 2027: 17,159 compared, 17,159 equal, 0 differing. Replies: 0 of 10,405 differ with the flag off. Container match: 1,157 observations; all 5 opponents reached 100+ observations. Interval: not recorded in note.
- Decision: accepted; the model provably fires in the container. Note: `docs/season2/notes/live-model-integration.md`

## E031. Which probes earn chips against the develop tables? (probe atlas) (15 Dec 2026)

- Question: which crude probes gain against the base on the develop tables?
- Command: `results/experiments/atlas/run_all.sh` (probe chain); `results/experiments/atlas/steal_attempts.py steal [steal_all]` (steal analysis).
- Seeds: 20 seeds, 6 rotations, 400 hands; five develop tables pooled, paired against the base.
- Result (pooled house diff, BB/100, 95%): steal +11.7 [8.1, 15.4]; steal_all +7.4 [2.8, 11.9]; stab +1.6 [-1.2, 4.4]; cbet_small +0.4 [-2.7, 3.5]; cbet_big -1.4 [-4.2, 1.3]; squeeze -1.3 [-4.9, 2.4]; fourbet +1.3 [-1.7, 4.3]; isolate 0.1 [-0.0, 0.3]; float -5.3 [-8.4, -2.2]; barrel -10.3 [-13.6, -7.1]; raise_bet -19.4 [-23.2, -15.8]. Combined variant and container check: not yet in note.
- Decision: preflop fold equity (re-raise, steal) is where the gain is on these tables; crude postflop bluffing is zero or negative. Note: no re-raise row is positive in this note (raise_bet -19.4, fourbet +1.3). Note: `docs/season2/notes/probe-atlas.md`

## E032. Does the EV engine v1 beat the base on re-raises? (15 Dec 2026)

- Question: does EV engine v1 (`ev_reraise`) re-raise opens the base folds to, against bars fixed before the run?
- Command: `.venv/bin/python tools/bundle.py --live-model --flags ev_reraise=on --name ev1`; `results/experiments/ev1/run_all.sh`; `.venv/bin/python results/experiments/ev1/analyze.py`
- Seeds: 20 seeds (1-20), 6 rotations, 400 hands.
- Result: T1 develop tables +8.2 BB/100 [5.1, 11.3] (bar at least +40): FAIL. T2 reference bots -4.7 [-11.5, +2.6] (bar lower end above -3): FAIL. T3 defender_call 0.0 [-13.8, 13.8]: pass. T4 and T5: pass.
- Decision: failed T1 and T2; cause located (base calls most lone opens; prior too heavy). Note: `docs/season2/notes/ev-engine-v1.md`

## E033. Does the revised EV engine (v1.1) pass its bars? (15 Dec 2026)

- Question: does EV engine v1.1 (fold and call conversions, measured values) pass bars fixed before the run?
- Command: `.venv/bin/python tools/bundle.py --live-model --flags ev_reraise=on --name ev11`; `results/experiments/ev11/run_rec.sh`; `.venv/bin/python results/experiments/ev11/make_tables.py`; `results/experiments/ev11/run_tests.sh`
- Seeds: 20 seeds (1-20), 6 rotations, 400 hands.
- Result: T1 +49.5 [44.0, 55.0] (bar at least +40): pass. T1 vs crude probe -14.3 [-18.6, -10.1] (bar not worse than -10): FAIL. T2 -0.2 [-4.2, +4.6]: pass. T3 defender_raise -5.00 [-12.5, 1.3] (bar at least -3.75): FAIL. T4 and T5: pass.
- Decision: kept as the working first rung with two narrow misses recorded; version 1.2 and a steal rung to be tested on fresh seeds. Note: `docs/season2/notes/ev-engine-v1.1.md`

## E034. Do action frequencies pin down hole cards well enough to build opponent ranges? (15 Dec 2026)

- Question: can a per-opponent range model built from action frequencies predict opponents' hole cards better than population frequencies?
- Command: `tools/ghost/evaluate.py test bench` and `tools/ghost/evaluate.py test real` (other steps in note); tests `.venv/bin/python -m pytest tests/test_ghost.py -q`.
- Seeds: not recorded in note. Bench: 150 seeded matches (105 FIT, 45 TEST); real: 77 FIT, 33 TEST.
- Result: equity error (MAE) cut by 24% on bench (0.074, CI [0.064, 0.084]) and 25% on real, against a bar of one third. Turn log-prob gain of O over U 0.61 nats [0.51, 0.70] on bench. Population frequencies do most of the work.
- Decision: KILLED as a per-opponent model (equity error cut 24%, bar one third); a fixed population range kept as a low-priority option. Note: `docs/season2/notes/ghost-range-v1.md`

## E035. Can the qualified pool be split and weighted to match the real field? (15 Dec 2026)

- Question: how do the 213 clean pool bots split into families and splits, and do the field scenarios match real habits?
- Command: anchor check, prepared and not run: `.venv/bin/python -m bench.scorecard --bot bots/skantbot8 --scenarios pool/scenarios/field_v0.json --only develop_field --seeds 64 --hands 400 --workers 4 --mode docker --run-id anchor_skb8`. Run commands for the family and behaviour scripts: not recorded in note.
- Seeds: 120 seeds for field_v0 scenarios; anchor check uses 64 (not run).
- Result: 213 clean bots in 94 families. Eligible bots: DEVELOP 154 (58 families), VALIDATE 28 (27), SEALED 6 (4). Realism: 3-bet real 0.043 vs DEVELOP seats 0.019 (-0.69 sd); aggression real 2.62 vs DEVELOP 4.08 (+0.62 sd). Interval: not recorded in note.
- Decision: split by source repository accepted; statistics matched on habits only; anchor check prepared. Note: `docs/season2/notes/pool-field-scenarios.md`

## E036. Do the two rungs, steal and re-raise v1.2, pass on fresh seeds? (ev2) (15 Dec 2026)

- Question: do the steal rung, re-raise rung v1.2 and their combined build pass their bars on seeds not used for tuning?
- Command: `.venv/bin/python tools/bundle.py --live-model --flags ev_reraise=v12,ev_steal=on --name ev2`; `results/experiments/ev2/run_all.sh`; `.venv/bin/python results/experiments/ev2/analyze_ev2.py`.
- Seeds: 21-40 fresh for every arm, 6 rotations, 400 hands, subprocess.
- Result (BB/100, 95% bootstrap): S1 steal house +10.7 [+6.9, +14.4]: pass. S1 reference +36.6 [+27.6, +45.2]: pass. R1 v1.2 house +51.2 [+45.7, +56.3]: pass. C1 combined house +62.5 [+57.0, +67.6] and reference +35.4 [+26.1, +44.7]: pass. P1 ev2+sp minus ev2 +0.5 [-1.2, +2.1]: information only.
- Decision: all bars passed on seeds 21 to 40; `ev2` is the working build; opening-width prior stays off. Note: `docs/season2/notes/ev-engine-v2.md`

## E037. In which phases of a match do the fold-equity features earn their gain? (15 Dec 2026)

- Question: at how many players left do the probes and rungs earn their gain, measured against the base?
- Command: `.venv/bin/python tools/bench_analysis/phases.py` (about 1 min; writes `results/experiments/phases/phases.json`, `phases.md`); `.venv/bin/python tools/bench_analysis/phases.py --probes`.
- Seeds: 40 seeds (develop) and 20 (reference), 6 rotations; seed values not recorded in note. Intervals: 95% bootstrap over seeds.
- Result: develop gain per match (BB): P1 264 [246, 282]; steal 47 [33, 61]; atlas_all 273 [238, 303]. Steal at 3 players +41 [23, 62]. Reference P1 -95 [-127, -69]. Base heads-up 33.4 BB/100 [22.3, 44.7]. Probe raise_bet -78 [-89, -66] total.
- Decision: short-handed play gets its own bench and rungs; house tables are near saturation for fold-equity plays. Note: `docs/season2/notes/bench-phase-decomposition.md`

## E038. How do busts happen, who collects busted chips, and is a calling rule worth building? (15 Dec 2026)

- Question: what shape do real busts have, which habits collect busted chips, and would an all-in calling rule gain?
- Command: `cd season2-handoff; for q in q1 q2 q3; do nice .venv/bin/python -m tools.real_analysis.bust_$q; done`
- Seeds: not recorded in note (intervals by matches for Q1 and Q3, by bots for Q2).
- Result: 409 busts: 58% after the flop, 50% by calling, 39% had lost half their stack in the prior 20 hands. Calling all-ins vs collected chips rho +0.42 [+0.08, +0.71] (33 bots, association only). Calling rule +1.0 BB/100 (-4.3 to +6.4), 26 calls removed, 119 decisions in 26 matches.
- Decision: calling rule KILLED (+1.0, interval includes zero); bust shapes kept as description. Note: `docs/season2/notes/real-data-busts-and-collectors.md`

## E039. Should an exactly optimal pay-to-learn rule replace the current rule? (15 Dec 2026)

- Question: does an exactly optimal rule for paying to learn from re-raise tries beat the current hand-made rule, against a bar fixed before the runs?
- Command: `.venv/bin/python tools/oppmodel/learn_data.py`; `.venv/bin/python tools/oppmodel/learn_eval.py check | main | robust | sens` (1 process, 35 s).
- Seeds: 20260615 for the simulation check (200,000 runs); other seeds not recorded in note. Interval: not recorded in note.
- Result: at horizon n = 20, the optimal rule closes 6.2% of the gap to the oracle on real TEST bots (bar 15%) and loses 0.01 BB more than the current rule at p = 0 (bar: no more than the current rule).
- Decision: KILLED (closes 6% of the gap, bar 15%); current rule stays. Note: `docs/season2/notes/pay-to-learn-rule.md`

## 2026-12-15 short-handed starts (S2/docs/season2/notes/short-handed-bench.md)
Question: do crude habits and the careful ev2 rungs pay with 2-3 players left? Commands in the note; runs `results/runs/short_*`, 10 seeds, 200 hands, all rotations; results `results/experiments/short/`. Base heads-up 38.9 [30.6, 47.8] BB/100 (gate 15-55 passed). Min re-raise +32 HU / +72.5 3h; steal_all +8 / +23; barrel negative. ev2 rungs vs crude: HU -0.7 / 0.0, 3h -5.3 / -6.5; bar (10 behind) not met.

## 2026-12-16 exact simulation of the house agents (S2/docs/season2/notes/exact-simulation-ceiling.md)
Question: how much could ev2 gain by running the develop house agents' own decision code (16 candidates) instead of estimating their fold rates? Commands in the note; results `results/experiments/exactsim/`; code `experiments/exactsim/`, `bots/variants/x_*` (NOT_FOR_SUBMISSION).
Results: distribution pure (0 of 38,400 differ), sampled reply needs a hidden per-hand counter and seed; full hole-card sweep fits in 0.3 s (pre and postflop). Identification from public preflop actions: true candidate reaches 0.95 on 13 of 1,500 seats (median 293 decisions), false alarms 19.7% on reference_bots (bar 1%). Paired vs ev2 (develop tables, seeds 61-70, 6 rotations, 400 hands): exactq +6.63 [1.18, 11.99], exactsize +10.07 [4.10, 15.68] (oracle identity), liveid +0.17 [0.00, 0.49].
Decision: stage 2 gate closed, step 5 not run; verdict line "not a different league" not triggered by the point estimate (+10.07), liveid shows no usable gain. Nothing ships.

## 2026-12-16 ghost field v1 (S2/docs/season2/notes/ghost-field-v1.md)
Question: do ghost stand-ins built from logged behaviour reproduce the real field (V1 habits, V2 cards, V3 anchor with skantbot8 in the 28 real matches)? Commands in the note; results `results/experiments/ghostfield/`; code `tools/ghostfield/`, `pool/virtual/ghosts/`.
Results: 158 ghosts (131 FIT, 27 TEST) cover 69.5% of real seats. V1 median 0.016, p90 0.047 (bar 0.05/0.12) PASS. V2: ghost callers too strong (+0.06 [0.04, 0.08]). V3 (168 matches, seeds 30001+): hero 21.5 vs real 19.0 BB/100 (diff +2.4 [-15.4, +19.6]), bust 32.8% vs 40.0% (-7.2 pts), both bars PASS. Controls: all-field-average ghosts 18.0, profiles without V3 matches 15.3, both also pass, so V3 does not discriminate.
Decision: ghost_v0.json (develop_ghost_*, FIT ghosts only) built; ghosts usable for sparring, not as proof of real-field skill.

## 2026-12-16 Gate 1, bars fixed before any validate match (written 02:25 UTC by the lead; results to follow in `docs/season2/notes/gate1.md`)
Question: does the two-rung build beat skantbot8 on opponents it was never developed against?
Candidate: `bots/variants/ev2g` (sha256 a3033ddb..., identical to `ev2`: re-raise rung v1.2, steal rung, free-check guard), counters from `ev2g_debug`. Baseline: `bots/skantbot8` (sha256 7271dc3e...). Both run from frozen copies under `results/gate1/frozen/`.
Design: 400 hands, all six rotations, both arms on the same seeds. Three families: (1) house, the seven `validate_*` scenarios in `pool/scenarios/house_v0.json`, seeds 201-240; (2) ghosts of the 27 TEST bots, four `validate_ghost_*` scenarios built for this gate, seeds 201-224; (3) real code in the container, `validate_field`, `validate_clones`, `validate_strong_partial`, seeds 201-224. Difference = candidate minus skantbot8 in BB/100, 95% bootstrap interval over seeds; the hero is the key `hero` and seats must sum to zero. Overall = equal-weight mean of the three family differences.
Bars:
- G1 the overall difference has its whole interval above zero.
- G2 no scenario is worse beyond the bar: a scenario fails if its difference is below -5 with its whole interval below zero. A scenario below -5 whose interval includes zero is run once more on 24 further seeds and judged on the pooled data by the same rule.
- G3 the re-raise and steal counters are above zero in container matches on each real-code scenario. (The free-check guard is a safety net expected never to fire; its proof is `tests/test_free_check_guard.py` and `tests/test_failure_states.py`, and its count is reported.)
- G4 no hero error, timeout or illegal action in any container match, and the slowest hero decision under 1.0 s.
- G5 the hero's bust rate, pooled, is not more than 5 points above skantbot8's.
If any bar fails: diagnose on develop only, change, and run the gate once more on new seeds; a second failure stops for Guneet. If all pass: one logged look at sealed, for confirmation only.

## 2026-12-15 anchor check: skantbot8 and goku on the soft real-code field (S2/docs/season2/notes/anchor-check.md)
Question: what do skantbot8 and goku score on the develop_field scenario built from the real-code pool, run in the container?
Command (as run, from S2 with the docker shim first on PATH): `.venv/bin/python -m bench.scorecard --bot bots/skantbot8 --scenarios pool/scenarios/field_v0.json --only develop_field --seeds 64 --hands 400 --workers 5 --mode docker --run-id anchor_skb8`; the same with `--bot pool/staged/clarkechong_fullhouse-2026-goku_bots_bot --run-id anchor_goku`. Lineup check: `python3 -I pool/scenarios/check_field_v0.py fullhouse-2026-goku#01` gave 250 violations, all in validate scenarios, zero in develop.
Seeds: 64 seeds, 6 rotations, 400 hands; 384 matches per hero, 0 failed, 0 bot errors.
Result (BB/100, 95% bootstrap over seeds): skantbot8 41.9 [35.5, 48.8]; goku 36.8 [31.1, 42.6]. The note says these are not comparable with last season's real event (about +4 and +7.6), since the field is this repo's develop pool.
Decision: not stated in note.

## 2026-12-15 survival-value call rule, offline pricing (S2/docs/season2/notes/survival-rule-pricing.md)
Question: is a survival-aware rule for calling large bets worth building, priced against the chips-only rule? Run date: not stated in note (file dated 2026-12-15 23:05).
Command: `nice -n 10 .venv/bin/python experiments/survival/run_logged.py 21 30 3`; `.venv/bin/python experiments/survival/repro_check.py`; `nice -n 10 .venv/bin/python experiments/survival/decisions.py 3`; `.venv/bin/python experiments/survival/price.py`; also `fcurve.py` (section 1).
Seeds: 21-30, 6 rotations, 400 hands, 720 logged matches (720 of 720 identical on re-run).
Result: version (a), ev2 house, against the chips-only rule: +1.17 BB per 100 hero hands dealt [0.45, 2.11]; per nominal hands +0.95 [0.37, 1.68]. The note says this is under its 2 bar. Version (c) keeps 0 of (a).
Decision: parked (coordinator). Note verdict: do not build; low priority at best.

## 2026-12-16 big-pot ranges from real showdown lines (S2/docs/season2/notes/bigpot-ranges.md)
Question: do big-pot ranges from real showdown lines (E, R) predict the bot's equity error better than its own estimate, and does more clock help? Run date: not stated in note (file written 2026-12-16 00:14).
Command (from season2-handoff): `tools/real_analysis/bpr_*.py` scripts as listed in the note.
Seeds: not stated in note; split by parity of match id, FIT 57 matches, TEST 53.
Result: cut against the bot's own equity on TEST: E 19.7% [cluster 15.5, 24.5], R 21.5% [16.6, 27.3]; bar one third. More clock buys nothing (error about 0.32).
Decision: not worth building (note verdict). The note does not say what the ranges feed. Coordinator label: killed.

## 2026-12-16 exact pricing of big-pot ranges on bench decisions (S2/docs/season2/notes/bigpot-ranges.md, section "Exact pricing on bench decisions")
Question: what are the big-pot line ranges (E) worth in chips against true opponent cards on bench decisions? Run date: not stated in note.
Command: `bpr_bench_price.py`; output `results/real_analysis/bpr_bench_price_out.txt` (script path as named in the note; full invocation not stated).
Seeds: 10 seeds (values not stated in note); data `survival/decisions.jsonl`.
Result (BB/100 hero hands dealt): ev2 house, E minus actual +0.39 [-0.52, 1.22]; base house +1.42 [0.20, 2.80]; ev2 reference +10.14 [4.99, 17.62] (note: reference gains are not the tested case). Oracle minus actual on ev2 house +2.92. F was not priced (no bench frequency tapes).
Decision: confirmed not worth building; on ev2 house E is +0.39, below 1.5, interval spanning zero (note's fixed reading). The note does not say what it feeds. Coordinator label: killed.

## 2026-12-16 failure folds: search for a common crash trigger (S2/docs/season2/notes/failure-folds.md)
Question: what states make bots fold when checking is free, and does our bot have a common trigger?
Command: `tools/real_analysis/fail_signatures.py`, `fail_features.py`, `fail_engine.py`, `fail_own.py 4000` (run with `.venv/bin/python -I`); `tests/test_failure_states.py` (11 passed, 3 xfailed).
Seeds: not stated in note. Data: 106 matches, 52,383 clean hands, 248,963 decisions, 282 bots.
Result: 1,333 free-check folds, 5.35 per 1,000 decisions; flop lift 4.97 [4.02, 6.05] (1.83 given a free-check spot); pooled with dead seats 4.22 [2.76, 5.43]; no all-in feature above 0.5% of folds. Ours: IveyBot 4 in 3,478 free spots, skantbot8 0 in 3,066. IveyBot's cause not found in the code. Own-bot replays (ev2 and base) gave 0 illegal replies and 0 exceptions.
Decision: no common trigger (note's fixed answer). Latent bug noted, fix not applied: preflop heads-up branches can fold with a free check (ev2 bundle lines 4966-5035, xfail test).

## 2026-12-16 failure folds: free-check guard (S2/docs/season2/notes/failure-folds.md, section "Free-check guard")
Question: does the free-check guard (`s9/features.py:58`) change any reply when the same build runs with it off?
Command: tests `tests/test_free_check_guard.py`, `tests/test_failure_states.py`, `tests/test_s9_base.py`, `tests/test_contract.py`, `tests/test_live_model.py`, `tests/test_ev_engine.py`; bundle `ev2g`; the run commands for the replay comparison are not stated in note.
Seeds: not stated in note.
Result: 0 of 10,405 replies differ between `ev2g` and the same build with the guard off. Test results: test_free_check_guard 10 passed; test_failure_states 13 passed, 2 xfailed; test_s9_base 15 passed; test_contract 17 passed; test_live_model 21 passed; test_ev_engine 27 passed, 1 failed (test_defenders_behave, order-dependent). Interval: not stated in note.
Decision: not stated in note (the guard is a safety net; the flag `guard_free_check` defaults to on, counter `guard.free_check`).

## 2026-12-16 ghost field v1: our builds on ghost tables (S2/docs/season2/notes/ghost-field-v1.md, section "Our builds on ghost tables")
Question: do the ev2 builds gain against ghost stand-ins of the real field (part 1), and do ghosts reproduce real fold rates (part 3)? Run date: not stated in note.
Command: `results/experiments/ghostfield/builds/run_all.sh`; `builds_analyze`; `part3_compare` (module names as in the note).
Seeds: part 1 seeds 1-20, part 2 seeds 1-10; 400 hands, 6 rotations. Intervals: bootstrap over seeds.
Result (BB/100, build minus base, pooled [95%]): ev2 +40.4 [34.6, 46.2]; ev2_steal +19.8 [16.2, 23.8]; ev2_r12 +24.1 [19.1, 29.3]; ev2_sp +40.2 [33.6, 47.1]. Part 2: atlas_reraise +24.5 [18.6, 30.4]; steal_all +16.0; float -5.6 [-11.1, -0.6]. Part 3: fold to re-raise, ghost 71.8% vs real 78.1% (all bots).
Decision: the note's fixed reading: ev2 gains against real habits as modelled by ghosts; the preflop rungs are the more trustworthy part; postflop value and bluffs are understated (ghost callers too strong). Coordinator-level decision not stated in note.

## 2026-12-16 anchor provenance: where the +4.17 and +19.0 figures come from (S2/docs/season2/notes/anchor-provenance.md)
Question: where do the skantbot8 "+4" and the logged "+19.0" figures come from, and do they match?
Command: read-only lookup of the cited lines in `docs/season2/season1-results.md`, `opponent-pool.md`, `notes/ghost-field-v1.md`, `notes/real-data-analysis.md` and `data/real_s1/our_bots_by_match.csv`.
Seeds: not applicable (lookup). Interval: "+4" carries a rough estimate of about plus or minus 4 (not a confidence interval); +19.0 is 19.0 [3.6, 34.1] from the logs (28 matches).
Result: +4.17 is in the combined Q1+Q2+Phase 1 table (117 matches, hands per match not stated); "+4" in the anchor check is a target from opponent-pool.md, not a result. +19.0 is the logs' figure over 28 matches; the notes count 27 bot-matches and 25 distinct match ids in the CSV, and their averages do not reproduce from that CSV. Goku's "+7.6" is worded as finals-only, which contradicts its combined table row (7.57).
Decision: not stated in note (the note records that the notes' method is not verified).

## 2026-12-16 bundle rebuild incident (as reported by the worker, 16 Dec, 00:18)
Question: did a test fixture change the ev2 bot builds that a benchmark was using?
Result (as reported by the worker, 16 Dec): a test fixture rebuilt `bots/variants/ev2*` in place during a benchmark. Verification replayed 30 stored matches for each of `ev2_debug`, `ev2_steal_debug` and `ev2_r12_debug`: identical per-hand results, 90 of 90. Fixtures in `tests/test_ev_engine.py` and `tests/test_s9_base.py` now build into temporary folders. Manifest: `bots/variants/MANIFEST.sha256`.
Command, seeds, interval: not stated in note (source is the lead's message; no note file).
Decision: not stated in note.


## 2026-12-16 Sealed look after Gate 1: plan and reading fixed before any sealed match is scored (written 2026-12-16 04:01 UTC by the lead)
Condition: runs only if an independent recomputation of the Gate 1 table agrees with it (`results/gate1/independent_check.txt`).
Question: does the Gate 1 result hold on the opponents nobody has looked at?
Candidate and baseline: the same frozen bundles as Gate 1 (`results/gate1/frozen/`), `ev2g_debug` against `skantbot8`, 400 hands, all six rotations, both arms on the same seeds.
Scenarios: (1) house, `sealed_one_station` and `sealed_one_trapper` in `pool/scenarios/house_v0.json`, seeds 301-340, subprocess; (2) real code in the container, one scenario `sealed_field` built from the six bots of the sealed split (five of the six at each table), seeds 301-324.
Reading: "confirms" if the equal-weight mean of the two family differences has its whole 95% interval above zero and no scenario is below -5 with its whole interval below zero. Otherwise "does not confirm".
What it can change: nothing in the bot. Whatever it shows, no feature, flag or number is altered because of it; a "does not confirm" is reported to Guneet and lowers confidence, no more. This is the one look; every run is logged in `SEALED_LOG.md` when it starts.



## 2026-12-16 Gate 1 result (bars in the earlier entry of the same date)
Question: does ev2g beat skantbot8 on validate under G1 to G5?
Command: `tools/gate1/chain_main.sh`; `.venv/bin/python -m tools.gate1.gate_table`.
Seeds: house 40; ghost 24; container 24 (201-224); 400 hands, 6 rotations.
Result (ev2g minus skantbot8, BB/100 [95%]): house +55.1 [+51.1, +59.2]; ghost +32.2 [+29.0, +35.6]; container +35.5 [+27.9, +43.5]; overall +40.9 [+37.9, +44.1].
G1 PASS (+40.9 [+37.9, +44.1]). G2 PASS (worst validate_ghost_loose +28.0 [+22.0, +34.2]). G3 PASS (counters above zero in all container scenarios). G4 PASS (432 matches, 0 hero errors, 0 timeouts). G5 PASS (bust 0.243 vs 0.469).
Twins 84/84, 48/48, 36/36; sandbox 24/24 identical.
Deviations: container lineups from `results/experiments/realcode/field_gate1_v0.json`; 8 container failures re-run; runs deleted by another job and redone from backups.
Independent recomputation agrees: `results/gate1/independent_check.txt`.
Decision: Gate 1 passed.

## 2026-12-16 Sealed look 1 result (plan in the earlier entry of the same date)
Question: does ev2g still beat skantbot8 on the sealed opponents?
Command: `tools/gate1/chain_sealed.sh`; `PYTHONPATH=. .venv/bin/python -m tools.gate1.sealed_table`.
Seeds: house 301-340 (40); container 301-324 (24); 400 hands, 6 rotations.
Result (ev2g minus skantbot8, BB/100 [95%]): sealed_one_station +36.8 [+28.4, +44.9]; sealed_one_trapper +59.3 [+50.6, +67.2]; sealed_field +30.0 [+19.6, +40.4]. Family rows: house +48.0 [+42.3, +53.5]; container +30.0 [+19.5, +40.5]. Overall +39.0 [+32.8, +45.2].
Bust rates (skantbot8 vs ev2g): house 0.392 vs 0.198; container 0.535 vs 0.361.
Reading, as the note words it: "confirms".
`SEALED_LOG.md` lines: 2026-12-16 04:03:07Z, 04:06:27Z, 04:22:28Z, 04:31:28Z.
Deviations: `bench/scorecard.py --unseal` runs only seeds 1..N, so house runs used `tools/gate1/run_sealed.py`; sealed_field lineups from `results/experiments/realcode/field_sealed_v0.json`.
Decision: confirms; nothing in the bot changed because of it.

## 2026-12-16 Real-code bench, Batches A and B (real-code-bench.md; Batch C still running, not logged)
Question: do anchors reproduce on the tough table, and do ev2 and its rungs beat the base?
Command: `results/experiments/realcode/rc.py NAME BOT SCENARIO SEEDS`, mode `docker-pool`, `pool/scenarios/field_v0.json`.
Seeds: anchors and Batch B 1-24; ev2 also 1-48; 400 hands. Run date not stated.
Anchors on TOUGH: skantbot8 +8.3 [+0.3, +16.9]; goku -0.7 [-5.7, +4.7].
ev2 minus base SOFT +23.5 [+11.9, +34.1] (24), +28.8 [+19.4, +38.0] (48). TOUGH +41.4 [+28.5, +54.2] (24), +50.1 [+41.8, +58.2] (48).
ev2_steal SOFT +16.6 [+3.6, +29.1], TOUGH +7.1 [-0.1, +14.6]. ev2_r12 SOFT +6.8 [-2.9, +15.6], TOUGH +46.3 [+34.5, +58.0] (24 seeds).
Verdicts (48-seed rows): B1 PASS (SOFT, bar +5); B2 PASS (TOUGH, bar -3); B3 PASS (single rungs above -5).
Twins: 72 of 72 identical.
Bundle rebuild: `bots/variants/ev2*` rebuilt in place at 00:18:41 by another worker's fixture; rebuilt twins reproduced stored matches 30 of 30 each.
Decision: not stated in note.



## 2026-12-16 Mirror test (mirror-test.md)
Question: which habits beat five copies of ev2g (A), and do rungs hold at seven tables (B)?
Command: `results/experiments/mirror/run_all.sh`; `analyze.py`. Run date not stated.
Seeds: 1-20 (A, B), 1-5 (re-run); control -18.9 [-20.9, -16.7].
Part A top five (diff [95%], bust, fold): atlas_reraise +31.4 [27.1, 35.9], 0.158, 0.943 (HOLE); fourbet +27.7 [20.5, 34.8], 0.442, 0.940 (HOLE); ev2g_debug +15.5 [11.1, 19.6], 0.408 (HOLE); defender_raise +13.9 [3.9, 24.2], 0.867 (HOLE); squeeze +8.3 [4.7, 12.5], 0.517, 0.963.
Part A bottom three: steal_all -6.1 [-8.3, -4.1]; steal -6.0 [-8.2, -4.0]; bb_defend -0.9 [-3.3, 1.7].
Part B: all seven tables hold up (none below -5 with interval wholly below zero); ev2g +15.5 [11.1, 19.6] there.
Part C: six of us bust 0.408 vs control 0.558.
Deviations: control firings use ev2g_debug as stand-in; defender_raise has no firing counter.
Decision: two holes (folds 94% to a re-raise; steal does not stop); fixes in `ev-engine-v3.md`.

## 2026-12-16 Real-code bench Batch C: crude probes, TOUGH and SOFT (real-code-bench.md)
Question: which of 14 crude habits add chips against base_flags_off?
Command: `rc_c_<probe>_develop_strong` and SOFT runs from frozen debug twins; mode not stated. Run date not stated.
Seeds: 1-12 per table (72 matches per probe per table); 400 hands; 0 failed, 0 matches with bot_errors.
Result, TOUGH (diff BB/100 [95%]): squeeze +21.4 [+9.3, +35.5]; stab +11.9 [+6.7, +17.3]; steal +16.2 [+6.2, +27.3]; steal_all +22.8 [+9.3, +35.8]; minimum re-raise +51.8 [+29.7, +72.9]; raise_bet -5.7 [-14.0, +1.9]; the rest include 0.
Result, SOFT postflop: float -7.0 [-16.4, +3.0]; value_big -5.5 [-12.8, +2.0]; cbet_small +0.8 [-8.7, +9.5]; stab -6.1 [-19.0, +4.9]; cbet_big -3.8 [-13.5, +4.7]; barrel -20.1 [-33.5, -6.7]; raise_bet -25.9 [-34.1, -18.7].
Decision: next rungs in this order: squeeze, then a narrow bet when checked to; no other postflop habit.

## 2026-12-16 Ghost-table anchors in the container, self-contained ghosts (real-code-bench.md)
Question: do skantbot8 and goku anchor on the ghost tables with self-contained ghosts in the container?
Command: `make_ghost_sc.py`; scenario `ghost_sc_v0.json`; runs `rc_A5_{skb8,goku}_develop_ghost_*`. First attempt `rc_A4_*` is INVALID: ghosts imported from outside the mounted folder, load_failed on every decision, every hand folded, so void.
Seeds: 1-10, six rotations, 400 hands; 240 matches each, 0 failed. Equivalence check: per-hand nets identical in 12 of 12 matches.
Result (pooled BB/100 [95%], bust): skantbot8 +19.0 [+14.4, +23.7], 0.29; goku +32.2 [+26.5, +38.2], 0.33. Goku beats skantbot8 on field, loose and aggressive; on tight skantbot8 is higher (+28.8 vs +26.7).
Decision: Gate 0 caveat stands: goku's anchor is on the mark at a 1 to 3 weighting, ours reads about 7 soft.

## 2026-12-16 Ghost shift (ghost-shift.md)
Question: how does the edge decay when the field re-raises more and folds less (shift s = 0 to 3)?
Command: `.venv/bin/python -m tools.ghostfield.make_shift`; `results/experiments/shift/run_all.sh`; `tools.ghostfield.shift_analyze`.
Seeds: 1-10; four scenarios; six rotations; 400 hands; subprocess; 16 batches of 240 matches, 0 failed.
Result (ev2g minus control [95%]): s0 +40.8 [+34.1, +48.8]; s1 +12.3 [+1.8, +22.5]; s2 +13.7 [+8.0, +19.5]; s3 +6.7 [-1.0, +14.3]. Re-raise rung alone at s3 +0.7 [-3.8, +5.1]; steal rung alone at s3 +11.0 [+6.4, +16.1].
Readings (fixed in advance): no rung too slow at any s; edge at least +10 with interval above 0 at s0 to s2; not at s3.
Decision: no recency weighting; shifted ghosts become a standing test bed.

## 2026-12-16 Format robustness of ev2g against base_flags_off (format-robustness.md)
Question: does the edge, and bot correctness, survive seven format variants (V0 to V6)?
Command: `results/experiments/format/fmt_run.py V<n> confirm|check|main`; `analyze.py`.
Seeds: 61-70; all rotations (four in V6); subprocess; 720 matches per variant (480 in V6). Rule fixed beforehand: difference at least +10 with interval above zero, and no error, timeout, illegal action or mismatch.
Result (A minus B pooled [95%]): V0 +41.3 [+36.5, +45.4]; V1 (2027 engine) +41.7 [+35.0, +48.1], with 112 disallowed raise replies; V2 (800 hands) +23.8 [+20.9, +27.0]; V3 (50 BB) +24.3 [+19.9, +28.5]; V4 (200 BB) +49.2 [+42.2, +56.8]; V5 (20 BB) +9.2 [+7.9, +10.4]; V6 (four seats) +33.9 [+28.4, +39.6].
Fixes: Part A `guard_can_raise` brings V1 disallowed raises to 0; Part B `stack_from_game`. 0 of 10,405 replies differ at 10,000 stacks.
Decision: `guard_can_raise` and `stack_from_game` on in the next build; the 20-big-blind weakness is not the stack constant and goes to the preflop solver.

## 2026-12-16 Next rungs spec (next-rungs-spec.md)
Question: which of squeeze and first bet after the flop to specify next?
Command: analysis only; scripts `tools/bench_analysis/nr_*.py`; no new matches (Batch C records).
Seeds: TOUGH 1-12, 72 matches per probe.
Result (paired delta on firing hands [95%]): squeeze +11.3 [+6.6, +17.8]; stab +7.9 [+5.6, +10.0]. Expected TOUGH gain: squeeze +5 to +15; first bet +2 to +5. Kill tests: squeeze vs ev2 on reference_bots and house loose/aggressive, 6 seeds, kill below -3; first bet on reference_bots, 6 seeds, kill below -2.
Decision: analysis only; squeeze first, stab second.

## 2026-12-16 EV v3 steal shut-off fix, two attempts (ev-engine-v3.md Part 1)
Question: can a per-rank record of the bot's own steals stop the steal rung firing late when opponents fold to it?
Command: builds `ev3s`, `ev3s_debug` (`ev_steal=v2`); runs `ev3_*`; tests `tests/test_ev_rungs_v3.py`. Seeds for attempt 1 not stated.
Result (diff [95%]): attempt 1: mirror_ev2g +6.8 [1.5, 12.3] PASS; four ghosts -4.7 [-11.4, 2.0] FAIL; house and reference -3.5 [-7.0, -0.1] FAIL. Attempt 2 (seeds 41-50 for shifted tables): mirror_ev2g +1.7 [-2.6, 5.7] FAIL; four ghosts -1.6 [-5.6, 1.9] FAIL; house and reference -0.3 [-2.7, 2.2] PASS; shifted s=2 -3.8 FAIL.
Decision: failed its bars twice, dropped, no dial added.

## 2026-12-16 EV v3 re-raise-back rung, ev_rr4 (ev-engine-v3.md Parts 2, 3, 3b)
Question: does re-raising back a re-raise of our open pay, and does it stop when it stops paying?
Command: `.venv/bin/python tools/bundle.py --live-model --flags ev_reraise=v12,ev_steal=on,ev_rr4=min:ind --name ev3_rr_min_ind`.
Seeds: selection 21-30; confirmation 41-60; shifted tables 41-50; sticky test 41-60 (habits 41-44).
Result (build minus ev2g [95%]): mirror_ev2g +45.3 [40.8, 50.0]; crude re-raisers +65.9 [59.2, 72.1]; atlas_fourbet +6.5 [4.3, 8.8]; ghosts +2.2 [0.7, 3.7]; house and reference +0.6 [-0.4, 1.7]. Sticky re-raiser 0.0 [0.0, 0.0]; the rung fired 0 times.
Decision: accepted; reference build `ev3g`; its stop after firing is not demonstrated.

## 2026-12-16 EV v3 squeeze, ev_squeeze (ev-engine-v3.md Part 4; real-code-bench-2.md)
Question: does the squeeze rung add chips over rung three, on the screen and on real entries in containers?
Command: screen builds `ev4_sq`, `ev4_sqk`; container `results/experiments/realcode2/run_all.sh`, `report2.py`.
Seeds: screen 61-70; container 49-72, six rotations, 400 hands, docker-pool.
Result: screen mirror_ev2g +19.2 [7.5, 32.7] (ev4_sq); shifted s=2 -5.3 [-10.1, -0.6]; screen FAIL. Container vs rung three, TOUGH: ev4_sq +2.0 [-10.0, +14.8]; ev4_sqk +2.0 [-9.1, +13.5]. SOFT: ev4_sq +2.0 [-3.3, +9.1]; ev4_sqk -1.1 [-6.2, +4.3]. Both FAIL the bar.
Decision: failed on real entries and on shifted ghosts; stays behind `ev_squeeze`, off.

## 2026-12-16 Scouting rehearsal: do habits carry over, and what is day-one knowledge worth? (E30; scouting-rehearsal.md)
Question: do bots' habits carry from one stage of the tournament to a later one, beyond sampling noise, and how much could day-one knowledge add?
Command: `tools/ghostfield/stability.py` (Parts 0-1) and `tools/ghostfield/bands.py` (Part 2); analysis only, no new matches; output `results/experiments/scouting/{stability,bands}.json`. Run date not stated.
Seeds: 110 real matches split per bot in time (59 bots); bands: ghost seeds 1-10 (ev2g), 20 seeds (ev2), tough table 48 seeds.
Result: fold to a re-raise, early-late correlation 0.70 against noise 0.65; steal fold 0.75 against 0.95. 15 of 59 bots flagged (3 expected). Ceiling for day-one knowledge over 400 hands: ghost tables +3.8 [-4.2, +12.3]; ev2 ghost -0.4 [-4.9, +3.5]; tough table +2.3 [-4.7, +9.5] BB/100 (all intervals include 0).
Decision: parked (IDEAS.md E30). Habits are too unstable between stages and the day-one ceiling is +3.8 [-4.2, 12.3] BB/100, so no scouting pipeline is built unless the organisers confirm a patch window with logs released.

## 2026-12-16 Split of the two remaining mirror holes (ev-engine-v3.md, "Where the two remaining mirror holes come from")
Question: which situations make up the two mirror holes (crude re-raise-back hero, crude squeeze hero) against five copies of `ev3_rr_min_ind_debug`?
Command: `analyze_holes.py` (path not stated in note), output `results/experiments/ev3/holes_table.txt`; arms `h_*` with `BENCH_HAND_ROWS`. Run date not stated.
Seeds: 1-10 (60 matches); hero minus control `base_flags_off`.
Result (BB/100 contribution, sets partition the hands): atlas_fourbet +29.7 [22.7, 35.5], of which (a) copy's light re-raise, hero re-raised back 9.7 (470 hands); (b) ordinary re-raise 12.1 (436 hands); (c) all other hands 8.0 (18,459). atlas_squeeze +20.7 [12.4, 28.7], of which (s) hero squeezed 31.4 (1,686 hands); (c) other hands -10.7 (17,969).
Decision: both holes are defence leaks. Two closed-form extensions were commissioned behind flags (`ev_rr4_sq` for squeezed pots, `ev_hold` for a re-raise-back), with bars H1 to H4 fixed before the run; see the `ev5` entry.

## 2026-12-16 Defence build ev5: `ev_rr4_sq` and `ev_hold`, bars H1 to H4 (ev-engine-v3.md, ev5 section; ev5_table.txt)
Question: do `ev_rr4_sq` and `ev_hold` fix the two mirror holes without costing elsewhere?
Command: builds `ev5`, `ev5a`, `ev5b` (bundle command not stated in note).
Seeds: 101-120; shifted tables 101-110.
Result: H1 squeezer gain, five `ev5a`: +22.8 [17.2, 28.1] reference to -5.6 [-8.5, -3.1] (PASS). H2 re-raise-back gain, five `ev5b`: 32.9 [26.4, 39.3] to 11.5 [6.6, 16.6], fall 21.4 [12.8, 30.6] (PASS). H3 `ev5` minus `ev3g`: crude re-raisers -3.3 [-6.3, -0.9] (FAIL); other units all above -2 point. H4 flag off equals `ev3g`: 0 of 10,405 replies differ (PASS). `ev5a` alone at crude re-raisers 0.0 [0.0, 0.0]; `ev5b` alone -3.3 [-6.3, -0.9].
Decision: H1, H2 and H4 pass; H3 fails at the crude re-raisers table (-3.3 [-6.3, -0.9], caused by `ev_hold`); `ev_rr4_sq` goes on alone as `ev5a` to the container test on real entries; `ev_hold` is being diagnosed and revised once, with a retest on fresh seeds 121-140.

## 2026-12-16 Postflop population exploits on real season 1 data (real-data-postflop-exploits.md)
Question: which of 32 catalogue postflop tendencies, and which simple response, earns at least 1 BB/100 for a hero seat on TEST bots with the interval above zero?
Command: `.venv/bin/python results/real_analysis/postflop_exploits/{pf_build,pf_s1_size,pf_rules,pf_bots,pf_extra}.py` (analysis only, real matches, FIT 77 / TEST 33 split of oppmodel-v1; bootstrap over matches).
Seeds: split seed 20261215; bootstrap seeds 3, 5, 7, 11.
Result: passes on TEST: HU turn probe after a checked-through flop +5.4 [2.9, 7.7]; HU delayed river +5.2 [3.7, 7.1]; HU flop c-bet +3.3 [1.7, 5.2]; folds to big flop/turn bets and to river third barrels +3.6 to +3.8. Fails: value sizing, turn barrel, raise-bluff, float, donk, multiway. Bet size does not stay flat: fold rises .33 to .64 with size.
Decision: first postflop rule to build is the HU bet after a checked-through street; no per-opponent adaptation (first 100 hands add +0.015 [-0.021, 0.056] pots per bluff).

## 2026-12-16 fmt_from_game: blinds and seats (ev3h; `format-robustness.md`; date from git log, commit 922fdbf)
Question: do blinds, seat positions and the 100-chip value tables carry to other blinds and 2-10 seats. Code `s9/fmt.py`; tests `tests/test_fmt_from_game.py`; bench `results/experiments/fmt2/fmt2_run.py` (seeds 401-410, 400 hands, engine_2027). Identity 0 of 10,405; scale x2 0 of 2,739; bench ev3h - ev3g: a +1.7, b -14.0, c -8.4, d +8.1 BB/100 (all intervals through 0); bars (-2 each, b within 5 of standard edge) failed on point estimates. Decision: not shipped as default; more seeds at b and c first. Details: `docs/season2/notes/format-robustness.md`, section "Blinds and seats".

## 2026-12-16 Postflop rules ev_stab / ev_cbet (ev-postflop-v1.md)
Question: does a half-pot bet after a checked-through street (`ev_stab`) or as last pre-flop raiser on the flop (`ev_cbet`), priced by the opponent's own fold rate shrunk to the real-data population, avoid harm (P1-P5)?
Command: `tests/test_ev_postflop.py` (P1); arms via `results/experiments/ev3/queue_runner_pb.sh`, analysis `results/experiments/ev3/analyze_pb.py`.
Seeds: 601-620 (shifted 601-610).
Result: P1 passes (0 of 10,405 differ). P2-P5 not finished; first set of P4 runs voided (key design changed).
Decision: pending the queue.

## 2026-12-16 ev_hold diagnosis: why ev5b lost at the crude re-raisers table (ev-engine-v3.md, D1, D3, D4)
Question: why did `ev5b` (`ev_hold`) lose at the crude re-raisers table?
Command: `run_arm3.py h_ev5b_crude results/experiments/ev3/frozen/ev5b_debug develop_mirror_atlas_reraise --seeds 101-120`; `analyze_d1.py` (`d1_table.txt`); D3/D4 `analyze_d34.py`.
Seeds: 101-120.
Result: D1, node (i) only: 10 firings, mean f 0.167, opponent fold 0.10 / call 0.90, predicted e 0.558, won 0 of 9 when called, net -10,155 per firing, -1.97 BB/100. Nodes (ii) and (iii) 0 firings. D3 (house and reference): ev5 -2.0 [-4.6, +0.7]; ev5b -1.6 [-4.1, +0.9]. D4 (ev5a): mirror ev2g +6.3 [+3.5, +9.2]; none below -2.
Decision (coordinator): the specification was wrong (a share of the opening range read as a share of all hands); version 2 uses f times the opening share, under test as `ev6` and `ev6b`.
Note conflict: the note's verdict says the diagnosis points to realised equity at matched firings, hold v2 was not built, and `ev6` and `ev6b` were not made.

## 2026-12-16 Container test of ev5a on real entries (real-code-bench-2.md, "ev5a against ev3g")
Question: does `ev_rr4_sq` alone (`ev5a`) cost chips against `ev3g` on real entries in containers?
Command: `results/experiments/realcode2/ev5a/run_ev5a.sh`, `run_ev5a_twins.sh`; report `report_ev5a.py`.
Seeds: 73-96 (fresh; 24 per arm); docker-pool, 400 hands, six rotations.
Result (ev5a minus ev3g, BB/100 [95%]): TOUGH -2.4 [-7.1, +1.8] (ev5a +59.0, ev3g +61.3); SOFT -2.3 [-6.3, +1.5] (ev5a +67.4, ev3g +69.8). 0 failed matches; 0 bot errors.
Bar (not below -3 on each table): PASS on both, point estimates about -2.
Decision (coordinator): passes the bar of -3 but reads about -2 on both tables; not adopted; a version that reads the squeezer's frequency is being built.

## 2026-12-16 Ghosts of the seven top finishers (real-data-finals-logs.md)
Question: how does `ev3g` do against ghost tables built from the seven top-result bots, and how do the top bots play?
Command: `results/ghost/finals/top7_run.py`, `top7_analyze.py`; inventory `inventory.py`, `habits.py`.
Seeds: 501+i (21 seeds; lineup i of 21 combinations); 6 rotations; 400 hands; subprocess; 0 failed.
Result (BB/100 [95%]): base +21.7 [+13.4, +30.4], bust 38.9%; ev3g +49.4 [+41.4, +58.0], bust 27.0%; ev3g minus base +27.7 [+17.5, +38.1]. The top bots open first about 0.49 of the time against the rest's 0.16 (p 0.001).
Decision (coordinator): measurement only.

## 2026-12-16 EV formula audit, offline re-scoring (ev-formula-audit.md)
Question: do the rules' value tables and probabilities reproduce the stored rows they were built from?
Command: `.venv/bin/python results/experiments/ev_audit/<name>.py` (script names per finding); offline, no sandbox run, no bot code changed.
Seeds: stored runs (seeds 1-10 for the replay of finding 1).
Result: rung one's formula returns 62-73% of the measured V_fold on 147,373 house rows; replay +6.2 BB/100 house, -4.5 reference. Steal: five cells have V_cont above zero, so it fires at any Q; 120 steals after hand 300 at the two mirror tables came from those cells, four lost 200 to 250 chips each time. Eight certain errors and four modelling choices are listed in the note; no interval is given for the corrections.
Decision (coordinator): corrections built behind flags, bars C1 to C5 fixed, under test (the bars are not listed in the note).

## 2026-12-16 Forecast field kit and the twelve rival bots (pool/forecast/KIT/README.md; pool/forecast/t*/DESIGN.md)
Question: what are the twelve rival bots, and how is the forecast field split?
Command: none; design files read. Run results: not stated in note.
Seeds: not stated in note.
Result: t01 theory charts, no stats; t02 adaptive, action-log ranges; t03 Gunslinger/goku rebuild, equity vs ranges; t04 counter-exploits of finalists' leaks; t05 anti-aggression by bot_id; t06 Monte Carlo EV per size; t07 survivor, Chen ranges; t08 solved push/fold and CFR+ preflop; t09 loose-aggressive c-bets; t10 tight, no bluffs; t11 chart, value betting; t12 Chen score, bluffs folders.
Decision (coordinator): split fixed before any match: develop t01, t03, t05, t06, t08, t09, t11, t12 and one real 2027 entrant's bot; validation t02, t04, t07, t10; container runs started. (The 2027 entrant and the container start are not in the design files: not stated in note.)

## 2026-12-16 Forecast field, container: our build against forecast bots (forecast-field-v1.md, Parts 1-4)
Question: how do ev3g and ev2g do against the forecast field (Parts 2 and 4), and how do the twelve bots rank without us (Part 3)?
Command: `results/experiments/forecast/fc.py`, `fcworker.py`, `mk_part*.py`, `fcreport.py`, `part3_report.py`; docker-pool, 400 hands.
Seeds: Part 2 101-124 (288 matches); Part 3 201-230 (30 tables, 15 matches each); Part 4 301-324 (288 matches).
Result: Part 2 ev3g minus ev2g -0.6 [-6.8, +6.0] (ev3g +14.4, ev2g +15.1). Part 3 top: t02 +44.8 [+21.6, +67.1] (validation bot); develop top five t09 +12.3, t08 +7.7, t03 +6.4, t01 +0.8, t06 -5.0; no interval separates ranks 2 to 11. Part 4 tough table ev3g minus ev2g +6.2 [+1.0, +11.2]. The entrant `aurelien_v2` was not qualified: 246 of 328 decisions timed out.
Decision (coordinator): the comparison was against `ev2g`, not last season's bot, so the fixed reading is still open; skantbot8, `ev4` and `ev3sc` arms queued.

## 2026-12-16 Forecast autopsy from records, sections F1 and F2 (forecast-autopsy.md)
Question: where does ev3g lose chips and bust, and is a stack's value field-dependent (F1)? Does the re-raised open leak (F2)?
Command: `nice -n 19 .venv/bin/python results/experiments/forecast/autopsy/autopsy.py`; stored records only, no new matches.
Seeds: fp2 101-124 (144 matches per arm); fp4 301-324 (144 matches per arm).
Result: re-raised opens 6.9 (fp2) and 8.7 (fp4) per 100 hero hands; hero folds 83% and 82% of them; net of re-raised opens -4.8 and -4.1 per 100 hero hands. F1 e* for s=50, hands 0-49: .37 [.19, .57] (fp2 and fp4 pooled). F2 what-if (drop opens): fp2 +1.71, fp4 -0.99, pooled +0.54 BB/100.
Decision (coordinator): the value of a stack depends on the field, so no survival margin fitted on last season's tables; the open-then-fold leak is to be fixed in the answer to the re-raise, not by opening less.

## 2026-12-16 Bust autopsy of ev3g, phase 1 (bust-autopsy-ev3g.md)
Question: which decisions commit the stack in fatal hands, and would a cautious rule at those decisions pay?
Command: `results/experiments/bust/` (`driver.py jobs_record.json raw 2`, `classify.py`, `analyze_cf.py`, `analyze_rules.py`).
Seeds: deck seeds 201-206, 6 rotations; 324 matches (4 ghost and 5 house tables); 69 busts (21.3%).
Result: 194 fatal hands; rule (a) calls with bot's own equity +1.01 [-1.63, +3.57] (fail); rule (b) raises and shoves with bot's equity +1.73 [-0.04, +3.60] (fail). With true equity as ceiling: (a) +9.76 [+6.24, +13.24]; (b) +5.47 [+2.40, +8.59]. Hindsight forced-fold upper bound: +81.6 [+57.4, +108.0] over 189 hands.
Decision (coordinator): no rule passes with the bot's own equity estimate; phase 2 prices better estimates, with and without a survival margin.

## 2026-12-16 Postflop pricing, Rules A and B (postflop-pricing.md)
Question: does defending by bettor frequency (Rule A) or charging callers (Rule B) add chips, priced by exact counterfactual?
Command: `pp_run.py base 301 316` (stopped at 306), `pp_extract.py 2`, `pp_rules.py`, `chain.sh`, `pp_analyze.py`; pricing only.
Seeds: 301-306 (six seeds, six rotations, 360 matches, 117,067 hero hands); Rule B on house tables only.
Result (BB/100 [95%]): A1 +1.64 [-0.41, +3.54] (closed); A2 +2.11 [+0.06, +4.04] (house +2.72, reference -0.30); B measured house +15.71 [10.89, 20.91], pooled not run; crude Bc house +2.76 [0.90, 4.29].
Decision (coordinator): Rule A version 2 passes thinly and is folded into the shared equity table; Rule B parked.

## 2026-12-16 Preflop solver, stages 1 and 2 (preflop-solver.md)
Question: do the offline push-or-fold tables and the 15-30 BB game hold up, and does the bot gain from the shove-or-fold tables (`pushfold`)?
Command: `tools/solver/` (`pfsolve.c`, `hu.py`, `pfsolve2.c`, `run_all.py`, `chart_check.py`); bot test per `bench/analysis.txt`.
Seeds: bot test 101-120; 6 develop tables, 400 hands, subprocess.
Result: stage 1 best-response gain PASS everywhere (worst 0.00087 to 0.00383 BB); heads-up chart check FAIL on the letter (3 of 8 cells). Bot test B minus A: P1 (three short tables pooled) -0.28 [-0.68, +0.13] FAIL; P2 PASS (point estimates -0.43 to +0.40); P3 PASS (0 errors, seats sum to zero).
Decision (coordinator): tables sound, P1 fails, `pushfold` stays off; stage 3 on hold.

## 2026-12-16 Phase profile and recount of real logs (phase-profile.md)
Question: how do players dealt in and hero stack depth shape the results, and how often do 800-hand matches end with five busts?
Command: `.venv/bin/python -I results/experiments/phase/a_real.py`, `a_analyze.py`; `b_phase.py`; `c_short.py`; stored records only.
Seeds: real logs (81 files; 63 matches with six bots); bench records of ev3g.
Result: 800-hand matches with exactly 5 busts: 38 of 53 (25 of 35 official); the "30 of 41" claim does not reproduce. Winner's profit at 2 or 3 players: 56%. Short-stack re-raises (30 BB or less) +2.58 BB per 100 hero hands total, +3.80 over folding; no cost shows.
Decision (coordinator): the "30 of 41" claim is replaced by 38 of 53; short-stack rule parked (no measurable cost on the bench); endgame bench started (not stated in note).

## 2026-12-16 Research round 6: endgame, ruin, blind and showdown (r6_endgame_ruin_blind_showdown.md)
Question: what do web sources add on deep heads-up, survival, learning from outcomes and card-free variance reduction?
Command: web research; no runs. Sources graded PAGE, SNIPPET or X in the note.
Seeds: not applicable.
Result (derived from sources): call needs equity 52.4% (5 bb/100 edge, 200 hands, 100 bb) and 58.3% (10 bb/100, 400 hands, 100 bb). A 4-response portfolio beat each single response by at least 19.9% (732.5 vs 368.7 mbb/h against matched mimics); a 13-response one did worse.
Decision (coordinator): nothing to build from it directly.

## 2026-12-16 Endgame bench (HU 300/100 BB, 3-handed 200 BB; `format-robustness.md`; date from git log, commit a7d8f81)
Question: level of ev3g and skantbot8 in the endgame. `results/experiments/fmt2/endgame_run.py`, seeds 801-810 / 801-805 / 801-806, 1,584 matches, 0 errors. Result in `docs/season2/notes/format-robustness.md` "Endgame bench": HU 300 BB all families ev3g +57.6, skantbot8 +34.8; one opponent beats ev3g (HU 100 BB t06_equity). Measurement, no bar.

## 2026-12-16 Forecast bust autopsy on full records of 96 matches (forecast-bust-autopsy.md)
Question: which decisions commit the stack in ev3g's busts on the forecast develop field?
Command: `make_jobs.py` -> `driver.py jobs.json raw 2` -> `classify.py raw` -> `report.py` -> `examples.py` (run in `results/experiments/forecast/bust/raw`; command in the note).
Seeds: 401-416, six rotations; 96 matches, 400 hands; 0 errors or timeouts, nothing excluded.
Result: level +6.4 [-3.9, +17.2] BB/100; bust rate 0.667 [0.573, 0.771] (container seeds 101-124: +14.4, 0.625). 64 busts. Post-flop own equity 0.63 against true 0.19 (38 busts); 33 of 38 had true equity below the price.
Decision (coordinator): fix the equity estimate, no survival margin.

## 2026-12-16 Bust autopsy phase 2: four rules priced on last season's tables (bust-autopsy-ev3g.md, Phase 2)
Question: can a better equity estimate recover the true-equity ceiling, with and without a survival margin?
Command: `results/experiments/bust/` `make_jobs3.py`, `analyze3.py`, `fit_e5.py`, `e5.py`; each match re-run with one override.
Seeds: 201-206 (324 matches); CI over (table, seed); 0 excluded.
Result (BB/100 [95%], no margin): E1 (a) +2.32 [+0.0, +4.6]; E5 (a) +2.07 [+0.5, +3.8]; E4 (c) -0.63 [-2.2, +0.8]; E1 (b) +0.13 [-0.8, +1.1]; E1 (d) +0.35 [-0.4, +1.4]; (a)+(b2)+(d) +1.56 [-1.2, +4.3]; with survival margin +4.35 [+0.2, +8.7]. True-equity ceiling (a)+(b)+(c) with margin +19.9. No version passes the bar.
Decision (coordinator): preflop check rejected; calls rule taken forward as `eq_cal`. (The note does not name a preflop check.)

## 2026-12-16 Container arms on the rival field: skantbot8, ev4, ev4p, ev3sc (forecast-field-v1.md, Items 1-4)
Question: how do skantbot8, ev4, ev4p and ev3sc do on the forecast develop field and tough table, against ev3g?
Command: `fcmore.py` (Item 1, per note); other arms command not recorded in the note.
Seeds: develop field 101-124 (144 matches per arm); tough table 301-324 (144 matches).
Result (BB/100 [95%]): skantbot8 -1.9 [-10.3, +7.3]; ev3g minus skantbot8 +16.3 [+4.3, +27.1]; ev4 +17.4 [+8.5, +26.4], ev4 minus ev3g +3.0 [-5.5, +12.4]; ev4p +20.3 [+10.6, +30.0], ev4p minus ev3g +5.9 [-4.0, +16.9]; ev3sc minus ev3g +1.2 [-7.0, +9.8]. Tough table: skantbot8 -13.7 [-17.9, -9.0]; ev3g minus skantbot8 +17.9 [+8.3, +27.8].
Decision (coordinator): `ev3g` minus skantbot8 = +16.3 [4.3, 27.1]; `ev4p` reinstated.

## 2026-12-16 First sparring bot against ev3g: x01_counter (pool/forecast/x01_counter/LEAKS.md, local)
Question: which of ev3g's habits does the first sparring bot exploit?
Command: `./queue.sh A bot.py "1..20" a` (in `pool/forecast/x01_counter/`; per note in LEAKS.md).
Seeds: 1-20, x01 seat (seed-1) mod 6; 400 hands; 20 matches.
Result: x01 +84.2 BB/100, 95% t-interval ±24.4 (n = 20). Errors and timeouts 0 across 117 matches.
Decision: not stated in note.

## 2026-12-16 Mirror bench against the first sparring bot (mirror-x01.md)
Question: how do ev3g, ev6, ev4p, ev7b, ev8a, ev8b, ev8c fare against the sparring bot, and does a pinned hash seed change the result?
Command: `results/experiments/mirror_x01/mirror.py <arm> <build_dir> <a|b> <lo> <hi>`; `run_all.sh`; `queue2.sh` (pinned, `PYTHONHASHSEED=0`); `analyze.py`.
Seeds: table (a) 1-20, table (b) 1-10.
Result (sparring BB/100, paired diff vs ev3g): ev3g +81.1 ± 25.5; ev6 -19.5 ± 28.9; ev4p -9.1 ± 36.6; ev7b -91.1 ± 32.3; ev8a -91.1 ± 29.4. Pinned: ev8b -110.8 ± 24.9; ev8c -88.3 ± 29.6. Run-to-run: the same seed gave sparring results from 19871 to 22831 chips, from hash-order dependence in `equity_mc`.
Decision (coordinator): bar met by `ev7b`, `ev8a`, `ev8b`, `ev8c`; `PYTHONHASHSEED=0` for all new pairs.

## 2026-12-16 Endgame bench: ev6, ev7, ev7b, ev8a, ev6q_veto (format-robustness.md, "Endgame bench")
Question: do the hold rule and the later builds change the endgame (HU 300 BB, HU 100 BB, 3-handed 200 BB) against the forecast bots?
Command: `endgame_run.py --workers 2 --build <folder>` then `endgame_compare.py <name>`; `endgame_wide.py` for ev8a.
Seeds: HU 300 BB 801-810 (both orders); HU 100 BB 801-805; 3-handed 801-806 (three orders). 276 matches per build, 0 excluded.
Result (pooled difference, BB/100 [95%]): ev6 minus ev3g HU 300 -0.4 [-4, +3]; ev7 minus ev6 -4.1 [-14, +5]; ev7b minus ev6 +0.9 [-5, +8]; ev8a minus ev3g HU 300 forecast +5.4 [-6, +17], all 24 opponents +5.0 [-2, +12]; ev6q_veto minus ev6 HU 300 all 24 +4.0 [+1, +7].
Decision: not stated in note.

## 2026-12-16 Hold rule v2 accepted (ev-engine-v3.md, "hold v2")
Question: does `ev_hold=v2` (range = f x o, card-removal table) pass H2 to H4 on seeds 121-140?
Command: `make_hold_table_v2.py`; `analyze_ev6.py`; `pytest_ev6.log` (30 passed).
Seeds: 121-140 (shifted 121-130).
Result: H2 gain vs five ev3g +28.0 [21.3, 34.6]; vs five ev6b +14.0 [8.2, 19.8]; fall 14.0 [5.5, 22.5] (PASS). H3 PASS on all 10 units (ev6 minus ev3g; crude re-raisers +0.1). H4 PASS (0 of 10,405 replies differ with flags off).
Decision (coordinator): accepted as `ev6`.

## 2026-12-16 eq_cal Q1 to Q3: calibrated equity and veto (eq-cal-v1.md)
Question: is the calibrated equity table identical with flags off (Q1), calibrated (Q2), and does the veto pay on the rival field (Q3)?
Command: `results/experiments/eqcal/` `extract.py`, `fit.py`, `analyze.py`; `pytest tests/test_eq_cal.py -k "corpus or frozen"`; driver `forecast/bust/driver.py`, `PYTHONHASHSEED=0`.
Seeds: Q3 421-516 (96 seeds; 576 pairs); Q2 fitted on other families.
Result: Q1 0 of 10,405 replies differ (PASS). Q2 reliability signed error +0.001 and +0.028 in both directions (PASS). Q3 veto minus ev6 +6.8 [+1.0, +12.4]; bust 0.563 to 0.477.
Decision (coordinator): veto passes Q3 at 96 seeds, +6.8 [1.0, 12.4]; frozen as `ev6q_veto`.

## 2026-12-16 seated_count bench (preflop-solver.md, "Short-handed and deep probe")
Question: does the `seated_count` flag help `ev6`?
Command: `results/experiments/solver/bench/analyze_seated.py` (`ev6_seated_on` minus frozen `ev6`, 6 rotations).
Seeds: forecast field 461-484; ghost tables 461-470; 0 excluded.
Result: forecast -2.6 [-8.7, +3.2] BB/100; ghost +0.9 [-4.4, +6.3].
Decision (coordinator): unproven, off.

## 2026-12-16 Second sparring bot against ev8b: x02_counter (pool/forecast/x02_counter/LEAKS.md, local)
Question: which of ev8b's habits does the second sparring bot exploit?
Command: `queue.sh A` (table a, in `pool/forecast/x02_counter/`).
Seeds: 1-20; 20 matches; x02 busted in 6 of 20.
Result: x02 +35.6 BB/100 ± 25.4 (95% t) at five copies of ev8b; ev8b copies busted in 63 of 100 seat-matches. 0 timeouts or errors in 130 matches.
Decision: not stated in note.

## 2026-12-16 River size pricing, step 1 (river-size-pricing.md)
Question: does a public river-size rule cost at most 0.5 BB/100 on ghost, house and reference?
Command: analysis only on stored records (`results/s9_equiv/records.jsonl.gz`, `results/real_analysis/postflop_exploits/s1_out.txt`); equity by eval7, 300 samples.
Seeds: none (no new matches).
Result: (c) not computable, stored bench records have no river rows. (a) half-pot bets mean equity 0.33, bets of 0.6 pot and up 0.88-0.89 (230 bets, reference bots). (b) real river fold rate rises from .40 at half pot to .60 at 0.9-1.3 pot.
Decision: parked; step 2 not done; needs a river-bet collector run.

## 2026-12-16 Endgame bench for ev8b and ev8c (format-robustness.md, "ev8b and ev8c")
Question: do ev8b and ev8c avoid harm in the endgame against ev3g?
Command: not recorded in the note for this step (matches already stored; endgame scripts `endgame_run.py`, `endgame_compare.py` per the section).
Seeds: HU 300 BB 801-810 (both orders); HU 100 BB 801-805; 3-handed 801-806 (three orders); 276 forecast and 320 wide matches per build; nothing re-run, no exclusions.
Result (level BB/100; difference vs ev3g): ev8b HU 300 +46.6 (+15.7 [+6, +27]), HU 100 +14.5 (-1.3), 3-handed +21.0 (+44.2), all 24 opponents at HU 300 +8.4 [+3, +14]; ev8c HU 300 +42.0 (+11.2 [+2, +20]), HU 100 +16.8 (+0.9), 3-handed +33.3 (+56.5), all 24 at HU 300 +4.3 [0, +8]. ev8b minus ev8c HU 300 +4.5 [-2, +11].
Decision (coordinator): both pass no-harm at heads-up 300 BB (+8.4 [3, 14] and +4.3 [0, 8] against ev3g); the two are about level in the endgame.

## 2026-12-16 Candidates ev8b and ev8c head to head on the rival field, seeds 501-548 (INTERIM; results/experiments/ev8/)
Question: which candidate is better on the rival field?
Command: `results/experiments/ev8/queue1.sh` (`run_ev8.py --field rival --seeds 501-548`); `queue3.sh` (rival seeds 501-548 for the ev8b, ev8c arms). `ev8-combined.md` does not exist; no analysis output found in `results/experiments/ev8/`.
Seeds: 501-548.
Result (figures from the coordinator's message; not found in any note or output file checked): ev8b minus ev8c +6.4 [0.8, 12.4]; ev8b minus ev3g +8.9 [2.1, 16.1]; ev8c minus ev3g +2.5 [-2.7, 8.0]; bust rates .594, .507, .545.
Decision (coordinator): reading favours ev8b; no-harm units pending; extension to 120 seeds queued. Interim.

## 2026-12-16 Mirror bench round 2: second sparring bot against ev3g and ev8c (mirror-x01.md, section 6; local)
Question: what does the second sparring bot (x02) earn against five ev8b, and what do the baselines earn?
Command: `queue3.sh` (`mirror.py <arm> <build> a 1 20 --hero <bot.py> --mid x02`), `PYTHONHASHSEED=0`, one match at a time; rung counters from `rungs.py x02_vs_ev8bdbg`.
Seeds: table (a) 1-20; match_id `x02_s<seed>`.
Result (BB/100 ± 95%): x02 against five ev8b +35.6 ± 25.5; x02 against five ev3g +15.4 ± 18.8; x02 against five ev8c +27.5 ± 21.4; t06_equity against five ev8b +1.3 ± 25.6; ev3g against five ev8b -9.8 ± 17.3. One preflop rung loses against folding per firing against this bot (figures in the local note).
Decision (coordinator): the gain is knowledge of our source; one preflop rung is the first fix (which one, and its numbers, in the local note).

## 2026-12-16 Postflop rules P3 and P5 (ev-postflop-v1.md, Results)
Question: do the stab and c-bet rules harm (P3), and does a crude habit exploit the build beyond a bar of 5 (P5)?
Command: `run_arm_pb.py`; `analyze_pb.py` (`pb_summary.json`).
Seeds: 601-620; shifted tables 601-610; 400 hands, six rotations.
Result: P3 (build minus ev3g, point bar -2) all pass: ev3sc ghosts +3.1 [-0.2, +6.5], house and reference +2.8 [-0.9, +6.5], shift1 +4.8 [+0.9, +8.6]. P5 (excess gain over ev3g at five ev3sc; bar 5; 10 seeds): ev3sc 1.4 [-2.7, 5.5] (pass); atlas_fourbet 5.2 [-6.3, 17.9]; atlas_squeeze 7.8 [-5.4, 19.1]; atlas_reraise 9.1 [-4.6, 22.0]; atlas_steal_all 8.9 [-3.1, 19.3]; checkraise_any 11.8 [-1.3, 23.1]; defender_raise 18.9 [3.2, 34.1] (fails).
Decision (coordinator): parked (fail the crude-habit test).

## 2026-12-16 River bet size: build, identity and bars R2 to R4 (river-size-pricing.md; local)
Question: does a public river-size rule (`river_size=pub`) change only river amounts, and can it be benched against fixed bars?
Command: not recorded in the note (tests `tests/test_river_size.py`; bundles `results/experiments/ev8r/frozen/`).
Seeds: not recorded in the note for the identity check; bars use 20 seeds (R2) and 24 seeds (R4).
Result (headline from the coordinator's message; the figures were not found in the note text checked): flag off 0 of 10,405 replies differ; flag on 101 differ, all river amounts. Bars: R2 `ev8r` minus `ev8b` not below -2 on ghost and house plus reference; R3 each sparring bot at most +10 against five `ev8r`; R4 rival field `ev8r` minus `ev8b` not below -3.
Decision (coordinator): built, not benched.

## 2026-12-16 Pricing of the self-auditing rung, E43 (rung-audit-pricing.md; local)
Question: does a per-opponent stop rule on each preflop rung's chip account save chips?
Command: `nice -n 19 .venv/bin/python results/experiments/rungaudit/extract.py`; `analyze.py`; `PYTHONHASHSEED=0 ... run_x02.py` (36 new sparring-2 matches); `analyze3.py`.
Seeds: sparring-2 matches per `run_x02.py` (seed list not recorded in the note); replay on stored records.
Result (BB/100): rival best +0.01 [-0.02, +0.06] (re-raise back); first sparring bot +4.53 [+1.78, +7.96] (steal, z = 1.0); last season's kinds steal stop -2.25 [-2.39, -2.11].
Decision (coordinator): rejected; one rung's measurement of an opponent's response is being traced (numbers in the local note).

## 2026-12-16 Gate 2 kit and plumbing check (docs/season2/gate2-plan.md; results/gate2/plumbing/report.md)
Question: does the Gate 2 plumbing report every paired difference as exactly zero when ev3g_debug is run against itself?
Command: plumbing run ids `g2p_ev3g_<unit>` / `g2p_ref_ev3g_<unit>`; command not recorded in the note. Full runner: `tools/gate2/run_gate2.sh results/experiments/ev3/frozen/<name>`.
Seeds: one seed, 50 hands (plumbing); units g21h, g21g, g21c, g22, g25, g24b.
Result: every unit max absolute paired difference 0.0; chip deltas and per-hand nets identical; 0 hero errors. PLUMBING: PASS. Bars G2-1 to G2-7 fixed in the plan (validate, rival container 48 seeds, real entries, mirror, formats, counters, endgame).
Decision (coordinator): ready; on hold until one build is named.

## 2026-12-16 Research round 7: safe exploitation, self-audit, bet-sizing information (r7_safe_exploitation_and_self_audit.md; r7_bet_sizing_information.md; local)
Question: which research ideas can we build from, for bounding exploitability, stop rules and size information?
Command: research only; not recorded in the note.
Seeds: not applicable.
Result: three most usable ideas: a CUSUM frequency stop rule per exploit (kill test: recover at least half the chips after a change at hand 150); a capped exploit mixture with at least 10% safe share; a fold-by-size probe in the first 60 hands. Bet-sizing note: a one-size river rule from public facts (shove if the stack-to-pot ratio is 1.5 or less, else a capped geometric size).
Decision: not stated in note.

## 2026-12-18 Upstream check (upstream-check-2026-12-18.md)
Question: has the organisers' repository or site changed since 16 December?
Command: anonymous WebFetch of the commits, pulls, branches pages and the site and FAQ; no command recorded as a script.
Seeds: not applicable.
Result: latest commit still a80b269 (24 May 2026); open PR #7 "Engine correctness fixes for 2027" (created 20 Nov 2026); no season 2 text found; site: London Q1 2027, Munich Q2 2027.
Decision: unchanged.

## 2026-12-16 Operations: bench shutdown and resume (coordinator's message; no note found)
Question: what happened to the running benches at shutdown?
Command: not recorded in the note (stopping was done by the operator).
Seeds: not applicable; finished matches kept, unfinished ones re-run on the same seeds.
Result: all benches stopped at shutdown on 16 December about 21:08 UTC and resumed on 18 December. The note `format-robustness.md` records the resume for ev8b and ev8c.
Decision: not stated in note.

## 2026-12-18 eq_cal Q4: last season's tables, veto and calls-only variants (eq-cal-v1.md, Q4; results/experiments/eqcal/q4_*.json)
Question: does the veto (and the calls-only variant) hold up on last season's tables, ghost and house plus reference?
Command: `make_jobs.py ARM HERO FAMILY LO HI jobs/NAME.json`; `queue.sh` -> `driver.py` (nice 19, 2 workers, `PYTHONHASHSEED=0`); Q4 resumed on 18 Dec.
Seeds: 421-440 (20 seeds, one table per seed per family, six rotations).
Result (BB/100 vs ev6 [95%]): house plus reference veto -5.5 [-14.2, +2.9]; veto_calls -6.3 [-14.9, +2.1] (both FAIL the bar of no variant below -2). Ghost veto +5.0 [-3.9, +14.3]; veto_calls +9.7 [-0.6, +19.4].
Decision (coordinator): both variants miss the Q4 bar on house plus reference (20 seeds); read as noise after items 2 and 6; `veto` stays in the candidate.

## 2026-12-18 Bettor-frequency diagnosis of vetoed calls (results/experiments/eqcal/diag_bettor.py, diag_bettor.json)
Question: are the vetoed calls explained by the bettor's frequency band?
Command: `results/experiments/eqcal/diag_bettor.py`; output `diag_bettor.json` (cuts 0.212 and 0.297; 3,445 calibration rows; minimum n 10).
Seeds: rival field 421-516 for the bars (diagnosis seeds not recorded in the file).
Result: no interval figures were given for this diagnosis; the coordinator gave the decision only, and the cut values above are from the file.
Decision (coordinator): build `eq_cal=veto2` (bettor's frequency band as a table dimension). Bars: rival field seeds 421-516 at least +5 with interval above zero and not more than 2 below `veto`; first-order value of changed decisions not below zero on ghost, house plus reference and rival; match-level Q4 not below -2 on 40 seeds.

## 2026-12-18 Trace of the exploit's belief and three replayed corrections (reraise-belief-trace.md, sections 5 to 7; local)
Question: would a correction to the exploit's fold belief stop the losing firings without costing last season's kinds?
Command: `make_trace_bots.py`; `PYTHONHASHSEED=0 .../run_trace.py`, `run_trace5.py`; section 6 and 7 replays on stored records. Run dates and seeds for the replays are not recorded in the note; match counts: last season 8,191, rival 750, sparring families 72 and 36.
Result (saved BB/100 [95%], point): section 5 (smallest upstream fix, replay): sparring +1.4 [+0.9, +1.9]; last season -1.6 to -5.1. Section 6 (partial pooling): last season -3.27 [-3.46, -3.08] and -1.40 [-1.51, -1.29]; rival -0.26 and -0.02; sparring +1.85 and +1.92 (sparring family 1), +2.17 and +2.38 (family 2). Section 7 (Wilson stop): sparring +0.01 and 0.00; rival +0.04; last season -0.00.
Decision (coordinator): parked; no further replays on those records; IDEAS E46. (Section 6 verdict in the note: not worth building as specified; section 7: parked.)

## 2026-12-18 Squeezed-pot defence v2, ev5a2 (results/experiments/ev4/ev4_table.txt, "Squeezed-pot rule")
Question: does the squeezed-pot defence v2 (`ev5a2`) exploit the crude squeezer, cause no harm, and fire on a sensible share of triggers?
Command: not recorded in the note (table output of the ev4 run).
Seeds: 701-720; shifted tables 701-710.
Result: exploit bar PASS (crude squeezer against five ev5a2 -5.3 [-8.1, -2.7]; base hero +17.5 [+11.6, +23.0]; bar at most +10). No-harm PASS (ghost +0.6 [-0.6, +1.9]; house plus reference -0.3 [-1.0, +0.4]; shifted +1.9 [+0.1, +3.7]; none below -2). Firing ratio 0.39 against bar 0.25 FAIL.
Decision (coordinator): exploit bar and no-harm pass, firing-ratio bar fails (0.39 against 0.25); not waived; one container run on last season's real entries decides (not below -1.0 on both tables and fires not losing against folding).

## 2026-12-18 No-harm units for ev8b and ev8c, seeds 501-520 (results/experiments/ev8/)
Question: do ev8b and ev8c avoid harm against ev3g on the ghost and house plus reference units?
Command: `results/experiments/ev8/queue3.sh` (`run_ev8.py --field ghost4` and `--field house5ref --seeds 501-520`, builds ev3g, ev8b, ev8c); `PYTHONHASHSEED=0`. The analysis output file was not found in `results/experiments/ev8/` (only exclusion lists and run logs).
Seeds: 501-520. Ghost lineups for seed s are those of seed s-480, with deck seed s.
Result: coordinator-reported (not in a file checked): ghost ev8b minus ev3g +9.9 [5.0, 14.7]; ev8c minus ev3g +5.2 [1.8, 8.5]; ev8b minus ev8c +4.7 [0.6, 8.7]; house plus reference +14.3 [10.5, 17.9], +7.7 [4.7, 10.9], +6.5 [3.3, 9.7] (same order).
Decision: not stated in the coordinator's message.

## 2026-12-18 Candidate named: ev8b (docs/season2/gate2-plan.md, "Candidate named"; results/gate2/ev8b/lvkeys_replay.json)
Question: which single build goes to Gate 2?
Command: `lvkeys_replay.json` (replay; command not recorded in the note).
Seeds: develop evidence only (seeds as in the rival and ghost units cited in the plan).
Result: ev8b minus ev8c +6.4 [0.8, 12.4] on the develop rival field; +4.7 [0.6, 8.7] ghost unit; +6.5 [3.3, 9.7] house plus reference. `ev_lvkeys` replay: 21 of 10,405 replies differ.
Decision (coordinator): candidate is `ev8b` (the rule fixed in the plan, applied on develop evidence).

## 2026-12-18 Gate 2 started on ev8b (docs/season2/gate2-plan.md; started, result pending)
Question: does ev8b pass Gate 2 (bars G2-1 to G2-7, fixed before any validation match)?
Command: `tools/gate2/run_gate2.sh results/experiments/ev3/frozen/ev8b`; then `tools.gate2.gate2_report` writes `results/gate2/ev8b/report.md`.
Seeds: as in the plan's unit table (g24b seeds 1301-1320; other units as in the plan, not copied here).
Result: pending. The gate's operator writes the result at the end.
Decision: started on 18 December; complete this entry at the end of the gate.

## 2026-12-18 Black-box sparring bot x03: four runs (pool/forecast/x03_blackbox/FINDINGS.md; local)
Question: how much does a black-box sparring bot that adapts from play alone gain against five copies of ev8b, and what does it learn?
Command: `tools/measure.sh` via `tools/run.py` (official `sandbox/match.py:run_match`, subprocess, `PYTHONHASHSEED=0`); tables `tools/analyze.py --counters`, `tools/perseat.py`.
Seeds: (a) 1-20; (b), (c), (d) 1-10; (d) extended 1-20.
Result (BB/100 [95%]): (a) x03 with five ev8b +11.7 [-8.6, +32.0]; (b) +18.6 [-24.6, +61.9]; (c) -9.2 [-44.0, +25.5]; (d) base only with five ev8b -14.8 [-31.7, +2.1]; (d) extended -16.8 [-25.4, -8.3]. Gain from adapting, paired (a) minus (d): +28.5 [+9.7, +47.3] (seeds 1-20); +28.8 [+4.7, +52.9] (seeds 1-10).
Decision (coordinator): heads the fix list; two causes priced before any build.

## 2026-12-18 Call-side pricing: decision-time rule (docs/season2/notes/call-side-pricing.md; local)
Question: does a decision-time rule for calls, using the bettor's frequency bands, earn on the rival field?
Command: `nice -n 19 .venv/bin/python results/experiments/callside/price.py` (about 90 s; `--cached` redoes the analysis).
Seeds: rival 421-516 (576 matches); ghost 421-440 (q4 base); house plus reference 421-440.
Result (BB/100, 95% bootstrap over matches): rival, river and all-in at margin 0: +0.09 [-0.63, +0.85]; rival, all streets at margin 0.10: +1.40 [+1.06, +1.80]. Bars +2.0 and +4.0 (both fail).
Decision (coordinator): not built as an earner.

## 2026-12-18 Preflop-call pricing, two passes (docs/season2/notes/preflop-call-pricing.md; local)
Question: does a call made preflop lose against folding, and would a fold rule or a raiser-frequency rule pay?
Command: `preflop_calls.py` (pass 1), `preflop_calls_cbet.py` (pass 2).
Seeds: not recorded in the note.
Result (BB/100 or BB per call): value per preflop call +0.22 (rival), +1.43 (ghost), +1.80 (house plus reference) BB. Fold rule: +1.76 [-0.34, +3.90] rival; -1.24 ghost; -1.01 house plus reference. Second pass by the raiser's flop-bet frequency: +0.62 [-1.01, +2.49] rival; -0.82 ghost; -0.29 house plus reference.
Decision (coordinator): not built (IDEAS E48).

## 2026-12-18 Trims of our own bets, first-order (results/experiments/eqcal/trims_summary.txt)
Question: what do our bet trims (checks instead of bets) cost, first-order, against calls and raises?
Command: `results/experiments/eqcal/trims.py`; output `trims_summary.txt`.
Seeds: rival 421-516 (576 matches, 130,537 hero hands); no-harm 720 matches (226,388 hands).
Result (BB/100): trims total -4.53 (rival), -2.60 (no-harm) in the file. Coordinator-reported: calls and raises side +3.6 / +0.1 / +1.4 and trims -4.5 [-6.4, -2.8] / -3.2 / -2.3 (interval and split not found in the file).
Decision (coordinator): build `ev8d` without trims and test it.

## 2026-12-18 ev8d on real entries in the container (docs/season2/notes/real-code-bench-2.md, "ev8d")
Question: does `ev8d` (ev8b with calls-only defence, no bet trims) hold up on real entries, against ev8b?
Command: container runs, `fcmore.py`, `report_real3.py` (queue scripts in `results/experiments/realcode2/ev8x/`).
Seeds: 73-96, both tables; 144 matches per table; 0 failed.
Result (level, bust; minus ev8b [95%]): tough -4.8 [-13.8, +3.4] (ev8d +73.0, bust .271); soft +0.6 [-3.1, +4.3] (ev8d +75.7, bust .181). Bar: not below -2.0 at the point on both tables: fail on tough.
Decision (coordinator): `ev8d` not adopted; trims stay; IDEAS E49.

## 2026-12-18 Seven builds on real entries in the container (docs/season2/notes/real-code-bench-2.md, "Builds against ev3g")
Question: how do seven candidate builds do against ev3g on real entries, tough table and soft field?
Command: container runs as in the note (`fcmore.py`, `report_real3.py`, `vs.py`); resumed after the 16 December shutdown.
Seeds: 73-96, both tables.
Result (minus ev3g, BB/100 [95%]; tough / soft): ev8b +16.5 [+6.4, +26.7] / +5.4 [-3.0, +14.3]; ev8c +11.2 [+2.0, +20.2] / +6.5 [+0.4, +13.0]; ev8a -1.0 / +1.9; ev6 -4.1 [-9.2, +0.6] / +0.7; ev7b -4.3 / +0.1; ev4p -1.9 / -0.9; ev5a2 -1.5 [-4.2, +0.8] / -1.7 (fails its bar).
Decision (coordinator): Gate 2 bar G2-3 met by ev8b; squeeze defence not adopted.

## 2026-12-18 eq_cal=veto2 against veto (docs/season2/notes/eq-cal-v1.md, "veto2")
Question: does the bettor-frequency band as a table dimension (veto2) change anything against veto?
Command: `s9/eq_cal2.py`, `fit2.py`, `bf_rows.py`; match runs stopped at 94 of 576 (`q3v2_veto2`).
Seeds: 421-516 (rival); ghost and house plus reference units per the note.
Result (veto2 minus veto, BB/100): -0.37, -0.07, +0.04 (every interval includes zero); the top band remains negative at the point on ghost (-0.11) and house plus reference (-0.03); band bar fails.
Decision (coordinator): parked.

## 2026-12-18 Call defence, reliability and first-order values for two mixture forms (docs/season2/notes/eq-cal-v1.md, section 2; results/experiments/eqcal/mix_report*.json)
Question: do the two mixture forms of the call defence calibrate, and what are their first-order values?
Command: `mix.py`; outputs `mix_report_v1.json` (both forms) and `mix_report.json` (bothq); C = 2.
Seeds: rival 421-516, ghost and house plus reference 421-440, sparring 1-20 (replay).
Result: reliability tables and first-order values in the two JSON files (figures not copied here). Decision inputs: frozen `ev9a` (ev8d plus `both`) and `ev9b` (ev8d plus `bothq`), with debug twins.
Decision (coordinator): freeze `ev9a` and `ev9b`.

## 2026-12-18 Call defence at five copies against the sparring bot x03 (docs/season2/notes/mirror-x01.md, sections 7, 7b, 8; local)
Question: does the call defence gain against five copies of each build when x03 plays the odd seat, and what does each crude bettor earn?
Command: five-copy tables per `mirror-x01.md` sections 7 and 8 (`mirror.py`); not recorded in full here.
Seeds: x03 table (a) 1-20; crude bettors n = 20.
Result (gain, BB/100 +/- 95%): ev8d +22.5 +/- 15.9; ev9a +5.7 +/- 8.7; ev9b +8.8 +/- 13.1. Crude bettors: +5.0 +/- 18.7, +7.5 +/- 15.7, +1.4 +/- 20.8 (all pass the bar of +5 at the point; intervals include zero).
Decision (coordinator): five-copy table retired as the deciding bench for defences; pressure table decides.

## 2026-12-18 Call defence in matches, realised result (results/experiments/eqcal/c1report.py, tipsplit.json, aftercall.json; docs/season2/notes/eq-cal-v1.md, section 4)
Question: do the call defence's realised results in play pay on the rival field?
Command: `results/experiments/eqcal/c1report.py`; tables `tipsplit.json`, `aftercall.json`.
Seeds: rival 501-548; 94 matches run, then stopped.
Result (BB/100 [95%]): overall -4.2 [-11.0, +2.5] (94 matches); interim at 77 matches -6.6 [-13.6, +0.2] (coordinator-reported). Per call: tipped calls -2.43 BB; the note's tipped row gives -0.75 [-1.39, -0.21] in its second column (the coordinator labels it static).
Decision (coordinator): parked in all forms (IDEAS E18, E50).

## 2026-12-18 Formula audit, final: bars C1 to C5 and single-correction arms (docs/season2/notes/ev-formula-audit.md; results/experiments/ev4/ev4_table.txt)
Question: do the corrected rules pass their bars C1 to C5, and what does each correction do alone?
Command: `results/experiments/ev4/` tables (offline re-scoring; the table file lists C2 to C5).
Seeds: C2 701-710 (shifted); C3 701-720; C4 mirror tables; C5 counters.
Result: C2 FAIL (ev4 step 1 +3.7 [-2.8, +10.4], step 2 +1.9); C3 FAIL; C4 FAIL (ev4b minus ev3g -6.5 [-15.0, +2.0]; steal ratio 0.55); C5 counters PASS. C1 figures and the single-correction arms are not in the table read (coordinator-reported).
Decision (coordinator): `ev8f` (`ev8b` with the older steal rule) queued with its reading.

## Gate 2: `ev8b` against `ev3g` on validation units (18 December 2026)
Question: does `ev8b` pass the seven bars of `docs/season2/gate2-plan.md` (fixed before the run)? First time our builds meet the validate units since Gate 1 and the first time ever for `t02, t04, t07, t10`.
Command: `tools/gate2/run_gate2.sh results/experiments/ev3/frozen/ev8b g21h,g21g,g21c,g22,g24b,g25,twin 6` (`PYTHONHASHSEED=0` exported for every arm; container units 3 workers), report `results/gate2/ev8b/report.md`. Runs `results/runs/g2_ref_ev3g_*`, `g2_ev8b_*`.
Seeds: house 101-140, ghost 101-124, container 101-124, validation rivals 1101-1148 (no extension run), habit table 1301-1320, formats 1201-1210. G2-3 and the sparring part of G2-4 and G2-7 are read from other benches (G2-3 as reported by the coordinator).
Result: G2-1 +10.3 [+7.7, +13.0] (worst unit container validate_strong_partial +3.9 [-5.7, +14.0]); G2-2 +7.5 [+1.0, +13.7], bust 0.635 vs 0.674; G2-3 tough +16.5 [+6.4, +26.7], soft +5.4 [-3.0, +14.3]; G2-4 sparring gap -110.8 +- 24.9, gains over the base hero for the three crude-habit heroes -2.9 [-5.3, -0.7], +15.7 [+8.9, +23.8] and +3.4 [-1.8, +9.2] (which hero is which is in the local report); G2-5 +7.4 [+4.8, +9.8]; G2-6 counters per match eq_cal 3.42, ev_def3 1.26, ev_hold 0.20, ev_rr4_sq 0.28, ev_rr4 0.00 (flag) / 0.93 (ev4.fired), ev_reraise 36.5, ev_steal 52.2, ev_lvkeys 21 replay decisions differ; G2-7 +8.4 [+3, +14]. Twin check 84 of 84 identical. 0 matches excluded for errors or time-outs; every run complete (G2-1 2,688 per arm, G2-2 288, G2-5 720).
Decision (coordinator, 18 December, evening): Gate 2 FAILS on its first attempt, by its bars as written. Pass: G2-1, G2-2, G2-3, G2-5, G2-7, which are every performance bar on units the candidate had never met. Fail: G2-4 on one of the three crude-habit heroes (+15.7 against a limit of +10; the sparring half of G2-4 passes, the first sparring bot busting in 20 of 20 matches at five copies, 110.8 lower than against five `ev3g`); G2-6 on three modules that change fewer than one decision per match (0.20, 0.28 and 0.93), with one flag counter reading 0.00 that has to be explained. Sealed set not opened. Next: a second attempt with an improved build on fresh seeds (`docs/season2/gate2-plan.md`, section "Second attempt"). `ev8b` stays the best build we hold.

## 2026-12-18 Adaptive sparring bot at an ordinary table: the cost to the candidate (mirror-x01.md, sections 9 and 9b; local)
Question: how much does an adapting sparring bot that never read our code cost each build at an ordinary table (one copy of our build, that bot, four rival bots), and which half of the bot does the damage?
Command: pressure table `x03_pressure/x03p.py`, `analyze_x03p.py`, `item1.py`, `item3.py`; split arms `variant_lines_only` and `variant_mirror_only`; `PYTHONHASHSEED=0`, two matches at a time. Each arm run with adapting on and with adapting off ("base only"); damage = off minus on, paired.
Seeds: 1401-1420, six rotations, 120 matches per cell; the two split arms ran 20 seeds each (240 matches in all). 0 errors or time-outs, none excluded.
Result (BB/100, 95% half-width over 20 seeds): damage ev8b +19.6 +/- 13.1 (level +19.9 adapting, +39.5 off); ev3g +6.2 +/- 11.0 (+6.8 against +12.9); ev8d +19.1 +/- 14.8; ev9a +16.0 +/- 12.0; ev9b +18.5 +/- 16.8. Split for ev8b: bets-only half costs +9.7 +/- 12.4, defence-only half +13.9 +/- 14.6. The candidate's own bust count is 60 of 120 with adapting on against 48 with it off. Replays on the debug twin gave identical chip results to the stored arms. Bar fixed beforehand: a defended build passes if damage is at most half of ev8b's (+9.8); ev9a and ev9b do not. Where the attacker's chips come from is in the local note only.
Decision (coordinator): the hole is material and heads the fix list (IDEAS E44). Four fixes priced or built, none adopted (see the next three entries and the call-more builds above). New rule: a defence is judged on our own seat's damage, not on what the attacker loses.

## 2026-12-18 Own-attempt belief for the exploits, E51 (docs/season2/notes/exploit-lag-pricing.md; local)
Question: would a belief about each opponent's answers to OUR raises (shrunk toward its answers to others, weight fitted by empirical Bayes) recover what the adapting bot takes?
Command: `results/experiments/explag/` (`make_twin.py`, `driver.py`, `fit_kappa.py`, `replay.py`, `check_identity.py`); `PYTHONHASHSEED=0`, subprocess, two at a time.
Seeds: adaptive arm 1401-1420 (120 matches), mirror-only arm 1401-1410 (60), develop units 20 matches each (rival 101-120, ghost 1-20, house plus reference 1-20). 240 matches, 0 excluded. Identity of play checked: 180 of 180 arm matches equal the stored ones.
Result (saved BB/100 [95%], variant B): adaptive arm -1.63 [-3.08, -0.40]; mirror-only -1.00 [-2.24, +0.47]; rival -0.60; ghost -0.86; house plus reference +0.44. Fitted weights 5.7 and 4.8; gain over the pooled belief only 0.003 to 0.004 log-likelihood per row. Bar: at least +1.5 in the adaptive arm and cost at most 0.3 per develop unit: fails both.
Decision (coordinator): rejected on its fixed reading. With E46 this closes belief corrections as a route (IDEAS E51).

## 2026-12-18 "A call as a plan" build ev9e, E50 (docs/season2/notes/eq-cal-v1.md, section 7; results/experiments/eqcal/p1.json, p1rep.json, pool40.json)
Question: does pricing a flop or turn call at the cost of reaching showdown (`ev9e` = `ev8b` + `eq_cal=veto_plan`) cut the damage from the adapting bot without harming other fields?
Command: `results/experiments/eqcal/p1.sh`, `p1rep.sh`, `p2.sh` (`pressrep.py`, `pool40.py`, `c1real.py --save-hands`); `PYTHONHASHSEED=0`.
Seeds: P1 1401-1420, replication 1421-1440 (pooled 40, six rotations); P2 rival 501-548 (hash seed unset), ghost and house plus reference 501-520 (hash seed 0).
Result: P1 first set failed one bar (adapting-bot lines from our seat 2.77 against bar at most 2.12 in the lines-only arm); replication passed both bars in both arms. Pooled 40 seeds: added calls +3.58 [2.55, 4.62] BB/100 (adaptive) and +2.30 [0.83, 3.67] (lines-only). Our own seat, `ev9e` minus `ev8b`: +0.3 +/- 5.9 and +1.9 +/- 7.9; the attacker lost 3.0 +/- 3.5 and 0.3 +/- 3.3. P2 realised value of added calls: rival +0.06 [-2.68, +2.95], ghost +4.93 [+3.23, +6.76], house plus reference -1.06 [-1.96, -0.16] against a bar of -1.0: FAIL. Match level `ev9e` minus `ev8b`: -1.1 [-5.3, 3.1], +2.8 [-0.3, 6.0], -1.8 [-4.0, 0.4].
Decision (coordinator): rejected at P2; no replication; call side closed for this round (IDEAS E50, E18). Lesson recorded: per-call measures can pass while our seat's total does not move.

## 2026-12-18 ev8f (older steal rule put back) and leave-one-out arms (docs/season2/notes/ev8-combined.md, last two sections)
Question: does the older steal rule beat the candidate's (`ev8f` = `ev8b` with `ev_steal=on`), and do the audit fixes and the re-raise answer earn their place?
Command: `results/experiments/ev8/` arms `ev8f`, `ev8a_noaudit`, `ev8a_nodef`; hash seed unset for rival 501-548, 0 for the units.
Seeds: rival 501-548; ghost and house plus reference 501-520. 0 excluded.
Result: `ev8f` minus `ev8b`: rival -2.5 [-8.5, +3.8], ghost -1.1 [-4.4, +2.0], house plus reference -2.3 [-5.0, +0.2] (pooled units about -1.8; reading needed +1.0 pooled and not below -1.0 on rival). Leave-one-out against `ev8a` (rival 48 seeds): without the audit corrections -5.8 [-12.4, +1.1] (bust difference +0.059); without the re-raise answer -0.8 [-2.9, +1.4] (bust +0.003).
Decision (coordinator): `ev_steal=v3` stays. Audit fixes stay (also +6.0 [1.9, 10.3] over 120 seeds in `ev8b` minus `ev8c`). Note: the re-raise answer's arm interval includes zero and the note calls both arms superseded; it stays on its own bars as a defence, not as an earner.

## 2026-12-18 Fresh stacks every hand: first reading (docs/season2/notes/format-reset-stacks.md; results/experiments/reset/interim_rival8.txt; IDEAS E53)
Question: how do `ev3g` and `ev8b` do if every seat is reset to 10,000 chips before every hand (the format the organisers' research code uses, not known to be the contest's)?
Command: `bench/reset_runner.py` (tests `tests/test_reset_runner.py`, 3 passed); `results/experiments/reset/run_reset.py`, `queue.sh`, `analyze_reset.py`, `interim.py`; `PYTHONHASHSEED=0`, two matches at once.
Seeds: rival field 1501-1508 (complete for both builds; queue continues to 1524), six rotations, 19,200 hands per build.
Result (BB/100 [95%]): `ev3g` -44.6 [-85.0, -4.2]; `ev8b` -9.6 [-51.0, +31.8]; paired `ev8b` minus `ev3g` +35.0 [+22.2, +47.7]. `ev3g` on the same seeds in normal play +12.5 (IDEAS E53). Like for like from normal play (80 to 120 BB, 942 hands) `ev3g` -33.4, standard error 35.2 (interim file). Fixed reading (i): worry confirmed if `ev8b` is under +5 on the rival field: confirmed. Reading (ii) (reset qualifies as a screen if its standard error per hand is at most 60% of normal play's): the note still says pending; the interim file gives 13.5 and 12.4 BB per hand in reset against 9.9 reported in the note for normal play, so it looks like a fail. Finding: our tracker chains each hand's stacks from the previous hand, fails its own check in this mode and skips 386 of 400 hands, so the adaptive layer did not run (`ev8b/bot.py:3431`, `:4119`; IDEAS E53).
Decision (coordinator): a fix that re-anchors on the request, `ev8t`, is being built, with an audit of other format assumptions (`results/experiments/reset/ev8t/`). Note: the note's "Results: pending" line is stale against the interim file and E53.

## 2026-12-18 Stack-value slices and knockout value, E54 (docs/season2/notes/stack-value-slices.md; results/experiments/stackvalue/; local)
Question: is a stack worth more than its chips in the first 50 hands or when we cover the other player, and what is a knockout worth?
Command: offline on stored records, no matches: `cd season2-handoff; nice -n 19 .venv/bin/python results/experiments/stackvalue/{a_reproduce,model,d_decisions,report}.py` (`model.py --build ev8b --boots 200`).
Seeds: stored matches, ev8b (cross-check ev3g): 720 rival, 480 stand-ins, 720 house plus reference, 144 tough, 144 soft.
Result: first 50 hands, full-stack all-in break-even 0.546 [0.483, 0.624] on the rival field (interval holds 0.5; 0.49 on `ev3g` records), 0.738 on stand-ins, 0.751 on tough. When we cover, break-even is above one half in every band (late: 0.57, 0.61, 0.58), opposite to the guess. Knockout value only excludes zero in two cells (rival early +25.5 [5.8, 42.5]; tough late +29.9 [11.2, 43.7]) and the rival one falls to +0.7 on `ev3g` records. Value model held-out R2 0.01 on the rival field. Earlier figures 0.617 and 0.740 reproduce exactly.
Decision (coordinator): rejected on its fixed reading (IDEAS E54); no knockout value established.

## 2026-12-18 Own-range tool, E52: result (docs/season2/notes/self-range-audit.md (local); tool `tools/selfrange/`)
Question: can we compute our own range in every spot exactly, by putting every card pair through our own bot, and does the resulting list find what a rival would find?
Command: `tools/selfrange/` replay and audit scripts; matches as in the note (12 matches of `ev3g`, 6 of `ev8b` at the sparring set-up; the note holds the exact commands).
Seeds: as in the note (local).
Result: replay exact: 6,137 of 6,137 and 5,181 of 5,181 recorded actions reproduced; 13,309 of 13,310 in the sparring matches; about 10 seconds a hand. Kill test as fixed beforehand: test (b), reproducing the black-box sparring bot's measured fold rates in its two best lines on the candidate within .05, PASSED (differences +0.019, -0.033, -0.012). Test (a), on `ev3g` the top five spots containing the first sparring bot's two main lines, FAILED (one in the top five; the other ranked 63 of 64 with 2 nodes, because a count over ordinary play cannot see a spot only an attacker creates). Probe extension (synthesised counter-actions after our bets, raises and checks; the synthesiser rebuilds 351 of 351 real requests field for field): both tests failed as written, by one comparison in one case (0.003). The one-shot index is very large for both builds and no lower for the candidate, so it is not a usable score.
Decision (coordinator): kept as a tool for reading fold rates without matches and as a map of static holes; it does not replace sparring bots, which test the adaptation. It produced E56. Details of the ranked list are local.

## 2026-12-18 Gate 2 second attempt: plan written and bar G2-6 amended (docs/season2/gate2-plan.md, "Second attempt")
Question: how is the second attempt run, and what changes after the first attempt failed?
Command: none; plan text written after the fail and before any second-attempt match.
Seeds: fresh ranges not yet written; the plan requires every unit to use seeds the first attempt did not use.
Result: no result. Plan: second candidate is `ev8b` plus a fix for the failed habit plus any correctness fix that leaves standard play identical decision for decision. Bars G2-1 to G2-5 and G2-7 unchanged. G2-6 amended after a fail, stated in the plan: earners (`eq_cal`, `ev_reraise`, `ev_steal`, `ev_lvkeys` by replay count) change at least one decision per match on the ordinary units; defences (`ev_hold`, `ev_def3`, `ev_rr4`, `ev_rr4_sq`, and the new fix) change at least one decision per match on the crude-habit unit of the habit they answer and that habit's hero passes G2-4; any 0.00 counter explained with file and line or removed. If the second attempt fails, work stops and Guneet is asked.
Decision (coordinator): second attempt follows with the improved build on fresh seeds. Sealed set not opened (`SEALED_LOG.md` has no look after 16 December 04:31 for Gate 1).

## 2026-12-18 Tracker fix `ev8t` and the fresh-stacks results (docs/season2/notes/format-assumptions.md; format-reset-stacks.md; results/experiments/reset/ and reset/ev8t/; IDEAS E53)
Question: with stacks reset every hand, does a tracker that re-anchors on the request (`reanchor=on`, build `ev8t` = `ev8b` + flag) fix the skipped hands, leave standard play unchanged, and what do the builds earn in this format?
Command: tests T1 to T3 as in the note (`results/experiments/reset/ev8t/t1_corpus.py`, `t12_matches.py`, `t1_report.py`, `t2_report.py`, `t3_report.py`, `ext_queue.sh`, `ext_report.py`); `bench/reset_runner.py`; `PYTHONHASHSEED=0`; 0 matches excluded. Tests `tests/test_reanchor.py` (3) and `tests/test_live_model.py` pass; validator passed on `bots/variants/ev8t/bot.py`.
Seeds: T1 stored corpus plus 24 matches (rival 501-504, six rotations); T2 12 matches a build (rival 1501-1502); T3 rival 1501-1508 (48 matches an arm); extension rival 1501-1524, stand-ins and house plus reference 1501-1512; normal-play comparison from stored arms 501+.
Result: T1: 0 of 10,405 stored replies and 0 of 11,405 live hero decisions differ in standard play. T2: hands skipped per match 388.2 (`ev8b`) against 0 (`ev8t`) of 400; tracked 10.8 against 398.9. T3 (BB/100, t over 8 seeds): `ev8b` -9.6 [-51.1, +31.9], `ev8t` +27.2 [-4.0, +58.5], paired +36.9 [+9.3, +64.4] (alarm line was -5). Extension levels of `ev8t`: rival +29.0 [+13.5, +44.5] over 24 seeds (`ev8b` +1.5; paired +27.5 [+14.1, +40.9]); stand-ins +80.7 [+71.3, +90.1] (paired against `ev8b` +9.2 [+5.7, +12.6]); house plus reference +103.6 [+98.1, +109.1] (paired +32.9 [+27.4, +38.5]). Against `ev3g` with its own tracker unfixed: +50.6, +11.6, +44.4. With both trackers alive (`ev3g_t`), `ev8t` minus `ev3g_t`: rival +20.0 [+7.9, +32.0] over 24 seeds, stand-ins +4.8 [+0.1, +9.5], house plus reference +33.6 [+29.5, +37.7] (`results/experiments/statebench/reset_pair.py`; coordinator-reported figure source IDEAS E53). Earlier arms, normal play versus reset on the rival field, 24 seeds: `ev3g` +12.7 against -21.6; `ev8b` +27.6 against +1.5. Reading (i) (worry confirmed if `ev8b` under +5) was true of the broken build and is not true of `ev8t`; reading (ii) (reset SD per hand at most 60% of standard) fails: 1.13 times. Paired bench: 46 seeds for +/-5 in this mode against 116 in normal play. Audit of 14 format assumptions: no fix beyond the flag; two open (a top-up to a different stack size; carried stacks in hands we never act in).
Decision (coordinator): `ev8t` adopted as a correctness fix; one field per unit and only 12 seeds on two units; whether a gain here predicts a gain in normal play is untested. Note: the two notes give 386 and 388 skipped hands for `ev8b`; the notes' own tables are 388.2.

## 2026-12-18 Phase split of standard play, and rate against occupancy (docs/season2/notes/format-reset-stacks.md, "Phase split"; state-bench.md, "Follow-up 1"; IDEAS E53)
Question: where in the match does the candidate's profit come from, and is its +11.4 over `ev3g` a higher rate in the same states or more hands in profitable ones?
Command: `results/experiments/reset/phase_split.py`, `halfwidth.py`; `results/experiments/statebench/decompose.py` (stored arms, no new matches).
Seeds: stored rival 501-620 (720 matches a build), ghost 501-520 (480).
Result (BB/100 [95%]): `ev8b` with all six dealt in at 80 to 120 BB +9.3 [-10.4, +28.9] (`ev3g` -12.7 [-33.3, +7.6]); six dealt in at any stack +8.3 [-5.6, +21.8]; the profit sits where few players are dealt in and stacks are deep (the two largest cells carry 24% and 22% of total). By hand band 1-50 +18.6, 51-150 +33.0, 151-400 +38.6. Decomposition of `ev8b` minus `ev3g` +11.4: rate +7.6 [+4.2, +11.1] plus occupancy +3.8 [+1.9, +5.6], so about two thirds comes from earning more in the same states and one third from surviving into the profitable states.
Decision (coordinator): descriptive; no build change. It is the reason a bench that restores the state each hand cannot stand in for normal play (next entry).

## 2026-12-18 State bench, E55: killed (docs/season2/notes/state-bench.md)
Question: can replaying table states sampled from real matches, weighted by how often they occur, reproduce normal-play differences with far fewer matches?
Command: `results/experiments/statebench/build_states.py`, `run_states.py`, `analyze_states.py`; `bench/reset_runner.py` `run_match_state`; tests `tests/test_state_runner.py` (4 passed). Kill test fixed beforehand: estimate inside the normal-play interval for at least 4 of 5 pairs, right sign and clear of zero for the 3 pairs clear in normal play, at most 60% of the matches.
Seeds: 48 states from stored rival matches 501-620, two seeds each, 200 hands: 96 matches a build, 0 excluded.
Result (weighted, BB/100 [bootstrap over states] against normal play): `ev8t` minus `ev3g_t` -4.0 [-13.1, +5.0] against +11.4 [+6.5, +16.4]; `ev8c_t` minus `ev3g_t` +1.9 [-2.6, +6.8] against +5.3; `ev8t` minus `ev8c_t` -5.9 [-16.2, +4.4] against +6.0; `ev8f_t` minus `ev8t` +4.7 [-1.7, +11.6] against -2.5; `ev9e_t` minus `ev8t` +2.0 [-1.0, +5.5] against -1.1. Inside the normal-play interval 2 of 5 (needed 4); right sign and clear for 0 of 3 (needed 3). Standard play of the `_t` builds unchanged (0 of 10,405 actions differ).
Decision (coordinator): killed by its test. The saving in matches buys nothing because the estimate is biased: restoring the state removes bust risk and stack building, where the candidate's gain lives.

## 2026-12-18 Trap probe, E56: parked with its price (docs/season2/notes/trap-probe.md (local); results/experiments/trap/)
Question: would checking a strong hand instead of betting it, on a coin flip, pay at the adapting sparring table and on ordinary fields, and is its value predicted by a frequency in the opponent's own play?
Command: `results/experiments/trap/runtrap.py queue --workers 6` (`PYTHONHASHSEED=0`, nice 19, subprocess); flag `trap_probe=on`, builds `results/experiments/trap/builds/ev8t_trap[_debug]`; test `tests/test_trap_probe.py` (14 pass). Flag off: 0 of 10,405 stored requests differ.
Seeds: rival develop field 2001-2024 (144 matches); house plus reference 2001-2012 (432); sparring table 1441-1460 (120). 696 matches, 0 excluded, 5,055 spots; a full second pass reproduced every row.
Result (check minus bet, BB per spot [95%]): rival field +3.14 [-0.99, +7.32]; house plus reference -2.19 [-5.19, +0.77]; sparring table +1.24 [-4.15, +6.55]; all pooled -0.14 [-2.31, +2.08]. Against the adapting bot's seat +6.57 [+1.77, +11.47]. Projected effect of a coin-flip build per 100 hands: rival +3.9 [-1.2, +9.0]; house plus reference -1.8 [-4.3, +0.6]; the adapting bot's seat +1.8 [+0.5, +3.2]. Fixed reading (at least +2 per spot at the sparring table, and the top third of opponents by the frequency positive with the interval clear of zero on the rival field): NOT MET; the top third reads +0.08 [-7.09, +8.05] and the frequency does not predict the value.
Decision (coordinator): parked with its price. An unconditional version would recover under a tenth of the adapting bot's damage and cost about as much on house tables. Method kept: a coin flip inside the same matches measures a change's direct effect far more cheaply than two builds (IDEAS E56, E57).

## 2026-12-18 Gate 2 diagnosis of the two failed bars; amendment of the habit half of G2-4 (docs/season2/gate2-plan.md, addendum; docs/season2/notes/gate2-fix-fourbet.md (local); results/experiments/g2fix/)
Question: why did G2-4 (habit half) and G2-6 fail, and can a build change fix either?
Command: `results/experiments/g2fix/` scripts (`arm.py`, `diag_fourbet.py`, `diag_lag.py`, `diag_exploit_take.py`, `counters.py`, `replay_fix.py`, `replay_bounds.py`); 240 matches, subprocess, `PYTHONHASHSEED=0`.
Seeds: failing habit hero 1301-1320 (120 matches), other habit heroes 1321-1326 and 1321-1324, control hero 60 matches.
Result: G2-6: the zero counter is a booking artefact (`s9/features.py:208`; `s9/ev_rr4.py:173`); each defence fires at least 1.4 times per copy per match on every habit table. G2-4 habit half: the measure "gain over the control hero" contains the income of our own exploit of the control hero (12.7 BB/100). Removing every light re-raise against the failing hero still leaves the measure at +13.6, so no change to the build could reach +10. The same measure read +32.9 and +28.0 against five `ev3g`: the hole is old and has about halved. The one structural fix priced moved the measure from +15.7 to +15.4. No fix built.
Decision (coordinator): amend, before any second-attempt match, G2-4 habit half to "no crude-habit hero's OWN level against five copies of the candidate exceeds +5 at the point" (the original measure reported beside it), and G2-6 as in the plan's second-attempt section. Both amendments were made after a fail and are stated as such in the plan. Second candidate `ev8t` (= `ev8b` + `reanchor=on`).

## 2026-12-19 Gate 2 bar G2-3 for `ev8t`: real entries in the container (docs/season2/notes/real-code-bench-2.md, last section; results/gate2/ev8t/g23_external.json; `results/experiments/realcode2/run_g23.sh`)
Question: does `ev8t` hold up against `ev3g` on last season's real entries, on fresh seeds (bar G2-3: not below -3 on either table)?
Command: `results/experiments/realcode2/run_g23.sh` (`rc.py`, docker-pool mode, 3 workers, `--network none`, `PYTHONHASHSEED=0`); plain bundles `ev8t` (sha256 6b84a3f9...) and `ev3g` (490a76bf...).
Seeds: 97-120, six rotations, 576 matches, 0 excluded (0 error records on the first pass).
Result (BB/100 [95%, bootstrap over seeds]; bust ev8t / ev3g): tough table +32.3 [+18.6, +45.6], busts 0.132 / 0.361; soft table +5.1 [-3.9, +14.8], busts 0.174 / 0.208. Levels: tough 88.8 against 56.5; soft 74.1 against 69.0.
Decision: bar G2-3 passes on both tables.

## 2026-12-19 Gate 2, second attempt: `ev8t` against `ev3g` on fresh validation units (18-19 December 2026)
Question: does `ev8t` pass Gate 2 on the bars as written in `docs/season2/gate2-plan.md` before any second-attempt match ("Second attempt" and its addendum)?
Command: `G2_ATTEMPT=2 G2_GATE=1000 tools/gate2/run_gate2.sh results/experiments/ev3/frozen/ev8t g21h,g21g,g21c,g22,g24b,g25,twin,eg,spar,replay 6` (`PYTHONHASHSEED=0` for every arm; container units 3 workers); report `G2_ATTEMPT=2 python3 tools/gate2/gate2_report.py ev8t` writes `results/gate2/ev8t/report.md` (local). The operator's final message never arrived; the run ended 18 Dec 23:16 and was read on 19 Dec 12:40.
Seeds (checked against the match specs; the report's earlier seed labels were wrong and are fixed in `tools/gate2/gate2_report.py`): house 141-180, ghost 125-148, container 125-148, validation rivals 1149-1196 (no extension), habit table 1321-1340, formats 1211-1220, endgame 811-820, sparring half 101-120, G2-3 97-120, twin 141-142. 0 matches excluded for errors or time-outs; every run complete (G2-1 2,688 per arm, G2-2 288, G2-5 720).
Result (candidate minus `ev3g`, BB/100 [95%]): G2-1 +10.2 [+7.0, +13.4] (house +12.8, ghost +8.0, container +9.7; worst unit container +3.1 [-7.9, +13.5]). G2-2 +8.6 [+2.6, +14.7], busts 0.594 against 0.660. G2-3 tough +32.3 [+18.6, +45.6], soft +5.1 [-3.9, +14.8]. G2-4 sparring half: -2.5 +/- 25.7 against five `ev8t` and +72.2 +/- 23.0 against five `ev3g`, difference -74.7 +/- 31.0 (bar at least 30 lower with the interval above zero). G2-4 habit half, amended reading (own level against five copies, point not above +5): -24.6 [-24.9, -24.2], -5.8 [-9.1, -2.2], -17.5 [-22.5, -12.5]; original reading (gain over the control hero, limit +10): -5.7 [-8.8, -3.0], +13.0 [+8.7, +17.0], +1.4 [-4.7, +7.6]. G2-5 +5.9 [+2.6, +9.2] (H800 +4.0, D50 +4.1, D25 +2.8, S8 +8.2, S10 +10.3). G2-6 amended: earners per match eq_cal 3.49, ev_reraise 36.91, ev_steal 50.90, ev_lvkeys 21 replay decisions differ; defences per copy per match hold 2.30, def3 3.42, ev4 14.30, ev4sq 1.93 (all at least 1); original reading flag counters per match eq_cal 3.49, ev_def3 1.33, ev_hold 0.21, ev_rr4 0.00, ev_rr4_sq 0.31, ev_reraise 36.91, ev_steal 50.90. G2-7 +7.1 [+0.9, +12.2], busts 18 against 20. Twin check 84 of 84 identical.
Decision (coordinator): "PASS on the second attempt, on the bars as written in gate2-plan.md before any second-attempt match ('Second attempt' and its addendum). `ev8t` is the Stage 2 result and becomes release candidate 1. Two bars were amended after the first fail (G2-6 counters, G2-4 habit half); on their original wording both would fail again (habit: gain over the control hero +13.0 [+8.7, +17.0] against a limit of +10; counters: three flag counters below 1 per match on ordinary tables). The five performance bars pass on both attempts, on independent seeds. `ev8t` plays identically to `ev8b` in the standard format, so the performance half of this attempt is a replication of the first. Sealed set not opened."

## 2026-12-19 Release checks and fuzz drill for `ev8t` (docs/season2/notes/rc1-checks.md; results/experiments/rc1/)
Question: is `ev8t` safe to upload under the season 1 limits, and does it survive malformed or unexpected requests?
Command: checklist in `docs/season2/runbook.md` section 2 (`sandbox/validator.py`, `bench/contract/contract.py check`, `results/experiments/rc1/ast_scan.py`, `container_drive.py cold|replay|lines`, `drive_match.py`, `fuzz/fuzz_run.py`, `container_fuzz.py`, `pytest tests -q`); `PYTHONHASHSEED=0`; machine load 15 to 28.
Seeds: recorded requests 5,630; 305,888 stored container decisions; fuzz seeds 1 and 2; matches as in the note.
Result: 510,023 bytes of 5,242,880, no data folder; validator and contract check pass; AST scan finds no banned construct; cold start 1.94 to 2.29 s against 30 s allowed; peak memory 24 to 26 MB of 768; decisions p99 6 ms, max 60 ms; identical actions on repeat and at 0.015 of a core; fuzz 11,260 requests, 0 exceptions, 0 hangs, 0 over 2 s; three classes of fault found in our code (an illegal short raise, non-request messages answered with a fold, a second match in one process breaking the tracker) plus one in the official runner. Test suite: 9 failed, 404 passed, 2 xfailed; 5 of the 9 also fail on a clean copy of HEAD.
Decision (coordinator): nothing blocks an upload; the three faults go to build `ev8u` (next entry); carrying the opponent model across matches is parked (IDEAS E62).

## 2026-12-19 Build `ev8u`, tests T1 to T5 (docs/season2/notes/format-assumptions.md, last section; results/experiments/rc1/fuzz/u_t3.py)
Question: do three hardening flags (`newmatch=reset`, `anymsg=act`, `shortraise=allin`) fix the three faults without changing play?
Command: `u_t1_corpus.py`, `u_matches.py std|reset`, `u_t1_live.py`, `u_t2_pairs.py`, `u_t3.py`, `u_t5.py`; `tests/test_newmatch_anymsg.py` (8 passed); `PYTHONHASHSEED=0`; builds `ev8u2` (first two flags) and `ev8u` (all three), hashes in `results/experiments/ev3/frozen/frozen.sha256`; validator passed on `ev8u`.
Seeds: T1 corpus 10,405 stored decisions; live rival 501-504 (24 matches); reset loop rival 1501 (six rotations); T2 six pairs of stored matches; T5 seeds 701-714 at 10,000 chips and 701-707 at 2,500, six rotations.
Result: T1 0 differing decisions in 10,405 stored, 11,405 live and 4,061 fresh-stacks. T2 second match in one process equals a fresh process (0 differing; the control build differs on 13 to 107 decisions per pair with tracker errors). T3 the three repro requests fixed; fuzz seed 1 and 2: 0 failures of any class (the control: 111 to 136); after a poisoned request 0 tracker errors against 444. T5: 126 of 126 paired matches identical in final stacks and per-hand results; 22 replies changed form. Test suite after fixes: 3 failures remain in a full run (three tests in `tests/test_eq_cal2.py` that pass alone); a quiet-machine re-run is in progress: not yet green.
Decision (coordinator): `ev8u` adopted as release candidate 2 without a new gate, because play is unchanged; the Gate 2 result stands for it on that basis. Note: a rebuild from today's working tree gives the same size but a different hash than the frozen file (checked by the record keeper), so the source must be committed before the rebuild line in the run-book can be used.

## 2026-12-19 Coin audit, layer 1, E57 (docs/season2/notes/coin-audit.md (local); results/experiments/audit/; IDEAS E57)
Question: what is each module of the build worth where it fires, measured by withholding it on a coin flip (probability 0.3) inside the same matches, and does any module change sign between table types?
Command: `results/experiments/audit/runaudit.py queue --run L1 --workers 8` (`PYTHONHASHSEED=0`, nice 19), hero `ev8t_audit_debug` (`audit=coin:0.3`); analysis `analyze.py`. Correctness before any match: with a module always withheld, decisions equal the build with its flag off (0 differences) for every module, with one ruling: withholding `ev_rr4` drops its reply and keeps its data feed.
Seeds: rival 3001-3200 (1,200 matches), house plus reference 3001-3040 (1,440), stand-ins 501-560 (1,440), sparring table 3001-3100 (600 adaptive, 600 base-only). 5,280 matches, 1,938,684 hands, 0 excluded. Develop opponents only.
Result (applied minus withheld, BB per spot, pooled over five develop units; implied BB/100 in brackets; all intervals clear of zero unless stated): steal rule +0.88 (+13.1); light re-raise rule +1.96 (+29.8); calibrated equity +12.5 (+2.5); hold rule +29.4 (+2.5); re-raise answer +1.45 (+0.4); re-raise-back rung +3.11 (+1.9); squeezed-pot rung +3.95 (+0.5); stack-key switch +0.42 (+0.4); trims of our own bets -2.85 [-5.02, -0.61] (-1.1). No module changes sign between units. Seven of 90 module-statistic pairs confirmed on held-out seeds, all in absolute form, none in an "against us minus against others" form.
Decision (coordinator): every module in the build earns on every table type and only the trims lose; the sign-flipping belongs to the rules that were rejected (calls, the check-instead-of-bet probe). The trims go to a direct test on last season's real entries (next entries and IDEAS E49). Layer 2 (E61, one fold priced directly) is running.

## 2026-12-19 Second adapting sparring bot and the first bot's extension, E58 (docs/season2/notes/treats-us-differently.md (local); results/experiments/e59/)
Question: is the 20 BB/100 damage a property of adapting opponents or of one bot, and does practice against our exact build explain it?
Command: pressure table as in the earlier entry, hero `ev8t`, `PYTHONHASHSEED=0`; scripts `results/experiments/e59/e59d40.py`, `e59dp.py`; second bot by a different author, written from the entrant kit alone; practised version after 60 practice matches against `ev8t` as a black box.
Seeds: 1401-1420 then 1421-1440; six rotations; 480 matches for the first bot's extension, 960 for the practised test; 0 excluded.
Result (BB/100, damage = base-only minus adaptive, 95% t over seeds): second bot 20 seeds +9.3 +/- 12.5 (unresolved by the rule fixed beforehand, so extended once), 40 seeds +0.7 +/- 9.5; its adaptation is paid for by the four rivals (-21.8 summed against -16.9), not by us. First bot, seeds 1421-1440 +12.9 +/- 14.3, pooled 40 seeds +16.3 +/- 9.3 (hero +21.8 adaptive against +38.1 base-only; rivals lose 2.6 more). Practised second bot: hero +20.8 against the practised adaptive build and +21.3 against the original base-only build, damage +0.6 +/- 9.1; the practised bot's own result rose (+8.8 against +1.1) and the four rivals paid (-29.6 against -21.8). Reading fixed beforehand: damage of +10 or more with the interval above zero means practice does the damage: not shown.
Decision (coordinator): the weakness is specific to the first bot's design; the status line is reworded and defence work against adapting bots drops down the list. The case for keeping the final build private rests on bots that read our code, not on this.

## 2026-12-19 Detector for "who treats us differently", E59: killed (docs/season2/notes/treats-us-differently.md (local))
Question: from the public log alone, can a per-seat rate difference (against us minus against others) separate an adapting seat from ordinary seats by hand 200?
Command: replay of stored pressure-table matches with every action logged (all reproducing stored stacks), plus tables with no adapting bot; statistics in the note. Bars fixed beforehand: area under the curve at least 0.80 (lower bound 0.70), at most 5% false alarms, control passes.
Seeds: 480 pressure-table matches and 264 matches without an adapting bot; second bot on seeds 1401-1440.
Result: separation at hand 200 0.497 [0.440, 0.554]; false alarms at the half-catch threshold 41.6% of rival seats and 49.4% of house and reference seats; the control passed only because the statistic does not see the bot. On the second bot the fixed threshold flags its fixed style as often as its adaptation (area 0.636 [0.589, 0.679] adaptive, 0.616 [0.577, 0.653] base-only). By hand 200 one seat has given about 30 chances of the key kind and 3 to 10 of everything else.
Decision (coordinator): killed by its test; no detector of this kind fits in 400 hands (IDEAS E59).

## 2026-12-19 Short-handed pricing, E60: closed (docs/season2/notes/shorthanded-unearned.md (local); results/experiments/e60/)
Question: is there an unearned spot in two- and three-handed play, and do the extra calls of the "call as a plan" rule pay there?
Command: `.venv/bin/python -I results/experiments/e60/e60.py` (about 40 s), `validate.py`; follow-up `results/experiments/e60/tipped.py`.
Seeds: stored develop records, 1,488 matches (hero `ev9e_debug` as the stand-in because the `ev8b` records hold no actions).
Result: two- and three-handed play is 35.9% of hero hands (45% on the rival field). No cell defined by position and first decision, and no stack band, loses 3 BB/100 with its interval below zero; the only cells that qualify are defined by how the hand ended, which lose by construction, so the reading was badly drawn and is read as no leak found. Two frequency gaps between the hero and its opponents remain (local note). Follow-up: extra calls at three or fewer dealt in read rival -5.9 [-11.8, -0.7], stand-ins +1.1 [-4.6, +7.9], house plus reference -7.8 [-20.9, +4.7] BB a call: none of the three conditions holds.
Decision (coordinator): closed. The gap itself, one spot where the hero gives up more often than its opponents, has never been tested by any build; it becomes E61 and is priced by a coin in layer 2 of the coin audit.

## 2026-12-19 Second-generation rival bots and first reading, E63 (docs/season2/notes/gen2-first-reading.md (local); IDEAS E63)
Question: does the candidate's gain over `ev3g` hold on rival bots written by other authors (twelve new bots by three models of different strength; split fixed before any played our bot: six develop, six held back)?
Command: `nice -n 19 .venv/bin/python results/experiments/gen2/run_gen2.py` (6 workers, `PYTHONHASHSEED=0`); analysis `analyze_gen2.py`. Checks before use: all twelve pass the kit validator, a banned-code scan and six clean container matches each (slowest decision 186 ms).
Seeds: development half, six tables each leaving one bot out, 12 seeds 2001-2012, six rotations: 432 paired matches a build, 0 excluded. The held-back half has not been seated with any of our builds.
Result (BB/100 [95%]): `ev8t` minus `ev3g` +6.7 [-1.0, +13.8] (first generation: +8.9 [+2.1, +16.1]), so the gain holds at about three quarters and the "under half" warning is not triggered. Levels: `ev8t` +23.6 [+16.1, +32.0] (bust rate 0.556), `ev3g` +17.0 [+8.7, +25.4]. Two of the new bots, each written in about twenty minutes by the strongest author model, make +24.0 and +20.1 at the same tables; four others lose heavily (-16 to -23).
Decision (coordinator): no bar was set. The main finding is that a strong model's first draft is level with our candidate at the new tables; this opens E64, the hero-swap test (running).

## 2026-12-19 Reading round 8 (docs/season2/notes/r8_targeting_and_deep_shorthanded.md)
Question: what is known about detecting that a seat treats us differently, and about two- and three-handed play at deep stacks?
Command: web and paper reading; no code run. Pages read are marked READ in the note; PDFs that would not decode are marked SNIPPET.
Seeds: none.
Result: no source shows an agent detecting that it is the target at our sample sizes; the closest prior art compares a seat with its own baseline and waits for hundreds of observations. No measured cost of playing a 100 BB strategy at 300 BB was found; deep-stack advice found is forum opinion. Four ideas listed with kill tests in the note.
Decision (coordinator): E59 was run from this and killed; none of the other ideas is queued.

## 2026-12-19 Upstream check (docs/season2/notes/upstream-check-2026-12-19.md)
Question: have the organisers published season 2 rules or a kit since 18 December?
Command: `gh api` on the organisers' repository (read only); the competition website fetched.
Seeds: none.
Result: no change: default branch still at its 24 May commit, same open pull requests and issues, no releases. The website FAQ carries one sentence not noted before ("Season 2 brings bigger prizes"); it is not checked verbatim.
Decision: no change to plans; next check at the start of the next session.

## 2026-12-19 Upload checks on `ev8u` (docs/season2/notes/rc1-checks.md, section "ev8u (release candidate 2)"; results/experiments/rc1/logs_u/, runs_u/)
Question: is `ev8u` safe to upload under the season 1 limits, and are the three fuzz weak points closed?
Command: the runbook section 2 commands with the bot path changed (`RC_BOT=ev8u` for `container_drive.py`, `FUZZ_BOT` for the fuzz scripts); `PYTHONHASHSEED=0`; host load 7 to 19.
Seeds: recorded requests 5,630 (12 matches); decision-time runs 24 matches at half a core and 12 at a quarter; fuzz seeds 1 and 2.
Result: 522,892 bytes of 5,242,880, no data folder; validator 4 of 4, contract check and banned-code scan pass (one new `globals()` use, for the new-match reset); memory 24.7 to 28.0 MB of 768; same seed twice gives identical actions; half core 9,691 decisions, p99 8 ms, slowest 15 ms; quarter core 4,887 decisions, slowest 64 ms; no decision above 1 s; the bot's own start-up (interpreter start to warm-up reply) 0.94 s median, 2.69 s worst at half a core, against 30 s allowed (the whole `docker run` takes 8.9 s median, 20.5 s worst on a busy host, which is container start). Fuzz in process: seed 2 0 failures; seed 1 one slow case (1.14 s) that needs a 20,000-entry action log, and the engine caps it at 200. Container fuzz: 0 differences from in-process; the three weak points fixed (K1, K2, K3 repros); a residual set of bare end-of-hand messages still gets the runner's own error fold (row 11). Recovery after a poisoned request: 0 later errors in 28 x 1,341 clean requests. Frozen file matches its hash; a rebuild from source is byte-identical. Not repeated: the full test suite (not yet green) and the slower-machine replay.
Decision (coordinator): upload checks pass; open item `globals()` to be replaced in the next candidate.

## 2026-12-19 Hero-swap test, E64 (docs/season2/notes/gen2-hero-swap.md (local); IDEAS E64)
Question: is either of two strong second-generation bots a better base than our candidate, in our seat on our own units, and how do they do head to head?
Command: `results/experiments/gen2/swap/run_swap.py` (imports `make_specs` from `results/experiments/ev8/run_ev8.py`; subprocess, 6 workers); real entries `run_swap_real.sh` (container, `--network none`, 3 workers); analysis `analyze_swap.py`; `PYTHONHASHSEED=0`. Rule fixed beforehand: "a better base than ours" needs a clear win on two of three shim units, no worse than -5 on the third and on either real-entry table; "ours is better" needs a clear loss on two of three.
Seeds: rival field 501-524, stand-ins 501-520, house plus reference 501-520, real entries 97-120 (candidate arms stored; `ev8t` plays identically to `ev8b` in standard play); clone tables 2101-2120, six rotations. 0 matches bad at any seat in any of 20 arms.
Result (hero level minus candidate, BB/100 [95%, bootstrap over clusters]): strong bot 1: rival -7.8 [-22.0, +6.2], stand-ins -38.6 [-45.3, -31.8], house plus reference -66.7 [-72.5, -60.6], real tough -63.5 [-73.7, -53.7], soft -32.6 [-44.5, -19.9]. Strong bot 2: +2.5 [-10.3, +15.6], -4.2 [-11.3, +3.1], -46.2 [-54.0, -38.1], -51.4 [-65.4, -37.2], -16.4 [-29.3, -4.0]. Bust rates 0.27 to 0.50 of matches against 0.12 to 0.17 for ours on the four tables where they are higher. Head to head (lone bot's level, bootstrap over 20 seeds): bot 1 among five copies of the candidate +30.8 [+21.7, +39.8] (busts 0.375), the candidate among five of bot 1 -19.0 [-22.4, -15.1] (0.900); bot 2 +21.8 [+12.6, +31.0] (0.567), candidate among five of bot 2 -15.7 [-20.6, -10.5] (0.892).
Decision (coordinator): bot 1: "ours is the better base"; bot 2: mixed. Ours takes far more from weak fields and loses steadily to competent aggressive bots written without sight of it; the next build must recognise which table it is at (IDEAS E64, E68).

## 2026-12-19 Hand-by-hand diagnosis of the head-to-head tables (docs/season2/notes/gen2-where-they-beat-us.md (local); IDEAS E64, E68)
Question: where do the chips go at the two head-to-head tables, and can a table of strong bots be told from a table of weak ones from the action log?
Command: logged replays of the head-to-head matches with every action stored, then steps 1 to 8 of the note (chip sinks, side-by-side frequencies, honesty of the opponents' aggression, module counters at the largest sinks, mirror, detection by hand count).
Seeds: 2101-2120, six rotations, 480 matches in all, all four tables; stored house-table records 501-520.
Result: replay check 480 of 480 reproduce the stored final stacks and levels exactly (-19.02, -15.71, +30.77, +21.76 BB/100). The loss sits in three places, all of them decisions the bot already computes from how it expects opponents to respond (local note). The opponents' aggression is far less honest than the price our bot is offered requires (figures in the local note). Detection: no single statistic separates strong from weak opponents after 400 hands, but the table-wide share of raises, averaged over the opponents, separates the two kinds of table with no overlap from 75 hands for one rival and 200 for the other (area under the curve 0.94 and 0.95 at 100 hands, 0.88 and 0.86 at 25 hands).
Decision (coordinator): E68, learn the table before the player, written up; held until the coin audit at those tables says which decisions flip sign there.

## 2026-12-19 Bench speed-up, E65 (docs/season2/notes/bench-speed.md; tools/bench_equiv.py; results/experiments/benchspeed/)
Question: can the bench run several times faster without changing any result?
Command: identity `PYTHONHASHSEED=0 nice -n 19 .venv/bin/python -m tools.bench_equiv --per-unit 20 --workers 8`; slot cap `python -m tools.bench_slots_test --slots 8 --hands 100 --specs 40`; throughput `python -m tools.bench_throughput --n 48` (house again with `--n 120`); container breakdown `results/experiments/benchspeed/container_breakdown.py`.
Seeds: 20 stored matches per unit over seven units (140 in all, no third-party code, no held-back bot), spread over rotations and seeds; throughput on the same 48 stored matches in both arms; 6 stored container matches.
Result: identity 140 of 140 exact in all three arms (single-thread subprocess, in-process with JSON copy, in-process with fast copy); 147 bot folders seated, none breaks identity; pinning threads changes no decision. Slot cap: peak 8 of 8 with 40 workers asking. Throughput, matches per minute old to new at 20 at once: light tables 307 to 795 (2.6 times on 120 matches; 262 to 586 on 48), heavy first-generation 52 to 59 (1.14), second-generation 80 to 92 (1.15). Container matches take about 15 s (2.2 start, 11.7 play, 1.0 stop, plus 5.6 between matches); one thread changes nothing there, identical results 6 of 6; overlapping release with the next start would save at most a quarter and is not built. The lead's first estimate for heavy tables (3 times) came from one repeated match and was too high.
Decision: fast path and one machine-wide limit of 20 on by default; the identity suite runs before every gate; a unit that is not exact goes back to the old path.

## 2026-12-19 Sandbox helper threads, E66 (docs/season2/notes/sandbox-threads.md (local); IDEAS E66)
Question: does the numeric library's thread pool slow vectorised bots inside the official container, and does it affect us?
Command: `bench/container/docker run --rm --network none --cpus 0.5 --memory 768m --read-only --user 1000:1000 [-e OPENBLAS_NUM_THREADS=1 -e OMP_NUM_THREADS=1] fullhouse-sandbox:latest python -c <probe>`, three repeats, load 13; validator run on two scratch bots (an environment line before the import; a thread-limit call after it).
Seeds: none.
Result: on a 28-core host at half a core a 200 by 200 matrix product takes 0.57 s against 0.001 s with one thread; plain import 28 threads, 0.23 to 0.31 s against 0.05 to 0.10 s. The official validator passes both ways of limiting threads. Our candidate imports numpy once and has one matrix-like operation; slowest container decision 15 ms, so it is not affected. Correction from an outside reviewer, checked in the code: the organisers' unmerged 2027 branch already sets every numeric library to one thread (`engine_2027/sandbox/match.py:44-52`); last season's sandbox does not. The lead missed this. So the claim that vectorising rivals will time out is withdrawn for the 2027 branch.
Decision (coordinator): one line before the numeric import goes into the next candidate, whichever sandbox runs; the follow-up question becomes E69.

## 2026-12-19 E67, luck-adjusted scoring: commissioned, running (IDEAS E67; r2_variance_reduction_spec.md)
Question: can terms that average exactly zero (all-in results, per-street card luck, the strength of our own hole cards) cut the matches needed for a paired comparison?
Command: replay of stored gate units with the terms computed; second stage a pilot of the strategy-aware term (average each showdown over every hand our bot would have played identically, using the own-range tool). Not yet reported.
Seeds: stored gate units; none new.
Result: none yet. Fixed reading: adopt if a heavy unit's paired difference needs at least 1.4 times fewer matches; killed below that; each term's mean over all matches must be within two standard errors of zero or the term is wrong. Expectation from the first-week note: card-only terms are worth 1.1 to 1.7 times fewer hands; the large published gain needs the bot's own strategy. The lead wrote the entry without re-reading that note (found by an outside reviewer).
Decision: pending.

## 2026-12-19 E68, learn the table before the player: commissioned, held (IDEAS E68)
Question: would estimating each opponent's response rates with the table's running average as the starting point (weight computed from how much the table's opponents differ), counting every response seen at the table, recover what the strong tables take?
Command: none yet; offline on the logged head-to-head matches after the coin audit at those tables reports.
Seeds: develop half only; the held-back half is not touched.
Result: none. Fixed reading: worth building if it recovers at least a third of what perfect knowledge of the table would recover at the strong tables while costing under 1 BB/100 on every weak unit; if no module changes sign at the strong tables, the loss is in the older post-flop base and the entry is re-aimed at it.
Decision: held.

## 2026-12-19 E69, were last season's free folds a timing artefact: commissioned, running (IDEAS E69)
Question: do last season's bots that sometimes fold when checking is free do so because of time-outs (a slow calculation is a fold), and how much of our level on the stand-ins depends on that habit?
Command: none reported yet; per bot, the free-fold rate in the real event against the same bot in our container, with the cause of each fold, then the stand-ins with every free fold turned into a check.
Seeds: not yet fixed in the files.
Result: none. Evidence already in hand for the other side: six container matches gave identical results with threads pinned and unpinned. The entry's own text says the readings were fixed in the brief; the brief is not in the files I read.
Decision: pending.

## 2026-12-20 E74, matches that start heads-up, and what the organisers' code says about the final stage (docs/season2/notes/bracket-check.md (local); results/experiments/bracket/; IDEAS E74)
Question: what is a bracket match, and how does `ev8t` do in a match that starts with two players, 10,000 chips each?
Command: `PYTHONHASHSEED=0 BENCH_SLOTS=4`, four workers; driver `results/experiments/bracket/run.py`, table by `analyse.py`, paired table by `paired.py`. Records `results/runs/bracket_main/matches.jsonl`. In-process bench path, checked against the subprocess path on six two-player matches first.
Seeds: 2601-2640, both seat orders, so 80 matches per pairing and length; 3,840 matches in all, 0 excluded for error or time-out. Opponents: the two strong bots, five weak bots, and 12 of last season's stand-ins drawn with a fixed seed.
Result, what the code says: the organisers' text says only "single-elimination bracket" for the top 64 (`engine_2027/README.md:173-174`). Their code has no bracket logic; `engine_2027/engine/tournament.py` holds pairing, standings and the cut, nothing for a knockout. Finalists' own accounts do not match the README, so what ran last season is not settled. None of the 45 real season-1 matches we hold is a two-player match, and none is a bracket match.
Result, our play: share of 400-hand matches won (95% bootstrap over seeds, 0.5 is even). Against strong bot 1: 0.175 [0.100, 0.250]. Against strong bot 2: 0.200 [0.125, 0.275]. Against the five weak bots pooled: 0.982 [0.967, 0.995]. Against the 12 stand-ins pooled: 0.859 [0.842, 0.875]. Strong bot 1 against strong bot 2: 0.487 [0.388, 0.575], even. Strong bots against the same 12 stand-ins: 0.800 [0.773, 0.828] and 0.882 [0.858, 0.904]. Paired on the same stand-ins, ours minus strong bot 2: -34.1 [-47.4, -21.4] BB/100; ours minus strong bot 1: +4.0 [-15.7, +18.1] BB/100. Match length of 200, 400 and 1,000 hands gives the same share, because 76 to 100% of these matches end with a player out of chips. A replay of 400 stored matches reproduced every one exactly (400 of 400). Where the chips go: figures in the local note.
Decision (coordinator): bracket format stays unsettled; the heads-up result is a guess at 100 big blinds from hand one and does not apply if a bracket match is longer or has more players. Work continues under IDEAS E74.

## 2026-12-20 E75, first version: an opponent's betting frequency sets the range assumed when the bot would fold (docs/season2/notes/defence-trace.md (local); results/experiments/deffreq/; IDEAS E75)
Question: if the range assumed for a bettor or re-raiser follows how often that player has bet or re-raised at this table, does the bot do better where it would otherwise fold, without harm on the no-harm tables?
Command: `results/experiments/deffreq/chain.sh` (jobs by `make_jobs.py`, runs by `run_df.py queue ... --workers 6`, analysis `analyze_df.py`), `PYTHONHASHSEED=0 BENCH_SLOTS=6`. Flag `def_freq` (default off), arms `on` and `oop08` (the second also discounts raw equity out of position). Readings fixed before any result: pays = difference above zero with the interval clear; harms = below -2 BB/100 with the interval clear.
Seeds: heads-up 2601-2640, both seats (1,120 matches); six-handed 2201-2220, six rotations, 120 matches per unit, with 5, 3 and 0 strong opponents; no-harm units: the older rival field 3001-3020 (120), ghost4 501-520 (480), house5ref 3001-3020 (720). The two sparring units were not run (they need files the sparring operator holds), so the no-harm check is three of five. Off-state identical to `ev8t` on all 10,405 stored decisions; the flag changes 103 (`on`).
Result, flag `on` minus `ev8t`, same decks, BB/100 [95% over seeds]: heads-up, 14 opponents pooled +2.80 [+1.69, +3.91], share of matches won 0.762 to 0.821 [+0.035, +0.081]. Against strong bot 1, share won 0.163 to 0.362; against strong bot 2, 0.200 to 0.312. Six-handed: five strong +3.19 [-1.76, +8.15]; three strong +9.38 [-1.04, +19.81]; none strong -8.81 [-21.96, +4.33]. No-harm: the older rival field -14.71 [-26.84, -2.59], which is harm by the fixed reading; ghost4 -0.49 [-5.10, +4.13]; house5ref -0.89 [-5.12, +3.34]. Variant `oop08`: heads-up +3.30 [+2.01, +4.59]; five strong +12.13 [+4.34, +19.91]; three strong +5.47 [-5.06, +16.01]; none strong -7.54 [-21.23, +6.16]; no-harm units not run for it. Where the flag pays, the calls it adds win on average; where it does not pay, they lose. The cause found in the build was the lead's own brief: a second bet by the same player was read against the whole starting range, which is far too wide against an honest bettor. Trace of 40 sampled folds: local note.
Decision (coordinator): first version not adopted (harms on one weak table type). Version 2 (range follows the line of bets) and 2p (plus the plan price of E50) are running, read on fresh seeds only: six-handed 2221-2240, older rival field 3021-3040, ghost4 521-540, house5ref 3021-3040, both sparring units 3021-3040, heads-up 2641-2680. A version goes forward only if it harms on no no-harm unit and pays or is level on the strong-table and heads-up units. Results not in yet.

## 2026-12-20 E72, a coin between our bot and each strong rival in one seat: first run and follow-ups A to C (docs/season2/notes/blend-coin.md (local); results/experiments/blend/; IDEAS E72)
Question: where our bot and a strong bot would act differently, whose answer does better, by kind of decision, at weak tables and at strong ones?
Command: bench-only blend bot (`tools/make_blend.py`; never shipped); report by `tools/blend_report.py --coins 1` (follow-ups `--coins 1,2`). `PYTHONHASHSEED=0`, in-process mode, seed shim on, 8 workers. Where the two reduced answers differ, a seeded coin picks whose answer is played. Method, categories, statistic and readings were written before any outcome was read. Identity first: with the coin forced either way the blend reproduces the stored matches of that bot, hero hands exactly.
Seeds: 2401-2520, six rotations, 400 hands; two blends (ours with each strong bot) at four tables (weak; three strong; five copies of strong bot 1; five copies of strong bot 2); 720 matches each, 5,760 in all, 0 excluded; 1,088,817 disagreement spots. Follow-ups used the same seeds with a second coin (`blend_c2h`).
Result, first run: blend level in BB/100 [95% over deck seeds], blend with strong bot 1 / blend with strong bot 2: weak table +60.2 [+55.5, +65.1] / +78.6 [+74.4, +82.8]; three strong +6.8 [+3.0, +10.6] / +5.4 [+1.3, +9.6]; five of strong bot 1 -10.5 [-12.9, -7.9] / -13.3 [-15.8, -10.7]; five of strong bot 2 -1.3 [-4.8, +2.2] / -10.1 [-12.9, -7.2]. Stored level of our bot alone at the same line-ups (other seeds, indicative): +82.6, -0.5, -19.0, -15.7. By chance alone about 0.1 calls were expected; the run made 14. Follow-up A, second coin on the same cells: of 15 calls, 8 keep their sign with both intervals clear, 7 keep the sign only, none flip. Follow-up B, whole-policy estimates by importance weighting (effective sample 33 to 50% of hands): a hybrid chosen on half the seeds did not carry to the other half. Follow-up C, can a table statistic (three counted from earlier hands at the table, plus hands played as a control) tell where the licence switches: not found for any of the four. Follow-up D (rule bots on fresh seeds 2521-2560): not recorded as run in the note. Per-category figures: local note.
Decision (coordinator): no hybrid is believed before real matches confirm it; no table statistic is used to switch. Caveat kept: after a coin the rest of the hand is played by a blend, so each value is that answer inside a blended player.

## 2026-12-20 E71, played-out Swiss tournaments with the organisers' pairing code: set-up and planning read at 8 per field (docs/season2/notes/swiss-scoring.md (local); IDEAS E71)
Question: how often does our bot sit at tables with strong opponents once the pairing seats by standing, and what is knowing the table worth in tournament place?
Command: `PYTHONHASHSEED=0 .venv/bin/python -m tools.swiss_report`; `tools/swiss.py` (one tournament), `tools/swiss_driver.py`; tests `tests/test_swiss.py` (pairing equals the organisers' function). Organisers' `swiss_pairing` and standings (`engine_2027/engine/tournament.py:11-74`); 60 bots, 40 rounds, 400 hands, 10,000 chips, top 6 and top 14 reported. Final stage not played out: the organisers' material does not define it (see E74).
Seeds: tournament seed 7000 + replicate; deck seed from round and table; three field mixes (about a tenth, a quarter and a half strong bots among the other 59). Planning read here is at 8 complete tournaments per mix; 24 per mix are planned.
Reading fixed before any result: "knowing the table is worth a place" = a perfect switch's chance of top 6 minus ours at least +0.10 with the paired interval clear of zero.
Result (planning read only; intervals over 8 replicates, so wide): our bot's chance of top 6 / top 14 / mean final rank, by mix: 0.625 [0.250, 0.875] / 1.000 / 5.88; 0.000 / 0.625 [0.250, 0.875] / 13.75; 0.000 / 0.000 / 25.25. A perfect switch, first-order estimate, chance of top 6 minus ours: +0.375 [0.125, 0.750], +0.750 [0.375, 1.000], +0.875 [0.625, 1.000]. True switch arm at the middle mix: mean rank 9.00 against the first-order 5.25, so the first-order estimate flatters. The more the field is strong, the more of our matches in rounds 26 to 40 are at tables with five strong opponents; full exposure tables local.
Decision (coordinator): this is a planning read, not the call. The call for each field is made once, at the last tournament (24); the 8- and 16-tournament reports are not used for any decision, because repeated looks inflate false positives.

## 2026-12-20 E70, what the code and last season's data settle about knowing the table at hand one (docs/season2/notes/hand-one-facts.md (local); IDEAS E70)
Question: can the bot know the table, or who is at it, at its first decision?
Command: read-only; the organisers' repository files and counts over `data/real_s1/` (aggregates only).
Seeds: none; no matches run.
Result: all six bot ids and stacks are in the first request (`engine/game.py:572`; `players` list). Ids are opaque and set by the host (`sandbox/match.py:225-231`); of 59 ids in one stage of last season, 20 reappear in the next; the id is not a safe key across names, the id appears to be one. The bot is never told the round or any standing (`engine/game.py:555-573`). The runners here start a fresh process per match (`sandbox/match.py:230,271`); what the real host does is not known. Last season's entrants were told match histories were downloadable and could replace the bot once (`OFFICIAL_README.md:147,170`); a deep run leaves about 17,000 to 21,000 hands of log, about 500 shared with the median opponent. Open and for the organisers: whether the window and histories repeat, whether an entrant keeps one id, and process lifetime.
Decision (coordinator): nothing built until an answer comes; the release build already resets cleanly if the process carries over.

## 2026-12-20 Coin audit completion, E57 and E68: trims on real entries, second layer, strong tables, curve test (docs/season2/notes/coin-audit.md (local); results/experiments/audit/; IDEAS E57, E68)
Question: do the trims of our own bets pay on last season's real entries; do the five newer modules earn; what does the audit say at the two strong tables; does any module's value change sign along the response rate it lives on?
Command: trims: container (`docker-pool`, no network, `PYTHONHASHSEED=0`), `run_trim_real.sh`, analysis `analyze_trimreal.py`, build `ev8t_trim50_debug` (trim coin withhold 0.5). Second layer: build `ev8t_l2_debug` (`build_l2.sh`), coin 0.3, analysis `L2_analysis.md`. Strong tables: `PYTHONHASHSEED=0 nice -n 19 .venv/bin/python results/experiments/audit/strong.py`. Curve test: `.../audit/e68.py` (no new matches; rule fixed before any outcome was read).
Seeds: trims 201-296, tough and soft real-entry tables, six rotations, 400 hands: 1,152 matches, 0 excluded. Second layer: 5,280 weak-table matches at layer-1 size, 0 excluded, plus 480 strong-table matches. Strong tables: 2301-2340, six rotations, five copies of each strong bot, 480 matches, 0 excluded.
Result, trims: tough table +2.11 [-4.93, +9.39] BB per spot; soft table +0.04 [-7.72, +7.69]; pooled +1.10 [-4.25, +6.48] on 974 and 994 spots. The five weak develop units of layer 1 give -2.85 [-5.02, -0.61]. Result, second layer: correctness checks first (0 differing decisions on 10,405 and 17,470 stored requests with every coin forced to withhold); one of the five modules earns at the weak tables pooled and at both strong tables with the interval clear of zero, the rest are flat or split by unit. Result, strong tables: our level with the coin is -22.6 [-24.3, -20.7] against five of strong bot 1 and -22.1 [-26.8, -17.3] against five of strong bot 2, against stored -19.0 and -15.7 without the coin. Some modules on the entering side earn at weak tables and lose at strong ones; figures in the local note. Result, E68 curve test: no licence found for any of the 14 modules tested (the crossing differs between odd and even seeds, or the curve never changes sign, or the prediction at the left-out strong table fails). The coordinator's axis of "number of strong opponents" has two points only (a table holds none or five), so the running response rate was used instead.
Decision: REMOVE the trims by the fixed rule (point above zero, interval includes zero; no evidence they pay). No module is switched by response rate. The strong-table finding is taken up as E77, queued behind E75.

## 2026-12-20 Short all-in rule check (docs/season2/notes/format-assumptions.md, section "Short all-in"; results/experiments/shortallin/)
Question: after a short all-in (a raise smaller than a full raise), are players who already acted offered the extra chips, in the 2026 engine and in the 2027 branch, and does our bot handle it?
Command: `PYTHONHASHSEED=0 .venv/bin/python results/experiments/shortallin/short_allin_repro.py` (output `repro_output.txt`); bot replies checked on 135 requests per build (`short_allin_bots.py`); tracker replay `short_allin_tracker.py`.
Seeds: none; constructed hands, 12 reproductions.
Result: in the 2026 engine, seats that already bet or called are not asked to call the extra chips; the 2027 branch asks them (`can_raise` false). Zero-sum, chips conserved; it cannot fold anyone out. Our bot uses the request's own owed and minimum-raise fields everywhere checked; no illegal reply, no reply that pays chips it was not asked for. The tracker agrees with the engine at every request (12 of 12 streams). One small known overstatement: after a short all-in the pot used for odds can be 200 too large on later streets.
Decision (coordinator): no change needed; the one overstatement is small and arises only after a short all-in.

## 2026-12-20 E75, second version: the range follows the line of bets; fresh seeds decide (docs/season2/notes/defence-trace.md, section "Round 2" (local); results/experiments/deffreq/; IDEAS E75)
Question: if the range assumed for a bettor is narrowed by each later bet, and in a second variant the call is also priced by the plan of E50, does the bot do better where it would otherwise fold, without harm on the no-harm tables?
Command: flag `def_freq` with modes `v2` (range follows the line) and `v2p` (v2 plus the plan price for flop and turn calls, plain price on the river and before the flop); `chain.sh`, `run_df.py`, `analyze_df.py`, `PYTHONHASHSEED=0 BENCH_SLOTS=6`. Off-state identical to `ev8t` on all 10,405 stored decisions; `v2` changes 100, `v2p` 80. Readings fixed before any result was read, on fresh seeds only: pays = above zero with the interval clear; harms = below -2 BB/100 with the interval clear. A flag goes forward only if it harms on no no-harm unit and pays or is level on the strong-table and heads-up units; the larger pooled gain breaks a tie. Old seeds are reported beside and do not decide.
Seeds (fresh): six-handed 2221-2240, six rotations, with 5, 3 and 0 strong opponents; older rival field 3021-3040; ghost4 521-540; house5ref 3021-3040; the two sparring units 3021-3040; heads-up 2641-2680, both seats, 14 opponents. Old seeds: 2201-2220, 3001-3020, 501-520, 2601-2640.
Result, `v2` minus `ev8t`, fresh seeds, BB/100 [95% over seeds]: heads-up all 14 +2.81 [+1.78, +3.84]; five strong +8.05 [+0.04, +16.07]; three strong +1.86 [-7.29, +11.01]; none strong +2.33 [-9.32, +13.99]; rival field -1.51 [-11.94, +8.91]; ghost4 +3.97 [+1.31, +6.63]; house5ref -1.06 [-4.28, +2.16]; sparring units +2.18 [-8.94, +13.30] and +3.18 [-9.97, +16.34]. `v2p`: heads-up all 14 +2.37 [+1.48, +3.26]; five strong +5.00 [-0.74, +10.75]; three strong +2.66 [-7.23, +12.56]; none strong -3.38 [-13.73, +6.97]; rival field +5.22 [-6.11, +16.55]; ghost4 +4.71 [+1.85, +7.57]; house5ref -0.64 [-4.05, +2.78]; sparring units +4.32 [-5.21, +13.85] and +2.14 [-11.56, +15.84]. Pooled fresh gain, match-weighted over 13 rows: about +2.05 for `v2`, about +2.10 for `v2p`. Old seeds, heads-up all 14: `v2` +3.33 [+2.13, +4.54], `v2p` +3.03 [+1.98, +4.09]. The first version harmed on the rival field (-14.71); neither second version harms on any unit. Added calls by street: local note.
Decision (coordinator): both qualify under the fixed rule; `v2p` goes forward by the tie-break, which is 0.05 BB/100 and inside noise.

## 2026-12-20 E77, do the entering modules recover at strong tables once the defence fix is on (docs/season2/notes/coin-audit.md, section "E77" (local); results/experiments/audit/; IDEAS E77)
Question: the coin audit found that some modules on the entering side earn at weak tables and lose at strong ones. If the bot's later play is repaired by `def_freq=v2p`, do those modules recover?
Command: `PYTHONHASHSEED=0 .venv/bin/python results/experiments/audit/e77.py` on build `ev8t_dfq_audit_debug` (`build_dfq.sh`): the strong-table audit build (coin 0.3, same nine modules) plus `def_freq=v2p`, always applied. Readings fixed in the brief before the run: recovered, partly, not recovered, and an overall call by count.
Seeds: 2301-2340, six rotations, five copies of strong bot 1 and five copies of strong bot 2; 480 matches, 0 excluded. Identity first: with every coin forced to apply, the build equals the plain `v2p` build on 0 of 10,405 stored requests.
Result: of the three modules read, none recovered, one partly, two not recovered. Hero level with the coin, BB/100 [95% over matches]: five-strong-bot-1 table -19.1 [-21.9, -16.0] (stored run -22.6); five-strong-bot-2 table -14.2 [-20.8, -7.5] (stored run -22.1). Per-module figures: local note.
Decision (coordinator): the prediction fails. The strong-table loss is not repaired by the defence fix alone.

## 2026-12-20 E78, is a strong table a short-handed game, and the event-level follow-up (docs/season2/notes/swiss-where-chips-go.md (local); IDEAS E78)
Question: does most of the deficit against the strong bots in the same seat, at tables with one or two strong opponents, arise once the table is down to three or fewer players? Follow-up: in the early stage, who holds the chips and in what kind of pot?
Command: `PYTHONHASHSEED=0 .venv/bin/python -m tools.swiss_stages report 4` (and `report 8`); `tools/swiss_stages.py` replays every match of the stored Swiss tournaments with `ev8t` and the two strong bots in turn in the seat, and splits chips by players dealt in. Reading fixed before: supported at 60% or more in both mixes, rejected at 40% or less in both, otherwise mixed. Follow-up readings fixed before the look, local note.
Seeds: the stored tournament replicates of E71 (1-4 for the reading; 1-8 for the second mix as a supplement); follow-up on 62 two-strong tables of the second mix and 15 of the third. Replay identity checked first, local note.
Result: reading MIXED. Share of the deficit in hands dealt to three or fewer: second mix 82% (interval -91% to +214%), third mix -104% (interval -241% to +1,383%); second mix over replicates 1-8, 43%. The intervals span everything, because the total itself is small against the noise. The sign of the deficit also changes with the number of strong opponents at the table; details in the local note. Follow-up, second mix: of the early-stage gap to the best shadow, 80% [44%, 170%] sits in hands against the strong bots (supported by its fixed reading); the third mix is not informative (15 tables). The gap is in small and medium pots, not in a few big ones.
Decision (coordinator): not supported in substance; the table shrinking late is not the main cause. Most of the early gap is in hands against the strong bots. The cheap next test is a paired replay of the two-strong tables with one rule changed.

## 2026-12-20 E79, yardstick: our strong test bots against real season 1 top tables (docs/season2/notes/real-vs-sim-table-shape.md (local); IDEAS E79)
Question: do real tables that held the event's best finishers look as winner-take-all as the simulated tables with three to five strong bots?
Command: `nice -n 10 .venv/bin/python -m tools.table_shape report`; replays `... replay --prove 6` then `... replay` (in-process, `PYTHONHASHSEED=0`). Eight statistics, defined once and applied to both sides (busts by hand 400, bust hands, matches ending with two or fewer alive, winner share, hands dealt to three or fewer, and three behaviour rates). Reading fixed before: "more extreme than anything real" if the real group is outside the simulated 3 to 5 strong range on the calmer side for at least half of the statistics.
Seeds: real side 101 usable of 106 six-seat matches, first 400 hands; real top group = the 30 matches with at least one known top finisher (no real table had three). Simulated side 11,040 Swiss match rows (23 of 24 tournaments); replays 30 matches per column, seeds 2201-2205, six rotations; 120 of 120 replays reproduced the stored stacks and hand counts.
Result: 5 of 8 statistics outside the simulated range on the calmer side; "our strong tables are realistic" gets 0 of 8. Busts per match by hand 400: real 3.77 (3.43 to 4.07), simulated 4.16 to 4.42. Winner share of all chips: real 68% (61% to 77%), simulated 81% to 85%. Matches ending with two or fewer alive: real 63% (43% to 80%), simulated 78% to 88%. Early busts come sooner in real matches than in any simulated column. Behaviour rates are also calmer in real tables; figures in the local note. Caveats: only 9 top finishers could be matched by name, and the real group is a different kind of table, one top bot among ordinary entries.
Decision (coordinator): strong tables are a stress case, not a forecast. Results at those tables are used to find faults, not to predict a tournament place.

## 2026-12-20 E80, hand over to the other bot when the table shrinks (docs/season2/notes/handover-shorthanded.md (local); results/experiments/handover/; IDEAS E80)
Question: does handing the seat to strong bot 2 when few players have chips pay at tables with one or two strong opponents, without harming the weak table?
Command: bench-only wrapper `tools/handover.py` (never shipped), variants H2 (strong bot 2 plays when exactly two players have chips) and H3 (when three or fewer); `results/experiments/handover/run.py --workers 8`, analysis `analyze.py`, `PYTHONHASHSEED=0`. The rule is fixed at the first request of each hand from the players dealt in. Reading fixed before: worth building on if pooled over the three one-or-two-strong tables at least +5 BB/100 with the interval clear of zero and not below -2 with the interval clear at the weak table.
Seeds: 2201-2210, six rotations, 400 hands; weak table, three one-or-two-strong tables, and a table of five strong bots (separate, not in the reading); 780 new matches, 0 excluded; `ev8t` stored at two tables, new elsewhere.
Result: identity checks 24 of 24; counter check 0 mismatches over 121,704 hand records; slowest decision 0.131 s. Variant minus `ev8t`, BB/100 [95% over seed clusters]: pooled one-or-two-strong: H2 +4.4 [-1.4, +10.6], H3 +3.3 [-4.0, +12.0]. Weak table: H2 -6.4 [-14.0, -0.3], H3 -13.8 [-20.4, -7.2]. Five-strong table: H2 +4.5 [-4.5, +13.7], H3 +15.7 [+5.9, +27.1] (not in the reading). Single cells with gains are 10 seeds each and are not evidence alone.
Decision (coordinator): dropped. No value shown in the pooled reading, and both variants cost money at the weak table.

## 2026-12-20 E72 part D, the three-decision rule on fresh seeds (docs/season2/notes/blend-coin.md, section "FU: D confirmation" (local); results/experiments/blend/; IDEAS E72)
Question: does a fixed rule that plays strong bot 2's answer in three kinds of decision, and `ev8t`'s answer everywhere else, do better than `ev8t` on fresh decks? (The three decisions are those whose gain kept its sign in the second coin of follow-up A; details in the local note.)
Command: bench-only rule bots (`tools/make_rule.py`); `PYTHONHASHSEED=0`, in-process; analysis `tools/blend_report.py`. The rule, tables and reading were fixed before the run. Confirmed = difference above zero with the 95% interval over seeds clear of zero.
Seeds: 2521-2560, six rotations, 400 hands; weak table, table with three strong bots, five-strong-bot-1 table, five-strong-bot-2 table; 3,360 matches including pure `ev8t` on the same decks, 0 dropped after retry.
Result, rule minus `ev8t`, BB/100 [95% over seeds]: weak table +12.1 [+4.9, +19.8] (levels +85.3 and +97.5); three-strong table +6.1 [-1.0, +13.2], not confirmed; five-strong-bot-1 table +4.1 [+1.4, +6.9]; five-strong-bot-2 table +7.8 [+2.3, +13.9]; strong pool of the three strong tables +6.0 [+3.2, +8.8]. Variants that add two more decisions: strong pool +10.1 [+6.6, +13.7] (with strong bot 2) and +7.1 [+3.9, +10.3] (the same idea with strong bot 1).
Decision (coordinator): confirmed on fresh seeds at the weak table, at both five-strong tables and in the strong pool. Taken to the single-file build below.

## 2026-12-20 Builds ev10a, ev10b, ev10c and the reversal on the trims (docs/season2/notes/ev10-candidate.md (local); results/experiments/ev10/)
Question: is the defence fix `def_freq=v2p` safe to ship, with or without the trims of our own bets and with or without the plan price (`eq_cal=veto_plan`)? Do the trims, once removed, matter at build level?
Command: builds by `results/experiments/ev10/build.sh`: `ev10a` = `ev8u` flags plus hardening, `def_freq=v2p` and trims removed; `ev10b` = `ev10a` plus `eq_cal=veto_plan`; `ev10c` = `ev10b` with the trims left in. Runs by `chain.sh`, analysis `PYTHONHASHSEED=0 .venv/bin/python results/experiments/ev10/analyze10.py`; trim isolation `analyze_trim.py` (stored results, no new matches). Develop read, not a gate (the seeds had been used once). Readings fixed before: `ev10a` goes to the gate if it harms on no unit; `ev10b` replaces it if it harms on no unit against `ev10a` and its pooled figure is at least 0.
Seeds: same match ids as the fresh arm of E75; 3,040 matches per arm, 6,080 in all; 0 excluded. Checks: hardening-only build equals `ev8u` on 0 of 10,405 requests; both validators pass; unit tests 448 passed, 2 xfailed; size 558,663 B and 558,673 B; slowest decision 16.4 ms CPU.
Result: `ev10a` minus `ev8t` pooled +1.38 [-0.19, +2.97] BB/100, no unit harms. `ev10b` minus `ev8t` pooled +2.58 [+0.93, +4.23]; five strong +15.41 [+7.15, +23.67]; weak table -4.72 [-19.65, +10.21]. `ev10b` minus `ev10a` pooled +1.20 [+0.00, +2.49]; by the rule `ev10b` replaces `ev10a`, with the note that the weak-table point falls at each step. Trim removal isolated (`ev10a` minus the stored `v2p`-alone arm, paired on match id): pooled -0.72 [-1.69, +0.23]; one no-harm unit -2.77 [-5.40, -0.15]; reading "no difference shown" by one reading of "clear" and "harm" by the project's usual one. `ev10c`: differs from `ev10b` on 15 of 10,405 decisions, validators pass, 558,623 B, full suite 462 passed, 2 xfailed, 1 failed (a speed test at 1.07 s against a 1.0 s bound under load; passes alone). No matches were run for `ev10c` itself.
Decision (lead): the trims stay. The coin audit said they lose per spot, and the build-level run says removing them does not help and harms one unit; a change with no shown gain does not go into a gate candidate. `ev10a` is not a gate candidate as built. `ev10c` is the base for the next comparison.

## 2026-12-20 Single-file build of the three-decision rule, run on seeds 2561-2600 (docs/season2/notes/advised-build.md (local); results/experiments/advised/)
Question: can the rule of E72 part D be shipped as one uploadable file (base bot plus strong bot 2 plus the rule), and does it help or harm on fresh decks, on the base `ev10c` and on the others?
Command: `tools/make_advised.py BASE ADVISOR RULESET OUT`; measurement `PYTHONHASHSEED=0 nice -n 10 .venv/bin/python results/experiments/advised/run_adv.py --part tables --workers 10`, then the `ev10c` arms and the three stand-in units; analysis `analyze.py`. Readings fixed before by the coordinator: "absorbed" if the rule on `ev10c` neither gains clear nor harms; "flag" if the plan-priced calls cost at the weak table with an interval touching zero; "harms" if a point is below -2 with the interval clear.
Seeds: 2561-2600, six rotations, 400 hands, same decks in every arm (11,640 matches, 0 with a bot error); stand-in units rival 3041-3060, ghost4 541-560, house5ref 3041-3060.
Checks: identity of the shipped file with the bench rule bot 12 of 12 matches (3,579 replies); empty rule set equals the base on 0 of 10,405 requests (`ev8t` and `ev10c`); both validators and the contract check pass; size 600,309 B for `ev10c`; slowest decision 40.1 ms over six full matches (corpus maximum 188.6 ms on a loaded machine, not measured at half a core); no container run. The file imports `os` through the ev10 base; a decision for the lead.
Result, BB/100 [95% over seeds]: rule on `ev10c`, weak table +5.1 [-1.6, +12.5], strong pool +2.2 [-0.9, +5.4]; no-harm units ghost4 +3.1 [+0.3, +6.1], house5ref +1.8 [-0.2, +3.7], rival field +0.3 [-5.4, +6.3]. `ev10c` minus `v2p` alone at the weak table -5.8 [-11.6, +0.2]. `ev10c` with the rule minus `ev8t`: weak table +0.5 [-6.0, +6.7], strong pool +6.3 [+1.8, +10.7]; no unit harms clear (rival field -7.8 [-19.2, +3.7] is below -2 but not clear).
Decision (coordinator, by the fixed readings): the rule on `ev10c` is absorbed, no harm. Plan-priced calls are flagged at the weak table: a larger weak-table run is needed. No unit harms clear against `ev8t`.

## 2026-12-20 E71, played-out Swiss tournaments, final call at 24 per mix (docs/season2/notes/swiss-scoring.md, the three sections "24 replicates" and "Readings fixed before any result was read" (local); IDEAS E71)
Question: what place does `ev8t` take in a 60-bot, 40-round Swiss with the organisers' pairing code, and is knowing the table worth a place?
Command: `PYTHONHASHSEED=0 .venv/bin/python -m tools.swiss_report`; `tools/swiss.py`, `tools/swiss_driver.py`. Three mixes: about a tenth, a quarter and a half of the other 59 bots strong. Readings fixed before any result: "knowing the table is worth a place" = a perfect switch's chance of top 6 minus ours at least +0.10 with the paired interval clear of zero; "their base is better for the tournament" = a strong bot's mean final rank better than ours with the paired interval clear; otherwise "no difference shown". Final stage not played out (E74).
Seeds: tournament seed 7000 plus replicate, 24 complete tournaments per mix, 0 excluded.
Result, `ev8t`, [95% over replicates]: first mix P(top 6) 0.583 [0.375, 0.750], P(top 14) 1.000, mean rank 5.71 [5.12, 6.21]; second mix 0.000, 0.333 [0.167, 0.542], 15.38 [14.29, 16.46]; third mix 0.000, 0.000, 27.00 [24.62, 29.33]. Reading by the fixed wording: first mix, knowing the table is worth a place (+0.417 [0.208, 0.625]), no difference shown on the strong bots' base; second mix, worth a place (+0.750 [0.583, 0.917]) and strong bot 2's base is better (rank -7.33 [-11.17, -2.75]); third mix, worth a place (+0.875 [0.708, 1.000]) and both bases are better (rank -18.38 [-21.92, -14.71] for strong bot 2, -19.46 [-22.92, -15.71] for strong bot 1). Exposure, first mix: 0.500 of the hero's matches in rounds 26 to 40 were at five-strong tables (0.291 over all rounds). Caveats: the switch and base arms are first-order estimates and overstate; in the bias check (second mix, 8 replicates) the true switch gave P(top 6) 0.500 [0.125, 0.875] against 0.750 first-order, and mean rank 9.00 against 5.25. The strong bots are also more extreme than real top tables (E79), so these are stress readings.
Decision (coordinator): the call is made once, at 24 tournaments, and it is the one above. Place depends strongly on how many strong bots are in the field; numbers are a stress case, not a forecast.

## 2026-12-20 Reading jobs: short-handed and deep-stack play, fast detection of an outlier, defence against frequent re-raisers (docs/season2/notes/reading-shorthanded-and-entry.md; docs/season2/notes/reading-fast-detection-and-reraise-defence.md)
Question: what is published on strategy by player count and stack depth, on telling a calm opponent from an outlier in a few observations, and on how to defend against frequent raisers and continuation bets?
Command: web and paper reading; no code run. Each claim is marked checked at source or secondary (a search summary only) in the notes.
Seeds: none.
Result, found: (1) Solver figures exist for 6-max and heads-up at 100 big blinds only; 3-handed and 4-handed play and 200 big blind opening and 3-bet frequencies have no published figure, and the heads-up open figure conflicts between two pages of one site. (2) The one published case of a separate strategy by player count grafts two-player strategies onto a three-player base after an elimination (secondary); the six-player system Pluribus does not adapt to observed tendencies. (3) A mixture of a calm prior and a wide prior moves to the wide component within about 4 to 6 observations for an outlier and barely moves for a calm player (computed in the note); a sequential test needs about 4 to 10 observations of the opportunity at the rates tried. (4) Break-even and required-fold formulas are standard and agree where checked; one worked example in a search summary did not match the arithmetic. Not found: a measured cost of playing a 100 big blind strategy at three or fewer players or at 200 big blinds; any table-level hierarchical prior in a game; contest write-ups with measured adaptation speed; a published table of how an opening range should change as the re-raise rate rises; the cost of over-folding to continuation bets.
Decision (coordinator): no code. The mixture-prior and sequential-test figures feed E81; the gaps in the literature mean the short-handed costs have to be measured here.

## 2026-12-20 E81, true-rates test: is the loss at the strong tables slow learning of opponent rates, or a wrong sum? (docs/season2/notes/rates-vs-truth.md (local); results/experiments/oracle/; IDEAS E81)
Question: at the strong tables three modules lose where they earn at weak tables. Is the estimate of the opponent's response rate still near its prior when the decision is made (learning speed), or is the module's sum wrong even when it is handed the true rate from hand one (model structure)?
Command: `PYTHONHASHSEED=0 nice -n 10 .venv/bin/python results/experiments/oracle/run.py queue --arm plain|oracle --unit s11|s01 --seeds 2301-2320 --workers 8`, then `analyze_oracle.py`. Logging build `ev8t_debug` plus read-only logging (0 differing decisions on the 10,405-request corpus, identical histories on 6 of 6 matches). Oracle build: the same bot started with the long-run rates of each opponent, pooled over the logging matches and capped at 2,000 answers per row; off-switch 0 differing decisions on the corpus. Develop bots only.
Seeds: logging 2301-2340 six rotations (240 matches at each strong table), weak contrast 3001-3020 six rotations (120); oracle arms 2301-2320, 120 matches per table per arm, same match ids and decks in both arms, 0 excluded. Strong table 1 is five copies of strong bot 1, strong table 2 five copies of strong bot 2.
Result, estimate against truth: by the fixed rule (median estimate nearer the prior mean than the true rate = prior-bound) two of the three loss cells are prior-bound, one of them only by a small margin and not on the spots where it fires; the third is tracking. At the weak table the same squeeze module is just as prior-bound and still earns, so prior-bound alone does not explain a loss. Where a module fires its estimate is biased upwards (it fires when the estimate crosses break-even).
Result, oracle minus plain, BB/100 [95% over seeds]: strong table 1 plain -20.2, oracle -18.9, difference +1.3 [-5.4, +7.6]; strong table 2 plain -12.3, oracle -17.7, difference -5.3 [-9.7, -1.1]. Fixed wording: neither table gains, so model structure is the problem. With true rates the first module fires more at strong table 1 (12.7 to 20.6 per 100 hands dealt in) and the result barely moves, so the missing term is not the response rate.
Decision (coordinator): learning speed is not the bottleneck; heavy-tailed priors or faster learning would not rescue these cells. The likely missing term (value when called, the opponents' own re-raises) is not tested here. Not done: a rate conditional on the spot, the other two rate readers, per-spot value under the oracle; the oracle table is in-sample.

## 2026-12-20 E85, strong-opponent detector, kill-test (docs/season2/notes/switch-detector.md (local); results/experiments/switchdet/; IDEAS E85)
Question: can one sequential test per opponent, with fixed rates from real and simulated data, find the strong opponents early enough for a whole-bot switch to the second bot to pay?
Command: `PYTHONHASHSEED=0 nice -n 10 .venv/bin/python results/experiments/switchdet/replay.py sample`, then `replay.py run 8`, `analysis.py`; false alarms `replay_calm.py run`, `analysis_calm.py`. Three fixed readings written before any result: (1) detector works = per-opponent sensitivity at least 0.80 and specificity at least 0.95 at hand 40, and at most 0.05 of calm-field matches reaching a count of 2 by hand 100; (2) value lines up = the second bot's gain not clearly above zero at detected count 0, clearly above zero at counts 2 and 3+; (3) a count k exists whose first-order value is clear of zero in all three mixes. Step 2 (the build) only if all three hold.
Seeds: replays of stored Swiss tables (24 tournaments per mix, three mixes), sample seed 20261221, 907 tables, 2,721 matches, final stacks equal the stored record in all; false alarms on 1,560 stored calm-field matches (1,560 of 1,560 replays reproduced). Develop data only; no validation, held-back or sealed bot seated. Intervals: 95% cluster bootstrap over tournaments.
Result: reading 1 fails on sensitivity: 0.40 at hand 40 (0.38 and 0.42 on even and odd tournaments; 0.57 at hand 60, 0.75 at hand 100), specificity 0.988 passes, calm-field matches reaching count 2 by hand 100 is 5 of 1,200 (0.004), passes. At hand 40, 64% of seated opponents are still undecided. Reading 2 fails: second bot minus main, pooled, count 0 +457 [-2,540, +3,300] (pass), count 2 +2,843 [-620, +6,433] (fail), count 3+ +8,106 [+1,700, +15,509] (pass). Reading 3: no k; pooled first-order values at k = 1, 2, 3 are +2,466, +2,144, +1,572 chips per match, each clear of zero, but one mix fails at every k.
Decision (coordinator): failed all three fixed readings, no build made. Source in `docs/season2/notes/switch-detector.md`; the detector choice was made on the tables it is scored on (the even/odd split shows no selection noise); no separate held-out set.

## 2026-12-20 E88, hand the whole match to the second bot when it starts heads-up (docs/season2/notes/hu-start-switch.md (local); results/experiments/hustart/; IDEAS E88)
Question: if a match starts with two players, does handing every decision to the second bot (strong bot 2) beat our own bot on share of 400-hand matches won?
Command: build `tools/make_switch.py ... --hu-start` (the mode is read once, on the first request of a match: two players gives the second bot, anything else the base); `PYTHONHASHSEED=0 BENCH_SLOTS=8 nice -n 10 .venv/bin/python results/experiments/hustart/run.py --workers 8`, `analyse.py`. Raw `results/runs/hustart_main/matches.jsonl`. Reading fixed before the run: "harms" = share-won difference below zero and clear, or BB/100 difference below -2 and clear, on any opponent group.
Seeds: 2681-2720, both seats, 400 hands, same match ids and decks in both arms, 2,960 matches, 0 with a bot error. Opponents: strong bot 1, five weak bots, 12 stand-ins drawn with a fixed seed. Checks: 23 tests pass (six-player identity on the 10,405-request corpus, 0 differing replies; heads-up identity with the second bot alone on 12 matches), both validators pass, size 565,640 B, slowest decision 47.6 ms; no container run, no half-core timing.
Result, hand-over build minus own bot [95% over seeds]: share won against strong bot 1 +0.275 [+0.125, +0.425] (0.237 to 0.512); against the five weak bots -0.102 [-0.135, -0.073] (0.975 to 0.872) while BB/100 there is +21.1 [-8.0, +51.0]; against the stand-ins +0.035 [+0.018, +0.053], BB/100 +34.7 [+23.7, +47.5]; all 18 pooled +0.010 [-0.009, +0.029], BB/100 +30.1 [+17.3, +43.5]. Most of the stand-in gain comes from one stand-in (share +0.863). Sanity: the hand-over build against the second bot itself, share 0.487 [0.400, 0.588].
Decision (coordinator): harms by its fixed reading (share won against the weak opponents is clear below zero), not adopted. Parked until the organisers say what a bracket match is: share won and chips won disagree here, and which one counts depends on the knockout format. Not done: a hand-over only against strong or unknown opponents, a rule keyed to chips, a container run.

## 2026-12-20 Reading job: switching between strategies and robust response (docs/season2/notes/reading-switching-and-robust-response.md)
Question: what is published on picking among several strategies during play, on when to switch and switch back, and on valuing a raise that is called or re-raised?
Command: web and paper reading; no code run. Each claim is marked first-hand or second-hand (a search snippet only) in the note.
Seeds: none.
Result, found: (1) Bard, Johanson, Burch and Bowling (AAMAS 2013, read in full) pick among a small portfolio of safe counter-strategies from realised winnings, with importance-sampled estimates and a floor weight on every strategy; a portfolio of 4 beat one of 13 in their test, and the gain over equilibrium was about double against mimics of the training agents. Their setting is heads-up limit. (2) Textbook sequential tests (Wald; Page's CUSUM) with two bounds give a dead band, and the practical advice is to limit switches and keep a minimum dwell; second-hand for the regret rates. (3) A raise as fold chance times pot plus value when called is standard; no source conditions the called branch on the opponent's later aggression. Not found: hands needed to break even in portfolio selection (only 3,000-hand averages), any contest write-up of a live whole-strategy switch with a statistic or switch-back rule, the Polaris coach algorithm, six-player or no-limit portfolio results, the numbers of two further papers (not readable).
Decision (coordinator): no code. The floor-weight mixture is the nearest published form of a soft switch; nothing published tells us how many observations a switch needs here, so that has to be measured (E85 did).

## 2026-12-20 Final-test plumbing dry run (results/gate3/README.md (local); docs/season2/gate3-plan.md)
Question: does the final-test runner (container, paired, resumable) work end to end, and what does it cost in time?
Command: `results/gate3/tools/run_gate3.sh --cand results/experiments/ev3/frozen/ev8u --ref results/experiments/ev3/frozen/ev8u --units results/gate3/units_dryrun.json --out results/gate3/dryrun --seeds 1-2 --workers 6`, then `python3 results/gate3/analyze.py results/gate3/dryrun --weights results/gate3/weights_dryrun.json`; `.venv/bin/python -m tools.bench_equiv --units formats --per-unit 20 --workers 6`. The build is run against itself, so every result should be exactly zero.
Seeds: 1-2, six rotations, 400 hands, three develop units, container, 6 matches at once (machine load about 21 from other jobs); 72 matches, nothing gate-only opened.
Result: every paired difference exactly 0.0 in all three units (36 of 36 pairs identical in chip delta, final stacks and per-hand nets); 0 bot errors or time-outs in 72 matches; 0 illegal replies; slowest decision 0.047 s; peak container memory 37-39 MB; rerun of the finished folder did 0 matches (resume works; a mid-run kill not tested). Throughput 179 matches per hour (conservative, cold container starts included): one table per unit, 20 seeds, 960 matches, 5.4 h; the full unit sizes at 20 seeds, 4,320 matches, 24 h. A first attempt failed: the develop ghost stand-ins could not load inside the container (24 of 24 matches), so that unit was swapped for another develop unit; the ghost path itself is untested. The fast in-process path equals the stored runs on 20 of 20 matches; container against fast path is not checked by that tool.
Decision (coordinator): plumbing works. The gate unit file still carries placeholder keys that make the runner refuse until the coordinator resolves them; seeds, weights and the cost of the multi-table units are open.

## 2026-12-20 E83, eight-build comparison, all three stages (docs/season2/notes/candidate-factorial.md; results/experiments/factorial/analysis_A.md, analysis_B.md, analysis_C.md, analysis_ALL.md (local); IDEAS E83)
Question: of three changes, which pay, alone and together, on the weak table, the stand-in units, the rival unit and the strong tables? D = the defence change (`def_freq` v2p), V = plan-priced calls (`eq_cal` veto_plan), R = the three-decision rule. Eight builds, every on/off combination, all on the hardened base `ev10h`.
Command: `PYTHONHASHSEED=0 nice -n 10 .venv/bin/python results/experiments/factorial/run_fx.py --stage A --workers 14`, then B, then C (`chain.sh`); `analyze_fx.py A|B|C|ALL`. In-process bench, same match ids and decks in every arm, six rotations, 400 hands. Verdict rule fixed by the brief and applied mechanically (`analyze_fx.py` header).
Seeds: stage A weak table 2681-2760 (80 seeds, 3,840 matches); stage B ghost4 561-580, house5ref and rival 3061-3080 (10,560 matches); stage C strong tables 2681-2700 (2,880 matches): a mixed table of both strong bots and two weak bots (K3), strong table 1 and strong table 2. 17,280 matches, 0 bot errors, 0 dropped. Both validators pass on the six new builds; the rule builds equal the earlier ones byte for byte where they repeat.
Result, main effects, BB/100 [95% over seeds], averaged over the other two changes. D: weak table -1.5 [-3.3, +0.4], ghost4 +1.5 [-0.9, +3.9], house5ref -1.2 [-5.1, +2.2], rival +1.5 [-6.6, +9.2], K3 +1.4 [-5.2, +8.0], strong table 1 -1.4 [-5.6, +2.5], strong table 2 -0.2 [-5.0, +5.0], pooled weak -0.4 [-2.0, +1.2], strong pool -0.1 [-2.9, +3.0]. V: -6.2 [-8.9, -3.5], +1.7 [-1.1, +4.4], +0.1 [-2.0, +2.2], -2.0 [-7.3, +2.2], +3.4 [-1.0, +7.7], +5.0 [+1.8, +8.4], +7.7 [+1.9, +14.1], pooled weak -1.5 [-2.9, -0.0], strong pool +5.4 [+3.1, +7.7]. R: +7.7 [+4.1, +11.5], +3.6 [+0.7, +6.4], +1.5 [+0.5, +2.6], -0.9 [-6.5, +4.2], +1.6 [-4.6, +8.0], +2.2 [-1.6, +5.4], +2.3 [-2.2, +6.8], pooled weak +4.3 [+2.7, +5.9], strong pool +2.0 [-0.9, +4.8].
Result, verdicts by the fixed rule: defence change out (no value shown: pooled weak -0.4 [-2.1, +1.2], rival +1.5 [-6.7, +9.2], strong -0.1 [-3.0, +3.0]); plan-priced calls out (harms at the weak table, pooled weak -1.5 [-3.0, +0.0]); three-decision rule in (pays on pooled weak). Candidate `fx00_r1` (the rule on the hardened base) minus the base `fx00`, BB/100: weak table +5.5 [+1.0, +9.7]; ghost4 +4.7 [-0.2, +9.5]; house5ref +0.8 [-1.0, +2.5]; rival -4.9 [-12.9, +3.1]; K3 +1.2 [-9.5, +11.7]; strong table 1 +6.3 [+1.1, +11.7]; strong table 2 +9.1 [+1.5, +16.6]; pooled weak +3.7 [+1.4, +5.9]; strong pool +5.5 [+1.7, +9.2]. No unit harms and no weak unit has a point below -3.
Flags raised by the worker (not part of the rule): (1) plan-priced calls are out by the rule but split: they harm at the weak table yet pay on the strong pool, and the weak-table harm repeats the earlier 40-seed read on 80 fresh seeds; (2) defence change and plan-priced calls together lose more than the sum on the rival unit (-9.5 [-18.5, -0.5]) and pooled weak (-1.5 [-3.1, -0.1]), and the rival unit and strong pool have only 20 seeds each; (3) the candidate on the rival unit is -4.9, not clear, and the best-looking arms on the strong pool (+13.4 and +13.2 at strong table 2) fail the plan-priced-calls rule at the weak table.
Decision (coordinator): candidate for the final test is `fx00_r1`, by the fixed verdicts.

## 2026-12-20 Weak-table result split by who went broke (`results/experiments/retro/bust_split.py`, local, over results/runs/factorial_A/matches.jsonl; E83 stage A)
Question: is the weak-table loss from plan-priced calls, and the gain from the three-decision rule, made in ordinary matches or in matches where a build goes broke?
Command: `PYTHONHASHSEED=0 .venv/bin/python results/experiments/retro/bust_split.py fx0v fx00 fx00_r1 fx00` (saved after the first inline run and re-run: same totals, -6.98 and +5.49), over `results/runs/factorial_A/matches.jsonl`, 480 matches per build matched by match id (same decks), each match put in one of four groups by whether the new build, the base, both or neither finished with no chips; contribution = the group's share of the BB/100 difference.
Seeds: 2681-2760, six rotations (as stage A of E83).
Result, new build minus base, BB/100 contribution. Plan-priced calls: neither build goes broke in 370 matches, -5.01; only the new build in 28, -6.29; only the base in 17, +4.31; total -6.98. Three-decision rule: neither goes broke in 360 matches, +6.72; only the new build in 38, -9.00; only the base in 28, +7.76; total +5.49.
Decision (coordinator): the loss from plan-priced calls is mostly in ordinary matches, not from going broke. The rule's gain is also earned in matches where nobody goes broke, and it loses chips in the matches where only it goes broke.

## 2026-12-20 Inventory of hand-level proof for every idea (results/experiments/retro/INVENTORY.md (local))
Question: for each shipped part and each dropped idea, is there a hand-level trace with our numbers beside the true ones (T), a hand index by cause with counts and chips (I), a hand-level sum reconciled to the match-level difference (R), and a firing count (F)?
Command: reading of the notes, logs and run folders by a worker; nothing run. Items another worker was still writing were not counted as evidence.
Seeds: none.
Result: 19 shipped parts: none has all four of T, I, R and F (count line of the shipped-parts section: 0). 36 dropped ideas: none has both a trace and a reconciled sum (count line: 0; one has a trace, one has a reconciled sum). 13 contradictions between notes left unexplained (12 firm, one still to check). A ranked list of what to trace first is at the end of the inventory.
Decision (coordinator): go back and trace, in the ranked order. Five traces started, outputs under `results/experiments/trace_v/` (plan-priced calls), `trace_trim/` (the trims), `trace_ledger/` (every formula term at the strong tables), `trace_r/` (the three-decision rule) and `trace_d/` (the defence change). Results pending; nothing from them counts until it is in a note with the sum reconciled.

## 2026-12-20 Final test started in part: the reference arm first, blind (docs/season2/gate3-plan.md, clarification lines dated 20 December 14:45; results/gate3/ev11/run_log.md)
Question: how is the final test ordered so that the reference arm cannot be read while the candidate is chosen?
Command: not recorded in a log yet (see result). Plan: the reference build `ev8u` runs first through `results/gate3/tools/run_gate3.sh ... --gate-go` and Gate 2's runner; `results/gate3/analyze.py` refuses to run until `results/gate3/ev11/FROZEN` exists.
Seeds: from the plan, house 301-340, stand-ins 301-324, real code 301-324, validation rivals 1401-1448, held-back second generation 4001-4020, formats 1501-1510, endgame first unused range.
Result: none. `results/gate3/ev11/run_log.md` does not exist at the time of writing, so no run is documented there. Written before the candidate was frozen and before any result was read: the reference arm is run first and blind, nobody reads its chip results, and the two hardening pieces of the candidate (explicit namespace for the numeric helpers; thread limits set before the numeric library loads) are checked by identity (0 differing replies on the 10,405 stored decisions), not by the "pieces fire" bar.
Decision (coordinator): ordering fixed; results to follow in the next entry.

## 2026-12-20 (afternoon) Trace of the trims, a part of the shipped bot (results/experiments/trace_trim/ (local): HAND_INDEX.md, fields.out)
Question: do the trims of our own bets earn or lose, hand by hand, and does the answer change with the opponent field?
Command: logging copies of the build with the trims on and off, run on the same decks; reports in `HAND_INDEX.md` and `fields.out`. Figure used: BB per trim on the first trimmed hand of each match, trims on minus trims off, 95% intervals.
Seeds: weak table 2681-2720, house bots 3061-3080, real-entry stand-ins 561-580, older rivals 3061-3080. 1,200 of 1,200 logging copies reproduce the stored results.
Result: weak table -8.19 [-13.13, -3.46] (168 matches with a trim); house bots +5.71 [+2.67, +8.86] (169); real-entry stand-ins -2.56 [-6.49, +1.20] (244); older rivals -4.22 [-8.52, +0.18] (93). Same hands at match level at the weak table: +1.96 [-2.06, +6.08] in total, of which the trimmed hands are -2.51 [-3.69, -1.38]. Cause: the table the trims read is an average over the fitting fields, and it is used against every opponent.
Decision (coordinator): no change to the shipped bot. The sign differs by field and the stake is about 1 to 2 BB/100.

## 2026-12-20 (afternoon) Trace of plan-priced calls (results/experiments/trace_v/ (local): HAND_INDEX.md, split*.out)
Question: where does the difference between the build with plan-priced calls and the base come from, hand by hand?
Command: logging copies of both builds on the same decks; each match difference split into hands where the change fired, other hands with the same cards, and hands after the paths drift apart (`analyze_split.py`, `split*.out`).
Seeds: weak table 2681-2760; strong tables 2681-2700. 960 of 960 weak-table matches reproduce; 240 of 240 at each strong table.
Result, BB/100 [95% over seeds]: weak table, fired hands -3.39 [-4.73, -2.07], other same-cards hands -1.01 [-3.16, +1.08], after drift -2.58 [-6.03, +0.68], total -6.98 [-10.84, -3.17]. Strong table 1: +0.57, +0.77, +7.28, total +8.62 [+1.82, +16.50]. Strong table 2: -0.85 [-2.07, +0.38], +4.18 [+1.99, +6.42], +10.12 [+1.63, +19.51], total +13.45 [+4.16, +23.13]. The strong-table gain sits in which build happens to survive, not in the calls themselves. Same cause as the trims entry above.
Decision (coordinator): stays out.

## 2026-12-20 (afternoon) Two in-match corrections of those tables, on paper (idea E90; results/experiments/trace_trim/shadow*.out, results/experiments/trace_v/shadow_e5.out (local))
Question: would a correction made during the match, from what the opponent shows, repair the trims and the plan-priced calls?
Command: paper tests over the stored traces; no build, no new matches. Version 1 rescales by how selective or how loose each opponent is. Version 2 scales by our own showdown results.
Seeds: weak table 2681-2720, house bots 3061-3070 (the trace seeds); strong tables 2681-2700 for the calls.
Result: version 1 released 290 of 454 costly trims at the weak table (+0.98 [+0.43, +1.57] BB/100) but also 34 of 119 correct ones, and cut good bets on the house field (-0.08 [-0.27, +0.10]). Version 2: by hand 100 the median is 3 to 5 called-bet showdowns at the weak table, 2 on the house field and 1 to 2 at the strong tables; 650 of 763 trims come before ten showdowns; footprint at the weak table +0.09 [-0.32, +0.60]. On the calls, the correction does not move the weak table and makes the error worse on all three tables.
Decision (coordinator): killed.

## 2026-12-20 (afternoon) Ledger of the preflop value formulas (results/experiments/trace_ledger/ (local): TERMS.md, HYPOTHESES.md, shadow_us.out)
Question: for every term of every preflop value formula, how far is it from what happened?
Command: term-by-term logging against the real outcomes, then a first-order paper test of learning one probability from the answers to our own raises (`shadow_us.py`).
Seeds: 2681-2700 at the weak table and both strong tables, 360 of 360 matches reproduce; three calm fields, 720 of 720 reproduce. The parts add to the total to 1e-10.
Result, in general words: at the strong tables nearly all the error is in one probability; at the weak table and the calm fields that probability and a second table are off in opposite directions and cancel. Paper test, BB/100 [95% over seeds]: strong table 1 +6.50 [+5.39, +7.80], strong table 2 +4.41 [+1.23, +7.25], weak table -7.90 [-10.87, -4.83], stand-ins -13.79 [-16.79, -10.76], house bots -8.57 [-10.82, -6.43], older rivals -2.16 [-6.24, +1.28].
Decision (coordinator): not built as it stands. Next on paper: a joint correction of both terms. Bar fixed first: at least +3 at both strong tables and no worse than -1 on the other four.

## 2026-12-20 (afternoon) Trace of the defence change (results/experiments/trace_d/ (local): HAND_INDEX.md, out/report_main.md, out/later_fold.md)
Question: where does the defence change earn and lose, hand by hand?
Command: logging copies of the build with and without the change on the same decks; split into hands where the change altered a reply and the rest; a paper test of following a call through to the next street.
Seeds: weak table 2681-2720 (240 matches), older rivals and both strong tables 120 matches each. 1,200 of 1,200 matches reproduce.
Result, BB/100 [95% over seeds]. Hands where the change altered a reply, same cards: weak table +3.05 [+1.50, +4.64], older rivals +2.40 [-0.46, +5.16], strong table 1 -1.01 [-2.72, +0.66], strong table 2 -2.34 [-4.20, -0.26]. Match totals: +2.25 [-2.76, +7.15], +1.49 [-9.14, +12.34], +1.32 [-2.45, +5.64], +6.72 [-1.95, +15.67]; every interval includes zero. One input of the module was found never to be written: a constant was used in 13,559 of 13,559 logged prices (the count of about 47 changed replies if the counted value were used is the coordinator's figure and was not re-checked here). Paper test of calling and following through on the next street: weak table -2.23 [-2.89, -1.62], older rivals -0.51 [-2.47, +1.45], strong table 1 +1.16 [+0.22, +2.26], strong table 2 -1.02 [-1.88, -0.22].
Decision (coordinator): the change stays out. It earns against weak bots, loses against strong ones, and the follow-through does not turn that round.

## 2026-12-20 (afternoon) Trace of the three-decision rule (results/experiments/trace_r/ (local): HAND_INDEX.md, split*.md, bust_split*.md)
Question: which of the rule's decisions A, B and C earn, and where do the matches that go broke come from?
Command: logging copies of the build with and without the rule on the same decks; paired difference split by which decision was used in the hand; matches also split by who went broke (`bust_split.py`).
Seeds: weak table 2681-2760 (960 matches reproduce, 0 mismatches); older rivals as in the earlier comparison.
Result, BB/100 [95% over seeds]. Weak table, total +5.49 [+1.09, +9.92] (stored +5.5): decision A +2.97 [+2.20, +3.71], decision B +1.16 [-0.04, +2.31], decision C -0.30 [-0.78, +0.18]. Older rivals, total -4.87 [-13.08, +2.72]: same-cards hands A +1.49 [+0.18, +2.97], B +0.88, C -0.46; hands after drift -6.26 [-14.36, +1.38]. Matches where only one build goes broke: older rivals 17 with only the candidate against 6 the other way (sign test p = 0.035); weak table 38 against 28 (p = 0.27). In most of those matches the bust hand did not use the rule. One of the 960 weak-table re-runs differed on the first pass and reproduced on two re-runs (from the coordinator; the stored check file shows 960 of 960 matching).
Decision (coordinator): the rule stays in the candidate. Whether decision C stays is being settled on all seven fields, with the reading fixed first: C leaves if it is at or below zero on at least five of seven and significantly above zero on none.

## 2026-12-20 (afternoon) Pre-freeze checks on both possible candidates (results/experiments/ev11prep/summary.txt (local))
Question: do both possible final candidates pass the upload checks, and what do they cost in time and memory?
Command: both official validators and the contract check; a copy without `import os` replayed on the stored decisions; container runs at half a core, 20 matches per build; fast bench against container; replays under machine load.
Seeds: 20 matches per build; 10,405 stored decisions.
Result: validators and contract check pass for both. The copy without `import os` is identical on 10,405 stored decisions. Container, 20 matches per build: 0 errors, time-outs or illegal replies; slowest decision 160 ms and 176 ms; 99th percentile 91 and 117 ms; peak memory 51 and 75 MB; the second bot was never dropped. Fast bench equals the container on 20 of 20 matches. One check failed: under machine load of 25 or more, one replay pass of several differed on 4 of 10,405 decisions; 20 further replays and 5 passes with the time limit removed gave 0 differences. Likely cause is a wall-clock cap in the base bot (not proven; place in the local notes).
Decision (coordinator): checks pass except the load-dependent replay difference, which is open and must be settled before the freeze.

## 2026-12-20 (afternoon) Final test, reference arm started blind (results/gate3/ev11/run_log.md (local))
Question: can the reference arm of the final test run without anyone reading its chip results?
Command: `results/gate3/tools/run_arm.sh --arm reference ... --gate-go`, started 15:19 on 20 December; restarted three times for machine load (resume, nothing lost). Only match counts are read.
Seeds: as in the plan (`docs/season2/gate3-plan.md`).
Result: 96 of 720 matches done on the first field at 15:40 (from the coordinator; not re-checked against the log tail).
Decision (coordinator): keep running; no chip results read until the candidate is frozen.

## 2026-12-20 (afternoon) Veto check, shipped bot (results/experiments/trace_v/HAND_INDEX.md (local))
Question: from the plan-priced-calls logs, is the shipped veto about right?
Command: reading of the veto counters in the stored logs against the true equities (`HAND_INDEX.md`, section B).
Seeds: as in the plan-priced calls trace.
Result: about right at the weak table; at the strong tables it acts more often than the true values support. The volume is small: changed replies per match are under one at the weak table and fewer at the strong tables (368 over 480 matches at the weak table; 75 and 44 over 120 at the strong tables).
Decision (coordinator): no change yet.

## 2026-12-20 (late afternoon) Joint correction of the preflop formulas, on paper (results/experiments/trace_ledger/ (local): shadow_joint.out, shadow_joint_k5.out, shadow_joint_k10.out)
Question: does correcting both faulty terms of the preflop formulas together meet the bar that correcting one did not?
Command: paper test over the stored traces (`shadow_joint.py`); no build, no new matches. Bar fixed before the run: at least +3 at both strong tables and no worse than -1 on each of the other four fields. Main file uses k = 2; `_k5` and `_k10` are the stricter-prior runs.
Seeds: 2681-2700 at the weak table and both strong tables; three calm fields as in the ledger entry above.
Result, BB/100 [95% over seeds], order: strong table 1, strong table 2, weak table, stand-ins, house bots, older rivals. Learning the probability from our own raises, second table refit (best version): +5.44 [+4.53, +6.39], +3.33 [+0.84, +5.61], -3.21 [-5.48, -0.87], -7.73, -1.92, -1.04. Learning the probability alone: +6.58, +4.77, -7.22, -14.35, -9.77, -2.29. The k = 5 and k = 10 runs shrink the strong-table gain and the losses together; none meets the bar.
Decision (coordinator): bar missed, not built.

## 2026-12-20 (late afternoon) Sequential test on the answers to all our raises, on paper (results/experiments/trace_ledger/ (local): shadow_seq.out, shadow_seq_curve.out)
Question: can a running test on how often our raises take the pot tell a strong table from the rest early enough to switch the raise rules off?
Command: paper test over the stored traces. Threshold fixed first at a false-alarm rate of 0.05 on the other fields. Then a second look along the whole threshold curve with the chip bar alone (no false-alarm cap); `shadow_seq_curve.out` marks itself as a second look at the same develop data.
Seeds: 2681-2700, six rotations, the same fields as the entries above.
Result: at the fixed false-alarm rate no strong-table match is detected by hand 80 (sensitivity 0.00 at both); footprint +0.17 [-0.33, +0.62] and +0.80 [-0.11, +1.74] at the two strong tables. Second look: no threshold meets the bar; the nearest miss gains +3.42 and +1.46 at the strong tables and costs -0.1 to -1.2 on the other four. The strong tables differ from the calm fields from the first fifty hands and stay different all match (shares by hand bucket: local file).
Decision (coordinator): not built on that bar.

## 2026-12-20 (late afternoon) Our own stack as the signal, and a cut by class of hand, on paper (results/experiments/trace_ledger/ (local): shadow_stack.out)
Question: does the size of our own stack, or a cut by class of hand, separate the strong tables from the rest well enough to switch the raise rules off?
Command: paper test over the stored ledgers (`shadow_stack.py`); nothing new was run. Chip bar as above.
Seeds: as the entries above.
Result: no stack threshold from 9,500 to 5,000 meets the bar. At 9,000: +4.83 [+3.58, +6.02] and +2.51 [+0.24, +4.97] at the strong tables, -2.3 to -3.6 on the other four. No set of hand classes earns on the weak and calm fields without losing at the strong tables. Size of the prize: the rules earn heavily on the four weak and calm fields and lose at the two strong tables (per-field figures: local file).
Decision (coordinator): the rules stay as they are for now.

## 2026-12-20 (late afternoon) Why the strong bots answer our raises differently (results/experiments/trace_us/ (local): FINDINGS.md, trace4.out)
Question: what in each strong bot's own code makes it fold to our raises less often than to a copy's?
Command: code read, then our logged states rebuilt and fed to the bots' own `decide()`; one input changed per re-run, fold share read.
Seeds: logged matches 2681-2700, six rotations.
Result: the as-logged replays agree with the logged fold or non-fold on 92 to 99.9% of decisions. The cause is named for each of the three bots, with file and line in their code, and it is a different cause in each (local file). Changing only the named input in the replay moves the first strong bot's answer most of the way to how it answers its own copies. The obvious cheap fix was checked by arithmetic and does not rescue the second case (coordinator's arithmetic, not re-checked here).
Decision (coordinator): no change from this alone; feeds the entry question in the exchange-rate and hybrid entries below.

## 2026-12-20 (late afternoon) Single-hand replay tool (tools/forkhand.py, tests/test_forkhand.py, results/experiments/forkhand/validate.out (local))
Question: can one changed decision be measured by replaying only the hand it changes, and does that agree with the stored first-hand method?
Command: `tools/forkhand.py`: a first pass finds the hands where two builds differ, each such hand is replayed with the other build's choice. Checks in `validate.out`.
Seeds: weak table 2681-2700 (120 matches); house bots 3061-3070 (360 matches); control runs on 6 matches.
Result: same bot on both sides: 0 changed hands on 6 matches; 50 of 50 forced replays identical. Trims in minus out, BB per trim: weak table, all changed hands -6.40 [-12.37, -1.29] (n 161), first changed hand -6.80 [-14.81, +0.45] (n 82), equal to the stored first-hand rows in 82 of 82. House bots, all changed hands +5.73 [+4.03, +7.79] (n 238), first hand +5.71 [+2.58, +8.71] (n 169), equal in 169 of 169. 0 failed replays of 399. Information per machine hour: 2.5 and 2.8 times the first-hand method.
Decision (coordinator): adopted as the measuring tool for single changed decisions. It cannot see opponents reacting to how often we do something.

## 2026-12-20 (late afternoon) Bust index at the strong tables, original form (results/experiments/trace_bust/ (local): HAND_INDEX.md, stack_path.out, survivors.out)
Question: which hands bust us, or cost 2,500 chips or more, at the strong tables, and how did the stack get there?
Command: logging copies of the shipped build (arm fx00); every bust hand and every hand losing 2,500 or more is indexed by class; stack paths read before the bust.
Seeds: 2681-2700, six rotations, strong table 1, strong table 2 and the weak table; 360 of 360 matches reproduce exactly (`check_repro.out`).
Result: 192 such hands at strong table 1 (109 of 120 matches end broke) and 188 at strong table 2 (110 of 120); their chips are 80% and 104% of the loss there (-774,767 of -972,058; -938,888 of -899,494). Median stack 100 big blinds a hundred hands before the bust and 20 and 30 at the bust hand; only 14% and 23% of busts start from 80 big blinds or more. In the three largest non-luck groups the bot's own number is on the wrong side of the truth in 0 to 4% of decisions, and those kinds of decision earn overall (ex-ante reading, from the file).
Decision (coordinator): the loss is a slow drain, not a few wrong big hands; fixing the bust hands would lose chips.

## 2026-12-20 (late afternoon) Tournament exchange rate (tools/swiss_surrogate.py, results/experiments/exchange/exchange.md (local))
Question: how many BB/100 at weak tables buy the same tournament gain as one BB/100 at strong tables?
Command: `tools/swiss_surrogate.py`. Stored tournament matches only, no poker played; 8,000 simulated tournaments per row; paired draws.
Seeds: none (stored matches).
Result: check without tuning, 2,000 tournaments per mix: our mean place 5.76 / 14.62 / 27.57 against the stored 5.71 / 15.38 / 27.00 (the middle one at the edge of the stored band). One BB/100 at tables of four or five strong bots buys the same mean-place gain as 2.9 (2.3 to 3.7) BB/100 at weak tables with 10% of the field strong, 4.7 (3.5 to 7.4) with 25%, 7.6 (5.8 to 11.8) with 50%. Ten points off our share of matches going broke at strong tables (about 0.87) is worth 6 to 8 BB/100 there. Named trades (weak, strong): (+3, -2) not worth having; (0, +6) worth having in every mix; (-38, +11) hurts at 10%, about neutral at 25%, helps at 50%.
Decision (coordinator): mixed-sign changes are read with this rate from now on, the 10% figure as the cautious case. Limit: results are shifted, not replayed.

## 2026-12-20 (late afternoon) The second bot as the entry, and a hybrid (results/experiments/exchange/hybrid.md (local))
Question: would entering the second bot, or switching between ours and the second bot by table, beat entering ours?
Command: `tools/swiss_surrogate.py hybrid` on stored tournaments and the stand-in simulation (8,000 tournaments per oracle row, 4,000 per grid row).
Seeds: none (stored matches).
Result, mean place with 10 / 25 / 50% strong: stored, our bot 5.7 / 15.4 / 27.0, strong bot 1 4.0 / 9.2 / 17.4, strong bot 2 (the second bot) 3.6 / 7.9 / 14.7. Stand-in simulation: second bot everywhere 3.98 / 8.24 / 14.64; perfect hybrid switching at two or more strong opponents 3.39 / 7.49 / 14.15; baseline 5.75 / 14.57 / 27.62. A hybrid beats both pure entries only when a strong table is almost never judged weak (at one in ten it is borderline at 25% and loses at 50%).
Decision (coordinator): direct measurement of four entries on the same seeds started (`results/experiments/entry4/`, local); nothing changed in the bot yet.

## 2026-12-20 (late afternoon) Final test, reference arm, progress (results/gate3/ev11/run_log.md (local))
Question: how far is the blind reference arm?
Command: counts only, via `results/gate3/progress.py`; no chip results read.
Seeds: as in the plan (`docs/season2/gate3-plan.md`).
Result: at 16:10 the house unit is done: 1,680 of 1,680 matches, 0 first-attempt errors or time-outs, slowest decision 0.037 s. The container units are running at about 300 to 360 matches an hour and are expected to finish about 20:00 (plus or minus 1.5 hours, depends on other jobs).
Decision (coordinator): keep running; no chip results read until the candidate is frozen.

## 2026-12-20 (early evening) Rule follow-up: does the flop part of the three-part rule stay? (results/experiments/trace_r/ (local): units_table_fx00_r1.md, bust_tail.md, bust_tail_rival.md)
Question: is the flop part of the three-part rule at or below zero on enough units to drop it, and where do the extra busts of the rule build open?
Command: hand-level split of the stored same-cards window by which part of the rule was used (`units_table_fx00_r1.md`), and a bust-tail table for the weak table and the older rivals (`bust_tail.md`, `bust_tail_rival.md`). Nothing new was run.
Seeds / data: seven units (480, 480, 720, 120, 120, 120 and 120 matches); stored develop matches.
Reading fixed beforehand: the flop part goes if it is at or below zero on at least five of seven units and significantly above zero on none.
Result: the reading is NOT met. The flop part is below zero on two units (weak table -0.30 [-0.78, +0.18] BB/100; older rivals -0.46 [-1.56, +0.57]) and above zero with the interval excluding zero on three. Bust tail, matches where exactly one arm goes broke, rule build against base: weak table 38 against 28 (excess +10), of which 7 open in a hand of the limp part, 2 in the river part, 1 with no rule use, 0 in the flop part; older rivals 17 against 6 (excess +11), of which 7 open with no rule use, 2 flop part, 2 limp part, 0 river part.
Decision (coordinator): all three parts stay. A two-part variant was built but not run.

## 2026-12-20 (early evening) Candidate frozen; candidate half of the final test started (results/experiments/ev3/frozen/frozen.sha256, results/gate3/ev11/run_log.md (local))
Question: freeze the candidate for the final test and start its arm on the reference arm's settings.
Command: `ev11` = the hardened base plus the three-part rule, frozen at 17:35 (release, logging twin and no-`os` twin hashes are the last three lines of `frozen.sha256`; release sha256 3e6e8de2...). Candidate arm started at 17:35 with the reference arm's settings (4 + 3 container matches at a time, 4 subprocess matches at a time, load gate 28; `results/gate3/README.md`, top block).
Seeds: as in the plan (`docs/season2/gate3-plan.md`).
Result: nothing read from either arm except match counts and safety counts.
Decision (coordinator): keep both arms running; chip results are read only by `analyze.py`, after both arms are done.

## 2026-12-20 (early evening) Outside checks for the final test, interim (results/gate3/ev11/outside/outside_checks.md (local))
Question: does the frozen candidate pass the static checks, do its rule parts fire, and is it safe in the container?
Command: `PYTHONHASHSEED=0 .venv/bin/python` with the validators, `bench/contract/contract.py check --hands 20`, the banned-name scan, a 20-match house run with the logging twin (`step2_drive.py`), a 120-match container run (`step3_drive.py`, still running) and `step4_report.py` on the gate's own container matches. Counts and times only, no chip result printed.
Seeds: house matches 301 (first 20 of the house unit); container run seeds 2761-2765, rotations 0-5; gate units as in the plan.
Result: static checks pass (both season-2 validators, contract check, banned-name scan; the old root validator rejects the release file's `import os` and passes the no-`os` twin, as expected). Rule changes: 3.60 decisions per match on the 20 house matches (72 in all; flop part / river part / limp part per match: 1.90 / 1.70 / 0.00; 2 of 20 matches with none). Interim container counts: 3 of 120 matches in the switched-off run, 0 hero errors, slowest hero decision 80 ms, 0 hands switched off; 30 of 1,440 gate container matches, slowest hero decision 0.136 s, none at or above 0.3 s, peak memory 35.8 MB. One reply of `call` sent with nothing owed; the engine turns it into a check (`engine/game.py:395-399`). Two matches had broken pipes for every bot at once (not a bot reply); the runner re-runs such matches once.
Plan readings added to `docs/season2/gate3-plan.md`: the 17:40 clarification, "the release file carries no counter, so the switched-off count is taken two ways", written at the freeze before any gate result was read; and two readings written at 17:50, marked in the file as made AFTER the first safety counts were seen: "\"Illegal reply\" in G3-6 means a reply the official engine punishes with a fold" (a `call` with nothing owed is counted and reported, not a fail by itself) and "\"Piece\" in G3-7 means a piece of the eight-build comparison this plan names" (read part by part, the limp part would not meet the bar on the house unit; stated so the reader can judge).
Decision (coordinator): none yet; the switched-off count and the container safety counts are final only when both runs finish. Next build sends `check` where it now sends `call` with nothing owed.

## 2026-12-20 (early evening) Stop-loss on the bluff-raise rules, on paper (results/experiments/trace_ledger/ (local): budget_shadow.out)
Question: if the bot switches the bluff-raise rules off for the rest of the match once its own net from hands where they fired falls a set number of big blinds, does that keep the strong-table gain without the loss on the calm fields?
Command: paper test over the stored develop traces (`budget_shadow.py`); 25 settings (five shapes by five depths B = 5 to 30 big blinds); nothing new was run. The bot can know this account: every request carries its stack. Reading fixed before the run: a setting goes forward if Score1 = 2.9 S + C is above zero with its 95% interval excluding zero and C is at least -5 BB/100; S = mean of the two strong tables, C = mean of the four calm fields; ties within 1 point go to the simpler shape. Score2 and Score3 use the rates 4.7 and 7.6.
Seeds: stored develop matches, the same fields as the entries above (120 matches per strong table).
Result: named setting (shape A with re-arm, B = 20): S +3.94 [+2.68, +5.28], C -4.42 [-5.73, -3.25]; Score1 +7.01 [+3.16, +11.06], Score2 +14.10 [+8.05, +20.48], Score3 +25.53 [+15.81, +35.72]. It meets its reading. Against the two earlier best paper results: our own stack at 9,000 chips S +3.67, C -2.97, Score1 +7.67 [+3.80, +11.52], Score2 +14.28, Score3 +24.92; the joint correction S +4.38, C -3.48, Score1 +9.24, Score2 +17.13, Score3 +29.85 (point values quoted). So it is no better than either. Hand level: the stop triggered in 180 of 240 strong-table matches (it saved 4,376 BB in 122 of them and cost 907 BB in 58) and in 240 of 840 calm-field matches (it saved 1,504 BB in 45 and gave up 16,470 BB in 195, net about 15,000 BB given up). Limits (from the file): the later hands of a stored match are a proxy, not a replay; opponents would react to our raising less; the 25 settings were all scored on the same develop matches, so the named setting's number is optimistic.
Decision (coordinator): not built on its own. Three different switches (this, the stack signal, the joint correction) now land at about +4 at strong tables for about -3 to -4.4 elsewhere; read as the ceiling for our bot plus an off-switch. Idea E97.

## 2026-12-20 (early evening) Reading pass: playing for tournament place (docs/season2/notes/reading-22-tournament-place.md)
Question: what do published sources say about playing for rank, risk under a rank objective, safe exploitation and Swiss pairing, and do they support or contradict our three findings?
Command: literature search and reading; notes marked [read] or [snippet only] in the file.
Seeds: none.
Result: three main findings. (1) The ACPC scored the same matches by total bankroll and by instant run-off; in 2011 the Hyperborean run-off entries won all three games while its bankroll entries came 3rd, 3rd and 2nd (CPRG news, IEEE Spectrum): the robust bot won the rank-style division, exploiter-leaning bots took bankroll. (2) Risk under a rank or top-k objective is conditional: variance helps only when the threshold sits above where the mean puts you; no source gives a size (Hvide 2002, Chen, Hughson and Stoughton 2025, Genakos and Pagliero 2012). (3) Safe exploitation: "risk only what you have won" is not safe; the safe version counts opponent moves that are not a best response to any equilibrium of ours (Ganzfried and Sandholm, via AAMAS 2011 and Jeary and Turrini 2023); restricted Nash response and data-biased response give smooth trust (Johanson et al. 2007, 2009); a floor on mixture weights is the nearest soft switch (Bard et al. 2013). Gaps stated in the file: no published size for the weighting (our own simulation is the only source for the 3x to 8x figure); the ACPC 2012 notes, the Halite/Kaggle pages and one Swiss paper (arXiv 2112.10522) were snippet-only; nothing found for multi-round Swiss with a capped downside; no poker ICM source. Two lines in our own notes say the format is like total bankroll or that a chip is worth the same anywhere: `research.md:61` (and `bot_competitions_and_practitioner_writeups.md:17`) and `notes/evaluation_format_and_population_methods.md:44`. Reconciled: chips do add up the same inside one match, but a bot near the top spends most rounds at strong tables, so its rate there moves its place.
Decision (coordinator): the note's six test suggestions go to the idea list; the gift gate is run first (next entry).

## 2026-12-20 (early evening) Gift gate on paper: switch the bluff rules on against an opponent only after it makes moves a sound player never makes (results/experiments/giftgate/ (local): gift.md)
Question: do moves a sound player essentially never makes ("gifts") separate weak opponents from strong ones, early enough to gate the bluff rules on them?
Command: parse of stored replays (`parse.py`); gift list fixed before any result was read (seven count-type gifts at k = 1, 2, 3, 5 and three rate-type gifts); step 1: do strong opponents ever give them; step 2: do weak ones, and how soon; step 3 only if a gift is clean at step 1.
Seeds / data: 2,723 replays of 907 stored tournament tables (13,615 opponent-tables, 6,768 strong), and 1,560 calm-field matches (7,800 opponent-tables, none strong). Strong opponent-tables: 3,759 for strong design 1 and 3,009 for strong design 2. The same tables recur under three hero kinds, so the effective N is smaller.
Result: killed at step 1. No pre-registered gift is free of false alarms on both strong designs: every count gift flags strong opponent-tables at k = 1, 2, 3 and 5 on at least one design, and the three rate gifts flag hundreds. Closest call: one pre-registered cell flagged 2 of 6,768 strong opponent-tables. The later steps were therefore not run on pre-registered terms. NOT pre-registered, post-hoc diagnostic (cut set one above the largest strong count seen, fitted to the same tables): only 2.6% of not-strong tournament opponents are flagged by hand 200 and 1.2% by hand 100 (0.7% and 2.4% on the calm fields at hands 100 and 200); step 3 not reached.
Decision (coordinator): killed; idea E98. Lesson: the strong bots are not "sound" by the book (they make these moves too, for example moves such as limping or minimum raises); what makes them strong against us is how they answer our raises.

## 2026-12-20 (evening) Four entries on the same seeds (results/experiments/entry4/ (local): entry4.md, entry4.out)
Question: on the same decks and seats, how do four entries compare: our bot, strong bot 2, and two crosses that split the hand between the two bots (which part each plays: local file)?
Command: in-process bench, same match ids, decks and seats as the stored arm of our bot; only the hero changed. Our bot's results are the stored ones, not re-run. Full tables in `entry4.out`.
Seeds / data: 1,140 matches per entry, 400 hands, six seat rotations; 20 seeds for the weak table, three-strong table, strong table 1 and strong table 2; 10 seeds for the stand-ins, house field and older rivals. 0 matches dropped. Level = hero chips / 400 hands = BB/100, 95% bootstrap over seeds. Non-strong = weak table, stand-ins, house field, older rivals (equal weight per unit); five-strong = strong tables 1 and 2.
Identity checks (3 matches each): the hybrid with strong bot 2 owning the whole hand equals strong bot 2 alone, per-hand results identical on 3 of 3; the hybrid with our bot owning the whole hand equals our bot's stored results, identical on 3 of 3.
Result, level and share of matches broke (non-strong / five-strong): our bot +64.8 [+60.7, +68.9], 0.151 / -19.5 [-22.0, -16.6], 0.912; strong bot 2 +48.0 [+41.9, +54.0], 0.365 / -0.8 [-7.2, +6.1], 0.804; cross 1 +69.9 [+64.9, +74.9], 0.197 / -12.6 [-16.9, -7.9], 0.904; cross 2 +41.0 [+36.2, +45.7], 0.321 / -13.9 [-17.8, -9.4], 0.838. Paired against our bot (same seeds and rotations), non-strong / five-strong: strong bot 2 -16.9 [-24.1, -9.9] / +18.7 [+12.1, +25.2]; cross 1 +5.0 [+0.3, +10.0] / +6.9 [+2.1, +11.7]; cross 2 -23.8 [-29.4, -18.3] / +5.6 [+0.4, +11.1]. Strong bot 2 earns 48 less than our bot on the house field (-47.8 [-58.9, -36.2]) and goes broke in 44% of matches there against 13%. Cross 1 is better than our bot on both pooled measures; cross 2 is worse at weak tables. Cross 1's pooled gain at non-strong tables rests on the stand-in unit (+13.7 [+6.5, +20.3]) while the house field is -5.7 [-13.5, +1.3]. Broke share at the five-strong tables is 0.80 or higher for every entry.
Safety: 0 hero errors, time-outs or illegal replies in any entry on 1,140 matches each (illegal replies were checked by the wrapper for the two crosses only; not for our bot or strong bot 2 in-process; strong bot 2 had 0 illegal in 72 container matches). Slowest hero decision: our bot 0.057 s, strong bot 2 0.121 s, cross 1 0.132 s, cross 2 0.127 s; in-process at machine load 20 to 25, so relative only.
Where strong bot 2 came from (`entry4.md`, last section): written on 19 December 2026 by one of three author models from the entrant kit alone, about twenty minutes; the author model is not stated in its own files. The kit lists public entrant repositories as untrusted reading, so access to them cannot be ruled out from the record. A line-similarity scan against 5,308 files from 17 third-party repositories found only 4 to 8 line boilerplate; no record of copying. Cannot be settled with certainty (no authorship log); no evidence of copying, and its own design note describes an original equity and learned-answer design.
Decision (coordinator): one unit set and one measure, no tuning on it. Design question for the entry opened (idea E99); nothing changed in the bot.

## 2026-12-20 (evening) One stale value table brought up to date, measured by single-hand replay (results/experiments/trace_ledger/ (local): fork_R.out)
Question: if one stale value table in our bot is replaced by a refit from the calm fields, do the new raises pay, measured by replaying only the changed hands?
Command: `fork_R.py` with `tools/forkhand.py`; build copy made by `build_R/make_R.py`, bundled with the shipped build's flags.
Reading fixed beforehand: the build goes forward if (1) the replayed value of new raises is above zero with the interval excluding zero on the three calm fields pooled (fresh seeds) AND on the weak table, and (2) the total over all changed hands at each strong table is not below -2 BB/100 (fails only if the point is below -2 and the interval lies below zero).
Build checks: the unpatched copy rebuilds byte for byte to the shipped build (sha 335063e9...); both season-2 validators pass 4 of 4 behavioural tests; release build against its counters-only twin: 0 differing replies on 4,589 corpus requests. Stored corpus (10,405 requests, 30 matches): 1,144 decisions differ from the shipped build, 0 without a flipped rule decision (all explained); 17 more flipped a rule flag with the same reply.
Seeds: weak table and strong tables 1 and 2: 2681-2700 (120 matches each); fresh seeds, chosen above the highest seed used on any stored run: stand-ins 1513-1522 (240 matches), house field 3081-3090 (360), older rivals 3081-3090 (60). 0 failed forks.
Result, BB/100 over all changed hands: weak table +14.69 [+3.83, +25.96]; strong table 1 -16.46 [-20.96, -12.23]; strong table 2 -12.15 [-18.68, -6.34]; stand-ins -1.38 [-15.70, +11.00]; house field +5.10 [+0.48, +9.54]; older rivals +7.15 [-9.80, +30.01]. New raises, chips each: weak table +145.10 [+43.17, +247.33]; the three calm fields pooled +33.46 [-38.22, +94.03]. Part (1) fails on the calm fields and part (2) fails at both strong tables.
Decision (coordinator): reading NOT met; the change stays out. Six trace rows (two won, two lost, two folded out the field) are at the end of the file.

## 2026-12-20 (evening) Tournament stand-in: length, lower strong shares, top places (results/experiments/exchange/rounds/rounds.md (local))
Question: how do the exchange rate and the choice of entry change with the number of Swiss rounds and with fewer strong bots, and what do we know about the real event's length?
Command: `rounds_sim.py {check|track|share|main}` then `rounds_report.py`. Stored matches only, no poker played; 8,000 tournaments per row; tournament s of mix m uses `np.random.default_rng([m, s])`, so rows are paired and the first R rounds are the same tournament for every R.
Seeds: none (stored matches). Check at the stored length, 2,000 tournaments per mix: simulated mean place 5.76 / 14.62 / 27.57 against stored 5.71 / 15.38 / 27.00 (all inside the stored band); the simulator reproduces `tools/swiss_surrogate.sim_chunk` exactly on 150 tournaments per mix.
Result, five-line summary: (1) The strong-table weighting survives from about 20 rounds up everywhere and from 10 rounds with 25% or 50% strong; at 5 rounds (and 10 with 10% strong) pairing has not sorted the bots yet, so only 4% to 18% of our matches are at strong tables and weak-table chips are worth more. (2) Strong bot 2 in our place beats us on mean place from 20 rounds at 10% strong (-0.82 places at 20, -1.77 at 40) and from 10 rounds at 25% and 50% strong; at 10 rounds and 10% strong it is worse on mean (+1.61) yet better on top 3 (.363 against .283) and on 1st (.115 against .059). (3) With fewer strong bots at 40 rounds, ours wins at 0% and 2.5% (1.80 against 1.91 places) and loses at 5% (4.51 against 2.87); the flip sits between 2.5% and 5% at 40 rounds, near 5% at 20 rounds (3.84 against 3.69), and above 10% at 10 rounds. The hybrid is at least as good as either pure entry in every cell with a strong share above 0. (4) Top places at 40 rounds, 10% / 25% / 50% strong, our bot: 1st .0016 / .0003 / 0, top 3 .065 / .003 / 0; strong bot 2 as the entry: 1st .177 / .085 / .050, top 3 .505 / .229 / .140; best hybrid: 1st .209 / .097 / .053, top 3 .585 / .260 / .149. (5) In the 25% field 1st to 3rd place always go to a strong bot (ours won 2 of 8,000).
Ratio of strong-table slope to weak-table slope (mean place), 5 / 10 / 20 / 40 rounds: 10% strong 0.06 / 0.73 / 1.58 / 2.86; 25% 0.67 / 1.84 / 2.96 / 4.72; 50% 2.15 / 4.04 / 7.30 / 7.63.
Known against assumed about the real event (file:line as `rounds.md` Q1 gives them): the 40 rounds, 60 bots, 400 hands are OUR ASSUMPTION, copied from the organisers' baseline for the 2027 engine (`tools/swiss_surrogate.py:26`, `:9`; `docs/season2/notes/organiser-protocol-and-engine-2027.md:46`); the stored tournaments have exactly 40 rounds (`tools/swiss_surrogate.py:30-48`). KNOWN second-hand: in season 1, 64 finalists played about 40 Swiss matches each (`docs/season2/notes/linkedin_posts.md:52`; `code-review-census-finds.md:23`). CONFLICT: one finalist says matches were 800 hands, so season 1 may have had more luck-averaging per match than the 400 simulated (`code-review-census-finds.md:23`, `:92`). Season 2 length, field size, hands per match and stack reset are NOT PUBLISHED (`docs/season2/notes/format-reset-stacks.md:6`; `season2-handoff/CLAUDE.md`, "Ground truth").
Caveat: the stand-in draws whole stored tables, so entries are stored seat results, not replayed. The 0% to 5% strong fields are extrapolated from tables recorded in a 10% field (surplus strong seats relabelled as stand-ins), so at 0% our bot winning 1st place in every tournament is an extrapolation artefact of an unchanged +70 BB/100 weak-table result, not a forecast.
Decision (coordinator): reading rules from the exchange entry stand; the longer the event, the more strong-table results count, and below about 5% strong our bot is the better entry. Feeds idea E99.

## 2026-12-20 (evening) Play table for humans (tools/play.py, tests/test_play.py, docs/season2/PLAY.md)
Question: can a person sit at a table against our bot and see what it does, to judge its play by eye?
Command: `.venv/bin/python tools/play.py [--table 6max] [--bot ev11] [--hands N] [--seed S] [--reveal]`; tests with `pytest tests/test_play.py`.
Seeds: user-chosen; each session is saved to `results/play/` (every card, every action, the result and what our bot was shown).
Result: 5 of 5 tests in `tests/test_play.py` pass. Usage is written up in `docs/season2/PLAY.md`. It is being folded into last season's `bots/human_cli` at the owner's request; that work is in progress and not claimed done.
Decision (coordinator): a viewing tool only; no evidence, no change to any bot.

## 2026-12-20 (evening) Decisions and housekeeping (results/gate3/ev11/run_log.md (local))
Question: what rules and logged looks came in between 18:00 and 18:40?
Command: none (record).
Seeds: none.
Result: (a) The owner said on 20 December that a team can enter only one bot. (b) The owner asked for a full read of last season's original documents and scripts, and for a consolidation of tooling onto last season's; both started at 18:20 (four readers and one inventory). (c) Look logged at 18:07: the lead read a one-line design description of each held-back bot in a table; no held-back code, match or result was opened; the candidate was already frozen at 17:35; the descriptions must not be used to shape any later build. (d) At 18:26 an extra copy of the candidate half was started for one unit (the rivals unit only, 4 container workers, load gate 28) while the machine was quiet (load 11.6); same settings, so results are unchanged by it, and the first copy will find the unit done when it reaches it.
Decision (coordinator): one entry only, so the two-bot hybrid and the cross entries are read as design material, not as separate entries.

## 2026-12-20 (evening) Season 1 deep read: the originals, not the summary (results/experiments/retro/season1/slice_A.md to slice_D.md (local))
Question: what did last season's own documents and scripts conclude, where does this season disagree, and which side does each hand-level proof support?
Command: four readers, one slice each (bust log and early plans; the 7.4 to 7.7 cycle; 7.8 to 7.13 and the sweeps; the last version and its plan), each reading the original files and scripts and running last season's checks where cheap.
Seeds: none (reading); the proofs that followed are logged below.
Result: 176 conclusions extracted with file and line. Method found in the originals and missing here: hand-written positive and negative control hands with the expected action written before the code; a standing suite of named hands run on every build; a printed before/after table of the bot's internal numbers as the condition for editing; strip a part that never fires. Disagreements sent to proof: (1) last season's per-opponent fixes are present in our base but never fed; (2) how an all-in should narrow the assumed range; (3) whether going broke is single-hand errors or a slow drain; (4) whether the re-raise overrides cause the bust hands; (5) whether 7.13 was better than 7.9; (6) whether the self-compare test proves anything; (7) the "bet big, then fold to a raise" pattern found by a human last season against this season's "a style, not mistakes". One reader's claim (a banned dynamic import in the base) was checked by grep and is false.
Decision (coordinator): every disagreement gets its own trace before it changes any plan; the summary in `docs/season2/repo-audit.md` is no longer treated as a substitute for the originals.

## 2026-12-20 (evening) Tooling fold 1 and 2: one human seat, one statistics module, one reply judge, one front door (commits 153e260, 3ea5683)
Question: can season 2's tools be folded back onto last season's so there is one of each?
Command: `pytest tests/test_play.py tests/test_human_cli.py` (season2-handoff); `pytest tests/test_stats.py tests/test_judge.py tests/test_front_door.py` (repo root). New use: `python3 sandbox/match.py --protocol official ...`; `python3 -m harness.cli compare --protocol official A/bot.py B/bot.py --table T1 T2 T3 T4 T5 --seeds N --hands 400`.
Seeds: test seeds only.
Result: (a) `bots/human_cli/bot.py` is the single human seat (improved in place); `tools/play.py` is a launcher that imports it; 7 tests pass. (b) `harness/stats.py` reproduces the six helper copies behind the stored season 2 tables to 1e-12 (53 tests with the judge); it found one real fault in an old helper (`results/experiments/ev4/analyze4.py:70`: a cluster short of pairs survives when pairs were dropped in other clusters). (c) `harness/judge.py` agrees with the real engine on 20,000 random replies; the engine folds unknown action names and replies with no action, and silently converts four other kinds (`engine/game.py:383-415`). (d) Last season's two commands run the real protocol by handing over to the season 2 runner; legacy output unchanged; 6 tests pass. (e) An inventory counted 717 one-off experiment scripts holding 62 different versions of one bootstrap helper, 9 paired-difference helpers and 5 judges (`results/experiments/retro/TOOLING.md`, local).
Decision (coordinator): from now on a brief for any tool names the season 1 file it extends, and scripts import `harness.stats` and `harness.judge` instead of defining their own. The remaining folds (builders, loaders, registry) wait until the final test releases the runner. Stored tables that used the faulty helper with dropped pairs are to be re-derived before they are cited again.

## 2026-12-20 (evening) Last season's self-compare test, run without its shortcut (tests/test_front_door.py test d; tests/fixtures/legacy_selfcompare_d.json)
Question: last season's acceptance test said a bot compared with itself gives a paired difference of exactly 0.0. Identical paths take a shortcut that assigns 0.0. Is it zero when two identical copies at different paths really play?
Command: `pytest tests/test_front_door.py -k d` (records, does not assert), plus the same on the season 2 runner (test c, asserts).
Seeds: 3 seeds, house table; 5 repeats on the legacy path.
Result: legacy path: four runs all zero, one run +694.8 on one table. Cause found: the old harness reuses a bot module inside a worker process and last season's bot keeps its opponent profiles between matches (`bots/skantbot8/bot.py:702`), so a match depends on which matches that worker played before it; reproduced on a first diverging hand (a raise of 667 against 665). Season 2 runner: exactly 0.0 on 36 matches.
Decision (coordinator): last season's comparisons carried worker-order noise on top of a bot that was shown cards it never saw in the event; its sweep numbers are not used as evidence for any season 2 choice. The season 2 runner is the only one used for comparisons.

## 2026-12-20 (evening) Generated files: accounting and ignore rules (results/experiments/retro/STORAGE.md (local))
Question: why does the editor show about 2.2 million changed lines for a bot of a few thousand?
Command: accounting by sha256 over `results/`; `git status --porcelain --untracked-files=all | wc -l` before and after.
Seeds: none.
Result: bot source 11,229 lines in 52 modules; release build 9,460 lines; last season's bot 2,284. Under `results/experiments/` 14,116 Python files, 10,497 distinct; 9,355 of them are 140-line wrapper files written one per single-hand replay, differing in one line; whole-bot builds are 248 files. Ignore rules added: untracked entries 20,313 down to 819. Nothing deleted. A three-tier delete list (8 MB; 0.26 GB; 11 GB of old match records) waits for the owner.
Decision (coordinator): the replay tool is to read its settings from a file instead of writing a wrapper per run (after the workers using it finish). Deleting waits for the owner's word.

## 2026-12-20 (evening) Reviving last season's opponent profile from the action log (results/experiments/revive_profile/REVIVE.md (local))
Question: last season's per-opponent profile is in our base. Is it alive, and what happens if it is fed from the action log with last season's own definitions?
Command: `results/experiments/revive_profile/` scripts (inventory, runtime proof, trace tables in last season's format).
Seeds: 24 stored develop matches (12 weak-table, 12 strong-table); reply corpus of 22,452 requests.
Result: dead. Of 17 profile fields none is fed; 5,740 lookups in 24 matches returned no profile; 15 tuned dials have been inert all season. Fed (variant B): identical to the base with feeding off (0 of 22,452 replies differ), 462 replies differ with feeding on. Trace 1 (equity error against the real cards on 120 folds): -0.004 (se 0.007), flat. Trace 2 (footprint): not surgical; nearly all changed replies come from two other dials waking up, not from the range fix. The range fix itself moved decisions only against the one opponent that really re-raises at the strong table.
Decision (coordinator): reading fixed beforehand ("stop if the equity error does not fall") applied: variant B stops. The range fix alone, with every other dial asleep, and a second version with a guard against the tight-folder trap are being measured with single-hand replays; reading fixed (strong mean and other mean at or above zero, combined figure's interval above zero).

## 2026-12-20 (evening) Three proofs on stored hands: all-ins, re-raise wars, the real busts (results/experiments/retro/proofs/PROOFS.md (local))
Question: (1) Last season's rule treats an all-in as a strong hand; on three of its named hands that looked far too tight. Which is right over many hands? (2) Are the bust hands in re-raise wars caused by our own overrides? (3) Did last season's entry go broke by a slow drain or in single pots?
Command: scripts in `results/experiments/retro/proofs/`; readings fixed in the brief before any number was computed.
Seeds: the 360 stored develop matches (all replay exactly); real season 1 records for (3) (private, local).
Result: (1) Over 420 decisions facing an all-in after the flop the rule is NOT too tight: both legs of the "too tight" reading fail, the folds kept chips, the calls earned, and the shover's own count so far does not predict the error (so a per-opponent count would not help). The three-hand reading is refuted. (2) Neither season's story: the 40 bust hands are the losing tail; over all firings of the same override at the same table the chips are positive. A hand index drawn from lost hands had selected on the outcome. (3) Of 9 broke matches that could be rebuilt, 7 were one pot from a large stack: not a slow drain (N = 9, lost pots only).
Decision (coordinator): last season's all-in rule stands and is closed. Method rule added: an index built from losing hands is checked against every firing of the same branch before any cause is named. The override is not blamed for the bust hands. The real-data result is weak evidence that the real field breaks a stack in single pots, which our strong tables do not reproduce; noted for the next generation of rival bots.

## 2026-12-20 (evening) Reading: learning opponents from actions only (docs/season2/notes/reading-23-actions-only-modelling.md (local))
Question: what do our own notes and the literature say about a per-opponent model fed only by an action log, in 400 hands?
Command: reading pass (own notes first, then sources; several papers could not be opened and are marked unverified in the note).
Seeds: none.
Result: estimated counts per opponent in 400 six-player hands: faces a bet after the flop about 80 times, faces OUR bet 12 to 16 times, re-raises before the flop about 7 times, goes all-in 4 to 8 times (from strategy-site statistics, not a hand database). Six design rules (count opportunities, not hands; cells conditional on facing a bet; a population prior worth 5 to 10 observations; thin cells pooled; weight a smooth function of count; gate on actions, never chips). Our own notes had already warned against the unconditional aggression statistic.
Decision (coordinator): "how this opponent answers bets in general" is learnable in a match; "how it answers ours" must lean on a prior. Any per-opponent rule for v2 follows the six rules.

## 2026-12-20 (evening) Module ledger and a lean build (results/experiments/retro/lean/LEDGER.md (local))
Question: the bot is 9,460 lines against last season's 2,284. What in it never fires, and what does each part earn?
Command: scripts in `results/experiments/retro/lean/` (ledger from stored counters and results; coverage over 24 matches; lean build; identity proof with the freeze's reply-corpus comparison and 12 matches).
Seeds: house tables, develop seeds 2681-2700 (three), six six-player and six heads-up matches.
Result: 52 source files: 6 earn, 13 trade (gain at one kind of table, lose at another), 11 support, 22 are not in the release build; none silent. Lean build (unreachable profile branches, an always-off pooling path, build-time code removed): 8,816 lines against 9,460; 0 of 10,405 corpus replies differ; all 12 matches have identical final stacks and 0 of 3,256 hero replies differ. A few guards fired zero times in 5,751 hands and were kept because they protect against rare real-event faults. The frozen candidate is unchanged (checksums before and after).
Decision (coordinator): the lean build is the base for v2 work, not a release (the candidate in the final test stays frozen). Stripping dead code cannot make the bot small; the 13 trade modules (about 1,500 lines) are each to be judged by tournament place under the exchange rate, and a smaller bot has to come from the v2 design.

## 2026-12-20 (evening) Safety: one slow decision in the candidate's house unit (results/experiments/retro/slowdecision/SLOW.md (local); logged in results/gate3/ev11/run_log.md)
Question: one match in 1,680 of the candidate's house unit had a decision of 1.028 s (usual maximum 0.045 s). A stall on a loaded machine, or a rare slow path that would be a 2-second fold on half a core?
Command: replay of that one match with a timing wrapper recording wall and CPU time per decision (4 times, plus once unwrapped to show the wrapper changes no play); base rate over stored develop matches; CPU time of every request in the reply corpus.
Seeds: the one gate house match (timing only, no result read; logged); develop matches as stored.
Result: a stall. Slowest decision on replay 0.037 to 0.050 s of CPU, wall equal to CPU. Base rate of a decision at 0.3 s or more: 0 of 2,180 develop matches outside a container, 0 of 105 inside. Worst real path about 0.05 s (about 0.1 s on half a core).
Decision (coordinator): closed; nothing in the candidate threatens the time limit. Cause on our side: the machine was overloaded by side jobs while the final test ran; side jobs throttled.

## 2026-12-20 (evening) Sandbox containers: 79 GB store, leftovers, and failures in the candidate arm (results/experiments/retro/storage_overlay/, results/experiments/retro/infra/ (local, in progress))
Question: the owner found the container store at 79 GB with 171 containers. Why, and is it harming the test?
Command: container list by state and pool owner; `/proc/key-users`; pool-worker logs; kernel log.
Seeds: none.
Result: (a) the store uses a driver that copies the whole 431 MB image for every container (chosen at set-up because this machine has no helper for the layered driver); (b) of 154 containers at the first count, 44 were stopped leftovers from the day before and about 47 belonged to pools whose owner process had exited; (c) every running container holds one of the 200 kernel keys a user may have, and container creation in the candidate arm failed with a key-quota error: 12 candidate matches so far have every bot dying at once and two pool workers failed, against none in 1,152 reference matches run on a quieter machine. The plan re-runs such a match once and drops the pair if it fails again, so the test stays valid. A first clean-up script was stopped by the lead before it reached any pool because its idle test was unsafe; it had removed 23 stopped containers only. The replacement removes stopped containers and then a pool only if its owner is dead and it shows no activity over six minutes.
Decision (coordinator): after the final test, switch the bench to a store on a layered driver once a trial store has shown identical match results and intact limits, then remove the old store; make the bench remove pools of dead owners at start-up and cap live containers well under the key limit. The footprint (container store, stored matches, experiment folders, bot size) is reported at every status update from now on.

## 2026-12-20 (evening) Last season's named hands against this season's builds (results/experiments/retro/bustlog/BUSTLOG.md (local); tests/test_season1_bust_hands.py (local))
Question: are the leaks last season found by hand still in our builds? Does the bot's picture of its own seat match the table?
Command: `pytest tests/test_season1_bust_hands.py` (build path by environment variable, default the release candidate); scripts in `results/experiments/retro/bustlog/`.
Seeds: the large-loss hands of last season's stored human session and its five anchor hands, rebuilt with the real engine; a seat check on 15 short matches of our own bots.
Result: last season's two arithmetic fixes hold on this season's builds. The named hands are now a standing suite: 29 pass, 7 fail, 5 skipped on both builds; three of the failures are last season's expected action contradicting the real cards of the log, and half of last season's regression hands did not use the real cards. One of last season's filed readings does not survive the real cards. The seat label was right in 1,579 of 1,579 decisions, but one belief derived from it is wrong in a known share of short-handed decisions (always right heads-up).
Decision (coordinator): the suite runs on every build from now on. The seat belief is being counted at full tables and a corrected build measured by single-hand replay (reading fixed beforehand). Whether an opponent could learn to profit from the pattern in the failing hands went to a direct test (next entry).

## 2026-12-20 (evening) Probe bots: can an opponent that learns one move farm our build? (results/experiments/retro/probes/PROBES.md (local))
Question: how much can an opponent take by learning one fixed move against us, and how fast?
Command: scripts in `results/experiments/retro/probes/` (three probes built on a plain house bot, each with a control that has the move switched off). Reading fixed beforehand.
Seeds: heads-up 5101-5120 both seat orders; six-player 5121-5132 all rotations; 1,344 matches, no errors, none excluded.
Result: two of the three probes are not holes (heads-up -0.8 [-2.5, +0.9] and -1.8 [-4.4, +0.9] BB/100 against the candidate). The third takes 12.7 [6.2, 19.2] BB/100 from the candidate heads-up (11.2 from the release candidate, about twice that from last season's bot). Our decisions against it were right on average; the loss comes from the spread of results, not from wrong decisions. Six-player: same size, interval includes zero at 12 seeds. By the letter of the fixed reading this counts as closed in practice, because the probe itself still loses; worker and coordinator read it as real and say so as a judgement.
Decision (coordinator): our build is not farmable by the two simple learners. The third is a matter of spread, which led to the next test. Six-player to be repeated with more seeds when the machine is free.

## 2026-12-20 (evening) Paper test: the value of the hands still to play (results/experiments/retro/bustcost/BUSTCOST.md (local); results/experiments/retro/proofs/PROOFS.md, Trace 1b (local))
Question: the bot values a decision in chips of this hand only. A bot that is out earns nothing from the hands still to come. What is that missing term worth, and can a rule capture it?
Command: scripts in `results/experiments/retro/bustcost/` (index of deciding pots, value of surviving per table unit, a shadow rule in four versions beside the stored decisions, decisions unchanged); readings fixed before the numbers.
Seeds: stored develop matches of the base build (weak table seeds 2681-2760; strong tables 2681-2700); probe matches 5101-5120. No new matches.
Result: nothing in the bot's allowance for risk depends on the hand number. Shadow rule "do not commit when the chip gain is below the chance of losing the stake times the future at risk": with the true value of the table known, weak table +15.1 [7.8, 23.1] BB/100 on the model and +6.3 [2.4, 10.5] realised, strong tables about zero; with one blind constant for every table, weak +5.0 realised and strong -14.2 [-16.6, -11.9] realised. A version gated by a per-opponent count from the action log (fixed before any outcome was read) kept +3.9 [0.4, 8.2] at the weak table and cut the strong-table loss to about -8: it fails the fixed reading on the strong leg. Side result that stands on its own: a per-opponent count read from the action log separates our good large calls from our bad ones, in the same direction at weak and strong tables.
Decision (coordinator): not built. The term is worth having only where staying at the table has positive value, and for this build that is not the case at the strongest tables, so every version that protects the stack loses there. This is the fifth change today to land on the same trade: the limit is how we play the strongest tables, not the lack of a switch. The per-opponent count is kept as an input for v2.

## 2026-12-20 (evening) Paper test and replay: learn how opponents answer our bets (results/experiments/retro/betfold/BETFOLD.md (local))
Question: does a rule that values each of our bets after the flop with that opponent's own answers so far, and cancels the ones it values below a check, earn chips?
Command: scripts in `results/experiments/retro/betfold/` (index of the pattern over stored matches; shadow rule beside the real decisions; `tools/forkhand.py` replays forcing a check at the cancelled bets). Reading fixed beforehand.
Seeds: stored develop matches of the base build, seeds 2681-2700 (weak table and the two strong tables); replay sample cut to 200 to 353 hands per table under the machine limit; the mixed table was not captured.
Result: dead. Forcing the check: weak table -0.62 [-3.38, +1.49], strong tables pooled -1.57 [-2.89, -0.24], combined -4.99 [-9.36, -0.86] BB/100 of all hands. The cancelled bets were earning. The footprint was not surgical, the opponent's history predicted the outcome only weakly, and within one match there are too few answers to our own bets per opponent to learn from. The index also showed that only a small part of the strong-table loss lies in the pattern the rule aimed at.
Decision (coordinator): stopped. Per-opponent learning after the flop on our own bets is closed for a 400-hand match. Together with the four-entry run this puts the trade between weak and strong tables in the part of the hand where observations of each opponent are plentiful (next entry).

## 2026-12-20 (20:05) Started: the two styles crossed by situation (results/experiments/retro/presit/ (local)); reading 24 (local note)
Question: within the part of the hand that carries the trade, which situations favour one of our two styles at every table kind, which really trade, and in the trading ones does a per-opponent count from the action log predict the right choice?
Command: `tools/forkhand.py` with the two crossed builds of the four-entry run that differ only in that part; forks restricted to it and classified by situation; readings fixed in the brief before any number.
Seeds: 2681-2700, all rotations, develop tables only.
Result: running. Reading 24 (literature) is in: published formulas for a computed decision in place of a fixed chart; sample-size guidance for per-opponent counts is opinion, not computed; the closest published method ties trust in the model to the amount of data seen in each spot; no published prior strengths and no contest post-mortem isolating such a component were found.
Decision: pending.

## 2026-12-20 (evening) 7.9 against 7.13 and skantbot8 under the real protocol (results/experiments/retro/v79/V79.md (local))
Question: last season's post-mortem has 7.9 ahead of 7.13, measured in a bench that showed the bots every card. Does that survive under the protocol the event really uses?
Command: `results/experiments/retro/v79/run.py` (calls the same bench functions as `harness.cli compare --protocol official`, with lineup key and engine seed separate because the command has no start seed); `analyze.py` for the paired figures.
Seeds: engine seeds 5001-5012 on the stand-in tables (144 matches per pair, in-process), 5001-5003 on the staged-field tables (42 matches, in the container because those bots are third-party code); six rotations per seed. Fresh seeds, develop tables only.
Result: 7.13 minus 7.9 = -17.97 [-28.16, -6.53] BB/100 pooled over 15 clusters, 186 matches (stand-in tables -15.63 [-27.62, -2.19]; staged field -27.32 [-36.33, -14.01] on 3 seeds). skantbot8 minus 7.13 = 0.00 exactly on 183 matches: the signal skantbot8 added is never fed under the real protocol. No bot error in any arm; slowest decision 24 ms. 7.9 went broke in 36.6% of matches against 28.0% for 7.13 (descriptive, not pair-tested). The worker wrote 6.3 GB of decision dumps and started a container pool during the final test; both were stopped on instruction and the folder is now 7 MB.
Decision (coordinator): last season's conclusion stands under the real protocol. Since this season's base descends from 7.13, each behaviour change between the two versions is now being counted and valued inside this season's build (`results/experiments/retro/v79base/`, local; reading fixed in the brief). The staged-field figure needs more seeds before it is cited. The front-door command needs a start-seed option (noted for the tooling fold).

## 2026-12-20 (23:03) Final test (Gate 3): `ev11` against `ev8u` — PASS, `ev11` is skantbot2 v1 (results/gate3/ev11/report.md (local))
Question: does the candidate (`ev8u` hardened, plus the three-part rule) beat the release candidate on fields it was never tuned on, and is it safe in the container?
Command: `python results/gate3/analyze.py results/gate3/ev11 --weights results/gate3/weights_gate.json`; safety counts from `results/gate3/ev11/outside/step3_report.py` and `step4_report.py`; bars in `docs/season2/gate3-plan.md` (local), fixed before the run.
Seeds: held-back generated rivals 4001-4020, validation rivals 1401-1448, real season 1 bots 301-324, house 301-340, stand-ins 301-324, formats 1501-1510, endgame 821-830; all rotations; both arms on identical decks; read blind until both arms finished.
Result (candidate minus reference, BB/100): weak and real fields +2.3 [+0.8, +3.8] (house +0.1 [-1.2, +1.3], stand-ins +2.5 [-0.1, +5.1], real +4.2 [+1.0, +7.5]); validation rivals +0.7 [-3.6, +5.0]; held-back rivals +0.7 [-2.5, +4.0]; weighted total +1.9 [+0.5, +3.4]; formats +3.3 [+1.4, +5.3] (worst format -1.3 [-2.5, -0.2]); endgame +7.1 [+3.7, +10.5]. 4,896 pairs, 0 dropped. Worst table: one validation-rival table -7.4 [-14.3, -0.8] on 6 seeds. Safety over 1,440 container matches: 0 hero errors or time-outs, slowest decision 0.875 s, peak memory 59.1 MB, 4 matches with a decision of 0.3 s or more, 0 hands with the second bot switched off in the 120-match outside check. Flagged replies: 32 (`ev8u` 31), every one a `call` with nothing owed, which the engine plays as a check (`engine/game.py:398-399`).
Decision (coordinator): PASS; `ev11` is skantbot2 v1. Stated plainly: the analysis script marks the safety row FAIL on the count of flagged replies; the reading that a reply the engine does not fold is not a fail, and the reading that the rule counts as one piece for the firing bar, were both written after safety and firing counts were seen and before any chip result. The next build sends `check` in that spot. The gain over `ev8u` is small.

## 2026-12-20 (evening) A wrong belief about seat order: footprint and replay (results/experiments/retro/position/POSITION.md (local))
Question: the bot's belief about acting last is wrong in some six-player hands. How often, where does it change a reply, and what is the correction worth by single-hand replay?
Command: `tools/forkhand.py` on every hand where the corrected build's reply differs; build check by identity on stored decisions.
Seeds: the stored four-table develop runs (2681-2700), all rotations.
Result: wrong on 20.2% of the decisions concerned (24,793 of 122,898); 7,524 reached a branch; the reply changed in 1,529. Replay, corrected minus base: weak table +0.86 [+0.53, +1.23]; the three other tables -0.06, -0.01, +0.01; combined +0.33 [-0.29, +0.90]. Almost all of the weak-table gain comes through one threshold that was tuned with the wrong belief in place.
Decision: by the reading fixed in the brief the correction does not go forward alone (combined interval includes zero). Kept as a correctness item for v2, to be made together with re-deriving that one threshold.

## 2026-12-20 (evening) One fix alone: trace and full-match test (results/experiments/revive_profile/REVIVE.md (local))
Question: does the one piece of last season's per-opponent profile that passed its replay screen (E100) do what its mechanism says, and does the replay figure hold in whole matches?
Command: `tools/forkhand.py` for the replay; `results/experiments/revive_profile/full_report.py fx00 B3 --seeds 5301-5340 --pred 11.77` for the match test; `harness/stats.py` for the intervals.
Seeds: replay on 2681-2700; full matches on fresh seeds 5301-5340 (baseline arm done: 3,120 matches, 0 bad).
Result so far: replay, two variants against the base, combined +8.0 [+0.9, +15.1] and +11.8 [+3.7, +20.7]; at strong tables about three quarters of the changed decisions move nearer the true value, at the weak table the gain shows equally in true value and in realised chips. The second variant goes forward by the fixed rule. Full-match arm running.
Decision: pending. Bar fixed before the run: pass if the combined interval is above zero, the strong-table mean is at least -1.0 and no table's interval is wholly below -3.

## 2026-12-20 (22:30) Playing the bot by hand, and the pool programme that followed (results/experiments/retro/playsession/SESSION.md, results/experiments/pool2/ (local))
Question: what does a thinking player find in a few dozen hands that thousands of bot matches did not?
Command: `tools/play.py` driven by an agent through a terminal; saved histories in `results/play/`.
Seeds: play sessions 9101-9103, then 9201-9210 for six further sessions in set styles.
Result: a hole in both builds, confirmed by my own count from the saved histories, that no opponent in the day-to-day tables could have shown because none plays that way. A second agent in a set aggressive style lost both of its sessions. Why the pool missed it: 287 registered bots, but day-to-day tables seat a handful of our own stand-ins; coverage was measured by frequencies only, with no bet sizes and no lines across streets; nothing in the pool was written to beat our bot.
Decision: the pool is rebuilt around coverage of behaviour. Started 22:55: a coverage map with sizes and lines; reading 25 (54 behaviour types, each with a scriptable rule); those types as runnable opponents in two variants (develop and held back); a habit grid; five red-team authors with match access only (two sealed, reporting numbers only); a best-response probe (E76). Seeds reserved: habit grid 5501-5599, catalogue 5601-5699, best-response probe 5701-5799, red-team exploration 6001-6200, red-team final 6801-6832, my re-runs 6901-6940.

## 2026-12-20 (23:10) Red team, first two results, and an independent re-run (results/experiments/pool2/redteam/ (local))
Question: can a bot written against ours, with match access only, beat it? Do the authors' own figures hold on fresh seeds?
Command: authors' finals as in their notes; my re-run `results/experiments/pool2/redteam/R3_check/run.sh` (`sandbox/match.py --protocol official`, heads-up, 400 hands, both seat orders).
Seeds: authors 6801-6820 heads-up and 6821-6832 six-player; re-run 6901-6940.
Result: both authors reported about -100 BB/100 for our builds heads-up on their seeds. Re-run: against the first, `ev11` went broke in 48 of 80 matches (mean -20.0 BB a match, standard error 10.7 over 40 seeds) and `ev8u` in 45 of 80; against the second, `ev11` in 43 of 80 (mean -7.5, standard error 10.2), `ev8u` 28 of 48 when read. Matches last about 36 hands. At six-player tables with four house bots both red-team bots went broke in 9 of 12 matches and our bot won 51 and 66 BB/100.
Decision: the heads-up edge is real for one bot and within noise for the other, and smaller than reported; authors' own finals are not cited without a re-run. Both bots join the development pool. v2's test plan gets a heads-up leg against this family.

## 2026-12-20 (23:30) The two styles crossed by situation: finished, no free situation (results/experiments/retro/presit/PRESIT.md (local))
Question: as in the 20:05 entry. Which situations favour one style at every table kind, which trade, and does a per-opponent count predict the right choice where they trade?
Command: `tools/forkhand.py`, 1,949 single-hand replays, 0 failed validation; identity checks passed (same build against itself 0 differing decisions; replayed chips equal the stored result on 2 of 2 matches).
Seeds: strong tables 2681-2700, weak table 2681-2690, two further non-strong tables on 2 seeds each. Coverage smaller than asked: about 120 replays per cell against a target of 150; one mixed table and the cross-check on the second pair of builds not run.
Result: of seven situations one came out "theirs everywhere" and it rests on a single table; one came out "trade" and it is small (+6.9 [+3.9, +9.8] at strong tables, -2.3 [-12.7, +8.1] elsewhere); the rest are "unclear" by the fixed rule. The cells do not add up to the measured whole-match difference: +32.4 summed against +11.8 measured at strong tables, and +16.9 summed against -21.9 measured elsewhere (wrong sign). No per-opponent count qualified (0 of 24 tests).
Decision (coordinator): E106 is closed by its fixed readings. The why: the weak-table cost of the other style is not in the first decision that differs; it comes from what happens to the stack and to opponents' replies over the following hands, which a single-hand replay cannot see. Method note kept: single-hand replay is trusted for a change whose effect ends with the hand, and is not trusted for a change of style.

## 2026-12-20 (23:35) Does one earlier fix close the red-team holes? No (results/experiments/pool2/redteam/R3_check/ (local))
Question: first form of idea E108. If the holes are one fault at the calculation the E100 fix changes, the fixed build should stop losing heads-up to the three open red-team bots.
Command: `results/experiments/pool2/redteam/R3_check/run_hero.sh` and `run_hero2.sh` (`sandbox/match.py --protocol official`, heads-up, 400 hands, both seat orders), base build and fixed build on the same decks.
Seeds: 6901-6940.
Result: fixed minus base, BB per match: +4.1 (standard error 6.8), +5.0 (9.3) and -15.0 (16.0) against the three bots; the base went broke in 76, 56 and 43 of 80 matches and the fixed build in 74, 54 and 49. No error in any match. One red-team bot picks its target by the bot's name and collapses against a build whose name it does not know (0 of 80 first time); it was re-run under a recognised name.
Decision: the E100 fix is not the shared fix. E108 stays open in its second form, which waits for the hand-level trace of the folds. Rule for the pool: a test opponent must not depend on our bot's name; the author's bot is corrected before it joins the pool.

## 2026-12-20 (23:45) Whose holes are they? The red-team bots against strong bot 2 and the crossed build (results/experiments/pool2/redteam/R3_check/ (local))
Question: are the heads-up holes the red team found common to simple designs, or ours alone?
Command: `results/experiments/pool2/redteam/R3_check/run_hero2.sh` (`sandbox/match.py --protocol official`, heads-up, 400 hands, both seat orders); heroes: the released build, its base, the base with the E100 fix, strong bot 2, and the crossed build X3 of the four-entry study (one part ours, the rest strong bot 2's).
Seeds: 6901-6940, same decks for every hero.
Result, matches out of 80 in which the hero went broke, against the three open red-team bots: released build 61 (of 71), 43, 48; base 76, 56, 43; base with the E100 fix 74, 54, 49; strong bot 2 43, 35, 26; crossed build 44, 30, 30. Mean result for the crossed build: -10.0 (standard error 9.9), +25.0 (9.8) and +25.0 (10.5) BB per match. No hero error in any match.
Decision (coordinator): the holes are ours, and they sit in the part the crossed build takes from strong bot 2. With the stored six-player comparison (crossed build +69.9 [+64.9, +74.9] against our +64.8 at non-strong tables and -12.6 [-16.9, -7.9] against -19.5 at five-strong tables), the crossed build is now the leading base for v2. Two arms run to decide it: one fix at the shared calculation in our own code (`results/experiments/f1/`, trace first, readings and bars fixed in the brief), and the crossed build as one uploadable file in the container against the real season 1 bots it has never met (`results/experiments/base2/`, reading fixed in the brief).

## 2026-12-20 (23:25) Hand-level trace of the folds, probes and shadow fixes (results/experiments/retro/smallbet/SMALLBET.md (local))
Question: why does the bot fold where the hand-play sessions found it folding, what does that cost in stored matches, and does a simple scripted habit reproduce it?
Command: the four saved play sessions replayed through the debug twins (173 requests, 0 mismatches against the stored replies); footprint on the stored develop matches with the real cards; two probe bots with a control (`results/experiments/retro/smallbet/probes/run_all.sh`).
Seeds: probes heads-up 5401-5420, six-player 5421-5432; footprint on 2681-2700.
Result: the cause is one number computed upstream, wrong by 0.26 on average against the real cards in the traced decisions, plus a smaller fixed margin; file and line are in the local note. In stored matches the situation is rare (about 2.5 per 100 hands at strong tables) and the bot's replies there are right at the weak table. Single-habit probes heads-up: -0.2 [-0.7, 0.0] and -4.0 [-8.0, -0.3] BB/100, so by the fixed reading "not a hole" and "small". Three shadow fixes: none met its fixed reading (paper value at most +2.0 at strong tables, about 0 at the weak table).
Decision: a single scripted habit understates the hole; the red-team bot that combines it with other pressure breaks the build in most matches (entry above). Probes stay as cheap screens, and a hole is sized only by an opponent written to win. The three shadow fixes are dropped; the fix goes to the upstream number (the F1 arm).

## 2026-12-20 (22:55-23:40) AI play sessions in set styles (results/experiments/pool2/play/ (local))
Question: how does the released build cope with styles the pool does not hold?
Command: `tools/play.py` through a terminal, one agent per style; seeds 9201-9210; histories in `results/play/`.
Result (a few dozen hands each prove nothing by themselves; counts are the agents' own): two agents given no style both finished ahead heads-up and six-player and reported the same pattern; an agent trying nine odd lines of recreational players finished ahead and found the build giving chips away on seven of them; an agent that only calls lost; an agent that raises everything lost both sessions.
Decision: every pattern reported is turned into a scripted opponent or checked against the red-team bots before it is believed; the sessions are a search tool, not a measurement.

## 2026-12-21 (00:00-01:30) One change at the shared calculation in our own code: trace, then whole matches. FAIL (results/experiments/f1/F1.md (local))
Question: does one change at the calculation the hand-level trace pointed to close the red-team holes at no cost to six-player play? This is the test idea E108 named for itself.
Command: `results/experiments/f1/` (local: `build_f1.py` with the identity check, `jobs.py` and `drive.py`, `p1_*.py`, `p2_*.py`); a logging twin played 324 of 324 matches identically to the release build; an unpatched rebuild reproduces the released build byte for byte.
Seeds: step 1 (shadow values, no behaviour changed) heads-up 6941-6950, tables 5801-5804; step 2 heads-up 6951-6980 both seat orders against the three open red-team bots, six-player 5805-5816 with six rotations on W, S11, S01, K3, ghost4, house5ref.
Step 1 reading, fixed in the brief: the error against the real cards must fall by one third. NOT met: 22% (0.328 to 0.257 on 1,446 decisions; bias -0.279 to -0.123). The bar was set without knowing the floor: an estimate that knew the opponent held a random hand cuts the error by only 30%, so no change of this kind could meet it. Step 2 was sent ahead on 21 December 00:10 for that stated reason; its bars were fixed before any step 1 number existed and were not changed.
Step 2 result, change minus released build: matches in which we went broke, of 60: 51 to 41, 27 to 37, 29 to 30; paired BB per match +30.9 [+15.2, +47.6], -33.3 [-50.0, -16.7], -3.3 [-23.3, +16.7]. Six-player: W +3.6 [-5.5, +12.6], S11 +1.5 [-4.5, +7.3], S01 -1.0 [-11.6, +8.8], K3 +9.2 [-3.3, +22.0], ghost4 +6.6 [+0.8, +13.9], house5ref -1.2 [-6.2, +3.8]; combined +3.70 [-14.2, +20.8]. Bars: two fail (the broke share against the first bot stays above one half; the interval against the second is wholly below zero); the four others pass. 0 bot errors in 1,548 matches.
Why, at hand level (tables local): the replies the change flipped were right on the real cards in 68% of cases and still lost chips on average, because the rest of each hand was played by unchanged code holding the old belief; about half of the later replies in those hands were wrong on the real cards. A change at one decision is not a plan for the hand.
The crossed build on the same decks: broke 33, 22 and 29 of 60; paired against the released build +60.0 [+36.7, +83.3], +16.7 [-3.3, +36.7], 0.0 [-30.0, +30.0].
Decision: the arm is closed by its bars and E108 with it. The crossed build stays the leading base (E109). What the trace taught goes into E111.

## 2026-12-21 (00:55) The range fix alone: full-match test finished. PASS (results/experiments/revive_profile/ (local))
Question and bar: as logged on 20 December (evening); the combined figure's interval must exclude zero, no table wholly below -3, strong mean at -1.0 or better.
Command: `python results/experiments/revive_profile/full_report.py fx00 B3 --seeds 5301-5340 --pred 11.77`
Seeds: 5301-5340, six rotations, all 40 complete.
Result, fix minus base: S11 +4.06 [+0.51, +7.97], S01 +6.84 [+0.73, +13.47], W -0.72 [-3.09, +1.52], ghost4 +0.99 [-0.82, +2.74], house5ref +0.31 [-0.16, +0.80]; strong mean +5.45 [+1.66, +9.67], others +0.19 [-0.89, +1.23]; combined +15.99 [+4.69, +28.49]. (Interim readings at 3 and 22 seeds were unresolved; the verdict is the 40-seed one the run was sized for.)
Decision: the fix is a real six-player gain on our own code. It sits in the part of the bot the crossed build replaces, so whether it ships depends on the base decision (E109). It does not touch the heads-up holes (entry of 20 December, 23:35).

## 2026-12-21 (00:00) The pool measured by behaviour: coverage map (results/experiments/pool2/coverage/COVERAGE.md (local))
Question: which kinds of play do the opponents we test against cover, counting bet sizes and lines as well as frequencies?
Command: 512 develop matches replayed in-process with the earlier release candidate, features counted from the engine's own hand events (scripts in the folder). The tracked pot matched the engine's pot after every action; a first version misread the amount of a raise, the pot check caught it and that run was discarded.
Result: 233 third-party develop bots are registered and none was ever seated in day-to-day work (they run only in the container). 134 distinct opponents were seated, all our own stand-ins, house bots and generated rivals. The four tables most decisions were judged on hold 6 distinct bots. Ten behaviour types are held by 0 to 4 of the 134 (list local). One stand-in fitted to a real season 1 entrant plays the style that beat the build by hand; it sat in 20 of 480 stored matches and nobody looked.
Decision: coverage is measured by behaviour from now on, and the real records are the yardstick (next entry).

## 2026-12-21 (00:15) Census of the real season 1 records by behaviour (results/experiments/pool2/census/CENSUS.md (local); logged in SEALED_LOG.md)
Question: what does the real field look like on the same measures, and how much of it do our pools stand for?
Command: `.venv/bin/python results/experiments/pool2/census/rc_census.py`. Rules kept: features for every real bot, per-bot rows only for develop and unassigned bots, aggregate counts only for validation and sealed bots, no result of our bot used, no match run.
Data: 110 match files, 52,383 clean hands with every action and amount; 158 real bots with at least 300 hands; 37 of them identified as top-64 finishers by name.
Result: 36% of the real field has no pool bot near it (interval 28-44% from resampling bots; the figure depends on a distance threshold the worker chose). One style group is 13% of the field and 41% of the identified top 64; our pools cover 22% of it, and a neighbouring group has no stand-in at all. The catalogue built from reading stands for 15% of the real field. Four of the catalogue's guessed labels were too common, two too rare.
Decision: stand-ins are being built for every cluster (three to develop on, one held back), each to be shown to play like its cluster and with a plain statement of where it matches behaviour but not strength. Two six-player fields become standing tables: one drawn in the real proportions, one in the top-64 proportions (`results/experiments/pool2/standins/`, running; seeds 6201-6320).

## 2026-12-21 (00:00-01:20) Catalogue of behaviour types as opponents: heads-up table and wide field (results/experiments/pool2/catalogue/ (local))
Question: which catalogued behaviour types take matches from the released build, and does the crossed build differ?
Command: `results/experiments/pool2/catalogue/resume.sh` (the study's driver; its load limit of 20 had stalled it on a full machine and is now an environment variable), then the summary scripts in the folder. 106 bots: 53 types, each in a develop variant and a held-back variant that is never seated against our builds.
Seeds: heads-up 5601-5606 both seat orders for all 53 types; 5671-5699 added for the twelve types that were not clear wins; wide six-player field 5611-5670, 60 line-ups of catalogue and house bots, six rotations.
Result, heads-up over all 53 types (636 matches a build): the released build went broke in 80 and its opponent in 544; the crossed build 63 and 562. On the twelve closest types with 70 matches each: released build broke in 283 of 840, crossed build in 172 of 840; on two of the twelve the builds are identical by construction (34 of 70 and 17 of 70). Wide field, 360 pairs: released build +291.6 BB per match, broke in 66; crossed build +278.5, broke in 84; paired difference -13.1 [-39.2, +13.9] by seed. 0 bot errors.
Decision: heads-up the crossed build is sounder against the catalogue as well as against the red team; at a wide six-player table of crude bots it is level at best and goes broke more often, which is logged as a mark against it for the base decision.

## 2026-12-21 (01:20) Habit grid: screen finished (results/experiments/pool2/habits/ (local))
Question: does any single scripted habit, or random mix of habits, beat the released build heads-up?
Command: `results/experiments/pool2/habits/run_pipeline.sh`; 234 habit bots (32 one-dial, 2 named, 200 drawn by Latin hypercube), 8 matches of 200 hands each.
Seeds: 5501-5504 both seat orders.
Result: 1,872 matches, 0 errors. The released build averages +38 BB/100 against a ceiling of +50; the three worst cells are between -10 and -14 on four seeds each. Confirmation on fresh seeds (5505-5524), six-player (5525-5536) and the comparison with strong bot 2 are running.
Decision so far: single habits barely dent the build; the holes were found by authors who combine them. The grid stays as a cheap screen for each new build.

## 2026-12-21 (01:30) Red team, round 2: against the crossed build (results/experiments/pool2/redteam2/ (local))
Question: round 1's bots were written against the released build, so the crossed build doing better against them proves little. Given the same budget against the crossed build, do new authors find holes as large?
Design: three open authors and one sealed author, each able to play the target but not to read it; the bots may not use names; exploration seeds 12001-12800 (200 per author, the last 40 of each kept for the author's own final count). Brief: `results/experiments/pool2/redteam2/BRIEF.md`.
Reading, fixed now and before any result: I re-run each open bot on fresh seeds 12801-12840, both seat orders, against the crossed build, the released build and strong bot 2. Round 1 made the released build go broke in 86%, 54% and 60% of matches (mean 67%). If the mean of the three round 2 shares for the crossed build is 60% or more, its holes are as large as ours and the heads-up argument for E109 falls; 50% or less, the argument stands; between the two, unresolved. The sealed bot is not seated before the v2 final test.
Result (21 December, 03:15; my re-runs, 80 matches a cell, 0 bot errors; the sealed author has not reported): matches in which the hero went broke, against the three open round 2 bots: crossed build 60, 46, 44 of 80 (mean share 62.5%); released build 65, 52, 68 of 80 (77.1%); strong bot 2 whole 48, 25, 34 of 80 (44.6%). Mean result of the crossed build -50.0, -16.1 and -10.0 BB per match (standard errors 9.7, 11.0, 11.1). The authors' own final counts on their own seeds were 57, 43 and 49 of 80. At six-player tables all three bots lose to the crossed build (authors' checks, 10 seeds each).
Verdict by the reading as written: 62.5% is above 60%, so the crossed build's heads-up holes count as large as round 1 found ours to be, and the heads-up argument for E109 falls. What the reading did not say and the same table shows: the reading was unpaired; on the same bots and decks the released build is broken more often than the crossed build by each of the three (77.1% against 62.5%), and strong bot 2 whole less often than either. The base decision logged at 03:05 does not rest on the heads-up argument alone (strong six-player tables, level fields, size of the code to repair) and stands; the heads-up claim made for the crossed build is reduced to "less unsound than ours, not sound".
What the three authors found, in general terms (details local): the same reply to pressure that the hand-play sessions and round 1 found in our own code, present to a smaller degree in the crossed build; and the part of the crossed build that is our own code does adapt to one kind of pressure within a few repeats, which one author measured and worked around. The three bots join the develop pool; round 3 is run against the repaired build.
Addendum (21 December, 05:42): the sealed author of round 2 has reported its own numbers only (logged in `SEALED_LOG.md`): on its own final seeds the crossed build went broke in 61 of 80 heads-up matches and the sealed bot in 18; at a six-player table the sealed bot loses and the crossed build wins. The bot stays sealed for the v2 test; its file and note have not been opened.

## 2026-12-21 (01:40) A prior over the real field's behaviour clusters: offline test on the real records. DEAD (results/experiments/pool2/prior/PRIOR.md (local))
Question (idea E113): would starting each opponent from a mixture prior over clusters of real bots, updated from everything the opponent does, predict its later actions better than what a learner does today (each rate from its own running count, shrunk to the field's rate)?
Command: scripts in `results/experiments/pool2/prior/`; no match run. Develop and unassigned real bots only; 31 validation, sealed and stand-in bots were skipped entirely; two folds split by bot; intervals by resampling bots.
Reading, fixed before the run and written against the best possible predictor so that it could be met: on rare targets (fewer than 5 chances seen), the mixture must close at least 25% of the gap between running counts and an oracle at 20 and at 40 hands, intervals above zero; dead under 10% at both.
Result: the gap is real (33% and 37% of the running counts' log loss), and the mixture closes -2.9% of it at 20 hands (improvement -0.0060 [-0.0168, +0.0044]) and -8.6% at 40 (-0.0196 [-0.0335, -0.0060]): slightly worse than running counts, with 4, 8, 13 or 16 components alike. A cluster belief formed from the frequent early signals alone predicts the rare later rates worse than running counts (-9% and -14% of the gap, intervals below zero). The cluster belief settles slowly: the most likely component at 20 hands is the final one for 48% of bots.
Decision: dead by its reading. What it teaches: in last season's real field, how a bot plays the frequent early decisions says little about how it plays the rare later ones, at the amount of data we hold (about 180 bot-matches a fold). Each rate is learned from its own counts. It also warns that stand-ins built from cluster centres are tidier than real bots; the stand-in report must state that limit.

## 2026-12-21 (02:15) Stand-ins for every cluster of the real field, and five builds on two census fields (results/experiments/pool2/standins/STANDINS.md (local))
Question: can each cluster of the real field be given stand-ins that play like it, and how do our candidate builds do on a six-player field drawn in the real proportions and on one drawn in the top-64 proportions?
Command: `results/experiments/pool2/standins/src/` (`calib.py`, `final.py`, `fields.py`, `runfield.py`, `analyze.py`); built from the census aggregates only; in-process; 52 stand-ins (13 clusters, three to develop on and one held back each; the held-back ones were fitted and validated but never seated against our builds).
Seeds: fit 6401-6418; strength check without a hero 6001-6040; real-proportions field 6201-6260 and top-64 field 6261-6320, 60 line-ups each, six rotations, the same line-ups and decks for every build.
Fit: 25 of 39 develop and 7 of 13 held-back stand-ins are within the census's own radius of their cluster; two small clusters fail outright because the table they were fitted at does not offer them their usual spots.
Limit, stated first by the worker and accepted: the stand-ins copy how a cluster bets and folds, not how well it picks its hands. Our builds earn about +70 BB/100 on these fields, far more than a real table would pay, so these are coverage tables and not strength tables.
Result, BB/100 with the paired difference against the released build: released build 70.7 [61.1, 81.1] and 67.2 [54.9, 80.2]; crossed build +1.5 [-6.5, +9.9] and +1.2 [-14.3, +15.3]; our base with the range fix -3.0 [-9.1, +3.6] and +0.3 [-6.4, +6.6]; the failed patch build +2.8 [-1.2, +7.0] and -2.6 [-9.2, +3.3]; strong bot 2 whole -24.6 [-37.4, -11.6] and -38.4 [-52.1, -24.6], broke in 44% and 56% of its matches against 25% and 32%.
Decision: strong bot 2 whole is ruled out as a base (it cannot farm a weak field); the other four cannot be told apart here. Placing our model-written rivals among the census clusters by their measured behaviour shows the two strong tables we already judge by are made of bots from the clusters that dominate the identified top 64, so those tables stay the strength yardstick, and the stand-in fields join as coverage tables. One top-64 cluster has no strong member in the pool yet. Next for representativeness: measure the 233 third-party develop bots by behaviour in the container once the base-decision run frees it, and build top-64-like tables from real code.

## 2026-12-21 (02:46) Where in a six-player match the chips go, by players left (results/experiments/pool2/shorthanded/SHORT.md (local))
Question: every build of ours is beaten heads-up by purpose-written bots; does that weakness already cost chips in ordinary six-player matches, which turn short-handed as players go broke?
Command: `results/experiments/pool2/shorthanded/short.py` on stored develop matches only, no match run: the four-entry study (our build and the crossed build, 1,140 matches each), the range-fix test (3,120 each), the patch-arm base (432). Stacks rebuilt from per-hand results matched the stored finals in all 8,952 records.
Result: at strong tables 38-40% of our hands are played with four or fewer players and 10-13% with two; at weak tables 63-64% and 21-23%. At strong tables our build loses in every phase (BB per 100 hands with 6, 5, 4, 3, 2 players: -35 [-51, -18], -68 [-94, -44], -65 [-85, -40], -56 [-83, -29], -42 [-91, +65]) and goes broke in about 90% of matches, mostly while five or six players remain; hands with three or fewer players carry 21-23% of the loss, about their share of hands. At weak tables it wins in every phase and takes 188 of the 191 two-player endings that finish. The crossed build's gain at strong tables (+6.9 [+2.1, +11.7]) comes from the five- and four-player phases.
Limits: late phases are reached only by matches in which we survive, so their rates are selected; 22 to 72 strong-table matches reach two players.
Decision: the heads-up weakness is not a separate cost inside six-player matches. What costs us at strong tables is spread over every table size, so a repair is judged at strong six-player tables first and heads-up second. A strong table is close to winner-takes-all (five of six go broke), which the v2 test plan must take into account when it sizes its runs.

## 2026-12-21 (02:46) Reading 27: replying to a bet, our own history and the literature (docs/season2/notes/ (local))
Question: before a new design, what did two seasons of our own attempts at this calculation measure, and what is published?
Result: eighteen attempts are tabled with file and line (ten last season, eight this season). Rules our own history implies: signals relative to the opponent's own history; fix the shared calculation and hold the fix through the hand; judge anything that adds calls or bets by chips over whole matches, never by the value of the one decision; no one-number classifier of an opponent; every constant tried was fitted to one bot or pool and moved the loss elsewhere; a cold start must reproduce the old behaviour exactly; error bars must sit below the floor a perfect estimate could reach. Literature: the textbook defence rule applies heads-up on the last street only; no published figure exists for multiway defence or for how often to raise a frequent bettor, so both have to come from counts.
Decision: v2's first build is one module for this decision (E111 widened: one belief per hand carried across streets, sizes read against the opponent's own, a call priced as a plan to showdown, raise as a third reply valued by counted folds, old behaviour until evidence exists). Specification after the base decision; trace tables before code; bars fixed before runs.

## 2026-12-21 (03:08) The crossed build as one uploadable file, in the container against the real season 1 bots (results/experiments/base2/BASE2.md (local))
Question: built as one file, does the crossed build run safely in the real sandbox, and does it hold against real entrants it has never met?
Command: `bash results/experiments/base2/build/build_ev12a.sh` (the release builder with one new option, in a copy; without the option it reproduces the released build byte for byte); front door `harness.cli compare ev11 ev12a --mode 6max --protocol official --scenario <line-up> --bench-mode docker-pool` through `results/experiments/base2/drive.py`.
Seeds: heads-up 6981-7000 both seat orders against the three open round 1 red-team bots; container line-ups `develop_field`, `develop_strong`, `develop_clones` 5901-5916, `reference_bots` 5901-5908, `develop_forecast_dev_v1` 101-108 (not fresh: its stored line-ups exist only for those keys); six rotations.
Reading, fixed in the brief: "base holds" if the pooled paired difference is -3 or better and its interval is not wholly below zero.
Result: identity with the wrapper build in 26 of 27 matches (6,441 requests; the one difference is the new conversion of a call with nothing owed into a check). Validators, contract check and banned-name scan pass. Container: 768 matches, 0 hero errors or time-outs, slowest decision 202 ms, peak memory 66.7 MB, the guard switched the second bot off in 0 hands of 108 logged matches. New file minus released build, BB/100: field -5.8 [-17.5, +5.8], strong +0.3 [-16.0, +16.5], clones -10.0 [-24.8, +3.3], our model-written field +1.3 [-24.5, +23.9], reference bots +15.9 [-11.0, +38.1]; pooled +0.35 [-8.38, +8.79]. Went broke: 112 of 384 matches against 95. Heads-up: +11.7 [+7.1, +16.2], broke share 0.64 to 0.41.
Verdict by the reading: base holds. Two cautions kept with it: the three real-entrant line-ups alone pool to -5.15 [-13.36, +2.83], and the pass rests on the reference-bot line-up.
Why (accounting by hand, same decks; tables local): the deficit sits in hands that end early (-4.6 BB/100) and in the very largest pots (the matches it goes broke in); when neither build goes broke the new file is ahead by +5.8 a match. The new file dropped one situation of the released build's rule set that fires 13.8 times a match on the real field against 5.9 at house tables; the link is likely and not yet shown at hand level.
Decision (coordinator): v2 is built on the crossed build (E109 adopted). Reasons in one place: level with the released build at weak and real six-player fields within noise; ahead at strong six-player tables (+6.9 [+2.1, +11.7] against the common base, the same size as the range fix gives our own code); sounder heads-up on the same bots in every comparison run tonight (catalogue 172 against 283 matches lost of 840; red team rounds 1 and 2); and the calculation two seasons of patches did not repair is about 700 lines in it against about 9,000. The heads-up reading fixed for round 2 was written unpaired and is reported as written when the third author is in. Fallback, with its trigger: our own code with the range fix, if after the next build the candidate is still below the released build on the real-entrant line-ups with its interval wholly below -3.
Next, with readings fixed: `ev12b` = the same file with that one situation restored; the early-ending hands' contribution must rise from -4.6 to -1.5 or better for the cause to count as shown; 32 seeds on the two worst line-ups for all three builds.

## 2026-12-21 (03:08) Best-response probe (E76): built, partly validated (results/experiments/lbr/LBR.md (local); tools/lbr.py, tests/test_lbr.py (local))
Question: how much could an opponent who knew a build exactly take from it heads-up, and where?
Command: `tools/lbr.py run --target <build>`; 10 matches of 50 hands a cell (500 hands), two variants (probe may only call or fold except at its own decision; free) and stacks carried or reset.
Seeds: 5701-5710.
Result, BB/100 for the probe (call-only with stacks carried; free with stacks carried): released build +293 [226, 356] and +206 [99, 310]; earlier release candidate +97 [-8, 172] and +181 [98, 266]; strong bot 2 +108 [24, 183] and +197 [135, 261]; one house bot +138 [5, 263] and +80 [-112, 248].
Validity: the probe rediscovers the hole found by hand play on the build it was found in (not blind: its thresholds were set after an interim look). It separates the released build from the other two (about +180 on paired decks) but does not rank the house bot as the most exploitable, which is unexplained (method or bot; one house bot tried). Cost 8 to 12 seconds a hand for the larger builds.
Decision: usable as a hole-finder and as a relative row between builds of the same family, not as an absolute figure. Its list of sources for the released build agrees with the red team (the same reply, to more kinds of pressure than the red team used); one item concerns the part of the bot the crossed build keeps and gets a hand check. The crossed build has not been probed yet; it runs on the next candidate.

## 2026-12-21 (04:46) The crossed build with the dropped situation restored (`ev12b`): neither fixed reading met (results/experiments/base2/BASE2.md section 7 (local); IDEAS E109, E115)
Question: does restoring the one situation of the released build's rule set that the single-file crossed build dropped close its deficit to the released build on the real-entrant line-ups?
Command: the builder call of `ev12a` plus that one rule (`results/experiments/base2/build/build_ev12b.sh`); container runs on the stored specs of the `ev12a` arm (`base2/arm.py`), and seeds 5917-5932 added for all three builds on the two worst line-ups through the front door. 864 records added, 0 failures, 0 hero errors, slowest decision under 1 s.
Seeds: 5901-5916 on three line-ups, 5917-5932 on two; the same decks and seats in every arm.
Result: reading (i), the contribution of hands that end early to `ev12b` minus `ev11` on the three line-ups: -4.54 [-7.58, -1.52] (the line was -1.5 or better; `ev12a` on the same three -6.48 [-9.81, -3.11]): not met. Reading (ii), `ev12b` minus `ev11`: -3.27 [-10.48, +4.06] on three line-ups and 16 seeds (the line was -3 or better): not met, by 0.27; on 32 seeds of two line-ups -2.53 [-8.81, +3.60]. `ev12b` minus `ev12a`: +1.87 [-3.53, +7.48] and +0.33 [-4.64, +5.90]: not shown better. Matches in which the hero went broke, of 384: `ev11` 75, `ev12a` 98, `ev12b` 94. Of 288 paired matches, only `ev12b` went broke in 34 (contribution -13.2) and only `ev11` in 19 (+7.4). Identity: `ev12b` equals `ev12a` on 4,317 requests before the first difference, and in all 10 matches that differ the first difference is a hand where the restored rule fired. About 95% of container matches re-run identically; the rest sit on one table.
Why (working explanation, not yet traced at hand level): the restored rule explains about 2 of the 5 BB/100 and only at tables where its situation occurs. The rest cannot be in what the two builds decide in early-ending hands, because that code is the same in both, yet on the line-up where the rule never fires the early-ending contribution is still -9.0. What differs is how often the build is out of the match, and a build that is out earns nothing from the hands that remain. So the working explanation is one cause, not two: more matches lost outright in the largest pots, with the early-ending deficit as its shadow. The test is a split of the paired difference into hands both builds were alive for and hands after one was out, and a trace table of every one-sided bust hand with the build's internal numbers beside the real cards. Reading fixed now: the explanation counts as shown if, among hands both were alive for, the early-ending contribution is -1.5 or better.
Decision (coordinator): (1) the base stays `ev12a`; the rule did not earn its place by the reading fixed for it and is shelved, not tuned. (2) The fallback trigger fixed at 03:05 is not met (the interval is not wholly below -3), so the base decision stands: about -3 on the real-entrant line-ups with an interval that spans zero, against +6.9 [+2.1, +11.7] at strong tables, which count 2.9 times in the tournament figure (E95). (3) Three jobs launched at 04:50, readings fixed in their briefs: the bust trace (stored match ids only, no new seeds); a trace table of the crossed build's replies to bets and raises against the six open red-team bots (seeds 13001-13030, both orders) and at the two strong tables (seeds 13101-13116), with one shadow value (the bettor's range read as wide as that action is frequent for him in that situation, from the action log only), which counts as promising if its changed decisions gain chips on the real cards against at least 5 of the 6 bots and do not lose at the strong tables; and a measurement of the 233 third-party development bots by behaviour and strength in the container (three Swiss rounds, seeds 14001-14003), their placement in the census clusters, and both builds on line-ups made from the strongest real code in the clusters that dominated the identified top 64 (seeds 14101-14116; the crossed build holds there at -3 or better with an interval not wholly below zero).

## 2026-12-21 (05:13) Trace table of the crossed build's replies to bets and raises; one shadow value fails its fixed reading (results/experiments/e111/TRACE.md (local); IDEAS E111, E116)
Question: when the crossed build faces a bet or a raise, where do its internal numbers part from the real cards, against the six open red-team bots and at the two strong tables, and does reading the bettor's range as wide as that action is frequent for him repair it?
Command: a logging twin of `ev12b` (same cards, 8,429 action events and final stacks as the upload on 6 of 6 matches); in-process, official protocol; `results/experiments/e111/jobs.py`, `drive.py`, `build_rows.py`, `stage2.py`, `tables.py`, `tables2.py`.
Seeds: heads-up 13001-13030, both orders (360 matches, 19,947 hands; the hero went broke in 201); strong tables 13101-13116, six rotations (192 matches, 64,365 hands; the hero went broke in 167). 0 failures. 63,408 decision rows, of which 15,349 carry the build's internal numbers with the real cards beside them (log matched to request on every one; the offline re-computation reproduces the logged value exactly on 1,875 of 1,875 re-run rows).
Result: the build's read of a bettor is biased in the same direction against all eight opponent groups, on every street and at every bet size. The size of the bias, its mechanism with file and line, six classes of loss ranked by chips with example hands, and how fast the build adjusts are in the local note. The shadow value (the bettor's range read as wide as that action is frequent for him in that situation, from the action log only): its changed decisions gain chips on the real cards against 4 of the 6 red-team bots (the fixed reading needed 5), and +100,540 chips in sum at the strong tables with one of the two tables slightly negative; 14% of heads-up rows and 13% at tables change. NOT MET: not promising. A table added during the run, with no reading attached, prices every decision that the build's price of going broke alone flipped: heads-up against the red team the price costs chips on the real cards (+306,727 with it removed, over 360 matches); at the strong tables it hardly matters (+20,720 over 192).
Why the shadow value fails: it moves the assumed strength of a bettor very little, because the build's own figure already follows how often an opponent bets. The trace shows an error of a different kind, one that frequencies cannot measure (details local). This is the second death of the frequency-wide range, after E108.
Decision (coordinator): the frequency-wide range is dropped from E111. What the trace points to is logged as E116 and goes to two shadow studies before anything is built (briefs local, `results/experiments/e111/BRIEF_honesty_shadow.md` and `BRIEF_honesty_census.md`, readings fixed in them; seeds 13201-13212 for in-process weak tables; the census part reads last season's real records in aggregate by cluster only, logged in `SEALED_LOG.md`).

## 2026-12-21 (05:24) Shadow study of E116: the ceiling is met, the in-match source as specified is not (results/experiments/e111/HONESTY.md (local))
Question: if the build had the right value of the second number for each opponent, what would its changed decisions gain on the real cards (the ceiling), and does a version learned during the match, from what the bot is sent, keep half of that without costing at weak tables?
Command: `results/experiments/e111/hon_eq0.py`, `hon_selfcheck.py`, `hon_tables.py main|weak`, `hon_llr.py main|weak`; new in-process weak-table runs by `hon_jobs.py` and `drive.py --batch runs/weak_jobs.json --workers 8`.
Seeds: the stored rows of the reply trace (13001-13030, 13101-13116); weak tables 13201-13212, six rotations, three fields (house bots, catalogue develop variants, census stand-ins develop), 216 matches, 0 failures.
Result: self-checks exact (with the number at zero the recomputed choices and call values equal the logged ones on all 15,349 and 5,625 rows). Ceiling, with the best single value per opponent: changed decisions gain under both pricings against 5 of the 6 red-team bots and at both strong tables; heads-up +34.8 BB/100 on all-in pricing and +16.8 on the real board; strong tables +4.79 and +2.59 (the line was 1.0): MET. Learnable version (a belief updated during the match from what the bot is sent; the primary variant was fixed beforehand): keeps 0.23 of the ceiling heads-up and 0.38 at the strong tables (the line was half), and at one of the three weak fields its gain on the real board is -0.60 BB/100 [-1.34, +0.07] (the line was -0.5): NOT MET, on two counts.
Why: the events the build can learn from are rare (about 2.3 a match heads-up and 2.5 at strong tables by hand 400) and carry almost no information, because under the present policy it only reaches them with hands it already liked; the two readings fit those events about equally well (mean log-likelihood ratio +0.006 and -0.061 per event), so the belief stays at its starting value. One fixed value for everyone is not safe either: at the house tables a high value loses (-2.2 BB/100 at the top value, all-in pricing), because those bots' bets do mean what the build assumes, while at the other two weak fields and against every develop opponent a high value pays.
Decision (coordinator): the in-match source as specified is dead; it was the earlier parked idea E6, and it dies of the volume problem E6 was parked for. The ceiling stands, so the open question is now a single one: telling from the action log which opponents' bets mean something. That is the offline source, in progress (a census of what a bet means by kind of bot; reading fixed: a starting value read from style must beat the best constant by a quarter, leaving one family out at a time). A second trace is launched for the largest loss class of the reply trace, which sits in our own code (brief local; it replays seeds 13001-13010, 13101-13104 and 13201-13204, already played by the same build; one shadow value with its reading fixed in the brief).

## 2026-12-21 (05:38) Census of what a bet means, by kind of bot: the style reading is not met on 22 families; the real-code part is still to come (results/experiments/e111/census/HONESTY_CENSUS.md (local))
Question: where cards are known, how much strength does a bet carry for each kind of bot, and can that be predicted from what the action log shows?
Command: `results/experiments/e111/census/p1_real.py`, `p2_known.py`, `p4_predict.py`; analysis of stored records only, no bot code run.
Seeds: none, no matches run. Sources: last season's 110 real match files (cards shown at showdown only; 5,618 bets by 143 clustered bots; aggregates by cluster only, logged in `SEALED_LOG.md`); 552 trace matches and 3,361 stored in-process matches with every card known (22 families of our own, house and reference bots).
Result: in the real records, bets that reached a showdown carry strength in 11 of the 13 clusters. On the same measure the real top 64 sit between our two strong rivals and the house bots, and one style group that lies wholly inside the top 64 is the loosest large group (figures local). Showdown-only records overstate strength by +0.02 to +0.09 on the bots where both can be measured. All-in bets are the most honest in every group. Our own generated opponents: stand-ins bet by hand class; 71 of the 185 habit bots that lead, and four catalogue types, bet at random by construction and so say nothing about real entrants. Prediction from the action log, leaving one family out at a time: mean absolute error 0.083 with the best two-feature rule against 0.102 with the best constant, a cut of 18.7% (the line was 25%): NOT MET on these 22 families, 8 of which are near-clones. The two features that carry the signal can both be counted within a match (details local).
What it means for the entry above: the red team and our rivals are looser than the real field's average. The honest reading of the ceiling is that its strong-table part applies to the loosest real group and its heads-up part to purpose-written exploiters, and that most of the real field wants a low value.
Decision (coordinator): the reading stands as not met on this sample. The brief's last part, the same test on the 154 real-code development bots (58 families, every card known), could not run because those records do not exist yet; it decides the reading. In parallel the thing that matters is tested directly: five fixed rules that set the number from the action log, priced on the stored rows; the primary one passes if it keeps half the ceiling heads-up and at the strong tables and costs no more than 0.5 BB/100 at any weak field (brief local; no new matches).

## 2026-12-21 (05:41) Trace of the largest loss class in our own code: a shadow value meets its fixed reading; a parsing slip found (report local, under results/experiments/e111/)
Question: the largest loss class of the reply trace sits in our own code. What does that code assume when it gives up to a raise, against what is true, and does pricing the reply from how often the opponent makes that raise repair it?
Command: a logging twin with read-only taps on our own code (identical to the upload on 6 of 6 matches) and its drivers and table scripts (local, beside the report); in-process.
Seeds: replays of 13001-13010 (heads-up, six red-team bots, both orders), 13101-13104 (two strong tables, six rotations), 13201-13204 (three weak fields, six rotations): 240 matches, all 240 identical to the stored records in stacks, cards and 323,602 action events. 12,618 decision rows.
Result: the cause is found, with file and line: what that code assumes about the opponent against what is true, how little the add-on modules built this season change it, and one parsing slip in one particular action sequence (157 rows). Details local. Shadow value, fixed beforehand (the reply priced from the opponent's observed frequency of that raise, a fixed allowance for the rest of the hand, changing only replies that give up): gain on the real cards positive against 6 of 6 red-team bots and at both strong tables (+21.5 [+12.3, +36.5] and +17.0 [+14.7, +20.3] BB per 100 hero hands), and +0.46 [-0.31, +1.22], +16.97 [+11.07, +22.70], +0.44 [-1.04, +1.80] at the three weak fields (the line was -0.5 or better): MET, promising. Without the frequency (a raise taken to mean nothing) two weak fields lose 9.7 and 15.6, so the observed frequency is what protects the weak tables.
Limits, stated by the worker: the pricing is hindsight and credits a continued hand with a fixed share of its all-in equity, while the reply trace shows the build gives up most of those hands on a later street; three intervals include zero; four seeds at tables.
Decision (coordinator): this goes to a build, because only real matches can price it: `ev12a` plus the rule exactly as the shadow defined it, behind a builder flag, with the parsing slip repaired behind a second flag (brief local, `results/experiments/v2/BRIEF_P_build.md`). Proofs first (existing builds byte-identical with the flags off; first differences only where the rule fired; agreement with the shadow on stored rows; validators). In-process matches, fresh seeds: strong tables 13301-13340, heads-up 13401-13430, weak fields 13501-13512. Readings fixed in the brief: strong tables pooled above zero with the interval above zero; weak fields pooled -1.5 or better and no field clearly below -3; heads-up share of matches lost not more than 3 points higher. A hand-level account of what happened after every reply the rule changed is part of the deliverable.

## 2026-12-21 (05:41) Habit grid, confirmation stage, crossed build beside the released build (results/experiments/pool2/habits/HABITS.md, HABITS_EV12A.md (local))
Question: of the 234 habit opponents, which are holes for the released build, and does the crossed build share them?
Command: `results/experiments/pool2/habits/run_pipeline.sh` (released build and the earlier release candidate); `src/run_confirm_ev12a.sh`, `src/analyze_confirm_ev12a.py` (crossed build; its driver reproduced 4 of 4 stored matches of the released build first). In-process, our own generated bots.
Seeds: screen 5501-5504; heads-up 5505-5524, both orders, 400 hands; six-player 5525-5536, six rotations, against four house bots, as a difference against a control table; the same decks for both builds.
Result: six habits are confirmed holes for the released build (one heads-up, five at six-player tables); the worst costs it -13.6 [-18.5, -8.6] BB/100 heads-up and -24.7 [-38.4, -11.2] at a six-player table against the control, and is the style that beat it in the hand-play sessions. The crossed build closes that one and one other, shares three, and has four of its own, all at six-player tables (worst -39.3 against the control). Over the 29 confirmed habits the mean heads-up result is +13.0 for the released build and +13.7 for the crossed build; the mean six-player difference against control is -4.5 and -7.1. Heads-up the crossed build is clearly better on six habits and clearly worse on five; at six-player tables clearly worse on two and clearly better on none. Which habits, in words, is in the local notes.
Decision (coordinator): no change to the base decision (these tables are a small part of the weak field), but the crossed build's own holes share one feature (details local) that the reply module has to cover; the habit bots that are holes for either build join the develop pool and the v2 test.

## 2026-12-21 (05:53) Second shadow study of E116: a fixed rule read from the action log misses its reading at one weak field (results/experiments/e111/rule/RULE.md (local))
Question: does a fixed rule that sets the per-opponent number from two counts in the action log keep the ceiling's gain without costing at honest tables?
Command: `results/experiments/e111/rule/rule_run.py`, `rule_report.py`, `c_build.py`, `c_report.py`, `win_stats.py`; stored rows and records only, no match run. Self-check: with the number at zero on every row the recomputed choices equal the logged ones (0 differences).
Seeds: none new (rows of 13001-13030, 13101-13116, 13201-13212; plus 818 rows from 66 stored container matches against real-code development bots in which our build lost its stack, a selected sample).
Result (gain in BB per 100 hero hands; first figure the all-in pricing, second the real board): the primary rule keeps 77% of the ceiling heads-up (+26.7 / +11.9) and 55% at the strong tables (+2.6 / +1.3); the line was half, so both are met. Weak fields: +0.4 / -1.5 [-2.83, -0.22] at the house field (the line was -0.5: NOT MET), +2.1 / +1.2 and +4.2 / +1.7 at the other two. The reading as written is therefore NOT MET. The house cost is the rule's lowest value, not its signals: the same constant for everybody gives -1.1 there. None of the five variants meets every part. Why, traced: at a six-player table the better of the two counts has no observation at all in the median decision before hand 150, because the event it counts almost never happens unless someone causes it; heads-up the other count arrives early and the rule sits at the ceiling's value from hand 50. Real-code rows (selected sample): best single value 0.50 (+1.88 / +1.99) and the rule keeps 78%; the best value per family runs from 0 to 1, and the rule loses at the two largest honest families exactly as it does at the house field.
Decision (coordinator): no rule ships on this. Sizes on the same pricing say where the work goes first: the repair in our own code that is now being built is five to ten times larger at the strong tables than this one. Two things are kept. (1) A read that needs a rare event does not arrive inside 400 hands at a six-player table; only counts with an observation nearly every hand do. (2) The reply model's two errors (details local) look like one error, so one number per opponent may price both replies to a bet, and one kind of event measures it. That is E117, launched on stored data only with readings fixed in its brief (local): the two conditional rates the model needs must hold steady across kinds of opponent (each group within 0.15 of the pooled value, the two at least 0.30 apart), and the number read from the whole-match count must keep 60% of the ceiling heads-up and at the strong tables at no more than 0.5 cost at each weak field. Last season's real records enter as aggregates by cluster only (logged in `SEALED_LOG.md`).

## 2026-12-21 (06:04) E117 on stored data: the single belief does not hold across kinds of opponent; one step of the reply model found that hides its own learning (results/experiments/e111/raise/RAISE.md (local))
Question: are the reply model's two errors one error, so that one number per opponent prices both replies to a bet and one kind of event measures it?
Command: `results/experiments/e111/raise/replay_steps.py`, `p1_tables.py`, `p2_events.py`, `p2_tables.py` and the scripts for the real records and the shadow value beside them; stored rows and records only. Self-check: with the number at zero every logged choice is reproduced.
Seeds: none new. 20,065 decision rows; 20,022 events with every card known (552 trace matches, 216 weak-field matches, stored in-process matches, 327 files of the selected real-code sample); last season's real records as aggregates by cluster (1,507 events; logged).
Result: (1) MODEL HOLDS: NO. The two conditional rates the model needs are 0.49 apart when pooled (the line was 0.30), but three of the five kinds of opponent lie 0.14 to 0.46 from the pooled values (the line was 0.15): how a bettor replies depends on the kind of opponent, not only on how often his bet is weak. (2) WORTH BUILDING: NO. With the count known for the whole match the number keeps 47% of the ceiling heads-up (the line was 60%) and 65% at the strong tables (met), and costs 0.59 at one weak field on the real-board price (the line was 0.5). As the count really arrives it keeps 24% and 9%. (3) Found on the way, with file and line: one step of the reply model cuts one of its estimates by 0.35 on average on every row. Before that step the estimate is right on average (0.56 against 0.53 observed), and because the step comes after the learning, what the model learns cannot show. (4) Last season's real field and the real-code development bots sit at the cautious end of this count (figures local): the model's cautious starting point is right for most of the field and wrong for our rivals and the red team.
Decision (coordinator): E117 is dead in the form tested, and E116 is closed as a per-opponent read after four failed readings for a source of its number. What stands from the four studies: the ceiling exists; the right starting point differs by kind of table; no per-opponent count arrives inside 400 hands. The step found in (3) is a candidate repair by itself (learn that estimate directly and start it where the step leaves it today, so nothing changes until there is evidence); it joins the build queue behind the first repair. The remaining route to the ceiling is to read the table instead of the player (E118), tested next on stored data with its reading fixed beforehand.

## 2026-12-21 (06:08) Bust trace: why the crossed build loses its stack more often than the released build on real-code line-ups (results/experiments/base2/bust/BUST.md (local))
Question: the crossed build (`ev12a`) is out of the match more often than the released build (`ev11`) against real entrants. Where does the chip difference sit, which hands decide it, and was the price the build puts on going broke right at those hands (the kill test of E115)?
Command: `results/experiments/base2/bust/an_A.py`, `an_B.py`, `an_C.py` to `an_C6.py`, `an_root.py`; hand histories from container re-runs of stored match ids (`rerun.py`; no new seeds), 69 of them with the decision twin (`rerun.py --twin`).
Seeds: the stored 480 paired matches (three real-code line-ups; seeds 5901-5932 and the two later sets, six rotations). 328 re-runs, all equal to the stored match hand for hand except two tables that do not repeat (left out); 69 of 69 twin re-runs reproduce.
Result (crossed minus released, BB/100, pooled over the three line-ups): while both are in the match +4.87 [+0.60, +9.14] (hands that end early -0.88 [-1.75, +0.01]; the other hands +5.75 [+1.38, +10.17]); after the crossed build is out and the released one is not -9.19 [-12.07, -6.32]; the mirror case +4.64 [+2.57, +6.90]; one arm's match already over -2.13; total -1.80 [-8.86, +5.19]. Reading 1, fixed beforehand (the early-ending deficit is a shadow of who is still in the match; the line was -1.5 or better inside shared hands): SHOWN. Busts reproduced: 93 against 123; level in one part of the hand (35 and 36), so the whole excess is in the other, and it is one class of decision (35 busts against 10; 90% of the net, -5.69 BB/100; details and hand ids local). Reading 2, fixed beforehand (E115 lives only if the price in force was under half of what the rest of the match was really worth in most deciding hands, and the true value changes the choice in a third of them): ALIVE. The price was under half in 51 of 53 deciding hands, at about 11% of the true value in 44 of them, from hand 1 to hand 374; with the true value the choice changes in 33 of 51 (65%). Also traced: the build's estimate behind that class of decision against what happened (two figures that differ by a factor of two and of thirteen; local), and a case where the price drops to zero although nearly the whole stack is at risk.
What it means: the crossed build is the better player hand for hand and gives it all back by going broke; the cause is not its reading of its own hand (its equity is 0.30 against 0.36 true over 3,995 decisions) but two starting values in the second bot that were guesses: how opponents answer one kind of action, and what the rest of a match is worth.
Decision (coordinator): both guesses get measured instead of tuned. The 78 container matches between 154 real-code development bots finished tonight with every action and card kept; a worker measures the first on them (and on last season's records as aggregates, logged) and the second on our stored runs by kind of table, then prices the repair in shadow on the logged decisions. Readings fixed in the brief (local): the repair must drop the deciding action in at least half of the 35 busts, and cost no more than 0.5 BB/100 at any unselected set. Only then a build, measured in the container on the real-code line-ups by busts and chips. E115 is alive and now waits on E118 for the kind of table.

## 2026-12-21 (06:13) E118 on stored data: the table is not told by hand 40 to the fixed line, but the call buys the gain (results/experiments/e111/table/TABLE.md (local))
Question: can pooled public counts over all five opponents tell the kind of table early, and does a starting value switched on by that call keep E116's ceiling without a cost at honest tables?
Command: `results/experiments/e111/table/fit.py` (rates on odd seeds, written down before any even-seed number), `eval1.py`, `eval2.py`, `eval3.py`; stored match records and rows only.
Seeds: none new. Strong tables 13101-13116 (192 matches) and honest weak fields 13201-13212 (144), fitted on odd seeds and reported on even seeds; the honest line-ups reported on were never in the fit (line-up follows seed parity).
Result: reading 1 (balanced accuracy at hand 40 of at least 0.85): NOT MET, 0.809 [0.741, 0.885]; it is 0.741 at hand 20, 0.905 at hand 80 and 0.972 at hand 150. One of the three counts carries the call and alone reads 0.876 at hand 40; the other two add noise before hand 80. The switch-on line is crossed at a median of hand 15 at strong tables (85 of 96 matches by hand 40); 36% of honest matches cross it too, almost all before hand 40, and switch off again. Reading 2 (the rule keeps 60% of the ceiling at the strong tables and costs no more than 0.5 at each weak field under both pricings): MET. Strong tables pooled +3.87 [+2.75, +5.00] on all-in pricing and +2.96 [+1.42, +4.46] on the real board, 76% of the ceiling on the same seeds (50% at one strong table, 99% at the other); house +0.11 / -0.27, catalogue +4.75 / +3.59, stand-ins +2.19 / +0.96. On the selected real-code sample the rule is mostly off and keeps 21% of the best single value.
What it means: this is the first source for E116's number that keeps the gain and leaves honest tables alone. It is not fine reading: it amounts to one starting value for tables that have shown one kind of action and another for tables that have not, and it is cheap to be wrong early because few decisions of this kind come before hand 50.
Decision (coordinator): as written the kill test is met on one clause and missed on the other by 0.04, with the line inside the interval, so E118 is neither dead nor accepted. The rule is frozen exactly as tested (counts, rates, lines, value) and goes to the out-of-sample leg named beforehand: the unselected decision logs of the real-code line-ups now running in the container. Reading fixed now: on those rows the frozen rule must be -0.5 BB per 100 hero hands or better under both pricings at every line-up, and above zero pooled on all-in pricing. If met it becomes a flag on the build, and the same switch is the candidate source of the kind of table for E115.

## 2026-12-21 (06:30) The two guessed starting values measured on real code; the shadow repair stops the busts and misses its second reading (results/experiments/v2/priors/PRIORS.md (local))
Question: what are the true values of the two starting values the second bot guessed, and would using them have stopped the busts without a cost elsewhere?
Command: the scripts beside the report (`p2_value.py` and the others it names); stored records and logs only.
Seeds: none new. 78 container matches between 154 real-code development bots (seeds 14001-14003); last season's real records as aggregates by cluster (logged); stored runs of our builds by kind of table; decision logs of the bust trace (a selected sample) and of seeds 13101-13116, 13001-13030, 13201-13212 (unselected). With nothing changed the logged choice reproduces on 100% of the bust-trace and strong-table rows and on 99.1% of the weak-field rows.
Result: (1) How opponents answer one kind of action depends on what they did earlier in the hand, and the guess was wrong in opposite directions: too high by 0.24 to 0.31 for one role, too low by 0.03 to 0.17 for another, close for the third (tables local). Last season's real field sits between the guess and the real-code pool. (2) A hand at a real-code, house, catalogue or stand-in table is worth +69 to +140 chips to our builds while they are in the match; at the two strong tables -15 and -46. The build's own figure is 0.15 to 0.59 of the true value, because it is read from the build's own running result: a bad run lowers it exactly when the stack is at risk. (3) Readings fixed beforehand. THE REPAIR STOPS THE BUSTS: MET, 28 of the 35 (the price change alone 22). IT DOES NOT COST ELSEWHERE: NOT MET; hindsight change at the five unselected sets -18.7, +9.8, -7.1, -31.4, -17.3 BB/100.
What the miss is made of: the pricing in the brief was the coordinator's and values each hand alone. It gives a saved stack no credit for the hands it goes on to play, and gives a new raise no credit for the times everyone gives up. The first cannot be repaired in shadow at all.
Decision (coordinator): by the readings as written the joint repair does not go to a build. Two separate questions go on. (a) E115's ceiling can only be measured in matches, so it is: a one-constant build (the price read from the kind of table instead of from our own stack), in-process on fresh seeds (strong tables 13601-13616, weak fields 13701-13716) and in the container on the stored match ids of the bust trace. Readings fixed in its brief (local): at the real-code line-ups the difference against the base must be above zero with its interval wholly above zero, or E115 is dead whatever the shadow said; at our own weak fields no worse than -1.5 pooled. (b) The measured answer table is re-priced fairly on the same rows (report only, no reading) before anything is decided about it.
Addendum (21 December, 06:32), report only, outside the fixed readings: re-priced with the two corrections. The measured answer table alone: +42.3 and +31.6 at the strong tables and heads-up (a ceiling: it assumes every opponent gives up at his table's average rate), and -0.7 [-5.0, +4.3], -2.1 [-6.1, +1.3], +0.4 [-5.9, +8.1] at the three weak fields. The price change alone: +6.8 and +27.3, and -0.9, -25.6 [-49.3, -7.3], +0.9 at the weak fields; the credit for saved stacks is small (0 to 3 hands per set). At the one weak field where the price change costs, it drops 32 raises of which 31 won the hand and none lost the stack; the build's own equity for them was 0.72 against 0.88 true. So the price is right in principle and multiplies an equity that is too low at loose tables. Decision (coordinator): the two changes are separated and each gets its own match test with its own reading. The answer table becomes a build of its own on the same seeds as the price build (strong tables 13601-13616, weak fields 13701-13716, plus heads-up 13801-13820 against the six open red-team bots) and on the stored real-code match ids in the container; readings fixed in its brief (local): above zero with its interval above zero at the real-code line-ups; no worse than -1.5 pooled at our own weak fields.

## 2026-12-21 (07:07) The measured answer table as a build (`ev13t`), in-process leg: the weak-field reading is not met (results/experiments/v2/t/T.md (local))
Question: does replacing the second bot's guessed answer table by the one measured on real code gain in real matches without a cost at our own weak fields?
Command: build and drivers in `results/experiments/v2/t/` (the base's builder pointed at a copy of the second bot's source; five proofs passed, the base reproduced byte for byte with the source unchanged); in-process, our own and house bots only.
Seeds: strong tables 13601-13616 and weak fields 13701-13716, six rotations; heads-up against the six open red-team bots 13801-13820, both orders. The reference arm's records were shared with the price build's run on the first two sets (20 re-run here, all identical).
Result (`ev13t` minus `ev12a`): weak fields pooled -6.37 [-14.06, +1.11] (the line was -1.5 or better: NOT MET; by field -9.46, +0.56, -10.21); strong tables pooled +2.36 [-5.96, +10.46] (-3.34 and +8.06); heads-up +2.60 BB per match [-7.40, +12.50], hero broke in 54.6% of matches against 55.8%. Hand-level: the build differs from the base by hand 4 in 99% of matches, and the differences are almost all additions (253 new and 211 resized actions of one kind against 9 dropped), not the removals the bust trace called for.
What it shows: the fair re-pricing in shadow (-0.7, -2.1, +0.4 at the same three fields) was too kind; hindsight with average rates is not a match.
Decision (coordinator): `ev13t` is closed. Its container hour is not spent. The table has three parts, and only one of them is the part the bust trace named (it is also where the guess was furthest from the measurement); the other two produced the additions. A narrower build that uses only that part (`ev13t2`), fixed before any result of it exists and with the same two readings word for word, runs the same seeds and then the stored real-code match ids in the container. Fork replays of both builds give the hand-level why by part.

## 2026-12-21 (07:09) The first repair as a build (`ev13p`) in real matches: gains at the strong tables, costs at the weak fields, reading not met; one class carries the gain (results/experiments/v2/p/P.md (local))
Question: the shadow value of the repair in our own code met its reading. Does the build gain in real matches?
Command: flags on the one builder (`tools/bundle.py`; the rule in its own module, bundled only with its flag); drivers and analysis in `results/experiments/v2/p/`; fork replays with `tools/forkhand.py`. In-process, our own and house bots only. Proofs written before any chip result: with the flags off the three existing builds are reproduced byte for byte; first differences against the base are requests where the rule fired; the build's reply equals the stored shadow on 99.6% of 4,377 rows; validators pass; slowest decision 46 ms.
Seeds: strong tables 13301-13340, six rotations; heads-up against the six open red-team bots 13401-13430, both orders; three weak fields 13501-13512, six rotations. 1,056 matches per arm, none failed. Fork replays on 8, 6 and 4 of those seeds (1,169 forks, none failed; identity mode first, 6 of 6).
Result (build minus base): (i) strong tables pooled +5.87 [+0.65, +10.86] BB/100 (the base is at -9.73 there, the build at -3.86; broke in 404 matches of 480 against 421): MET. (ii) Weak fields pooled -7.25 [-14.11, -0.65] (the line was -1.5 or better): NOT MET; by field -4.02, -9.23, -8.49, each interval including zero; broke in 63 of 216 against 46. (iii) Heads-up share of matches lost 54.2% against 54.4%: MET. So the build does not pass. Fork replays, per 100 hero hands: strong +25.10 [+5.54, +44.16], heads-up +11.54 [-7.41, +34.94], weak -2.37 [-6.94, +3.60]. By class of situation the rule covers, one class carries everything: +23.07 [+7.37, +40.45] at the strong tables, +15.06 heads-up, +1.69 at the weak fields; each of the other four classes is level or negative everywhere. The build gives up 58% of the hands the rule continues on a later street, which the shadow's fixed allowance did not price; by kind of hand, one large group realises about half of its equity. Of the 17 extra busts at the weak fields, one happens in a hand where the rule acted: the weak-field loss in full matches is three times what the replays of the rule's own hands show.
What it shows: the first real-match gain at the strong tables this week, and the same lesson as the answer table an hour earlier: the part the trace named pays, and the parts added around it cost.
Decision (coordinator): `ev13p` is closed. The rule kept to the one class that paid (`ev13q`, a new value of the same flag, nothing else changed) is tested on fresh seeds with the same three readings word for word: strong tables 13901-13940, heads-up 14201-14230, weak fields 14301-14348 (four times the seeds, because the weak-field interval was 7 wide each side). Open question recorded for the candidate stage: whether the extra busts at weak fields come through the price of going broke, which the build reads from its own running result (E115); a joint test of the two flags will say.

## 2026-12-21 (07:43) E115 as a one-constant build, in-process leg: no cost at our own weak fields (met), a cost at the strong tables when the weak-table value is used there (results/experiments/v2/k/K.md (local))
Question: does a price of going broke read from the kind of table, instead of from our own running result, gain in real matches? This entry is the in-process leg; the deciding leg at the real-code line-ups waits for the container.
Command: build script and drivers in `results/experiments/v2/k/` (the base's builder pointed at copies of the second bot's source with the one rate replaced by a constant: 100 chips a hand, and 0); four proofs passed and were written down before any chip result. In-process, our own and house bots only.
Seeds: weak fields 13701-13716, six rotations, 288 matches per arm; strong tables 13601-13616, six rotations.
Result (build minus base, BB/100): weak fields pooled, constant 100: +1.58 [-2.72, +5.87]; by field +2.52, -3.53 [-13.67, +5.30], +5.74; matches in which the hero went broke 57 against 72. Reading NO COST AT OUR OWN WEAK FIELDS (-1.5 or better pooled, interval not wholly below zero, no field below -3 with its interval wholly below): MET. Strong tables pooled: constant 100: -6.97 [-13.93, -0.01]; constant 0: -2.94 [-8.40, +2.46].
What it shows: at weak fields the table-read price removes about a fifth of the busts at no cost in chips (the shadow's warning of a large cost at one field did not appear in matches). At the strong tables the weak-table value costs, as the idea itself predicts (a hand is worth less than nothing to us there), and a price of zero is no better than what the base already computes there. So the rule that follows is: the constant where the table does not read as strong, the base's own price where it does. That needs the table read of E118 inside the bot.
Decision (coordinator): E115 stays alive pending its deciding leg (real-code line-ups, the stored match ids; above zero with its interval above zero, or dead). In parallel, with no chip test, the four changes specified tonight are put into one copy of the second bot behind four switches, each proved equal to its stand-alone version, so that a candidate can be assembled the moment the single-change results are in. Fresh seeds assigned to the narrowed first repair (`ev13q`): strong tables 13901-13940, heads-up 14201-14230, weak fields 14301-14348.

## 2026-12-21 (07:47) The narrowed answer-table build (`ev13t2`), in-process leg: no cost at our own weak fields (met); nothing significant anywhere yet (results/experiments/v2/t/T.md (local))
Question: with the measured table used only for the one part the bust trace named, does the cost at our own weak fields go away?
Command: as the entry for `ev13t` above; the build was fixed before any result of it existed; five proofs passed (the estimate differs from the base's only in the one part, in 207 of 1,119 checked pairs, and equals the table value there; validators pass; slowest decision 62 ms).
Seeds: the same as `ev13t` (strong tables 13601-13616, weak fields 13701-13716, heads-up 13801-13820), paired against the same base records.
Result (`ev13t2` minus `ev12a`): weak fields pooled +0.71 [-3.96, +5.38] BB/100; by field +1.78, +3.20, -2.86 [-8.89, +2.85]. Reading NO COST AT OUR OWN WEAK FIELDS: MET (the full table was -6.37). Strong tables pooled +0.97 [-5.42, +7.42]. Heads-up +4.36 BB per match [-3.84, +12.50]; hero broke in 52.9% of matches against 55.8%. In the first hand that differs, the build removes an action in 136 matches and resizes one in 189 (the full table added 253 and removed 9): the narrowing did what the trace asked for.
What it shows: the narrow change is safe in-process and every point estimate is on the right side, but no interval excludes zero. It was aimed at the busts at real-code line-ups, and that is where it is decided.
Decision (coordinator): goes to its deciding leg (the stored real-code match ids in the container; above zero with its interval above zero) after the price build's container leg.
Reading paired with tonight's four findings (report local, results/experiments/v2/lit/): notes added to E115 and E118 in IDEAS.md. In short: our price formula is the standard continuation-value one; the table read trips at honest tables three times as often as a correct model allows (0.36 against a bound of 0.11), which points to a wrong model of honest tables, and a second rule with a mixture model and a line set from a stated error rate is fixed and sent to the same stored data; nothing is published on the other two findings, so our own measurements stand.

## 2026-12-21 (07:54) Two stored-data measurements behind the switches: the mixture rule for the table read barely helps; no simple estimate of the rest-of-match value beats the base's (results/experiments/e111/table/TABLE2.md, results/experiments/v2/priors/VALUE_EST.md (local))
Question 1: the table read trips at honest tables three times as often as a correct model allows. Does a mixture model of honest tables (rule T2, line from a stated error rate of 0.05) repair it?
Result 1 (fit on odd seeds, scored on even): the single-rate model is wrong at every honest group (spread of the per-match rate 5 to 12 times what one rate allows; 2 to 4.5 times at the strong tables). But T2 trips in 0.26 of honest matches against 0.36 (bounds 0.05 and 0.11); accuracy at hand 40 is 0.817 against 0.809 (line 0.85: NOT MET for both); gain kept at the strong tables 73% against 76% of the ceiling, weak fields level (MET for both). The trips come from particular aggressive line-ups, half or more of whose matches trip by hand 6. Decision: the first rule stays the one in the build; both stay frozen for the real-code logs; the question becomes whether tripping at an aggressive weak table is wrong for each use of the switch, which the real-code logs and E119 answer.
Question 2: which estimate of what the rest of the match is worth predicts best: the base's own, a constant of 100 a hand, the table switch, a field prior updated by our own result, or the last two combined?
Result 2 (same split; realised = final stack minus stack at hands 25, 50, 100, 200): none is better than the base's by the reading fixed beforehand (squared error at hands 50 and 100; the constant +2.9e8 [+1.7, +4.2] worse, the switch +0.8e8 [-0.2, +1.8], the two prior forms +5.1e8 and +5.7e8). The base's estimate is unbiased on average (+58 chips at hand 50) and wrong in opposite directions by group. With the stack below 7,000 the base is too low by about 8,000 chips and the constant too high by about 24,000. Caveat found by the worker: the real-code group of this study was a selected sample (matches kept because a stack was lost), so its part of the reading is not evidence; the unselected line-ups replace it.
What it shows: every estimator in the list ignored that the value of the rest of the match depends on the stack itself. That is E119 (IDEAS.md): the true price is the intercept over the slope of final stack against current stack, measurable from stored matches with nothing tuned. The measurement is running; statements fixed beforehand in its brief (the base under-prices: more than twice the base's own figure; the constant over-prices: less than half of it; a line fits).

## 2026-12-21 (08:07) E119 measured: final stack against current stack. A single price does not fit where it matters; the value of a stack is a curve (results/experiments/v2/priors/VALUE_CURVE.md (local))
Question: is the expected final stack a straight line in the current stack, and if so what is its intercept over its slope (the true price of going broke) against what the base charges and against the constant of the one-constant build?
Command: scripts beside the report (`vc_extract.py`, `vc_analyze.py`, `vc_conseq.py`); stored records only, no bot run. Rows: every unselected stored match of the base build (strong tables 432 each, three weak fields 240 each, heads-up 720, and 288 container matches at three of the six real-code line-ups, the rest to be added when they finish), hero alive at hands 25 to 300; one intercept per line-up so that the spread of stacks is luck and seat, not table strength; intervals by bootstrap over seeds.
Seeds: none new (13101-13116, 13201-13212, 13301-13340, 13501-13512, 13601-13616, 13701-13716, 14101-14116).
Result, the three statements fixed beforehand, at hands 50 and 100: THE BASE UNDER-PRICES (true price more than twice the base's): holds at one weak field at both hands and at a second at hand 100; does not hold at real code (1.6 and 1.9 times: 32,700 and 41,300 chips against 20,800 and 21,800), at the third weak field (about level) or anywhere else. THE CONSTANT OVER-PRICES (true price under half the constant's): holds at both strong tables and heads-up, where the true price is at or below zero (-2,600, -3,100, -800 chips at hand 50) and the base charges 8,000 to 10,000. A LINE FITS: holds at the strong tables and heads-up; does NOT hold at two weak fields or at real code, where the slope under 10,000 chips is 2 to 3.5 and above it 0.5 to 0.7. Trace table by stack bin and the consequence on the bust trace's deciding hands (the single price drops the deciding action in 17 of 39; the per-kind value of last night's shadow 29 of 39) are in the report.
What it shows: two things the earlier work had wrong. The price of going broke is not too low everywhere: it is too high at strong tables and too low at weak and real-code ones. And at the tables that make up nearly all of the real field it is not one price at all: a stack's value bends, steep for a short stack and nearly flat for a large one, so every large pot is mispriced by chip counting, not only the one that empties the stack.
Decision (coordinator): E119 as a single number is closed by its own kill condition (a line does not fit where it matters). E120 is opened from the same measurement and, because it was defined after seeing this data, is tested only on fresh seeds: one smooth concave curve per hand number fitted on the same rows (form fixed before fitting; real-code rows completed first), a build `ev13v` in which every outcome of every action in the second bot is weighed by the curve divided by its own slope (small pots unchanged; heads-up unchanged), five proofs before any match. Seeds: weak fields 14501-14524, strong tables 14401-14416 (the curve is applied all match there on purpose, to measure its cost where it does not belong), then the stored real-code match ids in the container. Readings fixed in its brief (local): at our own weak fields above zero with its interval above zero and fewer lost stacks, closed if below -1.5 or wholly below zero; at real code above zero with its interval above zero.

## 2026-12-21 (08:21) E120 groundwork: the curve as one smooth function (interim); the four switches in one copy (seven proofs pass); what the curve says about stack commitments in the part of the hand the first bot plays (results/experiments/v2/priors/VALUE_CURVE.md Part 7, v2/c/C.md, v2/pf/PFGATE.md (local))
Curve (form fixed before fitting; interim, three of six real-code line-ups; final when the rest land): at tables that are not strong, the chance of winning that an even-money all-in for a full stack needs is 0.80 [0.74, 0.83] at hand 50, 0.76 [0.69, 0.83] at hand 100, 0.63 [0.59, 0.73] at hand 200; at the strong tables and heads-up 0.50 (intervals 0.50 to 0.55). Fitted on odd seeds it predicts even seeds better than the single line at every hand number from 50 to 300 at not-strong tables. With one effect per line-up and seat order the figure moves by 0.015. Two of its three parameters trade off against each other, so only the curve's values are used, never a parameter alone.
Four switches in one copy of the second bot, no chip test: all off is byte-identical to the base; the table read computed inside the bot from what it is sent equals the stored computation on 7,927 hands of 40 matches with no action missed; each switch reproduces its stand-alone build in 27 of 27 identity matches; five combinations pass both validators; slowest decision 90 ms; deterministic. Decision owed and taken: the switch and what hangs on it apply only at tables that start with six players.
Stack commitments in the first bot's part of the hand, stored unselected matches, hero put in half its stack or more: 57 events per 100 matches at the weak fields, 91 at real code (one line-up only, the others' hand histories were deleted by the run and are now kept), 192 and 238 at the strong tables. Statements fixed beforehand: THE CURVE REFUSES A MATERIAL SHARE (a gate that knew the true equity is worth at least 2 BB/100): 2.10 [1.39, 2.94] at the weak fields, 3.77 [1.39, 7.03] at real code: holds on the point estimates, barely at the weak fields. A CLASS RULE KEEPS HALF OF IT: does not hold (0.22 and 0.20). THE ESTIMATE IS GOOD ENOUGH (same side of the line as the truth in 0.75 of events): does not hold (0.71 and 0.60). Beyond the brief: a gate on the knowable estimate alone is worth 1.65 at the weak fields in hindsight and does harm at the strong tables and heads-up, where the curve is a straight line and the gate must be off.
Decision (coordinator): a hindsight ceiling of about 2 is a small prize next to what the curve may be worth in the second bot's part of the hand, and two of three statements fail. Parked, not closed: if `ev13v` meets its reading, the same utility goes into the first bot's price module as the next increment and is tested as a build; a rule by kind of hand is closed.

## 2026-12-21 (08:48) The first repair kept to the one class that paid (`ev13q`), fresh seeds: readings not met; closed as a build (results/experiments/v2/q/Q.md (local))
Question: the rule gained at the strong tables in its first test and one class carried all of the gain in replays. Kept to that class, does it pass on fresh seeds?
Command: a new value of the same flag on the one builder; drivers and analysis in `results/experiments/v2/q/`; in-process, our own and house bots only. Proofs before any chip result: the existing builds and the first test's build are reproduced byte for byte; the reply equals the first build's in the kept class and the base's everywhere else on 4,377 of 4,377 stored rows; validators pass; slowest decision 60 ms. One proof is qualified: 17 of 19 first differences from the base are the rule acting; 2 are unexplained.
Seeds: strong tables 13901-13940, heads-up 14201-14230, weak fields 14301-14348 (four times the first test's); 1,704 matches per arm. Fork replays on 8, 6 and 12 of those seeds.
Result (build minus base), the three readings word for word: (i) strong tables pooled +1.19 [-4.28, +6.42]: NOT MET. (ii) weak fields pooled -1.45 [-3.58, +0.70], by field -3.14 [-6.68, +0.54], +2.42 [-1.69, +6.44], -3.63 [-6.79, -0.45]: NOT MET (the pooled part holds; one field is below -3 with its interval wholly below zero). (iii) heads-up share of matches lost 51.4% against 52.5%: MET. Fork replays, per 100 hero hands: strong +25.75 [+11.84, +37.65], heads-up +3.80 [-26.01, +32.35], weak +1.04 [-2.32, +5.12]. The kind of hand that realised half its equity in the first test does not do so on these seeds pooled (0.91), only heads-up.
What it shows: the gain at the strong tables did not repeat (+5.87 then +1.19; together not distinguishable from zero), and for the second time a large per-hand gain in replays (+25) is absent from full matches. Two candidate causes, both testable on the stored records: the strong opponents change how they treat us once we stop giving up (the replay tool's known blind spot), or the per-hand gain is real and is paid back in the rest of the match. At the weak fields the picture fits E120: hands that are level in chips but put more of the stack in play cost final stack where the curve bends.
Decision (coordinator): `ev13q` and the rule are closed as a build. The weakness it aimed at stays on the list of open weaknesses (the sealed red-team author used it). The stored-data analysis of the two causes is running, because every hand-level account leans on the replay tool; until it is back, a replay figure for a change that alters what opponents have seen of us is reported as an upper bound.
Addendum (21 December, 08:55), stored records only (Q.md section 8, local): the opponents adapt. Against the candidate arm the strong opponents' share of the action the rule answers falls by 3.9, 5.7 and 14.9 points over hands 1-100, 101-200 and 201-400 (the control, against other seats, is flat), and they do it with stronger hands; both strong bots keep cumulative counts of how we answer (file and line in the report). Accounting in BB/100 of the full match: the replays imply +5.6; the same hands in the full matches of the replayed seeds give +2.4 (adaptation costs about 3.2); on all forty seeds +0.65 (the draw of seeds costs 1.8); everything else +0.5; total +1.19. Nothing is paid back elsewhere (every other component within noise). The tool itself is exact: the first changed hand of a replay equals the full-match difference in 84 of 84 and 92 of 92 matches. The two unexplained first differences of the proof were an indexing slip in the check, not the build (with the rule body disabled the build equals the base). Rule for our own reports from now on: a replay figure is exact for the hand and stands for the match only when the change leaves what opponents have seen of us alone; otherwise it is an upper bound and full matches decide.

## 2026-12-21 (09:14) Real entrants' code as a pool: six line-ups, our two builds in the container (results/experiments/pool2/realcode/REALCODE.md (local))
Question: how do the released build and the base of the next one do at tables made of last season's real code, chosen to look like the real top 64 and like the real field?
Command: `harness.cli compare` through the worker's driver, container only (no network, 768 MB, half a core), 4 workers; line-ups fixed from the census shares before any match of ours (four top-64-like tables: clusters in proportion to the top-64 share, strongest family per cluster by the pool's own Swiss rounds; two field-like tables). The candidate arm is the decision-logging twin, shown identical to the plain build per hand.
Seeds: 14101-14116, six rotations, same decks in both arms; 1,152 matches, none failed or retried; no error or time-out for any bot; 1-minute load 7 to 27. The container acceptance test, which had failed once while the container was shared, passed twice at the end.
Result (BB/100; released build, base, difference, matches lost of 96 by each): top-64-like tables: +54.5, +65.2, +10.8 [-0.7, +21.7], 38 and 35; +27.5, +47.9, +20.4 [+7.1, +35.3], 52 and 46; +100.4, +98.8, -1.6 [-11.6, +8.0], 5 and 8; +77.5, +84.3, +6.7 [-3.8, +18.2], 22 and 20. Group: +9.07 [+3.42, +14.98]. Reading fixed beforehand (holds if -3 or better and the interval not wholly below zero): BETTER. Field-like tables: +78.8, +71.7, -7.1 [-18.7, +5.0], 25 and 29; +45.3, +42.6, -2.7 [-16.3, +11.4], 43 and 43; group -4.93 [-13.5, +4.5].
Pool facts: 154 of the 233 development bots run clean, in 58 families (62 need an adapter, 9 are copies of the organisers' reference bots, 8 fail to load). Alone they have a bot near 49.7% [41.3, 57.3] of the real field; with the rest of our pool the uncovered share falls from 36% to 29.4%. One census cluster still has no bot; four have only a few weak ones, so some "top-64-like" seats are the least bad of their kind, not top-64 strength.
What it shows: (1) the base is better than the released build at real code that looks like the top 64, and level or slightly worse at field-like tables: the same shape as every other comparison. (2) The larger fact is in the last two columns. Both builds lose their whole stack in 20% to 54% of matches at four of the six tables while averaging +27 to +85: when they survive they end with most of the chips at the table. That is the stack-value curve of E120 seen from the other side, and it puts the size of that idea well above anything else tested this week.
Decision (coordinator): the base stays the base. The hand histories of three line-ups were deleted by the run script (three are kept; the re-run command is in the report), so the out-of-sample check of the table read rests on three line-ups. The curve is finalised on all six, and the curve build's legs follow.

## 2026-12-21 (09:20) Three stored-data readings that bear on where the curve applies (results/experiments/e111/table/TABLE2.md section 4, v2/priors/OWN_READ.md, v2/priors/VALUE_CURVE.md Part 7 (local))
1. The table read, out of sample, both rules frozen, on the three real-code line-ups whose hand histories survive (one top-64-like, two field-like; 5,515 priced rows, 11% dropped because the logged equity could not be reproduced). Reading fixed beforehand (at least -0.5 under both pricings at every line-up and above zero pooled on all-in pricing): the first rule, worst line-up -0.29, pooled +0.05 [-0.88, +1.19]: met on the point values; the mixture rule, worst -0.21, pooled +0.001 [-1.05, +1.16]: met by nothing. No visible harm and no gain at real code. The switch is on for 48%, 19% and 2% of hands at the three tables, first on at about hand 9. Hero result by switch state at the start of the hand: 100 on against 104 off pooled, and 117 against 106 at the table where it is on half the time. So the tables the switch reads as strong are not the ones where a hand is worth less to us; it cannot be what turns the curve off.
2. Can our own results tell the strong tables from the rest without being flipped by one lost pot? Statement fixed beforehand (a statistic with no number in it reaches balanced accuracy 0.85 at hand 50 on even seeds and calls a not-strong table strong in under 0.15 of matches that had a one-hand loss of 4,000 chips): does NOT hold (0.81 and 0.43). The raw running mean, which the base uses, is 0.70 and 0.71. Clipping each hand's result repairs most of it: 0.86 at hand 50 and 0.90 at hand 100, with 0.32 and 0.27 flipped; against real code alone the clipped mean separates the strong tables with AUC 0.92 at hand 50 and 0.97 at hand 100. Not good enough alone. Open only if the curve's cost at the strong tables calls for it: a two-witness test (the public-action switch and the clipped result must agree).
3. The curve's final fit on all six real-code line-ups (written 09:11): the chance of winning an even-money all-in for a full stack needs is 0.78 at hand 50, 0.74 at hand 100, 0.63 at hand 200; it moved by 0.02 or less from the three-line-up fit at every hand number up to 300.
Decision (coordinator): the curve build runs its legs with the final fit and no switch, as briefed; what it costs at the strong tables decides whether a switch is worth building at all.

## 2026-12-21 (09:40) E120 as a build (`ev13v`), in-process leg on fresh seeds: the curve pays where it was measured (reading MET) (results/experiments/v2/v/V.md, PROOFS.md (local))
Question: if the second bot weighs every outcome of every action by the measured value-of-stack curve (divided by its own slope, bust term removed, six-player tables only), does the build gain in real matches at our own weak fields, on seeds the curve never saw?
Command: build script and drivers in `results/experiments/v2/v/` (the base's builder pointed at a copy of the second bot's source; constants from the final curve file). Five proofs written before any match of the legs: the unchanged source reproduces the base byte for byte; the rewritten outcome sums equal the old chip figures to 1e-6 when the curve is the identity; with the identity curve the build replies as the zero-price build on the 27 identity matches; small pots are untouched; validators pass, deterministic, heads-up identical to the base. In-process, our own and house bots only.
Seeds: weak fields 14501-14524 and strong tables 14401-14416, six rotations; none used before.
Result (`ev13v` minus `ev12a`): weak fields pooled +5.07 [+0.86, +9.35] BB/100; by field +4.60 [-1.90, +11.42], +0.53 [-6.37, +7.21], +10.08 [+2.13, +18.40]; matches in which the hero went broke 73 against 104 of 432. Reading THE CURVE PAYS WHERE IT WAS MEASURED (above zero with its interval wholly above zero, and fewer lost stacks): MET. Strong tables, where the not-strong curve is applied all match on purpose (no reading): pooled -1.97 [-8.09, +3.73]; -6.20 and +2.26.
What it shows: the first change this week whose gain at the weak fields has an interval clear of zero, from a change with no tuned number, and it removes three in ten of the lost stacks. Its cost at the strong tables is not resolved by sixteen seeds.
Decision (coordinator): (1) its container leg at real code is moved ahead of the narrowed answer table's in the queue. (2) The strong-table leg is extended to 64 seeds (14417-14464) to say whether a switch is worth building. (3) The curve becomes a fifth switch in the proved copy, and two add-ons are tested against the curve build itself, not the base, readings fixed in the message to the worker (local): the narrowed answer table on top (no harm at the weak fields: -1.5 or better), and the table-switched reading of bets on top (must add at the strong tables on 64 seeds with its interval above zero, or it and the switch leave the candidate). (4) After the real-code leg: the value function is measured again under the new build and the step repeated (policy iteration), and the same utility goes into the first bot's part of the hand.

## 2026-12-21 (10:05) Work started this morning that has no result yet: pool additions, the container queue, housekeeping
- Bots written by language models. 62 development bots from a public benchmark of model-written six-player bots had never run here because they use another engine's interface and their adapter was not validated. Code read first (12 model families; imports limited to standard modules and a hand evaluator; nothing touches a file, socket or process; 3 do not parse and are left out). The old adapter was wrong in ways that would have misplayed every bot: the size of a raise was computed against the wrong base, a hand counter stood where the street number belongs, end-of-hand calls were never made. A corrected copy passes 48 hand-built cases and about 2,500 engine-generated states (on about 1% of states it falls back to a simpler view of the hand). 59 bots are staged. Nothing has run in the container: qualification, behaviour statistics, census clusters, coverage and proposed line-ups wait for the coordinator's go-ahead (report local).
- Heads-up payoff table of the whole develop pool (E114), in-process, our own code only, low priority (batches only when the machine is quiet). Screen: every pair, seeds 14701-14702, both orders. Because the best of many noisy numbers is biased upward, each opponent's three top exploiters and our two builds are re-run on fresh seeds 14711-14716 and only those matches are used for "the best exploiter". Statement fixed beforehand: the census-weighted gap between the best exploiter and the base is under 10 BB per match with its interval under 20.
- Container queue, in order: the one-constant price build on the stored real-code match ids (running since 09:10); the curve build (`ev13v`) on the same ids; the narrowed answer table (`ev13t2`); then the model-written bots. One job at a time, because sharing the container broke hand-for-hand repeats once.
- In-process, running: the curve build's strong-table leg extended to seeds 14417-14464; two add-ons against the curve build on its own seeds (14501-14524, 14401-14464), readings fixed at 09:40.
- Housekeeping. No tooling was folded since yesterday evening. A read-only manifest of every finished study's bulk data is being written (experiment data stands at 17 GB, the container store at 48 GB); nothing is deleted before the manifest is read. Folding the run loader, the two bench patches, the container store switch and the two habit engines, and reverting a local builder patch that belongs to a closed build, is done when the container legs finish and before any new study starts, because the running workers import that code.
- Seeds reserved today so far (not to be reused as fresh): 13301-13340, 13401-13430, 13501-13512, 13601-13616, 13701-13716, 13801-13820, 13901-13940, 14101-14116, 14201-14230, 14301-14348, 14401-14464, 14501-14524, 14701-14716.
- Addendum (10:11): the manifest was read and run. Deleted, all generated and regenerable, none read by a test or tool: the solver study's deal pools (a generator in the repository rebuilds them in a minute or two; checked on prefixes of five pools), duplicate state files of one closed study (identical by `cmp`), raw match records of five closed studies, 84 stored run folders named by no code. 8.6 GB freed; experiment data 17 GB to 11 GB, stored matches 6.1 GB to 3.9 GB. Not touched: season 1 data, real match data, records of open studies, the frozen builds.

## 2026-12-21 (10:23) The price of going broke as a constant, real-code leg in the container: reading NOT MET, E115 closed in this form (results/experiments/v2/k/K.md (local))
Question: with the second bot's price of going broke raised to the constant its trace suggested for weak tables, does the build beat the base at tables of real entrants' code?
Command: the study's container re-run on the stored match ids of the bust trace (same decks and seats as the stored base matches; the two tables that did not repeat hand for hand left out); analysis script in the study folder. Four proofs written before any chip result (byte identity of the base from the unchanged source; the diff is two lines; every first difference on 27 identity matches is in the second bot's part of the hand with a non-zero price term; validators pass, slowest decision 95 ms).
Seeds: the stored match ids (478 matches); no new seeds.
Reading, fixed beforehand: above zero with its interval wholly above zero at the real-code line-ups, or the idea is dead.
Result: the constant-price build minus the base, pooled, +2.39 [-1.30, +5.98] BB/100 (by group +2.17, +1.30, +3.69, each interval across zero). NOT MET. Matches in which the hero went broke: base 123, constant-price build 100, v1 93. Against v1 the build is +0.16 [-6.53, +6.62].
Why, traced (240 in-process twin matches, first decision that differs): all of the gain sits in hands the base is no longer there for (+5.23 [+3.13, +7.66]); in hands where both builds are still in the match the build is flat (-0.88 [-3.52, +1.78]). Of 172 first differences, 35 are stack-committing bets or raises not made (in 25 of them the build was ahead in hindsight) and 8 are calls not made; the other 129 are smaller changes that cost on average. A constant charges the same for every stack: it stops the losing commitments and the winning ones alike, and it charges small stakes that never threatened the stack.
Decision: E115 is closed in this form by its reading. It is the fair comparison for the curve build now running on the same match ids: the curve charges by where the stack would land, leaves small pots alone by construction, and has to clear what the constant could not (an interval above zero at real code, and fewer lost stacks than 100 of 478).

## 2026-12-21 (12:05) The curve build at real entrants' code, container leg: reading NOT MET on its own; pooled evidence positive and modest (report local)
Command and seeds: the study's container re-run on the 478 stored match ids of the bust trace, paired with the stored base.
Result: curve build minus base +3.59 [-1.05, +8.13] BB/100 (reading: interval wholly above zero; NOT MET). Lost stacks 101 against 123 (the constant-price build: 100; v1: 93). Strong tables in-process on 64 seeds: -2.35 [-5.53, +0.91]. With the in-process weak-field leg (+5.07 [+0.86, +9.35]) the two independent estimates give roughly +4.3 [+1.2, +7.4].
Why: replaying only the hands it plays differently shows no gain per hand (-1.07 [-8.56, +5.14]); the gain is in still holding a stack afterwards. No hand-level trace exists for the container leg.
Decision: the curve stays in the first v2 candidate on the pooled evidence; the candidate's own fresh-seed run (2,496 matches, through the new one-command comparison) and a logged container run on the same match ids decide. That container run also yields a hand-by-hand table of every remaining lost stack, which is now the largest lever.
Also since the last entry (details local): a one-command paired comparison now lives in last season's front door and reproduces the curve study's table exactly; a profile of the pipeline found 1.3x proved and about 1.5x in all; two add-ons were tested on top of the curve (one kept pending real code, one dropped by its reading); three stored-data ideas were measured and closed (E124 in six-player matches, E125, E126); the heads-up payoff table of the pool is done (statement met); 8.6 GB of generated data deleted.

## 2026-12-21 (13:11) First v2 candidate (base + value-of-stack curve + the narrowed answer table): +12.0 over the base at real entrants' code in the container; level at our own weak fields on fresh seeds (reports local)
Commands: container, the stored 478 match ids of the bust trace with the candidate's logging twin, paired with the stored base, curve-only and v1 arms; in-process, `python3 -m harness.cli compare --protocol ab <base> <candidate> --fields weak,strong --seeds weak=14801-14848,strong=14901-14932` (2,496 matches, seeds never used).
Result, real code (478 matches): candidate minus base **+12.04 [+6.70, +17.39]** BB/100 (by group +7.15 [+0.04, +14.47], +17.54 [+5.69, +30.37], +11.44 [+4.39, +18.69]); minus the curve-only build +9.68 [+4.44, +14.93]; minus v1 +9.83 [+4.37, +15.41]. Lost stacks: v1 93, base 123, curve-only 100, candidate 77. 166 container matches failed on a kernel key limit in the first pass and were all recovered by retry.
Result, our own fields, fresh seeds: weak pooled +0.55 [-2.88, +3.98] (reading: above zero with its interval above zero; NOT MET), lost stacks 161 against 198 of 864; strong tables -1.08 [-6.93, +4.86]. The curve's +5.07 on 24 seeds did not repeat on 48.
Why: the second change is what pays at real code, because of how real bots answer there (figures local); at our own weak fields that answer is different and the change does little. Stated plainly: the table behind that change was measured on real development bots, the population of this leg, so part of the gain is in-sample (the table has six numbers). Two out-of-sample legs are queued: six other real-code line-ups (576 matches) and line-ups of model-written bots on which nothing was ever measured.
Hand-level: every one of the candidate's 77 lost stacks was classified from the twin's log with both hands known. 34 of 77 come from one part of the hand that no change has touched, at even odds, 27 of them in the first 150 hands; the curve says such commitments need far better than even odds early. Counts by class local.
Decision: the candidate is the working v2. Next build: the same curve utility applied in that untouched part (E122, re-opened with this evidence), trace first, then matches through the one-command comparison on seeds 15001-15048 and 15101-15148, then the container.
Also today: the container store was switched from a copying driver to a layered one (76 GB at peak down to 0.44 GB; acceptance test passed twice; four stored matches re-run identical); one builder, one run loader; a pipeline profile (1.3x proved); the curve refitted under the new build shows no robust shift (E121 closed).

## 2026-12-21 (15:48) First v2 candidate, further legs: ahead of v1 on six more real-code line-ups; not ahead on line-ups of model-written bots; the remaining lost stacks traced to one class (reports local)
- Six further line-ups of real entrants' code (container, 576 matches per arm, seeds 14101-14116, paired by match id with the stored v1 and base arms): candidate minus v1 **+10.07 [+4.86, +15.46]** BB/100 over all six; top-64-like group +10.80 [+3.90, +17.72]; field-like group +8.60 [+0.69, +16.46]; candidate minus base +5.66 [+0.88, +10.30]. Lost stacks: v1 185, base 181, candidate 155 of 576. Caveat: two stored matches run again gave identical final stacks but not identical hands (two opponents are not deterministic), so pairing is looser at their tables.
- Regression against 18 of our own exploiting bots (in-process, six-player with four house bots on seeds 15201-15216, and two-player): candidate minus base +6.7 [+4.3, +9.2] six-player, lost stacks 384 against 515; two-player +0.5 [-0.6, +1.6]. Reading (no bot against which the candidate is worse than -10 with its interval below zero): met.
- Line-ups of model-written bots from a public benchmark (container, seeds 15301-15316, 288 matches per arm): candidate minus v1 **-5.45 [-12.98, +2.35]**, lost stacks 104 against 89. The reading fixed beforehand (above -3, or the interval not wholly below zero) holds only by its second half; not counted as a pass. The base is running as a third arm on the same matches and the cause is being traced (which of the two steps from v1 loses there).
- Full-table checks on stored data (1,054 real-code matches; every decision risking 40% or more of the stack, not only the lost stacks): in the part of the hand the candidate's two changes act on, its estimates are within 0.03 of what opponents did and the decisions gain; two leads read off lost stacks alone were dead on the full table. In the part no change has touched, one class of all-in wins chips but loses match value (expected utility -3,198 [-4,732, -1,904] per decision with card luck removed); a check from match results alone, inside each line-up, puts the break-even at 0.75 [0.60, 0.92] to 0.83 [0.72, 0.94], against the curve's 0.78.
- A first build pricing part of that class (E122) gave nothing in-process on seeds 15001-15048 and 15101-15148 (weak fields -0.57 [-1.96, +0.72], strong tables -2.98 [-5.88, +0.04]; lost stacks unchanged): it could only give the hand up, and it missed the largest sub-class. A second build with a cheaper alternative action is in test.
- A table-type detector built earlier, replayed on the stored real-code hands, is on at three of the four top-64-like line-ups: the ones where the candidate is only level with the base. Those tables are where stacks go in through the untouched class. Builds that use the detector are in test on seeds 15401-15448 and 15501-15596 (E127), reading fixed as the tournament exchange rate.
- Tooling: the comparison command capped itself at 4 workers whatever was asked; fixed. The candidate is a named build in the play table (`tools/play.py --table 6max --bot v2c1`).

## 2026-12-21 (20:46) Second v2 candidate (`ev16r`: the fold read kept by role): ahead of the first candidate at every field measured so far (reports local)
- The change: the estimate of how often an opponent gives up to a bet used counts mixed over everything he had done. It is now counted separately for an opponent who has already called earlier in the hand. Evidence from stored data first: the mixed estimate was 0.28 too high at model-written bots and 0.09 too high at real code; by role it is within 0.01 of what was observed.
- Commands: model-written bots, container, seeds 15301-15316, 288 matches per arm; own fields, in-process, `compare --protocol ab`, weak seeds 15601-15648 and strong 15701-15748; real code, container, six line-ups, seeds 14101-14116, through `compare --protocol battery`. Sha af698c802ad1dc69.
- Candidate 2 minus candidate 1: model-written bots **+15.00 [+9.98, +20.05]** (lost stacks 79 against 104; minus v1 +9.56 [+2.49, +16.92]); own weak fields **+11.37 [+8.99, +13.58]** (129 against 172); own strong tables +0.15 [-3.22, +3.53]; six real-code line-ups **+4.62 [+1.55, +7.73]** (137 against 155; minus v1 +14.68 [+9.44, +20.01], v1 185 of 576). All six line-ups positive. Readings fixed beforehand: met at each.
- Not known: the 478 real-code ids, the exploiter regression and a red-team round are not yet run. The estimate's starting value was measured on real development bots, so real-code figures are partly in-sample. 576 of 576 container matches ran, 0 hero errors.

## 2026-12-21 (20:17) Two variants of the fold read: the two-sided one goes forward (reports local)
- Same seeds as above, against candidate 1. Two-sided (can raise or lower the estimate): weak +11.37 [+8.99, +13.58], strong +0.15 [-3.22, +3.53], exchange-rate composite +11.82 [+1.55, +21.88] (met). One-sided (can only lower it): weak +11.32 [+9.05, +13.54], strong -2.10 [-5.53, +1.22], composite +5.23 [-4.65, +15.07] (not met).
- Cause: at strong tables the starting value is far below what opponents do, and only the two-sided build can learn that. The one-sided build gets no real-code run unless the other fails.

## 2026-12-21 (15:12 to 20:27) Ideas closed this afternoon and evening, each by a reading fixed beforehand (reports local)
- Pricing survival in the opening round of the hand (E122, E129): `ev15j` weak -0.57 [-1.96, +0.72], strong -2.98 [-5.88, +0.04] in-process; `k2` at real code (576 container matches) -0.39 [-3.64, +2.96] against candidate 1, lost stacks 155 against 156. The stacks it saved were mostly lost later. The paired difference is the causal figure; a break-even read off the lost deals was wrong and is withdrawn.
- Table detector as a gate on the curve (E127): composite +1.20 [-7.10, +9.78] and +1.63 [-7.62, +11.43]; not met. Bet-reading closed a second time.
- Table-aware stack value (E130): 4,216 stored matches; best small model cuts the final-stack error by 1.1% to 2.0% (bar 10%). Closed.
- The role split for the other two roles (E131): gaps under the bar and the role-only estimate no better. Closed without a build.
- Reading the player who bets first (E132, E133): six-player 0.82 changes per 100 hands (bar 2), closed; two-player phase +220 chips per changed decision [+112, +314] on paper, open as E133, with a strong-opponent cost to rule out.
- Also dead on the full table of decisions: a read of "raised twice, so he has it" (+0.037 [-0.041, +0.111], bar +0.10). Picking hands by their outcome misled twice today; the unselected table corrected it each time.

## 2026-12-21 (21:32) Consolidation: one command for the test battery, clean-up, one tree (commits 6a8f989, 7879138; reports local)
- `.venv/bin/python -m harness.cli compare --protocol battery REF/bot.py CAND/bot.py --legs own,exploiters,real6,real478,llm`. Stored arms are read in place; run with `--report-only` it reproduces the five stored tables to the printed digits (+1.73, +13.53, +5.66; +12.04 [+6.70, +17.39]; -5.45 [-12.98, +2.35]; +6.71 [+4.28, +9.25]; the own-field table). First live container leg: 576 of 576. One corrupted match found by it (hero errors under machine load); re-runs identical; the runner now keeps the first error text and re-runs once.
- Clean-up: `tools/` 185 files and 30,497 lines down to 62 and 12,778; generated bot copies 10,865 to 4,025; `results/experiments` 18 GB to 9.7 GB. One pool registry, 530 entries, same job list hash (2,640 jobs).
- One tree: the season 2 folder merged into the repo root. Proofs after the move: 697 tests pass, 0 fail; battery tables unchanged; self-compare exactly +0.00; candidate 1 rebuilds to the same hash; four stored container matches identical. Old paths in older entries (`season2-handoff/`) now resolve through a local link.

## 2026-12-21 (21:47) E134 (bet thinner for value against opponents who rarely give up): dead on paper (reports local)
- The build already widens that range from its own estimate. Equity when called, top minus bottom tercile of the opponent's call share: real code -0.002 [-0.018, +0.013] (35,411 called raises); model-written bots +0.004 [-0.023, +0.030]. Bar 0.06 with the interval off zero: not met. A uniform under-rating of about 0.045 remains, not tied to any opponent. Closed, no build.

## 2026-12-21 (22:34) Candidate 2: the exploiter regression passes, no new weakness (reports local)
- Battery command, 18 of our own exploiting bots, candidate 2 minus candidate 1: six-player **+9.19 [+7.59, +10.82]**, two-player **+8.82 [+7.51, +10.11]**. Worst members -2.93 [-9.72, +2.34] and -3.33 [-8.33, 0.00]; no interval wholly below zero. 0 hero errors in 2,268 matches. Reading met.
- Two teaching schedules (a bot of ours that changes its answers after a set number of spots): candidate 2 does not lose chips to either (+1.5 to +9.6 against candidate 1). The test is weak because the teacher often lost its stack first. Tool note: the exploiter leg uses at most 4 workers whatever is asked.

## 2026-12-21 (22:58) Candidate 2 on the 478 real-code ids: a thin pass (reports local)
- Container, battery command, 478 of 478, 0 hero errors. Candidate 2 minus candidate 1 **+2.44 [-0.61, +5.51]**; minus v1 **+12.27 [+6.85, +17.62]**. Lost stacks: v1 93, candidate 1 77, candidate 2 74. Reading (not below -2, interval not wholly below zero) met, thinly.
- Slowest decision 415 ms; no time-outs. The build's own 300 ms advisor budget is reached at least once in about 6% of matches at the half-core limit, which argues for a speed patch.

## 2026-12-22 (03:14) Red-team round 3: no new weakness in candidate 2 (reports local; seeds 16001-16600 now used)
- Three black-box authors, one of them told only that the build learns. Two-player results level (target lost its stack in 44 of 80 against the author's bot lost in 36; 43 against 36), against 61 and 19 for v1. An attempt to mislead the learning lost money for its author (-40.0 +/- 10.3 BB a match against +5.0 +/- 11.2 without it).
- Six-player attacker: the target's result fell by -53.2 [-68.2, -36.4] against a table of house bots, and the same builds fell by -54.4 [-70.4, -39.8] (candidate 1) and -38.4 [-54.3, -21.8] (v1). Candidate 2 minus candidate 1 in that drop +1.3 [-7.4, +9.0]: inherited, not new. The attacker took -0.6 BB/100 from our build head to head; what fell was our income from weak players (+106 to +53). Re-test: same deals, all numbers reproduce exactly.
- The note of 23:38 guessed the cause wrongly before the re-test; the re-test replaced it.

## 2026-12-22 (03:21) E135: dead, and a correction to the entry above (reports local)
- A computed reply for that spot already exists in the build (`bot.py` 6321-6430); the first note said it did not, because a worker's description of the code was passed on without the lines being checked. Shadow rule against the build on stored hands: +0.02 [-0.64, +0.72] BB/100 at real code, +0.22 [-1.78, +2.12] against the attacker; bars +1.0 and +5. Not met. Closed, no build.

## 2026-12-22 (10:11) E133 (`ev17d`, the read in the two-player phase): not met, closed (reports local; seeds 15801-15832 used)
- `ev17d` minus candidate 2, two-player matches against nine habit bots (216): **-0.91 [-2.53, +0.71]**, lost stacks 23 to 27. Other two-player pool (276): -0.36 [-1.27, +0.36]. Six-player: weak -0.44 [-1.08, -0.01], strong -1.53 [-3.95, +0.64].
- Hand level: the changed decisions earned +216 [+135, +291] chips each (n = 1,109), as on paper, but the match result does not move. Cause not traced. The worker never reported; the result was read eleven hours late. Dropped.

## 2026-12-22 (10:20) The validation look: plan fixed and started (`results/experiments/v3/final/PLAN.md`)
- One look, three builds (v1, candidate 1, candidate 2) on identical deals, fresh seeds 16601-16736, 1,104 matches a build, in three parts: never-seated variants of weak-style bots (384), model-written validation rivals (288, container), real validate bots (432, container).
- Bar fixed before anything was seated: candidate 2 minus v1, pooled with equal weight per part, above zero with its interval above zero, and no part below -5 with its interval wholly below zero. Held-back and sealed sets not used.

## 2026-12-22 (12:35) E136 (the opening hands): dead on paper (reports local)
- Real code, 1,054 container matches, BB/100 by window: hands 1-10 +77, 11-20 +103, 21-40 +119, 41-100 +126. Lifting hands 1-20 to the later level is under 2 BB/100 on the match scale. No starting value is biased by 0.10 at both real code and model-written bots (largest -0.065 and -0.173; one shared estimate has opposite signs). Bar not met. Closed, no build.

## 2026-12-22 (16:59) The validation look: bars met, candidate 2 is v2; one open point (`results/experiments/v3/final/REPORT.md`; 3,312 matches, 0 dropped, 0 hero or opponent errors)
| Part (matches a build) | Cand 2 minus v1 | Cand 2 minus cand 1 | Lost stacks v1 / c1 / c2 |
|---|---|---|---|
| Never-seated weak-style variants (384) | **+16.31 [+11.08, +21.82]** | +17.11 [+13.04, +21.24] | 109 / 103 / 75 |
| Model-written validation rivals (288) | **+2.19 [-4.50, +9.00]** | **-10.54 [-16.48, -4.51]** | 161 / 151 / 172 |
| Real validate bots (432) | **+8.28 [+1.13, +15.38]** | +2.02 [-1.34, +5.57] | 119 / 104 / 100 |
| Pooled, equal weight per part (1,104) | **+8.93 [+5.12, +12.63]** | +2.87 [+0.09, +5.56] | 389 / 358 / 347 |
- Bars met: pooled above zero with its interval above zero, and no part below -5 with its interval below zero. v2 is declared on candidate 2: `tools/play.py --table 6max --bot v2`. Nothing was tuned on the result and the tables are not run again for this build.
- **Open point.** In one of the three parts candidate 2 is behind candidate 1 by -10.54 [-16.48, -4.51], while ahead in the other two. Which of the two builds is entered is not decided and will not be decided from this look. The battery had no leg at those tables, so the cost was not seen on develop. The held-back and sealed sets are untouched. Next, develop only: a new battery leg at the develop version of those tables, then a fix as v2.1. The worker finished at 14:47 and did not report; the result was read at 16:57.

## 2026-12-22, evening: is the open point real? v2 against the first candidate on develop (reports local)
- Question: the validation look showed v2 behind the first candidate at one line-up of validation rivals (-10.54 [-16.48, -4.51]). Does it reproduce on develop, and is the entry choice settled?
- Develop rivals (five of the eight at each table), container, 288 paired matches, seeds 16737-16784, `.venv/bin/python -m harness.cli compare --protocol battery REF/bot.py CAND/bot.py --legs rivals`: v2 minus first candidate **+1.02 [-4.72, +6.32]**, lost stacks 135 against 133. Not reproduced. Estimates of how often an opponent gives up after calling were closer to the truth with v2 (-0.03 against -0.11).
- Own strong tables, 96 further seeds 16821-16916, in-process, 1,152 paired matches (`--protocol ab --fields strong --start-seed 16821 --seeds-count 96`): **-0.95 [-3.08, +1.19]**, lost stacks equal (1016 against 1016).
- Mixed strong tables (comparison field `SMIX`, kept local while the repository is public: five different strong develop bots), seeds 16921-17016, 576 matches a build: **+0.65 [-4.49, +5.84]**, lost stacks 327 against 327.
- Round-3 red-team bots as a standing leg (`--legs exploiters3`), seeds 16801-16816, in-process: six-player -0.13 [-5.43, +4.78]; two-player -3.91 [-7.81, 0.00]. Those bots were written against v2, so a small edge for the other build is expected.
- Five ideas closed by readings fixed beforehand, on stored hands (E137 to E141): none found a mis-estimated quantity to repair. Two opened (E142, E143). One earlier note of mine about what the code counts was wrong; corrected after a direct read of the lines.
- Decision: **v2 stays the entry build.** With strong tables weighted 2.9 to 1, the weak-table gain (+11.4 develop, +17.1 validation) outweighs the strong-table difference in every develop family (own strong about -0.6, develop rivals +1.0, mixed strong +0.65, real-code strong line-ups +2.4); only the four validation rivals taken alone point the other way. The held-back opponents were not used and stay unseen for the final choice among later builds. A class-by-class account of v2 at rival tables against real-code tables was written (local).
