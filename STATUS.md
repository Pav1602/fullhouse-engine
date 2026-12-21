# Status

Updated 21 December 2026, 21:40. Figures are big blinds won per 100 hands (BB/100) at six-player tables, with 95% intervals. "Lost stacks" counts matches where the bot lost its whole stack. "Real code" means last season's entrants' published bots, run only in the container. Every figure has its command and seeds in `EXPERIMENTS.md` under the same date. "Local" means not in this repository.

## Bottom line

Version 1 is unchanged (`ev11`, `results/experiments/ev3/frozen/`). Version 2 is not final. Its second candidate, `ev16r` (sha af698c802ad1dc69, `results/experiments/v2/c/ev16r/bot.py`), is ahead of the first candidate at every field measured, and ahead of v1 where both were run.

| Where | Candidate 2 minus candidate 1 | Candidate 2 minus v1 | Lost stacks, candidate 2 / candidate 1 / v1 |
|---|---|---|---|
| Model-written bots, three line-ups, 288 matches (container) | +15.00 [+9.98, +20.05] | +9.56 [+2.49, +16.92] | 79 / 104 / 89 |
| Six real-code line-ups, 576 matches (container) | +4.62 [+1.55, +7.73] | +14.68 [+9.44, +20.01] | 137 / 155 / 185 |
| Our own weak fields, 48 fresh seeds (in-process) | +11.37 [+8.99, +13.58] | not run | 129 / 172 of 432 per arm |
| Our own strong tables, 48 fresh seeds (in-process) | +0.15 [-3.22, +3.53] | not run | not tabulated |

What changed: the estimate of how often an opponent gives up to a bet is now counted separately for an opponent who has already called earlier in the hand. The mixed estimate was 0.28 too high at model-written bots and 0.09 too high at real code; by role it is within 0.01 (`EXPERIMENTS.md`, 20:46). Play it: `.venv/bin/python tools/play.py --table 6max --bot v2c2`.

## Verified

- The four results above ran in the real container or the in-process runner through `harness.cli compare`; 576 of 576 container matches ran with 0 hero errors.
- One command runs the whole battery against a stored reference: `.venv/bin/python -m harness.cli compare --protocol battery REF/bot.py CAND/bot.py --legs own,exploiters,real6,real478,llm`. With `--report-only` it reproduces the five stored tables to the printed digits (`bench/battery.py`, `tests/test_battery.py`).
- One tree (commits 6a8f989 and 7879138): 697 tests pass, 0 fail; self-compare is exactly +0.00; candidate 1 rebuilds to the same hash; four stored container matches re-run identical.

## Not verified

- Candidate 2 on the 478 real-code ids, against the exploiting bots, and in a red-team round: none run yet.
- Part of the real-code gain is in-sample: the starting value of the estimate was measured on real development bots.
- The strong-table figure is level, not a gain. A cost at strong tables is not ruled out.
- Two opponents at real code are not deterministic, so pairing there is looser (wider intervals, no bias).
- One open weakness in two-player play is being worked on; both builds still lose their stack in many such matches.
- Whether 2027 entrants resemble last season's. No season 2 rules or kit seen yet.

## Closed today, each by a reading fixed beforehand (`IDEAS.md`)

- E122 and E129, pricing survival in the opening round (three builds): best -0.39 [-3.64, +2.96] at real code; lost stacks 155 against 156.
- E127, the table detector as a gate on the curve: composite +1.20 [-7.10, +9.78], not met.
- E130, a table-aware stack value: 1.1% to 2.0% error cut against a 10% bar.
- E131, the role split for the other two roles: gaps under the bar, no build.
- E132, reading the player who bets first, six-player: 0.82 changes per 100 hands against a bar of 2. E133, the two-player phase, stays open.

## Layout changed

Everything now sits at the repository root (commits 6a8f989 and 7879138): `bench/ tools/ pool/ tests/ docs/ results/ s9/ harness/ sandbox/ engine/ bots/`. Older entries say `season2-handoff/`; read that as the root. `tools/` went from 185 files to 62. Run commands from the root with `.venv/bin/python`.

## Blocked

- Guneet: the repository is public, so the final build stays out of it until he says which remote. Pav needs the bot file to play it. The organiser email (local) is his to send.

## Next step

Run candidate 2 on the 478 real-code ids and the exploiter leg through the battery command, then a red-team round, then the final test plan written before any held-back bot is seated. In parallel, the two-player read (E133).
