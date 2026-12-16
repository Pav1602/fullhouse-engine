# Lead brief

Tags: VIC = VERIFIED-IN-CODE (a doc read the code, nothing run), REP = REPORTED (self-report or secondhand), GUESS = inference. Doc names: SR = season1-results, FB = finalist-bots-code-review, RA = repo-audit, RS = research, N/ = notes/.

## 1. Hard constraints

1. Bot gets action requests only: no hand_complete, results, showdowns or opponent cards. RA B. VIC for the public sandbox; production runner is private, so GUESS there.
2. `match_action_log`: last 200 actions, `{hand_num, seat, bot_id, action, amount}`; no street field; raise amounts are raise-to. RA B. VIC.
3. `bot_id` stable across matches: unknown (RA B, RS Conclusion). GUESS. State lasts one match process. VIC.
4. 2 s per decision, 0.5 CPU, 768 MB, Python 3.10, eval7/numpy/scipy/treys/sklearn; 30 s warm-up; timeout, exception or illegal action is a fold. RA C. VIC. Fork's 256 MB is stale.
5. Upload: `bot.py` at most 5 MB, read-only `data/` at most 200 MB, import not timed. Official validator allows `os`; bans sockets, subprocess, threading, pickle, importlib, eval/exec. RA C. VIC.
6. Engine: 6-max, 50/100, 10,000 stacks, no antes; short all-in does not reopen; a lone live player still gets an action request. RA A. VIC.
7. Score: final stack minus 10,000; ranking by cumulative delta, tie-breaks fewer matches then best match. RA D. VIC.
8. Qualifier: Swiss, 400 hands, six-bot tables, top 64. RA D (README, not code). REP.
9. Finals as run: about 40 Swiss matches of 800 hands, then top-6 table. N/fullhouse_season2 section 3, RS. REP, contradicted (Doubts 1).
10. Season 2: no rules, dates, limits or kit; "new challenges and opponent populations". N/fullhouse_season2 section 1. REP. Short-stack, longer or duplicate formats: GUESS (RS).
11. Per-match SD about 176 bb (txnujk09: 19,850 chips); 5 bb/100 needs about 124,000 hands. N/evaluation (a). GUESS.
12. River solve to 1% in 0.26-0.40 s on one core, half-core doubling assumed; turn not live. N/river_solver_benchmark. REP, unchecked.
13. No real hand histories anywhere; portal sign-in dead. SR, RA H. REP.

## 2. The field

| Bot (finish; repo) | Opens / 3-bet | Postflop sizing | Adapts (stats) | Cut-offs | Bugs |
|---|---|---|---|---|---|
| Hyperion (UK 1st, 10.95; no code) | unknown | unknown | Range-only exploit by archetype; pure GTO until 60+ moves | Variance penalty above 10% stack; SPR sigmoid | none known |
| CallMeMaybe (Intl 1st; no code) | unknown | unknown | "Predicting the field" | unknown | none |
| Oxvard, Lekemog, jotaroZAWARUDO, alan, SevenDeuces | unknown | unknown | no detail | unknown | none |
| goku (UK 3rd; clarkechong/fullhouse-2026-goku) | not reviewed | texture-based | opponent adjustments | no stack-off re-raised without made hand | timed out Q1 |
| Gunslinger/Tumble-Weed-Dutch (Intl 4th; TimoJanssen1/tumbleweed) | light 3-bets, blocker bluffs; 4-bets to defend | not reviewed | 3-bet, fold-to-bet, c-bet % per opponent | none known | not reviewed |
| Pantheon v16 (Intl 5th; linxkon/hellopockerFH) | 2.1/2.1/2.2/2.5bb, SB 3.5bb (limps 81%); 3x IP, 4x OOP; continues 4.7% of combos to a 3-bet | 0.70/0.55/0.50 pot; raise bet+0.9 pot | stats by bot_id, almost unused (passive, maniac, river under-bluff) | equity 0.72/0.55/0.42; commit 60% stack; 20bb push/fold | bet then bet = top 7% (FB 1) |
| Thorp (top 40; ZealousEar/PokerBot, finals-as-submitted) | 3.0bb UTG/MP, 2.5bb else; iso 4bb+1/limper; 3x/3.5x | 0.66 / 0.50 pot | per seat, 30-hand gate, 6 clusters, shifts capped 0.20 | 25% stack call gate; 40% commit | CO labelled MP; VPIP counts postflop calls; 4-bets 76s (inferred) |
| Foldilocks Deep CFR (15th of 64; advitrocks9/fullhouse-bot) | 2.25bb or 3.5bb | 0.5 pot, 1.0 pot, shove | none | 12bb push/fold; all-in if SPR under 4 | fixed seed 0xC0FFEE |
| floorfix (top 64; txnujk09/fullhouse-poker-bot) | 3.0bb early, 2.5bb late, +1bb/limper; 3-bet bet+pot | 0.75 monsters, 0.5 c-bet, 0.55 draws | last aggressor only, 8+ actions | folds all but QQ+ at 30% stack; 28% stack big bet | CPU-throttle timeout (fixed) |
| CrimsonBot (Q2 10th; luv-barnwal) | exactly 300 chips; folds below 0.68 to 2nd raise | Kelly scaled | raise count per seat | 0.58/0.68/0.75 | skips start of each hand's log |
| sridharadhrit-sudo (unknown) | min-raise 200; 3x | EV/DQN | VPIP/PFR/AF | spr under 3 push | multi-file, invalid; stack guess wrong |
| Owen Freeman 21st, Prasad 14th, Aggarwal top 80 (no repos) | unknown | unknown | per-seat fold/AF; range from sizing | SPR commit | none |
| skantbot8 (UK 8th 4.17; this repo) | 2.02bb; 3-bet 4.23x | eq 0.563 value; raise 0.769 | dead model (hand_complete only) | 1.6 s check after compute | wtsd/7462 overflow (RA F) |
| Organiser refs | aggressor random raises; mathematician never raises; shark 3x premiums | simple | none | none | none |

## 3. Source index

Entries with one takeaway are grouped. Fullhouse entrant repos are in sections 2 and 5.

**Organisers/season 2.** fullhousehackathon.com (home, faq, partners, about): London Q1/Munich Q2 2027, nothing else. research/ notes 01-04, Zenodo 22650828, 22941013, 23066106, 23221117 (2026): 4-max 8bb shove-or-fold; score over designed environments; hands to separate bots; Swiss reliability. portal.fullhousehackathon.com: sign-in only. tally.so/r/KpQkEk: £5 fee. Org LinkedIn: sponsors Teza, Wintermute, D. E. Shaw, Jane Street. uzlez and mbatv fullhouse-engine: frozen 24 May 2026.
**Entrant posts (LinkedIn, 2026).** Janssen: top 64 fold 87% to 3-bets. Cristofoli: change inputs, not thresholds. Freeman: called 28% vs winners 8%. Prasad: losses came from two stack-offs per match. Aggarwal, Chichgar (over-folded), Andrieu, Jones, Zou, Myhill, Batvinov: little technical detail.
**Contests.** ACPC 2017 results (groups.google.com/g/computer-poker/c/_f-c1ZJwK5w) and Alberta news page: bankroll vs run-off tracks; Fullhouse is bankroll. Baby Tartanian8 (ijcai.org/proceedings/2016/639) and CMU/UCSD news: 2016 winner. Rubin MIT 2013 (JeremyRubin/pokerbots2013): 10,000 MC rounds not the bottleneck. gtowizard-ai/mitpoker-2024 (MIT): precomputed equity beats deeper solving. Husky Hold'em NeurIPS 2025 (neurips.cc/virtual/2025/122372), Cardot blog, mkafker/PokerBot, ATC-UW/huskyholdem-engine: LLM-written bots, heuristics beat CFR. mitpokerbots org, engine-2026 mirror, dmayo/The-House, Fro116/Pokerbots, suryabhupa/MADbot, ngnnah/python_AutonomousPokerbot, Scribd 2021 notes: unopened. Sequoia No Limit 2026 (pokerbot.sequoiacap.com/rules.html; X posts; Digg smdduv3c, j8g1n1p2, xbbeph9f; Crimson; vc.ru; Zeniteq; RuntimeWire; podcast; Harold Tan, akbw LinkedIn): 1 ms, 60-minute build, ICM; winner unknown method. Repos dylann4500/NO-LIMIT, shehral/nolimit-pokerbot, twinbrian/pokerbots, hyattc1/hyperion, nnicholas-c/poker_sequoia, Gabo-szhj, AlexPha45, aj002fr/poker_bot, aniketxdey/pokerbots: precomputed tables, timing governor, tuner adopted 0/24. CMU PokerAI 2025/2026, Overbet.ai, cnyes, IIT Pokerbots 2026, PokerNews o3 2025: context only.
**LLM.** GTO Wizard Benchmark 2603.23660 (and PokerNews 2026): best LLM -16 bb/100. PokerSkill 2605.30094 (lbn187/PokerSkill): rules plus LLM still loses. 2602.00528, PokerBench 2501.08328, PokerGPT 2401.06781, SpinGPT 2509.22387, Beyond GTO 2509.23747, 2402.01704, 2612.08993: LLMs trail solvers; memory no help vs adaptive.
**Solving.** CFR+ 1407.5042, DCFR 1809.04040, 1609.03234, 2007.14358, 2404.09097: use Linear/Discounted CFR offline. Pluribus (par.nsf.gov 10119653, 2019 supplement): 12,400 core-hours, 200 buckets; unsafe search. Libratus (par.nsf.gov 10077416), 1705.02955, Modicum 1805.08195: heads-up. IJCAI 2013 translation: pseudo-harmonic. Deep CFR 1811.00164, 1901.07621, 1812.10607, DREAM 2006.10410, ESCHER 2206.04122, 2511.08174: no small-size gain. DeepStack 1701.01724, Supremus 2007.10442, 1906.06412, ReBeL 2007.13544, SoG 2112.03178, AlphaHoldem, DecisionHoldem 2201.11580, OpenHoldem 2012.06168, Obscuro 2506.01242, NFSP 1603.01121, 2605.19928: heads-up or GPU. AAMAS 2013 and AAAI 2014 abstraction, KrwEmd 2403.11486: unread. 2611.25981 (lbn187/MultiPlayerSolver), 2606.25997, 2412.19855: multiplayer safety. b-inary/postflop-solver (AGPL): read only. GTO Wizard multiway solver (PokerNews 2026): no accuracy data. Pluribus clones (PokerBotAI, ivng8, Agnar22, deremios, ozzi7), 2401.06168: unvetted.
**Opponent modelling.** Loki AAAI 1998: specific model after 20 points. Bayes' Bluff 1207.1411: 200 hands too few. Ganzfried-Sun 1603.03491, 2212.06027 (Nash prior matters), 2508.17671, Albrecht-Stone 1709.08071, Teofilo-Reis 1301.5943. RNR NIPS 2007 and DBR AISTATS 2009: concave trade-off, smooth confidence. Jeary-Turrini 2307.12338, SES NeurIPS 2022, OX-Search ICML 2024: safe exploitation. CS-RNR 2607.28520: 1,000 observations. De-censoring 2608.09954. Bard AAMAS 2013: portfolio needs 3,000 hands. Hoehn thesis. BlackRain79, Card Player: HUD sample sizes. 2605.09150, 2604.25796, Li thesis (ASHE): toy games. Deng 1909.13861, Braverman 1711.09176, AAMAS 2016 p1315: learners. DeucesCracked: anecdote.
**Evaluation.** AIVAT 1612.06915, DIVAT, MIVAT (IJCAI 2009), 2605.14261: fix baseline first; six-max gain about 20%. Haugh-Singal 1604.01455, Ryvkin: top-heavy contests favour variance. PSRO 1711.00832, Nash averaging 1806.02643, alpha-Rank 1903.01373, EGTA 2403.04018, 1909.11628: pool methods. LBR 1612.07547: ACPC bots exploitable.

## 4. Explicit gaps

Stated open: season 2 rules; portal leaderboard and replays; Hyperion slides; CallMeMaybe, Oxvard, Lekemog code; No Limit winner write-ups; production `bot_id` stability and hand_complete; finals format and the UK/International split; field_priors feature definitions; Notes 01, 03, 04 PDFs; Husky Hold'em code; tumbleweed and goku reviews; Deep CFR checkpoint shipped; sridharadhrit DQN; LinkedIn comments, X, Discord; Vexbot, DIVAT, Ganzfried-Sandholm 2015; hands-to-identify archetypes; threshold-bot exploitation; isolation play; embedding limits; evaluator benchmarks; free 6-max chart licences; pseudo-harmonic formula, DCFR parameters; solver cross-check and half-core timing.
Absent (mine): bet-size-to-range inference literature; multiway equity and pot-odds theory; bust-risk and chip-lead theory for score-by-chips; preflop 3-bet/4-bet frequency theory; hierarchical shrinkage and sequential testing; anti-exploitation of public bot code (seeded RNG); duplicate-deal methodology beyond Note 02.

## 5. External repos for the pool

github.com/TimoJanssen1/tumbleweed: 35-bot field, Gunslinger, log parsers; MIT. linxkon/hellopockerFH: Pantheon, 67 bot files; MIT. lucashsu007-create/fullhouse-hackathon-write-up-repo: mirror; licence not stated. clarkechong/fullhouse-2026-goku: 20 generated bots, lbr_probe, leaderboard image; no licence (sparring only). advitrocks9/fullhouse-bot: Deep CFR plus competitors; MIT. ZealousEar/PokerBot: Thorp, field_priors.npz, synthetic opponents; MIT. txnujk09/fullhouse-poker-bot: floorfix; MIT. luv-barnwal/crimsonbot-fullhouse-poker-bot: MIT. uzlez/fullhouse-engine: refs; MIT. rdimitrescu/fullhouse-bot-arena: engine fork, three student bots, copies of others (Deep CFR broken); licence not stated. sridharadhrit-sudo/Fullhouse_poker_bot: invalid entrant; licence not stated. NousResearch/huskyholdem-bench: reported, not inspected, other engine. No Limit repos above: other variant, 1 ms, licences not stated.

## 6. Doubts

1. Finals: RS "does not match what was run" yet txnujk09 README (N/fullhouse_season2 3) also says single elimination; "about 600,000 hands" does not fit 64 x 40 x 800 / 6 (about 340,000).
2. FB 7b linxkon: "bust in 17 of 36" and "top 2 in 30 of 36" cannot both hold.
3. SR: goku "+7.6 over the finals" equals its combined 7.57; UK table counts 80 vs 117 matches, unexplained.
4. RS intro: "break-even point near 50%". My arithmetic: 3-bet to 9bb over a 2.5bb open risks 9 to win about 4, about 69%.
5. RS Season 1 says ten 1,600-hand rounds "select better"; N/fullhouse_season2 1 says direction unchecked and quotes "more changed qualifiers".
6. field_priors is the calibration anchor, yet FB 2.3 says VPIP counts postflop calls and N/fullhouse_season2 shows no feature definitions.
7. N/linkedin_posts (item 6) and N/fullhouse_season2 3: Cristofoli post not found; N/browser_followups Task 3 and RS cite it. "7 archetypes" is only from memory notes.
8. 256 MB appears in N/solving 3 and N/opponent_modelling 4; limit is 768 MB.
9. FB header says all clones succeeded; N/fullhouse_season2 4 Gaps says none cloned; FB's line numbers and "my calc" figures are unchecked.
10. Foldilocks "12th in qualifier" (FB 3) vs 62nd in Q2 (SR); Crimson "+3,883 BB/100" (FB 7b) implausible.
11. RA C says official validator allows `os`; project CLAUDE.md says it rejects it (fork's validator, RA E).
12. Entrants and prizes: 300+/500+/600+; £4,000 vs £6,000+; 25+/30+/50+ universities; Sequoia 7,000 vs 10,000 applications.
