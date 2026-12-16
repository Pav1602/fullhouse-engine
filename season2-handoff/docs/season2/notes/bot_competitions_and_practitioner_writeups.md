# Bot competitions and practitioner write-ups (ACPC, MIT Pokerbots, Sequoia "No Limit", LLM-era)

Research status: roughly 18 tool calls. Many pages (LinkedIn, X, Reddit) block automated fetch, so winners' own write-ups were mostly NOT retrievable. Items marked "unverified" are from background knowledge or search snippets only.

## ACPC (2006-2018): formats, scoring tracks, who won, notable agents

### Takeaway
ACPC ran two scoring tracks: total bankroll (average winrate against the whole field, so it rewards punishing weak bots) and instant run-off (weak bots are eliminated, scored only against stronger opponents, so it rewards robustness). Winners were equilibrium-approximation bots built on CFR variants with card abstraction; later work showed those bots were very exploitable in the worst case even though they won tournaments.

### Cited Findings
- 2017 NLHE results: total bankroll won by Intermission (329.69 ± 10.78 mbb/hand) with PokerBot5 close behind (327.11 ± 10.67), 1st/2nd ordering only ~65% confident; instant run-off won by Intermission, then Feste (-35.49). Scoring definitions given there: bankroll = average winrate against the whole field in mbb/hand; instant run-off = average winrate against only the higher-rated opponents (the elimination-tournament score) — [ACPC 2017 results post](https://groups.google.com/g/computer-poker/c/_f-c1ZJwK5w)
- 2014 results: HU limit total bankroll listed Escabeche first but Hyperborean and Feste not statistically separated; HU NL instant run-off: Prelude, Hyperborean, Slumbot not separated; HU NL total bankroll: Nyx, Prelude, Slumbot not separated. 2011-2014 also had a 3-player limit Hold'em total-bankroll event (winners not given on the page); 2014 also had 3-player Kuhn, Hyperborean listed first (page layout jumbled) — [Alberta ACPC news page](https://webdocs.cs.ualberta.ca/~games/poker/news.html)
- Baby Tartanian8 (Noam Brown, Tuomas Sandholm, CMU) was the 2016 ACPC winner; the abstract page is thin — [IJCAI 2016 abstract](https://ijcai.org/proceedings/2016/639). CMU news coverage of the sweep: [CMU CSD](https://csd.cmu.edu/news/upon-further-consideration-carnegie-mellon-pokerbot-sweeps-contest), [UCSD/SDSC](https://today.ucsd.edu/story/carnegie_mellon_baby_tartanian8_pokerbot_sweeps_annual_competition) (not opened in full)
- Local best response paper: ACPC 2016-era bots (Hyperborean 2013/2014, Slumbot 2016, Act1 2016) were exploitable by 3,000+ mbb/h worst case when the exploiter used richer bet sizes; always-fold loses 750 mbb/h so folding every hand was "far less exploitable"; Slumbot 2016 LBR 522 mbb/h (fold/call only) and 4020 (with pot-size bets); Act1 was least exploitable yet Slumbot beat it head-to-head; the authors say tournament result and exploitability need not agree. Baby Tartanian8 was not tested; authors expect it to be highly exploitable since it used purification — [Lisy and Bowling, Equilibrium Approximation Quality of Current No-Limit Poker Bots](https://arxiv.org/pdf/1612.07547)

### Inferences
- For a 400-hand, 6-bot, rank-by-total-chips Swiss format the Fullhouse scoring is closest to the "total bankroll" track (chips won against whatever field you are seated with), not instant run-off. That favours bots that extract chips from weak opponents; a theoretically unexploitable bot is not required.
- Worst-case exploitability barely matters when the opponents are student bots that do not run best-response searches; it matters only to the extent that a few students run exploitative bots.

### Gaps
- Per-year winners for 2006-2013 and 2015-2018 and the detailed Hyperborean/Slumbot/Tartanian/Claudico technical descriptions were not retrieved (the Alberta page gives only 2014; Baby Tartanian8 PDF https://ijcai.org/proceedings/2016/0639.pdf not opened). Claudico (2015 Brains vs AI) not covered.
- ACPC 3-player no-limit: no evidence found; only 3-player limit and Kuhn events appear on the source above.

## MIT Pokerbots (2011-2026) and other student contests

### Takeaway
Public winners' write-ups are scarce and mostly informal. The evidence found points to simple adaptive, equity-driven bots plus precomputed tables, and to time-budget management under strict engine limits. Directly useful repos exist but results are mostly unreported.

### Cited Findings
- A 2013 MIT IAP team bot (second in the team bracket) tracked opponent stats and adjusted aggression/looseness from equity and opponent style; 10,000 Monte Carlo rounds gave small error and was "not the bottleneck"; authors preferred a "thinking" bot over a lookup-table "reading" one. Code: github.com/JeremyRubin/pokerbots2013 — [Rubin's page](https://www.mit.edu/~jlrubin/projects/pokerbots)
- MIT 2024 variant was Auction Hold'em (second-price auction for a third hole card after the flop). A GTO Wizard team's repo bids from precomputed equity differences ("3v2 minus 2v3") scaled by ~1.8, tested 0.5x-2.5x scaling in Monte Carlo and found ~1.8x best; solves small depth-limited subgames; uses an OMPEval-derived 5-8 card evaluator; a TimeManager splits the 30-second budget for 1000 hands across streets. Their stated lessons: precomputed equity proxies beat deeper solving under tight time; heuristic leaf values are weak and undervalue draws. Licence MIT. No final placement stated — [gtowizard-ai/mitpoker-2024](https://github.com/gtowizard-ai/mitpoker-2024)
- MIT engines are public: [mitpokerbots GitHub org](https://github.com/mitpokerbots), engine-2026 mirror at https://gh.r-mj.com/mitpokerbots/engine-2026 (search listing only; contents not opened). Other repos surfaced by search (not opened): [The-House](https://github.com/dmayo/The-House), [Fro116/Pokerbots](https://github.com/Fro116/Pokerbots), [MADbot (2016 HU PLO)](https://github.com/suryabhupa/MADbot), [python_AutonomousPokerbot](https://github.com/ngnnah/python_AutonomousPokerbot). A 2021 lecture-notes copy is on [Scribd](https://www.scribd.com/document/690354262/Poker-Lecture-Notes-2021).
- UW student team (Husky Hold'em engine, based on mitpokerbots engine-2023): heuristic bots tuned by grid search beat their CFR attempt, which never matched real NLHE; a lightweight adaptive "Killer Bot" converged within ~500-1,000 of 10,000 hands vs test opponents; the contest was cancelled two days before for lack of participation, so no real-opponent results — [Cardot blog](https://charlescardot.github.io/2024-05-04-Poker-Bot); code [mkafker/PokerBot](https://github.com/mkafker/PokerBot), [ATC-UW/huskyholdem-engine](https://github.com/ATC-UW/huskyholdem-engine/)
- Sequoia "No Limit" 2026: teams of 1-2, build a bot in 60 minutes, thousands of games across six scored rounds; regionals in Bay Area/Boston/Pittsburgh (Nov 6/9/12) with top 5 each to a San Francisco final on Nov 15; $100,000 grand prize; US students only. A Digg update says solo MIT entrant artemsaraiev (fifth at regional) won and wildcard team Hotwheels was second (headline-level only). Search snippets of Sequoia posts mention a hold'em variant with three hole cards, post-flop discard one and expose one, and that the starter kit "handles the rules and the ICM math" — [Digg summary](https://digg.com/ai/smdduv3c), [Sequoia on X (search snippet)](https://x.com/sequoia/status/2117313159342268468)
- A separate 24-hour LLM-training poker hackathon (Applied Compute with ValsAI): one team found a deterministic Python script beat the language model and trained the model to copy it; winner reportedly distilled hints into model weights; bots could talk, lie and prompt-inject — [Digg](https://digg.com/ai/xbbeph9f) (secondhand summary)

### Inferences
- The Sequoia event is the closest analogue (many student bots, fresh variant, scored over many games), but the variant differed from standard NLHE, so lessons about variant-specific heuristics do not transfer; general lessons (robust simple play, bugs/timeouts, time budgeting) do.
- Time-budgeting code (as in the 2024 repo) and table lookups before any search are consistent with the Fullhouse 2 s / half-core limit.

### Gaps
- No retrievable winners' write-ups for MIT Pokerbots 2011-2026, CMU/Stanford/Berkeley/Waterloo/Imperial/Oxbridge contests, or Jane Street/HRT/Citadel/Optiver/IMC events (LinkedIn/X/Reddit fetch blocked; search returned few hits). Post-mortem on "profit from weak bots vs strong bots", testing pools and regrets from winners: not found. Previous Fullhouse (season 1) public write-ups: none found beyond the user's own notes.
- Official MIT lecture notes content (CFR/abstraction/opponent modelling) not read.

## Open-source bots/solvers as sparring partners

### Takeaway
Many Pluribus "clone" repos exist but could not be vetted; none was confirmed to be a strong, runnable 6-max NLHE bot.

### Cited Findings
- Search results list GitHub repos named pluribus / MCCFR: [PokerBotAI/pluribus](https://github.com/PokerBotAI/pluribus), [ivng8/PokerAI](https://github.com/ivng8/PokerAI), [Agnar22/Pluribus](https://www.github.com/Agnar22/Pluribus), [deremios/pluribus-poker-AI](https://www.github.com/deremios/pluribus-poker-AI), [ozzi7/Poker-MCCFRM](https://github.com/ozzi7/Poker-MCCFRM) — search listing only; strength, licences and 6-max capability unverified. Survey paper: [A Survey on Game Theory Optimal Poker](https://arxiv.org/pdf/2401.06168)

### Gaps
- Slumbot API details, licences, and any pretrained 6-max policy are unverified. Treat these repos as reading material, not trusted sparring partners.

## Pure-Python engineering (evaluation, tables, embedding)

### Takeaway
Little directly sourced material was found; the one concrete datapoint is that Monte Carlo equity at 10k samples was not a bottleneck for an MIT bot.

### Cited Findings
- 10,000 Monte Carlo rounds gave small error for a 2013 MIT bot — [Rubin](https://www.mit.edu/~jlrubin/projects/pokerbots)
- OMPEval-derived fast 5-8 card evaluator used in a 2024 MIT bot (C++/engine context) — [mitpoker-2024](https://github.com/gtowizard-ai/mitpoker-2024)

### Gaps
- Table sizes, base64+zlib+numpy.frombuffer embedding limits and import-time costs: not researched (no sources found within budget). These are best measured locally.

## LLM-era developments (2025-2026)

### Takeaway
Raw LLMs play heads-up poker badly (all lost to GTO Wizard AI), mainly through state misreads and unbalanced play; LLM-designed bots are viable when the model writes code rather than playing live, and hybrid deterministic-features-plus-constrained-actions approaches help most.

### Cited Findings
- GTO Wizard Benchmark: 5,000 HU hands (50/100, 200bb) per model; all LLMs lost; best GPT-5.3 Extra High -16 ± 3.0 bb/100, Claude Opus 4.6 -20.4 ± 8.6, Opus 4.5 -22.3; GPT-4o and Grok 4 near always-fold (-64.6). Weaknesses: suit/hand misreads (~2% for best model), little mixing so predictable ranges. AIVAT cut standard deviation ~3x — [arXiv 2603.23660](https://arxiv.org/html/2603.23660)
- PokerSkill: deterministic context engine plus expert rule library plus LLM picks among viable actions with validator and conservative fallback; raw LLMs hallucinate hole cards, misread state (called trips "air"), use invalid bet sizes, and have incoherent multi-street lines; skill-augmented GPT-5.5 -57 ± 21 mbb/hand vs GTO Wizard (default -132), rule-based no-LLM -132, Slumbot -194 (indirect). Cost ~$0.07-0.30/hand — [arXiv 2605.30094](https://arxiv.org/html/2605.30094v1); code [lbn187/PokerSkill](https://github.com/lbn187/PokerSkill)
- Husky Hold'em Bench (NeurIPS 2025): LLMs write poker bots that compete in a 6-player round-robin; a 5-stage iterative-refinement scaffold; Claude 4 Sonnet topped the leaderboard; top models used balanced/aggressive styles, lower-ranked more defensive — [NeurIPS page](https://neurips.cc/virtual/2025/122372)
- Live LLM poker: o3 won a 2025 all-AI poker tournament — [PokerNews](https://www.pokernews.com/news/2025/11/poker-bot-battle-results-49971.htm) (headline only; not opened). Other papers surfaced: [How Far Are LLMs from Professional Poker Players](https://arxiv.org/html/2602.00528v1), [PokerBench](https://arxiv.org/html/2501.08328v2)

### Inferences
- Likely weaknesses in LLM-written student bots: over-fixed, predictable bet sizing and ranges; weak handling of edge cases (illegal raise sizes, short stacks, all-in side cases); no opponent adaptation; timeout/exception risks. A bot that is legal-action-safe and adapts to opponent tendencies has an edge. These are inferences, not measured on Fullhouse.
- Season 2 field will include many Claude Code/LLM-built bots; Husky Hold'em Bench is the best public proxy for what such bots look like.

### Gaps
- Husky Hold'em Bench code/data (the 6-max bot pool would be a useful sparring set) not located; Claude Code poker-bot workflow accounts not found; several relevant LinkedIn posts (finalists, Kingmaker prize at No Limit 2026) were blocked from fetch.
