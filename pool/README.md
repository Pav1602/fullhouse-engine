# Opponent pool: collected third-party bots

`pool/src/` holds unmodified `git clone`s (15 Dec 2026) of public repos. Untrusted code: read with `ast` and `grep` only, never imported or run. `registry.json` has 298 entries, one per file defining `decide(` (`get_action(` for Husky): 287 bots and 11 tools or tests (`kind`). Scripts: `/tmp/claude-1000/s/607335823378/scratchpad/poolscan/` (`analyze.py`, `scan.py`, `build_registry.py`).

| Repo | HEAD SHA | Licence | decide files | read `match_action_log` |
|---|---|---|---|---|
| TimoJanssen1/tumbleweed | 38b701d9 | MIT | 39 | 7 |
| linxkon/hellopockerFH | 966cf4fe | MIT | 114 | 0 |
| clarkechong/fullhouse-2026-goku | aca484ae | none | 31 | 0 |
| advitrocks9/fullhouse-bot | e504793d | MIT | 24 | 9 |
| ZealousEar/PokerBot main | 12bb1b25 | MIT | 5 (1 bot) | 1 |
| ZealousEar/PokerBot `finals-as-submitted` | 48163851 | MIT | 5 (1 bot) | 1 |
| txnujk09/fullhouse-poker-bot | 4fe15431 | MIT | 3 | 3 |
| luv-barnwal/crimsonbot-... | 562c64f7 | MIT | 1 | 0 |
| rdimitrescu/fullhouse-bot-arena | 9c3ae0f3 | MIT | 14 | 3 (copies) |
| NousResearch/huskyholdem-bench | eb149674 | none | 62 `get_action` | 0 |
| noaRoblesLevy/fullhouse-poker-bot | 4f938e33 | none | 0 (adapter and evaluator only, no bot) | 0 |
| aurelien-blanquet/Hackathon-Fullhouse | 49298d48 | none | 13 (bots/v2 is the bot; 6 read the log) | 6 |
| alikilic1631/Fullhouse-Poker-Tournament-GrandSlam- | 5e2453c2 | none | 64 (grep count, many versions; also holds 46 real 2026 match logs in `prevmatches/`) | 27 |
| valarccc/fullhouse-local-play | b4bc6cd0 | MIT (root) | zip only: copy of advitrocks9 bots, extracted to `valarccc__zip_extracted/` | 9 (copies) |

All ten were public and reachable. Other branches (ZealousEar x2, rdimitrescu x4) were not checked out. The rdimitrescu ones only delete files from main.

## How the 24 readers use the log (read by hand)

- Recompute from the window each call: 9 (txnujk09 x4 incl. copy; advitrocks9 bayesian_exploiter, cfr_equity_v28, cfr_kmeans_router, equity_balanced, mc_equity).
- Accumulate with dedupe or cursor: 12 (tumbleweed 7; advitrocks9 adaptive_hydra, cfr_lite, cfr_opp_profiler, cfr_variance_guard; harvey-bot).
- Accumulate without dedupe: 3 (Thorp in main, finals, and rdimitrescu copy). `src/opponent_model.py` `observe_log` re-adds the whole overlapping window into persistent counters every call, so rates are biased.

Blinds are not in `match_action_log`. Pantheon (linxkon) never reads it; it uses the current hand's `action_log`.

## Real-data findings

**No real tournament match data** exists in any working tree or in any ref's history. Checked: no JSON with top-level `match_id` and `hands`; all blobs over 300 KB and all deleted paths in `git rev-list --all`. The only history hit is `advitrocks9 sims/sample_history.json` (3 local bots, 80 hands, synthetic, deleted in fb48301). tumbleweed `tools/read_logs/` parses real Q1/Q2 logs but they are not in the repo (`Q2_MATCH_DIR`). linxkon `results/*.json` are its own arena batches.

Real statistics present:
- `ZealousEar__PokerBot__finals/data/field_priors.npz` (not on main): 6 cluster centroids over vpip, pfr, af, plus 11 population means and standard deviations (vpip 0.254, std 0.198; pfr 0.144, std 0.133).
- Leaderboard images: tumbleweed `figures/final_leaderboard.webp` (international top 5: 18.62, 6.86, 6.73, 5.53, 3.78 BB/100), goku `docs/final_leaderboard.png` (UK top 10, goku 7.57), advitrocks9 `docs/assets/leaderboard.png` (Foldilocks #15 only). Also tumbleweed `figures/field_overfolds.png` and `showdown_by_tier.png`.
- tumbleweed README: top 64 folds to a 3-bet about 87-88%.

## Husky Hold'em Bench

Interface: `SimplePlayer(Bot)` with `on_start`, `on_round_start`, `get_action(round_state, remaining_chips) -> (PokerAction, amount)`, `on_end_round`, `on_end_game`; `round_state` is an object (`pot`, `current_bet`, `player_bets`). Six players, 1000 rounds per game. Bots live in `generated/bot/`: 12 models (Opus 4.1, Sonnet 4, GPT-5, o3-pro, Gemini 2.5 Pro and Flash, Grok 4, Kimi K2, GLM 4.5, DeepSeek R1, Qwen3 235B and Coder), generated 9 Aug 2025: 12 final `player.py` plus 50 earlier iterations, 62 in all. Many iterations failed (Opus 2 of 5 ok). Data: only 390 self-play `gamelog_*.json` from bot generation; no tournament logs or leaderboard. Engine, client and server are empty submodules (clone not recursive). Three files do not parse; one calls `__import__`.

## Splits and surprises

- **Splits (decision of 15 Dec 2026, by source repository, none in two splits).** DEVELOP: `linxkon/hellopockerFH`, `TimoJanssen1/tumbleweed`, `advitrocks9/fullhouse-bot` (and the 62 Husky bots once adapted). VALIDATE: `clarkechong/fullhouse-2026-goku`, `rdimitrescu/fullhouse-bot-arena`. SEALED: `ZealousEar/PokerBot` (both refs), `txnujk09/fullhouse-poker-bot`, `luv-barnwal/crimsonbot-fullhouse-poker-bot`. Broken bots and tools: split `none`. Registry fields: `source_repo`, `family`, `split`, `scenario_eligible`, `excluded_reason`, `behaviour` (DEVELOP and VALIDATE only); the old heuristic split is kept as `split_old`; the pre-change file is `registry.v0.json`.
- **Eligibility.** A bot is excluded from scenarios if it is an organiser-bot copy (20), a failed load (9), a deliberately broken bot (3), a tool (11), or a direct copy (family similarity 0.8) of a bot in another split: a validate copy of anything in another split, or a develop copy of a sealed bot (5 bots; rdimitrescu holds copies of ZealousEar, txnujk09, crimsonbot and a linxkon bot). Eligible: DEVELOP 154, VALIDATE 28, SEALED 6.
- **Sealed guard.** Nobody runs a sealed bot without a line in `SEALED_LOG.md`. `pool/qual/run_all.py` and `pool/scenarios/make_field_v0.py` refuse sealed bots unless `--unseal "<reason>"` is given and append reason, date and command to the log. `bench.scorecard` already did this. The qualification run of the six sealed bots predates the guard and is logged retroactively.
- linxkon contains a Sohu-platform client (`competition_client`); `hero_bots/bot_sohu_*` import `importlib`, which is banned.
- goku and Husky have no licence: private sparring only.
- A folder `src/organisers__fullhouse-research-03/` appeared during this task. I did not create or analyse it; it is not in the registry.
- State detection is a static heuristic; sibling-module state is flagged in `notes`. `runs_in_sandbox` and `ms_per_decision` are null.
