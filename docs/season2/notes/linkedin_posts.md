# LinkedIn research: Fullhouse Hackathon (UK) and No Limit (Sequoia / Citadel Securities / OpenAI)

Browser used: Claude desktop app built-in browser (LinkedIn already signed in). Read-only; no likes, comments or follows. Collected 15 Dec 2026. Relative dates on LinkedIn are approximate ("6mo" = about June 2026).

## Summary (15 lines)
1. Fullhouse Season 2 ("FullHouse 2027") has two events: London in Q1 2027 and Munich in Q2 2027. Registration opened about a month ago (org page post). Prizes are "bigger than ever" with "new challenges" and "a fresh twist", but no format details, dates, or prize figures were published on LinkedIn.
2. Season 2 sponsors announced so far: Teza Technologies (headline), Wintermute (Partner), Jane Street (Supporter), D. E. Shaw (Partner). Season 1 had Quadrature, Jane Street, SIG, Five Rings, QRT, Teza, Jump, Da Vinci.
3. The US event is called "No Limit" (Sequoia Capital + Citadel Securities + OpenAI). Format: students get a poker variant revealed on the day and have 60 minutes to build a Python bot (AI coding tools allowed, bots can be updated between rounds), 1 ms per decision, offline; thousands of randomly seated games, 6 rounds each worth more than the last.
4. No Limit results: 7,000+ applicants, 700+ participants, 3 regionals (Bay Area, Boston, Pittsburgh), 1.5 billion hands. Winner of the $100K final: solo player Artem Saraiev (MIT), who was only 5th at the Boston regional. 2nd Hotwheels ($50K, wildcard), 3rd BHTG ($25K).
5. The Bay Area regional variant (6 Nov): 3 hole cards, discard one after the flop, show one of the two kept, 8-player tables. Winners "2 Curry" said reading the shown card was the key; a pair wins an 8-way all-in only 5.1% in that variant vs 11.1% in normal hold'em.
6. Fullhouse S1 winner Hyperion (Alexander Cristofoli, Imperial, UK 1st, GBP 3,000). I could NOT find his own post about Hyperion on LinkedIn after several searches. Only the organiser result post names him.
7. The organisers say S1 entrants used "custom CFR solvers, hand-tuned exploit logic, 800-million-hand self-play tests".
8. Season 1 limits (Arnav Prasad post): 2 seconds per decision, half a CPU core, 768 MB RAM, Python, Swiss pairings, two qualifier rounds then top 64 to live finals.
9. Most useful technical finding (Timo Janssen, 4th international): across the field every tier folds far more than the ~50% minimum defence frequency (top 64 fold about 87% to 3-bets), so light 3-bets with blocker-gated bluffs and 4-bets to defend opens were profitable.
10. Owen Freeman (21st in finals) found winning bots called about 8% of the time vs his 28%; fix was raise-or-fold defaults, position-aware blind steals. Used eval7, about 500 sims per decision.
11. Arnav Prasad (14th): range-based opponent modelling plus Monte Carlo equity against estimated range; fixed "stacking off weak hands" leak found from hand histories.
12. Farhad Chichgar (Thorp, finalist): GTO baseline plus capped opponent adaptation; failed in finals by over-folding against strong balanced bots. Public GitHub exists (link behind lnkd.in/eCYeVYUP); Timo's repo behind lnkd.in/ecTpB5U6.
13. Common thread: winners used the hand-history logs from the qualifier rounds to find leaks and exploit the field, not pure theory. The field is weak and over-folds.
14. Other 2026 events: IIT Pokerbots 2026 (Jane Street, 2,000+ registrations, Anaconda Hold'em final), MIT Pokerbots mentioned in passing.
15. Blockers: LinkedIn search is fuzzy (autocorrects "Fullhouse" to "full house", long queries return nothing). Post-level URLs are not exposed in search results, so most posts are cited by search or org page, not permalink. I did not expand comment sections (time), so Q&A in comments is not captured.

---

# Fullhouse Hackathon (UK)

## Org page: Fullhouse Hackathon
URL: https://www.linkedin.com/company/fullhouse-hackathon/posts/?feedView=all (1.2K followers, London, 2-10 employees, tagline "The UK's first poker bot hackathon"). Website quoted in a 2026 post: fullhousehackathon.com.

### Org post: "Fullhouse Season 2 is coming" (about 2 months ago, mid Oct 2026)
- Season 1: 500+ students from 25+ universities, prize pool "GBP 6,000+", some competitors received offers or fast-tracked interviews.
- Season 2: more firms, bigger prizes, new challenges, a second event in Munich. New website live; register interest via link in comments.

### Org post: "FULLHOUSE 2027 - REGISTRATIONS ARE LIVE" (about 1 month ago)
- London Q1 2027, Munich Q2 2027. "A fresh twist on the competition", cash prizes, big quant names, unspecified "surprises". Discord for announcements (link in comments).

### Org post: "Citadel just copied our agentic poker competition" (about 1 month ago, with Henry De Courcy Thompson, cofounder)
- Jokes about No Limit being announced (Sequoia + OpenAI, $100,000 grand prize). Says it brought a flood of pre-registrations; recommends UK/EU people use Fullhouse. Sponsor announcements to follow.

### Org post: Teza Technologies headline sponsor (about 2 weeks ago)
- Teza (founded 2009 by Dr Misha Malyshev, ex-Citadel HFT head) is the headline sponsor for S2, supporting both London and Munich "with bigger prizes than ever, and new challenges".

### Org post: Wintermute Partner (about 2 weeks ago)
- Crypto market maker, founded London 2017. Mentions recent expansion into prediction markets. Registrations open for London and Munich.

### Org post: Jane Street Supporter (about 1 week ago)
- Jane Street joins as Supporter for FullHouse 2027. Mentions its game Figgie and puzzles. 275+ reactions.

### Org post: D. E. Shaw Partner (about 1 week ago)
- D. E. Shaw Group joins as Partner. Registrations open for London and Munich.

### Org post: "Fullhouse 2026 - what a night" (about 6 months ago, June 2026)
- 500+ entries from 30+ universities (UK, Europe, US, Australia); two qualifier rounds; about 600,000 hands; 64 finalists each played about 40 Swiss matches; top 6 contested the Final Table (last bot standing wins); about 100 people at UCL East Marshgate.
- UK Championship: 1st Alexander Cristofoli (Imperial), Hyperion, GBP 3,000; 2nd Nathan Jones (Oxford), Oxvard, GBP 2,000; 3rd Clarke Chong (Imperial), goku, GBP 1,000.
- International Championship: 1st Emile Andrieu (CentraleSupelec) CallMeMaybe; 2nd Leke Mogaji (Trinity College Dublin) Lekemog; 3rd Ziad El Arari (Paris Dauphine) jotaroZAWARUDO.
- Final leaderboard and every match replay were put online. Entrants built "custom CFR solvers, hand-tuned exploit logic, 800-million-hand self-play tests".

### Org post: Teza sponsor spotlight (about 6 months ago)
- Event dates 1-5 June, UCL East. Nothing technical.

### Org post, 7 months ago: Registration open (S1)
- About 400 builders, Swiss-paired Texas Hold'em, prize pool GBP 4,000+ at the time (later stated GBP 6,000+), sponsors Quadrature, Jane Street, Teza, Five Rings, SIG. Registration at fullhousehackathon.com.

## Post: Mykhailo (Misha) Batvinov (UCL BSc Economics; organiser/engine author), "Three months ago... an idea in my notes" (about 6 months ago)
URL: reposted on the org page (see above).
- He wrote the engine, infrastructure, portal. Tournament: Python bots, Swiss pairings, every bot sandboxed, every decision logged. 500 registrations; finals at UCL East with 90+ people and eight firms.

## Post: Mykhailo Batvinov, "The world's biggest market maker just entered our space" (about 1 month ago)
URL: via search "pokerbots 2026 competition" (permalink not captured).
- Says he approached Citadel Securities last year and got no reply; they then launched the 60-minute pokerbot event. Says the hard part is separating skill from luck, which needs large game volume. S2: more firms, bigger prizes, new challenges, Munich, aimed at "statistically meaningful" scale. Claims students filtered out at CV screening were hired off the leaderboard.

## Post: Kaden Myhill (sixth form student), "participating in the Fullhouse Hackathon 2027" (about 1 week ago)
- Says sponsors include Jane Street, Wintermute, Teza, D. E. Shaw. London Q1 2027, Munich Q2 2027. Sixth formers apparently eligible (he is one). Competition described as algorithmic poker bots in front of top quant firms.

## Post: Timo Janssen (Frankfurt School / Deutsche Asset Management), 4th in International Final (about 6 months ago)
URL: lnkd.in/ecTpB5U6 is the GitHub repo link he gave ("Detailed GitHub Repo"); post permalink not captured. 180 reactions, 14 comments (comments NOT read).
- 300+ bots, two qualifiers, one live final.
- v1: tight-aggressive base on Monte Carlo equity; board-blind (scored on preflop equity, did not re-rank opponent range when the board changed). Rank #28 of 300+.
- v2: board-texture awareness; per-opponent reads from public action logs (3-bet frequency, fold-to-bet, c-bet %); stopped paying off obvious flushes; adjusted bet sizing to opponent. Rank #14, qualified.
- v3: stopped tuning the bot and analysed field logs. Every tier folds well above the ~50% minimum defence frequency; the top 64 fold about 87% (about 35 points beyond). Bot 3-bets light into this with blocker-gated bluffs and 4-bets to defend its own opens, staying disciplined elsewhere. Final: 4th.

## Post: Owen Freeman (Teza trading ops developer), 21st in finals (about 6 months ago)
- First qualifier 186th; second qualifier 45th; finals 21st.
- Pulled all hand histories (about 48 matches), wrote scripts for action distributions. Found his bot folded to bets it should have raised through, called 28% of the time while winning bots were about 8%, and went too deep with medium hands.
- Fix: rebuilt postflop framework, cut call rate, raised more in position, fold-by-default where it bled chips, "raise or fold" defaults, position-aware stealing in unopened late-position pots.
- Final bot: Monte Carlo equity with eval7 (about 500 sims per decision, about 10 ms), live opponent model of fold frequency and aggression factor per seat, SPR-aware commitment thresholds, 2 second hard limit, no network.

## Post: Arnav Prasad (Imperial CS), top 15 / 14th in finals (about 6 months ago)
- Constraints: 2 seconds per decision, half a CPU core, 768 MB RAM. 500+ bots, two rounds, top 64 to UCL East.
- Core idea: estimate each opponent's range from live actions (bet sizing, aggression, 3-bet tendency), then Monte Carlo equity against that range, not random cards. Classified opponents as maniacs, nits, calling stations and adapted.
- Process: downloaded raw qualifier hand histories, reconstructed matches; nearly all losses came from about two hands per match where it stacked off weak hands into stronger opponents. Qualifier seed 74th, finals seed 31st, finished 14th on the day.

## Post: Aditya Aggarwal (Imperial), top 80 of 500 (about 5 months ago)
- Dynamic profiling engine in Python tracking betting frequencies: calls more against reckless players to catch bluffs; widens opening range to steal blinds against passive tables; bet sizing from continuous-probability simulations and stack-to-pot ratios.

## Post: Farhad Chichgar (Bristol MSc FinTech), finalist, bot "Thorp" (about 6 months ago)
URL of his GitHub behind lnkd.in/eCYeVYUP (not resolved). 7 comments (not read).
- Reasoned the early field would be weak (one-shot LLM submissions, simple GTO attempts); built a throwaway naive bot and surveyed public Fullhouse repos to gauge the field.
- R1 was a deliberately simple GTO-based baseline to clear the early field and collect hand data; R2 added an opponent-modelling layer adjusting estimates of opponents' likely hands.
- Thorp adapted looser vs loose and tighter vs cautious, with a hard cap on drift from the baseline.
- Failed in finals: too cautious under pressure, folded too often in close spots; stronger balanced bots exploited the over-folding. Later patched version widens bluff-catching range.

## Post: Zichuan Zou (Melbourne), bot "alan", 8th International (about 6 months ago)
- No technical detail; competed remotely.

## Not found
- Alexander Cristofoli's own post about Hyperion: searched "Hyperion poker bot Fullhouse", "Cristofoli Hyperion poker", "Hyperion poker bot Imperial". Nothing surfaced. Likely it is not indexed by LinkedIn search or he did not post. Suggest searching his profile Activity tab directly or GitHub.
- No posts by Oxvard (Nathan Jones), goku (Clarke Chong) or the international winners were found.
- Searches for sponsor (Quadrature, Jane Street, SIG) posts about the event: none surfaced beyond org posts.

---

# No Limit (Sequoia Capital, Citadel Securities, OpenAI)

## Official names and format (Sequoia post, about 1 month ago; Luca Lacharlotte summary citing the official rules)
- Name: "No Limit" bot building tournament. Hosts: Sequoia Capital, Citadel Securities, OpenAI. Contact people named in posts: Eunice Chang and Abhishek Malani (organisers).
- Teams of one or two; poker variant revealed at the start; 60 minutes to build a bot (AI coding tools allowed, "OpenAI's Astra" mentioned by a participant as the coding agent); bots run offline in Python, one millisecond per decision; bots can be updated between rounds; thousands of randomly seated games across 6 rounds, later rounds count more.
- Regionals in person: Bay Area (applications closed 3 Nov; event 6 Nov in Menlo Park), Boston (applications 6 Nov; at Harvard), Pittsburgh (applications 9 Nov; Carnegie Music Hall). Top 5 per regional went to the SF finals plus wildcards (Hotwheels). Eligibility: current students at US/Canadian universities, class of 2025 and 2026 graduates. Free to enter. Optional profile sharing for recruiting.
- Prize: $100,000 grand prize; 2nd $50K; 3rd $25K.

## Sequoia result posts (about 3-4 weeks ago)
- 700+ participants, 7,000+ applications, 3 regionals, 1.5 billion hands. Winner Artem Saraiev (MIT), solo, 5th at Boston regional. 2nd Hotwheels (wildcard entrant), 3rd BHTG. Finals field about 21 teams.
- Charity poker side event for Khan Academy: Noam Brown (OpenAI) won, Michael Barry (Factory) 2nd, Jason Koon 3rd.

## Participant posts
- Ishan Vannadil (UC Berkeley): team "2 Curry" won the Bay Area regional (1st of 148 teams). Variant: each player shows one of their cards partway through the hand; working out what opponents signalled with that card was a big part of winning. Did not do as well at finals; stressed adapting round to round.
- Tony Chow (Berkeley, team Boji Club, with Kellen Xue): same Bay Area regional; 8-player tables, 1 ms per decision. Variant: three hole cards, discard one after the flop, show one of the two kept. A pair wins an eight-way all-in 5.1% (vs 11.1% in normal hold'em); two pair or better on flop 15.5% vs 7.6%, so one pair becomes a calling hand. Opponent's shown card is free information; hiding the card that makes your own hand is free defence. Lessons: speed is a design constraint, practice rounds every 10 minutes so you need a working bot early to collect data, trust results over theory.
- Aarogya R. (Harvard, team Magnus RLsen with Daniel Potapo): 6th of 231 at Boston, 7th at finals.
- Bianca Rosini (Wellesley) and Carlos Sanchez: Boston regional, top third of about 200 teams; compared with MIT Pokerbots (this was one hour); limited test opportunities made choosing which version to submit a decision problem; used AI coding agents.
- Noam Brodetzki (CMU): lost time to an API key deleting itself and to an AI agent claiming it had made changes while returning the same file (lesson: verify agent output).
- Mingyu Kang (Purdue): Pittsburgh regional; 100,000+ simulated games, live-patching strategy between waves.
- Marc Manara (OpenAI Startups) post: confirms regionals Pittsburgh, Boston, Bay Area; finals in SF.

---

# Other 2026 poker-bot events
- IIT Pokerbots 2026 (Quant Guild IIT Madras, title sponsor Jane Street): 2,000+ registrations, 450 teams in prelims from 10 IITs; prelims were a modified hold'em with a post-flop auction (bid to peek at opponent cards); finals a 4-5 hour offline hackathon on "Anaconda Hold'em" (exchange cards variant) plus live poker. Winners: 1st Single_G_Double_G (Anikesh Agarwal, Dhruv Aggarwal); 2nd Notato (Anant Jain, Sparsh Bandi - 1st in finals hackathon); 3rd All_In_or_Fold and All_In_3. Notato method: internal mini-tournament of old vs new bot versions, log analysis, Monte Carlo (simplified when slow), opponent aggression decoding, K-means and linear regression for auction bidding. Kartik Jeengar (Fold Club) rewrote parts of his bot mid-hackathon for time constraints.
- MIT Pokerbots mentioned by Bianca Rosini only as a comparison (not researched).

---

# Gaps
- No Season 2 dates, prize amounts, format change details or rule changes published on LinkedIn; "new challenges" and "fresh twist" are unspecified. Check fullhousehackathon.com and the Discord.
- Alexander Cristofoli / Hyperion technical write-up not found.
- Winner write-ups for No Limit (Artem Saraiev, Hotwheels, BHTG) not found on LinkedIn.
- Post comments were not read; GitHub links (two Fullhouse S1 repos) not resolved because LinkedIn shows them only as lnkd.in redirects.
- Exact post permalinks were not available from search results.
