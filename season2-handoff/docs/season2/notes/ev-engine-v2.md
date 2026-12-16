# EV engine v2: rung two `ev_steal`, rung one v1.2, optional `ev_sp`

Bars fixed in the brief before any run; nothing tuned after a result. **S1, S2, R1, C1 pass; T4, T5 pass; P1 information only.**

## What was built
- **`ev_steal`** (`s9/ev_steal.py`, `s9/ev_steal_tables.py`, keys in `s9/keymap.py:steal_geometry/steal_answer_keys`). Trigger: preflop, every player before the hero folded, hero owes chips and can raise, base FOLD. Action: raise to 2.5 BB, base plays on. Fires iff `Q*V_fold + (1-Q)*V_cont > 0`. Q = product over players still to act of `LIVE.predict(bot, key, "shrink", m=population mean of that key, c=5)`; key `pf_vs_raise_<bl|nb>_<late|early>|<regime>`. Base raise: untouched. Base call (limp or blind completion): counted and held, since no value exists; **it never occurred: `evs.base.call` = 0 in every arm (about 51 first-in decisions per 100 hands: 34 fold, 17 raise)**.
- **Tables** (`results/experiments/ev2/make_steal_tables.py`) from `atlas/attempts_steal_all.csv` (any seat, 20 seeds). Rows: base FOLD, all behind started with at least 3 BB, answered. Cell = hand group x rank (rank = players still to act, which is the same fact as position in these records). Values are chips relative to folding (net + posted SB), so V_base = 0 exactly. Equal weight house/reference; a population cell under 10 attempts in a branch uses that population's mean over the rank (pooled upward: house 6 fold + 7 cont cells, reference 16 + 7, of 50), and the other population alone when one has none. V_fold 150.0 in both populations; V_cont house -94.8, reference -185.5 (house minus reference +115.5 weighted by house attempts). Break-even Q 0.5-0.6 in most cells.
- **Short-stack guard (derived)**: all-fold share in the records by smallest stack behind: under 3 BB house 0.41, reference 0.73; 3-6 BB 0.57 / 0.97; above, 0.56-0.57 / 0.84-0.96. So the guard is 3 BB, not rung one's 6: hold if any player to act started under 3 BB or is all-in (`evs.held_guard`).
- **Rung one v1.2** (`ev_reraise=v12`; `on` stays v1.1, replies equal to the frozen `ev11` folder on 30 crafted spots). `make_tables12.py`: every reference cell of V_cont, V_call, win, cost goes to position level before averaging. 38 of 50 V_cont cells change (mean 159 chips), 7 V_call cells; **M_PRIOR is recomputed by the v1.1 definition: 0.6444 (reproduced) becomes 0.6470.**
- **`ev_sp`** (`s9/ev_sp.py`): SP predictor (m 3.06, b1 0.79, b2 -0.25) from the live model's counts; prior mean = constant + (f_SP - f0[regime]), clipped to [0.02, 0.98]; zero signals give the constant exactly (tested, and equal to `structural_prior.py` on the same counts).
- **Sparring bots** `pool/virtual/meta/blind_caller`, `blind_raiser` (aggressor plus one rule; contract PASS; behaviour tested on crafted states and in 60 matches: 215 forced calls, 167 re-raises, 166 exactly 3x).
- **Flaky test**: `test_live_model.py::_truth_worker` now wraps every opponent in `bench/seedshim.py` (as the runner does). Matches are repeatable: two runs both compared 13,999 observations (0 differing); the 10,000 floor stays. Full file: 21 passed.

## Results (seeds 21-40 fresh for every arm, 6 rotations, 400 hands, subprocess, 0 failed; BB/100, 95% bootstrap over table-seed clusters; every A match has its counter and probe record: 0 missing in all arms)
| test | result | bar | verdict |
|---|---|---|---|
| S1 steal vs base, house (5 tables) | **+10.7 [+6.9, +14.4]** (A 20.4, B 9.7) | >= +8, lower > +4 | pass |
| S1 reference bots | **+36.6 [+27.6, +45.2]** | >= +20, lower > +12 | pass |
| S1 vs crude late-position steal, house / ref | +2.4 [-1.6, +6.4] / +15.7 [+5.3, +26.1] | >= -3 each | pass (crude vs base here: +8.3 [+3.8, +12.8] / +20.9 [+7.1, +34.6]) |
| S2 blind_caller / blind_raiser | +3.8 [0.0, +10.0] / +1.2 [-2.5, +5.0] | >= -3.75 | pass |
| S2 steals/100 hero hands, hands 201-400 vs 1-50 | 0.0 (0 of 255 hero hands) vs 1.35 (63); 0.0 (0 of 184) vs 1.33 (62) | under a third | pass (thin: hero busts 72% / 88% before hand 200) |
| R1 v1.2 house / ref | **+51.2 [+45.7, +56.3]** / -0.5 [-5.7, +3.9] | >= +45, lower > +38 / >= -6 | pass |
| R1 defender_call / defender_raise / mixed | +5.0 / -1.2 [-3.8, 0.0] / +6.2 | each >= -3.75 | pass |
| R1 v1.1 same seeds (house / ref; three defenders) | +50.0 [+44.7, +55.0] / -5.4 [-13.4, +1.1]; +3.8 / -2.5 / +12.5 | information | |
| C1 `ev2` house / ref | **+62.5 [+57.0, +67.6]** / **+35.4 [+26.1, +44.7]** | >= +55, lower > +45 / >= +15, lower > +8 | pass |
| C1 sparring: def_call / def_raise / def_mixed / blind_caller / blind_raiser | +2.5 / -1.2 / +7.5 / +5.0 / 0.0 | each >= -5 | pass |
| C1 sum of single gains | house 61.9 (10.7 + 51.2); ref 36.1 (36.6 - 0.5) | information | gains add |
| P1 `ev2+sp` minus `ev2` | overall +0.5 [-1.2, +2.1]; neutral +1.8, tight -2.9, loose +0.8, aggr -0.4, mixed +4.3, ref -2.2, def_call -1.2, def_raise 0.0, def_mixed +2.5, blind_caller +1.2, blind_raiser +1.2 | information | no detectable effect |
| T4 all engine flags off vs `live_model` | 0 of 10,405 replies differ (shared folder and a fresh build) | 0 on 10,000+ | pass |
| T5 docker, 100 hands, seed 9501 | rung one `ev.opp` 36, `ev.fired` 26; steal `evs.opp` 44, `evs.fired` 17 | both above 0 | pass |

## Firings per 100 hero hands, observed fold rates, bust (A / base)
| arm, tables | rung one fired (FOLD / CALL base) | steal fired (all base FOLD) | rung one opener fold rate | steal: responder fold / all fold | mean Q at fire | bust A / B |
|---|---|---|---|---|---|---|
| steal alone, house | - | 20.9 (opps 34.4; base raise 17.1, call 0) | - | 0.80 / 0.63 | 0.67 | 0.492 / 0.538 |
| steal alone, reference | - | 38.1 | - | 0.97 / 0.94 | 0.82 | 0.392 / 0.442 |
| steal alone, blind tables | - | 0.88 (125 firings, 63+62 in hands 1-50) | - | 0.0 / 0.0 | 0.47 | 0.800 / 0.817 |
| v1.2, house | 4.6 / 22.7 | - | 0.839 | - | 0.80 | 0.203 / 0.538 |
| v1.2, reference | 0.25 / 0.07 | - | 0 | - | 0.65 | 0.433 / 0.442 |
| v1.2, defenders | 0.07 / 0.39 | - | 0 | - | 0.65 | 0.781 / 0.803 |
| v1.1, house / ref / defenders | 4.7 / 21.0; 0.30 / 0.31; 0.16 / 1.98 | - | 0.837; 0; 0 | - | 0.80; 0.56; 0.47 | 0.200 / 0.538; 0.475 / 0.442; 0.772 / 0.803 |
| `ev2`, house | 4.5 / 22.3 | 21.5 | 0.837 | 0.79 / 0.62 | 0.80 / 0.67 | 0.190 / 0.538 |
| `ev2`, reference | 0.27 / 0.06 | 38.3 | 0 | 0.97 / 0.94 | 0.65 / 0.82 | 0.400 / 0.442 |
| `ev2`, five sparring tables | 0.05 / 0.39 | 0.98 | 0 | 0.0 / 0.0 | 0.65 / 0.46 | 0.790 / 0.808 |

Reading. (1) The steal gains +10.7 (house) and +36.6 (reference); the crude late-position steal measured +8.3 / +20.9 on the same seeds, so the rule is not worse than it (+2.4 and +15.7, house interval includes 0). (2) Rung one v1.2 is +1.2 above v1.1 on house (inside both intervals) and +4.9 on reference, and the defender_raise table recovered to -1.2 from -2.5: pooling helped where reference cells were noisy. (3) The two rungs add (61.9 vs 62.5). (4) Blind defenders: the steal fired 125 times on 240 matches, all in hands 1-50, never an opponent fold, -260 chips per firing; it stops, but the late-hand evidence is 255 and 184 hero hands only, so S2 is a pass with a weak second leg. (5) `ev_sp` is not worth shipping on this evidence.

## Commands (from season2-handoff)
```
.venv/bin/python results/experiments/ev2/make_steal_tables.py ; .venv/bin/python results/experiments/ev2/make_tables12.py
.venv/bin/python tools/bundle.py --live-model --flags ev_reraise=v12,ev_steal=on --name ev2            # THE COMBINED BUILD (release); add --debug --name ev2_debug for counters
.venv/bin/python tools/bundle.py --live-model --flags ev_reraise=v12,ev_steal=on,ev_sp=on --name ev2_sp    # P1 arm
# others: ev2_steal (ev_steal=on), ev2_r12 (ev_reraise=v12), ev2_off (ev_reraise=off,ev_steal=off,ev_sp=off); v1.1 = ev_reraise=on
results/experiments/ev2/run_all.sh        # arms via run_arm.py (base first, 10 workers); then:  .venv/bin/python results/experiments/ev2/analyze_ev2.py
PATH=bench/container:sandbox_local:$PATH .venv/bin/python results/experiments/ev2/t5_docker.py 9501
.venv/bin/python -m pytest tests/test_ev_engine.py tests/test_live_model.py -q -p no:warnings    # 28 + 21 passed
```
Raw: `results/experiments/ev2/` (`summary.json`, `verdicts.txt`, `<arm>/matches.jsonl.gz`, `T5_docker_seed9501.json`, `steal_tables_diag.json`, `tables12_summary.json`). Edits to shared files: `tools/bundle.py` (ev flag branch), `bench/evcollect.py` (steal rows), `tests/test_ev_engine.py` (fixture no longer rewrites `ev11*`), `tests/test_live_model.py` (shim).

Caveats. Values assume the base plays on after a call or re-raise, 100 BB stacks, these two populations; the 3 BB guard rests on 269 house and 579 reference attempts under 3 BB. No validate or sealed scenario was run.
