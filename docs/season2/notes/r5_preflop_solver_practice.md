# R5: How practical preflop solvers value a called pot, and what to check ours against

Written 16 Dec 2026. Anything not opened or not checkable is marked **[unverified]**. Coverage: no primary solver documentation found for HoldemResources, SimplePreflop or Monker (simplepreflop.com is an empty app shell), so Q1 rests on one practitioner article with PioSolver measurements. Q2 has no trustworthy no-rake 6-max table. Q4 is solid (primary paper read). Q5 found no published 3-to-6-player charts.

## 1. Equity realisation in preflop-only solvers

**What the tools do.**
- HoldemResources Calculator (HRC), old version: no postflop model. It assumes a hand that ends preflop is "checked down to showdown". Result: BB vs a 20bb BTN min-raise plays 100% of hands (81.8% call, 18.2% jam), including 72o and 83o. The new HRC beta adds an integrated postflop solver, and then folds 72o and 83o. Sources: [PokerNews, HRC vs SPH](https://www.pokernews.com/strategy/bb-defense-holdem-resources-vs-simple-preflop-holdem-38183.htm); [PokerNews, new HRC](https://www.pokernews.com/strategy/holdemresources-calculator-simple-preflop-holdem-39096.htm).
- SimplePreflop: described as factoring in "postflop betting and position" when estimating realisation. Neither article gives a formula, a parameter, or a multiway treatment. I could not find the tool's own documentation. Mechanism is **[unverified]**.
- MonkerSolver preflop-only modes: nothing found. **[unverified]**
- Open-source: no repository found that pairs a preflop CFR with a realisation model. b-inary/poker-cfr is heads-up push/fold only; Gongsta/Poker-AI and guy477/serene solve preflop separately (search result summaries only). Source: [search results, GitHub](https://github.com/Gongsta/Poker-AI).

**Published realisation numbers (one source, PioSolver, 20bb BTN min-raise vs BB, hands that are profitable calls):** realisation = share of raw equity captured, from the [PokerNews table](https://www.pokernews.com/strategy/bb-defense-holdem-resources-vs-simple-preflop-holdem-38183.htm).

| Hand (BB, out of position) | Raw equity % | Realisation % |
|---|---|---|
| A9s | 57.3 | 113.4 |
| KJs | 54.0 | 102.8 |
| QJs | 49.7 | 101.1 |
| J9s | 43.2 | 94.6 |
| 76s | 39.2 | 91.1 |
| 32s | 34.5 | 90.7 |
| A8o | 53.4 | 90.9 |
| KJo | 51.5 | 87.0 |
| T2s | 35.1 | 83.1 |
| 98o | 36.2 | 80.4 |
| QTo | 45.5 | 79.9 |
| K8o | 44.8 | 67.0 |
| Q6o | 39.3 | 60.9 |
| K4o | 40.2 | 56.9 |
| Q5o | 38.1 | 56.4 |

The spread is about 56% to 113% in one spot; suitedness matters (32s 90.7% vs K4o 56.9% at similar raw equity). Break-even is about 17.6% equity times realisation; 72o would need over 60%. One position, one depth (20bb), one raise size: not a general table.

**Functional forms and generic numbers.** No published formula was found. A practitioner guide gives only directional ranges: in position about 100 to 110%, out of position about 75 to 90%, near 100% at about 15bb, "degrades sharply" multiway, with no solver data cited ([DeucesCracked, 2026](https://www.deucescracked.com/blog/poker-equity-realization-explained-guide)). The table above is the only measured set found. By-SPR, by-player-count and by-connectedness functional forms: none found.

**Error of the shortcut.** Without realisation, calling ranges become far too wide out of position (the 100% BB defence above), and offsuit hands with raw equity near 40 to 45% are over-valued, as the K8o/Q6o/K4o rows show. HRC's author-side recommendation: use it only for push/fold at 8bb and under, not for opens or BB defence ([PokerNews](https://www.pokernews.com/strategy/bb-defense-holdem-resources-vs-simple-preflop-holdem-38183.htm)). Corrections practitioners apply: a per-hand realisation multiplier (our plan), or an integrated postflop solve (new HRC).

## 2. Equilibrium-style frequencies, 6-max, 100bb

No source found that is both a verified solver output and stated as no-rake, no-ante.

| Source | Setting stated | UTG | MP/HJ | CO | BTN | SB |
|---|---|---|---|---|---|---|
| [pokerai.bet ranges](https://pokerai.bet/ranges) ("Deepsolver" preset, snapshot 2026-07-06) | 100bb; rake not restated; no ante mentioned | 18.3 | 22.8 | 30.1 | 43.8 | 42.8 |
| [QuintAce book 1](https://quintace-external.github.io/articles/ad-hoc/books/book-1/) VPIP column (may include limps) | 100bb, rake unstated | 17.2 | 22.9 | 28.1 | 43.3 | n/a |
| Search-result snippets, various charts **[unverified]** | mostly 2 to 2.5bb opens; some 5% rake | 14 to 20 | 19 to 25 | 25 to 31 | 40 to 45 | 35 to 50 (3bb raise) |

**Facing a raise.** The only clean figures are indirect: BB 3-bet 12.6% and BB total defence 51.8% vs a CO 2.5bb open at "0%/3% rake" in QuintAce book 3 ([link](https://quintace-external.github.io/articles/ad-hoc/books/book-3/)). Caution: that site is a generated "book" built on a single model checkpoint, and it reports identical 0% and 3% rows, which is suspicious. Treat it as indicative only. The pokerai.bet matrix (BB vs BTN 85 call / 29 3-bet) has unstated units and contradicts its own detail panel (14% 3-bet, 40% call, 46% fold for BB vs BTN), so I excluded it. Snippet-level claim, source not opened **[unverified]**: solver 3-bet about 4 to 5% vs early opens, 8 to 9% BTN vs CO, 12 to 16% from the blinds vs late steals. Fold-to-3-bet, 4-bet share, cold-call share: nothing reliable found.

**Rake and ante effect.** QuintAce book 3 (same caveat): moving from 3% to 5% rake barely moves open frequencies (CO 28.1 to 29.4%, UTG 17.2 to 17.5%, BTN unchanged) but cuts BB defence 51.8 to 43.9% (call 39.2 to 29.0%) and raises BB 3-bet 12.6 to 15.0%. A Cardplayer snippet claims a BB defence of about 29% with rake and no ante vs about 76% with a big-blind ante and no rake **[unverified, snippet only; the page I did open was 8-handed 40bb with full ante]** ([Cardplayer](https://www.cardplayer.com/?p=1039719)). Direction, then: rake tightens defence far more than opens; ante does the opposite. Our no-rake, no-ante game should sit on the loose side for defence and moderate for opens relative to typical charts.

## 3. Method and convergence for multi-player preflop trees

- **Variant.** Pluribus: external-sampling MCCFR with linear discounting early; round-1 strategy kept as the average, later rounds as snapshots, because "there is no theoretical benefit to using the average strategy" in six-player ([Pluribus supplement](https://noambrown.com/papers/19-Science-Superhuman_Supp.pdf), checked in the downloaded text). Round 1 abstraction is lossless over 169 hand classes (the same 169 we use); raise sizes were hand-picked pot fractions, 1 to 14 per decision ([same, via our earlier note](solving_and_search_literature.md)). A preflop-only tree is small enough for full-traversal CFR+/DCFR. **[inference]**
- **Iteration counts for preflop-only multi-way trees:** none found. MonkerSolver and forum figures not reachable.
- **Multi-way calls.** Pluribus-style: all players are modelled, value of reaching a flop comes from the abstract postflop game. Tools without that need a leaf value per multiway pot; none documented one. A 2025 preprint evaluates k = 3 to 6 with CFR/MCCFR but scores against a heuristic "multiway GTO proxy" and a heuristic multiway NashConv, because convergence is unproven for k >= 3 ([arXiv 2509.23747](https://arxiv.org/abs/2509.23747), read in text).
- **Non-uniqueness.** With more than two players, equilibria are not unique and CFR is not guaranteed to reach one (Pluribus paper above). The closest solved example: three-player jam/fold tournament. Ganzfried and Sandholm (IJCAI 2009) found fictitious play converged in every iteration of every run, yet showed an earlier algorithm could converge to a non-equilibrium; they added an ex post check measuring each player's best deviation gain, finding at most 0.5% of the entry fee. They had to supply a Nash selection function for the stochastic game ([paper](https://www.ijcai.org/Proceedings/09/Papers/034.pdf), read in text). Take-away: ship an explicit deviation-gain check, not just "it converged".

## 4. Data-biased response (DBR) and restricted Nash response (RNR)

Source: Johanson and Bowling, AISTATS 2009, "Data Biased Robust Counter Strategies" ([PMLR](https://proceedings.mlr.press/v5/johanson09a.html), full text read). Setup: the opponent is restricted, at each information set I, to play the model with probability Pconf(I) and free otherwise.
- **RNR** uses one global p (and a default model policy where the opponent was unobserved). Three failures shown: overfit to the model, worse than plain Nash with too few observations, and needs observations taken against a similar opponent.
- **DBR** sets Pconf per information set from the observation count n_I, with n_I = 0 giving 0 (worst-case opponent there, so no default policy). Pmax caps trust. Four forms tested: 1-Step (0 if unobserved, else Pmax); 10-Step (0 if n_I < 10); 0-10 Linear (n_I x Pmax / 10 up to 10); s-Curve Pmax x n_I/(s + n_I) with s = 1. Pmax grid in the experiments: 0, 0.5, 0.7, 0.8, 0.9, 0.93, 0.97, 0.99, 1; 1 million observed games.
- **What went wrong.** 1-Step still overfit (so the default policy was not the only flaw); 10-Step, 0-10 Linear and s-Curve (s = 1) did not overfit even at Pmax = 1. With 100 or 1,000 observations, 0-10 Linear stayed useful where RNR did worse than Nash. Self-play data still produced useful counter-strategies, though less effective than data against a similar opponent. Evaluated only in two-player limit hold'em.
- **Later work.** MCRNR (Ponsen, Lanctot, de Jong, JAIR 2011) scaled RNR to full-size poker with MCCFR but used a **fixed p = 0.75** (not data-adaptive) and a decision-tree opponent model on sparse data ([arXiv 1401.4591](https://arxiv.org/abs/1401.4591), text read). Multiplayer DBR: not found.

## 5. Shove-or-fold with more than two players

Found nothing usable. Search returned heads-up Nash charts (Miltersen and Sorensen, AAMAS 2007, heads-up only; [paper](https://www.itu.dk/~trbj/papers/poker.pdf)) and nine-handed advice with ante ([DeucesCracked](https://www.deucescracked.com/blog/push-or-fold-master-short-stack-tournament-poker-2026)); no 3-to-6-player ICM-free no-ante chart with numbers. Three-player jam/fold ranges exist in Ganzfried and Sandholm but include tournament payoffs (ICM-based), so they do not match chip-EV. Over-call and multiple-equilibrium pitfalls: only the general statements in Section 3.

## What this changes for our design

- Do not use one realisation constant. The only measured set spans about 56% to 113% in a single spot; give realisation a per-hand table by (position in/out, suited, connected, high-card gap), then check it against a small postflop self-play sample from our own bot.
- Allow factors above 1.0 (A9s is 113%) and make the table depend on the stack-to-pot ratio and on the number of players left; set a separate (lower) factor for out-of-position multiway pots, since "degrades sharply" is the only published statement.
- Build an ex post deviation check (best unilateral gain per seat and decision) into every solve, following Ganzfried and Sandholm, and report it with each table; do not rely on regret convergence for six players. Also run several seeds and compare range shapes to see non-uniqueness.
- For the data-biased stage, use a per-decision trust that grows with that decision's own count (0-10 Linear or s-Curve with s = 1), zero when unobserved, and a global Pmax below 1; avoid a single fixed p (the RNR/MCRNR weakness).
- For checking tables, expect no-rake, no-ante defence to be wider than typical charts (rake mostly cuts BB defence, per the weak source), and fall back to our own deviation check and an HRC or SimplePreflop run for the 5 to 15bb tables, since no published multiway chart was found.

## Not found; suggested follow-ups
- Official SimplePreflop and MonkerSolver manuals; MonkerSolver iteration guidance.
- A solver-verified no-rake, no-ante 6-max preflop table (GTO Wizard or a free-licence equivalent).
- Ganzfried and Sandholm AAMAS 2008 and the Ganzfried thesis for multiple-equilibria detail in the 3-player jam/fold game.
