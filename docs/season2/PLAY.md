# Playing against our bot

Run everything from the `season2-handoff` folder. Blinds are 50/100, everyone starts with 10,000 chips (100 big blinds).
Stacks carry over from hand to hand. Anyone who loses all their chips is out.

Your seat is last season's `bots/human_cli`, improved. Season 1 way (repo root, real terminal): `ACTION_TIMEOUT=999999 python3 sandbox/match.py bots/human_cli/bot.py bots/skantbot8/bot.py --hands 20`.

## Start a game
```
.venv/bin/python tools/play.py                                  # heads-up vs skantbot2 v1, 50 hands
.venv/bin/python tools/play.py --table 6max                     # you, v1 and four house players
.venv/bin/python tools/play.py --table 6max --bot v2c1         # skantbot2 v2 candidate 1 (21 Dec 2026); play it six-player: its stack-value change is off at tables that start heads-up
.venv/bin/python tools/play.py --table 6max --bot v2c2         # skantbot2 v2 candidate 2 (21 Dec 2026): candidate 1 plus a read of how often each opponent folds after calling
.venv/bin/python tools/play.py --table 6max --bot v2           # skantbot2 v2 (declared 22 Dec 2026; the same build as v2c2)
.venv/bin/python tools/play.py --bot rc                         # other bot: v1 (default), v2c1, rc (the earlier release candidate), skantbot8, or a path to bot.py
.venv/bin/python tools/play.py --table 6max --opponents v1,v1,v1,v1,v1   # five copies of the bot
.venv/bin/python tools/play.py --hands 200 --seed 7 --stack 10000 --reveal
```
The six-player table prints who sits where. Other options: `--pace 0.4` (seconds between bot moves),
`--color`, `--ascii` (suits as letters if your terminal shows boxes).

## Keys
`f` fold, `k` check, `c` call (or check when nothing is owed), `r 600` raise TO 600 in total (`b 600` works too),
`a` all-in, `?` help, `q` quit. The screen shows the smallest legal bet or raise (taken from the engine's state) and the largest. The first bet on a street after the flop reads "bets N"; any raise over a bet, and the first raise before the flop (the blinds count as a bet), reads "raises to N". A bad entry is just asked again.
Ctrl-C also quits and shows your results. A hand you quit in the middle does not count.

## What you see
Your cards, the board, the pot, what you owe, every stack, who is still in, and the betting so far. Bot moves print one
line each. After a hand: who won what, and cards only for players who reached a showdown. `--reveal` also shows every
player's cards after each hand (for study, never during a hand). A score line follows each hand: your stack, net big blinds,
hands played, BB/100. A summary at the end lists your biggest pots won and lost.

## Hand histories and seeds
Every session is saved to `results/play/<date>_<table>.jsonl`, one line per hand with all cards, every action, the result,
and what our bot was shown at each decision. The path is printed at the end.
To read one hand: `.venv/bin/python tools/play.py --replay results/play/<file>.jsonl --hand 3`.
The seed is printed at the start; the same seed with the same choices gives the same deals.

## Seating a teammate's own bot
`.venv/bin/python tools/play.py --bot path/to/bot.py --i-wrote-this`. Only use this for a bot you wrote yourself: it runs
on this machine, outside the safety container. The table refuses other people's bot files, and anything in the pool folders.
If a bot crashes, times out or sends an illegal move, a `WARNING` line appears and the engine's rule is applied (usually a fold).
