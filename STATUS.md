# Status

Updated 22 December 2026, 17:00. Figures are big blinds won per 100 hands (BB/100) at six-player tables, with 95% intervals. "Lost stacks" counts matches where the bot lost its whole stack. "Real code" means last season's entrants' published bots, run only in the container. Commands and seeds for every figure are in `EXPERIMENTS.md` under the same date. "Local" means not in this repository.

## Bottom line

**v2 is declared: it is candidate 2 (`ev16r`, sha af698c802ad1dc69, `results/experiments/v2/c/ev16r/bot.py`).** v1 is unchanged (`ev11`). Play v2: `.venv/bin/python tools/play.py --table 6max --bot v2`.

One look at validation opponents, 3,312 matches, three builds on identical deals, bars fixed before the run (`results/experiments/v3/final/REPORT.md`, plan in `PLAN.md` there):

| Part (matches a build) | v2 minus v1 | v2 minus candidate 1 | Lost stacks v1 / c1 / v2 |
|---|---|---|---|
| Never-seated weak-style variants (384) | +16.31 [+11.08, +21.82] | +17.11 [+13.04, +21.24] | 109 / 103 / 75 |
| Model-written validation rivals (288) | +2.19 [-4.50, +9.00] | **-10.54 [-16.48, -4.51]** | 161 / 151 / 172 |
| Real validate bots (432) | +8.28 [+1.13, +15.38] | +2.02 [-1.34, +5.57] | 119 / 104 / 100 |
| Pooled, equal weight per part (1,104) | **+8.93 [+5.12, +12.63]** | +2.87 [+0.09, +5.56] | 389 / 358 / 347 |

Both bars met. **The open point:** in one of the three parts candidate 2 is behind candidate 1 (-10.54), and ahead in the other two. So which of the two builds is ENTERED is not decided, and will not be decided from this look. The held-back and sealed sets are untouched.

## Verified

- Candidate 2 against candidate 1 elsewhere (`EXPERIMENTS.md`): model-written bots +15.00 [+9.98, +20.05]; own weak fields +11.37 [+8.99, +13.58]; own strong tables +0.15 [-3.22, +3.53]; six real-code line-ups +4.62 [+1.55, +7.73]; 478 real-code ids +2.44 [-0.61, +5.51]; exploiting bots +9.19 six-player, +8.82 two-player. Against v1 at real code +14.68 and +12.27.
- Red-team round 3, three black-box authors: no new weakness against the previous candidate; two-player results level; a six-player attacker took no chips from the build head to head but lowered what it earns from weak players (the same for candidate 1).
- One command runs the whole battery against a stored reference: `.venv/bin/python -m harness.cli compare --protocol battery REF/bot.py CAND/bot.py --legs own,exploiters,real6,real478,llm` (`bench/battery.py`, `tests/test_battery.py`).
- The validation run had 0 hero errors, 0 opponent errors and 0 dropped matches.

## Not verified

- Which of candidate 1 and candidate 2 to enter. The cost of candidate 2 at one part was not seen on develop: no battery leg seats those tables.
- Whether 2027 entrants resemble last season's. No season 2 rules or kit seen yet.
- The in-sample share of the real-code gains (the estimate's starting value was measured on real development bots).
- One open weakness in two-player play is being worked on.

## Closed since 21 December evening (`IDEAS.md`)

- E133, the two-player read: -0.91 [-2.53, +0.71]; the gain per changed decision is real, the match result is not.
- E134, bet thinner for value: equity gap -0.002 [-0.018, +0.013] (bar 0.06).
- E135, a computed reply in one rare spot: +0.02 [-0.64, +0.72] (bar +1.0); one earlier note was wrong about the code and is corrected.
- E136, the opening hands: under 2 BB/100 at stake; no starting value off by 0.10 at both populations.

## Layout

One tree at the repository root (commits 6a8f989 and 7879138): `bench/ tools/ pool/ tests/ docs/ results/ s9/ harness/ sandbox/ engine/ bots/`. Older entries say `season2-handoff/`; read that as the root. Run commands from the root with `.venv/bin/python`.

## Blocked

- The repository is public, so full detail and the pool registry stay local. Pav needs the bot file to play it: send it directly, or say it may be pushed.

## Next step

Develop only: a check of the part where candidate 2 is behind, as a new battery leg at the develop version of those tables with twin logs; if the cost reproduces, trace it and fix it as v2.1. Then the entry decision, using the held-back set once.
