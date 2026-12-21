# R2: Getting the most out of action-only observation

Read status key: PRIMARY = I read the source text. SECONDARY = a fetch summary or search snippet. Fetches of the Alberta PDFs (Schauenberg thesis, Loki ICAI00) hit redirect loops, and arXiv 1809.07893 came back as raw PDF bytes. So every Alberta item below is SECONDARY or ABSTRACT only. Nothing here is a PRIMARY read except the two web pages in Q1.

Already in `opponent_modelling_and_exploitation.md` and not repeated: Bayes' Bluff, RNR/DBR, CS-RNR, de-censoring, HUD rule-of-thumb sample sizes (20/50/100), Nash-centred priors.

## Q1. Statistics

**F1. Per-statistic minimum samples.** https://www.blackrain79.com/2017/11/poker-hud-stat-sample-size.html (PRIMARY, via fetch tool). VPIP and PFR 20 hands; AF, 3-bet, fold to 3-bet, fold to steal, flop c-bet and fold to flop c-bet 100 hands; fold to 4-bet 500; turn c-bet 300; river c-bet and fold to river c-bet 1,000. His working rule is at least 5 opportunities to look and 10 to be sure. Use: set the activation gate on opportunity counts, not hands. Kill test: simulate our own stat estimator on `field_priors.npz` bots and see whether a gate of 10 opportunities beats 20 on paired chips. These are forum numbers, not derived.

**F2. Frequencies and typical values.** https://www.pokerstrategy.com/strategy/bss/evaluion-exploition-stats/ (PRIMARY, via fetch tool). Fold to 3-bet commonly 55-65% (range 40-80); steal attempt 30-50%; blind fold to steal 70-90%; flop c-bet 55-70%; WTSD 22-28%, roughly 5 showdowns per 100 hands at 20% VPIP; flop AF 3.5-5. Use: human-population priors for the stats that `field_priors.npz` lacks. Our field folds to 3-bets 87%, far above the human 55-65%. So never use human priors without checking against the real field. Kill test: compare these against the Season 1 field's measured values. Any gap above 10 points means discard.

**F3. Empirical-Bayes shrinkage.** Standard method; no poker source found. Posterior mean = (k + n0*p0)/(n + n0), with n0 = p0(1-p0)/tau^2 - 1, where tau is the between-bot standard deviation. Fold to 3-bet: p0 = 0.87, tau = 0.10 gives n0 about 10. VPIP: p0 = 0.25, tau = 0.08 (guess) gives n0 about 28. Use: compute tau per statistic from the 74 bots in `field_priors.npz`, not by guessing. Kill test: replay logged Season 1 matches and compare shrunk against raw estimates by log-loss on the next 100 hands.

**F4. Information from showdown selection.** https://arxiv.org/pdf/2508.17671 (Ganzfried, consistent opponent modelling; ABSTRACT and SECONDARY). Folded hands reveal nothing, and showdown hands are a biased sample. Use: any statistic computed on showdown hands only (W$SD, "bluffs seen") needs the selection model in the v1 below. Kill test: on synthetic bots with known bluff rates, check whether naive showdown frequency is biased.

### Statistic value table

Assumptions (mine, GUESS-grade): per-opponent counts for a 6-max table with field VPIP 25, PFR 14, fold to 3-bet 87. Opens per 100 hands about 14 per seat. The value column is chips per 100 hands with bb = 100 chips, and the uncertainty is wide, probably a factor of 3 either way.

| Statistic | Opps per 100 hands (per opponent) | Needed before use | Decision it drives | Value, chips/100 hands |
|---|---|---|---|---|
| VPIP | 100 | 30-50 hands (SE 0.06-0.08) | Segment opponents; widen or narrow our calls | 50-100 (enabler) |
| PFR | 100 | 30-50 | Open-range width; how often 3-bet bluffs meet strength | 50-100 (enabler) |
| 3-bet | about 20 (events about 1) | 40 opps, so pool | Whether to call or fold our opens vs their re-raise | 50 |
| Fold to 3-bet | about 1.1 (pooled over 5 opps about 5) | 10-15 pooled, 20 per opponent (about 1,800 hands) | Light 3-bet frequency | **about 180 (see 1)** |
| Fold to steal | about 11 | 15 (about 140 hands) | Steal range from CO/BTN/SB | **about 290 (see 2)** |
| C-bet flop / turn / river | 6 / 3 / 1.5 | 10 each, so about 170 hands (flop); turn and river pool | Whether to call or raise their c-bet | 40 |
| Fold to c-bet flop | about 2 (pooled about 10) | 10 pooled | Bluff c-bet frequency | **about 100 (see 3)** |
| Check-raise | about 5 (events 0.4) | too sparse | Fold our bets | under 20 |
| WTSD | about 15 saw flop, 4 showdowns | 15 showdowns, about 400 hands | Calling-down width | 30 |
| W$SD | about 4 | 30 showdowns, about 750 hands | Whether showdowns are strong | 20 |
| AF (postflop) | about 25 actions | 50 actions, about 200 hands | Fold or call to bets | 60 |

**Arithmetic for the top three** (stakes: open 2.5bb, 3-bet to 9bb, pot after open 4bb with blinds):

1. **Fold to 3-bet.** EV(f) = 4f - 9(1-f) = 13f - 9 in bb, with a flat loss when called. This gives break-even f = 69%. At f = 0.87, EV is +2.3bb. Knowing helps only if opponents differ. Suppose 80% fold 0.90 (+2.7) and 20% fold 0.60 (-1.2). A prior-only policy bluffs everyone: 0.8*2.7 - 0.2*1.2 = 1.92. A policy that knows each opponent's rate bluffs only the 0.90 group: 2.16. Gain 0.24bb per attempt. Attempts: we face about 25 opens per 100 hands and 3-bet-bluff 30% of them, so 7.5. Value = 0.24 * 7.5 = 1.8bb = 180 chips. Of this, 1.92 * 7.5 = 14bb is the value of the policy itself, which is an upper bound. Calls lose less than 9 and some calls win.
2. **Fold to steal.** A steal with any two cards: 2.5bb risked, 1.5bb won if both blinds fold. If both fold with p, EV = 1.5p - 1.5(1-p) after a crude loss of 1.5 when called, which gives 3p - 1.5. Baseline p = 0.64 gives +0.42bb. Knowing both blinds fold 0.90 gives +1.2bb. The delta is 0.8bb, in about 30% of 30 attempts per 100 hands, on the 40% of hands we would otherwise fold: 0.8 * 0.3 * 30 * 0.4 = 2.9bb = 290 chips.
3. **Fold to flop c-bet.** Pot 6bb, bet 3bb: EV = 9f - 3, break-even f = 33%. Our c-bet spots are about 5 per 100 hands. Against stations (f = 0.30, about 25% of opponents) a blind bluff loses 0.3bb. Against folders (f = 0.80) it gains 4.2bb. Knowing which is which is worth about 0.25 * 0.3 + extra bluffs against folders about 0.5bb per spot, so roughly 1bb/100 hands = 100 chips.

## Q2. Hidden cards

**F5. Weight tables (Loki).** https://www.cs.ualberta.ca/~games/poker/publications/AAAI98.pdf and ICAI00.pdf (SECONDARY, search snippet). For each opponent, keep a weight in [0,1] on each of the 1,326 hole-card combinations. After each action, reweight by the probability that a model of that opponent takes that action with that hand. Use: our range tracker should be this plus a per-bot action model, with the action model learned from showdowns. Kill test: against a synthetic threshold bot with a known cutoff, check whether the weight table puts mass on the right percentile band.

**F6. Observing no cards.** https://webdocs.cs.ualberta.ca/~games/poker/publications/schauenberg.msc.pdf (thesis; SECONDARY, table of contents only). Covers instance-based learning and showdown estimation. Not read. Do not cite beyond "exists".

**F7. Partially observed learning with showdown-frequency constraints.** https://arxiv.org/pdf/1809.07893 (ABSTRACT only; fetch failed). Opponent modelling from partially observed games, using constraints on how often the opponent reaches showdown. Use: treat WTSD as a constraint on the posterior, not as a feature. Kill test: no verification that this is EM; check the paper before relying on it.

**F8. Clustering of action logs with EM.** https://arxiv.org/pdf/1301.5943 (Teofilo and Reis; ABSTRACT and SECONDARY). Clusters players by action statistics with an EM-family algorithm. No hidden-card model. Use: cluster opponents by action features, as `field_priors` already does.

**F9. Hole-card prediction from actions.** https://greglank.github.io/ai (blog; SECONDARY, informal). A random forest trained to predict hole cards from actions on database hands found a player who played 7-2o. Use: only a proof that action sequences leak hand class. Needs labelled cards, which we do not have.

**Not found:** no source gave a published EM or marginalisation method that fits an opponent's hidden-card policy from outcomes only, and I found nothing that derives bluff and value rules from a hand's percentile within a range (Janda, or Chen and Ankenman Ch. 11 "One Side of the Street"; search returned only a table of contents and 2003 newsgroup posts, so SECONDARY at best). The indifference arithmetic in the table above (break-even fold frequency = risk/(risk+reward)) is the elementary version of that theory.

### Showdown-outcome inference v1 (about 230 words)

**Goal.** Estimate b_s, the share of an opponent's bets on street s that are bluffs.

**Data.** Include only hands where we called that opponent's bet on street s heads-up, so our hand H and the board are known. The outcome W or L comes from the stack change of our seat at the end of the hand, matched by `hand_num`. Skip multiway pots and ties.

**Model.** The opponent's bet is a bluff with probability b_s. A bluff hand is drawn from the part of their range weaker than the median; a value hand from the top. Compute with eval7 by Monte Carlo, with the board fixed and our hand H:
- q_B(H) = P(H beats a bluff hand)
- q_V(H) = P(H beats a value hand)

Then P(W | H) = b*q_B + (1-b)*q_V.

**Update.** Keep a grid of b on [0,1] with a Beta prior from the field (use `field_priors` if it carries a bluff proxy, otherwise Beta(2,6)). After each observation multiply by P(W|H,b) or 1 - P(W|H,b) and renormalise.

**Weighting.** Skip observations where |q_B - q_V| < 0.2, since they cannot separate the hypotheses.

**Selection.** Our decision to call depends on H, but H enters the likelihood, so conditioning on it removes that bias. The remaining bias is that bluffs that make us fold are never seen. Report b as a bluff rate among bets we call. Fold-outs add nothing.

**Use.** Call down wider when posterior mean of b above break-even b* = bet/(pot + 2*bet). Kill test: on a synthetic bot with known b, the posterior must converge within about 30 observations.

## Q3. Exploiting bots

**F10. Bot detection by sizing entropy and timing.** https://dev.to/pokerhackorg/ggpoker-bot-detection-algorithms-in-2026-how-ai-flags-accounts-4k8p (SECONDARY; low reliability, an unattributed blog). Claims detectors use the entropy of bet sizing, timing distribution and multi-tabling, and that no single signal is proof. Use: the same entropy is a cheap discrete-size detector. Few distinct sizes means a threshold bot with size-to-strength buckets. Kill test: compute size entropy per `bot_id` on Season 1 logs and check that low entropy predicts known threshold bots.

**F11. Bot rings.** https://www.pokertube.com/article/bot-and-cheat-detection and https://www.vip-grinders.com/massive-bot-farm-online-poker-sites/ (SECONDARY, press accounts). A 2015 PLO bot ring on PokerStars took a reputed $1.5 million; sites say accounts were closed but give no method. No usable numbers. Use: none beyond context.

**F12. Exploiting rule-based or threshold bots.** No source. The Auckland dissertation (https://www.cs.auckland.ac.nz/research/gameai/dissertations/Norris_BSc_12.pdf; SECONDARY) says modelling exploits weak players but is itself exploitable. https://arxiv.org/pdf/2212.06027 notes random probing costs more than it earns (SECONDARY).

**Not found:** any published reverse-engineering of a poker bot from observed actions.

## Top 5 by expected value

1. Pooled fold-to-3-bet and fold-to-re-raise, shrunk toward the field prior (about 180 chips/100 hands; large part is the policy, not the knowing).
2. Fold-to-steal per opponent from our own steals (about 290 by my arithmetic, the highest count of opportunities).
3. Fold-to-flop-c-bet pooled (about 100).
4. Empirical-Bayes shrinkage with tau from `field_priors.npz` (an enabler for 1 to 3; costs nothing at runtime).
5. Showdown-outcome bluff posterior v1 (value unknown; kill test is cheap).

## Ideas of my own that are in no source (speculation)

- **Hand boundaries from stacks.** Reconstruct showdowns and pot winners from stack deltas at hand boundaries, with side-pot handling, as the only hand-result source in action-only mode.
- **Size-bucket test for threshold bots.** If a bot's bet sizes are drawn from a small set, test whether size is a deterministic function of the outcome of showdowns against us. A perfect mapping means its range per size is learnable from about 10 showdowns per bucket.
- **Cross-match `bot_id` priors.** If `bot_id` is stable across matches (unknown, see lead brief), carry the posterior; otherwise detect repeats by sizing signature.
- **Sequential probability ratio test across archetype library.** Replace thresholds on single stats by a log-likelihood ratio on actions given state; stop at a stated error rate.
- **Cheap probes.** Pick the probe with the largest expected information per chip lost, such as a min-raise that tests fold to 3-bet at low cost, and log it as a probe so its cost shows in EXPERIMENTS.md.
