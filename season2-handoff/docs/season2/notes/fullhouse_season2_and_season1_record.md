# Fullhouse Hackathon: season 2 announcements and the public record of season 1

Research date: 15 Dec 2026. Method: WebFetch of official site and GitHub pages, raw README downloads, shallow clone of github.com/uzlez/fullhouse-engine (read only, at /home/claude/external/uzlez_fullhouse-engine), web search. Not done: LinkedIn (WebFetch blocked by robots; linkedin.com/in/akbw search hit could not be read), GitHub forks tab and uzlez profile (robots-blocked), GitHub API (blocked in this session), X/Discord/Instagram/YouTube (not reachable). Fetch tool returned cached copies of some pages (retrieval dates noted where the tool gave them), so "today" for those pages may lag.

## 1. Season 2: what is published

### Takeaway
Season 2 is announced as two events: London in Q1 2027 and Munich in Q2 2027. Exact dates, rules, prize breakdown, sponsor list for 2027 and any technical or format changes are NOT published. Registration is open (Tally form). The only stated change is "new challenges and opponent populations".

### Cited Findings
- Homepage lists "London 2027: Q1 2027" and "Munich 2027: Q2 2027", both "Environments: In development", registration "Open"; no exact dates. Homepage prize figure "£6,000+" refers to 2026. — [fullhousehackathon.com](https://fullhousehackathon.com) (cached copy retrieved 15 Dec 2026 12:19 UTC)
- FAQ (2027 season): Python poker bot for Texas Hold'em, bots play "millions of hands" in a fixed sandbox; pitched as an AI and game-theory competition on reasoning under hidden information; began London 2026, returns 2027. — [FAQ](https://fullhousehackathon.com/faq/)
- Eligibility: university students (undergraduate, master's, PhD); typical courses maths, physics, CS, econometrics, engineering. Solo only, one student per bot. Event chosen on the registration form (asks university, course, level, graduation year; referral link given). Exact dates "TBD", to be emailed to registered students. — [FAQ](https://fullhousehackathon.com/faq/)
- Advancement: "In 2026, the top 64 bots by chip EV reached the finals. Season 2 adds new challenges and opponent populations." Season 2 prizes said to be bigger than 2026's (>£6,000); top referrers win cash; CV sharing is opt-in. No rules, scoring formula or prize breakdown on the page. — [FAQ](https://fullhousehackathon.com/faq/)
- Partners page: "Season 2 finals are in London in Q1 2027 and Munich in Q2 2027"; targeting students at UCL, Imperial, Oxford, Cambridge, ETH Zürich, with a push for PhD researchers. Nine partner logos: Quadrature, Jane Street, Teza, Five Rings, Susquehanna, QRT, Jump Trading, Da Vinci, D. E. Shaw & Co. (D. E. Shaw is new versus the season-1 list on /about/, but the page does not say these are 2027 confirmed sponsors vs 2026 carry-over). — [Partners](https://fullhousehackathon.com/partners/)
- Homepage links: registration tally.so/r/KpQkEk, Discord discord.gg/KpK7WVnTds, GitHub github.com/uzlez/fullhouse-engine, LinkedIn, X @fullhousehack, contact email fullhousehackcontact@gmail.com. — [fullhousehackathon.com](https://fullhousehackathon.com)
- Official site publishes a research section (all by Henry De Courcy Thompson, "FullHouse Research"): Note 01 (Sep 2026) approximate equilibrium in 4-max shove-or-fold at 8BB (delayed-linear weighted MCCFR); Note 02 (Sep 2026) what makes a poker bot good: ranking, exploitability, benchmark design; Note 03 (Sep 2026) "May the Best Bot Win", hands needed to separate agents across seven formats; Note 04 (Oct 2026) "The Price of Fairness", qualification reliability in 60-agent Swiss tournaments. — [Research index](https://fullhousehackathon.com/research/)
- Note 04 (organiser research, likely informs how season 2 is run, but the page does not say so): 60 agents, 6-player NLHE Swiss, baseline 40 rounds x 400 hands; reruns change 3.83 to 4.38 of 6 qualifiers; at equal hand budget, ten 1,600-hand rounds produce 0.42 to 0.87 more changed qualifiers than forty 400-hand rounds (tool summary wording; direction of "better" not checked, and the conclusion says spread across more rounds); selection improved at every checkpoint 5 to 40 rounds; short-match duplicate package improves ranking consistency. Page does not mention either season. — [Note 04](https://fullhousehackathon.com/research/the-price-of-fairness/)
- Note 02: ranking by ~1,000-hand profit is noisy; duplicate poker reduces card variance; results depend on opponent pool; Nash loses safety guarantee in multiplayer; recommends scoring expected value over a designed (held-out/undisclosed) scenario distribution rather than a weighted composite. Does not mention Fullhouse results. — [Note 02 PDF](https://fullhousehackathon.com/research/files/fullhouse-research-note-02.pdf)
- Note 03 page body had no numbers (details in 13-page PDF on Zenodo record 23066106, not read). — [Note 03](https://fullhousehackathon.com/research/may-the-best-bot-win/)
- Participant portal portal.fullhousehackathon.com still shows the 1 June 2026 qualifier / 5 June finals state (magic-link sign-in, contact misha.batvinov@outlook.com); no season 2 content. — [Portal](https://portal.fullhousehackathon.com/)
- The engine repo's last commit is 24 May 2026 (see section 2), so no public season-2 engine/starter-kit update exists in uzlez/fullhouse-engine. — local clone of [uzlez/fullhouse-engine](https://github.com/uzlez/fullhouse-engine)

### Inferences
- "New challenges and opponent populations" plus the research notes on duplicate play, longer matches and designed scenario distributions suggest season 2 may use a curated or changing opponent field rather than only a pure bot-vs-bot Swiss. This is inference, not announced.
- Munich plus ETH Zürich suggests international eligibility, but eligibility is only stated as "university students"; no UK-only restriction appears.

### Gaps
- Exact dates, registration deadline, 2027 prize pool, confirmed 2027 sponsors, match length, hands per match, rounds, finals structure, ranking metric, memory/CPU/time limits, library list, persistent memory, neural-net or LLM/API rules: not published on /, /faq/, /partners/, /about/ or portal. No /rules, /register, /leaderboard or /docs page was found (only /about/, /partners/, /faq/, /research/ and #arena were surfaced; I did not exhaustively crawl, and the site is JS-rendered so cached text may miss sections).
- Season-2 posts on LinkedIn, X (@fullhousehack), Discord, Instagram, YouTube: not accessible from this environment.
- Note 03 PDF and Notes 01/04 PDFs not read in full.

## 2. Organisers, accounts and repositories

### Takeaway
Run by Misha Batvinov (GitHub MB / "Misha B", account likely mbatv; engine published under uzlez). Two copies of the engine exist; the uzlez one's last commit is 24 May 2026.

### Cited Findings
- uzlez/fullhouse-engine: single branch `main`, shallow clone shows 34 commits (depth-limited to 100; earliest visible 5 Apr 2026), last commit 24 May 2026 ("Merge branch 'fixes/schema-defaults'"), commit authors "MB" and "Misha B". Dirs: bots (aggressor, mathematician, ref_bot_2, shark, template), db, engine, sandbox, tests; files demo.py, Makefile, sandbox.sh, CONTRIBUTING.md. — local clone of [uzlez/fullhouse-engine](https://github.com/uzlez/fullhouse-engine)
- mbatv/fullhouse-engine: 34 commits, "not a fork", 33 forks, README install step clones uzlez; README says 1 June event, 31 May deadline, £4,000 prize pool sponsored by Quadrature. Last-commit date not shown. — [mbatv/fullhouse-engine](https://github.com/mbatv/fullhouse-engine) (cached 23 Oct 2026)
- Portal contact: misha.batvinov@outlook.com. — [Portal](https://portal.fullhousehackathon.com/)
- The Fullhouse research notes are authored by Henry De Courcy Thompson. — [Research index](https://fullhousehackathon.com/research/)
- Social/contacts: X @fullhousehack, Discord invite KpK7WVnTds, email fullhousehackcontact@gmail.com. — [fullhousehackathon.com](https://fullhousehackathon.com)

### Gaps
- Other repos under uzlez, branch/tag lists beyond `main`, and fork list could not be enumerated (GitHub forks tab and API blocked).

## 3. Season 1: official rules and format

### Takeaway
Engine README says 6-max, 400-hand Swiss qualifier, top 64 to a single-elimination bracket finale. Finalists' accounts disagree with the README: they describe a cumulative-chips Swiss-style finals (800-hand matches) plus a final table, and an "International Championship". Treat the README bracket claim as unreliable for how finals actually ran.

### Cited Findings
- Limits per README: 2 s per action (auto-fold), no network, no file writes, **768 MB RAM** (not 256 MB as in the brief) and 0.5 CPU core; crashes auto-fold the hand; libraries eval7, numpy, scipy, treys, scikit-learn; Python 3.10; bans on LLM/external API calls, threads/async to dodge the timer, collusion, eval/exec/__import__ tricks; data/ read allowed at import time only; submission formats single file bot.py or a bundle. — local README of [uzlez/fullhouse-engine](https://github.com/uzlez/fullhouse-engine); 768 MB also confirmed by [advitrocks9/fullhouse-bot](https://github.com/advitrocks9/fullhouse-bot)
- Deadline 31 May 2026 23:59 UTC; qualifier 1 June: Swiss, 400 hands per match, 6-bot tables, ranked by cumulative chip delta, top 64 advance; patch window (one replacement bot, hand histories as JSON) between day 1 and day 5; finals 5 June UCL East, README says "single-elimination bracket", winner takes prize pool. README rationale: 400 hands lowers variance versus 200. — same README
- Prize pool: README/mbatv says £4,000; official /about/ and homepage say £6,000 (>£6,000). — [mbatv/fullhouse-engine](https://github.com/mbatv/fullhouse-engine); [/about/](https://fullhousehackathon.com/about/)
- Official stats: 600+ entrants, 50+ universities, 64 finalists (homepage); /about/ says 300+ bots submitted and 500+ competitors, five days, participants from Oxford, Cambridge, Imperial, UCL, KCL, finals streamed live, office tours as prize. — [homepage](https://fullhousehackathon.com), [/about/](https://fullhousehackathon.com/about/)
- Finalist ZealousEar's description: qualifier = two Swiss rounds (also "Qualifier I / II" in other write-ups); finals = fresh Swiss/cumulative competition, standings reset: Phase 1 "The Bubble" ~40 Swiss-paired 6-max matches of 800 hands, ranked by cumulative chips; Phase 2 final table. Finished top 40. — [ZealousEar/PokerBot README](https://github.com/ZealousEar/PokerBot)
- linxkon write-up: finals called "International Championship" (Emile Andrieu won); he finished 5th; he qualified around 28/64 context; analysed 36 matches / 21,273 hands from released histories. — [linxkon/hellopockerFH](https://github.com/linxkon/hellopockerFH)
- Advit Arora's leaderboard screenshot shows "15th of 64 in the international final"; entry name "Foldilocks". — [advitrocks9/fullhouse-bot](https://github.com/advitrocks9/fullhouse-bot)

### Inferences
- The "international final" naming suggests a separate UK/other split of finalists or a finals run in more than one bracket; the sources do not explain. The README's single-elimination claim conflicts with two finalists' accounts of cumulative Swiss, and with Note 04's focus on Swiss design.

### Gaps
- The full final leaderboard (names, universities, BB/100) is not on the open web in anything I reached: official pages show no leaderboard. Only fragments: Emile Andrieu won the International Championship; linxkon 5th; Advit Arora 15th (12th in qualifier); ZealousEar top 40; others "top 64". Emile Andrieu's bot, university and write-up not found.
- Winner "Hyperion" / Alexander Cristofoli: NO public page found in any search (several query variants). The LinkedIn post is not retrievable here. Note a possible conflict: linxkon credits Emile Andrieu as International Championship winner; the brief says Hyperion/Cristofoli won season 1. Possibly different brackets/titles, unresolved. Nothing public found on anything Cristofoli published since.

## 4. Season 1 write-ups and public bots

### Takeaway
Five public repos with real write-ups found; all MIT. Common thread among the top finishers: empirical A/B benchmarking, aggressive value-heavy play, and caution about overfitting to sparring pools.

### Cited Findings
- **linxkon/hellopockerFH** (5th, International Championship; 98 commits; Dutch finalist, "one of two"). Final bot v16_squeeze_C_metacap, an aggressive value-heavy rule-based bot (SafeTAG V4.1, GTO-style charts V6, range-aware equity V7, later versions). Final upgrades: postflop position fix, nut-region value sizing (full house+, nut flush, safe set at low SPR), premium squeeze (AA, KK, QQ, AKs), capped-line punishers (limp/min-raise/tiny-donk/river block-bet), raise sanitizer. Local confirmation 36.36 bb/100 vs 34.46 for v16_ship. Live: 36 matches, +433,707 chips, first place in 14/36, top-2 in 30/36, busts 17/36; 922 showdowns 476 W / 446 L; edge from "fast chip accumulation, not survival". Failed: board-aware range narrowing, fake-strength filters, broad value acceleration, c-bet pressure packages, read-driven exploit engine (V11), exploit overlays (V8/V9). Method: paired A/B on shared seeds, 10M+ simulated hands, 100+ variants, 30+ custom opponent models, floor rule against losing control fields. Lesson: robustness vs target distribution. Qualifier rank context ~28/64; also mentions a Sohu competition client. Same text mirrored at [lucashsu007-create/fullhouse-hackathon-write-up-repo](https://github.com/lucashsu007-create/fullhouse-hackathon-write-up-repo) (attributed 5th by a third party). — [linxkon/hellopockerFH README](https://github.com/linxkon/hellopockerFH)
- **advitrocks9/fullhouse-bot** (Advit Arora; 12th qualifier, 15th of 64 in international final): Deep CFR, external-sampling MCCFR, dueling advantage net, 51 features, 5 actions (fold, check/call, bet 50%, bet pot, all-in), pure-NumPy inference from data/deep_cfr_model.npz, push/fold chart at ≤12bb. Shipped v17 +22.41 bb/100 (95% CI +19.61 to +25.21; held-out +19.89) over higher-scoring unservable v23 (+23.73). Refuted v18 +12.39, v22 +10.48 (8-action menu), v24 +12.49. Lessons: representation changes were the only ones to beat baseline; adding actions without more traversal budget starved heads; gate on held-out pool. — [repo](https://github.com/advitrocks9/fullhouse-bot)
- **ZealousEar/PokerBot** (Farhad; top 40 in finals): hand-tuned near-Nash heuristic blueprint from public solver charts plus bounded frequency-based exploit overlay; post-finals patched main, original on `finals-as-submitted` branch; documents over-folding (marginal-tier fold 67.9% to 60.7% after CALL_EQUITY_BUFFER 0.03 to 0.015). Claims LBR exploitability caps as intended not verified. — [repo](https://github.com/ZealousEar/PokerBot)
- **txnujk09/fullhouse-poker-bot** (Tanuj Kakumani; top 64 of Swiss qualifier): Monte Carlo equity + per-opponent modelling, from-scratch MCCFR preflop solver (11M+ iterations) built but not shipped after A/B; 500-match deterministic benchmark; fixed a CPU-throttling timeout. Says finals single elimination. — [repo](https://github.com/txnujk09/fullhouse-poker-bot)
- **luv-barnwal/crimsonbot-fullhouse-poker-bot** (top 64): rules + precomputed preflop equity + 300-500 eval7 simulations, Bayesian raise-frequency model, survival mode below 20-40% stack. Key fix between Qualifier 1 and 2: stopped using pot odds for facing re-raises, used equity thresholds 0.68 (3-bet) and 0.75 (4-bet+), moving from 97th to top 10 in qualifier 2. — [repo](https://github.com/luv-barnwal/crimsonbot-fullhouse-poker-bot)
- **sridharadhrit-sudo/Fullhouse_poker_bot** (placement not stated): GTO-frequency preflop ranges, DQN (22 features, 9 actions), 4-archetype opponent model (VPIP/PFR/AF/WTSD), ICM-style stage modes; 5 commits. — [repo](https://github.com/sridharadhrit-sudo/Fullhouse_poker_bot)
- **rdimitrescu/fullhouse-bot-arena** (fork of mbatv engine; Romanian students' elective): own bots (Harvey opponent-modelling, Alex Monte Carlo vs ranges, Serban equity-vs-random) and a TUI, plus unmodified copies of finalist bots as opponents (lucashsu007, advitrocks9 [not working], zealousear, txnujk09, luv-barnwal). Useful as a ready arena of real season-1 bots. — [repo](https://github.com/rdimitrescu/fullhouse-bot-arena)
- Other search hits mentioned but not read: github.com/mbatv/fullhouse-engine forks (33, not listed), "No Limit 2026" 200-team poker-bot tournament (Singapore LinkedIn post, different event) — [search hit](https://sg.linkedin.com/in/haroldtankw); Harvard "OpenAI, Sequoia and Citadel $100K Poker Bot Tournament" ([vc.ru](https://vc.ru/id5538919/3257945-turnir-po-pokeru-v-garvarde), [Harvard Crimson](https://www.thecrimson.com/article/2026/11/12/poker-tournament-regional/)); arXiv 2605.30094 PokerSkill (LLM heads-up agent; no Fullhouse link per fetch) — [arXiv](https://arxiv.org/html/2605.30094v1).

### Inferences
- Winners and near-winners differ in style: finalists with rule-based aggression (linxkon) and Deep CFR (Advit) both placed top 15; heavy exploit layers were repeatedly rejected by linxkon but are Hyperion's reported core idea. The qualifier field was "mostly weak" per ZealousEar, so exploitation paid early; finals field strong.

### Gaps
- No Medium/Substack/blog, YouTube or Reddit/HN write-ups of season 1 found. Society articles (Imperial, UCL, etc.): none found.
- Full fork network (33 forks of mbatv, unknown for uzlez) not enumerable here; only rdimitrescu's fork examined. A GitHub-account-based search (advitrocks9, linxkon, ZealousEar, lucashsu007, txnujk09, luv-barnwal, sridharadhrit-sudo repos) is the extent of public bot code found. Clone of those repos was not done (READMEs read via raw.githubusercontent only; no source files inspected).
- Memory: could not verify "256 MB" from the brief; sources say 768 MB.
