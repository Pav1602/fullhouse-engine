# r6: deep short-handed numbers, ruin, and learning without cards

Web only. Trust labels: PAGE = read in full or fetched and quoted by a reader model; SNIPPET = search-result text only; DERIVED = my arithmetic; X = could not verify at source. Already covered, not repeated: `r3_endgame_and_survival.md` (ruin formulas, 56.1% / 54.1% / 52.8% table), `r4_shorthanded_and_exploration.md` A3 (Poker Academy HU), `r2_variance_reduction_spec.md` (AIVAT family).

## 1. Deep-stack heads-up and three-handed preflop

| Quantity | Value | Depth | Source | Trust |
|---|---|---|---|---|
| Button open size | 2.5 bb; 3 bb at 150-200 bb | 40-100; 150-200 | https://simplegto.com/learn/heads-up-cash-preflop | PAGE (no frequencies, rake not stated) |
| BB 3-bet size / 4-bet size / 5-bet | 4x the open at all depths; 4-bet 2.4x the 3-bet at 80-100 bb, 2.6x at 150-200 bb; small BB 5-bet exists at 200 bb | 40-200 | same | PAGE |
| Button open / limp / fold | 69.1% / 17.1% / 13.8% (derived) | 100 | https://solvepoker.app/nlhe-preflop-charts | PAGE via reader model, chart text only |
| BB vs 2.5 bb open | 3-bet 24.6% (to 10 bb), call 33.8%, so fold about 41.6% (derived) | 100 | same | PAGE, but the same page's BB raise-after-limp is also 41.6%; possible extraction slip (X) |
| BB fold vs open (chip-EV MTT, 0.25 bb ante) | 29.7% | 100 | https://poker.academy/blog/post/how-to-play-heads-up-poker-in-tournaments | PAGE |
| HU solves exist at 50, 100, 200 bb only; 6-max set uses 5% rake capped 2 bb | | | https://solvepoker.app/nlhe-stack-depth | PAGE; CSV under CC BY 4.0 |
| 3-max button open | 43.6% (below 4-max 45.9%) | ? | https://quintace-external.github.io/articles/ad-hoc/books/book-3/ | SNIPPET, self-published, context unclear (X) |

Reading: BB defence (about 58-70%) and 3-bet share (about 13-25%) differ by source mainly through rake and ante, which our game lacks, so expect the high end of defence. The one stable depth effect is sizing: opens and 3-bets get bigger as stacks deepen, and a 5-bet appears near 200 bb. No free source gives how often the opener continues versus a 3-bet, nor any frequency at 300+ bb or three-handed at 100+ bb. Compute those with our own solver (a Monker or Pio style tree) rather than hunt further.

Leaks of six-player-trained bots when short: I found no source. Only generic: approximate no-limit bots are exploitable by far more than folding every hand (https://arxiv.org/pdf/1612.07547, SNIPPET); a claim that Pluribus never adapts to opponents came from a search summary with no usable URL (X).

## 2. Staying alive when score = chips

Result: with linear payout, chip EV is right for every decision except for the term "what I forfeit if I bust". Kelly sizes bets for log growth and does not set the call threshold in a linear-score game; I found no source that does.

Call rule (DERIVED, standard decision algebra, no source): let G be chips won, L chips lost, and V the future winnings forfeited if the loss busts or cripples you. Call iff equity q > (L + V) / (G + L + V). If edge is mu per hand with n hands left and L is the whole stack, V is about mu x n (an upper bound; mu itself falls when short).

| Edge | Hands left | V (bb) | Needed q, 100 bb call, even money | Needed q, 300 bb stack |
|---|---|---|---|---|
| 5 bb/100 | 200 | 10 | 52.4% | 50.2% |
| 5 bb/100 | 400 | 20 | 54.5% | 50.5% |
| 10 bb/100 | 400 | 40 | 58.3% | 51.0% |

(For the 300 bb column V counts only the stack loss beyond 100 bb ahead of a call of 100 bb: DERIVED, V = 0.1 x mu x n.) r3 gets 52.8% for the same first row with a Brownian model, so the simple version is slightly low (X on which is closer; both unsourced). Ruin approximation from a forum: bust probability about exp(-2 w^2 / (B s)) (https://groups.google.com/g/rec.gambling.poker/c/E6mHX1nUMHk, SNIPPET). Chen and Ankenman's book is the usual source; Schoenberg disputes its multiplicative-ruin step but accepts it for large bankroll and small drift (https://statmodeling.stat.columbia.edu/?p=23596, SNIPPET; page returned 403). Thorp's Kelly paper (https://www.Gwern.net/doc/statistics/decision/2006-thorp.pdf) could not be read (scanned images, X). Continuous Kelly fraction mu/sigma^2 is standard but unchecked here.

Size in practice: a 2-5 point equity shift matters only for close calls of a whole short stack; at 300 bb it vanishes. The effect is a tiebreaker, not a strategy.

## 3. Learning from outcomes only

| Item | Finding | Source | Trust |
|---|---|---|---|
| Implicit modelling | Bandit over a fixed portfolio of precomputed robust responses; modified Exp4 with off-policy importance sampling and "imaginary observations" | https://poker.cs.ualberta.ca/publications/AAMAS13-modelling.pdf | PAGE (read) |
| Cost of data | Responses built from at least 8.4 million full-information hands per opponent; tuned to be exploitable by about 100 mbb/h | same | PAGE |
| Match length | 3000 hands in every experiment; 95% CI +/-7 mbb/h | same | PAGE |
| Payoff | 4-response portfolio beat each single response by at least 19.9%, nearly 2x equilibrium vs matched mimics (732.5 vs 368.7 mbb/h), about 65% over equilibrium vs the field (292.9 vs 174.3) | same | PAGE |
| Warning | A 13-response portfolio did worse than a 4-response one against matched mimics (660.0 vs 732.5): extra arms cost learning; UCB1 portfolios of imitators were "negative or statistically insignificant" | same | PAGE |
| Exp3 bound | pseudo-regret at most sqrt(2 n K ln K) | https://arxiv.org/pdf/1204.5721 | SNIPPET |

DERIVED: n = 400, K = 4 gives a bound of 67 reward units. With rewards scaled to a 10 bb range that is 670 bb against an expected total gain of 20 bb for a 5 bb/100 edge, so the worst-case guarantee says nothing at 400 hands; any gain would have to be empirical.

Variance reduction without cards: the Bard variant needs terminal utilities including opponents' cards at showdown unless the imaginary-observation step is restricted to our own cards (X, not confirmed in text). AIVAT needs known strategies for some players (https://ar5iv.arxiv.org/html/1612.06915) and DIVAT needs showdown cards (X, not fetched). Nothing I found works from stack deltas alone.

Bluff frequency from called-bet outcomes (DERIVED): calling bet B into pot P wins P+B or loses B, so break-even win rate is B/(P+2B) (one third for pot-sized; matches https://www.deucescracked.com/blog/river-bluff-catching-guide-2026-nash-equilibrium-poker, SNIPPET). If every value hand beats ours and every bluff loses to ours, observed call win rate estimates the bluff share of called bets. It is biased by which hands we choose to call with. Stack deltas also give the winner of other players' calls without seeing cards, a free sample source (my inference, untested). Opponent's win rate against a balanced player says nothing about frequency (https://www.deucescracked.com/blog/river-bluff-catching-guide-2026-nash-equilibrium-poker, SNIPPET).

## What to try

- Add survival term V = mu x n_left (times stack-fraction at risk) to all-in calls and test on paired seeds; kill it if paired difference is within noise of zero over 50 seeds.
- Solve our own HU tree at 100/200/300 bb with our bet sizes and store open, 3-bet, 4-bet, fold-to-3-bet shares; kill if a bot using them does not beat current heads-up play on paired seeds.
- Run a 3-response portfolio selected by Exp4 over a 400-hand match against the develop pool; kill if it fails to beat the best fixed response by the paired interval.
- Compute call win rate of bets from stack deltas of other players' showdowns and check it correlates with known archetype bluff rates in the pool; kill if correlation is below 0.5.
- Compare required equity from the simple V formula against r3's Brownian table on a grid; kill the simpler one if the two differ by more than 1 point where decisions flip.
- Verify the Bard imaginary-observation step needs opponent cards by reading section 3.1.1 in full; kill the variance-reduction plan if it does.
