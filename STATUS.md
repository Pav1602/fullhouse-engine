# Status

Updated 22 December 2026, 21:33. Figures are big blinds won per 100 hands (BB/100) at six-player tables, with 95% intervals. "Lost stacks" counts matches where the bot lost its whole stack. "Real code" means last season's entrants' published bots, run only in the container. Commands and seeds for every figure are in `EXPERIMENTS.md` under the same date. "Local" means not in this repository.

## Bottom line

**v2 (`ev16r`, sha af698c802ad1dc69, `results/experiments/v2/c/ev16r/bot.py`) is the entry build.** v1 is unchanged (`ev11`). Play v2: `.venv/bin/python tools/play.py --table 6max --bot v2`.

Validation look (3,312 matches, three builds on identical deals; `results/experiments/v3/final/REPORT.md`): v2 minus v1 pooled **+8.93 [+5.12, +12.63]**, lost stacks 347 against 389 of 1,104, bars met.

The choice between v2 and the first candidate (`ev14a`) is settled on develop evidence. v2 minus first candidate:

| Where | Difference | Lost stacks |
|---|---|---|
| Weak-style tables, develop / validation | +11.37 [+8.99, +13.58] / +17.11 [+13.04, +21.24] | 129 against 172 / 75 against 103 |
| Own strong tables, 96 further seeds 16821-16916 | -0.95 [-3.08, +1.19] | 1016 against 1016 of 1,152 |
| Five develop rivals, container, seeds 16737-16784 | +1.02 [-4.72, +6.32] | 135 against 133 of 288 |
| Mixed strong tables (field `SMIX`), seeds 16921-17016 | +0.65 [-4.49, +5.84] | 327 against 327 of 576 |
| Real-code line-ups (six / 478 ids) | +4.62 [+1.55, +7.73] / +2.44 [-0.61, +5.51] | 137 against 155 / 74 against 77 |

With strong tables weighted 2.9 to 1, the weak-table gain outweighs the strong-table difference in every develop family. **The one known risk:** at one line-up of validation rivals v2 is behind the first candidate by 10.5 [4.5, 16.5]; this did not reproduce at four develop families of strong tables. The held-back and sealed sets are unused.

## Verified

- All figures above ran through `harness.cli compare` (container or in-process runner); 0 hero errors in the validation look and the rivals leg.
- Battery, one command: `.venv/bin/python -m harness.cli compare --protocol battery REF/bot.py CAND/bot.py --legs own,exploiters,real6,real478,llm` (further opt-in legs: `rivals`, `exploiters3`; `bench/battery.py`, `tests/test_battery.py`).
- Round-3 black-box red team (three authors): no new weakness against the previous candidate; two-player results level; a six-player attacker took no chips head to head but lowered what the build earns from weak players. Standing leg `--legs exploiters3`, seeds 16801-16816: six-player -0.13 [-5.43, +4.78], two-player -3.91 [-7.81, 0.00] against the first candidate.
- Closed on stored hands by readings fixed beforehand (`IDEAS.md`): E133 to E143. None found a mis-estimated quantity to repair.

## Not verified

- The cause of the validation-rivals difference. Nine paper tests on stored hands did not find it; the first half of a hand-level trace shows the estimate added in v2 is accurate against those four bots, so the cause lies elsewhere. Those four are develop bots from 22 Dec (`SEALED_LOG.md`).
- Whether 2027 entrants resemble last season's. No season 2 rules or kit seen yet.
- Part of the real-code gain is in-sample (the estimate's starting value was measured on real development bots).
- One known weakness in two-player play remains; the repair tried for it (E133) did not meet its bar.

## Layout

One tree at the repository root (commits 6a8f989 and 7879138). Older entries say `season2-handoff/`; read that as the root. Run commands from the root with `.venv/bin/python`.

## Blocked

Nothing. The repository is public, so full detail and the pool registry stay local.

## Next step

Read the hand-level trace of the one line-up where v2 is behind the first candidate (replayed on 22 Dec with hand records and decision logs; analysis local). Then: decision logging for the opening betting round, hand records and decision logs on every gate run, all twelve rivals in the battery and four newly written validation rivals, and only then a third candidate through the whole battery.
