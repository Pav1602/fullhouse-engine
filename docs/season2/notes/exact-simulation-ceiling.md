# Exact simulation of the house agents: feasibility and ceiling

Private bench only. Nothing here ships. Code that imports the unlicensed house agents lives in `experiments/exactsim/` and `bots/variants/x_*` (each has `NOT_FOR_SUBMISSION`); `s9/`, `bots/skantbot9/`, `tools/bundle.py`, `bench/runner.py` untouched. Candidates: neutral, tight, loose, aggressive at e0 and e1 = 16 agents. No `validate_*` or sealed scenario run. Disclosure: I read `house-family-spec.md` in full, and it lists the other families' parameters; none were used. All numbers: machine shared, load average 6 to 25 during runs.

## 1. Purity (`purity_cost.py`, 2,400 recorded requests per candidate, 38,400 in all: 29,611 preflop, 8,789 postflop)
- **The action distribution is a pure function of the request.** Same request twice, and the same requests shuffled: 0 of 38,400 distributions differ. Policy code keeps no memory: `fhr3/agents/base.py:42-51` (`action_distribution`, then one draw).
- **The sampled reply is not a function of the request alone.** Hidden state: a per-hand decision counter `bot_template.py:43,137-141` (`_state["ordinal"]`) and a private per-agent seed `bot_template.py:140` (`CONFIG["seed"]`) feed the keyed hash `fhr3/rng.py:103` (`DecisionRNG`). Same request twice in a row: 3,162 of 38,400 replies differ; shuffled order: 1,976 differ; replay in recorded order: 0 differ; shuffled with the true counter restored: 0 differ. So reply = f(request, counter, seed). The draw is independent of the hand, so exact probabilities, not exact actions, are what can be computed. I did not use the seed.
- **Fidelity of my public-information replay** (`test_fidelity.py`): 65,272 opponent decisions rebuilt from another seat's stream through `s9/tracker.py`, compared with the agent's own distribution on its real request: max difference 2e-16; fold/call/raise outcomes: 24,627 of 24,627 equal (`check_outcomes.py`).

## 2. Cost (one core, `taskset`, `decide()` replay)
| | median ms (16 candidates) | p99 ms | hole combos evaluable in 0.3 s | combos to cover |
|---|---|---|---|---|
| decision, preflop | 0.018 to 0.021 | 0.046 to 0.086 | 37,600 to 45,400 (6.6 to 8.0 µs each) | 1,326 (169 classes suffice) |
| decision, postflop | 0.098 to 0.112 | 0.21 to 0.34 | flop 2,400 to 3,300; turn 2,800 to 3,500; river 3,100 to 3,750 | 1,081 / 1,035 / 990 |

Worst sweep still allows 1,900 (flop) to 2,400 (river). Full enumeration fits in 0.3 s, before and after the flop.

## 3. Identification from public actions (`ident.py`, `analyze_ident.py`)
Evidence: preflop decisions only (no board or cards of unseen hands; `match_action_log` amounts are `None`, so no sizes). Per hand and seat: candidate likelihood = sum over 169 hole-card classes of the product of its outcome probabilities; alternative = the `unknown` type of `s9/oppmodel.py`. Prior fixed beforehand: unknown 0.5, candidates 0.5/16 each. Observer = `base_flags_off`; 300 develop matches (5 tables, seeds 101-110, 6 rotations, 400 hands), 1,500 opponent seats, median 114 decisions each.
| | result |
|---|---|
| true candidate reaches 0.95 | 13 of 1,500 seats (0.9%); median 293, p90 356 decisions among those; **median and p90 over all seats: never** |
| true family reaches 0.95 | 6.6% of seats; none by 40 decisions |
| posterior of truth at 40 / 160 decisions | mean 0.10 / 0.22; best guess correct 17% / 32% (chance 6%) |
| wrong candidate chosen | first crossing wrong in 1 of 14 crossings (0.07% of seats); wrong family 0 |
| false alarms, `reference_bots` | **59 of 300 seats (19.7%), bar 1%: fail** (shark 34, template 25 of 60 each, all called tight-e1-s0, median 271 decisions) |
| false alarms, `base_flags_off` seats | 1 of 300 (0.33%, Wilson upper 1.9%) |
Upper bound (`info_bound.py`, hole cards known, pre and postflop, types only): the nearest rival needs 45 to 378 decisions (median about 85) for a likelihood ratio of 19 against that one rival. No observer can separate siblings in 40 decisions from types alone. **Stage 2 gate closed: step 5 (`x_ev2_post`) not built or run.**

## 4. Preflop ceiling (`run_pair.py`, `analyze_pair.py`)
A = variant, B = `ev2` (bundle sha 0f0ae09e, copied into each variant), same hero seat, decks and match ids. Develop tables 0-4, seeds 61-70 (unused before), 6 rotations, 400 hands, subprocess, 6 workers: 300 matches per arm, 0 failed. BB/100; 95% bootstrap over 50 (table, seed) clusters.
| variant | A | B (ev2) | A − B [95%] | per table 0-4 (worst) | decision ms median / p99 / max |
|---|---|---|---|---|---|
| `x_ev2_exactq` (oracle) | 78.9 | 72.3 | **+6.63 [+1.18, +11.99]** | -3.0, 12.6, 4.7, 1.5, 17.3 (table 0) | 1.12 / 8.6 / 69 |
| `x_ev2_exactsize` (oracle) | 82.4 | 72.3 | **+10.07 [+4.10, +15.68]** | 4.5, 15.3, 9.7, -1.5, 22.3 (table 3) | 1.01 / 7.8 / 56 |
| `x_ev2_liveid` | 72.5 | 72.3 | **+0.17 [0.00, +0.49]** | 0, 0, 0.8, 0, 0 | 1.20 / 64 / 242 |
| `ev2` (plain, `time_ev2.py`) | | | | | 0.52 / 5.3 / 18 |
Firings: exactsize chose the minimum re-raise 29,683 times (26.7 per 100 hero hands) and a steal 24,121 times (21.7 per 100; 2 BB 21,440, 3 BB 2,680, 2.5 BB once). Live identification supplied an exact answer 239 times against 112,743 fallbacks: that variant is ev2. Cost of live identification: tracker update plus likelihood, mean 3 to 4 ms per request, worst 294 ms.
Reading: exactsize minus exactq (+3.4) is sizing alone; house agents ignore preflop bet size, so the smallest size wins under the shared rescaling. That part needs no house code.

## Verdict
Steps 4 and 5 together: best arm +10.07 [+4.10, +15.68], an oracle-identity ceiling; step 5 not run. The point estimate is not under +10, so the fixed verdict line is **not** written. The interval includes values below 10, and the only arm that does not assume the answer (`liveid`) adds +0.17.

## Commands (from `season2-handoff/`, `.venv/bin/python`)
```
experiments/exactsim/make_cands.py ; experiments/exactsim/record_cands.py 150 0 6 ; experiments/exactsim/test_fidelity.py 40
taskset -c 3 experiments/exactsim/purity_cost.py 2400 ; experiments/exactsim/info_bound.py
experiments/exactsim/record_obs.py dev 101 110 6   (also: ref, self) ; experiments/exactsim/ident.py dev 4 ; experiments/exactsim/analyze_ident.py dev
experiments/exactsim/build_x.py ; experiments/exactsim/run_pair.py ev2 bots/variants/ev2 B ; experiments/exactsim/run_pair.py exactq bots/variants/x_ev2_exactq A   (exactsize, liveid alike)
experiments/exactsim/analyze_pair.py exactq ; experiments/exactsim/time_ev2.py
```
Results: `results/experiments/exactsim/` (`purity_cost.json`, `fidelity.json`, `ident_*_summary.json`, `info_bound.json`, `pair_*.json`, `time_ev2.json`, raw `pair/*/matches.jsonl.gz`). Caveat: another session rebuilt `bots/variants/ev2` at 00:18 (adds a free-check guard); all arms here use the earlier copy. Not measured: postflop evidence in identification; size evidence (not in the official log).
