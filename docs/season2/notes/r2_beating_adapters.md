# R2: Beating opponents that model and adapt to us

Scope: only what is not already in `research.md` and `opponent_modelling_and_exploitation.md`. Those cover Deng-Schneider-Sivan and Braverman, the two-phase "timed image switch" as speculation, and the Bayes' Bluff, DBR and RNR safe-exploitation line. Not repeated here.

Reading status is stated per item. Several primary sources would not load (Egnor's page, the Kaggle Santa and RPS winner write-ups), so those items are second-hand and marked.

## Findings

### 1. Image seeding has a measured cost, and the model does get rewritten
- Source: https://arxiv.org/abs/2612.08993 (Wang et al., "When Not to Exploit", LLM poker agents). **Read primary**, text extracted from the PDF by hand, so figures are decoded from a rough extraction.
- Mechanism: the "hero" bluffs conspicuously for 70 hands to seed a loose-aggressive persona, then stops bluffing and only upsizes value raises. The adversary was a strong LLM exploiter with a profile memory. The opponent's profile did flip to "maniac-coward", and its aggression factor ended at about half the control value.
- Cost: first 70 hands, paired difference -1365 bb/100 (CI -3306 to -302). After the switch it was +554 (hands 70-104) and +341 later, but the pooled 200-hand result was -219 [-1378, 683]. The harvest did not repay the seeding in 200 hands. A passive camouflage layer (randomised bet sizes) corrupted the opponent's size model at no measurable cost.
- Use: (a) seed only with features that cost nothing, such as sizing noise and folds of hands we would fold anyway. (b) Never seed by bluffing. (c) Plan on a 400-1,600-hand horizon, where the harvest is longer than their 200.
- Cheapest kill: against our own counter-bot in the harness, run seed-then-switch against a no-seeding control on identical decks. If paired EV over 400 hands is not above zero, drop active seeding and keep only free camouflage. Caveat: their villain is an LLM reading narratives, not a threshold counter, so transfer is unproven.

### 2. Iocaine Powder: one predictor, six meta-levels, chosen by decayed score
- Sources: https://www.greaterwrong.com/posts/AGZD62scqRaoM6p4n/rock-paper-scissors-is-not-solved-in-practice (**read, secondary**); Egnor, ICGA Journal 23 (2000), not opened. Search summaries only for the 1999 result.
- Mechanism: take any predictor P. Level 0 counters P's prediction. Level 1 assumes the opponent expects level 0, level 2 assumes it expects level 1. Because RPS is cyclic, three rotations plus a reflection ("it is predicting me") give six variants per predictor. A meta-layer plays the variant with the best recent score, with recency weighting and variable horizons.
- Use: P = "run the opponent's own counter rules on our visible actions" (the Mirror). Level 0 means the opponent is static: exploit its stats. Level 1 means the opponent reacts to its model of us: choose the image that makes its counter fire, then punish. Level 2 means the opponent reacts to our reaction (it reverts, or targets us): fall back to the balanced core. Poker has no cycle, so the levels must be coded by hand as three separate policies.
- Cheapest kill: build three synthetic opponents (static, one-step counter, counter-with-revert). If the level selector cannot name the right level within 150 hands at over 80% accuracy, the selector is useless.

### 3. Selector-of-selectors with decay and a random floor (Kaggle RPS 2020-21)
- Source: https://github.com/0Zeta/RockPaperScissors (**read, primary for a 37th-place entry**). I did not find a top-3 write-up.
- Mechanism: every policy keeps a decayed score. The top three are blended 0.7/0.2/0.1. Several selectors run at different decay rates and drop probabilities, and a Dirichlet-weighted argmax picks among them. If nothing is decisive, or our own moves look predictable, the bot plays uniformly random. Lessons: simpler stacks beat complex ones, an online LSTM won locally and lost on the leaderboard, and a few matches against random bots sank scores.
- Use: the decay rate that wins is itself a memory-length estimate (see Design). Our "random floor" is a fall back to the balanced core when no model beats a baseline log-likelihood.
- Cheapest kill: replace the multi-decay selector with one fixed decay. If paired results are the same within CI, delete the selector.

### 4. Stackelberg image choice using the opponent's counter as the response function
- Sources: Deng et al. https://arxiv.org/pdf/1909.13861 and Brown et al. https://arxiv.org/abs/2305.19496 ("Is Learning in Games Good for the Learners?", **abstract only**). The latter says a no-swap-regret learner can be beaten by an unconstrained player in games without pure equilibria, and that mean-based learners yield less than the best case for some games.
- Mechanism (our adaptation, not in the paper): we cannot play the full Stackelberg game, but a counter-bot is a known function from stats to action. Search a grid of image vectors s (fold-to-3bet, c-bet frequency, size signature). For each s compute the opponent's predicted reaction a(s), then our best-response EV against a(s), minus the cost of displaying s. Show the argmax.
- Use: this makes the Mirror's "cheap false image" a computed choice.
- Cheapest kill: run it against a counter-bot whose rule we know. If the computed image beats a hand-picked "look tight" image by under 20 bb/100 over 400 hands, the grid search is overkill.
- Limit: in zero-sum games the leader gains nothing beyond the minimax value against a rational learner (Deng). All gain here comes from the counter being a bad best-response, not from learning theory.

### 5. Extortion and compliance (Press-Dyson, Hilbe et al.)
- Sources: https://ar5iv.labs.arxiv.org/html/1212.1067 and https://pmc.ncbi.nlm.nih.gov/articles/PMC3815207 (**search summary only**); M-FOS https://arxiv.org/abs/2205.01447 (**abstract-level**). Axelrod-library handshake study https://ar5iv.labs.arxiv.org/html/1707.06920 (**read**): ZD strategies were weak in large populations, and handshake strategies (TF1, TF2, CS) are strong resistors.
- Mechanism: a ZD player forces a linear payoff relation, and an adaptive opponent that improves payoff is pushed into a lopsided deal. M-FOS learned extortion against naive learners by treating each episode as one meta-step.
- Use: little directly, since poker is zero-sum between pairs. Real lesson: against an adapter, the stable outcome is the one it settles into. We want a setting where its settled counter is wrong. The handshake lesson is about opening probes to identify who is on the other side, which we use only as a fingerprint (Design).
- Cheapest kill: none worth running. Deprioritise.

### 6. Targeting detection from the action log (no source; derived from the contest spec)
- Fact check: the log holds 200 actions across the whole table. A counter reading only that window has at most ~30 observations per opponent, about 15-25 hands of memory unless it keeps module-global counters. Test for the second case by checking whether a reaction persists after the log has fully rolled over.
- Use: an adapter conditions on the target, a static bot does not. Compare an opponent's stat towards us with the same stat towards others. A gap that appears after our stat moved is a targeting signature.
- Cheapest kill: plant one adapter in a six-bot table and measure false positives on static bots across 100 seeds. If it flags over 5% of static bots, the test is noise.

## Mirror controller v1 (about 330 words)

**Levels tracked per opponent**: L0 static (stats do not depend on us), L1 reactive (a counter reads our visible stats, possibly with a lag), L2 reverting or targeting (it undoes its adaptation after we exploit, or acts differently towards us than others).

**Deciding the level.** Keep a running predictive log-likelihood of each opponent's actions under three models: its own long-run mean (L0), our Mirror run on its probable counter rule with our displayed stats (L1), and L1 plus a revert after our first exploit (L2). Decay the scores. The leader wins only if it beats the runner-up by a margin fixed before the run. Otherwise default to L0 and the balanced core.

**Is it an adapter at all.** Run placebo-controlled probes: move a stat the counters read (fold-to-3bet) and one they plausibly don't (a rarely-used sizing). Call it an adapter only if its response lags the first, not the second, and the response persists. Never probe while a probe is active.

**Memory length.** Step-response: change one stat abruptly, then record how many of our opportunities elapse before its reaction. Run two or more decay constants in parallel and use the one with best predictive score (finding 3). An upper bound comes from the 200-action log. If the reaction survives log rollover, treat it as a persistent accumulator.

**Switching image.** Pick the image by the grid search in finding 4. Display at the minimum effective dose: just beyond the counter's threshold plus a margin, since counters have no hysteresis. Pay only with free actions (folds of hands we would fold, sizing noise). Switch to the exploit once its reaction is confirmed in two consecutive windows, and again when its reaction reverses.

**Not being baited.** Cap the exploit weight at what current data supports (DBR). Treat any stat that moved within our last window as untrusted for exploit. Keep a self-exploitability monitor: if our realised EV against an opponent drops while our image is stable, shadow its counter on us, and fall back to the balanced core with randomised sizes. Pre-register the stopping rule: leave L1 after a loss of 3 bb/100-equivalent beyond the paired baseline.

## Top 5 by expected value
1. **Free camouflage plus minimum-effective-dose imaging** (findings 1 and 6): zero measured cost, direct test in the harness.
2. **Level selector with decayed log-likelihood** (findings 2 and 3): needed to know when not to exploit at all.
3. **Computed image choice via the counter's response function** (finding 4): turns the Mirror into an optimisation.
4. **Targeting test from the log** (finding 6): cheap, and it gives the decision "is this an adapter".
5. **Seed-then-switch only if the harness shows a positive paired result over 400 hands** (finding 1): high variance, paper shows a loss at 200.

## Ideas of my own (speculation, in no source)
- **Broadcast**: every counter-bot reads the same log, so one image shift is seen by all adapters at once. Choose an image whose side-effects on non-adapters are zero.
- **Threshold probing**: counters have fixed thresholds on a stat, so a staircase of fold-to-3bet displays (say 40%, 50%, 60%) locates the threshold from the one hand where its behaviour flips, in about 10-15 opportunities.
- **Persona stacking against a revert**: expose a slow drift rather than a jump, so a revert-detector with a window threshold never fires.
- **Self-play exposure audit**: run our own Mirror on our own bot offline to quantify what an adapter can learn about us, then close the cheapest leak.
- **Prior from the pool**: since most opponents are LLM-written, many counters will share thresholds such as 40% or 50%. The grid search can start there.

## Not found
- Top-3 write-ups for Kaggle RPS 2020-21 and Santa 2020. nagiss placed first (leaderboard page) but I could not read the solution. Treat Santa 2020 as a lead, not a finding.
- Any formal poker treatment of baiting an adaptive bot beyond finding 1.
- Any paper that infers a learner's memory length from play. Closest: Kleiman-Weiner et al. non-parametric Bayesian strategy inference (https://faculty.washington.edu/maxkw/publication/kleiman-2018-non/kleiman-2018-non.pdf, not opened).
