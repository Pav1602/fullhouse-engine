# Code-review census finds (15 Dec 2026)

Read-only. Nothing was run, imported or copied. The only computation was parsing JSON exports with `python3 -I` (field facts marked CALC). Tags: VIC = read in code, REP = author's own claim, CALC = counted by me from exported matches. Base path: `pool/candidates/<owner>__<repo>/`.

## Coverage
- **Read fully:** lucashsu007 (README, `finalsplan`), londrwus (README, technical-report PDF via mutool), noaRoblesLevy (all 518 lines), utsochaudhuri README, Owen621 README, PurujitAggarwal README, gonfdcg docs, alikilic README/PATCH_WINDOW/FAILURE_MODES/V13 catalog/FINAL_SUBMISSION_README.
- **Read in part:** alikilic SUBMISSION_REPORT (D2 section, grep elsewhere), Bouillie (README, two research-run reports, pav_bot_analysis head, 2 JSON sets), Hamza (README, postmortem, robustness, exp016), Neev (READMEs, commit log, `opponent_profiles`), vladimirfilip (CLAUDE.md), angelo/FreddyyAndrews (READMEs).
- **Bot code read by sub-agents (which I spot-checked at ~8 lines):** Owen621 `bot.py`; londrwus `bot.py`; lucashsu007 `hero_bots/bot_v16_squeeze_C_metacap/bot.py`; lomaan `bots/lomaan/bot.py`.
- **Not opened:** wowthecoder (grep only: no result stated), sridharadhrit, valarccc, Chien-Wu, abayojumumichael, ben-rainer, blackbeltwad, gavinok29, Solarcemir, FreddyyAndrews runner code, alikilic `imperial-ai-hack/`, Bouillie's other 300 research files.

## Part 1. Write-ups and lessons

**lucashsu007 (5th, International Championship; qualifier about 28/64; REP).** Same bot name (Pantheon) and finish as linxkon's repo, so probably one entrant (inferred).
- Gains: keeping the validated aggressive core and accepting only narrow changes (position fix, nut-region value sizing, premium squeeze, rare "capped-line" punishers). Final confirmation: +1.9 bb/100 over the qualifier bot, t about 2.8 (`README.md`).
- Failed: board-aware range narrowing ("repeatedly a negative-floor source"), broad fake-strength filters, value acceleration, pressure packages, V8-V14 exploit overlays and the read-driven engine (lineage table). Three of four "meta-counter" variants were byte-identical in results, i.e. never fired.
- Field: from released histories (36 matches, 21,273 hands) the bot busted 17/36 but won 14/36 and was top-2 in 30/36; 922 revealed showdowns netted +1.70M, and pots of 10k+ were net positive. His conclusion: "edge comes from fast chip accumulation, not survival."
- Process: released histories existed for a patch window. `finalsplan` shows he planned a "big-stack pot-control mode" and anti-station/anti-maniac rules from call/raise rates. Nothing on season 2.

**londrwus (Q1 44th; Q2 1st of about 500; finals 26th; REP).** Report `docs/technical-report.pdf`.
- Q1 failure: tuned on bluffy proxies; the real field "barely bluffed, it just called". Q2 win: opponent models rebuilt from real logs, commitment gate (30% of stack), 50 generations under paired testing (decide at 1,500+ seeds; a +500 reading at 700 seeds often reversed sign).
- Failed: capping bust-causing two-pair stack-offs, tried five ways, lost each time (+724k net at showdown); learned fold predictor, CFR blueprint and solver preflop chart all lost to the hand-tuned core.
- Field (his pooled logs): folds about 77% to opens, 70% to 3-bets, only 38% to a turn barrel; half-pot c-bets fold 44%, pot-size 67%. Bust rate 45-60%; about 37% of full-table pots are effectively heads-up.
- Contest: he states finals as 64 bots, about 40 Swiss matches of 800 hands, then top 6 into winner-take-all last-standing series up to 5,000 hands; hand histories were public; scoring "no ICM". His finals loss is blamed on tuning to a stale Q2 snapshot of the field. Named rivals: SevenDeuces, FerdaBot, Looper257, CallMeMaybe, NecessarySkew.

**alikilic1631 (finalist, no rank).** CALC and REP from `prevmatches/` (his analysis of 46 real matches): 67% bust (29/43), median delta -10,000, per-match SD about 25.5k; 92% of big-loss hands were preflop (101 deep all-ins averaging -18,362). The real field 3/4/5-bets far more than a synthetic one; the fix was AKs flat-calling deep 4-bets. Nine later patches reverted; shipped patches were "narrow structural" triggers. `bot_errors` was empty in all exports he saw; 3 matches were system-failed. States "bot ID is stable across qualifier, patch window, finals" (REP, copied from the kit README). His D2 playbook (field flags, adjust only if validated) is the cleanest patch-window procedure in the set.

**utsochaudhuri / Lomaan (Q1 #43, Q2 #38, shortlisted; REP, screenshots).** Q2: 35 matches, 13,633 hands, +283 chips/100h, 71.4% bust. Field (202 bots): median bust rate 68%; 149 bots bust in 60%+ of matches; median aggression factor about 1.85. His per-opponent river exploit table was right 46% on held-out data (coin flip). Lesson he draws from Hyperion's published design: exploits must move the opponent's range, never the decision thresholds; zero influence under 20 observations, full at 60+.

**Owen621 (Q1 186th, Q2 45th, finals 21st; same bot in Q2 and finals).** From 48 real match files: winning bots fold about 50%, call about 8%, raise about 23%; his Q1 bot called 28%. Rebuilt to "raise or fold".

**Bouillie (no result; analyst "Yunfei_8", Q1 rank 31, +10,210 per match over 12).** `round1data` (CALC and his report): leaderboard ranked by average delta per match, 5-match minimum; Q1 rank-64 cutoff +5,884, rank 65 +5,881. Of 26 unique downloaded matches, 5 were `failed` (one with `bot_errors: ["timeout"]` for his bot; only his own bot exposes this field). 5,276 logged hands: 77.9% end preflop, median pot 150, 1.7% have an all-in. Action logs carry no street labels. He studied our skantbot family (`docs/research-source-docs/pav_bot_analysis.md`): called the GTO charts frozen from 7.10 and the exploit layer the differentiator.

**Smaller.** Purujit (top 100 of about 300): Q1 build exceeded 2 s (timeouts, -6.7k average), Q2 fixed by eager loading; claims the event used 4-, 5-, 6-max and heads-up tables (REP, unconfirmed). gonfdcg (Q1 44th): aggressive Q2 retune "struggled". Hamza (did not qualify): local sandbox injects `match_action_log` (`results/exp016_step1_match_action_log.md`; a local test, not the event), 12+ anti-trap experiments all failed seed-matched retests; unseeded Monte Carlo had polluted earlier A/B results. uOttawa repos (heads-up, other event): LLM-built bots filled the table; winners used counters plus precomputed charts.

**Contest facts, from CALC on the two exports.**
- Qualifier II (`alikilic prevmatches`): `n_hands_target` is 800 in 44 of 45 matches, not 400. Of 41 complete six-bot matches, 31 ended before the target and 30 had exactly 5 busts (last bot standing). 77% of bot-match entries ended at 0 chips, 21% positive; SD of per-entry delta about 20.7k.
- Bouillie's set (internal and Q1Extra labels): targets 400 (14 matches), 800 (17), 200 (3), 100 (2); two failed records list 12 bots, alikilic's failures list 17-18.
- `bot_id` recurs across matches (up to 45 matches; zero ids with two names in alikilic's set), so ids are stable within the exports. Whether bots see the same ids in `match_action_log` is not shown.
- Hand records have `revealed_cards`, `winners`; `my_decisions` is empty; action entries are `{seat, action, amount}` only.
- Ranking metric is contradicted: portal average per match (Bouillie), chips per 100 hands (Lomaan, londrwus), cumulative (lead brief).

## Part 2. Rivals' season 2 preparation

**noaRoblesLevy (7 commits, all 7 Dec; 518 lines).** Cards, evaluator (checked against `treys`), an engine-dict adapter (`pokerbot/adapter.py`), `GameState` (`state.py`). No bot, no modelling, no solver. Believes: the 2027 format "has not been announced and will change". Handling: strategy sees only its own types; format knowledge sits in one adapter; table size, stacks, blinds and limits from state or config. Gap: `GameState` has no history field and the adapter drops `match_action_log` (`adapter.py:6-26`), so the adapter-only design cannot carry opponent modelling without redesign. Roadmap items 4-10 (about 7 of 10) are not started. Beaten by anything with an opponent model; not a threat this season.

**Neev-Dhall (fork; commits to 14 Dec; 9 branches, "devin/" agent branches).** The most advanced rival.
- Bot `bots/fullhouse_bot/bot.py` (1,541 lines): range-aware equity, commitment gate (`COMMIT_FRAC` 0.30, `STACKOFF_FRAC` 0.55), one-pair rules (fold to bets over 0.5 pot, 0.18 stack cap), Beta-shrunk per-`bot_id` stats recomputed each call from the 200-action window (`opponent_profiles`, `:646-710`; min priors, no accumulation). The gate, thresholds and `--anchor londrwus` in the paired bench show it copies londrwus's published design, one-pair cutoffs included.
- Pipeline `recalib/` (1,044 lines): ingest day-1 hand histories through adapters, measure fold-to-big-bet, archetype mix and sizing, compare with the bot's hard-coded assumptions, validate on paired bench (README: "do not patch blind"). `arena/` holds reader/aggro/rock archetypes.
- Beliefs: season 2 repeats season 1 (day-1 histories, one patch). Unknown formats are handled only at ingestion; the bot hard-codes blinds 50/100 and a 1.0 s budget.
- Weaknesses: time-budgeted Monte Carlo makes its own paired runs non-reproducible (`arena/README.md`); stats from a 25-40 hand window; bets over half pot and shoves beat its one-pair rule. A bot that changes populations mid-match, or a format with different stacks, breaks the hard-coded constants.

**Others after 1 Sept.** vladimirfilip: one commit (30 Oct, preflop table gating fix) on a Deep CFR plus preflop MCCFR bot; dormant, no season 2 text. alikilic: Nov work went to a different event. Remaining repos: no season 2 statements found (only grep). Census also lists the "FullHouse Hackathon 2027" listing (London Q1).

## Part 3. Reviews of the four strongest (by stated result)

### 1. lucashsu007 `hero_bots/bot_v16_squeeze_C_metacap/bot.py` (closest to the live bot; v23/v24 are a later branch)
- **Opens** by chart frequency: UTG/HJ/LJ 2.1bb (210), CO 2.2 (220), BTN 2.5 (250), SB 3.5 (350) (`:1362`, `:2170-2186`); heads-up SB opens 2.5; SB limps 81% over limpers (`:1488`); no isolation sizing.
- **3-bets:** 3.0x open in position, 4.0x out of position (`:2210`); premium squeeze AA/KK/QQ/AKs with one raise and a caller: `max(open*(4+callers), open+0.9*pot)` (`:2021-2039`); 4-bets 2.25x the 3-bet (`:2234`); `_VS_3BET` continues about 8% (`:1759`).
- **Postflop:** equity at least 0.72 leads 0.7 pot; 0.55-0.72 bets 0.55 at 65% in position (`:2852`); nut region 1.05 pot or jam if SPR 2.2 or less (`:2606-2633`). Cut-offs: tiny-donk raise needs bet at most 20% of pot (`:3086`), river block bet at most 25% (`:3109`).
- **Log use:** never reads `match_action_log`. Rebuilds from per-hand `action_log` into module `PLAYER_STATS` keyed by `bot_id`, never reset (`:181`, `:220`, `:307`). Passive tag at 20 actions, maniac at 5+ all-ins. The metacap punishers fire unconditionally (`:2987-3109`). Range narrowing hard-disabled (`:1096`).
- **Bugs:** `_facing_raise` scans preflop too, so the river fold tweak fires whenever anyone raised preflop (`:2440`); position `%` arithmetic wrong if busted seats vanish (`:1534`). No illegal path found.
- **Identify:** 2-3 opens at exactly 210/220/250; a 3-bet at exactly 3.0x/4.0x. **Exploit:** 3-bet its opens (folds all but about 8%); thin value river; fold to its tiny-bet raises (value only).

### 2. Owen621 `bots/mybot/bot.py`
- **Opens** `int(pot*mult)` (`:120-121`): premium 3.0x pot, 450 first in (`:196`); strong 2.5x = 375 (`:212`); steal any two cards when folded to (`:234`). "Position" is index among live seats, not button-relative (`:101-106`). No isolation.
- **3-bets:** premium to 3.0x pot, strong 2.5x; folds playable hands to 3-bets; 4-bets TT+/AQ only (`:202-207`); owed over 2,000 flips it into maniac mode.
- **Postflop:** strong bets 0.65 pot (0.72 vs fish, 0.50 multiway); medium bets 0.55 in position; draws semi-bluff 0.55; river bluff 0.75 at 25% (`:276-329`). Folds medium hands unless pot odds are under 0.15-0.25 (`:305-308`): folds to anything above about a third of pot.
- **Log use:** reads the per-hand `action_log` (`:136`), keyed by seat, with globals reset when `hand_id[:13]` changes (`:31-32`). I verified the bug: dedupe key `(i, seat, action)` (`:34`) repeats across hands, so stats freeze after the first few hands and the bot is effectively static. Thresholds 8 observations (`:40`).
- **Identify:** two opens at 375 or 450 with no limps. **Exploit:** bet 40%+ pot at its medium hands; 3-bet its wide steal range.

### 3. londrwus `bot.py`
- **Opens:** `int(open_bb*100)+100*limpers`, 2.5bb (250) champion, 2.2 in "widen" mode (`:1971`); UTG about 25%, blinds wide; never open-limps; SB completes when owed at most 100.
- **Blur:** raise-to is `inc*(1+u*0.08)`, `u` from an FNV hash of cards/board/street (`:1535-1572`): deterministic per spot, so the same hole cards give the same size. Opens land in 238-262.
- **3-bets:** value at 0.645 strength (about 7-8%); light 3-bets suited/ace 35% vs folders (`:2086-2107`); size `round(0.95*(pot+owed))`. Jams only about JJ+ vs a 4-bet and folds AK there (`:2011-2018`).
- **Postflop:** value 0.58 pot (+0.08 river); one pair bets at most 0.33 and folds to bets over 0.5 pot or 18% of stack, and to any raise (`:2433-2440`). Commit gate: margin 0.08 rising to 0.22 between 30% and 55% of stack (`:1623-1633`).
- **Log use:** recomputes from the window every call (`:1054`, `:1183`), keyed by `bot_id`, no persistent state; per-villain read at 12 samples. A bug inflates foldiness (blind posts counted as facing a bet).
- **Risks:** `import os` (`:80`); list-index-equals-seat assumption (`:1399`).
- **Exploit:** raise its small c-bets; 3-bet light; bet over half pot into one pair.

### 4. utsochaudhuri `bots/lomaan/bot.py` (Q2 submission)
- **Headline bug:** the real message schema (`bench/contract/schema.json`, 0 mentions of dealer) has no `dealer_seat`; the bot defaults it to 0 (`:926`, `:1150`), so positions are absolute seats and steal tracking, steal defence and blind-widening never fire.
- **Opens:** always `min(min_raise_to, stack)` = 200 (`:954`); percentages UTG 18, CO 25, BTN 30 (`:78`).
- **3-bets:** top 10% to 900, i.e. `min(900, 3.5*min_raise_to)` (`:866`, `:1006`); never calls a 3-bet; jams top 5% (`:1025`).
- **Postflop:** bet fraction by archetype 0.35 (maniac) to 1.10 (station), sent as `min_raise_to + pot*frac`, so +100 extra (`:893-900`, `:1275`). Veto when owed over 30% of stack or under 1,800 left: no-pair hands fold and the read discount (cap 0.16) cannot override (`:1184-1201`).
- **Log use:** no `match_action_log`; per-hand `action_log`, module-level `_PROFILES` by seat, never cleared; showdown stats never fed (`:556`). Reset heuristic (`len(log) <= 2`, `:458`) can miss new hands.
- **Identify:** open to 200 and 3-bet to 900. **Exploit:** a bet or shove over 30% of its stack folds every no-pair hand. 3-bet bluffing is thin at 900 (needs 72% folds).

## Part 4. What this adds up to (200 words)

**Strengthened.** The field was weak and bimodal: 67-77% bust rates, preflop shoving the dominant leak, rivals folding 70-77% preflop and calling postflop. Four of five write-ups say narrow, paired-tested fixes won and broad exploit overlays lost. Most "adaptive" entrants barely adapted: Owen's stats froze, Lomaan's steal logic never fired, and Lucas's bot never read the log.

**Contradicted or new.** Qualifier II matches targeted 800 hands and mostly ended with one survivor, not 400. Ids repeat across matches in the exports. Ranking metric is disputed. The README's "single-elimination finals" is contradicted by londrwus's Swiss description. Overfitting to a Q2 snapshot sank the Q2 winner (26th).

**Season 2.** Visible preparation is thin: one skeleton, and one agent-built rival (Neev) copying londrwus's gate, with a day-1 recalibration pipeline and Beta-shrunk reads from the 200-action window. Stronger returners will probably combine a commitment gate, range-based exploits gated at 20-60 observations and a patch-window ingest tool. All of them assume season 1's contract, so format flexibility is the open lane.
