# Browser follow-ups (15 Dec 2026). Built-in browser, read-only.

## Task 1. Season-1 leaderboard and replays
- https://portal.fullhousehackathon.com/ : NOT signed in (magic-link email sign-in). /leaderboard and /matches redirect to sign-in; /api/leaderboard and /api/matches are 404. Nothing readable without login.
- Portal landing text (frozen at 1 June 2026): "Qualifier complete - top 64 advance, patch window open. The leaderboard is live and hand replays for every completed match are on the Matches page. Finalists can sign in and upload an updated bot before finals night." Finals 5 Jun, UCL East. Contact misha.batvinov@outlook.com.
- fullhousehackathon.com has NO leaderboard/arena/replays/results page (/leaderboard, /arena, /results, /replays, /finals, /blog all 404). Sitemap: /, /about/, /partners/, /faq/, /research/ + 4 research notes only. "#arena" on home is just the 2027 hero (London / Munich).
- Organisers' LinkedIn post (6 months ago) says: "Final leaderboard now live - every match replay also available" (link was in the comments, not retrieved). So leaderboard+replays are almost certainly on the portal behind sign-in. Needs the user to sign in with his registration email (magic link) - I did not.
- Not done: replay contents, JSON endpoint, hand-history downloads (all behind sign-in).
- Facts from organisers' post: 500+ entries, 30+ universities, 64 finalists, ~40 Swiss matches each, top 6 final table, ~600,000 hands total, 100 students in room.
- Podium. UK: 1 Alexander Cristofoli (Imperial) Hyperion GBP3,000; 2 Nathan Jones (Oxford) Oxvard GBP2,000; 3 Clarke Chong (Imperial) goku GBP1,000. International: 1 Emile Andrieu (CentraleSupelec) CallMeMaybe; 2 Leke Mogaji (TCD) Lekemog; 3 Ziad El Arari (Paris Dauphine) jotaroZAWARUDO.
- Emile: CallMeMaybe won at 18 BB/100 at the final table (next best 11).

## Task 2. Season 2 details
- https://fullhousehackathon.com/faq/ : London Q1 2027, Munich Q2 2027, exact dates TBD, emailed to registrants. Solo only. Python bot "ranked over millions of hands in a fixed sandbox". 2026 top 64 by chip EV went to finals. "Season 2 adds new challenges and opponent populations that reward adaptation rather than memorisation." Bigger prizes than 2026 (GBP6k+). Open to UG/Master's/PhD students. CV sharing opt-in. Referral link, top referrers win cash.
- /partners/ : finals London Q1 and Munich Q2 2027; headline partner "design a challenge round and give the keynote"; targets UCL, Imperial, Oxford, Cambridge, Warwick, LSE, St Andrews, TUM, LMU, ETH, EPFL, Bocconi; push for PhD researchers.
- /about/ (2026 recap): 2026 sponsors Quadrature, Jane Street, Five Rings, Teza, QRT, Jump, Da Vinci, Susquehanna. Organisers Misha (Mykhailo Batvinov) and Henry (De Courcy Thompson). Engine repo https://github.com/uzlez/fullhouse-engine.
- LinkedIn company page (1 week ago): D. E. Shaw announced as Partner for 2027; Jane Street as Supporter for 2027. Registrations open for London and Munich.
- Registration form https://tally.so/r/KpQkEk ("Fullhouse Season 2 - Register"), not filled: full name; email; university; course; level of study (Undergraduate/Master's/PhD/Other); graduation year; event (A London, B Munich); CV upload (10MB); consent to share CV with sponsors (Yes/No, required); who referred you; own referral code; partner code ("free-entry code ... skip the GBP5 fee"). So there is a GBP5 entry fee. No dates on the form.
- Research page https://fullhousehackathon.com/research/ (organiser-written, Henry De Courcy Thompson, on Zenodo). This is the best hint of season-2 design:
  1. Note 01 (Sep 2026) "Approximate Equilibrium Play in 4-Max Shove-or-Fold Poker": delayed-linear weighted-averaging MCCFR, 8BB effective stacks, up to 4,000,000 iterations, two seeds, four-stage adoption protocol. PDF https://fullhousehackathon.com/research/files/fullhouse-research-note-01.pdf (Zenodo 22650828). Suggests a short-stack 4-max shove/fold format may exist or be a challenge round.
  2. Note 02 (Sep 2026) "What Does It Mean for a Poker Bot to Be Good?": argues for scoring EV over a deliberately designed distribution of strategic environments (not one field), citing ACPC, Local Best Response, population evaluation. https://fullhousehackathon.com/research/files/fullhouse-research-note-02.pdf (Zenodo 22941013). This matches the "opponent populations" wording.
  3. Note 03 (Sep 2026) "May the Best Bot Win": hands needed to separate two bots across seven formats, variance reduction (AIVAT, duplicate). https://fullhousehackathon.com/research/files/fullhouse-research-note-03.pdf (Zenodo 23066106).
  4. Note 04 (Oct 2026) "The Price of Fairness": top-six qualification in 60-agent six-player NLHE Swiss tournaments. Baseline 40 rounds x 400 hands; reruns change 3.83 to 4.38 of 6 qualifiers; ten 1,600-hand rounds beat forty 400-hand rounds; adaptive Swiss; duplicate play improves consistency. https://fullhousehackathon.com/research/the-price-of-fairness/FHR4-The-Price-of-Fairness.pdf (Zenodo 23221117). Implication: season 2 likely uses longer matches/fewer rounds and possibly duplicate deals.
  (Only abstracts read on the site; the PDFs are worth a full read.)
- Discord: not signed in (discord.com/channels/@me shows login with a saved-account chooser, "Please log in again"). Skipped; did not open the invite.

## Task 3. LinkedIn
### Alexander Cristofoli, Hyperion (https://www.linkedin.com/in/alexander-cristofoli/recent-activity/all/, post ~6 months old, 229 reactions, 9 comments)
Paraphrase of the post:
- Won UK Championship at UCL East Marshgate, GBP3,000, after Swiss rounds. Also won Susquehanna's guessing game (2/3 of average, 0-1000).
- Core principle: never alter the core decision logic, alter the inputs. A layered pipeline feeds live adjustments into an "unexploitable" GTO engine.
- Exploit Bridge: the exploit layer only answers "what range of hands is this opponent holding?". It expands or contracts the opponent's hand distribution by live archetype (nit, maniac, etc.), and the baseline GTO engine computes equity against that adjusted range. Decision thresholds never change. No hard rules like "maniac, so fold more".
- Dynamic gating: pure defensive GTO play until a database of 60+ tracked opponent moves exists, to avoid overreacting to variance.
- Risk mitigation: a Variance Penalty (quadratic risk modifier raising required equity when risking more than 10% of stack) and SPR-aware sigmoid curves to model pot commitment.
- Attached a 7-page slide document "Hyperion: A GTO Adaptive Poker" (LinkedIn document, images only; its image URLs are token-locked and the viewer link 404'd, so not read). The user could open it manually from the post.
### Timo Janssen, 4th at International final (https://www.linkedin.com/in/janssentimo/recent-activity/all/; Frankfurt School; ~6 months old)
- Post shows no reaction or comment counts, so there are no visible comments.
- 300+ bots, two qualifiers, one live final. "The edge in the final wasn't in the bot itself. It was in noticing structural patterns in the field."
- v1: tight-aggressive base using Monte Carlo equity; board-blind (preflop equity only, did not re-rank opponent range on the board). Rank #28 of 300+.
- v2: added board-texture awareness and per-opponent reads from public action logs (3-bet freq, fold-to-bet, c-bet %); stopped paying off obvious flushes, sized bets by opponent. Rank #14, qualified.
- v3: looked in the logs instead of tuning. Every tier folds far more than the ~50% Minimum Defence Frequency (point beyond which any-two-card 3-betting profits). Top 64 fold about 87%, roughly 35 points past it. Bot 3-bets light into that gap with blocker-gated bluffs and 4-bets to defend its own opens, disciplined elsewhere. Finished 4th.
- Links: https://lnkd.in/ecTpB5U6 resolves to https://github.com/TimoJanssen1/tumbleweed (his repo; not opened). https://lnkd.in/eCYeVYUP resolves to https://github.com/ZealousEar/PokerBot (not opened).

## Task 4. Other winners
- Emile Andrieu, CallMeMaybe: post says most work went into predicting the field and tuning the bot to exploit it; built a web app to play it heads-up (link in the comments, not retrieved). No further technical detail. Also won Cambridge Battlecode 2nd, AI Chessathon 1st.
- Nathan Jones, Oxvard: post (6 months ago) has no technical description at all. He did not attend finals in person.
- Clarke Chong, goku: write-up repo https://github.com/clarkechong/fullhouse-2026-goku (via https://lnkd.in/e8ctq9uq). README read: 6-max NLHE, blinds 50/100, 10,000 stacks, 400 hands per match, 2 second turn limit. Monte Carlo equity (eval7) against number of live opponents, time-bounded. Position-based ranges, texture-based sizing, c-bets, semi-bluffs, opponent adjustments, all parameterised and tuned by backtesting vs a pool of 20 AI-generated bots (4 weak / 8 median / 8 strong) with paired same-deal A/B runs. Stack-commitment lesson: do not stack off in re-raised pots without a made hand; random-range equity overrates top pair + draw; assume a strong range when committing. Timed out in qualifier I (placed ~#200s), fixed in the patch window. Results: backtest +26.1 BB/100; Qualifier II +18.5 BB/100 (match win 33.3%); Finals +7.6 BB/100. Backtest was optimistic in absolute terms but reliable for relative comparison. Repo has a Local Best Response probe (lbr_probe.py) for exploitability testing.
