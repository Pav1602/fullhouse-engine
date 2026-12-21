# Sequoia x Citadel Securities (x OpenAI) "No Limit" pokerbot tournament, Nov 2026

## 1. Identity, organisers, dates, eligibility, entrants, prizes

### Takeaway
The event is "No Limit: A Bot Building Tournament" (Nov 2026), hosted by Sequoia Capital, Citadel Securities and OpenAI. It is NOT a long-horizon bot contest like Fullhouse: teams of 1-2 get 60 minutes to build a Python bot (using coding agents) for a poker variant revealed only at the start, then six scored rounds run 20 minutes apart. Winner: solo MIT entrant @artemsaraiev ($100k).

### Cited Findings
- Official page and rules: pokerbot.sequoiacap.com; official rules at pokerbot.sequoiacap.com/rules.html; contact pokerbot@sequoiacap.com — [Rules](https://pokerbot.sequoiacap.com/rules.html), [Event page](https://pokerbot.sequoiacap.com)
- Announcement: "No Limit: a bot building tournament hosted by Sequoia, Citadel Securities and OpenAI. Teams of 1 or 2 get 60 minutes to build a pokerbot from scratch. Agents play thousands of games across six scored rounds." — [Sequoia on X](https://x.com/sequoia/status/2115111389501218868) (title only visible via search; X blocks fetch)
- Dates (per a Digg summary of the announcement): regionals Bay Area 6 Nov, Boston 9 Nov, Pittsburgh 12 Nov; San Francisco final 15 Nov 2026. Application deadlines 3/6/9 Nov — [Digg](https://digg.com/ai/smdduv3c). Harvard Crimson (published 12 Nov) says Boston regional held "Monday" at Harvard's David Rubenstein Treehouse — [Crimson](https://www.thecrimson.com/article/2026/11/12/poker-tournament-regional/). Note: Monday would be 9 Nov, consistent. Team avalon write-up is dated 2026-11-06 for the Bay Area event — [avalon repo](https://github.com/dylann4500/NO-LIMIT). Bay Area regional was on a Friday night per Sequoia: "150 teams, 240+ students, 20+ universities" — [Sequoia on X](https://x.com/sequoia/status/2119839104733200785) (snippet only).
- Origin: Sequoia partner Abhishek Malani (Harvard '22) proposed it, inspired by tournaments in Harvard COMPSCI 136 (David Parkes). Malani: "It's not like we're recruiting." — [Crimson](https://www.thecrimson.com/article/2026/11/12/poker-tournament-regional/). RuntimeWire says the application process also helps sponsors identify student developers — [RuntimeWire](https://runtimewire.com/article/sequoia-offers-100-000-to-the-winning-student-pokerbot-team)
- Eligibility: official rules say currently enrolled students at any US OR CANADIAN university, or class of 2025/2026 grads of those; age 18+ (or parental consent for regionals); teams of 1-2; free; finals invite-only — [Rules](https://pokerbot.sequoiacap.com/rules.html). Digg/X announcement summary says US only (US universities) — [Digg](https://digg.com/ai/smdduv3c). Conflict: the official rules page is the more authoritative; it allows Canada. UK is not eligible either way.
- Prizes: each regional's top 5 teams get $5,000 per team and advance, plus up to 5 wildcards; finals $100,000 / $50,000 / $25,000 for 1st/2nd/3rd, split between teammates; travel covered for top teams — [Rules](https://pokerbot.sequoiacap.com/rules.html). One post cites "over $250K in prizes" — [Digg](https://digg.com/ai/smdduv3c)
- Entrants: Sequoia reported 7,000+ applications, 700+ participants across three regionals, 1.5 billion poker hands — [Digg](https://digg.com/ai/j8g1n1p2). Crimson/vc.ru reported "more than 10,000" applications and 330+ students at Boston, with organisers having released no official stats — [Crimson](https://www.thecrimson.com/article/2026/11/12/poker-tournament-regional/), [vc.ru](https://vc.ru/id5538919/3257945-turnir-po-pokeru-v-garvarde). Conflict (7,000+ vs 10,000+); prefer Sequoia's own 7,000+. A LinkedIn post title refers to "the 200-team poker-bot tournament" — [Harold Tan LinkedIn](https://sg.linkedin.com/in/haroldtankw) (title only).
- Side event: charity poker tournament at the finals (1. Noam Brown, 2. Michael Barry, 3. Jason Koon); proceeds to Khan Academy per Digg — [Digg](https://digg.com/ai/j8g1n1p2). Noam Brown recorded a Sequoia podcast live at the finals — [Sequoia podcast](https://sequoiacap.com/podcast/openai%E2%80%99s-noam-brown-why-game-theory-didn%E2%80%99t-lead-to-general-intelligence-(live-at-no-limit-finals))
- Sequoia PSA tweet: "You don't need to be a poker pro... The starter kit handles the rules and the ICM math. You bring the creativity and strategy." — [Sequoia on X](https://x.com/sequoia/status/2117313159342268468) (snippet only). A Boston participant (Juliana Li) said "You can do pretty well with no idea what the poker variant even is" and that top teams did most research beforehand — [Crimson](https://www.thecrimson.com/article/2026/11/12/poker-tournament-regional/)

### Inferences
- Name search "Sequoia x Citadel" was right: the event is the same one; OpenAI is the third host, and it is Citadel Securities (not Citadel the hedge fund).
- This is a very different contest from Fullhouse (build-in-an-hour vs weeks of development), so lessons transfer mainly on strategy/scoring design, not on workflow.

### Gaps
- No official press release or Sequoia blog post fetched (X blocked; sequoiacap.com/pokerbot-style post not found). Exact finals date confirmed only as 15 Nov via Digg, Crimson and vc.ru.
- Whether Canada was truly eligible in practice (rules say yes; announcement tweet summary says US).

## 2. Game format and technical rules

### Takeaway
8-bot sit-and-go tournaments, 2,000 chips, blinds 10/20 rising every 25 hands, 200-hand cap with ICM split, points by finishing place, 1 ms per decision, Python, offline-only, variant secret until build starts. Variant at the Bay Area regional: three-hole-card hold'em with post-flop discard-one/expose-one.

### Cited Findings
- Table: 8 bots per sit-and-go; empty seats filled by copies of submitted bots that earn no points; 2,000 starting chips; blinds 10/20, up every 25 hands; ends when one bot has all chips or after 200 hands, then remaining points split by ICM — [Rules](https://pokerbot.sequoiacap.com/rules.html)
- Six scored tournaments T1-T6, each 10,000 tables, starting 20 minutes apart after the 60-min build; later rounds weighted (T1 x1 ... T6 x6); round score = average points per table; tie-break challenge announced by organiser — [Rules](https://pokerbot.sequoiacap.com/rules.html)
- Teams can keep submitting after the first hour: one bot per 5 minutes, active bot frozen at the start of each scored tournament — [Rules](https://pokerbot.sequoiacap.com/rules.html), [Zeniteq](https://www.zeniteq.com/sequoia-and-openai-open-a-100k-pokerbot-tournament-6aycef)
- Limits: 1 ms per decision; error/timeout = auto fold (or check if free); 100 MB file limit; sandbox, no network; state resets each table; opponents anonymised — [Rules](https://pokerbot.sequoiacap.com/rules.html). Team avalon reports a 100 ms time bank on top of 1 ms in live play (upload test had none) — [avalon repo](https://github.com/dylann4500/NO-LIMIT)
- LLMs: teams may use coding agents (Astra and Codex named) and public docs to build; submitted bots may NOT call OpenAI tools/external APIs at play time — [Zeniteq](https://www.zeniteq.com/sequoia-and-openai-open-a-100k-pokerbot-tournament-6aycef), [RuntimeWire](https://runtimewire.com/article/sequoia-offers-100-000-to-the-winning-student-pokerbot-team)
- Scoring: avalon reports 50/30/20 points for 1st/2nd/3rd — [avalon repo](https://github.com/dylann4500/NO-LIMIT); the rules say distribution is set per variant — [Rules](https://pokerbot.sequoiacap.com/rules.html). Zeniteq mentions a separate "Castle Challenge" (head-to-head castle points; 9/4/2/0 points by four-player finish); the rules page does not mention it — [Zeniteq](https://www.zeniteq.com/sequoia-and-openai-open-a-100k-pokerbot-tournament-6aycef). Sequoia tweeted a live "Castle Challenge" leaderboard updated every 15 minutes — [Sequoia on X](https://x.com/sequoia/status/2115486256041963847) (snippet only). Unclear whether this was a separate pre-event/side game.
- Starter kit: Python `Agent` template, local simulator, ICM calculator, payout structure and blind schedule. The kit is organiser-provided; a public repo contains it in a `kit/` folder (SDK, engine, rules, examples, hand-history reader) — [nnicholas-c repo](https://github.com/nnicholas-c/poker_sequoia). No official GitHub link found.
- Bay Area regional variant (`flop_discard_reveal`): three hole cards; after the flop each live player discards one face down and exposes one retained card; the third stays hidden; showdown uses two retained cards plus board — [nnicholas-c repo](https://github.com/nnicholas-c/poker_sequoia), [avalon repo](https://github.com/dylann4500/NO-LIMIT), [Gabo-szhj repo](https://github.com/Gabo-szhj/poker_bot_nolimit); Sequoia tweet: "Hold 'em with three hole cards, post-flop discard one card, expose one to the table" — [Sequoia on X](https://x.com/sequoia/status/2119839104733200785)
- A different repo describes "an eight-player no-limit hold'em variant with a five-card flop auction" (possibly the Boston or Pittsburgh variant, or a guess) — [AlexPha45 repo](https://github.com/AlexPha45/No-Limit-Pokerbots). Unconfirmed; the repo does not state which regional.
- Heads-up and 50/100 blind exhibits on the official page are illustrations — [Event page](https://pokerbot.sequoiacap.com)

### Inferences
- Because the variant is novel and the clock is 1 ms, winners must have precomputed lookup tables and an adapter layer, and good ICM handling. Fullhouse (6-max, 2 s) rewards real-time computation far more.
- Points tournaments with ICM scoring reward survival/risk management over raw chip EV.

### Gaps
- Variants for the Boston/Pittsburgh regionals and the final are not confirmed by any primary source I could read.
- Official starter-kit repo link not found.

## 3. Results

### Takeaway
1st: @artemsaraiev (solo, MIT; had been only 5th at his regional). 2nd: wildcard team "Hotwheels". 3rd: "BHTG". Team avalon placed 6th of 148 in the Bay Area event.

### Cited Findings
- Final podium as above, "leapfrogging the rest of the field" — [Digg](https://digg.com/ai/j8g1n1p2) (secondhand summary of Sequoia posts; original X post not fetched). Digg says Artem was 5th at the Boston regional (one Digg summary says MIT solo entrant, 5th at "a regional").
- Team avalon (#avalon4L): 6th of 148, 376.71 weighted points at the Bay Area regional — [avalon repo](https://github.com/dylann4500/NO-LIMIT)
- Kingmaker prize at No Limit 2026 won by Harold Tan and Sebastian Verslycke (LinkedIn post title) — [LinkedIn](https://sg.linkedin.com/in/haroldtankw); another LinkedIn post "poker bot made the finals" — [LinkedIn akbw](https://www.linkedin.com/in/akbw). Neither page could be read (LinkedIn blocks WebFetch and the cloud browser's denylist).

### Inferences
- Winner's 5th-to-1st jump suggests the finals were high variance or that he iterated heavily between rounds (rounds allow resubmits).

### Gaps
- Winner's school year/location details, and any write-up by him, not found. Regional winners and top-5 lists not found. Where finalists are from beyond MIT: not found.

## 4. Approaches and meta (write-ups, repos, talks)

### Takeaway
Every public write-up converges on: precomputed tables (preflop percentile/equity, ICM jam-fold charts), exact ICM scoring logic, cheap Monte Carlo or lookup postflop under 1 ms, and light opponent tracking. No public CFR-blueprint winner. Key real-field lessons from avalon: judge changes on real hand data, unit-test ICM, local self-play against own old bots misleads.

### Cited Findings
- Team avalon (6th/148, Bay Area): preflop via precomputed 3-card percentile/equity tables; postflop Monte Carlo equity against each opponent's visible-plus-hidden range with fold rules and an ICM mask; features behind flags. Best round was R3 (19.05 pts/table, x3 weight), credited to flop and turn fold rules; R6 dipped, attributed mostly to the field. Lessons: judge changes on real-field hand data early; unit-test every library function a decision depends on; local wins against your own old bots mean little; a library ICM function scored a busted stack as zero, making the bot fold profitable heads-up calls in R4 and R5, fixed by limiting the mask to 4-5 players alive — [avalon repo](https://github.com/dylann4500/NO-LIMIT)
- Gabo-szhj bot: heuristic, "not a solver and does not play GTO"; precomputed 3-card preflop ranking, position/stack/payout-aware betting, per-table seat stats, exact river calculator; no results claimed — [repo](https://github.com/Gabo-szhj/poker_bot_nolimit)
- nnicholas-c/poker_sequoia (Nicholas, Kevin, Claude): stateless bots, in-process arena/league that promotes the winner to the active upload, 169-class preflop equity table generator; no results reported — [repo](https://github.com/nnicholas-c/poker_sequoia)
- AlexPha45: precomputed hand-class percentiles, auction shares, ICM-aware calls, post-flop equity (exact river, bounded Monte Carlo on flop/turn); two modes (mathematical vs exploitative per-table tracker); simulated 1,000 iterations (144,206 hands): 29.97% of tables paid out, 2.15% first place, mean 8.09 points; bug found: BB-call option caused limping — [repo](https://github.com/AlexPha45/No-Limit-Pokerbots)
- twinbrian/pokerbots: Python backbone with variant-aware evaluator, equity tables, offline-solved ICM jam/fold charts, opponent tracker, "lock mode" tightening near hand cap; regenerate tables on contest day. Simulated 60.6 pts/table vs "expected" field (fair share 31.9), first 43%; live timing median 27 us, max 583 us; tuner adopted 0 of 24 candidate changes — [repo](https://github.com/twinbrian/pokerbots)
- shehral/nolimit-pokerbot: Nash push/fold core (push/fold at <=20bb, or 12bb with 2+ paid places), exact Malmuth-Harville ICM, precomputed ICM tables, Beta-binomial opponent model (VPIP/jam stats, shrunk to priors, ranges adjusted within 0.5x-2x); no Monte Carlo at decision time; fallback chain to check/fold; v2 beat v0 in every simulated field (e.g. 2.111 vs 1.857 in T1-like); 0 timeouts in 13M decisions; slowest 226.9 us — [repo](https://github.com/shehral/nolimit-pokerbot)
- hyattc1/hyperion (did not enter): tables precomputed offline, lookups at decision time, SafeBot wrapper enforcing the clock; a timing governor cut timeouts against strong fields from ~15% to ~2% in strict simulation; 27 guessed variants (short deck, Omaha, bounties) — [repo](https://github.com/hyattc1/hyperion)
- aj002fr/poker_bot (practice engine): offline CFR blueprint + exploitation layer; final bot beat blueprint by +2.10 points [+1.44, +2.75], deployed timing p99 361 us, 0.010% bot-caused timeouts; engine uses PokerKit — [repo](https://github.com/aj002fr/poker_bot)
- aniketxdey/pokerbots: mock engine with 45 variants and 42 ported open-source bots; "SF Contender" 36.4 pts/table vs field avg 12.5, first 70.6% (self-simulated). Notes the 1 ms limit is noisy on loaded machines — [repo](https://github.com/aniketxdey/pokerbots)
- Meta/commentary: Noam Brown (on the Sequoia podcast recorded at the finals) said a CFR self-play + k-means abstraction start could give "a half-decent pokerbot" in about an hour, but for a multiplayer short-clock format he'd "probably go for an exploitation-based approach"; no model could yet build a full pokerbot autonomously, though Astra can produce a strong river solver from one prompt — [Sequoia podcast](https://sequoiacap.com/podcast/openai%E2%80%99s-noam-brown-why-game-theory-didn%E2%80%99t-lead-to-general-intelligence-(live-at-no-limit-finals))

### Inferences
- The field evidently clustered on "precomputed + ICM + light stats". Edges likely came from (a) correct ICM at the 8-way/200-hand cap, (b) per-round iteration on real hand histories, (c) not crashing on the 1 ms limit.
- The winner's actual approach is unknown; do not assume it was solver-based.

### Gaps
- No winner (Artem Saraiev) or runner-up (Hotwheels, BHTG) write-up found. No HN/Reddit threads found. No YouTube found. X threads and LinkedIn posts of participants could not be read (robots/denylist). Recommend the Chrome-profile agent open linkedin.com/in/akbw, /in/haroldtankw, /in/johnnyy7777, /in/darentwh and search X for "No Limit" pokerbot.

## 5. Organiser commentary and field statistics

### Takeaway
Little post-mortem data public: only headline numbers.

### Cited Findings
- 7,000+ applications, 700+ participants, 1.5 billion hands — [Digg](https://digg.com/ai/j8g1n1p2). Bay Area: 150 teams, 240+ students, 20+ universities — [Sequoia on X](https://x.com/sequoia/status/2119839104733200785)
- Organisers stated errors/timeouts cause fold/check — [Rules](https://pokerbot.sequoiacap.com/rules.html). Practice-sim authors report timeout rates of ~15% for heavy bots under strict timing (hyperion) — self-reported, not field data.

### Gaps
- No heuristic vs solver share, crash/timeout rates for the real field. Not found.

## 6. Other firm-sponsored poker-bot contests (2025-2026)

### Cited Findings
- CMU PokerAI 2025 (Data Science Club, sponsored by Jump Trading), 22-29 Mar 2025: short-deck hold'em with redraw-once, 1v1 ELO ladder then round-robin of top 12, $6,000 prizes, Python 3.12, pretrained models allowed — [slides](https://docs.google.com/presentation/d/14iDHopipj4dRjjb_u8xQQNbWMWBLnH8NmquFvaIE6qI/htmlpresent); 2026 edition page: [CMU AI Poker Tournament](https://cmudsc.netlify.app/pokerai-2026) (not read).
- Applied Compute x ValsAI hackathon: LLM poker agents, same model and 24 hours per team; one team found a deterministic Python script beat the LLM and distilled it into the model; winner reportedly distilled hints into weights (organiser claim, unverified) — [Digg](https://digg.com/ai/xbbeph9f)
- UK quant poker hackathon sponsored by Jane Street, SIG, Quadrature, £4,000+ prize: probably the Fullhouse event itself (date/organiser not given) — [cnyes](https://hao.cnyes.com/post/247721)
- Husky Hold'em Benchmark (NeurIPS 2025): can LLMs design competitive poker bots (relevant to LLM-written bots) — [NeurIPS](https://neurips.cc/virtual/2025/122372) (abstract not read)
- MIT Pokerbots (long-running; Noam Brown won 2014/2015) — [Brown bio via Sequoia podcast](https://sequoiacap.com/podcast/openai%E2%80%99s-noam-brown-why-game-theory-didn%E2%80%99t-lead-to-general-intelligence-(live-at-no-limit-finals)); GTO Wizard's mitpoker-2024 repo — [GitHub](https://github.com/gtowizard-ai/mitpoker-2024)
- Overbet.ai (Ross Rheingans-Yoo, Max Chiswick): AI poker agent arena/courses, not firm-sponsored contest — [deck](https://docs.google.com/presentation/d/1_BHejt6auvFvYHbQQz_ND-pD21J3AEf5YxBPIixa38I/htmlpresent)
- All-AI LLM poker battle won by OpenAI o3 (Nov 2025) — [PokerNews](https://www.pokernews.com/news/2025/11/poker-bot-battle-results-49971.htm) (not read)

### Gaps
- Citadel Securities' own trading invitational and Jane Street/IMC events are not poker bot contests; not pursued. Several items above were only identified from search snippets.
