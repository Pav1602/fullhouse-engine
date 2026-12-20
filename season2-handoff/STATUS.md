# Status

Updated 20 December 2026, 18:35. Paths are relative to `season2-handoff/`. Figures are big blinds won per 100 hands (BB/100) unless stated, with 95% intervals. Notes marked local are not in the public repository. "Strong" means two rival bots our own sub-agents wrote in about twenty minutes each.

## Bottom line

**(a) skantbot2 v1 is hours away and can be played now.** `ev8u` is the release candidate: it has passed every test and is safe in the official container. `ev11` (the same bot hardened, plus the three-part rule; all three parts stay, `results/experiments/trace_r/units_table_fx00_r1.md`, local) was frozen at 17:35 and is in its final test, both halves running; the verdict comes in the small hours. Whichever stands is v1, and no further ideas go into it. To play it by hand: `.venv/bin/python tools/play.py` (guide: `docs/season2/PLAY.md`).

**(b) v1 cannot win a field that holds a handful of strong bots.** Stand-in tournament built from stored matches (60 bots, 40 rounds, 8,000 runs per cell; `results/experiments/exchange/rounds/rounds.md`, local):

| Share of field that is strong | Our bot: 1st / top 3 | Strong bot 2 entered instead | Perfect mix of the two |
|---|---|---|---|
| 10% | 0.2% / 6.5% | 17.7% / 50.5% | 20.9% / 58.5% |
| 25% | 0% / 0.3% | 8.5% / 22.9% | 9.7% / 26.0% |
| 50% | 0% / 0% | 5.0% / 14.0% | 5.3% / 14.9% |

Our bot is the better entry only below about three strong bots in sixty (the flip is between 2.5% and 5%). The weighting of strong tables holds from 20 rounds up; in a 5 to 10 round event with few strong bots it does not. The winner in these runs went broke in 58% of its own matches. Knowing the table perfectly adds little over simply entering the other design, so the gain is in the style entered, not in a switch.

**(c) Direct play agrees** (four entries on the same seeds, 1,140 matches each; `results/experiments/entry4/entry4.md`, local). Weak and calm tables / tables of five strong bots: our bot +64.8 [60.7, 68.9] / -19.5 [-22.0, -16.6]; strong bot 2 +48.0 [41.9, 54.0] / -0.8 [-7.2, +6.1]. Crossing the two bots by part of the hand shows one part where theirs is better everywhere (by 5 to 13; the rule in `ev11` already takes a similar amount) and one part that carries the whole trade-off (which is which: local file). Strong bot 2 is no all-rounder: on our house field it earns 48 less than we do and goes broke in 44% of matches against our 13%.

**(d) Every fix that keeps our bot's style lands on the same trade.** Bringing one stale value table up to date earns +14.7 [+3.8, +26.0] at the weak table and loses 12 to 16 at the strong ones; it stays out (`results/experiments/trace_ledger/fork_R.out`, local). Three different in-match off-switches (the latest a stop-loss on the rules' own results) each buy about +4 at strong tables for -3 to -4.4 elsewhere. A switch keyed to opponents' unsound moves fails outright: the strong bots make those moves too (`results/experiments/giftgate/gift.md`, local).

**(e) One entry per team** (Guneet, 20 December). So v2 is one bot: sound by default, learning in play how each opponent answers its own bets, and exploiting as far as that evidence allows. It is judged by tournament place. v1 stays the fallback until v2 passes its own test.

**(f) Two reviews of our own practice are running**, asked for by Guneet: a full read of last season's original documents and scripts (every conclusion listed with file and line; each disagreement with season 2 to be settled by a hand-level trace), and a consolidation of tooling onto last season's (first fold: the new play table into `bots/human_cli`).

## Verified

- Stand-in tournament reproduces the stored placings inside their own 95% bands (5.76 / 14.62 / 27.57 against 5.71 / 15.38 / 27.00).
- Four-entry run: both crossed builds give identical per-hand results to the single bots when one bot owns every part (3 of 3 matches each); no hero error or time-out in 1,140 matches per entry.
- `ev11` file checks pass (both validators, contract, banned names); the rule changes 3.60 decisions per match on 20 house matches (`results/gate3/ev11/outside/outside_checks.md`, local).
- Play table: 5 tests pass; `ev8u`, `ev11` and skantbot8 load and play.

## Not verified

- The final test of `ev11` (running, blind). Its switched-off count for the second bot needs 120 container matches (running).
- Whether 2027 entrants resemble our strong bots; the 3 to 8 times weighting rests on our simulation alone (`docs/season2/notes/reading-22-tournament-place.md`).
- Strong bot 2 on last season's real code: never run there. Its origin: written from the entrant kit; a similarity scan found nothing copied; there is no authorship log.
- The 0% to 5% rows of (b) re-use tables recorded in a 10% field.

## Waiting on Guneet

- The repository is public: keep the final build out of it, or make it private. Pav needs the bot file to play it (`results/experiments/ev3/frozen/ev8u/bot.py`): send it directly, or say it may be pushed.
- The organiser email (`docs/season2/organiser-email-draft.md`, local): number of rounds, a patch window with logs, stable bot ids, what a bracket match is. Only you can send it.

## Next step

Read the four slices of the season 1 review and run the proof for each disagreement. Fold the tooling as the inventory recommends, runner last (the final test is using it). Name v1 on the final test's verdict. Then design v2 from (c) to (e) and from what skantbot8 already had for per-opponent modelling.
