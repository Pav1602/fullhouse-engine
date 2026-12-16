# R2: Variance reduction for the bench, and Estimator v1 spec

Builds on `evaluation_format_and_population_methods.md` (not repeated). Read status: **R** = I read the full text (extracted from the PDF myself); **S** = read through a page-summarising fetch tool (method and tables, not line by line); **X** = not read.

- Bowling et al. 2008 ICML (importance sampling, "All Cards"): R. White and Bowling 2009 IJCAI (MIVAT): R. Davidson, Archibald, Bowling 2013 AAMAS ("Baseline"): R. Billings and Kan 2006 (DIVAT): skimmed; its unbiasedness proof is Zinkevich et al. 2006 (X).
- Burch et al. 2018 AIVAT: S (estimator, Lemma 1 conditions, tables). DeepStack: S. Kim and Sandholm 2026, arXiv 2605.14261: S plus text search of the PDF. AV-AIVAT, arXiv 2608.06362: S, first 100k characters only. Ethier, arXiv 2409.03607 (run it n times): S. Davis et al. 2019, arXiv 1907.09633: S.
- Pluribus Science supplement: fetched, but the AIVAT section was not in the extracted text, so **X**. Pluribus numbers below come from Kim and Sandholm's tables.
- Not found: any 2020 to 2026 paper on six-player no-limit evaluation against black-box opponents. All AIVAT-family results since 2018 are heads-up or Pluribus data.

## 1. What stays unbiased with black-box opponents

| Term | Needs | Valid? |
|---|---|---|
| Chance luck correction `V(h·a) − E_a V(h·a')` (MIVAT, all-in EV) | Chance distribution only | Yes, for any fixed V (MIVAT eqs 11-12, R) |
| Our-bot action correction `Σ_a π_A(a) u(h,a) − u(h,a_obs)` (AIVAT) | π_A, counterfactual values u | Yes. Opponent reach probabilities cancel because they are equal across the partition (AIVAT Lemma 1, S) |
| Imaginary observations over A's own cards (Bowling 2008 "All Cards") | π_A under hypothetical cards | Yes (Theorem 1, R) |
| Corrections at opponent nodes | Opponent strategy | No. Substituting a model adds bias equal to model error; in the partial-information tables bias was 35-250 millibets per hand in the HU limit tables where the guarantee was lost (R) |

Needs a value function: chance and A-node corrections. IO needs none (payoffs under hypothetical cards are computable from the logs), but needs π_A.

**Poor V.** Bias stays zero. Variance is Var(u) + c²Var(L) − 2c·Cov(u,L), so an over-large or uncorrelated correction raises it. Evidence: on Pluribus 6-max data, MIVAT-GPR had SE 99 against raw 88 (worse), MIVAT-WB 85 (Kim and Sandholm, S). Two real dangers: (a) fitting V or c on the evaluation data produced win rates above 2,000 mbb/h and p-values below 1e-73 in both directions (Kim and Sandholm); (b) inverse-variance weighting is biased (about 80 mbb/h in two variants). Rule: fix V and c on a disjoint pilot set. Estimating c from the same data leaves an O(1/n) bias (Davidson).

**Deterministic A.** If A's policy is a point mass, its action correction is exactly zero. Only chance terms and IO remain.

## 2. Reductions achieved

| Method | Game | Result | Source |
|---|---|---|---|
| Duplicate, full 6-way | 3-player limit, 180K hands | SE change vs raw -40% to +40%; worse than raw in over half the rows | Davidson (R) |
| Baseline (control agent on same deals) | same | SE down 22-50%, never worse | Davidson (R) |
| DIVAT | HU limit | SD 5103 to 1935 (-62%) | Bowling 2008 (R) |
| All Cards alone | HU limit | SD 5103 to 4213 (-17%) | same |
| MIVAT | HU limit / HU NL / 6-player limit | SD 5.67 to 2.39 / 42.3 to 32.4 / 28.0 to 22.9 (-58% / -23% / -18%) | White (R) |
| MIVAT, MIVAT+IO, AIVAT | HUNL, 1M hands | SD 25.96 to 21.29 / 16.07 / 8.10 (-18% / -38% / -69%) | Burch (S) |
| AIVAT | DeepStack | SD -85% | S |
| AIVAT with Pluribus known | 6-max NL, 10,000 hands | SE 88 to 25 mbb/h (-72%); chance-only variants 74-99 | Kim and Sandholm (S) |
| AV-AIVAT | HUNL, 15 configs | median variance /54; stopping time /74 asymptotic, /1.4 exact bound | S |
| Run it n times | HU all-in | SD about halved at n=4 | Ethier (S) |

**Realistic for us** (my estimate, to be measured): chance-only terms give 1.1x to 1.7x fewer hands (the 6-player and NL MIVAT results, and the Pluribus chance-only rows, bracket this). The 72% Pluribus cut needed a strong value function and a genuinely mixed policy, which our deterministic bots lack. Our advantage over those papers: we see all cards, so exact pot-equity is available (MIVAT dropped it in six-player for cost).

## 3. Stack carry-over and busts

- **Unbiasedness survives.** Each correction has zero mean given the past, so the sum is a martingale difference sequence. Optional stopping at a bust (bounded horizon) keeps the mean at zero. This is my derivation, not from a source.
- **Independence does not.** Raw hand scores are autocorrelated through stacks. Standard errors must cluster by match (seed x rotation), never by hand.
- **Common random numbers break after a divergence.** In `engine/game.py`, hole cards are `deck[2s:2s+2]` over the alive players and the board follows (`_deal_hole_cards`, `_deal`). Any bust difference between A-world and B-world shifts the board. Fix in a bench-side wrapper (frozen file): take the board from fixed deck positions.
- **Duplicate cancels fully only at hand 1.** Afterwards the rotations have different stacks. A bench-only "reset stacks every hand, keep bot memory" mode gives near-i.i.d. hands and exact deal cancellation; use it for screening and confirm at match level (my inference). Memory bots must see each rotation in fresh processes.
- Value features must handle fewer than six players.

## 4. Combining with paired comparison

1. Pair first (same seeds, six cyclic rotations, not 720; Davidson shows full averaging can hurt). Then correct each world separately and difference: D = ũ_A − ũ_B.
2. Any correction identical in both worlds cancels. The hole-card luck term is identical when A and B hold the same cards, so skip it for paired work. The runout-equity term differs between worlds (different pots, different players in) and is where the gain lives.
3. Residual variance sits in divergent hands. CRN gave about 30% variance reduction in 6-max (project memory), consistent with that.
4. Fix c on pilot seeds, never sealed seeds.

## Estimator v1 spec

Inputs per hand: all six hole cards (including folded), board, per-seat contributions, final stacks, event log.

```
u_i = stack_end_i - stack_start_i            # raw; sums to 0

# T1 (implement first): all-in runout EV. No fitted anything.
for seat i, hand with runout after last betting (no more actions possible):
    contenders = players not folded; dead = all dealt cards
    V_i(h) = share_i(equity, side pots) - contrib_i   # exact enumeration, eval7
    L_i = V_i(h with actual runout) - V_i_enumerated_mean   # mean over cards
    u~_i = u_i - L_i                         # equals tracker all-in EV, but with folded cards dead
```
Unbiased: runout cards are uniform over undealt cards given the full history, and no opponent strategy enters.

```
# T2: every street. V_i = equity*pot - contrib (equity vs known cards,
# deterministic function, exact mean over next card), scale c_s fitted on pilot seeds.
u~_i = u_i - sum_s c_s * L_i(s)
```
Unbiased for any fixed c_s, same argument. Skip T2's preflop hole-card version in paired mode.

```
# T3 (only if A mixes): k = sum_a pi_A(a|I) u(h,a) - u(h,a_obs)
# u(h,a) = bet-call heuristic (fixed). Needs a decide_dist(state) hook.
# T4 (last): replace u by IO: sum_c w_c v(c) / sum_c w_c over A's alternative
# holdings, w_c = prior(c) * prod pi_A(a_t | c, public history).
```
T3 has mean zero by construction (E over A's own mixing); T4 by Bowling 2008 Theorem 1. T4 costs about 1,000 bot calls per decision, so it is last. Subsampling holdings makes it self-normalised and slightly biased.

Paired score: D_m = Σ_hands (ũ_A − ũ_B) per match; report mean and a bootstrap over seeds.

**Proof tests (run before trusting any gain):**
1. Over at least 200 seeds x 6 rotations, mean of Σ L (corrected minus raw) must lie within 2 cluster-SE of 0, per street and per seat.
2. Negative control: repeat with a deliberately bad fixed V (random table); the mean must still be 0 and variance may rise.
3. Self-compare A vs A gives D = 0 exactly (existing acceptance test), and 200 A-vs-A replicates reject at |t| > 1.96 about 5% of the time.
4. Report Var(u)/Var(ũ) on held-out seeds.

**Expected reduction in hands needed:** T1 about 1.2x to 1.5x; T1+T2 about 1.4x to 2x; T3/T4 unknown, measure. These are guesses until step 4 runs. The hands-needed ratio equals Var(u)/Var(ũ) measured on paired differences.

## Branch at divergence

Prior work: the idea is coupled simulation. Per-hand CRN is its cheap form; Bowling 2008 evaluates B from A's logged hands by importance weights without forking. Bias risks: (1) agreeing on an action does not mean agreeing on internal bot state, so memory and RNG streams must match, or "zero noise" is false; (2) if every hand restarts from A's state, you estimate a one-hand deviation value under A's state distribution. Stack leverage, bust risk and opponent adaptation to B's image are dropped, and the bias grows with how different B is (performance-difference lemma, from memory, not read); (3) selecting only divergent hands needs the divergence probability as a weight. Forking black-box processes also needs deterministic replay. Verdict: sound as a screening tool with a stated bias; confirm with full-match paired runs.
