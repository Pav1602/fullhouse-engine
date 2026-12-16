# R2: identifying agent types from actions alone

Scope: only what is not in `opponent_modelling_and_exploitation.md` or `lead-brief.md` s3. Read depth is stated per finding. ar5iv pages were machine-summarised, so numbers are "as summarised"; PDFs could not be text-extracted.

## Findings

**F1. Albrecht & Stone, "Reasoning about hypothetical agent behaviours and their parameters" (AAMAS 2017).** https://arxiv.org/abs/1906.11064 . Read: ar5iv full text, machine-summarised.
- Mechanism: belief over a finite set of types, plus a point estimate of each type's continuous parameters; after each action, type beliefs update by the likelihood under that type's current parameters. Only ONE type's parameters are updated per step, chosen by a UCB1 bandit rewarded by how much that estimate moved. Parameter estimators: approximate gradient ascent, approximate Bayesian updating (polynomial likelihood), or global optimisation of the full-history likelihood.
- Observations: 100-150 steps per episode (foraging). Single-type update matched all-type update at about 1/4 of the compute; bandit selection beat posterior-sampling selection; approximate Bayesian updating cost about 0.05 s per update. Belief on the true type at the end was only 0.40-0.57 (vs 0.975 with correct parameters), so fitted types do not identify cleanly.
- Map: type = (library bot, its thresholds). Per seat, per hand, update the thresholds of one type. Cost fits 2 s easily.
- Cheapest kill test: generate 200 matches from known library bots with randomised thresholds; if the true type's posterior is below 0.8 after 400 hands in more than 30% of cases, drop continuous parameters for library types and keep them only in the fallback.

**F2. Albrecht & Ramamoorthy, "Are you doing what I think you are doing?" (UAI 2015).** https://arxiv.org/abs/1907.01912 . Read: ar5iv full text, machine-summarised.
- Mechanism: frequentist test of one hypothesised behaviour. User-defined bounded score functions (for example action frequency, a likelihood score) are computed for the observed actions and for N sampled actions from the hypothesis in the same situations; the averaged difference is the statistic; N=50 sampled sequences fit a skew-normal null; reject at alpha 0.01.
- Observations: accuracy near 100% on random behaviours as the number of actions grew to 20; cost under 10 ms per update. Limits: assumes the hypothesis is deterministic given our history, is passive, and cannot test parts of a behaviour never exercised; one frequency score alone failed, combining scores fixed it.
- Map: this is the "none of my types fits" test. Hidden cards make the hypothesis stochastic, so the sampled comparison must draw hole cards too.
- Kill test: feed it an opponent that is a 70/30 mixture of two library types per hand; if it never rejects either single type within 800 hands, it cannot catch within-match mixing.

**F3. BPR (Rosman, Hawasly, Ramamoorthy, Machine Learning 2016).** https://arxiv.org/abs/1505.00284 . Read: ar5iv, summarised.
- Mechanism: offline, for each (type, policy) pair, learn a performance model and a signal model; online, run a policy, observe a signal (episodic return, instantaneous reward, or state-action tuples), multiply belief by the signal likelihood. Next policy chosen by expected improvement, knowledge gradient or belief entropy.
- Observations: golf, 3 shots; surveillance with 68 types, about 15 episodes for belief-entropy, knowledge-gradient and belief sampling, expected improvement fastest; epsilon-greedy and probability of improvement had not converged by 50. Richer signals (state-action-state) gave lowest regret.
- Map: our signal is the opponent's action, not our return, which is the richer signal and removes the noisy-payoff problem. Return-only signals are useless at 400 hands because poker variance swamps them (use only for the "is exploitation working" check).
- Kill test: replace opponent action signals with our chip delta per hand; show posterior still concentrates by 400 hands. Expectation: it will not. That confirms action signals.

**F4. Bayes-ToMoP / BPR+ (Yang et al., IJCAI 2019).** https://arxiv.org/abs/1809.04240 . Read: ar5iv, summarised.
- Mechanism: belief over a known strategy library from the agent's own reward; unseen policies detected when the windowed win-rate against the best-response falls below a threshold delta (0.7 in their soccer game); on detection learn a new response and add it to the library. Longer memory window improves detection accuracy but delays it.
- Observations: opponent switches at about episode 200 in a repeated game; 1,000 runs averaged. No poker.
- Map: confirms a win-rate misfit alarm is slow; use likelihood misfit (F2), not reward.
- Kill test: a threshold bot that changes thresholds at hand 200 of 400; if reward-window detection fires after hand 300, it is too late.

**F5. Bayesian online change-point detection (Adams & MacKay 2007).** https://arxiv.org/abs/0710.3742 . Read: abstract and search summary only.
- Mechanism: posterior over run length r (hands since the last change); each step r grows by 1 or resets to 0 with hazard H; each run length carries a conjugate predictive model; prune small masses.
- Observations: not stated in what I read.
- Map: one BOCPD per (seat, action class), Beta-Bernoulli predictive, hazard 1/300 hands. Run length cost is O(pruned) per update.
- Kill test: simulate type switches at random hands; measure detection delay and false alarms per 1,000 hands against a plain two-window comparison. If BOCPD does not beat two windows on delay at equal false alarms, use the windows.

**F6. DriftER (Hernandez-Leal et al., AAMAS journal 2017) and survey.** https://arxiv.org/abs/1707.09183 ; https://ir.cwi.nl/pub/25044 . Read: secondary (search summaries). DriftER learns an opponent model, tracks its prediction error, and relearns when error departs from its learned level; it assumes the opponent is stationary for a stretch while learning. Map: same as F5 with a prediction-error statistic; our fixed-share posterior (below) is the equivalent.

**F7. PLASTIC (Barrett & Stone, AAAI 2015).** https://www.cs.utexas.edu/~pstone/Papers/bib2html/b2hd-AAAI15-Barrett.html . Read: abstract and secondary account only. Bayesian model selection over a library of teammate models; assumes the true teammate is in or near the library. No observation counts found. Same loop as F3; the library-coverage assumption is where it fails, which F2 addresses.

**F8. Poker with hidden cards: EM over unrevealed hands.** Groningen thesis (van der Kleij 2010), https://www.ai.rug.nl/~mwiering/Tom_van_der_Kleij_Thesis.pdf . Read: table of contents only; the abstract (search summary) claims EM refines beliefs about never-shown cards and that over 90% of hands in its data have no showdown. Also player clustering from individual moves with EM, https://arxiv.org/pdf/1301.5943 (abstract only). Map: we never see showdown cards at all, so only the card-marginal model below applies; the EM here would fit per-cluster action-given-hand-bucket tables from our pooled log. Kill test: simulate threshold bots, run EM on 1,000 hands, check the recovered fold threshold against truth; if the error exceeds 10 percentile points of hand strength, the hidden-card fit is not worth the time.

**F9. Kaggle rock-paper-scissors, stacked selectors.** https://github.com/0Zeta/RockPaperScissors . Read: README, summarised. Predictors are scored by decayed win margin at several decay rates; a meta-selector weights them; random play is the fallback when edge is low. Map: decayed scores at several time scales plus a safe fallback, which is the shape of our switch handling.

**F10. Contests (secondary only).** StarCraft: MegaBot picked a portfolio member from the opponent's bot name and still did not win, because no portfolio member beat the strongest bots (Tavares et al., https://ojs.aaai.org/index.php/AIIDE/article/view/12857, abstract). Lesson: identification does not create strength; the response must exist. ANAC: frequency counting models often beat Bayesian ones in outcome though Bayesian are more accurate (TU Delft, https://research.tudelft.nl/en/publications/rethinking-frequency-opponent-modeling-in-automated-negotiation, abstract). Lesson: keep the fallback a simple frequency table.

**Not found:** no poker source on hierarchical shrinkage across seats, or on hands-to-identify in 6-max.

## Identifier v1

**Hypothesis space.** (1) Library types L1..Lk, each an offline-simulated bot family with a card-marginalised table f_k(a | ctx), where ctx = street x position class (opener, caller, blind) x facing (none, small bet, pot-size bet, raise) x prior-line summary. About 40 contexts. (2) Clones: seats sharing one posterior (pooled likelihood) whenever their pairwise type posteriors agree and the table shows a single type; start with "one type for the table" as the prior and split a seat off only when its own misfit fires. (3) Parametric fallback: per seat, per context, Dirichlet(prior = pooled table) counts, shrunk toward the table-level mean (population, table, seat).

**Likelihood with hidden cards.** Do not model cards online. Offline, simulate each library type against our own bot family for many hands and store the marginal action frequency per context (cards integrated out by simulation). Online, P(a | ctx, k) = f_k(a | ctx), floored at 0.02 so one surprise cannot zero a type. Our own bet size is part of ctx, so our actions matter only through ctx.

**Update.** log w_k += clip(log f_k(a|ctx), -3, 0). Fixed-share mixing: after each hand w_k = (1-a) w_k + a/K with a = 1/300 so any type can regain mass. Seat posteriors multiplied across clone-linked seats.

**"None fits" test.** Per seat, every 25 hands: compare the observed sum of log-likelihood under the MAP type with its null distribution, built by resampling actions from f_k over the same ctx sequence (N = 50 samples, as in F2); also a per-context chi-square on the 5 most frequent contexts. Reject at 0.01 for two checks in a row, then switch that seat to the fallback and stop pooling it.

**Switch detector.** BOCPD (F5) per seat on three binary streams: fold-to-bet, raise-when-checked-to, fold-to-re-raise; Beta(1,1) predictive, hazard 1/300; alarm when P(run length < 20) exceeds 0.8. On alarm, reset that seat's counts to the pooled prior and reopen the type posterior.

**Hands for fold-to-re-raise 50% vs 70%.** Expected log-likelihood ratio per opportunity is about 0.085 nats (KL 0.082 and 0.087). A sequential test with 5% errors needs about ln 19 / 0.085 = 35 opportunities. Opportunities per seat are about 1 per 25 hands passively (3-bets are rare), so about 900 hands for one seat alone; about 150 hands if all 6 seats are the same type and pooled; about 430 hands if we deliberately 3-bet that seat once every 12 hands. A 400-hand match therefore needs table pooling or probing; per-seat identification on this one dial is not reachable passively. Estimate, not measured.

## Top 5 by expected value

1. Card-marginalised per-context action tables per library type, with clipped log-likelihood updates (cheap, deterministic, identifies by action only).
2. Table-first pooling with per-seat split on misfit; it cuts the 900-hand figure to about 150.
3. F2-style simulation-based misfit test as the "none fits" gate.
4. Fixed-share posterior plus BOCPD alarm as switch detection.
5. Albrecht-Stone one-type-per-step parameter update with a bandit for the fallback family (F1).

## Ideas of my own (speculation, no source)

- Probe actions chosen to maximise expected information about the top two types (3-bet frequency probe) when the cost in chips is below a stated cap; this is BPR's belief-entropy heuristic applied to our own action, not tested in poker.
- Treat the 200-action log as unordered counts at first sight of a table: a 200-action window already holds roughly 40 opportunities for the common contexts, so a first posterior exists before hand 1 of our own play.
- Per-match "type of table" prior from the first 30 hands used to choose the library subset to evaluate, cutting K.
