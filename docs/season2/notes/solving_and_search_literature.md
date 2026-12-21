# Solving and search literature for 6-max NLHE bots (Fullhouse season 2)

Scope note: written 15 Dec 2026. Method: arXiv API (every arXiv ID below was checked against the live arXiv API title, several IDs I first guessed from memory were WRONG and were dropped), the Pluribus and Libratus papers/supplements were downloaded and read, and a few pages via web fetch. GitHub was blocked from this sandbox (proxy 403) except one page read via the fetch tool, so repo facts are thin and flagged. Items marked [unverified] come from background knowledge and were not opened here.

## 1. CFR family: which converges fastest on small abstractions, typical iteration counts

### Takeaway
For a small abstraction that you solve offline, the practical choice is Linear/Discounted CFR (or CFR+ / predictive CFR+) with external or outcome sampling only where the tree is too big for full traversal; Pluribus itself used Linear MCCFR with pruning. Newer work (hyperparameter-schedule DCFR, 2024) claims further speedups with a few lines of code. Neural CFR variants (Deep CFR, SD-CFR, DREAM, ESCHER) matter only if the game is too big to tabulate, which a small embedded bot's blueprint is not.

### Cited Findings
- CFR+ (Tammelin et al.): the algorithm behind solving heads-up limit hold'em. arXiv title verified: "Solving Large Imperfect Information Games Using CFR+". — [arXiv 1407.5042](https://arxiv.org/abs/1407.5042)
- Linear CFR / Discounted CFR (Brown and Sandholm, AAAI 2019): "Solving Imperfect-Information Games via Discounted Regret Minimization", introduces DCFR and LCFR, which discount early iterations; this is the family used by Pluribus and by postflop-solver. — [arXiv 1809.04040](https://arxiv.org/abs/1809.04040)
- Pluribus used Linear MCCFR instead of ordinary MCCFR; the authors "suspect this sped up convergence by about a factor of 3", and say Linear MCCFR experiments in two-player NLTH subgames showed about 3x speedup. — [Pluribus Science supplement](https://noambrown.github.io/papers/19-Science-Superhuman_Supp.pdf)
- Pluribus's blueprint: external-sampling MCCFR, linear discounting only for the first 400 minutes (discount applied every 10 minutes by T/(T+1)), because later the multiplication cost is not worth the benefit; negative-regret pruning (actions with regret below -300,000,000 skipped in 95% of iterations after 200 minutes, never on the last betting round or terminal-payoff actions); regrets stored as 4-byte ints with a floor at -310,000,000. — [Pluribus supplement](https://noambrown.github.io/papers/19-Science-Superhuman_Supp.pdf)
- Regret-based pruning (Brown and Sandholm 2016, "Total RBP") gave an order of magnitude reduction in space, increasing with game size. — [arXiv 1609.03234](https://arxiv.org/abs/1609.03234)
- Predictive Blackwell approachability (predictive regret matching+, i.e. PCFR+): showed regret matching and RM+ come from FTRL/OMD, and gives faster predictive variants. — [arXiv 2007.14358](https://arxiv.org/abs/2007.14358)
- Hyperparameter Schedules (2024): training-free dynamic discounting for CFR, claims to beat DCFR, PCFR+ and learned Dynamic DCFR on 17 games after tuning on three small games. — [arXiv 2404.09097](https://arxiv.org/abs/2404.09097)
- Deep CFR (Brown et al. 2018) — [arXiv 1811.00164](https://arxiv.org/abs/1811.00164); Single Deep CFR — [arXiv 1901.07621](https://arxiv.org/abs/1901.07621); Double Neural CFR — [arXiv 1812.10607](https://arxiv.org/abs/1812.10607); DREAM (model-free, baseline-corrected) — [arXiv 2006.10410](https://arxiv.org/abs/2006.10410); ESCHER (history value function, no importance sampling; abstract says variance is orders of magnitude lower than DREAM, and the gap grows with game size) — [arXiv 2206.04122](https://arxiv.org/abs/2206.04122); Deep (Predictive) Discounted CFR (Nov 2025, shows stronger adversarial performance in a large poker game than other model-free neural methods) — [arXiv 2511.08174](https://arxiv.org/abs/2511.08174). Only titles/abstracts read.
- Real-time parallel CFR (May 2026): per-iteration time 47 to 54 ms on a depth-limited game tree with over 1 billion histories on an NVIDIA DGX Spark, 3.3 to 3.4x speedup over single-thread on postflop; hundreds of iterations in a real-time budget. — [arXiv 2605.19928](https://arxiv.org/abs/2605.19928)
- Survey of the field to 2024 (low value, a student survey): [arXiv 2401.06168](https://arxiv.org/abs/2401.06168)

### Inferences
- Under our rules (about 1 CPU-second per decision, numpy) the only CFR we can run live is a tiny, vectorised, river (maybe turn) solve; everything else must be offline. Offline, with unlimited compute, use LCFR/DCFR with pruning; the neural variants add approximation error without a benefit at small size.
- Pluribus's own timeline shows linear discounting only matters early; for our offline runs a schedule like DCFR(alpha 1.5, beta 0, gamma 2) is a safe default [unverified parameters] and the 2024 hyperparameter-schedule trick is a cheap thing to test.
- Pluribus's key practical point: in 6-max, good strategies fold most hands early, so pruning is far more effective than in heads-up.

### Gaps
- Iteration counts to a target exploitability on small abstractions: I did not find a clean table in the sources I opened; typical figures (thousands of iterations for river subgames, up to billions of MCCFR traversals for blueprints) are from memory and unverified. Nothing was benchmarked in 6-player (exploitability is not even defined as a single number there).
- I did not open the full text of the Deep/Single Deep CFR, DREAM or ESCHER papers.

## 2. Abstraction: card, action, translation; how small can a 6-max blueprint be

### Takeaway
Pluribus's blueprint is the public reference point: lossless preflop, 200 lossy buckets per later street, between 1 and 14 pot-fraction raise sizes. No published number says how small a useful 6-max blueprint can go; the only small-bucket evidence found here is that Pluribus's later rounds use just 200 buckets in the blueprint and 500 in search.

### Cited Findings
- Pluribus: lossless abstraction on round 1 (169 strategically distinct hands); lossless counts would be 169 / 1,286,792 / 55,190,538 / 2,428,287,420 situations per round; lossy abstraction with 200 buckets per round after the first, built with k-means on domain-specific features. In search: lossless for the current round, 500 buckets per later round, bucketed per flop with an algorithm combining potential-aware abstraction and earth-mover distance clustering. — [Pluribus supplement](https://noambrown.github.io/papers/19-Science-Superhuman_Supp.pdf)
- Pluribus action abstraction: 1 to 14 raise sizes, all pot fractions, picked by hand from sizes earlier versions used; on rounds 3 and 4 at most three sizes for the first raise (0.5x pot, 1x pot, all-in) and at most two for later raises (1x pot, all-in); in search 1 to 6 raise sizes (typically at most five) and 100 to 2,000 action sequences per subgame. — [supplement](https://noambrown.github.io/papers/19-Science-Superhuman_Supp.pdf)
- Pluribus blueprint size: 664,845,654 action sequences in the abstraction, 413,507,309 reached in training; on round 2 an average 6,434 infosets share each abstract bucket. — [supplement](https://noambrown.github.io/papers/19-Science-Superhuman_Supp.pdf)
- Libratus blueprint: abstraction detailed on the first two rounds and coarse later; 55 million third-round hands grouped into 2.5 million buckets and 2.4 billion fourth-round situations into 1.25 million buckets (heads-up). It never played the abstract strategy on rounds 3 and 4. — [Libratus Science paper](https://par.nsf.gov/servlets/purl/10077416)
- Action translation: pseudo-harmonic mapping (Ganzfried and Sandholm, IJCAI 2013): maps an off-tree bet to nearby in-abstraction bets with a randomised rule; abstract says it has significantly lower exploitability than prior mappings and is competitive against 2012 ACPC agents. Pluribus calls it the lowest-exploitability known translation and uses it for off-tree raises on round 1. — [IJCAI 2013](https://ijcai.org/proceedings/2013/29); [supplement](https://noambrown.github.io/papers/19-Science-Superhuman_Supp.pdf)
- EMD/potential-aware abstraction: Johanson et al., "Evaluating State-Space Abstractions in Extensive-Form Games" (AAMAS 2013) — [UAlberta page](https://webdocs.cs.ualberta.ca/~bowling/publications/b2hd-13aamas-abstraction.html); Ganzfried and Sandholm, "Potential-Aware Imperfect-Recall Abstraction with Earth Mover's Distance" (AAAI 2014) — [AAAI page](https://ojs.aaai.org/index.php/AAAI/article/view/8816). Both found by search; the fetch of the PDFs failed, so no numbers read.
- Newer hand-abstraction work: KrwEmd (2024), formalises abstraction as "signal observation abstraction", claims significant information loss from omitting history; tested on a toy "Numeral211" hold'em. — [arXiv 2403.11486](https://arxiv.org/abs/2403.11486)

### Inferences
- Pseudo-harmonic mapping formula (from memory, not re-checked): for bet x between abstraction sizes A<x<B, probability of mapping to A is ((B-x)(1+A))/((B-A)(1+x)), sizes as pot fractions. Needs verification against the IJCAI PDF before shipping.
- A 6-max blueprint need not be Pluribus-sized (about 665M action sequences, a 64-core node, under 0.5 TB). A heavy cut (preflop tree full, flop/turn/river replaced by live search or a tiny bucketed policy) is the realistic route, but no published exploitability figure for such a small 6-max abstraction was found.

### Gaps
- No source found on the quality of very small (for example 10 to 50 bucket) abstractions in 6-max. Suit isomorphism and k-means details were not sourced beyond Pluribus's lossless counts.

## 3. Landmark systems: how they worked

### Takeaway
Pluribus is the template for our exact game (its game is 6-max, $50/$100, $10,000 stacks, per the supplement; ours differs in carrying stacks over). Blueprint offline plus unsafe nested search online is what won; depth-limited methods (Modicum, DeepStack, ReBeL, Supremus) are heads-up and mostly need GPUs.

### Cited Findings
- Pluribus (Brown and Sandholm, Science 2019): blueprint trained 8 days on a 64-core server, 12,400 CPU core-hours, estimated about $144 at cloud spot rates; in play, 28 cores, 128 GB, no GPUs, average about 20 s per hand versus copies of itself; beat five pros in 10,000 hands over 12 days by 48 mbb/game (SE 25) after AIVAT in the 5H+1AI setting. — [Science paper (NSF PAR copy)](https://par.nsf.gov/servlets/purl/10119653); [supplement](https://noambrown.github.io/papers/19-Science-Superhuman_Supp.pdf)
- Pluribus search: subgame root = belief distribution over each player's 1,326 hands, updated by Bayes from the blueprint/previous solve; unsafe nested search that always re-solves from the start of the current betting round with its own earlier actions fixed; the searcher also picks among continuation strategies; leaves at start of round 3 or after a second raise; "Monte Carlo Linear CFR" for large subgames, "optimized vector-based Linear CFR" for small ones; plays the final-iteration strategy, not the average; unsafe solving skips zero-probability hands, about 4x faster in 6-max. Off-tree actions are added to the subgame and it is re-solved. — [supplement](https://noambrown.github.io/papers/19-Science-Superhuman_Supp.pdf)
- Libratus (Science 2018): blueprint + nested safe subgame solving + self-improver; beat four pros over 120,000 hands. Blueprint alone lost to Baby Tartanian8 by 8 mbb/hand; nested subgame solving as used in the match won 63 +/- 28 mbb/hand. — [Libratus paper](https://par.nsf.gov/servlets/purl/10077416); safe and nested solving theory [arXiv 1705.02955](https://arxiv.org/abs/1705.02955)
- Modicum (Depth-Limited Solving): opponent chooses among continuation strategies at the depth limit; master-level heads-up NLTH AI on a 4-core CPU with 16 GB. — [arXiv 1805.08195](https://arxiv.org/abs/1805.08195)
- DeepStack (2017, heads-up, neural counterfactual value nets + continual re-solving) — [arXiv 1701.01724](https://arxiv.org/abs/1701.01724); Supremus: improvements to value nets, beats Slumbot by a large margin and has lower exploitability than DeepStack against a local best response — [arXiv 2007.10442](https://arxiv.org/abs/2007.10442); value functions for depth-limited solving — [arXiv 1906.06412](https://arxiv.org/abs/1906.06412).
- ReBeL (RL + search for imperfect-info games) — [arXiv 2007.13544](https://arxiv.org/abs/2007.13544); Student of Games — [arXiv 2112.03178](https://arxiv.org/abs/2112.03178). Only titles verified.
- AlphaHoldem (AAAI 2022): end-to-end self-play RL for heads-up NLTH with a pseudo-siamese network, new state representation and multitask loss; described as lightweight. Headline speed/strength figures were not on the page I could read. — [AAAI page](https://ojs.aaai.org/index.php/AAAI/article/view/20394); [abstract copy](https://mlanthology.org/aaai/2022/zhao2022aaai-alphaholdem)
- DecisionHoldem (2022): heads-up safe depth-limited solving; reports beating Slumbot and a DeepStack reproduction (OpenStack) by more than 730 and 700 mbb/h; code released. — [arXiv 2201.11580](https://arxiv.org/abs/2201.11580)
- OpenHoldem benchmark (2020) — [arXiv 2012.06168](https://arxiv.org/abs/2012.06168) (title only).
- Obscuro (2025): superhuman Fog of War chess; new imperfect-info search without common knowledge, a possible source of ideas for search we cannot afford. — [arXiv 2506.01242](https://arxiv.org/abs/2506.01242)
- NFSP (2016) — [arXiv 1603.01121](https://arxiv.org/abs/1603.01121).

### Inferences
- Pluribus used about 12,400 core-hours for the blueprint, trivially available to us offline, but its blueprint tables (hundreds of millions of sequences) cannot be embedded under a one-file, 256 MB limit; we would ship a heavily compressed policy (preflop table plus small postflop policy/search).
- The real-time budget gap is huge: Pluribus used 28 cores and about 20 s per hand; we have about 0.5 core and 2 s, around 1,000x less compute. So search must be river/turn-only and tiny.

### Gaps
- Libratus total core-hours and DeepStack/ReBeL numbers not extracted. AlphaHoldem's quoted figures were not verified.

## 4. Subgame solving: safe, unsafe, depth-limited; real-time timings; vectorised river CFR

### Takeaway
Unsafe nested re-solving from the start of the betting round is what Pluribus used and it said careful unsafe search beat safe variants head-to-head in practice. Published real-time timings for small solves exist only on bigger hardware; I found no published numpy river-CFR benchmark.

### Cited Findings
- Pluribus supplement: safe alternatives "tend to do worse than modern, careful unsafe search in head-to-head performance"; unsafe search is made less exploitable by solving from the beginning of the round (root after a chance node with large branching). — [supplement](https://noambrown.github.io/papers/19-Science-Superhuman_Supp.pdf)
- Safe/nested subgame solving theory — [arXiv 1705.02955](https://arxiv.org/abs/1705.02955).
- Parallel CFR (2026): 47 to 54 ms per iteration on a 1B-history depth-limited tree (GPU-assisted) — [arXiv 2605.19928](https://arxiv.org/abs/2605.19928).
- postflop-solver (b-inary, Rust): DCFR with gamma 3.0 and strategy reset at power-of-4 iterations; no abstraction; merges isomorphic turn/river deals; mostly 32-bit floats with optional 16-bit compression; supports bunching for up to four folded players; AGPL-3.0; development suspended since Oct 2023. No speed numbers on the page. — [GitHub](https://github.com/b-inary/postflop-solver) (read via fetch tool, stored copy dated 2026-10-28)

### Inferences
- Card removal in a vectorised river solver: represent each player's range as a 1,326-vector, and handle blockers by masking hand pairs sharing a card; showdown value computed by sorting hands by strength and using prefix sums per card removed. [From background knowledge, not sourced here; standard technique in postflop-solver-type code, to be confirmed by reading that repo.]
- AGPL licence of postflop-solver means we can study the algorithm but should write our own river solver rather than embed its code.

### Gaps
- No verified published millisecond timings for river/turn solves on CPU; no published numpy implementation found. TexasSolver, open_spiel and others could not be opened (GitHub blocked in this sandbox).

## 5. Multiplayer specifics: equilibrium, Pluribus, collusion/kingmaker

### Takeaway
With 3+ players, Nash equilibrium is not unique, not computable by CFR with guarantees, and does not guarantee non-loss; Pluribus just ran self-play and checked empirically. Recent 2026 theory gives a conditional safety certificate for multiplayer re-solving.

### Cited Findings
- Pluribus paper: CFR is not guaranteed to converge to a Nash equilibrium outside two-player zero-sum games; Pluribus relies on empirical strength and the supplement notes there is no theoretical benefit to using the average strategy in 6-player, yet it kept the average for round 1 and snapshots for later rounds. — [Science paper](https://par.nsf.gov/servlets/purl/10119653); [supplement](https://noambrown.github.io/papers/19-Science-Superhuman_Supp.pdf)
- Pluribus's tests stopped collusion by design: copies played separately and did not know their opponents' identities. — [Science paper](https://par.nsf.gov/servlets/purl/10119653)
- "Safe Subgame Resolving in Multiplayer Games" (2026): first conditional safety theorem for uncorrelated multiplayer resolving; without the certificate, resolving worsened the best-response gap in 12% to 100% of updates on 3-player Leduc and up to 6-player Kuhn; a resolver that keeps the blueprint when the certificate fails delivers no harmful update. Code: github.com/lbn187/MultiPlayerSolver (not opened). — [arXiv 2611.25981](https://arxiv.org/abs/2611.25981)
- Variable bound tightening for exact multiplayer Nash (2026) — [arXiv 2606.25997](https://arxiv.org/abs/2606.25997); a synchronous vs asynchronous coalitions paper for guts poker — [arXiv 2412.19855](https://arxiv.org/abs/2412.19855). Abstracts only.
- A Sequoia/OpenAI/Citadel Securities "No Limit" student bot tournament exists (advertised $100,000 prize; 60 minutes to build; 1 ms per move; regional events). The page gave no format details or results. — [runtimewire](https://runtimewire.com/article/sequoia-offers-100-000-to-the-winning-student-pokerbot-team). A LinkedIn search snippet claims a "Kingmaker prize" at "No Limit 2026, the 200-team poker-bot tournament" ([snippet](https://sg.linkedin.com/in/haroldtankw)); I did not open it (login wall) so treat as unverified. This is the only lead on kingmaker-effects among bots found.

### Inferences
- In a 6-player match of 200 to 400 hands with carried-over stacks, variance dominates; a solid, non-exploitable blueprint plus avoiding big pots with weak hands is more valuable than a precise equilibrium.

### Gaps
- No quantitative study of kingmaker or implicit collusion among bots was found. The Sequoia event writeups (winning approaches) were not found, which is the most relevant open lead for the team (LinkedIn posts by participants).

## 6. Preflop: open solutions, push/fold, multiway, stack-depth

### Takeaway
No openly licensed 6-max preflop solution dataset was found. Commercial multiway preflop solving exists (GTO Wizard, Feb 2026) but publishes no accuracy numbers; Pluribus computed round 1 in its blueprint with full lossless abstraction.

### Cited Findings
- Pluribus's round-1 strategy is lossless over 169 hands and the finest-grained betting abstraction; real-time search is not used on round 1 except for large off-tree raises with at most four players left. — [supplement](https://noambrown.github.io/papers/19-Science-Superhuman_Supp.pdf)
- GTO Wizard multiway preflop solver (Feb 2026): up to nine players; fast mode (shorter lookahead, more re-solves) and classic mode; custom stack depths and raise sizes; no published accuracy or compute numbers. — [PokerNews](https://www.pokernews.com/news/2026/02/gto-wizard-launches-multiway-preflop-solver-50550.htm)
- SpinGPT (2025) notes that in games with three or more players following Nash no longer guarantees non-loss, and trains on solver hands for 3-player Spin & Go. — [arXiv 2509.22387](https://arxiv.org/abs/2509.22387)

### Inferences
- Realistic route: solve our own preflop offline (self-play CFR over a preflop-only 6-max tree with equity-realisation approximations at the leaves, at several effective stack depths) and embed it as a table; push/fold Nash charts (Nash/ICM-free, short stacks) can be computed in minutes ourselves.

### Gaps
- Licences and sources of free 6-max charts (e.g. GTO Wizard free ranges, open GitHub chart repos): not verified.

## 7. Open-source code

### Takeaway
Hard to verify repos from here. Only postflop-solver details were read.

### Cited Findings
- postflop-solver, see section 4. — [GitHub](https://github.com/b-inary/postflop-solver)
- Other repos named in the brief (OpenSpiel google-deepmind/open_spiel, PokerRL EricSteinberger/PokerRL, DREAM EricSteinberger/DREAM, TexasSolver bupticybee/TexasSolver, RLCard datamllab/rlcard, Slumbot ericgjackson/slumbot2019, DeepHoldem happypepper/DeepHoldem, DecisionHoldem, PokerKit uoftcprg/pokerkit, eval7, treys): URLs from memory; not opened [unverified]. PokerSkill code: github.com/lbn187/PokerSkill and MultiPlayerSolver: github.com/lbn187/MultiPlayerSolver appear in arXiv abstracts (verified as quoted there, repos not opened).
- A student bot post-mortem: CFR on a Husky Hold'em engine could not be made workable in time; simple adaptive bots were faster to deploy; about 200,000 hand evals/s in their engine. — [charlescardot.github.io](https://charlescardot.github.io/2024-05-04-Poker-Bot)

### Gaps
- Hand-evaluator and equity benchmarks (eval7 vs treys vs numba lookups): none obtained.

## 8. Small neural nets / distillation

### Takeaway
Papers show value networks for depth-limited search and end-to-end RL are viable, but I found no verified numbers on tiny numpy-embeddable nets.

### Cited Findings
- DeepStack, Supremus and ReBeL use counterfactual value networks (see section 3). Supremus claims improved value-net training beats Slumbot — [arXiv 2007.10442](https://arxiv.org/abs/2007.10442).
- AlphaHoldem advertises a lightweight network trained end-to-end — [AAAI](https://ojs.aaai.org/index.php/AAAI/article/view/20394).

### Gaps
- Network sizes and accuracies not extracted. The distillation of a solver into an MLP is an idea, not a verified result here.

## 9. 2024 to 2026 developments and LLM agents

### Takeaway
LLMs remain clearly behind solvers in heads-up; new 2026 work is mostly benchmarks and theory.

### Cited Findings
- PokerBench (Jan 2025): 11,000 scenarios split preflop/postflop; all frontier LLMs underperform; fine-tuning helps. — [arXiv 2501.08328](https://arxiv.org/abs/2501.08328)
- GTO Wizard Benchmark (2026): GTO Wizard AI beat Slumbot by 19.4 +/- 4.1 bb/100; zero-shot LLMs all far below it. — [arXiv 2603.23660](https://arxiv.org/abs/2603.23660). Leaderboard (April 2026): best general LLM GPT-5.3 XHigh at -16 bb/100 (SD 3), Claude Opus 4.6 -20.4, Gemini 3.1 Pro -30.8, Grok 4 -60. — [PokerNews](https://www.pokernews.com/news/2026/04/gto-wizard-ai-outperforms-gpt-5-and-grok-4-in-new-benchmark-51020.htm)
- PokerSkill (2026): LLM with rule-based skills, no solver, loses to GTOWizard by 57 +/- 21 mbb/hand (GPT-5.5 XHigh), 80 +/- 29 (Opus 4.6), 87 +/- 64 (Opus 4.7); claims better than Slumbot. — [arXiv 2605.30094](https://arxiv.org/abs/2605.30094)
- "When Not to Exploit" (2026): LLM agents with opponent memory profit against exploitable styles but memory adds nothing against adaptive opponents. — [arXiv 2612.08993](https://arxiv.org/abs/2612.08993)
- SpinGPT (3-player Spin & Go, matches solver actions in 78% of decisions) — [arXiv 2509.22387](https://arxiv.org/abs/2509.22387); PokerGPT — [arXiv 2401.06781](https://arxiv.org/abs/2401.06781); "Beyond GTO" (Sept 2025; MCCFR best heads-up, CFR strongest in most multiway) — [arXiv 2509.23747](https://arxiv.org/abs/2509.23747); LLM steering with game-theoretic solvers — [arXiv 2402.01704](https://arxiv.org/abs/2402.01704) (title only).

### Inferences
- An LLM cannot run inside our decide() (no network), so the relevant use is offline: generate or check strategies, not play.

### Gaps
- No 6-max LLM-vs-solver results; nothing found that changes the core CFR/search picture.

## Synthesis for a small team

(Inferences; not cited facts.)
1. Offline: solve a small 6-max preflop game at several effective stack depths and distil to tables (plus short-stack push/fold). Embed.
2. Postflop: either a tiny bucketed policy (200-bucket style as in Pluribus's blueprint) or live vectorised river/turn re-solves with a narrowed range from Bayesian updating, as Pluribus did (unsafe nested search from start of round).
3. Make the bot robust to stack carry-over and match-length variance: tournament logic is more important than equilibrium precision over 200 to 400 hands.
4. Novel angle candidates: certificate-gated resolving (arXiv 2611.25981 idea) to decide when to trust search over blueprint; hyperparameter-schedule CFR for faster offline solves; opponent-modelling against the field using the first hands of a match.
5. Highest-value follow-ups for another researcher: Sequoia "No Limit 2026" participant writeups; open-source river solver code to learn from (once GitHub access works); EMD/potential-aware abstraction papers' numbers.
