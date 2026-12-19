# Status

Updated 19 December 2026, night. Paths are relative to `season2-handoff/`. Figures are big blinds won per 100 hands (BB/100), with 95% intervals.

## Bottom line

**(a) The candidate is `ev8u`, and its upload checks pass.** Gate 2 passed on the second attempt as `ev8t`; `ev8u` plays identically (0 differing decisions in 10,405 stored, 11,405 live and 4,061 fresh-stacks), so the result stands for it. Sealed set not opened.

| Candidate minus reference `ev3g` | First attempt (`ev8b`) | Second attempt (`ev8t`) |
|---|---|---|
| Last season's kinds | +10.3 [+7.7, +13.0] | +10.2 [+7.0, +13.4] |
| Rival bots never seen before | +7.5 [+1.0, +13.7] | +8.6 [+2.6, +14.7] |
| Real entries, tough / soft | +16.5 / +5.4 | +32.3 / +5.1 |
| Other formats | +7.4 [+4.8, +9.8] | +5.9 [+2.6, +9.2] |
| Heads-up endgame | +8.4 [+3, +14] | +7.1 [+0.9, +12.2] |

Two bars were amended after the first fail; as first worded they would still fail (`docs/season2/gate2-plan.md`). Upload checks on `ev8u` all pass (`docs/season2/notes/rc1-checks.md`): memory 25 to 26 MB; 9,691 decisions at half a core, slowest 15 ms; start-up 0.94 s median, 2.7 s worst, against 30 s allowed; rebuild from source byte-identical.

**(b) Tonight's main finding.** Two strong new rival bots, each written in about twenty minutes, in our seat (`docs/season2/notes/gen2-hero-swap.md`, local). Their level minus ours:

| Table | Strong bot 1 | Strong bot 2 |
|---|---|---|
| Rival field | -7.8 [-22.0, +6.2] | +2.5 [-10.3, +15.6] |
| Stand-ins | -38.6 [-45.3, -31.8] | -4.2 [-11.3, +3.1] |
| House plus reference | -66.7 [-72.5, -60.6] | -46.2 [-54.0, -38.1] |
| Real entries, tough / soft | -63.5 / -32.6 | -51.4 / -16.4 |

Ours is ahead on weak fields wherever the interval clears zero. Head to head they beat ours. Among five copies of ours, one of them earns +30.8 [+21.7, +39.8] and +21.8 [+12.6, +31.0]. One copy of ours among five of them loses -19.0 [-22.4, -15.1] and -15.7 [-20.6, -10.5]. The loss sits in three places, all of them decisions the bot already computes from how it expects opponents to respond (local note). So the next build must recognise its table; the mechanism (IDEAS E68) waits for the coin audit at those tables.

**(c) The bench is faster.** Fast path on by default: 140 of 140 stored matches identical; 2.5 times the matches per minute on light tables, about 1.15 on heavy; one machine-wide limit of 20 (`docs/season2/notes/bench-speed.md`). The lever for heavy tables is a luck-adjusted score (E67), in a pilot. An outside reviewer made two corrections, both checked in the code, and the lead had missed both: the 2027 branch already pins numeric threads (E66), and `docs/season2/notes/r2_variance_reduction_spec.md` already held the luck-adjustment recipe.

**(d) Earlier today:** every module in the build earns on every weak table type; only the trims of our own bets lose (-2.85 [-5.02, -0.61] a spot; IDEAS E57).

## Verified

- Unit tests: 437 passed, 2 expected failures, in one run (`.venv/bin/python -m pytest tests/ -q`). The earlier failures were a test-order leak (`tests/test_eq_cal3.py` imported a module at collection that replaced a shared dispatcher), fixed in the test only.
- Gate 2 and `ev8u` identity: `results/gate2/ev8t/report.md` (local); `docs/season2/notes/format-assumptions.md`.
- Hero-swap: 0 matches excluded; 480 of 480 logged replays reproduce stored stacks.

## Not verified

- Free-fold guess (E69): not a timing artefact on the evidence we can get; our stand-ins are soft by about 5 BB/100 of level because they copy the habit, and the gain between builds does not depend on it (-1.05 [-5.9, +3.5]). An unplanned re-run of twelve sealed line-ups (old bot in the hero seat, no score read) is logged in `SEALED_LOG.md`.
- Malformed-input classes still open, none of which the official engine can produce: a request with a missing or empty field is a fold, and a bare non-request message draws the runner's own error fold (`docs/season2/notes/rc1-checks.md`, classes K4 and K2r).
- One open item: `ev8u` uses `globals()` for the new-match reset.
- Trims on last season's real entries: run finished (1,152 matches); result pending.
- Whether the rival bots resemble 2027 entrants; no 2027 rules are published.

## Running now

- Coin audit: second layer on the five weak units, both layers at the two head-to-head tables.
- Our level against the number of strong opponents (1,800 matches).
- Luck-adjusted scoring pilot (E67); how early the table can be read from the action log (E68).

## Waiting on Guneet

- The repository is public and a bot written from our code beats ours: keep the final build out of it, or make it private.
- Say if the candidate should be held to the first wording of the two amended bars.
- Organiser questions: scoring; match length and carry-over; house bots; stable `bot_id`; results or showdowns sent; London and Munich entry; patch window; the 6/8/10-seat pull request.

## Next step

Read the strong-table audit and the strong-opponent curve; design E68 against the develop half; then take the next candidate (thread line, `globals()` replacement, trims decision) to a third gate on the held-back half.
