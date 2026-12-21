# Fullhouse season 1 (June 2026): code review of publicly posted bots

Read-only review. No repository code was executed. The few numbers I computed myself (range percentages, equity thresholds) come from my own scripts that parse the tables as data or use eval7 directly; they are marked "(my calc)".

Clones are in `/home/claude/external/<owner>_<repo>`. ZealousEar's finals branch is in `ZealousEar_PokerBot_finals-as-submitted`. All 8 clones plus the finals branch succeeded.

---

## 0. One-page cross-bot summary

### Distinct bots and how solid the evidence is

| Bot | Result (self-reported) | Style | Uses opponent history? | Randomised? |
|---|---|---|---|---|
| `v16_squeeze_C_metacap` (linxkon repo; identical file in the lucashsu007 repo and in rdimitrescu `bots/lucashsu007`) | 5th, international final | GTO-Wizard preflop charts, eval7 equity vs coarse ranges, thresholded postflop | Collects stats by `bot_id`; barely uses them (see 1.3) | Yes, seeded per spot (deterministic given the state) |
| ZealousEar "PokerBot" (finals-as-submitted, identical to arena `bots/zealousear/src`) | finalist, "top 40" in finals | hand-tuned range sets, equity vs random, discrete pot-fraction sizes | Yes, from `match_action_log`, keyed by seat | No (fully deterministic) |
| advitrocks9 Deep CFR | 12th in qualifier, 15th of 64 in the international final ("Foldilocks") | NumPy neural net, 5 abstract actions | No (memoryless) | Yes, samples from net output |
| txnujk09 `floorfix` (arena only has the earlier `mybot`) | top 64, finalist | equity-vs-random thresholds | Yes, from `match_action_log` by `bot_id`, last aggressor only | Almost none |
| luv-barnwal CrimsonBot (identical in arena) | 97th in qualifier 1, top 10 in qualifier 2, top 64 | equity-vs-random thresholds, Kelly sizing | Raise frequency by seat, buggy | 3% / 15% bluff |
| sridharadhrit-sudo | no result stated; multi-file, so it cannot be a single-file submission as posted | GTO-frequency json plus rules plus a DQN | Yes (VPIP/PFR/AF per seat) | Yes (mixed frequencies) |
| Organiser reference bots (`aggressor`, `mathematician`, `ref_bot_2`, `shark`, `template`), in the vendored engine copies | part of the test field | trivial | No | `aggressor` and `shark` use random |
| rdimitrescu `alex`, `harvey-bot`, `serban_c_bot` | Romanian "Python elective" project bots; entrant status unknown | not analysed in depth | | |

### What they have in common
1. Almost all preflop play is chart-driven, copied from public solver charts. Opening ranges are about 20-26% early, 25-35% in the cutoff, and 35-42% on the button.
2. Postflop is mostly Monte Carlo equity against random or coarse ranges, then fixed thresholds. Only the Deep CFR bot is not.
3. Bluffing is rare and rule-based. Nobody bluffs with a mixed, balanced frequency, so large bets and raises are mostly value.
4. Several bots over-respect any postflop bet. linxkon assumes a top-7% range after any bet. ZealousEar folds when the call is more than 25% of stack without a strong hand against a tight range. txnujk09 folds one pair to bets of 28% of stack or more.
5. Opponent modelling is crude. Nobody in this set reads actual bet-size distributions.
6. Everyone uses the current hand's `action_log`. Only ZealousEar and txnujk09 read `match_action_log`.

### Population-level leaks (what you can farm)
- **Folding to 3-bets.** linxkon continues only about 4.7% of all combos facing a 3-bet after opening, so it folds roughly 80% of its opening range. ZealousEar 4-bets only a fixed set and folds the rest. txnujk09 folds everything except QQ+ to any raise costing 30% of its stack or more.
- **Folding to postflop pressure.** The Deep CFR bot and Crimson are the exceptions.
- **No bluff-raises.** Their raises are value. Fold a medium hand to a raise from linxkon, ZealousEar or txnujk09. Their raise thresholds are equity 0.72-0.85 or made hands.
- **Check-backs are capped.** After a check from linxkon or txnujk09 (one pair, no barrel), a probe or delayed bet gets through often.
- **Fixed sizing tells.** linxkon sizes by hand strength (0.70 pot = equity 0.72+, 0.55 = medium value, 0.50 = bluff only). ZealousEar always uses 0.66 for strong value and 0.50 for medium or bluff. txnujk09 uses 0.75 for monsters and 0.5 for c-bets.
- **Limping and SB behaviour.** linxkon's small blind limps about 81% of non-trash hands in 6-max and its big blind never raises limps. ZealousEar iso-raises 4bb+1bb per limper with anything in its button range, so limp-reraise is exploitable.
- **Pre-flop sizes are small and uniform.** 2.0-3.0bb opens from everyone except Crimson (3bb fixed), so 3-betting them is cheap.

### Signatures (recognise within a few hands)
- linxkon: opens 2.1bb UTG/HJ, 2.2bb CO, 2.5bb BTN, 3.5bb SB; 3-bets 3x IP and 4x OOP; 4-bets 2.25x.
- ZealousEar: opens 3.0bb UTG/MP, 2.5bb CO/BTN/SB; iso-raises 4bb plus 1bb per limper; 3-bets 3.0x/3.5x; 4-bets 2.3x.
- Deep CFR: opens 2.25bb or 3.5bb (SB 2.0bb or 3.0bb), postflop only 0.5 pot, 1.0 pot or shove.
- txnujk09: opens 3.0bb early and 2.5bb late, plus 1bb per limper; 3-bets to current bet plus pot.
- Crimson: opens exactly 300 chips (3bb) whenever it raises, even over raises.
- sridharadhrit: min-raise opens (200 chips) at first action.

---

## 1. linxkon / lucashsu007: `v16_squeeze_C_metacap`

Files: `/home/claude/external/linxkon_hellopockerFH/hero_bots/bot_v16_squeeze_C_metacap/bot.py` (3528 lines). The same file is `/home/claude/external/lucashsu007-create_fullhouse-hackathon-write-up-repo/hero_bots/bot_v16_squeeze_C_metacap/bot.py` (cmp: identical) and `rdimitrescu .../bots/lucashsu007/bot.py` (md5 identical). Internal name in the README is "Pantheon"; `BOT_NAME = "v16_squeeze_C_metacap"` (line 105).
The linxkon repo adds Sohu-competition code (Chinese platform, October 2026) around the same bots. That is a different event.

Entry point `decide()` at line 3496: update stats, `_safetag` (preflop chart or postflop equity), `_v16_metacap` overrides, `_sanitize`. Flags (128-137): `river_underbluff_fold`, `nutted_value_sizing` and `premium_squeeze` are on; `ev_call`, `spr`, `action_filter`, `blocker_bluff`, `tiny_size_tweak` are off.

### 1.1 Preflop
- **Positions** (1522-1554): 6-max names UTG, HJ, CO, BTN, SB, BB from the blinds in `action_log`. UTG uses the `_LJ_RAISE` chart.
- **Open ranges** (1371-1456), each hand has a raise frequency; my calc of the share of combos: UTG 20.5%, HJ 24.7%, CO 33.5%, BTN 34.6%.
- **Open sizes** (1362): UTG/UTG1/LJ/HJ 2.1bb, CO 2.2bb, BTN 2.5bb, SB 3.5bb. First-in raises snap up to the legal minimum. When there are limpers, the same size is used (2170-2186); no extra per limper.
- **SB** (1461-1488): raises AA/KK/QQ/JJ/AKs/AKo always, AQs 85%, AQo 60%, AJs 60%. All other non-trash hands limp 81% of the time and fold 19%. Trash (`_HU_BTN_NEVER_OPEN`, 1471) always folds. If heads-up in the hand, the small blind opens about every hand to 2.5bb (1189-1197).
- **BB**: with an unopened pot it checks (`_open_distribution` returns fold, converted to check). It never raises limps except the metacap spot below.
- **Facing an open** (1570-1730): tiered by opener position, early, middle, late.
  - Share of all combos that continue (3-bet + call), my calc: IP vs early 6.9%, vs middle 9.4%, vs late 14.0%. BB vs early 15.5%, middle 18.2%, late 26.2%. Of those, 3-bet only 2.5-4.7% IP and 2.3-3.2% in BB.
  - The SB is treated as out of position, so it 3-bets and calls from the IP/OOP tables.
  - 3-bet size (2205-2218): 3x the open in position, 4x out of position (SB and BB count as out of position).
  - Bluff 3-bets are suited aces (A5s 20-65% depending on tier), K9s, Q9s.
- **After opening, facing a 3-bet** (1745-1760, 2226-2243): `_VS_3BET` continues about 4.7% of combos (4-bet 1.9%, call 2.8%). AA always 4-bets, KK 95%, QQ 50% 4-bet / 50% call, AKs 85%, AKo 50%; JJ calls 85%, TT 65%. A5s and A4s 4-bet 15% and 10%. 4-bet size is 2.25x the 3-bet. Relative to a 25-35% opening range, it folds roughly 80%.
- **Cold, facing open plus 3-bet** (2252-2285): 4-bets AA/KK/QQ/AKs/AKo (2.2x), A5s/A4s 35% of the time, calls JJ/TT/AQs, folds everything else.
- **Squeeze** (1981-2039): AA/KK/QQ/AKs only, when exactly one raise and at least one caller. Raise to max(opener_to x (4+callers), opener_to + 0.9 pot).
- **Metacap punishers** (2987-3027, 3124-3144): AA/KK/QQ/AKs raise to (5 + limpers)bb over limps. They 3-bet to 4.8x any open of 2.2bb or less. This overrides the chart.
- **Committing rule** (2092-2105): if the amount owed is 60% or more of stack, it calls only when equity (vs coarse range) beats the pot-odds requirement plus 0.06.
- **Short stack, 20bb effective or less** (2110-2145, tables 1765-1810): open-jam from position charts; 12bb or less is jam-or-fold; 12-20bb non-jam hands min-raise to 2.2bb if the chart raise frequency is above 0.5.

### 1.2 Postflop
- **Equity** (`_postflop_by_equity`, 2826-2901): MC with eval7. Against one villain range it runs up to 2000 iterations, 0.30 s budget (1049-1070). Multiway max 1500, time 0.30 s, minimum 120 trials (1071-1201). Opponent ranges: limped = WIDE (about 55%), opened = tiered OPEN_EARLY/MIDDLE/LATE (about 7/14/25%), 3-bet = JJ+, AQs+, AKo, A5s, A4s, KQs; 4-bet = JJ+, AK (570-596).
- **Important**: board-aware narrowing is hard-disabled (line 1096, `mode = "none"`). Any postflop bet or raise from a villain moves them to the 3-bet range for the rest of the hand (761-765). Unknown or maniac villains are modelled as random hands (737-738).
- **Thresholds on that equity**:
  - 0.72 or more, checked to: bet 0.70 pot (`_raise_to`, 450).
  - 0.72+ facing a bet: raise to current bet + 0.9 pot (70% of the time if equity 0.85+), + 0.8 pot (55% if 0.80+), + 0.75 pot (45%, only on wet boards, if 0.72-0.80); otherwise call.
  - 0.55-0.72: lead 0.55 pot 65% of the time if in position (position score above 0.5), else check. Facing a bet: call if equity at least required + 0.05, else fold.
  - 0.42-0.55: check. Facing a bet: call if equity at least pot odds, else fold.
  - Below 0.42: check; a rare steal of 0.5 pot, 18% of the time, if position score is above 0.6 and the board is dry (rainbow, unpaired, high-low spread 5+). Facing a bet: always fold.
- **Nut-region sizing** (2606-2635): full house or better, nut flush, safe set. If SPR (stack to pot) is 2.2 or less, it jams. If checked to with a full house or nut flush it bets 1.05 pot. Facing a bet it raises to current bet + 1.15 pot.
- **Metacap postflop** (3079-3121): raises a tiny lead (owed 20% of pot or less, flop/turn) with a clean overpair, real two pair, set, nut flush or full house, to 0.70 pot. River block-bets (25% pot or less) into a nut flush or full house are raised to 1.15 pot, or jammed if SPR is 2.4 or less.
- **River under-bluff fold** (2831-2841): vs a villain with 12+ recorded actions and raise rate 18% or less, big river bets (66% of pot or more) need 0.04-0.06 more equity.
- **Bluffing**: only the 18% dry-board steal at 0.5 pot. No check-raise bluffs, no semi-bluff raises. Draws are valued by equity only.

### 1.3 Opponent modelling
- `PLAYER_STATS` keyed by `players[].bot_id` (181-447), built from the current hand's `action_log` only (`match_action_log` is never read; grep confirms). Tracks VPIP/PFR, fold/call/raise versus bets, price-bucket call rates (cheap 0.34 pot or less, medium up to 0.75, expensive above), street aggression.
- The full classifier (3203-3430: implementation and behaviour posteriors, `exploit_weight = min(1, n/60) x max(0, (conf - 0.5)/0.3)`) is collection only. It does not change play.
- The only stats that act: `_villain_is_passive` (20+ actions, raise rate below 10%, call rate vs bets at least 40%): a raise preflop from them is modelled as JJ+/AK. `_arch_is_maniac` (5+ all-ins and 90% of actions, or 10+ actions and 85% raises): treated as a random hand. `river_underbluff_fold` as above.
- Stats are in RAM only and reset when the process restarts.

### 1.4 Randomisation
- Chart frequencies and thin-value raises use `random.Random(crc32(hand_id, street, seat, hole cards, board, len(action_log), current_bet, amount_owed))` (2368-2391). The same state always gives the same action, but across hands it looks random.

### 1.5 Stack and tournament awareness
- Push/fold at 20bb or less, commitment rule at 60% of stack. No chip-lead, bust-risk, or players-left logic. README (line 100-130 of the README) states "the bot wins by fast chip accumulation, not survival"; anti-bust filters tested and rejected.

### 1.6 Signature
- Opens 2.1/2.1/2.2/2.5bb (UTG, HJ, CO, BTN), 3.5bb SB raises; limps 81% of SB hands.
- 3-bets exactly 3x (IP) or 4x (OOP) the open.
- Postflop bets of 0.70 pot, 0.55 pot (in position only) or 0.50 pot (rare steal), raises to bet + 0.9/0.8/0.75 pot.
- Never raises a limp from the BB; AA/KK/QQ/AKs raise (5 + limpers)bb over limps.
- Heavily folds to flop bets when holding less than top pair.

### 1.7 Exploits
1. 3-bet its opens: it continues only about 19% of the hands it opens with (4.7% of combos / about 25% opening range), so it folds around 80%.
2. Open wide into it in position: it continues only 7-14% IP and folds the rest. Its SB limps (81%), so the BB can raise the limp; it will not 4-bet bluff much.
3. Bet small and continue betting after it checks: below equity 0.42 vs a 7% assumed range it folds without looking at price, and it checks mostly the whole range 0.42-0.55.
4. A bet followed by any later bet makes it assume a top-7% range (761-765). Single-barrel then barrel again.
5. Fold to its raises (equity 0.72+ vs coarse range). Its pot-sized raises are value.
6. A 0.5-pot bet on a dry rainbow board when it is last to act is the one bluff it makes.
7. Metacap lines: do not min-open or limp into it with any hand you cannot defend against a 4.8x 3-bet.

---

## 2. ZealousEar "PokerBot" (finals-as-submitted)

Branch `finals-as-submitted`, `/home/claude/external/ZealousEar_PokerBot_finals-as-submitted/src/`. The `main` branch is a post-finals patch (`CALL_EQUITY_BUFFER` 0.03 -> 0.015, corrected position labelling, over-fold probe tool). The arena copy equals the finals branch. README claims: qualified, "top 40 in finals".

### 2.1 Preflop
- **Position labels** (`bot.py:98-130`, finals version): offsets from the button, 0 BTN, 1 SB, 2 BB, 3 UTG, 4 MP, 5 "HJ" returned as "MP". In 6-max there is no "CO" label; the cutoff plays the MP range. This was fixed on `main`.
- **Open ranges** (`ranges.py:36-136`; my calc): UTG 10.0%, MP 17.8%, CO 26.7% (never used in finals because of the label bug), BTN 41.5%, SB 34.2%. With overlay widening (`BORDERLINE_OPEN`), positive widen shifts add 4-14% more.
- **Open sizes** (`bot.py:205-210`): 3.0bb UTG/MP, 2.5bb CO/BTN/SB. Raise-or-fold for SB; BB checks when unopened.
- **Limped pots** (`preflop_lookup.py:94-100`, `bot.py:211-217`): any hand in the BTN open range iso-raises to (4 + number of calls in the log) bb, from any position including BB. Otherwise BB checks and others fold. It never over-limps.
- **Facing one raise** (`preflop_lookup.py:102-110`): 3-bet if the hand is in the position set, call only on BTN (15.1% of combos) or BB (22.0%), else fold. 3-bet sets: UTG/MP/CO 7.4%, BTN 10.3%, SB 7.4%, BB 10.3%. They include bluffs: A5s-A2s, K5s/K4s, 76s/65s/54s. 3-bet size is 3.0x the current bet on BTN/CO, 3.5x elsewhere (`bot.py:218-222`).
- **Quirk worth checking**: the action sequence excludes the bot's own actions (`_action_sequence_preflop`, `bot.py:133-150`). When it opens and gets 3-bet, the sequence has one raise, so it uses the "facing an open" table. It then 4-bets (3.5x the 3-bet) with its whole 3-bet set including 76s/65s/54s/A2s-A5s, and folds everything else, such as 99. I inferred this from the code; I did not test it.
- **Facing a 3-bet seen as two raises** (`preflop_lookup.py:112-118`): 4-bet 2.3x with AA/KK/QQ/AKs/AKo/A5s/A4s (3.2% of combos); call JJ/TT/99/AQs/AJs/ATs/AQo/KQs (3.5%); else fold. Facing a 4-bet or more: all-in with AA/KK/AKs/AKo, else fold (QQ folds).
- **Short stack**: no push/fold logic. The blueprint is the same at all depths.

### 2.2 Postflop (`postflop.py:94-189`)
- **Equity vs random**: `hand_strength` with 280 trials on the flop, 220 on the turn and 180 on the river (`postflop.py:128`; `equity.py:226-239`). The seed is a stable hash of hole cards, board and trials, so there is no extra randomness.
- **Checked to** (`postflop.py:149-159`): equity above 0.70: bet 0.66 pot. Above 0.55: bet 0.50 pot. Between 0.25 and 0.55: bet 0.50 pot if the bluff probability exceeds 0.35. The base is 0.30; flop on a board with no two suits alike and an A/K/Q gets +0.10; against a "nit_tight_passive" cluster the overlay adds up to +0.20. Because the code compares a number to 0.35 and does not roll dice, this is deterministic. So against nits it bluffs 0.5 pot every time it is checked to with equity 0.25-0.55 on every street; against others only on dry high-card flops.
- **Facing a bet** (`postflop.py:161-189`): equity 0.80 or more: raise to current bet + 0.66 pot (capped at current bet + pot), unless the commitment gate stops it. Otherwise call if equity is at least pot odds + 0.03 (finals) and the commitment gate passes. Else fold.
- **Commitment gate** (`commitment.py:228-288`): a raise or stack-off of 40% of stack or more needs a nut flush, an undominated full house, or equity vs a tight range of at least 0.55 (flush boards 0.92). Otherwise it can call only if the amount owed is 25% of stack or less and equity vs the tight range (88+, AT+, KQs, KJs) exceeds pot odds + 0.03. So it folds to large bets without a strong hand against that tight range.
- **Never check-raises or semi-bluff raises.**

### 2.3 Opponent modelling (`opponent_model.py`)
- Per seat (not bot_id), rebuilt every call from `match_action_log` (the last 200 actions). Tracks VPIP, PFR and AF (raises/calls); `cbet_faced` and `cbet_folded` are never updated. VPIP counts postflop calls because the log has no street, so VPIP is inflated.
- No adaptation before 30 hands per seat (`WARMUP_HANDS`). Then it picks the nearest of 6 clusters (feature scaled distance on VPIP/PFR/AF) from `data/field_priors.npz` and applies that cluster's shifts, capped at 0.20.
- Cluster centroids (vpip, pfr, af) and shifts are in section 7.
- `archetype` (tight if VPIP below 0.22; aggressive if AF above 2.0 or PFR above 0.18) adjusts call thresholds; `loose_passive` lowers them by `value_thinner x 0.3`.
- In multiway pots it models only the first non-folded opponent seat.

### 2.4 Randomisation
None. Everything is deterministic given the state.

### 2.5 Stack / tournament awareness
Only the 40% commitment rule. No short-stack mode.

### 2.6 Signature
- Opens 3.0bb UTG/MP (and the cutoff), 2.5bb button and SB.
- Iso-raises limpers to 4bb + 1bb per limper, even from the BB.
- Postflop bets exactly 0.66 or 0.50 pot, raises to bet + 0.66 pot.
- Folds to anything big without a strong hand vs 88+/AT+.

### 2.7 Exploits
1. Its raises postflop show equity 0.80+ vs random; fold medium hands.
2. Large bets (owed above 25% of stack) fold it out of everything but the strongest hands.
3. After a 3-bet it 4-bets the full 3-bet set at 3.5x, including 76s/54s; a 5-bet shove folds out those bluffs (inferred).
4. It never over-limps and never defends outside BTN/BB; steal and 3-bet it freely from the blinds.
5. Against nits it bluffs 0.5 pot every time it is checked to; call or raise that.
6. The cutoff is labelled MP, so its cutoff opens are 17.8% not 26.7%.

---

## 3. advitrocks9 Deep CFR ("fullhouse-deep-cfr")

Files: `/home/claude/external/advitrocks9_fullhouse-bot/bot/bot.py` (430 lines), `bot/features.py`, `bot/deep_cfr_lookup.py`, weights `data/deep_cfr_model.npz`. README: qualified 12th of 500+, 15th of 64 in the international final.
Note: README says the shipped line is v17 on `main`; `docs/research/experiments.md` lists a later `archive/v29-r4-finals` tag ("v29 model + board-aware runtime overlay") as "last submission line before finals". I could not tell which was actually submitted.

### 3.1 Preflop
- 12bb or less effective (`bot.py:260-309`): hard-coded push/fold. Facing a bet: all-in with tier 1 (27 classes, 12.4% of combos, my calc); otherwise call from tight/medium/wide call sets (8.1/15.2/21.6%) depending on stack and pot odds. First in: jam tier 1 from LJ/HJ, tier 2 (24.9%) from CO, tier 3 (41.8%) from BTN/SB, wide-call set (21.6%) from BB; else fold or check.
- Deeper than 12bb: the net decides, nothing else.

### 3.2 Action space and sizes (`bot.py:398-430`, `features.py:765-805`)
- Five actions: fold, check/call, bet 0.5x (pot after call), bet 1.0x (pot after call), all-in.
- All-in is legal only when effective stack / pot is below 4 (`SPR_ALLIN_THRESHOLD`, `features.py:770, 802`). Raises that would reach the stack become all-ins.
- Derived first-in sizes preflop (my arithmetic): UTG/HJ/CO/BTN: 2.25bb (half pot) or 3.5bb (pot); SB: 2.0bb or 3.0bb.
- Postflop first bet 0.5 or 1.0 pot; raises over a bet add 0.5 or 1.0 of (pot + call).

### 3.3 Inputs and modelling
- 51 features: street, position, pot, stacks, SPR, pot odds, raise count this street, last raiser, invested chips, number of active players, legal mask (`features.py:690-760`). No `match_action_log`, no `bot_id`, no stats across hands. It cannot adapt.

### 3.4 Randomisation
Samples an action from the net's output with `random.Random(0xC0FFEE)` (`bot.py:41, 385`), so the sequence is the same in every match but depends on call order.

### 3.5 Stack awareness
Push/fold at 12bb or less; SPR enters the net. No tournament logic.

### 3.6 Signature
- 2.25bb/3.5bb opens, only 0.5/1.0 pot postflop bets, no other sizes; shoves only at low SPR.

### 3.7 Exploits
- Cannot be read from the repo alone; the policy lives in the weights. I did not run the net.
- Structural: no adaptation, a menu of only two bet sizes (so overbets and tiny bets are off its menu and it handles them as a pot fraction), and a fixed 12bb push/fold chart (jam over its shorter stacks; call ranges are stated above).

---

## 4. txnujk09 `floorfix` (final submitted version)

Files: `/home/claude/external/txnujk09_fullhouse-poker-bot/bots/floorfix/bot.py` (733 lines). `mybot` is the earlier qualifier baseline (arena copy); `floorfix` adds the pocket-pair equity fix (lines 116-143). In `mybot`, all 13 pairs had no table entry and read as 0.5, so AA/KK/QQ were not opened from early position. `bots/cfrbot` is a trained-blueprint variant that was not shipped (blueprint not committed). The BOT_NAME is "Equilibrium".

### 4.1 Preflop (`bot.py:469-556`)
- **Strength**: heads-up equity vs one random hand per 169 class, 900 samples (`_build_preflop_table`, 80-143). Thresholds (49-52): premium 0.66, strong 0.585, playable 0.52, speculative 0.47. My calc of share of combos: 0.585+ is 19.9%, 0.52+ is 41.6%, 0.47+ is 59.0%.
- **Late** is `players_after <= 2`, which is HJ, CO and BTN (`positions`, 346-371).
- **Open** (488-505): strong (0.585+) from anywhere; 0.52+ if late; 0.47+ if late and suited or paired. Size: 3.0bb if not late, 2.5bb if late, plus 1bb per limper. Completes only from the SB or late with 0.47+ and a price of one big blind or less.
- **Facing a raise**:
  - Premium is TT+, AK, AQs; "nut" is QQ+.
  - If the call costs 30% of stack or more (525-533): QQ+ re-raises pot, short stacks (25bb or less) push premium, everything else folds, including AK/JJ/TT deep.
  - Facing a 3-bet (534-543): QQ+ 4-bets pot (to current bet + pot), premium calls, strong pairs/suited call if pot odds are 0.40 or less, else fold.
  - Single raise (545-556): nuts and premium 3-bet (current bet + pot); strong (0.585+) calls; playable (0.52+) calls if pot odds are 0.33 or less, 3 or fewer players live, and suited/paired/late; vs a classified maniac the bar drops 0.06.

### 4.2 Postflop (`bot.py:559-670`)
- **Equity**: vs random hands, `max(180, 2400/(n_opp+1))` samples, time capped at 0.45 s (572; `mc_equity` 207-247). Draw value uses outs x 0.04 (flop) or 0.02 (turn).
- **Hand classes** (281-343): `cat` 0-4 for betting, `commit` 0-2 for stack-offs (trips or better, or top two pair on an unpaired board = 2).
- **Checked to** (596-620): commit 2: bet 0.75 pot every street. Else, not vs a maniac: draw with equity 0.34+ and 2 or fewer opponents on flop/turn: bet 0.55 pot (semi-bluff); flop top pair or better (cat 2+): bet 0.5 pot; flop cat 0 with 2 or fewer opponents, late position, and not vs a station: 50% chance of a 0.5-pot stab (the only random call, `_RNG` seeded 0xC0FFEE, line 38). Otherwise check, including turn and river with one pair.
- **Facing a bet** (622-670): discount equity by 0.06 normally, 0.13 for big bets (28% of stack or more, or 70% of pot or more) or stack-offs (55% of stack or more), 0 vs maniacs. Monsters (commit 2) raise to current bet + 0.8 pot when the bet is small. Stack-off: call only with commit 2, else fold. Big bet: call only with commit 2 or a draw whose outs equity beats price by 0.03, else fold. Small bet: call if discounted equity is at least pot odds + 0.06 (0.02 vs maniac), or a draw with outs equity at least pot odds and cost 20% of stack or less.

### 4.3 Opponent modelling (379-431)
- From `match_action_log` by `bot_id`: action counts (raise, call, fold, check). Only the last aggressor this hand is classified. Needs 8+ actions. Maniac: raise share 0.55+ and fold share of decisions facing a price 0.15 or less. Nit: fold share 0.55+. Station: calls at least 55% of all actions and raise share 0.12 or less. Everything else "reg" (no change).
- Effects: maniac adds 0.06 to hand strength preflop, drops postflop discounts, stops leading into it; nit subtracts 0.02; station blocks stabs.

### 4.4 Randomisation
Only the 50% stab. Preflop table and equity MC use `_RNG`/seeded generators.

### 4.5 Stack awareness
25bb or less lets premium hands commit; 30% of stack rule; postflop stack-off at 55%. No tournament logic.

### 4.6 Signature
- Open 3.0bb early / 2.5bb late + 1bb per limper.
- 3-bets to current bet + pot (about 2.6x).
- Bets exactly 0.75 pot with monsters, 0.5 pot c-bets, 0.55 pot semi-bluffs; barrels only with trips+.

### 4.7 Exploits
- Check/call: it check-gives-up one pair on turn and river, so float flop and bet turn.
- Bet big (28% of stack or more): it folds all one-pair hands and most draws.
- Jam over its opens or 3-bets: it folds everything but QQ+ (premium only short).
- Maniac classification needs 8 actions, so a bluff-heavy line for 8+ actions turns its calls looser.

---

## 5. luv-barnwal CrimsonBot

File: `/home/claude/external/luv-barnwal_crimsonbot-fullhouse-poker-bot/bot.py` (402 lines) plus `data/preflop_equity.json` (169 classes, equity vs random). Reported results: qualifier 1 97th, qualifier 2 top 10, top 64 finalist.

- **Preflop** (220-271): threshold by seat: BB 0.58 (19.9% of combos, my calc), SB 0.63 (7.1%), others `0.67 - 0.10 x seat/5`, which uses the raw seat number rather than true position (so seat 0 needs 0.67 = 3.5%, seat 5 needs 0.57). Plus 0.04 if the last aggressor's Bayesian raise rate (raises+4)/(actions+20) is above 0.4.
- **Facing raises**: folds if equity below 0.58 (1 raise), 0.68 (2), 0.75 (3+). If it already raised and faces a raise, folds below 0.68 else calls. If equity beats the seat threshold it raises to `max(min_raise_to, 300)` capped at 30% of stack. That is a flat 300 on an open and the minimum raise over a raise.
- **Postflop** (275-402): MC vs random with 300 sims (500 on river), opponent penalty 0.05 per extra opponent. Bet threshold 0.63 minus penalty (min 0.50); call threshold `max(0.45, 0.58 - penalty)` + 0.06 per street. Kelly size `max(0, 2 x equity - 1) x pot x (0.7/0.85/1.0 by street)`, minimum min-raise, maximum 40% of stack. Flop c-bet 0.5 pot if it raised preflop and equity above bet threshold. Bluff: 15% on scary boards (3% otherwise) 0.5 pot in late position with stacks above 40%. Guards: stops after 25% of starting stack invested unless equity 0.65-0.80; survival mode below 40% and 20% of stack.
- **Modelling**: raise count per seat; the update loop indexes `action_log[last_processed:]` using a counter carried across hands, so it skips the start of every new hand's log (bug, my reading of 183-197).
- **Randomisation**: `random.random()` for bluffs only.
- **Exploits**: it folds to the second raise with anything under 0.68 equity; Kelly bets scale with equity (a larger bet is stronger); 300-chip opens are the same from every seat; defends against raises only with 0.58+ hands.

---

## 6. sridharadhrit-sudo (unverified entrant)

Files at repo root (`bot.py`, `preflop_ranges.py`, `postflop.py`, `ev_calculator.py`, `opponent_model.py`, `rl_policy.py`, `rl_model.pt`, `gto_ranges.json`). Multiple sibling `.py` files at the root are not allowed by the organiser's validator (per ZealousEar `docs/tournament-spec.md`: "no other .py at root"), and the README states no result. Treat as not a field bot.
- Preflop (`gto_ranges.json`, my calc): open raise early 9.2%, middle 13.6%, late 26.8% of combos. Open size `max(min_raise_to, 0.75 x pot)`, which is 200 chips (2bb) at the first action. 3-bet 3x current bet. 4-bet is a shove.
- Mixed frequencies sampled randomly. Short-stack push/fold when `spr < 3` or effective stack 10bb or less (stack estimated as pot/1.5, which is wrong after the first action).
- Postflop: DQN override once `episodes_trained >= 2000` (not verifiable without loading the torch model), otherwise a merge of EV and rule logic. Opponent model per seat classifies VPIP/AF into 4 archetypes after 5+ hands; adapts opens by VPIP (below 0.20 widen +10%, above 0.40 tighten -8%).
- I did not analyse the DQN weights. Behaviour cannot be determined from the source alone.

---

## 7. Data, analysis and tournament format found in the repos

### (a) Real hand-history or match-log data
No raw competition data is committed in any repository. Evidence of what exists and its format:
- `txnujk09/d1_analyze.py` (lines 1-110) loads `~/Downloads/match-*.json` downloaded from the platform during the patch window. Schema: top level `match_id`, `status` ("complete"), `bots` (list with `bot_id`, `seat`, `bot_errors`); `hands` (list with `hand_num`, `street_ended`, `pot`, `community_cards`, `action_log` (`seat`, `action`, `amount`), `revealed_cards` (map `bot_id` to hole cards, showdown only), `winners` (`bot_id`, `amount`), `my_decisions`). So the real files include `bot_id`s and showdown hole cards, not all hole cards. The data is not in the repo.
- linxkon README says "a merged set of released match histories" was analysed. Not in the repo (the repo's `results/` folder, 296 json files, 29 MB, holds local simulation batches (`batch_*.json`, keys `kind, schema, batch_id, n_jobs, results, ...`) against hand-built panels, not real matches).
- ZealousEar's `data/field_priors.npz` (5.4 KB, finals branch) is an anonymised summary of the real field (section 7b).

### (b) Statistics about the real field
- **ZealousEar `data/field_priors.npz`** (finals branch; read as data with numpy, `allow_pickle=False`): 74 bots clustered on (vpip, pfr, af).

| Cluster | Bots | VPIP | PFR | AF | Overlay shift highlights |
|---|---|---|---|---|---|
| nit_tight_passive | 23 | 0.118 | 0.047 | 0.63 | widen_open +0.12, cbet_bluff_more +0.20, bluff_catch_less +0.10 |
| TAG | 20 | 0.143 | 0.125 | 6.20 | widen_open +0.08 |
| LAG | 9 | 0.412 | 0.257 | 1.87 | widen_open +0.08, fold_to_pressure_less +0.06 |
| loose_passive_station | 3 | 0.411 | 0.069 | 0.61 | value_thinner +0.20, cbet_bluff_more -0.05 |
| maniac_boombust | 7 | 0.340 | 0.277 | 9.44 | fold_to_pressure_less +0.10 |
| insufficient_data | 12 | 0.490 | 0.218 | 1.51 | none |

  Population means (11 features): VPIP 0.254, PFR 0.144, AF 3.26, post-flop AF 3.43, call frequency 0.126, fold frequency 0.612, raise frequency 0.167, big-commit rate 0.039, all-in rate 0.022, average raise-to 610 chips, showdown win rate 0.485. Population standard deviations: VPIP 0.198, PFR 0.133, AF 5.46. These come from the cluster file itself (keys `population_mean`, `population_std`); how the features were defined is not documented in the repo. Minimum hands for reliable classification: 30.
- **linxkon README (Pantheon = the v16 family, real matches)**: 36 unique matches, 21,273 hands, total +433,707 chips (+12,047 per match), first place in 14 of 36, top 2 in 30 of 36, bust in 17 of 36. 922 revealed showdowns: 476 wins, 446 losses, +1,697,271 raw signed chips. Pots of 5k+ net +1,667,036; medium-strength hands in pots of 10k+ won 43, lost 20 (+950,275). Leak buckets named: top pair in huge pots, fake two pair on paired boards, low flushes on flush boards, sets/trips when a straight completes. (README lines 119-180.) Hand-by-hand data is not in the repo.
- **linxkon `advanced testing bots/framework`** (advice text, not data): says the real qualifier field was "mostly noobs, a solid block of adaptive punishers, a few balanced bots, one neural net". Suggested panel weights are the author's judgement.
- **ZealousEar `docs/results/overfold-postmortem.md`** is a synthetic probe of their own bot, not field data.
- **txnujk09 README**: its heuristic baseline won about 98.6% of matches against the five organiser reference bots (own local benchmark, not the field). Also states per-match standard deviation near 19,850 chips; standard error over 500 matches about 890.
- **advitrocks9 README**: all numbers are against its own synthetic opponent pool.
- **Crimson README**: qualifier 2 "+3,883 BB/100" is the author's claim, as written.

### (c) How the competition was run
- Qualifier (1 June, online): Swiss pairing, 400 hands per match, 6-bot tables, ranked by cumulative chip delta, top 64 advance. Two qualifier rounds appear in ZealousEar and Crimson READMEs ("D1", "Qualifier II"). Sources: advitrocks9 `engine_vendored/README.md:149-158`, ZealousEar `docs/tournament-spec.md`.
- Patch window (2 June): hand histories downloadable as JSON, one updated bot allowed before finals.
- Finals (5 June, UCL East, London): the frozen engine README (synced 2026-05-28) says "single-elimination bracket live on stage". ZealousEar's `docs/tournament-spec.md` (written later) says: fresh standings; Phase 1 "The Bubble" with about 40 Swiss-paired matches of 800 hands each, ranked by cumulative chips with shrinkage on the top-6 cut; Phase 2 a final table. The two sources conflict; ZealousEar's is more specific and later, linxkon's "international championship" and advitrocks9's "international final" suggest a separate international bracket. I could not confirm which is right.
- `engine/tournament.py` in linxkon (labelled as a reference copy of the organiser's helper): `swiss_pairing` sorts by cumulative delta and groups into tables of up to 6; `compute_standings` ranks by cumulative delta, then fewer matches played, then best single-match delta, then bot id; `select_finalists` default n=64.
- Hard limits: 2 s per decision, 0.5 CPU, 768 MB, no network, `python:3.10-slim`, eval7 0.1.7, numpy 1.26.4, scipy 1.13.0, treys, scikit-learn 1.5.2. 30 s warmup call.
- Not Fullhouse: the `a_新比赛方资料` folder in linxkon is for a Sohu "AI Skills" poker event in October 2026 (preliminary 10 rounds of 20 hands, top 12 to finals, semi-final 20 hands, final 30 hands, scored in BB/100). Do not mix it into Fullhouse assumptions.

---

## 8. Organiser reference bots (probably in the field as baseline opponents)

From `rdimitrescu .../bots/` and `advitrocks9/engine_vendored/bots/` (shark verified identical):
- `aggressor`: 70% of the time raises to min_raise_to x randint(2,4), else check/call. Random.
- `mathematician`: checks free; calls if pot/owed is 3.0 or more; else folds. Never raises.
- `ref_bot_2`: same as mathematician (calls at 3:1 or better; checks when free; the code calls when `pot/owed >= 3`).
- `shark`: raises 3x min_raise_to with AA-TT, AK, AQ, AJ, KQ; medium hands (high card or suited) call if owed is less than 20% of pot and position above 0.5; postflop in late position bets 0.6 pot 40% of the time, calls up to 25% (late) or 15% (early) of pot.
- `template`: pocket pairs plus basic pot odds (not read in detail).

---

## 9. What I could not determine
- The Deep CFR bot's actual frequencies, sizes in practice, and which checkpoint (v17 or the finals overlay line) was submitted. I did not run the weights.
- The sridharadhrit DQN behaviour and whether that repo was entered at all.
- Whether `alex`, `harvey-bot`, `serban_c_bot` entered the real competition (not analysed in depth).
- How `field_priors.npz` features were computed, and which matches it came from. No raw histories are in any repo.
- The true finals format (single-elimination or Swiss + final table); sources conflict.
- Real-field fold rates and typical bet sizes beyond the numbers quoted in 7b.
