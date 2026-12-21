# Fullhouse repo audit (read-only; ground truth from code)
OFF = /home/claude/uzlez/fullhouse-engine (official, season 1, last commit 24 May 2026)
FORK = /home/claude/pav1602/fullhouse-engine (ours, single squashed commit d512bf4, 2026-05-30)
Unknowns are flagged UNKNOWN. Nothing in either checkout was modified or run.

## A. Exact game rules (OFF engine/game.py; FORK game.py is byte-identical)
- Blinds 50/100, start stack 10000, max 9 players (game.py:27-30). No antes, no burn card.
- Heads-up (n==2): dealer is SB, SB acts first preflop, BB first postflop (194-238). 3+: SB=dealer+1, BB=dealer+2, UTG after BB.
- Short blinds capped at stack and marked all-in (324-342). Blinds appear in action_log as small_blind/big_blind.
- Deck: 52 cards, random.Random(seed) if seed given else global random (357-368). Hole cards dealt 2 per player in seat order (375).
- Validation (383-413): unknown action -> fold; check when owed -> call; call when free -> check. Raise amount is a raise-TO total, snapped up to current_bet+min_raise; if >= stack becomes all_in; missing amount = 0.
- A short all-in raise below the last full raise does NOT reopen action (244-256).
- Quirk (267-302): if only one non-all-in player remains after an all-in, that player still gets an action_request with no live opponent.
- Side pots from total_invested levels; odd chip to first winner; chip invariant checked (480-517).

## B. What the bot receives
- action_request keys (555-574): type, hand_id, street, seat_to_act, pot, community_cards, current_bet, min_raise_to, amount_owed, can_check, your_cards, your_stack, your_bet_this_street, players, action_log.
- players[i]: seat, bot_id, stack, state, is_folded, is_all_in, bet_this_street, hole_cards=None (opponent cards hidden).
- action_log entry: {seat, action, amount}. NO street field. raise/all_in amounts are raise-to totals; call is chips paid.
- OFF sandbox/match.py adds state["match_action_log"] (last 200 entries across hands, each {hand_num, seat, bot_id, action, amount}) to action_request only (match.py:42-44, 219-222, 298-306).
- hand_complete (576-596): winners, showdown, revealed_cards, hand_strengths, action_log, events, final_stacks. OFF match.py _play_hand (286-312) loops only on action_request and does NOT send hand_complete to bots. So in the official sandbox a bot never directly sees showdown cards or winnings; it can only infer from match_action_log (actions, no cards).
- Warmup: {"type":"warmup"} sent before hand 1, reply discarded (match.py:172-189; runner.py).
- Opponent identity: players[].bot_id is visible and match_action_log has bot_id. Whether production ids are stable across matches is UNKNOWN (fork portal route maps bot_id to DB UUID: inference only).
- Persistence: one process per bot per match; module globals persist across hands, not across matches.
- Protocol: newline-delimited JSON over stdin/stdout to sandbox/runner.py, which loads bot.py and calls decide(state).

## C. Sandbox and validation limits (OFF)
- Per-decision timeout 2 s (ACTION_TIMEOUT), thread-based; stuck thread not killed (runner.py). Warmup timeout 30 s. Bot load time not limited by runner; parent readline has no timeout.
- Timeout/exception/bad return -> fold.
- Docker python:3.10-slim, 768 MB, 0.5 CPU, tmpfs 20m, --network none --read-only --no-new-privileges, user 1000 (match.py:116-153). Only BOT_PATH, BOT_DATA_DIR, ACTION_TIMEOUT env.
- Libs: eval7 0.1.7, numpy 1.26.4, scipy 1.13.0, treys 0.1.8, scikit-learn 1.5.2.
- validator.py: forbidden imports socket/urllib*/requests/httpx/aiohttp/http/ftplib/smtplib/telnetlib/xmlrpc/subprocess/multiprocessing/pickle/shelve/threading/asyncio/ctypes/runpy/importlib. os is ALLOWED. AST bans __import__/eval/exec/compile and os.system/popen/exec*/fork/kill/remove etc. FORBIDDEN_CALL_PATTERNS defined (l.68) but unused.
- Size: bot.py <=5 MB, data/ <=200 MB, package <=250 MB; only bot.py as root .py; no .py in data/; no symlinks. .py, dir or .zip accepted. Import time not timed by validator.
- OFF README: 1-5 June 2026, prize 4000 GBP, deadline 31 May 23:59 UTC; one patch window between Day 1 and Day 5; D1 hand histories downloadable as JSON.

## D. Tournament machinery
- engine/tournament.py: swiss_pairing sorts by cumulative_delta desc, tables of 6, stragglers folded into last table (6-10 players). compute_standings: cumulative_delta desc, matches_played asc, best_match_delta desc, bot_id asc. select_finalists(n=64).
- 400 hands per match (OFF README, schema default; production runner not in repo, so UNKNOWN beyond docs). Top 64 advance; finals night single-elimination live (format NOT in code: UNKNOWN). Production queue is in a private ops repo.
- db leaderboard: dense_rank by cumulative_delta only. chip_delta = final_stack - 10000.

## E. diff -ru engine/ and sandbox/ (OFF vs FORK)
- engine/game.py identical. FORK lacks engine/tournament.py.
- FORK sandbox is an OLDER snapshot: 256 MB, tmpfs 10 MB, single bot.py, no warmup, no match_action_log, no zip, default 200 hands, python:3.11, no sklearn; runner uses SIGALRM (Unix only; no timeout on Windows); validator forbids os/open/threading.
- BIGGEST DIFFERENCE: FORK match.py BROADCASTS hand_complete (with injected all_hole_cards) to every bot after each hand. OFF never does. Our harness does the same (match_runner.py:267-273).
- Harness runs bots in-process with NO 2 s timeout and reuses module state across matches.
- Fork queue/ matchqueue/ portal/ schema are old (200 hands, 32 finalists).

## F. skantbot8 audit (bots/skantbot8/bot.py, 2284 lines)
- Pipeline: decide() l.2245-2284: reset equity cache, our_match_delta (approx; raise-to totals overcount), update_opponents_from_log, position, seeded RNG (crc32 hand_id+seat), route to decide_preflop_6max / decide_postflop; fallback check/call-cheap/fold; time check (1.6 s) only AFTER compute, never cuts Monte Carlo short.
- CRITICAL: update_opponents_from_log (705-823) returns unless state["type"]=="hand_complete" (706). All opponent stats come from hand_complete events/showdown. OFF match.py never sends it and the bot never reads match_action_log. If production matched OFF, the whole opponent model stayed at priors (inert). What production sent is UNKNOWN.
- Likely bug (only matters if hand_complete delivered): showdown strength = eval7.evaluate/7462 (744-747); eval7 scores are huge integers (my test: 759634 king-high, 17611120 pair of aces), so wtsd_strength >> 1 and barrel/bluff freq *= 1 - k*(wtsd-0.5) (2125, 2159) goes negative, shutting off bluffs.
- Config: ~99 fields; MC sims 300/400/600 flop/turn/river; time_budget 1.6 s.
- Preflop: PokerCoaching-derived charts, pure frequencies, scaled by position, stack tightness, field widening, scenario tightness, tanh standing modifier. Only BTN/BB flat-call; others 3bet or fold. Cold 3bet: only AA/KK/QQ/AKs jam. 4/5bet jams only KK+/AKs. 2-way pots use HU charts. Open 2.02bb, 3bet 4.23x/4.47x. passes_variance_check uses 100-sim equity vs random even for premiums.
- Postflop: equity via Monte Carlo eval7 vs aggressor_likely_range (single villain even multiway) else vs random capped at 3 opps. Value bet eq>=0.563 (0.898 pot); c-bet freq 0.636 less texture, x0.574^(n_opp-1); barrels bluff 0.05/0.04. Facing bet: raise only eq>=0.769, call if eq >= pot odds+0.1015+extras. NO semi-bluff raises, check-raises or floats. River: MDF rule, never raises facing a bet; ignores opponent profile.
- Stats tracked: vpip, pfr, three_bet, fold_to_3bet, fold_to_cbet dry/wet, fold to 2nd/3rd barrel, donk, check_raise (last two unused), AF, re-raise freq, bet size pct, wtsd strength. Maniac/station tags use raw VPIP/PFR thresholds (825-852).
- Weaknesses: (1) opponent model possibly dead in production; (2) equity vs ranges is hand-class based, single-villain approximation multiway; (3) predictable/passive: no bluff raises or check-raises, easy to exploit by aggression; (4) pure-frequency charts, tightness multipliers only; (5) opp_profile = first non-folded player, not the aggressor; (6) was_pf_aggressor from last raise anywhere in log; (7) match_delta approximation; (8) position label shrinks with busted players; (9) time check does not bound compute; (10) tuned on LLM tight-folder pool that is a guess at the real field.

## G. Recorded lessons by file
- docs/season1/Tournament analysis.md: pre-event planning chat only (28 Apr, stale assumptions 200 hands/32 finalists/256 MB); advice unverified: exploit not GTO, CRN seat swap, held-out opponents, Bayesian stats, patch window is only cross-match learning, SIGALRM Windows issue.
- BOT_BUGS.md: os import rejected by validator; uncapped owed in pot odds; Mode A over-aggressive cbet/barrel caused 7 of 12 bust hands; stage-B fix regressed hand 38; nondeterministic equity RNG.
- docs/season1/STAGE_EF_FINDINGS.md: pot odds not the real bug, range/equity model is; unseeded MC RNG made CRN ~30% effective; CRN self-compare passes via fast path so tests nothing.
- docs/season1/STAGE1_DIAGNOSIS_v77.md / TRACE_2A*/2B: 7.6 beat 22/23 pool bots HU, lost only to min_raiser (-2493 +/- 461); range model wrongly equated raises with strength; raise-freq stat redefined as true re-raise freq; Phase 2b stripped (never fired); bot raises facing a bet only 1.9%.
- docs/season1/PLAN_7.8_parser_fix.md: silent range-parser bug dropped most hyphenated chart entries (HU_BB_CALL 17/19), bot folded most BB defends; fixing gave about +1280 per opp per match in 6-max.
- docs/season1/PLAN_7.9_sweep.md, docs/season1/SWEEP_V80b_MORNING_CHECKLIST.md: NSGA-II / Optuna sweeps on AWS spot (c7i.48xlarge ~1.84 USD/hr).
- REMEDIATION_7.10-7.12: preflop action log boundary bug, BB defender path, narrow_range collapse, missing combo-level ranges; an LLM claim that 7.12 closed bust-195 was falsified.
- docs/season1/V80b_POSTMORTEM.md: 60-param sweep (1110 trials) overfit train (trial 189 lost +10038 on heldout); 1D sweeps flat; train pool (tight LLM folders) vs heldout (stations/maniacs) structurally different; ship 7.13.
- V81 plan and step notes: relative bet-size signal kept (+19 chips/opp heldout); per-opponent narrowing REJECTED (AF mislabels tight LLM bots as maniacs); sweep 8.1 rejected; ship skantbot8 (03c3db6, tag v81-step1-bet-sizing); pool VPIP median train 0.187 vs heldout 0.656; trace tables and paper hands before changes.
- docs/season1/bot_logging_NOTES.md: opt-in JSONL logging via SKANT_LOG_PATH in dev bots only. CONTRIBUTING/README (fork): stale copies of official.

## H. Harness
- Pool (harness/opponents/registry.py), 32 bots: 4 reference (aggressor, mathematician, ref_bot_2, shark), 16 archetypes (all_in_monkey, calling_station, cbet_punisher, donk_bot, fit_or_fold, limp_machine, loose_passive, maniac_aggro, min_raiser, minbet_bot, overbet_bot, push_fold, sticky_trap, super_nit, tag_value, uniform_random), 12 LLM-written (chatgpt-2/7/12, claude-4/9, deepseek-5/10, gemini-1/6/11, grok-3/8). Pool guessed from README prompts; real field behaviour UNKNOWN.
- Splits: TRAIN_EXPANDED 23 / UNSEEN 7; V81 rebalance 22 / 8.
- Matches: match_runner.py in-process, default 200 hands, 10 tables, modes 6max and hu. CRN: deck seed = seed*1000003+hand_num; 1 test bot + 5 opps sampled by Random(f"{seed}_{t}"); random seat S; swap run at (S+3)%6; paired_diff = A-B; A==B fast path forces 0.0 (l.346, 411).
- Throughput: ~2300 matches x 200 hands in ~52 s on 16 workers (archive/season1/scripts/trial_106_baseline.log); ~33 s/trial on c7i.48xlarge; 530-540 s/trial locally (PLAN_7.9).
- Results in harness/results: Optuna .db (~138 MB), bust_survey_*.json, gate/pool_signature JSONs, trial_*.log.
- REAL June 2026 competition hand histories or logs: NONE in either repo (searched JSON/db/log).
