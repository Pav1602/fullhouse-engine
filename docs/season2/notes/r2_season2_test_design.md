# What the season 2 test will look like (research note r2, 15 Dec 2026)

Labels: Q = quoted, with URL. I = inferred, from what is stated. G = guess.
Read in full: the four note PDFs, the site pages, the organiser-side GitHub accounts. Not reachable: LinkedIn, X, Discord, the portal.

## 1. Scoring and ranking

- Q "You build a bot in Python and submit it, and it is ranked over millions of hands in a fixed sandbox. In 2026, the top 64 bots by chip EV advanced to the finals. Season 2 adds new challenges and opponent populations that reward adaptation rather than memorisation." https://fullhousehackathon.com/faq/
- Q "it plays Texas Hold'em against every other bot in the field." https://fullhousehackathon.com/faq/ (FAQ intro; written for the 2027 page).
- Q Homepage: "Environments: In development". https://fullhousehackathon.com/
- Q "Season 2 finals are in London in Q1 2027 and Munich in Q2 2027." https://fullhousehackathon.com/partners/
- Q Headline partner gets to "design a challenge round and give the keynote". https://fullhousehackathon.com/partners/
- Q Note 2 (scoring philosophy): "A more interpretable approach is to evaluate expected value over a deliberately designed distribution of strategic environments". https://fullhousehackathon.com/research/files/fullhouse-research-note-02.pdf
- Q Note 2: "P_i = E_{x~D_eval}[EV(i | x)]" with D_eval "including table composition, positions, stack sizes and more", and "The submitted field may form part of D_eval, but should be augmented with fixed benchmark agents, strategically distinct archetypes and limited adversarial strategies to encourage robustness." Same URL.
- Q Note 2 on hidden scenarios: "some combination of held-out opponents, refreshed reference agents or undisclosed evaluation scenarios may therefore be useful." Same URL.
- Q Note 4 baseline (research setting): 60 agents, "40 Swiss rounds, each partitioning the field into six-player no-limit hold'em matches with a maximum of 400 hands", "Standings sum raw chip deltas across rounds". https://fullhousehackathon.com/research/the-price-of-fairness/FHR4-The-Price-of-Fairness.pdf
- Q Same note: "They do not establish historical production settings or specify a future FullHouse format."
- Q Note 4 findings: reruns change 3.83 / 4.32 / 4.38 of 6 qualifiers; "R10x1600 is worse than R40x400"; the short duplicate package raises rerun Spearman 0.43 to 0.54, 0.37 to 0.51, 0.43 to 0.49.
- Q Duplicate design: "Six duplicate lanes rotate seats cyclically and share chance streams where meaningful, with separate stacks, agent state and decision randomness. Bots cannot observe lane identity."
- Q Season 1 for contrast: about 600,000 hands in total, about 40 Swiss matches per finalist (organisers' LinkedIn post, via `notes/linkedin_posts.md`).
- I "Millions of hands" per bot is far more than season 1 (600,000 hands over the whole field). That fits matched-block evaluation against a reference set, which Note 3 prices at 4.3 to 4.4 million hands for 1 BB/100 in 4-max and 6-max NLHE.
- Not published: hands per match, rounds, pairing, cut-offs for season 2.

## 2. Environments and populations in the research notes

Two different setups appear, and they answer the key question differently.

**Note 3 (pairwise, vs a reference population).** https://fullhousehackathon.com/research/files/fullhouse-research-note-03.pdf
- Q "candidates A and B face the same underlying chance realization, equivalent seat positions and the same reference-agent configuration." The unit is a matched block, "about eight played hands" in 4-max and "about twelve" in 6-max.
- Q Table-size sweep: "each reference slot is 40% neutral, 20% tight, 20% loose and 20% aggressive over the deterministic five-block cycle."
- Q Limits: "The agents are fixed, stochastic and position-aware, but they are instruments rather than claims about the distribution of real tournament entrants."
- Q Other numbers: 1 BB/100 at 80% power needs about 0.34 million hands (4-max all-in-or-fold), 4.3 to 4.4 million (4-max and 6-max NLHE), 16.4 million (PLO), 20.5 million (bomb pot). Seven formats: 4-max AoF, 4-max NLHE, 6-max NLHE, Crazy Pineapple, PLO, NLHE Bomb Pot, Nit Game.
- Q Table size 3, 4, 6, 8 seats needs 3.71, 4.11, 4.55, 5.47 million hands; 20BB raw SD is "about 37 to 38%" of 100BB.
- Q Variance reduction: exact all-in EV removes about 90% (8BB AoF), 28% (20BB), 12% (100BB); fitted AIVAT about 42% at 100BB.
- Q Correlation between formats: "corr(D) between 4-max and 6-max NLHE is about 0 (-0.009 to +0.000 on 10k blocks)"; 20/50/100BB series 0.69 to 0.85. Source: `docs/assumptions.md` item 13, https://github.com/hdccode/fullhouse-research-03
- Code defaults (Q, `docs/assumptions.md` items 1, 2, 12): stacks reset every hand; "reference line-up is fixed relative to the candidate"; 4-max reference population `mixed3-v1` = tight, loose, aggressive. Items 12 and 22 describe `mixed5-v1` and the 40/20/20/20 cycle.
- I This is the house-bot design: one candidate, fixed reference agents, same deals, every seat. Nothing in Note 3 seats the candidate with other entrants.

**Note 4 (Swiss among a field).**
- Q "The fields draw from 96 synthetic rule-based agents spanning eight archetypes and parameter perturbations." Three fixed fields of 60: separated control, crowded cutoff, style diverse.
- Q Code, `docs/fhr3b/FIELDS.md`: NLHE archetypes "neutral, tight, loose, aggressive, nit, station, maniac, trapper"; perturbation scales e0..e3 with epsilon 0, 0.10, 0.25, 0.45.
- I Here the synthetic agents stand in for entrants, so the synthetic field plays itself. The same agents could serve as house bots.
- Combining scores across environments: not stated as a rule for the contest. Note 2 says expectation over D_eval. Note 4 sums raw chip deltas.

## 3. Four-player shove-or-fold at 8BB

- Q Note 1: "4-max all-in-or-fold ... 8BB effective stacks"; positions CO, BTN, SB, BB; ranges per decision node. https://fullhousehackathon.com/research/files/fullhouse-research-note-01.pdf
- Q The note gives no blinds, ante or payoff. The research code gives them: "4-max, 8 BB equal stacks, blinds 0.5/1, no ante", with chips reset each hand ("AoF 8 BB reset"). Source: `docs/variants.md` and `docs/fhr3b/FIELDS.md`, https://github.com/hdccode/fullhouse-research-03
- Q Note 1 states "Production policy ... aof-4max-reference-policy-4m-v2.json". Note 3 mentions an "AoF production-versus-blend comparison".
- G "Production" probably means the solver's release channel, not a contest backend. If it means a FullHouse backend, a 4-max 8BB game is a live format.
- The note does not say it is a contest format. The research README says: "Nothing here describes FullHouse 2027 competition modes." (https://github.com/hdccode/fullhouse-research-03)
- No other variant is tied to the contest; the rest are research benchmark rules.

## 4. Limits, information, memory, ids

- Q Nothing about season 2 limits is on the site.
- Q An unmerged organiser-side branch changes the engine: "Blinds and starting stack are per-engine parameters (exposed to bots as small_blind/big_blind); MAX_PLAYERS raised to 10 for 10-max." Commit `ff5a16d`, 20 Nov 2026, branch `fix/engine-2027-correctness`, https://github.com/hdccode/fullhouse-engine
- Q Code comment in that branch (`engine/game.py`): "Defaults (the 2026 qualifier settings). PokerEngine takes per-table overrides so 2027 tracks can run other blind levels and stack depths."
- Q Same branch: `ACTION_TIMEOUT` default 2 s, `WARMUP_TIMEOUT` 30 s, `MATCH_LOG_MAX_ENTRIES = 200`. No `hand_complete` in either version (grep).
- I Season 2 likely keeps 2 s, 0.5 CPU, 768 MB, action log only, no showdown cards (the engine has no channel for them). This is an unmerged fork, not an announcement.
- Memory across matches and stable `bot_id`: not published. Note 4 only says bots "cannot observe lane identity" and, in Note 4's setup, "stacks reset" between Swiss rounds. No statement on persistence of bot memory.

## 5. Sponsor challenge round

- Q Only "For our headline partner: design a challenge round and give the keynote." https://fullhousehackathon.com/partners/
- Q Teza is headline for season 2, Wintermute and D. E. Shaw are partners, Jane Street is supporter (organiser LinkedIn posts, via `notes/linkedin_posts.md`; not re-read).
- Searches found no student competition run by Teza, Wintermute or D. E. Shaw. D. E. Shaw partners an MIT intercollegiate trading competition (https://traders.mit.edu/). Wintermute ran an onchain "Alpha Challenge 2025" (https://www.wintermute.com/insights/news/announcements/wintermute-alpha-challenge-2025). Jane Street sponsored IIT Pokerbots (auction variant, then "Anaconda Hold'em"), per `notes/linkedin_posts.md`.
- G The challenge round is a separate, one-off variant, possibly revealed late, as in Sequoia's "No Limit".

## 6. Published organiser code

- Q `uzlez`: GitHub API returns 404. The engine now lives at https://github.com/mbatv/fullhouse-engine (last push 24 May 2026, commit a80b269). `mbatv` belongs to no organisation, and its other public repos are unrelated (news feeds, MCP servers, a hackathon project).
- Q Research notes link https://github.com/hdccode/aof-ml (Note 1). It returns 404 (private or deleted). Referenced commit `d682f23`.
- Q https://github.com/hdccode/fullhouse-research-03 is public. Commits are by Henry De Courcy Thompson, who is named author of all four notes. Branches: `main`, `fhr3-formats-estimators`, `fhr3-rq6-rq7`, `fhr3-final-analysis`, `research/fhr3b-swiss-baseline` (commit c933747 is the one cited in Note 4). It holds the agents (`docs/agents.md`, `src/fhr3/tournament/agents.py`), the 96-bot pool files (`configs/fhr3b/fields/<mode>/pool.json`), the frozen fields, the Swiss protocol (`configs/fhr3b/protocols/fhr3b_baseline.yaml`) and the scoring study.
- Q https://github.com/hdccode/fullhouse-engine is a fork; branch `fix/engine-2027-correctness` is 2 commits ahead of a80b269.
- Both cloned, not run, into `pool/src/organisers__fullhouse-research-03/` (all branches fetched) and `pool/src/organisers__fullhouse-engine/`.

## Most likely season 2 format (as the primary ranking stage)

- Entrants plus house bots at the same table: 45%. Q "should be augmented with fixed benchmark agents, strategically distinct archetypes and limited adversarial strategies" (Note 2). Q "opponent populations that reward adaptation" (FAQ). I The 40/20/20/20 population in Note 3 and the 8-archetype pool in Note 4 are ready-made.
- Entrants only: 30%. Q "plays Texas Hold'em against every other bot in the field" (FAQ). Q Note 4 studies a Swiss among 60 agents, top six. I The FAQ sentence may be old copy.
- Our bot alone against house bots on duplicate deals: 25%. Q "ranked over millions of hands" (FAQ). I Millions of hands per bot needs matched blocks (Note 3: 4.3 to 4.4 million for 1 BB/100). Q Note 3 uses a candidate against "the same reference-agent configuration". Against this: Q "Bots cannot observe lane identity" is a Swiss-lane statement, and no text says the contest drops Swiss.
- G Likely hybrid across stages, plus a separate sponsor challenge round. The three numbers describe the main ranking stage.

## If the house-bot reading is right

- I Likely built from a heuristic family with soft thresholds. Note 3 and Note 4 agents (`docs/agents.md`): preflop open percent by seats behind, SB open percent, BB defend percent, 3-bet percent, 4-bet percent, call-open percent, call-3bet percent, aggression, looseness, bluff and semi-bluff frequency, value and raise thresholds, bet fraction, raise pot fraction, call margin, multiway exponent, all-in commit fraction, open size and 3-bet and 4-bet multipliers, preflop and postflop temperature. Styles: neutral, tight (looseness 0.75), loose (1.35), aggressive (looseness 1.15, aggression 1.4). Nit, station, maniac and trapper are the extra four archetypes.
- Q Organisers' stated weakness of these agents: "weak stack adaptation and limited use of available within-match history" (Note 4).
- The five season 1 reference bots (`bots/`, README table at a80b269):
  - aggressor: raises with probability 0.7 to a random 2x to 4x of min-raise; otherwise checks or calls. Parameters: 0.7, 2 to 4 multiplier.
  - mathematician: checks when free; calls when pot/owed is at least 3.0; otherwise folds. Parameter: 3.0 pot-odds threshold.
  - ref_bot_2: same 3:1 rule, but calls when owed is 0. Parameter: 3.0.
  - shark: strong set (AA, KK, QQ, JJ, TT, AK, AQ, AJ, KQ) raises 3x min-raise; medium hands (a high card or suited) call in late position (seat/(n-1) above 0.5) if owed is under 20% of pot; postflop bets 60% pot with probability 0.4 in late position; call thresholds 0.25 (late) or 0.15 (early) of pot.
  - template: AA or KK raises 3x pot; otherwise checks free, calls under 25% of pot, else folds.
- I These are far simpler than the Note 4 family, so a designed population probably uses the latter.

## What to watch for

- A rules page or kit naming a table composition ("house", "reference", "benchmark" bots) settles the main question.
- Mention of "duplicate", "matched", "lanes" or "rotated seats" means house-bot or paired evaluation.
- A merge or release of `fix/engine-2027-correctness` or a new `mbatv` commit shows the real parameters (stacks, blinds, 10-max).
- Whether `hand_complete` or showdown cards return, and whether `bot_id` repeats across matches.
- The headline partner's challenge-round announcement (game, stacks, seats).
- The Discord and LinkedIn dates post.
