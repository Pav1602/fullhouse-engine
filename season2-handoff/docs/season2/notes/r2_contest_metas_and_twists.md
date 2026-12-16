# R2: contest metas and twists (2026-12-15)

Method note: WebFetch returns a summary from a small model, not the page text. "Read" below means I read that summary of the page; "snippet" means a search result only. PDFs (Battlecode postmortems, MIT variant.pdf) would not decode, so they are unread. Not found at all: Screeps, CodinGame, RoboCup, Lux or Halite post-mortems on "copies of the last winner", and any contest's hidden-population design doc. Nothing here is verified by running anything.

## 1. MIT Pokerbots: variant by year

| Year | Variant | Winning / top approach | Source (read or snippet) |
|---|---|---|---|
| 2013 | not named | 2nd in team bracket: opponent stats set aggression, 10,000 Monte Carlo rounds, no big lookup tables | mit.edu/~jlrubin/projects/pokerbots (read) |
| 2016 | heads-up PLO | a student repo only | github.com/suryabhupa/MADbot (title only) |
| 2017 | not confirmed; helper code has "discard logic" | winner: CFR, state abstraction, bucketing, off-tree handling | github.com/Fro116/Pokerbots (read) |
| 2021 | "Blotto Hold'em" | no winner write-up found | mitpokerbots org / course notes (snippet) |
| 2024 | Auction Hold'em | GTO Wizard team: precomputed 1755x1326 equity-difference matrix, bid x1.8 (tuned by simulation), depth-limited subgames, TimeManager; placing not stated | github.com/gtowizard-ai/mitpoker-2024 (read) |
| 2026 | 3 hole cards, discard one face-up after flop | no winner found | github.com/mitpokerbots/engine-2026 (read) |
| 2027 | secret, revealed early Jan 2027; "over $50,000" | n/a | pokerbots.org (read) |
| 2023, 2025 | not found | n/a | n/a |

## 2. Findings

**F1. MIT keeps a vanilla engine and changes the game yearly.** The engine-2025 README says it is the vanilla reference and "Do not update this repo to implement the yearly game variant" (read, github.com/mitpokerbots/engine-2025). The 2024 repo says organisers make a new variant each year. Implication: the only things that carry over are variant-independent parts (evaluator, time budget, search shell, equity code). Build those as modules and keep the game rules in one swappable file.

**F2. The 2024 team's design split cleanly into portable and variant-specific parts.** Its own README says the depth-limited solving shell would stay if a learned value net replaced the heuristic. The evaluator, the equity matrix and the 1.8 multiplier were specific to Auction Hold'em (read, same repo). Implication: our twist-readiness depends on a generic "subgame solve with a leaf heuristic" shell and a fast Monte Carlo harness for tuning single multipliers.

**F3. Organiser side games add a second skill.** MIT ran a Blotto allocation game ("Blotto Day", submissions closing Thursday 4 Dec) ahead of the January event (read, pokerbots.org/blotto). Implication: season 2 may include non-poker or hybrid challenges; a population-adaptation layer should not assume cards.

**F4. IMC Prosperity is the closest analogue to "designed opponent populations".** Organiser-written bots ("Olivia" buying daily lows and selling highs; a hidden taker bot in Macarons) were the house opponents. The 2nd-place team says similar hidden taker behaviour had already appeared in Orchids in Prosperity 2, and Squid Ink was handled by a pattern found in Prosperity 2 (read, github.com/TimoDiehm/imc-prosperity-3). They credit "structural understanding over optimization," few parameters and stable parameter regions. Implication: designed opponents are probably simple rule-based machines recycled across seasons; detecting a rule from logs beats fitting a model. Test: can our bot classify a rule-based archetype from `match_action_log` in under 60 actions?

**F5. In Prosperity 3, public identity changed the information.** Round 5 made trader IDs public, so the 2nd-place team replaced inference with a direct ID check (read, same repo). Implication: `bot_id` may become more informative in season 2; keep any opponent store keyed on `bot_id` but able to fall back to seat.

**F6. Crowding is real and measurable.** CMU Physics (1st USA, 7th global) wrote that their Round 4 algo closely resembled the global winner's, that manual-round players clustered on "nice numbers" such as 17 and 73, and that organisers ruled hardcoding on sample data cheating and forced a re-run (read, github.com/chrispyroberts/imc-prosperity-3). Implication: once write-ups are public, expect many near-identical bots; payoff comes from the residual (tails, adaptation), not the shared core. Do not hardcode against season 1 data.

**F7. Reused infrastructure survives rule changes; strategy does not.** A Battlecode 2020 team cites a rival's view that pathfinding, resource gathering and attack code "survive rebalancing" (read, stonet2000.github.io/battlecode/2020). The same page shows a nerf after the sprint tournament (vaporator from 7 soup/round at cost 1000 to 2 at cost 500) that killed the then-winning lattice, and drone harassment spreading from one team to others within one qualifier cycle. 5 Musketeers 2022 and SPAARK 2025 also report reusing and replacing old pathfinding (snippets only). Implication: the "counter to the counter" arrived within a single tournament cycle, so any edge from a public write-up has a weeks-long half-life. Budget for iteration after the rules drop, not before.

**F8. LLM-written and LLM-played poker has two documented failure modes: never-fold and over-fold.** LLM Poker Arena (read, mattohan567.github.io/AI-Poker-Arena/, 15,000 hands, self-described as too small): DeepSeek folds to 31% of raises, Gemini and Mistral fold 62%; all models loose by pro standards; Gemini claimed 90% confidence and won 38%. PokerBattle.ai (secondary, pokernews.com/news/2025/11/poker-bot-battle-results-49971.htm and pokerlistings): Llama 4 VPIP above 60%; models tended to call or raise rather than fold when uncertain; showdown info rarely used. GTO Wizard benchmark (read, arxiv.org/html/2603.23660): GPT-5.3 3-bets only the best hands and calls the rest, actions correlate too strongly with specific hands, models do not reason over opponent ranges; best LLM -16 bb/100. Poker Arena (read, arxiv.org/html/2606.13815, 1,000-hand sessions): sizing calibration was the main chip leak for the worst model; seeding memory helped one model and hurt two (none significant). Husky Hold'em (read abstract, neurips.cc/virtual/2025/122372): Claude 4 Sonnet topped; balanced or aggressive bots ranked above defensive ones. Implication: a season 2 pool built partly from LLM-style bots will contain callers that never fold (value-bet thin, stop bluffing) and tight folders (bluff more), and both are readable from fold-to-raise within about 30 observations. This matches our existing relative-signal rule.

**F9. Imitation of visible winners is a standard second-season move.** A Lux Season 3 9th-place deck used imitation learning on top teams' match results (snippet, speakerdeck). A Hungry Geese 3rd-place solution scraped public episodes with leaderboard above 1200 (snippet). Implication: if Fullhouse exposes any replays, assume rivals will clone the top bots; our observation window is only the action log, so prefer behaviours that stay profitable when the opponent knows them (mixed, hard to read).

**F10. Organisers make evaluation errors too.** ACPC 2016 run-off matches reused one card sequence, biasing results until rerun (secondary, CMU/UCSD news pages). Implication: keep our own duplicate-deal evaluation and do not trust one leaderboard.

**F11. Halite shows growth, not a documented copy flood.** Halite II had about 6,000 players, III about 4,000 (read, Wikipedia). I found no source that says copies of the last winner flooded the field in any contest. The claim "copies flood the field" is therefore unproven here.

## 3. Forecast of the season 2 field

- More entrants will start from posted finalist repos and from LLM coding agents (F6, F9; confidence medium; the 500+ season 1 entry count is already in our notes). Expect a bigger pack of competent but near-identical tight-aggressive bots. They will cluster on the same standard sizes and commit thresholds (F6; medium).
- The pool will still contain LLM-style extremes, loose never-folders and over-folders (F8; medium-high for the existence, low for their share).
- Designed house opponents will be simple, rule-based and readable from logs (F4; medium-low, one analogue only).
- Hidden identity could become more visible, or less (F5; low).
- The variant will change something non-poker-shaped, such as stack depth, a twist mechanic, or an allocation side game (F1, F3; medium that something changes, low on what).
- A late change will not fully reset the field: infrastructure survives, strategy shifts within one cycle (F7; medium).

## 4. Twist readiness checklist

1. Game-rules module isolated from everything else (F1).
2. Fast evaluator and equity tables with a regeneration script, not hand-built tables (F2).
3. Generic depth-limited solve with a swappable leaf value (F2).
4. Monte Carlo tuner for single multipliers using common seeds (F2, F10).
5. Time governor that reads the budget from the first message (2024 TimeManager).
6. Opponent store keyed by `bot_id` with seat fallback, fed only by the action log (F5).
7. Archetype classifier from fold-to-raise, raise rate and sizing, with shrinkage to a prior (F4, F8).
8. Synthetic opponent generator: loose never-folder, over-folder, rule-based rotators, so a new variant can be sparred in a day.
9. Paired-deck, all-rotation harness with a stated bar.
10. A rollback bot that ignores the new twist, for a hedge.
11. Debug counters showing which module changed each decision.

## 5. Top 5 by expected value

1. Build a log-only archetype detector and test its speed on rule-based bots (F4, F8).
2. Build the swappable-rules plus generic solve shell (F1, F2); two-day variant cost depends on it.
3. Test robustness when the opponent knows our policy: confirm the profit does not vanish against a copy of our own bot (F6, F9).
4. Spar against synthetic never-folders and over-folders, plus a pack of cloned finalist-style bots (F6, F8).
5. Keep `bot_id`-keyed state with seat fallback (F5).

## 6. Ideas of my own that are in no source (speculation)

- Ship two policies and pick by a fold-to-raise test in the first 40 actions of a match.
- Use our own previous action sizes as a "clone detector": a bot that matches our sizes closely may be a copy of a public repo.
- Add a non-poker mini-game test set (a Blotto-style allocation) to check that the adaptation layer does not hardcode cards.
- Keep a fixed fraction of tuning compute for the two days after rules drop, instead of spending it before.
