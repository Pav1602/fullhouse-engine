# Bust autopsy of ev3g on the forecast develop field (full records)

Hero `ev3g_debug` (frozen), forecast develop lineups by the rule in `pool/scenarios/forecast_dev_v1.json`, seeds 401-416 x 6 seat rotations = 96 matches, 400 hands, subprocess bench, 2 workers, `nice 19`. Full records (every seat's cards, board, every action, hero debug row) are in `results/experiments/forecast/bust/raw/*.json.gz`; tables are `tables.md`, examples `examples.md` there. Pipeline: `make_jobs.py` -> `driver.py jobs.json raw 2` -> `classify.py raw` -> `report.py` -> `examples.py` (run from that folder with `S2/.venv/bin/python`). Matches with a seat error or timeout: 0 (nothing excluded or re-run). Definitions: fatal hand = hero loses >= half its hand-start stack or busts; crossing decision = the hero's first call or raise in the hand after which its chips in the hand exceed 25% of its hand-start stack; true equity = against the actual live hands (exact if <= 2 cards to come, else 2,500 boards); needed = c/(pot+c). Own equity = the `eq` local of the last `_log_decision` row; it is **not logged for preflop decisions**, so own-against-true is post-flop only.

## 1. Level and bust rate against the container
| run | matches | level BB/100 [95%, over seeds] | bust rate [95%] |
|---|---|---|---|
| this run | 96 | +6.4 [-3.9, +17.2] | 0.667 [0.573, 0.771] |
| container, seeds 101-124 | 144 | +14.4 [+5.3, +23.1] | 0.625 |
Survivors average +69 BB/100 here (container about +80). The gap (8 BB/100, 4 points of bust rate) is inside both intervals: no disagreement beyond noise (different seeds; debug build; subprocess not container).

## 2. Bust classes (64 busts; 139 fatal hands, same shape: `tables.md` 2b)
| class of the crossing decision | busts | share | own eq | true eq | needed |
|---|---|---|---|---|---|
| preflop raise or shove | 17 | 27% | n/a | 0.42 | 0.51 |
| flop call | 10 | 16% | 0.62 | 0.12 | 0.29 |
| turn call (+1 river) | 9 | 14% | 0.51 | 0.14 | 0.28 |
| flop bet | 8 | 12% | 0.66 | 0.35 | 0.31 |
| turn bet (+1 river) | 8 | 12% | 0.68 | 0.10 | 0.30 |
| raise over a bet (flop 1, turn 2) | 3 | 5% | 0.82 | 0.34 | 0.41 |
| no crossing decision (stack under 1 BB, blinds forced) | 9 | 14% | | | |
By action: calls 30%, own bets 25%, raises/shoves 31%. Post-flop (38 busts with eq logged): **own 0.63 against true 0.19**; 33 of 38 had true equity below the price; 27 had own >= 0.5 with true < 0.3. 19 busts (30%) began the hand with 10 BB or less (preflop shoves with true 0.39); 15 of 64 (23%) had a preflop rung fire in the hand (ev 8, evs 6, ev4 1), with own 0.59 / true 0.12 for `ev`. Opponent taking the pot: t06_equity 15, t01_theory 12, t03_rebuild 8, t08_tables 8, t09_pressure 7, t11 5, t12 5, t05 4.

## 3. Ten most common bust patterns (coarse classes; fine classes in `tables.md` 3a, no cell above 3)
| # | street | action | made hand | facing | n | own eq | true eq | needed |
|---|---|---|---|---|---|---|---|---|
| 1 | pre | raise | 22-77, broadway, suited connectors, junk | unopened/limp | 6 | n/a | 0.36 | 0.52 |
| 2 | pre | raise | 88-JJ, AQ/AJ/ATs/Axs | vs raise/shove | 5 | n/a | 0.33 | 0.49 |
| 3 | turn | bet | two pair | no bet | 3 | 0.72 | 0.06 | 0.29 |
| 4 | turn | call | second/low/under pair | bet > 1/2 pot | 3 | 0.51 | 0.08 | 0.32 |
| 5 | flop | call | top pair/overpair | bet > 1/2 pot | 3 | 0.59 | 0.10 | 0.29 |
| 6 | flop | call | second/low/under pair | bet > 1/2 pot | 3 | 0.61 | 0.12 | 0.33 |
| 7 | pre | raise | QQ+, AK | vs raise/shove | 3 | n/a | 0.63 | 0.43 |
| 8 | flop | bet | top pair/overpair | no bet | 3 | 0.72 | 0.36 | 0.32 |
| 9 | turn | call | air/draw | bet > 1/2 pot | 2 | 0.51 | 0.02 | 0.29 |
| 10 | turn | bet | second/low/under pair | no bet | 2 | 0.61 | 0.21 | 0.32 |
Top two pot winners: **t06_equity** (15): 9 preflop (strong or premium hands all-in into its shoves or 3-bets, plus three unopened shoves), post-flop own 0.69 / true 0.40. **t01_theory** (12): 9 post-flop, 2 preflop, 1 forced; mostly turn bets and calls with one pair, post-flop own 0.60 / true 0.18. Their pattern tables are in `tables.md` 3c; no cell above 3.

## 4. Examples (full lines in `examples.md`; stacks in BB, H = hero)
- P1 s407_r1 h148: H 1 BB left, 5c5h shoves 111 chips unopened vs 4 players; t03 has Qh4h, t01 Ac8s; true 0.37, needed 0.41. s411_r0 h75: H 0.8 BB, JdTd shoves, t06 7s4d, t12 Kh5s; true 0.44.
- P2 s401_r2 h80: H 125 BB, As5s shoves over a t06 shove of 149 BB (KdKc); true 0.34 against price 0.50. s409_r0 h19: H 110 BB, JcJs shoves over t06's 123 BB shove (QhQc); true 0.18.
- P3 s401_r5 h10: H 88 BB, 9dKs, board KdJc3d9c, flop bet 763 called by two, turn bet 2,820; t03 has JdKc (better two pair, own 0.80, true 0.05). s402_r2 h241: H 39 BB, JcQh, board AcQsJh9h, flop call of 376 then turn raise 501; t08 has KdTc (a straight, own 0.52, true 0.09).

## 5. Rule-of-thumb reading (counts of hands, not chips; crossing decision only)
Of 55 busts with a crossing decision (the other 9 had under 1 BB), 109 big wins (gain >= half the stack) have one.
| condition at the crossing | busts | fatal | big wins | other crossing hands |
|---|---|---|---|---|
| top pair/overpair | 11 | 22 | 9 | 63 |
| second/low/under pair | 10 | 21 | 6 | 56 |
| weak pair & facing bet > 1/2 pot | 6 | 13 | 1 | 4 |
| top pair/overpair & facing bet > 1/2 pot | 4 | 11 | 2 | 4 |
| air/draw | 4 | 5 | 1 | 35 |
| preflop, unopened, stack <= 20 BB (open-shove) | 9 | 22 | 6 | 19 |
| preflop 88-JJ/AQ-type hand into a raise or shove | 5 | 8 | 5 | 14 |
Union of {top pair/overpair, weak pair, air/draw}, post-flop, stack above 20 BB: avoids 25 of 55 busts and 48 of 114 fatal hands, and sits on 16 of 109 big wins and 154 of 389 ordinary commitments. Adding the preflop short-stack open-shove and strong-hand-into-shove conditions: 35 of 55 busts, 26 big wins. The cheapest single cut is a weak pair (or top pair) calling a bet over half the pot: 10 busts, 3 big wins, 8 ordinary hands. Not tested by replay; all are outcome-selected so they overstate.

## Not established
Preflop own equity (not logged); true equity is hindsight and sampled; "needed" ignores future value; one lineup draw (seeds 401-416, not the container's 101-124); patterns hold counts of 2 to 6, so only the post-flop pair-class split and the own/true gap are firm.
