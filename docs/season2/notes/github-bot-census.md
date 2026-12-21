# GitHub bot census: Fullhouse Hackathon season 1 (run 15 Dec 2026)

Nothing downloaded was executed. Clones used `git -c core.hooksPath=/dev/null clone`; files were only read, and JSON was parsed with `python3 -I`.

## Note on the engine repo location
The brief named `uzlez/fullhouse-engine`. The API call to `uzlez/fullhouse-engine` still returned data: GitHub redirects it to `mbatv/fullhouse-engine`. The `uzlez` account has since 404'd, per the coordinator's correction. All fork and compare calls were repeated against `mbatv/fullhouse-engine` and the fork list is identical (39 forks, same names and dates). `mbatv`'s other public repos (`notion-news-feed*`, `gfv-news-feed`, `Defense-tech-news-feed`, `sgghack`, `open-invest-mcp`, `open-investor-mcp`) have nothing to do with poker. `mbatv/fullhouse-engine` itself: last push 2026-05-24, 5 branches, 21 files, MIT.

## Commands and hit counts
| Command | Hits |
|---|---|
| `gh api repos/mbatv/fullhouse-engine/forks --paginate` (and the same against `uzlez/...`) | 39 forks |
| `gh api repos/uzlez/fullhouse-engine/compare/main...<owner>:<branch>` for the 12 forks pushed more than 1h after creation | 11 returned data, 1 error (see forks) |
| `gh search repos "fullhouse hackathon" --limit 100` | 13 |
| `gh search repos "fullhouse poker bot"` | 9 |
| `gh search repos "fullhouse-engine"` | 12 |
| `gh search repos "fullhouse bot"` | 4 |
| `gh search repos "fullhouse poker"` | 13 |
| `gh search repos "fullhouse hackathon season 2"` | 0 |
| `gh search code "match_action_log" --limit 100` | 100 results in 25 repos (capped) |
| `gh search code "fullhousehackathon"` | 47 results in 17 repos |
| `gh search code "revealed_cards match_id"` | 0 |
| `gh search code '"warmup" decide'` | 0 |
| Repos created since 1 Sept 2026 that mention Fullhouse (from the above, by `createdAt`) | 10 (noaRoblesLevy, valarccc, Chien-Wu, FreddyyAndrews x2, angelo-barone, ben-rainer, blackbeltwad, gavinok29-bit, Solarcemir; the last six are not Fullhouse S1, see below) |
| Tree, README and branch scan of 55 candidate repos (`gh api repos/<r>/git/trees/<branch>?recursive=1`) | all scanned |

Search is unlikely to be exhaustive. `gh search code` caps at 100 and misses forks and unindexed repos.

## Forks
Total forks: 39. Created 2026-05-09 to 2026-12-04.
Pushed more than 1h after creation: 12. Of those, `ahead_by` > 0: 9. Not ahead: rohansharmacode, lucashsu007-create/fullhouse-engine, agrawalneel25. `vladimirfilip` returned "no common ancestor" (history rewritten); I inspected its tree directly.

| Fork | Created | Pushed | ahead_by | Changed files (sample) |
|---|---|---|---|---|
| rdimitrescu/fullhouse-bot-arena | 2026-12-04 | 2026-12-08 | 22 | known; collects other competitors' bots under `bots/` |
| Neev-Dhall/fullhouse-engine | 2026-12-03 | 2026-12-14 | 27 | `bots/fullhouse_bot/bot.py` (59 KB), `arena/*`, `recalib/*` (recalibration tooling), 9 branches |
| abayojumumichael/fullhouse-engine | 2026-05-28 | 2026-10-27 | 1 | `bots/quant_ai/bot.py` (17 KB) |
| Benjamin-Yu-Sheng-Chang/fullhouse-hackathon | 2026-05-28 | 2026-06-03 | 14 | `bots/*/v*/bot.py`, preflop range JSONs, `CODEX.md`, `bots/STRATEGY_COMPONENTS.md` |
| Mehedi-dev-2404/fullhouse-engine | 2026-05-27 | 2026-05-31 | 8 | `bots/mybot/bot.py`, `data/blueprint*.npz` (CFR checkpoints), `axiom_submission.zip` (122 KB) |
| ds726/fullhouse-engine | 2026-05-27 | 2026-06-01 | 2 | `bots/template/bot.py`, `.vscode/settings.json` (nothing useful) |
| famadeo/fullhouse-engine | 2026-05-21 | 2026-05-22 | 9 | `bots/codex_holdem/bot.py` (89 KB) + `data/model.json`, `sandbox/runner.py` modified |
| vladimirfilip/fullhouse-engine | 2026-05-13 | 2026-10-30 | n/a | 425 files, 3 branches; `bots/` holds ~40 other people's bots (Linglingletsgo_*, TobyCoad_*, Littleguygabe_*, neel_*, saroopjagdev_mybot, Pav1602_skantbot..4 which are ours) |
| rohansharmacode, lucashsu007-create, agrawalneel25 | various | various | 0 | pushes with no diff |
| 27 other forks | | pushed <= 1h after creation | not compared | untouched copies |

Non-default branches of the most active forks were counted (`gh api repos/<r>/branches`): Neev-Dhall 9, vladimirfilip 3. Their content was not diffed beyond the default branch, so unlisted branches may hold more.

## Table of new repos
"MAL" = bot code reads `match_action_log` (grep over the clone for cloned repos, code-search hits for the rest; "n/c" means not cloned and no hit). Cloned = under `pool/candidates/<owner>__<repo>/`.

| URL | Stated result | Last push | Licence | Bot file(s) and size | MAL | Real data in tree | Cloned |
|---|---|---|---|---|---|---|---|
| https://github.com/BouillieAnonymous/4fullhousehackathon | none stated (portfolio of ~30 bot versions; mentions Qualification 1 match data) | 2026-06-09 | none | `提交/<ver>/bot.py` (13.x series) | yes | **`round1data/` 37 real match JSONs (9.1 MB)**; `docs/research-runs` 318 files (15 MB); `docs/official-fullhouse-engine` 1225 files (110 MB, local sim output, not real) | yes |
| https://github.com/alikilic1631/Fullhouse-Poker-Tournament-GrandSlam- | finalist ("Fullhouse 2026 Tournament Finals"); no rank | 2026-11-15 | none | `submission/bot.py`; `fullhouse-engine/bots/v15_12c/bot.py` 133 KB | yes | **`prevmatches/` 46 real match JSONs (22.7 MB)**; `imperial-ai-hack/hands/` 12 files (6.1 MB, different event) | yes |
| https://github.com/HamzaKhan2002/Quadrature_FullHouse_Hackathon | none stated; reads like a post-mortem (`docs/postmortem.md`) | 2026-07-16 | none | `bots/bot.py` 21 KB, ~30 `bot_exp*.py` up to 41 KB | yes (and `results/exp016_step1_match_action_log.md` confirms the sandbox injects it) | `archive/matches/` 16 match JSONs, ~1.3 KB each, bot lists only, 0 hands | yes |
| https://github.com/londrwus/fullhouse-poker-bot | 1st of ~500 in qualifiers, 26th in finals | 2026-07-27 | MIT | `bot.py` 160 KB | yes | none; `eval/` scripts | yes |
| https://github.com/lucashsu007-create/fullhouse-hackathon-write-up-repo | 5th, International Championship (live finals) | 2026-09-26 | MIT | `bots/custom/bot_v23_meta_counter/bot.py` 157 KB, `hero_bots/bot_v24_meta_counter/bot.py` 165 KB | `backtest.py` only | `presets/*.json` (pool presets), `.claude/skills`; no match data | yes |
| https://github.com/Owen621/fullhouse-poker-bot | 45th in Q2 (top 64), 21st in finals; Q1 186th | 2026-06-07 | MIT | `bots/mybot/bot.py` 14 KB | no | none | yes |
| https://github.com/PurujitAggarwal/Fullhouse-hackathon-poker-bot | top 100 of ~300 | 2026-06-04 | MIT | `bots/mybot/bot_impl.py` 32 KB, `opponent_model.py` | yes | CFR data only (`cfr_data/strategy_4max.json` 10 MB) | yes |
| https://github.com/utsochaudhuri/lomaans-poker-table | top 80 of 500+, finals shortlist (Q1 rank 43, Q2 rank 38) | 2026-06-12 | MIT | `bots/lomaan_improved/bot.py` 70 KB | no | **leaderboard screenshots** `assets/leaderboard_q1_rank43.png` (86 KB), `leaderboard_q2_rank38.png` (82 KB), `finals_invite.png`, `field_bust_rates.png`, `opponent_scatter.png` | yes |
| https://github.com/gonfdcg/FH-poker-bots | 44th in Q1 | 2026-11-15 | MIT | `bots/rangemc_v5/bot.py` 38 KB | yes | none | yes |
| https://github.com/noaRoblesLevy/fullhouse-poker-bot | none (built "for the Fullhouse 2027 hackathon (London)"; "format not announced") | 2026-12-13 | none | `pokerbot/` modules, no `bot.py` yet | no | none | yes |
| https://github.com/sridharadhrit-sudo/Fullhouse_poker_bot | none | 2026-10-01 | none | `rl_policy.py` 24 KB, `train.py` | no | `gto_ranges.json` 62 KB | yes |
| https://github.com/valarccc/fullhouse-local-play | none (Chinese LAN play client derived from advitrocks9/fullhouse-bot) | 2026-10-11 | NOASSERTION | `fullhouse-bot-source.zip` 1.4 MB | n/c | none | yes |
| https://github.com/wowthecoder/fullhouse-pokerbot | none; `openpoker_metrics.json` 50 KB | 2026-10-06 | MIT | `bots/my_bots/complete_v3.py` 176 KB | in sandbox copy only | `equity_tables.json` 16.5 MB, `opponent_priors_6max.json` | yes |
| https://github.com/vladimirfilip/fullhouse-engine | none (fork, 40 other people's bots, incl. our skantbot1-4) | 2026-10-30 | MIT | `bots/saroopjagdev_mybot/bot.py` 143 KB, `bots/vlad/bot.py` 93 KB | no | none | yes |
| https://github.com/Neev-Dhall/fullhouse-engine | none (fork, Dec 2026 work) | 2026-12-14 | MIT | `bots/fullhouse_bot/bot.py` 59 KB, `recalib/` | no | none | yes |
| https://github.com/abayojumumichael/fullhouse-engine | none | 2026-10-27 | MIT | `bots/quant_ai/bot.py` 17 KB | no | none | yes |
| https://github.com/Chien-Wu/poker_arena | none (generic 2-9 player simulator; vendors ~15 `up_*` upstream bots incl. `up_fullhouse`) | 2026-10-02 | NOASSERTION | `bots/up_fullhouse/` (bot.json, wrapper) | no | none | yes |
| https://github.com/FreddyyAndrews/poker-tournament-runner | n/a (IEEE uOttawa x LARUS hackathon, 21 Nov 2026; bots from Claude/Opus/Fable written by their harness) | 2026-12-14 | MIT | `champions/fable_bot_d2451d/bot.py` 27 KB | yes (kit passes it) | `docs/images/hackathon-qualifier-standings.png` 345 KB etc.; `champions/` | yes |
| https://github.com/FreddyyAndrews/poker-hackathon-kit | n/a (same Nov kit) | 2026-11-21 | MIT | `bots/template/bot.py` 3 KB | yes | none | yes |
| https://github.com/angelo-barone/poker-hackathon-bot | 1st of 21 in qualification, 2nd overall, Best Exploitative Algorithm (uOttawa event, not Fullhouse) | 2026-11-26 | MIT | `my_bots/im_just_in_mech_eng/bot.py`, `sparring/london_lucashsu/bot.py` 144 KB (a copy of a Fullhouse finalist bot) | yes | none | yes |
| https://github.com/ben-rainer/poker-bot | uOttawa event | 2026-11-21 | MIT | `my_bots/_claude_v2/bot.py` 124 KB | yes | none | yes |
| https://github.com/blackbeltwad/redteamers007-pokerbot | uOttawa event | 2026-11-21 | MIT | `lab/snapshots/v3_1/bot.py` 29 KB | yes | `lab/results/` 151 files (self-play, not real) | yes |
| https://github.com/gavinok29-bit/poker_bot | uOttawa event | 2026-11-21 | MIT | `my_bots/gocat/bot.py` 44 KB | yes | none | yes |
| https://github.com/Solarcemir/OhWow | uOttawa event, heads-up | 2026-11-24 | MIT | `my_bots/ohwow/bot.py` 35 KB | yes | none | yes |
| https://github.com/Blessing-Emmanuel/poker-bot | none | 2026-06-04 | MIT | `bots/mybot_T5/bot.py` 54 KB | n/c (BUILD_PLAN mentions it) | none | no |
| https://github.com/HardikKaran/Fullhouse-Hackathon-2026 | none | 2026-06-03 | MIT | `src/mybot/bot.py` 41 KB | harness only | none | no |
| https://github.com/Vikknows/Fullhouse-Hackathon | none | 2026-05-25 | MIT | `bots/v13abot/bot.py` 86 KB | n/c | `trace_seed4.json` 160 KB (local trace), bust-seed JSONs | no |
| https://github.com/christopherlo1/fullhouse-bot | none | 2026-06-04 | MIT | `bots/not_so_simplebot_v2/bot.py` 31 KB | n/c | none | no |
| https://github.com/kosunghun317/fullhouse-engine | none | 2026-06-04 | MIT | `bots/replay_exploit_heuristic/bot.py` 61 KB, `bots/heuristic/bot.py` 52 KB | n/c | none (6 branches, 193 files) | no |
| https://github.com/MatusGib/fullhouse-engine | none | 2026-05-30 | MIT | `bots/fullhouse_cfr/bot.py` 27 KB | n/c | none | no |
| https://github.com/HighRiskLowYield/fold-equity | none | 2026-06-10 | none | `bot.py` 57 KB | n/c | none | no |
| https://github.com/kksingh2/fullhouse-bot | none | 2026-06-13 | none | `bot.py` 27 KB | n/c | none | no |
| https://github.com/zhen931/fullhouse-hackathon-2026 | none | 2026-06-03 | MIT | `bot.py` 54 KB | n/c | none | no |
| https://github.com/ivanooooooovivan-debug/Testing_GTO | none | 2026-08-21 | none | `bot.py` 92 KB | n/c | none | no |
| https://github.com/Lang-Chen124/poker-bot | none | 2026-05-27 | MIT | `bot.py` 12 KB | n/c | none | no |
| https://github.com/lucasvegamazzoni/fullhouse-poker-bot | none | 2026-05-31 | none | `bots/mybot/bot.py` 36 KB | n/c | none | no |
| https://github.com/maxcyn/my-poker-bot | none | 2026-06-02 | MIT | `bots/my_a2c_bot/bot.py` 7 KB | engine copy only | `performance_graph.png` | no |
| https://github.com/TobyCoad/fullhouse-engine | none | 2026-05-16 | MIT | `bots/master/bot.py` 16 KB | n/c | none | no |
| https://github.com/Atharva-Mansabdar/FullHouseHack26 | none | 2026-06-02 | none | `bot.py` 35 KB | n/c | none | no |
| https://github.com/rexheng/poker-solver | none | 2026-04-25 | none | `bot/decide.py` 10 KB | n/c | `docs/research/*.json,png` (own sims) | no |
| https://github.com/udaygarg13/fullhouse-poker | none | 2026-04-27 | NOASSERTION | none (3 branches) | n/c | none | no |
| https://github.com/FBMPsam/Quadrature_Fullhouse_Hackathon_Bot | "the bot I entered" | 2026-06-06 | none | empty repo | n/c | none | no |
| https://github.com/k-evgenii/KE-fullhouse-poker-competition | none | 2026-06-02 | none | 1 file | n/c | none | no |
| https://github.com/Benjamin-Yu-Sheng-Chang/fullhouse-hackathon | none | 2026-06-03 | MIT | `bots/github_bots/stageE/bot.py` 41 KB (copy of HardikKaran) | n/c | none | no |
| https://github.com/Mehedi-dev-2404/fullhouse-engine | none | 2026-05-31 | MIT | `bots/mybot/bot.py` 36 KB | n/c | CFR checkpoints, `logs/cfr_training.log` | no |
| https://github.com/famadeo/fullhouse-engine | none | 2026-05-22 | MIT | `bots/codex_holdem/bot.py` 89 KB | n/c | `data/model.json` | no |
| https://github.com/BouillieAnonymous/BouillieAnonymous | none | 2026-11-11 | none | profile README | no | none | no |

Not bot repos (found by search, excluded): EzeVillo/api-truco-to-three, olayemigod/RetailEdge, Tahjali11/Mythic-Edge, DooDesch-Mods/ScheduleOne-Stash, fullhouse-technology/* (3), t5115/fullhouse-submission-26 (engine plus a committed `.venv310`), satyam-kumar-singh-sys/portfolio (see season 2 section).
Already known and excluded: TimoJanssen1/tumbleweed, linxkon/hellopockerFH, clarkechong/fullhouse-2026-goku, advitrocks9/fullhouse-bot, ZealousEar/PokerBot, txnujk09/fullhouse-poker-bot, luv-barnwal/crimsonbot-fullhouse-poker-bot, rdimitrescu/fullhouse-bot-arena. Skipped as ours: Pav1602/fullhouse-engine.

24 repos cloned under `pool/candidates/` (cap 25). 974 MB total. Rules: (b) real match data, (a) stated top-64 or better, (c) commits after 1 Sept 2026. Some forks and the uOttawa repos were cloned under (c) only.

## Real data found

### 1. BouillieAnonymous/4fullhousehackathon, `round1data/` (real organiser match export)
- 37 files, 36 unique `match_id`s, 9.1 MB. 22 files contain hands (9,382 hands); the rest are metadata only (bots, status).
- Dates in `completed_at`: 2026-05-30 to 2026-06-02. Tournament labels all begin `INTERNAL-` (Qualifier-Final 1-4, Fullhouse-2026-Qualifier-v2..v5, Q1Extra, Q1Extra800, Extra-A, plus 7 unlabelled). Same schema as sandbox output: `match_id, tournament, round, status, completed_at, n_hands_target, bots[{bot_id, bot_name, seat, final_stack, chip_delta}], hands[{hand_num, street_ended, pot, community_cards, action_log, ...}]`.
- 139 distinct `bot_id`s, 118 distinct bot names.
- Path: `/home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff/pool/candidates/BouillieAnonymous__4fullhousehackathon/round1data/`.
- Separate: `docs/official-fullhouse-engine/analysis_output*` match JSONs are local simulations (seeded, 6p/hu), not event data.

### 2. alikilic1631/Fullhouse-Poker-Tournament-GrandSlam-, `prevmatches/` (real event export)
- 46 files, 45 unique `match_id`s, 22.7 MB, all with hands: 22,045 hands.
- `completed_at` 2026-06-02 to 2026-06-04. Tournaments: "Fullhouse 2026 Qualifier II" (~35 matches, rounds 1-61), "Fullhouse 2026 - Day 1" (6), `INTERNAL-Q1Extra800` (5), `INTERNAL-Q1Extra` (1).
- 169 distinct `bot_id`s, 163 distinct names. Hand records include `revealed_cards`, `winners` and `my_decisions` (empty here).
- Zero overlap in `match_id` with Bouillie's set. Union of the two: 81 matches, 277 bot ids, 235 names, ~31,400 hands.
- Path: `.../pool/candidates/alikilic1631__Fullhouse-Poker-Tournament-GrandSlam-/prevmatches/`.

### 3. alikilic1631, `imperial-ai-hack/hands/` (different event)
12 files, 12,000 hands, 6.1 MB, `saturday_r001..r019`. 7 players, blinds 10/20, 2,000 stacks, 36 distinct team names (Imperial AI hackathon, Nov 2026). Not Fullhouse, but real human-field hand histories in an events-list format with hole cards for one seat. Also `imperial-ai-hack/testbench/` (65 files, 4.5 MB) and `tools/` with clone/profile scripts built on them.

### 4. HamzaKhan2002, `archive/matches/`
16 match-metadata JSONs (~21 KB total), 67 bot ids and names, 2026-06-01. No hands. Useful only for roster names.

### 5. utsochaudhuri/lomaans-poker-table `assets/`
Screenshots `leaderboard_q1_rank43.png`, `leaderboard_q2_rank38.png`, `finals_invite.png`: visual leaderboard evidence, not machine readable.

### Not real data
Bouillie `docs/official-fullhouse-engine/analysis_output*`, `docs/research-runs`; blackbeltwad `lab/results`; lucashsu007 `presets/*.json`; Vikknows `trace_seed4.json`. These are self-play outputs.

## Season 2 preparation spotted
- https://github.com/noaRoblesLevy/fullhouse-poker-bot (created 7 Dec 2026): "built from scratch for the Fullhouse 2027 hackathon (London)". Design assumes the format will change: strategy uses its own `Card`/`GameState`/`Action` types, all format knowledge in one adapter module, table size, stacks, blinds and time limits from config. Roadmap table with cards, evaluator (checked against `treys`), local test environment.
- https://github.com/Neev-Dhall/fullhouse-engine (fork, pushes to 14 Dec 2026, 9 branches): `bots/fullhouse_bot/bot.py` 59 KB, an `arena/` of archetype bots (aggro/reader/rock) and a `recalib/` package (`ingest.py`, `measure.py`, `paired_bench.py`, `report.py`). Looks like a recalibration-against-field pipeline.
- https://github.com/rdimitrescu/fullhouse-bot-arena (known): Dec 2026 collection of other finalists' bots.
- https://github.com/vladimirfilip/fullhouse-engine: pushed Oct 2026, a shared bot pool of ~40 bots.
- https://github.com/KonstantinRogozhkin/awesome-quant-competitions (updated 15 Dec 2026): lists "FullHouse Hackathon 2027" on quantchallenges.com ("Registration open, London Q1...", rules at fullhousehackathon.com). Confirms Q1 2027 London.
- https://github.com/satyam-kumar-singh-sys/portfolio: has `content/heatmap/fullhouse.json`; just a competition-tracking heatmap, no bot.
- https://github.com/valarccc/fullhouse-local-play (Oct 2026): LAN/local human play UI with hand histories and style stats, based on advitrocks9's bot.
- https://github.com/Chien-Wu/poker_arena (Oct 2026): generic 2-9 player simulator and tournament runner that vendors ~15 upstream bots including `up_fullhouse`; implements a rank-point, 4-round, regrouping tournament format.
- Post-event adaptations of the Fullhouse kit to a different contest, the IEEE uOttawa x LARUS Poker Bot Hackathon (21 Nov 2026, heads-up, $750 prizes): FreddyyAndrews/poker-hackathon-kit and poker-tournament-runner (131 commits, last push 14 Dec; a runner with `arena/external.py`, `slumbot.py`, `gtow.py`, bots generated by Claude models), plus angelo-barone, ben-rainer, blackbeltwad, gavinok29-bit, Solarcemir. Their `pokercore/` is a rewrite of the Fullhouse engine that also passes `match_action_log`. Shows what people do when handed this kit with LLM coding agents (exploit/opponent-adaptation bots, "Best Exploitative Algorithm" side prize won by angelo-barone's bot).
- Season 1 evidence that `match_action_log` reached bots in the real sandbox: HamzaKhan2002 `results/exp016_step1_match_action_log.md` (conclusion `MATCH_ACTION_LOG_PRODUCTION_CONFIRMED`, dated 2026-06-01): engine `_build_state` does not include it, `sandbox/match.py` injects it, `MATCH_LOG_MAX_ENTRIES` 200. That is a local test, not a run in the event sandbox.

## Most valuable finds
1. BouillieAnonymous/4fullhousehackathon `round1data/`: 36 unique real match files, 9,382 hands, 139 bot ids, 30 May to 2 Jun 2026. https://github.com/BouillieAnonymous/4fullhousehackathon
2. alikilic1631/Fullhouse-Poker-Tournament-GrandSlam- `prevmatches/`: 45 unique real matches, 22,045 hands, 169 bot ids; Qualifier II and Day 1. https://github.com/alikilic1631/Fullhouse-Poker-Tournament-GrandSlam-
3. alikilic1631 `imperial-ai-hack/hands/` and `testbench/`: 12,000 real human-field hands from a different event, plus a clone/profile toolchain. Same URL.
4. lucashsu007-create/fullhouse-hackathon-write-up-repo: 5th at the live finals, with the full lineage of v16-v24 bots and a write-up. https://github.com/lucashsu007-create/fullhouse-hackathon-write-up-repo
5. londrwus/fullhouse-poker-bot: 1st of ~500 in qualifiers, 26th in finals, with a per-round post-mortem. https://github.com/londrwus/fullhouse-poker-bot
6. HamzaKhan2002/Quadrature_FullHouse_Hackathon: 16 roster files plus `docs/experiments.md` (79 KB), `postmortem.md`, and a note confirming `match_action_log` injection. https://github.com/HamzaKhan2002/Quadrature_FullHouse_Hackathon
7. Owen621/fullhouse-poker-bot (Q2 45th, finals 21st) and utsochaudhuri/lomaans-poker-table (Q1 rank 43, Q2 rank 38, leaderboard screenshots): https://github.com/Owen621/fullhouse-poker-bot , https://github.com/utsochaudhuri/lomaans-poker-table
8. noaRoblesLevy/fullhouse-poker-bot and Neev-Dhall/fullhouse-engine: the two most active season 2 preparations. https://github.com/noaRoblesLevy/fullhouse-poker-bot , https://github.com/Neev-Dhall/fullhouse-engine
