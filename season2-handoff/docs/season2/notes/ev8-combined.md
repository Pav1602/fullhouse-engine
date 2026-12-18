# ev8: the combined build (work in progress, updated as arms finish)

Runner `results/experiments/ev8/run_ev8.py` (one script, a list of `name=folder` builds; subprocess bench, six seat rotations, same match ids and decks in every arm); analysis `analyze_ev8.py` (clusters = (table, seed), bootstrap 95% over clusters; BB/100 = chips/400; hands 1-100 = chips/100). Builds: `results/experiments/ev8/build.sh`; hashes in `results/experiments/ev3/frozen/frozen.sha256`.

## Builds (flags on top of ev3g's `guard_can_raise`, `stack_from_game`)
| build | flags |
|---|---|
| ev8a | `ev_def3=v2, ev_hold=v2, ev_reraise=v13p, ev_rr4=min:ind:c, ev_rr4_sq=on, ev_steal=v3, ev_lvkeys=on` |
| ev8a_noaudit | = frozen `ev7b` (`ev_reraise=v12, ev_rr4=min:ind, ev_steal=on`, def3, hold, rr4_sq) |
| ev8a_nodef | ev8a without `ev_def3` (so it keeps `ev_rr4_sq=on`) |
| ev8b | ev8a + `eq_cal=veto` |
| ev8c | ev7b flags + `eq_cal=veto` |
| ev8d | ev8b with `eq_cal=veto_calls` (frozen, arms cancelled) |
| ev8f | ev8b with `ev_steal=on` |

## B1 checks (ev8a, then ev8b/ev8c)
Identity: all new flags off (incl. `eq_cal=off`) vs frozen ev3g on the 10,405 stored requests: 0 differ (`identity.py`). Smoke, 12 matches each on debug twins: no error, every new counter above zero. Unit tests: 98 passed, 5 failed (2 in `test_ev_rungs_v3.py` still expect `ev_steal=v3` and the `:c` suffix to be rejected; 3 in `test_ev_engine.py` are behaviour tests of older builds; none touches the combined bundles; not investigated further); `tests/test_eq_cal.py` 31 passed. Gate 2: replies differing between ev8b and ev8b with `ev_lvkeys=off`: **21 of 10,405** (`results/gate2/ev8b/lvkeys_replay.json`).
ev8d vs ev8b: 17 of 10,405 differ, all bet/raise versus check/fold (ev8b's trims); no call differs. ev8f vs ev8b: 727 differ, all steal raise/fold flips (314 raise->fold, 413 fold->raise).

## Rival field (t01 t03 t05 t06 t08 t09 t11 t12, lineups by the `forecast_dev_v1` rule), 0 matches excluded in any arm
Seeds 501-548 ran with PYTHONHASHSEED unset; 549-620 with PYTHONHASHSEED=0.
| pair (BB/100 [95%]) | 501-548 | 549-620 | pooled 120 |
|---|---|---|---|
| ev8b - ev3g | +8.9 [+2.1, +16.1] | +13.0 [+6.4, +19.7] | **+11.4 [+6.5, +16.4]** |
| ev8c - ev3g | +2.5 [-2.7, +8.0] | +7.2 [+1.5, +12.9] | +5.3 [+1.4, +9.4] |
| ev8b - ev8c | +6.4 [+0.8, +12.4] | +5.8 [+0.0, +11.6] | **+6.0 [+1.9, +10.3]** |
| ev8a - ev3g (48 seeds) | +4.7 [-2.4, +11.7] | | |

Bust rate (120 seeds): ev3g .632, ev8c .564, ev8b .506. Hands 1-100 (120 seeds): ev8b - ev3g +22.9 [+13.2, +32.8], ev8b - ev8c +12.9 [+5.0, +21.0].
Split by players dealt in, 120 seeds (contributions to BB/100):
| | 6-5 | 4-3 | 2 |
|---|---|---|---|
| ev8b - ev3g | +4.1 [+2.1, +6.1] | +5.7 [+2.5, +9.0] | +1.5 [-0.3, +3.5] |
| ev8b - ev8c | +2.6 [+0.8, +4.4] | +1.8 [-1.1, +4.7] | +1.6 [-0.2, +3.4] |

Bars: B2 (ev8a, 48 seeds) not met (+4.7, interval includes 0); B2-style for ev8b (+10) met at 120 seeds.

## No-harm units, seeds 501-520, PYTHONHASHSEED=0, 0 excluded
Ghost tables are precomputed only to seed 160: lineup of seed s-480 (21-40), deck seed s. House tables use seed s.
| unit | ev8b - ev3g | ev8c - ev3g | ev8b - ev8c | bust ev3g / ev8b / ev8c |
|---|---|---|---|---|
| ghost (80 table-seeds) | +9.9 [+5.0, +14.7] | +5.2 [+1.8, +8.5] | +4.7 [+0.6, +8.7] | .185 / .121 / .152 |
| house + reference (120) | +14.3 [+10.5, +17.9] | +7.7 [+4.7, +10.9] | +6.5 [+3.3, +9.7] | .207 / .121 / .143 |

Ruling: no piece shown to hurt on the rival field (ev8b - ev8c above zero); ev8b is the candidate by the fixed reading. ev8d failed its container bar (ev8d - ev8b -4.8 [-13.8, +3.4] tough table; +0.6 [-3.1, +4.3] soft): the trims stay, ev8b stays the base; no ev8d match ran on the rival field or the units (only the 12-match debug smoke).

## ev8f (ev8b with `ev_steal=on`), 0 excluded; rival 501-548 hash unset, units 501-520 PYTHONHASHSEED=0
| arm | ev8f - ev8b | bust ev8b / ev8f |
|---|---|---|
| rival, 48 seeds | -2.5 [-8.5, +3.8] | .506 (120 seeds; .545 at 48 seeds ev8f) / .545 |
| ghost unit | -1.1 [-4.4, +2.0] | .121 / .133 |
| house + reference | -2.3 [-5.0, +0.2] | .121 / .142 |
Pooled units (200 table-seeds) about -1.8. Reading (needs at least +1.0 on pooled units and not below -1.0 on rival): not met; `ev_steal=v3` stays.

## Leave-one-out arms (rival 501-548, hash seed unset, completed to 48 seeds, 0 residual bad)
```
ev8a_noaudit - ev8a: n=48 seeds-clusters  full -5.8 [-12.4, +1.1]   hands1-100 -10.7 [-24.4, +3.2]   bust diff +0.059
ev8a_nodef - ev8a: n=48 seeds-clusters  full -0.8 [-2.9, +1.4]   hands1-100 +2.4 [-1.4, +6.9]   bust diff +0.003
```
Bust ev8a .559, noaudit .618, nodef .562. Superseded by ev8b vs ev8c over 120 seeds (audit corrections) and the re-raise answer's own bars (def3); not extended beyond 48 seeds. Both stopped at 48.


Nothing of this work is queued or running.
