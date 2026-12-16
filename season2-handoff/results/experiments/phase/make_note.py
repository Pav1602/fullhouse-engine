import re
B=open('results/experiments/phase/b_tables.md').read()
C=open('results/experiments/phase/c_tables.md').read()
head='''# Phase profile: player count and stack depth, real logs and bench

Stored records only; no match run. Scripts in `results/experiments/phase/` (`.venv/bin/python -I`, from S2): A `a_real.py`, `a_analyze.py` (`a_summary.txt`); B `phase_lib.py`, `b_phase.py` (`b_tables.md`); C `c_short.py` (`c_tables.md`, rows `c_rows.csv`). Real-log extracts stay there, uncommitted.

## Bottom line
1. Real 800-hand matches are played short-handed: 44% of hands heads-up, 26% three-handed, 7% six-handed; the winner makes 56% of its profit at 3 or 2 players. "30 of 41" does not reproduce; the count is **38 of 53** (25 of 35 official).
2. In the bench the hero (ev3g) earns in every phase; no cell is negative. Weakest: six-handed at 100 BB, heads-up against ghosts, stack under 100 BB (D).
3. The probe's finding **shows up in play** (C): at 30 BB or less the hero re-raises below all-in in 46 to 94% of vs-open decisions and rarely folds. It earned +3.8 BB per 100 hero hands over folding, so no cost is measurable here: these opponents fold to re-raises.

## A. Real logs (`data/real_s1/public`, 81 files; complete status, six bots: 63 matches)
Script `a_real.py`, record set: real logs, status complete, six bots (63 matches). Length = `n_hands_target`; all ten 400-hand matches are internal tests (no main-stage 400-hand match here). Phase tables use the 54 matches whose reconstructed final stacks equal the file; the other nine are in the first table only. A match ends when one bot is left.
| length | matches (stack-tracked) | busts per match | share of entries finishing on zero | largest final stack / all chips (mean; median) | exactly 5 busts |
|---|---|---|---|---|---|
| 400 (internal) | 10 (9) | 3.10 | 0.52 | 0.73; 0.76 | 2 of 10 |
| 800, all | 53 (45) | 4.66 | 0.78 | 0.91; 1.00 | 38 of 53 |
| 800, official only | 35 (28) | 4.71 | 0.79 | 0.91; 1.00 | 25 of 35 |
800 all: 3 busts in 3 matches, 4 in 12, 5 in 38. The 5-bust matches ended after a median 406 hands (quartiles 197, 516). 13 matches ran all 800 hands (3 or 4 busts), 2 files are truncated. Q2 only: 24 of 33.

Players still in after N hands (stack-tracked matches that ran to their end or to a one-player finish; 1p = match over):
| length | N | n | 6p | 5p | 4p | 3p | 2p | 1p | mean |
|---|---|---|---|---|---|---|---|---|---|
| 400 | 100 | 9 | 3 | 2 | 3 | 1 | 0 | 0 | 4.78 |
| 400 | 200 | 9 | 2 | 3 | 1 | 0 | 3 | 0 | 4.11 |
| 400 | 300 | 9 | 1 | 2 | 1 | 1 | 4 | 0 | 3.44 |
| 400 | 400 | 9 | 1 | 1 | 2 | 0 | 3 | 2 | 3.00 |
| 800 | 100 | 45 | 4 | 11 | 14 | 10 | 5 | 1 | 3.91 |
| 800 | 200 | 45 | 0 | 3 | 9 | 17 | 9 | 7 | 2.82 |
| 800 | 300 | 45 | 0 | 1 | 5 | 14 | 15 | 10 | 2.38 |
| 800 | 400 | 45 | 0 | 0 | 1 | 11 | 18 | 15 | 1.96 |
| 800 | 600 | 45 | 0 | 0 | 0 | 3 | 14 | 28 | 1.44 |
| 800 | 800 | 45 | 0 | 0 | 0 | 3 | 10 | 32 | 1.36 |

Hands played by players dealt in, and the eventual winner's final profit won at each count (ratio of totals; winners' own per-match mean share in brackets):
| length | 6 | 5 | 4 | 3 | 2 | winner profit (total chips, matches) |
|---|---|---|---|---|---|---|
| 400 hands share | 0.255 | 0.252 | 0.190 | 0.056 | 0.248 | |
| 400 winner profit | 0.168 (0.298) | 0.225 (0.219) | 0.189 (0.172) | 0.241 (0.182) | 0.177 (0.129) | 316,026 in 9 |
| 800 hands share | 0.068 | 0.099 | 0.134 | 0.255 | 0.443 | |
| 800 winner profit | 0.157 (0.190) | 0.101 (0.100) | 0.178 (0.171) | 0.235 (0.237) | 0.328 (0.303) | 1,990,598 in 45 |
| 800 official hands share | 0.062 | 0.094 | 0.120 | 0.228 | 0.497 | |
| 800 official winner profit | 0.115 (0.126) | 0.093 (0.094) | 0.199 (0.192) | 0.278 (0.291) | 0.314 (0.297) | 1,238,092 in 28 |
Matches resolve in the first 200 to 400 hands; 6-handed play is under 10% of hands in 800-hand matches. Hands per player count exclude dead hands after one bot is left.

## B. Hero ev3g by phase (bench records, hero hands only)
Record sets: `rc2_strong`/`rc2_field` = container runs on real entries (`results/runs/rc2_ev3g_dbg_develop_{strong,field}`, 144 matches each); `bust_*` = `results/experiments/bust/raw` (324 matches: ghost 144, house 180); `rec2_*` = `bust/raw2` (648: ghost 288, house 360); `v5_20bb` = `format/runs/fmt_V5_main` arm A, 2,000 chips each. **The 20 BB hero is `ev2g_debug`, not ev3g** (no ev3g run at 20 BB exists). Net is per hero hand played while hero has chips (a bust ends the sample), not per nominal hand. Effective = smaller of hero stack and largest opponent stack in the match. CI = bootstrap over matches, shown only with at least 30 matches. Contribution = cell net BB per 100 of all hero hands in the set.
'''
tail='''

## C. Short-stack decisions as played (effective stack 30 BB or less)
Script `c_short.py`; record sets `bust_*`, `rec2_*` (full hand records), pooled: 972 matches, 312,869 hero hands, 13,020 decisions. `rc2_*` and `v5_20bb` have no per-decision hero actions, so they cannot be used. Effective = min(hero stack, largest stack among opponents not yet folded). First-in = earlier actions all folds; vs-open = one earlier raise or all-in, rest folds (535 of 5,479 had an all-in opener, excluded from shares). Solver: `solver/stage2/SUMMARY.md`, 15/20 BB for the first bin, 25/30 BB for the second; it has no non-all-in re-raise. 2-3 dealt-in rows are outside the solver's six-player game.
'''
reading='''

Reading C. First-in from non-blind seats: hero opens 37 to 81% against a solved 12 to 27%; SB 84 to 98%. Facing an open: hero re-raises below all-in 46 to 94% (all-in 0 to 2%; solver all-in 5 to 9%). It folds 41% from non-blind seats at 20 BB or less but 6% at 20 to 30 BB, 3 to 21% from SB and 2 to 4% from BB; the solver folds 90% (non-blind) and 67 to 72% (SB). So the probe's finding is real play. Results: re-raise +1.96 BB per decision, call -0.52, fold -0.62 (re-raise +2.88 over folding; hero busts in 0.4% of re-raise hands). Cost: re-raises are 1.32 per 100 hero hands and add +2.6 BB per 100 (+3.8 over folding; ghost sets +1.8 to +1.9, house +3.2). No cost shows in these pools. The risk the probe describes needs an opponent that 4-bets or calls wide; no table here has one and the records hold no counterfactual.

## D. Weakest phases (rate per hero hand in the cell; contribution per 100 of all hero hands)
| rank | phase | evidence (B tables) | size |
|---|---|---|---|
| 1 | Six-handed at about 100 BB | lowest cell in `bust_house` +54.9 [+36.0, +74.0], `rec2_house` +65.7, `rc2_field` +77.1 [+47.0, +106.9], `v5_20bb` +29.0 [+18.5, +38.9]; 14 to 22% of hands | 33 to 58 BB per 100 below the best phase |
| 2 | Heads-up against ghosts | `bust_ghost` +53.8 [+30.0, +80.9], `rec2_ghost` +53.5 [+38.6, +69.4], against +62 to +84 at 3 to 6 players; contribution +8.1 to +8.6 against +13 to +17; 15 to 16% of hands. House sets do not repeat it (+58.0, +80.1). | 6 to 9 BB per 100 of all hands |
| 3 | Hero stack 40 to 100 BB (down on the start) | +54.6 to +60.5 in the four ghost and house sets against +66.8 to +102.9 above 100 BB; 10 to 11% of hands; contribution +5.8 to +6.3. Not in `rc2_*` (+100.7, +78.5). Effective 10 BB or less: +13.5 [-22.6, +50.8] `rc2_strong`, +22.8 [+16.9, +28.5] `v5_20bb` | thin cells; none negative |
The hypothesis that our bot is weakest short-handed is not supported in the bench: rates at 2 to 3 players are similar to 4 to 5 except heads-up against ghosts, and below 20 BB they are positive. Limits: the real field differs from the bench field; real matches are heads-up for 44% of hands against 15 to 21% in the bench; bench cells under 20 BB hold 1 to 3% of hands in the 100 BB sets, so the depth where real matches end is thinly measured.
'''
open('docs/season2/notes/phase-profile.md','w').write(head+B+tail+C+reading)
