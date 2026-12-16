# Code review: Gunslinger, Dutch v21, goku

Read-only: nothing run, imported or copied; behaviour inferred from code. goku's repo has no licence: private study only. "(my calc)" = computed by parsing posted tables as text. Engine facts: `organisers__fullhouse-engine/engine/game.py:83` (log entries: seat, action, amount only), `_validate` 383-413, `sandbox/match.py:298-304` (match log = raw replies).

**G** = `TimoJanssen1__tumbleweed/bots/gunslinger/bot.py`; **D** = `.../tumbleweeddutch_v21/bot.py`; **K** = `clarkechong__fullhouse-2026-goku/bots/bot.py`.

---

## 1. Gunslinger (G; internal name "tumbleweeddutch_v24", G:25)

### Architecture
1. One file, eval7; `decide` (G:769-785) maps exceptions to check/fold; warm-up returns fold.
2. Preflop: thresholds on a 169-class equity-versus-random table (G:35-93).
3. Postflop: 160 Monte Carlo trials against a modelled range for one opponent (G:147-178, 680).
4. Range = classes above a cutoff set by the opponent's "tightness" (G:454-465), trimmed by bet size (G:231-242).
5. Opponent state is module-level, cumulative, fed from `match_action_log` (G:245-324).

### Preflop
- "Position" = active players yet to act, blinds counted as not acted (G:541-546): UTG 5, BTN 2, SB 1.
- First in (G:553-567): raise if eq >= 0.50 - 0.10(1-t) + 0.015(behind-2), clamped 0.42-0.62; t = 0.5 absent a limper. UTG..SB = 52/56/62/67/72% of combos (my calc). Never limps; SB never completes. BB with a free check raises at eq >= 0.55.
- Facing one raise (G:569-603): 3-bet at eq >= 0.64 - 0.07(1-t) = 0.605, 12.1% of combos (my calc). The "in position" bluff test is "nobody left to act", true only for the BB: with A or K, 0.45 <= eq < cutoff, 30%, about 6% more combos (G:584-593). Flat call needs eq >= 0.51 and owed/pot <= 0.65, so open <= 2.78bb non-blind, 4.2bb SB, 5.6bb BB (my calc); otherwise only pairs set-mine (owed <= 6% stack, 22+ bb, G:599-602).
- Facing a 3-bet (G:631-655): eq >= 0.78 (QQ+) 4-bets, or calls if owed > pot or > 50% stack; eq >= 0.70 or AK (99+, AK) 4-bets unless that big; bluff 4-bet needs A/K, 0.47 <= eq < 0.66, opponent fold-to-4-bet >= 0.55 (6+ spots), 50%; calls eq >= 0.66 (88, AJ), or eq >= 0.56 if opponent 3-bet rate >= 0.20 (9+ spots), owed <= 0.7 pot; else folds. Continues with 5.6% of combos (my calc).
- Facing a 4-bet (G:621-629): only AA/KK stack off.
- Effective <= 15bb and eq >= 0.70 jams (G:550). Raises cap at 0.85 x effective (G:500-509), so a "3-bet" over a shove is promoted to all-in (`game.py:403-407`): it calls shoves at eq >= 0.605.

### Postflop
- Strength: equity versus modelled range, then eq^(1+0.35(n-1)) multiway (G:689-695). Range cutoff by t: last raiser 0.70/0.62/0.55/0.50 equity; otherwise VERY_WIDE (84% of combos). Facing a bet it keeps the top 40/55/72/90% of range for bet/pot >= 1.0/0.7/0.4/below.
- Checked to (G:707-740): eq >= 0.75 value; eq >= 0.55 semi-bluff 40%; eq < 0.30 on a safe board bluff 12%. Heads-up dry board (G only, G:724-732): 80% and 50%.
- Facing a bet (G:743-756): re-raise only at eq >= 0.78; call if eq >= owed/(pot+owed) + 0.02; fold a vulnerable made hand when owed > pot or > 45% stack unless eq clears odds by 0.12. No bluff-raises or check-raises; draws count only through the simulation.
- Bug: `_identify_opponents` (G:468-497) picks the last raiser, possibly itself, so after it raises its "opponent" stats are its own.

### Sizing arithmetic
Raise-to totals, integers, truncated. Open `int(pot*2.5)` = **375** from any seat (pot 150). BB over limps `int(pot*1.2)`. 3-bet `int(cb*3)`, 4-bet `int(cb*2.3)`, 5-bet `int(cb*2.2)` (cb = current bet). Postflop bet `max(min_raise_to, int(pot*f))`, f = 0.4, 0.5, 0.66, 0.75, 1.0; raise `max(min_raise_to, int(pot)+cb)`. All-in has no amount.

### Use of match_action_log
Accumulates, never decays, resets with the process. Dedupe key (hand_num, index within hand) (G:253-263). Counters take every entry, own included (G:277-287); street stats replay finished hands (G:313-408). The engine never emits "bet", so the README's "bet" quirk does not occur. Triggers, as statistic (minimum observations): tightness t = 0.5 + 0.5 fold% - 0.5 raise% (6 actions) moves cutoffs up to 0.1 and picks the range class; 3-bet% facing an open (9 spots) >= 0.20 allows the eq >= 0.56 call; fold-to-4-bet (6) >= 0.55 enables 4-bet bluffs; raise/call (6) < 1.0 = "station", no bluffs; fold to flop bet (7) >= 0.60 = "overfolder", more barrels. C-bet% and fold-to-3-bet are computed, never used (G:415-441).

### Randomness, time, bugs
Randomness: unseeded module `random` (G:157, 591, 648, 717-739); single draws unpredictable, frequencies fixed.
Time: tens of milliseconds by my estimate, unmeasured. Exceptions swallowed (G:782-785); under-minimum raises are promoted by the engine, never illegal.

### Recognition
One observation: first-in raise to exactly 375 from UTG; no limping confirms. No bot in the existing review opens 3.75bb. **Confusion:** Dutch v21. Split by 3-bet rate (about 12%, BB about 18%, vs 4%), 4-bet size (x2.3 vs x2.4), 4-bet range (99+/AK vs QQ+).

### How to beat it
1. **3-bet light against every open.** It continues with 74 of 1,326 combos, so folds 89% of a UTG opening range, 92% of SB (my calc). 3-bet to 1,125 over 375: risk 1,125, win 525, break-even fold 68%. EV about 0.89x525 - 0.11x1,125 = +340 (+390 at 92%), ignoring equity when called. Its fold rate ignores size, so 2.5x (938) is better. Keep 3-bets under 19% of opens faced: at 20% over 9 spots it flat-calls 26% of hands.
2. **Open 3bb+ outside the blinds.** At 250 its flat range is 45% of hands; at 300 only 12% 3-bets plus about 2% set-mines.
3. **Raise its 0.66-pot bets.** That size comes only from eq < 0.30 (G:737-739); it calls a raise only at eq >= odds + 0.02. Raise to 3x its bet (1.98P): risk 1.98P, win 1.66P, break-even fold 54%.

**Do not:** pay its 0.75/1.0 pot bets or any raise (eq >= 0.75/0.78); fold over 55% of its 4-bets once 6 are logged.

### What the author says
Base, calibration, edge. Q1 #28, Q2 #14, final #4 (5.53 BB/100, 80 matches). Top 64 fold about 87-88% to a 3-bet against about 50% minimum defence, so: more 3-bets, 4-bets, c-bets; never bluff-5-bet. G:640-646: the field folds to 4-bets nearer 40%, so 4-bet bluffs are gated. Logs were decisive. Next season: not present.

---

## 2. Tumble-Weed-Dutch v21 (D)

Identical to Gunslinger except below (lines run 30-60 earlier, open D:522-529); no heads-up c-bet block postflop.
- **3-bet** cutoff 0.70 - 0.08(1-t) (D:533) = 0.66 = 4.4% of combos (88+, AJ). No BB bluff 3-bets.
- **Facing 3-bet or more** (D:563-570), one branch: eq >= 0.78 (QQ+) raises `int(cb*2.4)`; calls at eq >= 0.58 if 3-bet rate >= 0.22 (9+ spots) or eq >= 0.68 (88-JJ), owed <= 0.7 pot; else fold. Continues with 3.2% (my calc). No 4-bet bluffs.
- **Beat it:** 3-bet any two cards; it folds about 95%, EV about +400 at 3x. Keep 3-bets under 22%.
- **Author:** first bot folded about 93% to a 3-bet; D:556-562 defers the fix to the next version (Gunslinger).

---

## 3. goku (K; UK 3rd, 7.57 BB/100)

### Architecture
1. One file; `decide` (K:780-798): warm-up runs 200 samples; exceptions give check/fold.
2. Preflop: 100-hand tier table (51% of combos; unlisted hands 0.0) plus position offsets (K:26-64, 953-957).
3. Postflop: simulation against N random hands, 0.10 s clock (K:113-171, 1103), buckets 0.82/0.62/0.42, draw bonuses, commitment overrides.
4. Opponent model from this hand's `action_log` only (K:394-507). `match_action_log`: not present in code.

### Preflop
- Label = index among unfolded seats by seat number: <= 0.20 "blinds", <= 0.45 early, <= 0.70 middle, else late; two players = late (K:82-98). The engine acts left of the dealer (`game.py:224-235`), so labels ignore the button; "in position" = highest seat number left (K:101-106).
- Open if tier + offset >= 0.43; offsets blinds -0.06, early -0.04, middle +0.02, late +0.10, heads-up +0.18 (K:953-957, 1033-1046): 22.5% blinds/early, 26.4% middle, 28.8% late (my calc). Late steal at >= 0.31, 55% (K:1049-1052).
- Facing a raise (K:996-1028): tier >= 0.88 3-bet; >= 0.76 3-bet 35%; A5s-A2s "in position" 25%; **calls any raise size at tier >= 0.64** (11.5%), shoves included; weaker hands call only if owed <= 0.3 pot.
- Facing a 3-bet (K:973-993): tier >= 0.91 (QQ+, AKs) 4-bet; 0.82-0.91 (JJ, AKo, TT, AQs) call if "in position", tier >= 0.88, or owed < 0.3 pot; 0.70-0.82 call "in position" if owed < 0.25 pot; else fold. Against a 3x 3-bet (owed about 0.43 pot) 28 combos (2.1%) continue, up to 50 (3.8%) (my calc). Facing a 4-bet (K:965-970): QQ+/AKs jam, JJ/AKo call.
- Under 15bb (K:877-930): jam/fold by tier (>= 0.43 below 6bb, 0.49 to 10bb, 0.76 to 15bb).

### Postflop
Order (K:1171-1237): (1) **firewall**: 3 or more raise/all-in entries in this hand's log (preflop included; every bet is logged "raise"), owed > 0, hand not set/two-pair+/overpair/made flush/straight, equity < 0.90: call only if owed <= 12% of stack and commit_equity > pot odds + 0.05, else fold. (2) commit_equity = equity - 0.10 facing a bet, - 0.06 more if owed > 0.66 pot, - 0.05 per extra opponent, - 0.04 flop/turn; committed (SPR < 1.5 or this-street bet > 35% of stack, K:707-711) with commit_equity >= 0.55 jams. (3) buckets: > 0.82 (K:1244-1297) trap 25% OOP; 0.62-0.82 (K:1300-1369) c-bet 0.33 dry/0.50/0.66 wet, call if effective equity > pot odds + 0.03; 0.42-0.62 (K:1372-1428) call if effective equity > pot odds - 0.03 - call_bonus; draws/air (K:1431-1572) semi-bluff 25-55%, river bluff 0.80 pot, call if equity > pot odds. Bet size matters only through pot odds, commit_equity and the 12% rule.

### Sizing arithmetic
Raise-to, integer, truncated. `_bet_size` = `int(pot*f) + bet_this_street`; `_make_raise` = `int(max(target, min_raise_to))`, all-in without amount if target >= stack + bet (K:670-682). f in 0.33-0.90. Raise over a bet `int(owed*2.5)+bet_this_street` (x2.8 river monster, x3.0 check-raise). Opens `int(m*100 + bet)`, m = 2.5 early label, 2.3 otherwise, 2.2 heads-up/steal. Float error makes 2.3 x 100 = 229.99999999999997, so a first-in "2.3x" is **229**; SB 280, BB 330; early label 250/300/350; heads-up 220. 3-bet `int(cb*3.0)` (x3.5 OOP with JJ+/AKs), 4-bet `int(cb*2.5)`. Small bets snap up to 100.

### Use of match_action_log
Not present in code. Substitute: per-hand `action_log` stats keyed by bot id, accumulated by index (K:355-507). Confidence = hands_seen/40. Triggers: fold% > 0.40 (conf > 0.2) adds bluff bonus; raise/call < 1.0 or > 2.5 (conf > 0.25) steals or traps; vpip < 0.20 (conf > 0.25) adds steal_more up to +0.25, respect_raises up to 0.15. Villain = unfolded player with the largest street bet (K:565-579). Under 6 hands the bluff bonus is 0.13 (K:724-727).

### Randomness and time
Unseeded module `random`, about 25 sites (K:1004, 1009, 1050, 1254...); frequencies fixed. Simulation capped at 0.10 s, clock checked every 16 samples (K:167); 2,500-3,000 requested; no preflop simulation. README: qualifier-1 timeouts came from having no budget.

### Bugs and crashes
- **Opponent model mostly inert.** It branches on `entry["street"]` (K:430, 451, 472), absent from official entries (K:614 admits it), so every entry lands in the postflop branch: vpip, pfr, 3-bet, fold-to-3-bet stay 0; `fold_to_cbet` is never written. vpip = 0 fires the "nit" rule (K:769-771) against everyone after 11 hands: late/middle opens widen up to +0.25 (any hand reaches the late steal by about 34 hands), medium calls need +0.15 more equity. The 3-bet adaptation (K:990) never fires.
- The limper surcharge needs `street` too (K:1043-1045): never adds.
- "Preflop" = first 14 log entries, which can include flop raises (K:640-644); `_hand_tracker` prune sorts ids as strings (K:503-507).

### The LBR probe (`bots/lbr_probe.py`, `tools/profile_bot.py`)
`profile_bot.py` plays a target against three stub opponents and stores aggregate action rates. `lbr_probe.py` loads them (lines 19-38) but hard-codes other numbers (46% fold-to-bet, 22% c-bet; the file says 0.377, 0.645) and never reads them. It is a rule-based exploiter on equity versus random, not Lisy-Bowling LBR (rollout best response). It measures chips won by an opponent that knows only frequency-level leaks. No results are stored.

### Recognition
One observation: first-in raise to **229**, or SB 280 / BB 330 over limps; no bot in the existing review uses 229. Round opens (250, 220, 300) need several. Confusion: linxkon's 2.2bb CO open.

### How to beat it
1. **Barrel past the firewall.** Open (1), flop bet (2), turn bet (3) trips it. Make the turn bet over 12% of its stack (about 1,150 behind 9,600): it then folds top pair, draws and air. Example: pot 1,500, bet 1,200; a 750 bet is a cheap call. Also works for a raise over its c-bet and any flop bet in a 3-bet pot.
2. **3-bet light.** It continues with 2.1-3.8% and never adapts. Over 229, 3-bet to 687: risk 687, win 379, break-even fold 64%; at 96% EV about +336.
3. **Value-bet wide, once, big.** It calls with equity versus random above pot odds minus 0.03 (K:1416, 1557): about 0.27 at 0.75 pot. Stop before the firewall.

**Do not:** fire small second barrels; bluff multiway; call its raises (monsters raise, K:1290-1295).

### What the author says
Stack-commitment policy was the main point: equity versus random overrates top pair plus a draw in re-raised pots (K9 top pair and flush draw jammed into a flop 4-bet), so commitment is gated on hand class (K:1161-1170). Qualifier-1 near #200 was timeouts. Backtest 26.1 BB/100 became 18.5 in Q2, 7.6 in the final. Next season: not present.
