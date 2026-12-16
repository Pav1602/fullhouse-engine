# Organiser research protocol and the 2027 engine branch (read only, nothing run)

Notation. **E26** = engine `a80b269`. **E27** = `origin/fix/engine-2027-correctness` in organisers__fullhouse-engine (commits `ff5a16d`, 20 Nov 2026, "Engine correctness fixes for 2027", and `15d3d80`; 9 files, +602/-62). **R:main**, **R:swiss** = organisers__fullhouse-research-03, `origin/main` and `origin/research/fhr3b-swiss-baseline` (24 commits ahead of main). The other three research branches are ancestors of main (0 ahead). Line numbers are in the named branch's file.

## Part A. The 2027 engine branch

**Message to bots (E27 engine/game.py:627-629).** `action_request` gains `can_raise`, `small_blind`, `big_blind`. Nothing is renamed or removed. `hand_complete` is still built (game.py:645) but never sent: sandbox/match.py:380-407 stops at the first non-`action_request`.

**Config.** Defaults stay 50/100/10,000 (game.py:27-31). `MAX_PLAYERS` 9 to 10 (game.py:32). `PokerEngine` takes `small_blind`, `big_blind`, `starting_stack` (game.py:100-109); `run_match` and the CLI take `--small-blind --big-blind --stack`, and score `stack - starting_stack` (match.py:308-310, 370). Comment, game.py:27-28: "2027 tracks can run other blind levels and stack depths". Absent: antes, per-hand stack reset, non-Hold'em games. Stacks always carry over (match.py:348-349).

**Rule fixes and the situations they change.**
1. Short all-in (game.py:272-302; E26 :244-256 left `_needs_to_act` unchanged). E26 did not ask players who had already acted to call the extra chips. E27 does, and lets them re-raise only if the bet grew by a full raise since they acted (`_acted_at_bet`, game.py:135, 209). Stacked short all-ins that sum to a full raise reopen betting (tests/test_rules.py:39). Example: A raises to 300, B calls, C jams 350: A owes 50, `can_raise` false (test_rules.py:15).
2. Illegal raise (game.py:449-454): `raise`/`all_in` when `can_raise` is false becomes check, call, or all-in call. `can_raise` is also false if you cannot cover the bet or nobody else can act (game.py:294-299).
3. Blind all-ins (game.py:157-167, 345): nobody is asked to act when blinds leave at most one active player who matches the bet; a lone active player is not asked to bet into all-ins; the board runs out. The commit says a fold here used to forfeit an all-in pot.
4. Short big blind (game.py:377): callers owe the full big blind (test_rules.py:76).
5. Odd chips (game.py:499-503): the whole remainder goes to the first winner left of the button (test_rules.py:85). E26: first winner in list order.
6. Swiss pairing (engine/tournament.py:11-36): balanced tables, 64 bots = 9 of 6 plus 2 of 5. E26 folded the remainder into the last table (up to 10 seats).

**Unchanged.** Button counter `dealer % len(alive)` and `dealer += 1` (match.py:338, 351): the button still jumps after a bust. Heads-up order (game.py:222-266). Side pots (538-569). Raise snapped up to `current_bet + min_raise`; a raise needing the stack becomes all-in (456-462). Unknown action means fold; a fold is never turned into a check. Hand seed `seed*1000003 + hand_num` (match.py:334).

**`match_action_log` (match.py:388-399).** Entries (`hand_num, seat, bot_id, action, amount`) now hold the applied action, not the raw reply. A check sent facing a bet is logged `call`; a low raise is logged at the snapped raise-to; `all_in` carries the total bet this street; fold and check carry 0 (not null); a call logs the amount owed, uncapped; a timeout is `fold`. Still 200 entries (match.py:64), still only on action requests (302-305), blinds absent, `seat` is the index in the alive list.

**Runner and sandbox.** runner.py:52-64 moves the protocol to a private fd and points stdout at stderr. runner.py:75-89, 151-154: while a timed-out `decide()` runs, new requests are folded (`busy`). match.py:41-42, 202-257: host deadline 2 s + 1 s grace; a silent bot is killed and folds for the rest of the match; warmup budget 30 + 1 + 15 s in Docker. match.py:46-52: BLAS/OMP thread counts pinned to 1. match.py:60, 155: `--pids-limit 64`. stderr discarded unless `BOT_STDERR_DIR` (183-188). `15d3d80`: `--security-opt no-new-privileges` (the old flag stopped Docker 29 from starting bots), named containers killed by `docker kill` (219-232). **Unchanged:** 2 s per action, 30 s warmup, 768 MB, 0.5 CPU (match.py:35-36, 57-59). Dockerfile, requirements.txt, validator.py and db/schema.sql: zero diff (Python 3.10, eval7 0.1.7, numpy 1.26.4, scipy 1.13.0, treys 0.1.8, scikit-learn 1.5.2). The validator's sample states lack the three new fields.

**Tests.** 8 to 27 (commit message): test_rules.py (lines 15, 39, 58, 76, 85, 109 ten-max, 119 custom blinds, 129 3,000-hand invariant run, 158 blind all-in), test_sandbox.py (27-97), test_tournament.py (13-36). Seeded 400-hand matches: 4 of 8 match E26; the rest differ at short or lone-player all-in hands.

**Checklist: what a tool written against a80b269 must change.**
1. Read `small_blind`, `big_blind`, `can_raise`. Hard-coded 50, 100, 10,000, "100 BB" or 9 seats are wrong; score against the match's starting stack.
2. Allow 2-10 seats and per-match blinds and stacks.
3. Treat a raise with `can_raise` false as a call or check.
4. Rewrite `match_action_log` parsing: applied actions, 0 not null, blinds absent, raise amount is raise-to.
5. E26 replays and CRN seeds diverge on short all-in, blind all-in, short-BB and odd-chip hands; re-baseline.
6. Pairing: balanced tables. R:swiss swiss.py:95-110 still ports the E26 remainder rule.
7. Runners: host timeout and kill, private protocol fd, security-opt flag, thread caps, pids limit, stderr discarded.
8. The button fix is not in E27. No antes, reset-each-hand, or other games exist.

## Part B. The evaluation protocol in the research code

**1. What a candidate experiences.**
- *R:main matched blocks* are not a contest. Candidates and references are in-process `Agent` objects (docs/architecture.md:59-62), "stateless across hands" (docs/agents.md:10). The `Observation` has seat, stacks, bets, this hand's history and `extra`; no opponent id (src/fhr3/games/base.py:136-154).
- Stacks reset every hand (docs/assumptions.md:3). A block replays one deal with candidate A, then B, in every seat: 2k hands (8 at 4-max, 12 at 6-max; matched_blocks.md:30). No match or round exists; the block is the unit. Nit Game: fresh state per block, about 95 hands (variants.md:70-82).
- *R:swiss* (docs/fhr3b/ARCHITECTURE.md:77-99; tournament/match.py:141-203): a match is 400 hands from 100 BB, stacks carry over, no rebuy; each round is a new match from 100 BB. Each decision carries `match_history` (last 200 actions of earlier hands of this match, with `bot_id`), `seat_bot_ids`, `match_hand_index` (match.py:36-41, 181). So opponents have a stable id inside a match. The history is created inside `play` (match.py:162) and never crosses rounds. Shipped agents ignore it. Whether an agent object is reused across rounds is unspecified; stateless agents make it moot. Duplicate lanes have separate agent state and hidden lane ids (match.py:42-45, 279-283).

**2. 40/20/20/20 schedule.** Only the table-size suite (docs/table_size.md:67-105; docs/assumptions.md:86-90). Relative slot j of block b holds `cycle[(b+j) mod 5]`, cycle = [neutral, neutral, tight, loose, aggressive]. The lineup is fixed within a block, across all seats and both sides. A slot's type rotates every block; an absolute seat's type also changes as the candidate rotates. A candidate cannot see it: no id, no memory. Frozen corpora use fixed relative lineups: 6-max tight, neutral, loose, aggressive, neutral; 4-max tight, loose, aggressive (configs/nlhe_6max_100bb.yaml:44; assumptions.md:38-40).

**3. Swiss protocol** (R:swiss, fhr3b_baseline.yaml; swiss.py). N = 60, 40 rounds, 400 hands, tables of 6 (4 at 4-max), top K = 6. Round 1: seeded shuffle. Pairing: stable sort by cumulative delta only, then consecutive slices; ties keep standings order; no byes; remainder folds into the last table (unused at 60). Standings: cumulative delta desc, matches played asc, best single-match delta desc, `bot_id` asc (swiss.py:35-40). Cut = first K. Summed: raw chip delta per match (final minus starting stack), over rounds. **Duplicate lanes:** a table match is replayed in k isolated lanes on identical decks with cyclic seat rotation (each bot starts in each seat once); a bot's score is the sum of its k lane deltas (ARCHITECTURE.md:129-176). Packages: 7 × 400 × 6 lanes (+5% work), 40 × 67 × 6 (+0.5%). Historical 2026 round count, field size and finals are UNKNOWN (2026_protocol_audit.md:95-99).

**4. Variant rules** (variants.md; configs/*.yaml). Blinds 50/100 chips, no ante, fixed button, folding with a free check illegal.
- *4-max AoF, 8 BB*: stacks 800; only fold or all-in (variants.md:96-111). Bot needs shove/call charts.
- *NLHE 4/6-max, 20/50/100 BB*: stacks 2,000/5,000/10,000. Shallower means more all-ins.
- *PLO*: 4 hole cards, pot-limit, use exactly 2 + 3 (variants.md:28-31). Needs Omaha equity and pot-cap sizing.
- *Crazy Pineapple*: 3 hole cards; after flop betting every live player, all-ins included, discards one in seat order from SB (variants.md:33-46). Needs a discard action.
- *Bomb Pot*: every seat antes 2 BB, no blinds, no preflop betting, SB seat acts first on the flop (variants.md:61-67). Needs six-way postflop play.
- *Nit Game*: net winners of a hand get a button; the round ends when at most one lacks one; that player pays 5 BB to each other player; 60-hand cap; stacks reset each hand (variants.md:69-94). Needs button-aware play.
- *3, 4, 6, 8 seats*: NLHE 100 BB, seat 0 SB, last seat button (table_size.md:120-155).

**5. Estimators** (docs/estimators.md; src/fhr3/estimators/vat.py:52-59, 138-150).
- *All-in EV* (:21-33): when no decision remains but cards are to come, replace the candidate's realised payoff by its expectation over undealt cards (exact, or 200 samples). Model-free.
- *MIVAT/AIVAT* (:35-66), via PVAT 0.0.0.dev2: flop 16 samples, turn and river enumerated. MIVAT corrects chance; AIVAT also corrects actions of known-policy agents (unknown ones are skipped, vat.py:204, 270-286). Value function linear in 7 features: chips contributed, pot × lead per street (4), pot / live players, pot when alone. File `configs/rq6/vf/nlhe6-100bb-vf.json`: θ = [0.075, 0.799, 1.247, 0.743, 1.347, -0.724, 0.336], 36,000 hands, seed 90210, sha256 acb224b9…. Unbiased for any θ; a bad θ can raise variance (estimators.md:64, 95-99).
- **Reuse (inference).** All-in EV transfers (our bench holds all hole cards). θ is unbiased anywhere but was fitted on their heuristic agents at 6-max 100 BB, so refit it. Third-party bots have no known policy, so expect MIVAT-like gains.

**6. Key numbers** (reports/final-analysis/core/pilot_table.csv; σ_D is the block SD in BB; the repo publishes no per-hand SD; per candidate hand it is σ_D/√k).

| format | hands/block | σ_D p1/p2/p3 | hands for 1 BB/100, 80% power (median) |
|---|---|---|---|
| AoF 4-max 8 BB | 8 | 1.58/5.00/2.92 | 0.34 M |
| NLHE 4-max 100 BB | 8 | 5.79/10.42/10.72 | 4.26 M |
| NLHE 6-max 20 BB | 12 | 3.09/5.21/5.39 | 0.71 M |
| NLHE 6-max 50 BB | 12 | 5.73/9.57/9.85 | 2.40 M |
| NLHE 6-max 100 BB | 12 | 7.70/13.01/13.78 | 4.43 M |
| Crazy Pineapple | 12 | 11.56/18.25/19.41 | 8.71 M |
| Nit Game | about 95 | 32.6/53.8/53.6 | 9.49 M |
| PLO | 12 | 14.70/25.03/27.19 | 16.39 M |
| Bomb Pot | 12 | 12.67/27.96/36.95 | 20.46 M |
| 3/4/6/8 seats (p2) | 6/8/12/16 | 8.43/10.47/13.19/16.70 | 3.71/4.11/4.55/5.47 M |

- Variance ratio vs raw (final_status.md:160-173): all-in EV 0.878 (100 BB), 0.716 (20 BB), 0.098 (AoF); fitted MIVAT 0.616; fitted AIVAT 0.580. Big pots carry 79-97% of squared deviation.
- Correlation: 4-max vs 6-max NLHE about 0 (-0.009 to 0.000); 20/50/100 BB series 0.69-0.85 (assumptions.md:41-47).
- False exclusion on null streams (final_status.md:216-222): peeking at a 95% interval 58.0-63.9% (about 44% after 5,000-block burn-in), 8.5% wrong-sign stops; fixed N 4.5-5.0%; asymptotic confidence sequence 2.4-3.4%, needing 1.6-1.7× the sample.
- Swiss (dossier :114-130, 218-230): rerun changed qualifiers of 6 = 3.83, 4.32, 4.38; rerun Spearman 0.43, 0.37, 0.43; 40 × 67 duplicates lift Spearman to 0.54, 0.51, 0.49; ten 1,600-hand rounds are worse than forty 400.

**7. Their limitations and plans.** Benchmark-agent dependence, three pairings, fixed 1 BB/100 target not comparable across formats, Bomb agents not credible, stack-unaware agents, linear value model, asymptotic coverage, heads-up excluded, no strong solver agents (paper/LIMITATIONS.md:5-17). Swiss: one frozen field per scenario, synthetic stateless agents ("within-match opponent modelling is under-represented"), 40-round horizon, duplicate results are packages (dossier :701-714). Real entrants: no 2026 submissions archived; public bots keep opponent models and use unseeded Monte Carlo; no adapter built (2026_protocol_audit.md:180-199). Nothing on adversarial agents or refreshed opponents (the only "held-out" is field construction, OUTLINE.md:102-104). Disclaimers: "Nothing here describes FullHouse 2027 competition modes" (README.md:71; variants.md:3-4). Future work: 60/80/120 rounds, AoF and Crazy Pineapple budget studies (FHR4_CORE.md:428-431). No 2027 plan.

## Part C. Reading (inference, not stated by the organisers)

Closest to contest-ready: **6-max NLHE at 100 BB, 50/100**. It is E27's default, has the Swiss code and a 900-tournament study, and is the only game E27 can run. Next: stack and seat variants (20/50 BB, 3-10 seats), which E27's per-table parameters already allow. 4-max 8 BB AoF is mature research and Note 1 calls its policy "production", but E27 has no fold-or-shove rule. PLO, Crazy Pineapple, Bomb Pot and Nit Game exist only in research code; E27 scores two hole cards (game.py:479) with no ante, discard or button state, and the organisers distrust their own Bomb and Nit agents.

Prepare, most likely first:
1. 6-max NLHE 100 BB, stacks carried over in a match; read the new fields.
2. Other blinds, stacks and seat counts; nothing hard-coded.
3. Mixed fields of house archetypes (neutral, tight, loose, aggressive, nit, station, maniac, trapper), identity only as a per-match `bot_id` with 200 actions of history.
4. Short-stack shove/fold play (8-20 BB).
5. A late-announced sponsor variant.

Expect raw chip-delta scoring, probably with duplicate or matched deals.
