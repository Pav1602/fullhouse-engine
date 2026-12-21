# Fullhouse season 2: where we stand and how we win

Written 15 December 2026. This file is the plan. Companion files: `research` (the literature review and source list), `opponent-pool` (the pool every result is judged against), `season1-results` (real results from last season), `finalist-bots-code-review`, `repo-audit`, and `KICKOFF` (the task list for the coding agents).

Tags used below. **[checked]** means I read the code or the source myself. **[reported]** means it comes from a public write-up or from a research agent's notes and has not been independently confirmed. **[idea]** is my own reasoning and is untested.

## 1. The short version

1. **Last season our bot very probably played the real event with its opponent model switched off.** [checked] skantbot8 only updates its opponent statistics when it receives a `hand_complete` message (`bots/skantbot8/bot.py:705-706`; the only call is at line 2260). Our test harness sent that message. The official sandbox never does. It sends action requests only, each carrying `match_action_log` (official `sandbox/match.py:42-44, 219-222, 286-312`), and skantbot8 never reads `match_action_log`. Everything we tuned about opponent modelling ran on our bench and not in the tournament. The organisers' production runner is private, so this is "very likely" and not "certain". The hand histories would settle it.
2. **8th and 20th with identical code was noise. The UK title was about 7 BB/100 away.** The official UK table (Qualifier 1, Qualifier 2 and the finals' Swiss phase combined) reads Hyperion 10.95, Oxvard 7.64, goku 7.57, then 5.54 down to IveyBot's 4.17 in 8th. [checked: the image is in goku's public repo; see `season1-results.md`] Our two entries of the same code scored 4.17 and 2.60, so the noise is at least ±1.5, and by hand count probably nearer ±4 (my arithmetic, using the 8.8 big blinds per hand spread measured on Pluribus's games). Everything from 4th to 10th is within 1.6 of us. Top international bots report more: 18 at the final table for the winner, and about +20 per hand played over the finals by a 5th-place bot's own count. [reported] We were a small winner. The best UK bot made about two and a half times our rate.
3. **They made it by attacking a field that folds.** One finalist measured that the top 64 folded to re-raises about 87% of the time, and the posted code of last year's finalists agrees. [reported, partly spot-checked] Our bot re-raised only at fixed chart frequencies and never widened against opponents who fold. The parameter meant for that, `fold_to_3bet_exploit_threshold`, appears once in the file (line 211) and is never used. After the flop it raised a bet only with 77%+ equity (`bot.py:2192`), so it had no bluff-raises and almost no check-raises. [checked] An earlier version was measured raising about 2% of the time when facing a bet, and v8 kept the same rule.
4. **Season 2 is London in Q1 2027 and Munich in Q2 2027. No rules or starter kit are out yet.** The organisers say it will "reward adaptation rather than memorisation", with new challenges and opponent populations, and that the headline sponsor will design a challenge round. Their own research notes point towards longer matches, duplicate deals and scoring across a designed spread of opponent types. Entry is solo. [checked on the FAQ; the rest reported]
5. **So the bot that wins works out what it is facing faster than anyone else and prices it correctly, without becoming easy prey itself. And the team that wins can re-point its tools at a rule twist within days.** The plan below is built around those two things.

## 2. Facts to build on

**The sandbox, from the official repo at its last commit (24 May 2026)** [checked]
- Six-player No-Limit Hold'em, blinds 50/100, no antes, 10,000 chips each. Stacks carry over between hands within a match. A bot that loses its stack is dropped for the rest of that match. The match score is final stack minus 10,000.
- 2 seconds per decision (a timeout, exception or illegal action counts as a fold), half a CPU core, 768 MB, Python 3.10, with eval7, numpy, scipy, treys and scikit-learn.
- The upload is `bot.py` (up to 5 MB) plus an optional read-only `data/` folder (up to 200 MB) that can be read at import time. A warm-up call with a 30-second allowance comes before the first hand.
- No threads, subprocesses, pickle, network or file writes.

**What the bot is told** [checked]
- Action requests only. Each has our cards, the board, the pot, every seat's stack and `bot_id`, this hand's `action_log`, and `match_action_log`: the last 200 actions at the table across hands, with hand number, seat, `bot_id`, action and amount.
- It is never told who won a hand and never sees anyone else's cards. Winners can still be worked out from stack changes between hands.
- The README's table of state fields does not list `match_action_log`. That may be why most of last year's posted bots ignore it.
- Memory lasts one match. The README says a bot's ID stays the same across rounds. Whether the `bot_id` shown during play is that same ID is not confirmed.

**Season 1 as it really ran** [reported]
- 500+ entries. Two qualifier rounds (Swiss, 400-hand matches, top 64 by chips), a patch window with hand histories released, then finals night: each finalist played about 40 Swiss matches (800 hands each, by one finalist's notes) and the top 6 went to a final table. The README's "single-elimination bracket" is not what happened.
- UK title: Hyperion (Alexander Cristofoli, Imperial). International title: CallMeMaybe (Emile Andrieu, CentraleSupélec).
- The released hand histories include bot IDs and the cards shown at showdown. None of ours are in the repo.
- The portal's sign-in stopped working by 15 December 2026, so the official leaderboard and replays are out of reach unless the organisers restore it. What could be recovered from finalists' public repos is in `season1-results.md`: the UK final top 10 with BB/100, and the Qualifier 2 top 64 in order (IveyBot 29th, our second entry 32nd).

**Season 2 so far** [reported; the first two lines checked on the FAQ page]
- London Q1 2027 and Munich Q2 2027, exact dates to be emailed to registered students. Solo entry, one student per bot. The registration form shows a £5 fee unless you have a partner code.
- New challenges and opponent populations; bots "ranked over millions of hands".
- The partners page says the headline sponsor (Teza) will design a challenge round. Sponsors so far: Teza, Wintermute, D. E. Shaw, Jane Street.
- The organisers' research notes (September and October 2026) study four things: scoring a bot over a designed spread of opponent environments, duplicate deals, fewer and longer Swiss rounds (ten of 1,600 hands in place of forty of 400), and a four-player shove-or-fold game at 8 big blinds.
- The engine repo has not changed since May.

## 3. What went wrong last season

1. **The opponent model never ran.** See 1.1.
2. **Our bench was not the real game.** [checked] The fork's sandbox is an older copy: 256 MB, no warm-up, no `match_action_log`, no `data/` folder, 200-hand matches, and it broadcast every hand's result with everyone's cards to all bots. The harness also ran bots with no 2-second limit.
3. **We were passive in a field that folds.** See 1.3.
4. **We judged changes against the wrong crowd.** Our held-out pool was mostly loose callers and maniacs (median VPIP 0.656). The real field was tight. One finalist published statistics on 74 real bots [checked: I opened the file]: mean VPIP 0.254, PFR 0.144, folding on 61% of actions and calling on 13%. Of the 62 bots with enough data, 43 sit in the two tightest groups and only 3 are calling stations. Our training pool (median VPIP 0.187) was the realistic one, so some changes may have been thrown out for failing against opponents that barely existed.
5. **We never used the hand histories.** Every finalist write-up that explains an improvement credits reading the released logs.
6. **Sweeps overfit.** 60 parameters and 1,110 trials produced a "best" trial that lost 10,038 chips on held-out opponents (`docs/season1/V80b_POSTMORTEM.md`).
7. **Two exposures.** The fork is public, with skantbot8 and all our notes in it. And skantbot8 seeds its random choices from the hand ID and its seat (`bot.py:607-614`), both of which opponents can see, so anyone holding the code can predict its "random" decisions. [checked]

## 4. The field

**Last season, from the finalists' posted code** [reported; one threshold spot-checked]
- Preflop is copied from public charts. Postflop is Monte Carlo equity against random or coarse ranges, then fixed thresholds.
- They fold to re-raises (the 5th-place bot gives up about 80% of its opens), fold to postflop pressure, and almost never bluff-raise. Their raises and big bets mean a strong hand.
- Bet size gives the hand away (for example 0.70 pot for strong, 0.55 for medium, 0.50 as the only bluff size).
- Many have a hard rule on bet size against their stack: one folds without a strong hand when the call is over 25% of its stack (`commitment.py:17`, checked), another folds one pair to bets of 28% of its stack, another folds everything but QQ+ to raises costing 30%.
- Each bot's opening sizes are a near-unique signature (2.1/2.2/2.5/3.5 big blinds by position for one, 3.0/2.5 for another, exactly 300 chips for a third).
- Only two of the posted finalist bots read `match_action_log`. Almost nobody adapted during play.

**Next season** [idea]
- Newcomers will still mostly be tight, LLM-written threshold bots.
- Returners have read the same write-ups we have, so expect many more light re-raises and steals. The counter to that is the opposite of last year's winning recipe: re-raise them back, trap and call down.
- More bots will carry a solved strategy in `data/`. Coding agents can now build that in days.
- The organisers will add their own designed populations, and have said outright that pre-tuning to a guessed field is what they want to stop rewarding.
- The international winner says most of his work went into predicting the field. That is the approach season 2 is being redesigned against. We should not guess which crowd turns up. We should detect it at the table.

## 5. The design

Identify, predict, price, protect.

1. **A bench that is the real game.** Official sandbox, official limits, official message format, and a test that fails if the bot reads any field the real game does not send.
2. **A sound base that is no longer passive.** It has to play well with no information, at any stack depth from 5 to 500 big blinds and any table size from 2 to 6, because stacks carry over and players bust.
3. **A live model of every opponent, built from `match_action_log`.** The table's actions are the only evidence there is, so we use all of them, including hands we folded.
4. **Decisions that maximise expected chips against that model.** The weight on the model grows smoothly with the evidence and is capped, so a wrong read costs little.
5. **A scoring layer for the actual tournament.** Carried stacks, busting out and match length all change what a chip is worth.

## 6. The new ideas

Ranked by how much I expect each to be worth. All are **[idea]** until tested. Each has a cheap first test.

**6.1 Read the code, not the player.** Opponents are programs, and programs have fingerprints. Everyone else tracks a handful of tendencies and waits 60+ actions for them to settle. We identify the program instead.
- *Signatures.* Opening size by position, re-raise multiple and postflop bet fractions pin down a known bot within a few hands. A match starts with a table of known signatures (last year's posted bots, the reference bots, our generated library). A match on signature gives us that bot's whole behaviour at once, including postflop habits we would never see enough hands to learn.
- *Pooling clones.* If three seats show the same signature they are the same program, so their observations are pooled and we learn three times faster.
- *Table type first.* Work out what kind of table this is before working out each seat. Five opponents give five times the data, so a "tight folders" table and a "maniacs" table separate within about 20 hands. This is the direct answer to designed opponent populations.
- Unknown bots fall back to a behaviour model with a few continuous dials, so nothing depends on having seen the bot before.
- *First test:* build the signature table from the posted bots and measure how many hands it takes to name each one correctly in bench matches.

**6.2 Price each opponent.** Threshold bots react to the kind of action and to hard cut-offs, not smoothly to price. So we learn each opponent's fold-against-size curve by varying our sizes early in small pots, then bluff just above their cut-off and bet for value just below it. Against a bot that folds over 25% of its stack and calls under it, that is close to mechanical. Nobody in last year's posted code reads sizes at all.
- *First test:* against the two posted bots with known cut-offs, does a size-probing policy find the cut-off within about 15 responses and beat a fixed two-thirds-pot bet?

**6.3 The Mirror.** For any bot that adapts, we can run its own opponent model on our own visible actions and know what it currently believes about us. One posted finalist bluffs half the pot every single time it is checked to by a player it has tagged as tight. Look tight, check, and collect. More generally: show one image cheaply in small pots, confirm the opponent has taken the bait by comparing how it treats us with how it treats the other four, then switch. Our own change of behaviour is a controlled experiment that reveals how they adapt. Hyperion-style bots announce when their adaptation switches on (60 tracked actions), which tells us when the bait starts working.
- *First test:* Mirror on and off against the posted adaptive bot and against generated adaptive bots.

**6.4 Seat value.** Busting out costs more than the stack, because it also costs every chip we would have won in the hands left. Suppose calling an all-in for our whole stack $S$ wins with probability $p$, and our expected future winnings in this match are $v_1$ if we fold and $v_2$ if we call and win. Calling is right only when

$$p \;>\; \frac{S + v_1}{2S + v_2}.$$

With 100 big blinds, 600 hands left and an edge of 20 BB/100, that is about 69%, not 50%. Early in a match at a soft table we should refuse coin flips that plain pot odds say to take. Late, or at a tough table, the premium disappears. The same sum says a weak bot's seat is worth less than its stack, so weak bots should gamble and we should let them. The estimate of future winnings has to fall as the weak players' chips get taken by others, which is also why the 5th-place bot's "accumulate fast" style worked: the soft money runs out, so there is a race for it.
- *First test:* one parameter, tested in full-length bench matches for chips won and bust rate.

**6.5 A default strategy trained against a designed spread of opponents.** A solver run where the other seats are a mix of our library's populations and a self-improving adversary. The result is good from the first hand against typical fields and is not built on a single guess about the meta. It mirrors how the organisers say bots should be scored.
- *First test:* needs the offline solver first; compare against the chart-based base across populations, reporting the average and the worst case.

**6.6 Simulate the arms race.** Use the agent budget to build the field the way the field builds itself. Generation 0 is bots written by LLMs from the competition brief. Generation 1 is written by agents who have read last year's write-ups. Generation 2 is written to beat generation 1. That gives a forecast of the season 2 crowd with error bars, and a red team that attacks our own bot while knowing its code.
- *First test:* check generation 0 against the real season 1 statistics before trusting later generations.
- The full specification, including everything already public that can go straight into the pool, is `opponent-pool.md`.

**6.7 Spare-time thinking.** About four decisions in five are an obvious fold that takes a millisecond. The rest of that decision's allowance can go on re-solving our preflop plan against the five opponents actually at the table and on updating their models. This stays opportunistic: if season 2 cuts the clock to get through millions of hands, the bot must still be strong at 10 milliseconds a decision.

**6.8 Scouting by machine.** If season 2 keeps a patch window, hand histories go in and per-bot counters come out, keyed by `bot_id`, tested and ready to submit. The released histories show cards at showdown, so offline we can learn far more than the live bot can.

**Hygiene that follows from the above.** Our own bot must have no hard cut-offs and no fixed sizes, must seed its randomness from something opponents cannot see, and must live in a private repo.

## 7. Build order

The stages are ordered by how sure the gain is, not by the calendar. The budget is model compute, and the agents work without waiting on anyone, so most of the building is days of work. What takes real time is running enough hands to trust a result, which is CPU time on the machine. Each stage ends at a gate that is passed on evidence.

Stage 0. The bench: official sandbox in Docker with the real limits; the state tracker that rebuilds streets, pots, positions and winners from the two logs, tested against the engine's own event log; skantbot8 measured as it really ran; the posted season 1 bots installed as sparring partners. Search our own machine for real match files from June, since the portal can no longer supply them. The task list is KICKOFF.md.

Stage 1. A clean bot with the opponent model live, aggression where the model says folds are available, size probing and a first seat-value rule. I expect this stage to recover the largest share of last year's gap, and it is the first thing to measure. [idea]

Stage 2. The generated library and its check against real data; table-type and clone-pooled modelling; decisions computed against the model; the offline solver and the population-trained default; short-stack and deep-stack tables.

Stage 3. The Mirror; twist drills (rebuild a competitive bot for a changed game in 48 hours, starting with four-player 8-big-blind shove-or-fold); the scouting pipeline; a frozen release candidate and a run-book before 27 January.

One measurement already taken: a pure-numpy river solve on full ranges reaches 1% of the pot in about 0.3 to 0.4 seconds on one core, and a turn solve is far too slow to do live. This was one machine, not cross-checked, and half a core would roughly double it. A single best-response pass against a modelled opponent is much cheaper than a solve, so pricing decisions on the turn and river fit easily.

## 8. Rules for the coding agents

1. **Nothing counts unless it ran in the real sandbox.** Fast in-process runs are for exploring, and only once a test shows they give identical decisions to the Docker sandbox on the same seeds.
2. **Every feature proves it fired.** A debug build counts how often each module changed a decision. A feature with a count of zero in a sandbox match is dead, whatever the report says. This is the check that would have caught last season.
3. **Claims come with the command and its output.** A reviewer re-runs the important ones.
4. **Three opponent sets.** One to develop on, one to validate on, and a sealed one looked at rarely. The posted season 1 bots belong in validation or sealed.
5. **Paired comparisons only.** Same decks, rotated seats, confidence intervals, and a stated bar before the run. Report the average and the worst population.
6. **Few dials.** Prefer structure and computed decisions over tuned numbers. Sixteen significant figures on a bet frequency is a warning sign.
7. **Stay inside the rules.** Legal game actions only. Nothing that touches the sandbox, other bots' files or the clock.

## 9. What could change the plan

- The season 2 rules, limits and scoring, when they appear. A much shorter clock would push everything towards precomputed tables.
- Whether `bot_id` is stable across matches, which decides how much scouting is worth.
- Whether showdowns become visible to bots, which would make the opponent model far sharper.
- Whatever real match files turn up on our own machine, or from the organisers if they restore the portal.

## 10. Open items for Guneet

Registered for season 2: done (15 December).

1. Which remote the work is pushed to. The existing fork is public. He is handling this; the coding agents are told not to push until he says.
2. How the entry works under the one-student-per-bot rule. To settle later.
3. What machine is available for offline solving, and whether renting cloud CPUs is fine.
4. Hyperion's seven-page slide deck is attached to its author's LinkedIn post as images. A copy in the project would give its exact thresholds.
5. Optional: ask the organisers whether the season 1 match files can still be had. The portal's sign-in runs on Supabase (per the portal code in this repo). Free Supabase projects are paused when idle, which would produce this kind of error, so the data may still exist on their side.
