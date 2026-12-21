# Phase profile: player count and stack depth, real logs and bench

Stored records only; no match run. Scripts in `results/experiments/phase/` (`.venv/bin/python -I`, from S2): A `a_real.py`, `a_analyze.py` (`a_summary.txt`); B `phase_lib.py`, `b_phase.py` (`b_tables.md`); C `c_short.py` (`c_tables.md`, rows `c_rows.csv`).

## Bottom line
1. Real 800-hand matches are played short-handed: 44% of hands heads-up, 26% three-handed, 7% six-handed; the winner makes 56% of its profit at 3 or 2 players. "30 of 41" does not reproduce; the count is **38 of 53** (25 of 35 official).
2. In the bench the hero (ev3g) earns in every phase; no cell is negative. Weakest: six-handed at 100 BB, heads-up against ghosts, stack under 100 BB (D).
3. The probe's finding **shows up in play** (C): at 30 BB or less the hero re-raises below all-in in 46 to 94% of vs-open decisions and rarely folds. It earned +3.8 BB per 100 hero hands over folding, so no cost is measurable here: these opponents fold to re-raises.

## A. Real logs (`data/real_s1/public`, 81 files; complete status, six bots: 63 matches)
Script `a_real.py`, record set: real logs, status complete, six bots (63 matches). Length = `n_hands_target`; all ten 400-hand matches are internal tests (no main-stage 400-hand match here). Phase tables use the 54 matches whose reconstructed final stacks equal the file; the other nine are in the first table only. 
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
Matches resolve in the first 200 to 400 hands; 6-handed play is under 10% of hands in 800-hand matches.

## B. Hero ev3g by phase (bench records, hero hands only)
Record sets: `rc2_strong`/`rc2_field` = container runs on real entries (`results/runs/rc2_ev3g_dbg_develop_{strong,field}`, 144 matches each); `bust_*` = `results/experiments/bust/raw` (324 matches: ghost 144, house 180); `rec2_*` = `bust/raw2` (648: ghost 288, house 360); `v5_20bb` = `format/runs/fmt_V5_main` arm A, 2,000 chips each. **The 20 BB hero is `ev2g_debug`, not ev3g** (no ev3g run at 20 BB exists). Net is per hero hand played (a bust ends the sample), not per nominal hand. Effective = smaller of hero stack and largest opponent stack in the match. CI = bootstrap over matches, only with at least 30 matches. Contribution = cell net BB per 100 of all hero hands in the set.

## B(a players dealt in)
| record set | cell | hero hands | matches | share of hero hands | net BB/100 [95% CI over matches] | contribution, BB per 100 of all hero hands |
|---|---|---|---|---|---|---|
| rc2_strong | 6 | 7246 | 144 | 17.8% | +98.1 [+66.2, +134.0] | +17.48 [+11.97, +23.09] |
| rc2_strong | 5 | 7018 | 121 | 17.3% | +128.0 [+97.2, +160.6] | +22.09 [+16.69, +27.71] |
| rc2_strong | 4 | 8736 | 112 | 21.5% | +75.3 [+52.9, +98.9] | +16.18 [+11.44, +20.90] |
| rc2_strong | 3 | 10234 | 105 | 25.2% | +70.8 [+44.6, +95.7] | +17.81 [+11.38, +24.23] |
| rc2_strong | 2 | 7431 | 87 | 18.3% | +72.8 [+50.4, +91.7] | +13.30 [+8.72, +17.69] |
| rc2_strong | ALL | 40665 | 144 | 100% | +86.9 | +86.86 |
| rc2_field | 6 | 5621 | 144 | 13.5% | +77.1 [+47.0, +106.9] | +10.43 [+6.55, +14.03] |
| rc2_field | 5 | 6793 | 130 | 16.3% | +112.9 [+83.3, +147.6] | +18.45 [+14.15, +23.04] |
| rc2_field | 4 | 8111 | 122 | 19.5% | +102.2 [+79.4, +128.7] | +19.93 [+15.49, +24.58] |
| rc2_field | 3 | 12233 | 111 | 29.4% | +92.2 [+74.0, +112.4] | +27.12 [+21.65, +32.65] |
| rc2_field | 2 | 8816 | 88 | 21.2% | +97.7 [+70.2, +129.1] | +20.73 [+14.68, +27.15] |
| rc2_field | ALL | 41574 | 144 | 100% | +96.7 | +96.65 |
| bust_ghost | 6 | 10795 | 144 | 22.4% | +63.2 [+46.5, +79.5] | +14.15 [+10.22, +17.95] |
| bust_ghost | 5 | 10086 | 127 | 20.9% | +81.2 [+68.1, +95.2] | +16.99 [+13.84, +20.39] |
| bust_ghost | 4 | 9738 | 124 | 20.2% | +84.4 [+67.9, +102.3] | +17.03 [+13.39, +20.50] |
| bust_ghost | 3 | 9923 | 109 | 20.6% | +67.0 [+48.5, +85.6] | +13.80 [+9.84, +17.80] |
| bust_ghost | 2 | 7682 | 70 | 15.9% | +53.8 [+30.0, +80.9] | +8.57 [+4.53, +13.01] |
| bust_ghost | ALL | 48224 | 144 | 100% | +70.5 | +70.54 |
| rec2_ghost | 6 | 20219 | 288 | 21.0% | +61.9 [+48.8, +74.8] | +13.00 [+10.22, +15.74] |
| rec2_ghost | 5 | 19133 | 253 | 19.9% | +75.6 [+65.1, +86.1] | +15.02 [+12.64, +17.37] |
| rec2_ghost | 4 | 20941 | 243 | 21.8% | +79.4 [+67.6, +91.8] | +17.26 [+14.47, +19.89] |
| rec2_ghost | 3 | 21388 | 213 | 22.2% | +76.0 [+64.4, +88.8] | +16.90 [+14.14, +20.08] |
| rec2_ghost | 2 | 14574 | 142 | 15.1% | +53.5 [+38.6, +69.4] | +8.10 [+5.62, +10.81] |
| rec2_ghost | ALL | 96255 | 288 | 100% | +70.3 | +70.28 |
| bust_house | 6 | 11094 | 180 | 19.8% | +54.9 [+36.0, +74.0] | +10.89 [+7.11, +14.30] |
| bust_house | 5 | 11526 | 157 | 20.6% | +78.6 [+61.1, +95.8] | +16.19 [+12.19, +20.40] |
| bust_house | 4 | 12494 | 142 | 22.3% | +112.5 [+98.2, +127.5] | +25.11 [+21.42, +28.82] |
| bust_house | 3 | 11313 | 128 | 20.2% | +120.3 [+105.0, +136.2] | +24.31 [+20.48, +28.46] |
| bust_house | 2 | 9544 | 100 | 17.1% | +58.0 [+36.1, +79.6] | +9.90 [+6.14, +13.85] |
| bust_house | ALL | 55971 | 180 | 100% | +86.4 | +86.39 |
| rec2_house | 6 | 20949 | 360 | 18.6% | +65.7 [+51.4, +80.7] | +12.25 [+9.67, +14.87] |
| rec2_house | 5 | 22863 | 317 | 20.3% | +81.0 [+68.4, +92.6] | +16.48 [+13.77, +19.17] |
| rec2_house | 4 | 24107 | 292 | 21.4% | +115.1 [+105.0, +126.7] | +24.69 [+22.10, +27.44] |
| rec2_house | 3 | 23477 | 265 | 20.9% | +120.1 [+109.8, +130.5] | +25.07 [+22.33, +28.04] |
| rec2_house | 2 | 21023 | 214 | 18.7% | +80.1 [+67.7, +92.6] | +14.98 [+12.12, +17.73] |
| rec2_house | ALL | 112419 | 360 | 100% | +93.5 | +93.46 |
| v5_20bb | 6 | 7348 | 360 | 17.0% | +29.0 [+18.5, +38.9] | +4.92 [+3.25, +6.54] |
| v5_20bb | 5 | 5925 | 281 | 13.7% | +62.4 [+52.8, +72.4] | +8.54 [+6.90, +10.30] |
| v5_20bb | 4 | 5825 | 253 | 13.5% | +56.0 [+46.3, +66.0] | +7.55 [+6.12, +8.97] |
| v5_20bb | 3 | 8760 | 247 | 20.2% | +51.6 [+43.4, +60.5] | +10.46 [+8.62, +12.36] |
| v5_20bb | 2 | 15403 | 240 | 35.6% | +34.6 [+28.0, +41.3] | +12.32 [+10.11, +14.37] |
| v5_20bb | ALL | 43261 | 360 | 100% | +43.8 | +43.79 |

## B(b hero start stack, BB)
| record set | cell | hero hands | matches | share of hero hands | net BB/100 [95% CI over matches] | contribution, BB per 100 of all hero hands |
|---|---|---|---|---|---|---|
| rc2_strong | <=10 | 121 | 14 | 0.3% | +12.8 n/a (<30 matches) | +0.04 |
| rc2_strong | 10-20 | 125 | 18 | 0.3% | +77.9 n/a (<30 matches) | +0.24 |
| rc2_strong | 20-40 | 463 | 37 | 1.1% | +95.2 [+31.8, +164.2] | +1.08 [+0.36, +1.82] |
| rc2_strong | 40-100 | 3538 | 144 | 8.7% | +100.7 [+69.6, +137.1] | +8.76 [+6.04, +11.42] |
| rc2_strong | 100-200 | 10047 | 140 | 24.7% | +93.8 [+66.9, +122.0] | +23.17 [+17.19, +28.63] |
| rc2_strong | >200 | 26371 | 110 | 64.8% | +82.6 [+67.6, +96.6] | +53.56 [+42.72, +63.77] |
| rc2_strong | ALL | 40665 | 144 | 100% | +86.9 | +86.86 |
| rc2_field | <=10 | 88 | 9 | 0.2% | -35.3 n/a (<30 matches) | -0.07 |
| rc2_field | 10-20 | 117 | 13 | 0.3% | +23.3 n/a (<30 matches) | +0.07 |
| rc2_field | 20-40 | 453 | 27 | 1.1% | +77.6 n/a (<30 matches) | +0.85 |
| rc2_field | 40-100 | 5071 | 144 | 12.2% | +78.5 [+51.0, +111.2] | +9.57 [+6.47, +12.67] |
| rc2_field | 100-200 | 8871 | 138 | 21.3% | +89.5 [+62.4, +120.8] | +19.10 [+14.37, +23.91] |
| rc2_field | >200 | 26974 | 111 | 64.9% | +103.5 [+91.2, +116.2] | +67.15 [+58.23, +76.29] |
| rc2_field | ALL | 41574 | 144 | 100% | +96.7 | +96.65 |
| bust_ghost | <=10 | 73 | 9 | 0.2% | +0.9 n/a (<30 matches) | +0.00 |
| bust_ghost | 10-20 | 157 | 10 | 0.3% | +84.2 n/a (<30 matches) | +0.27 |
| bust_ghost | 20-40 | 549 | 26 | 1.1% | +58.4 n/a (<30 matches) | +0.66 |
| bust_ghost | 40-100 | 4725 | 144 | 9.8% | +60.5 [+33.8, +92.0] | +5.92 [+3.48, +8.29] |
| bust_ghost | 100-200 | 14019 | 141 | 29.1% | +68.1 [+53.3, +83.4] | +19.80 [+16.00, +23.35] |
| bust_ghost | >200 | 28701 | 119 | 59.5% | +73.7 [+63.9, +83.7] | +43.87 [+36.79, +50.63] |
| bust_ghost | ALL | 48224 | 144 | 100% | +70.5 | +70.54 |
| rec2_ghost | <=10 | 290 | 26 | 0.3% | +13.3 n/a (<30 matches) | +0.04 |
| rec2_ghost | 10-20 | 228 | 23 | 0.2% | +87.9 n/a (<30 matches) | +0.21 |
| rec2_ghost | 20-40 | 982 | 46 | 1.0% | +73.1 [+33.6, +122.5] | +0.75 [+0.33, +1.17] |
| rec2_ghost | 40-100 | 10572 | 288 | 11.0% | +57.0 [+40.7, +75.6] | +6.26 [+4.60, +7.89] |
| rec2_ghost | 100-200 | 28127 | 279 | 29.2% | +66.8 [+56.6, +77.4] | +19.52 [+16.82, +21.97] |
| rec2_ghost | >200 | 56056 | 236 | 58.2% | +74.7 [+67.6, +81.6] | +43.49 [+38.56, +48.36] |
| rec2_ghost | ALL | 96255 | 288 | 100% | +70.3 | +70.28 |
| bust_house | <=10 | 67 | 8 | 0.1% | +5.0 n/a (<30 matches) | +0.01 |
| bust_house | 10-20 | 95 | 14 | 0.2% | +102.5 n/a (<30 matches) | +0.17 |
| bust_house | 20-40 | 497 | 34 | 0.9% | +23.7 [-35.4, +73.7] | +0.21 [-0.28, +0.68] |
| bust_house | 40-100 | 5959 | 180 | 10.6% | +54.6 [+32.7, +78.0] | +5.82 [+3.62, +7.93] |
| bust_house | 100-200 | 15122 | 175 | 27.0% | +77.3 [+61.3, +93.5] | +20.89 [+17.03, +24.44] |
| bust_house | >200 | 34231 | 140 | 61.2% | +96.9 [+88.0, +105.8] | +59.29 [+52.72, +65.20] |
| bust_house | ALL | 55971 | 180 | 100% | +86.4 | +86.39 |
| rec2_house | <=10 | 101 | 19 | 0.1% | +49.1 n/a (<30 matches) | +0.04 |
| rec2_house | 10-20 | 270 | 30 | 0.2% | +74.0 [+22.3, +136.2] | +0.18 [+0.05, +0.31] |
| rec2_house | 20-40 | 1074 | 66 | 1.0% | +44.8 [+5.4, +84.5] | +0.43 [+0.05, +0.81] |
| rec2_house | 40-100 | 11476 | 360 | 10.2% | +57.9 [+41.9, +74.7] | +5.91 [+4.39, +7.49] |
| rec2_house | 100-200 | 29768 | 345 | 26.5% | +87.2 [+76.1, +98.9] | +23.08 [+20.69, +25.39] |
| rec2_house | >200 | 69730 | 292 | 62.0% | +102.9 [+96.3, +109.5] | +63.82 [+58.93, +68.56] |
| rec2_house | ALL | 112419 | 360 | 100% | +93.5 | +93.46 |
| v5_20bb | <=10 | 1727 | 147 | 4.0% | -0.6 [-10.7, +9.7] | -0.02 [-0.44, +0.38] |
| v5_20bb | 10-20 | 4118 | 360 | 9.5% | +19.7 [+7.6, +31.5] | +1.87 [+0.76, +2.87] |
| v5_20bb | 20-40 | 8244 | 298 | 19.1% | +57.4 [+48.5, +66.9] | +10.94 [+9.59, +12.41] |
| v5_20bb | 40-100 | 23014 | 248 | 53.2% | +47.7 [+41.6, +53.4] | +25.36 [+22.29, +28.30] |
| v5_20bb | 100-200 | 6158 | 196 | 14.2% | +39.6 [+33.8, +45.9] | +5.64 [+4.82, +6.45] |
| v5_20bb | >200 | 0 | 0 | - | - | - |
| v5_20bb | ALL | 43261 | 360 | 100% | +43.8 | +43.79 |

## B(c effective stack vs largest opponent, BB)
| record set | cell | hero hands | matches | share of hero hands | net BB/100 [95% CI over matches] | contribution, BB per 100 of all hero hands |
|---|---|---|---|---|---|---|
| rc2_strong | <=10 | 248 | 33 | 0.6% | +13.5 [-22.6, +50.8] | +0.08 [-0.12, +0.32] |
| rc2_strong | 10-20 | 828 | 63 | 2.0% | +52.4 [+20.4, +87.5] | +1.07 [+0.42, +1.75] |
| rc2_strong | 20-40 | 1867 | 82 | 4.6% | +82.5 [+60.0, +105.9] | +3.79 [+2.69, +5.07] |
| rc2_strong | 40-100 | 9590 | 144 | 23.6% | +106.1 [+88.3, +127.0] | +25.02 [+20.23, +30.60] |
| rc2_strong | 100-200 | 21874 | 139 | 53.8% | +85.0 [+67.4, +101.9] | +45.70 [+36.47, +55.16] |
| rc2_strong | >200 | 6258 | 67 | 15.4% | +72.8 [+38.3, +107.8] | +11.21 [+6.05, +16.50] |
| rc2_strong | ALL | 40665 | 144 | 100% | +86.9 | +86.86 |
| rc2_field | <=10 | 288 | 32 | 0.7% | +23.2 [-7.2, +55.9] | +0.16 [-0.05, +0.37] |
| rc2_field | 10-20 | 490 | 36 | 1.2% | +53.1 [+22.1, +83.8] | +0.63 [+0.22, +1.07] |
| rc2_field | 20-40 | 1222 | 60 | 2.9% | +74.8 [+47.3, +108.2] | +2.20 [+1.35, +3.04] |
| rc2_field | 40-100 | 10723 | 144 | 25.8% | +76.6 [+58.4, +94.8] | +19.77 [+14.92, +24.48] |
| rc2_field | 100-200 | 21317 | 138 | 51.3% | +100.9 [+84.8, +116.0] | +51.73 [+42.85, +59.80] |
| rc2_field | >200 | 7534 | 80 | 18.1% | +122.3 [+90.2, +159.2] | +22.17 [+16.43, +28.23] |
| rc2_field | ALL | 41574 | 144 | 100% | +96.7 | +96.65 |
| bust_ghost | <=10 | 242 | 20 | 0.5% | +27.8 n/a (<30 matches) | +0.14 |
| bust_ghost | 10-20 | 322 | 21 | 0.7% | +70.6 n/a (<30 matches) | +0.47 |
| bust_ghost | 20-40 | 913 | 46 | 1.9% | +72.8 [+39.1, +115.0] | +1.38 [+0.65, +2.14] |
| bust_ghost | 40-100 | 9270 | 144 | 19.2% | +67.3 [+49.9, +84.0] | +12.93 [+9.45, +16.53] |
| bust_ghost | 100-200 | 29207 | 141 | 60.6% | +74.8 [+65.9, +84.7] | +45.33 [+38.97, +51.85] |
| bust_ghost | >200 | 8270 | 80 | 17.1% | +60.0 [+38.1, +82.5] | +10.29 [+6.13, +14.69] |
| bust_ghost | ALL | 48224 | 144 | 100% | +70.5 | +70.54 |
| rec2_ghost | <=10 | 601 | 47 | 0.6% | +28.9 [+15.5, +44.0] | +0.18 [+0.09, +0.28] |
| rec2_ghost | 10-20 | 602 | 49 | 0.6% | +67.3 [+40.1, +93.6] | +0.42 [+0.22, +0.62] |
| rec2_ghost | 20-40 | 1905 | 88 | 2.0% | +80.1 [+56.7, +108.0] | +1.59 [+1.09, +2.13] |
| rec2_ghost | 40-100 | 19275 | 288 | 20.0% | +65.6 [+53.6, +77.6] | +13.14 [+10.68, +15.63] |
| rec2_ghost | 100-200 | 57220 | 280 | 59.4% | +74.1 [+67.2, +80.6] | +44.05 [+39.59, +48.42] |
| rec2_ghost | >200 | 16652 | 156 | 17.3% | +63.0 [+48.1, +79.0] | +10.90 [+8.06, +13.85] |
| rec2_ghost | ALL | 96255 | 288 | 100% | +70.3 | +70.28 |
| bust_house | <=10 | 311 | 32 | 0.6% | +44.2 [+20.4, +69.6] | +0.25 [+0.10, +0.39] |
| bust_house | 10-20 | 403 | 43 | 0.7% | +91.1 [+59.9, +130.1] | +0.66 [+0.38, +0.97] |
| bust_house | 20-40 | 1441 | 72 | 2.6% | +60.3 [+37.8, +84.4] | +1.55 [+0.91, +2.21] |
| bust_house | 40-100 | 13946 | 180 | 24.9% | +77.4 [+62.5, +92.2] | +19.30 [+15.21, +23.40] |
| bust_house | 100-200 | 32689 | 174 | 58.4% | +90.3 [+80.3, +100.0] | +52.74 [+46.66, +58.66] |
| bust_house | >200 | 7181 | 87 | 12.8% | +92.7 [+68.3, +117.7] | +11.90 [+8.28, +15.79] |
| bust_house | ALL | 55971 | 180 | 100% | +86.4 | +86.39 |
| rec2_house | <=10 | 856 | 79 | 0.8% | +38.6 [+25.3, +54.1] | +0.29 [+0.19, +0.41] |
| rec2_house | 10-20 | 1121 | 95 | 1.0% | +77.8 [+62.3, +94.7] | +0.78 [+0.57, +1.00] |
| rec2_house | 20-40 | 3143 | 149 | 2.8% | +69.7 [+51.8, +88.3] | +1.95 [+1.40, +2.51] |
| rec2_house | 40-100 | 26931 | 360 | 24.0% | +81.7 [+71.4, +92.2] | +19.58 [+16.85, +22.36] |
| rec2_house | 100-200 | 65620 | 346 | 58.4% | +98.8 [+92.0, +106.6] | +57.70 [+53.40, +62.05] |
| rec2_house | >200 | 14748 | 179 | 13.1% | +100.3 [+84.0, +118.2] | +13.16 [+10.48, +15.94] |
| rec2_house | ALL | 112419 | 360 | 100% | +93.5 | +93.46 |
| v5_20bb | <=10 | 5056 | 292 | 11.7% | +22.8 [+16.9, +28.5] | +2.66 [+1.96, +3.35] |
| v5_20bb | 10-20 | 9266 | 360 | 21.4% | +38.0 [+30.2, +46.0] | +8.14 [+6.39, +9.91] |
| v5_20bb | 20-40 | 20045 | 296 | 46.3% | +54.5 [+48.9, +60.2] | +25.25 [+22.51, +28.16] |
| v5_20bb | 40-100 | 8894 | 173 | 20.6% | +37.6 [+28.0, +49.2] | +7.74 [+5.87, +9.81] |
| v5_20bb | 100-200 | 0 | 0 | - | - | - |
| v5_20bb | >200 | 0 | 0 | - | - | - |
| v5_20bb | ALL | 43261 | 360 | 100% | +43.8 | +43.79 |

## C. Short-stack decisions as played (effective stack 30 BB or less)
Script `c_short.py`; record sets `bust_*`, `rec2_*` (full hand records), pooled: 972 matches, 312,869 hero hands, 13,020 decisions. `rc2_*` and `v5_20bb` lack per-decision hero actions, so cannot be used. Effective = min(hero stack, largest stack among opponents not yet folded). First-in = earlier actions all folds; vs-open = one earlier raise or all-in, rest folds (535 of 5,479 had an all-in opener, excluded from shares). Solver: `solver/stage2/SUMMARY.md`, 15/20 BB for the first bin, 25/30 BB for the second; it has no non-all-in re-raise. 2-3 dealt-in rows are outside the solver's game.

### C1 first-in (hero first action, all earlier folds), eff <=30 BB, pooled bust+rec2 ghost+house
| players dealt | eff bin | position | n | fold | call(limp) | raise | all-in | open total (raise+all-in) | solver open total (S=15,20 for <=20; S=25,30 for 20-30) |
|---|---|---|---|---|---|---|---|---|---|
| 4-6 | <=20 | UTG | 129 | 0.63 | 0.00 | 0.37 | 0.00 | 0.37 | 0.12, 0.13 |
| 4-6 | <=20 | HJ | 167 | 0.44 | 0.00 | 0.50 | 0.05 | 0.56 | 0.15, 0.15 |
| 4-6 | <=20 | CO | 163 | 0.56 | 0.00 | 0.42 | 0.02 | 0.44 | 0.19, 0.18 |
| 4-6 | <=20 | BTN | 243 | 0.20 | 0.00 | 0.77 | 0.03 | 0.80 | 0.27, 0.25 |
| 4-6 | <=20 | SB | 765 | 0.14 | 0.02 | 0.84 | 0.00 | 0.84 | 0.52, 0.57 |
| 4-6 | 20-30 | UTG | 94 | 0.57 | 0.00 | 0.43 | 0.00 | 0.43 | 0.15, 0.16 |
| 4-6 | 20-30 | HJ | 158 | 0.26 | 0.00 | 0.74 | 0.00 | 0.74 | 0.16, 0.17 |
| 4-6 | 20-30 | CO | 146 | 0.63 | 0.00 | 0.37 | 0.00 | 0.37 | 0.20, 0.21 |
| 4-6 | 20-30 | BTN | 257 | 0.19 | 0.00 | 0.81 | 0.00 | 0.81 | 0.26, 0.27 |
| 4-6 | 20-30 | SB | 630 | 0.02 | 0.00 | 0.98 | 0.00 | 0.98 | 0.60, 0.61 |
| 2-3 | <=20 | BTN | 109 | 0.18 | 0.00 | 0.82 | 0.00 | 0.82 | 0.27, 0.25 |
| 2-3 | <=20 | SB | 2397 | 0.08 | 0.01 | 0.91 | 0.00 | 0.91 | 0.52, 0.57 |
| 2-3 | 20-30 | BTN | 126 | 0.22 | 0.00 | 0.78 | 0.00 | 0.78 | 0.26, 0.27 |
| 2-3 | 20-30 | SB | 1302 | 0.03 | 0.00 | 0.97 | 0.00 | 0.97 | 0.60, 0.61 |

### C2 facing one open (earlier actions: folds + one raise/all-in), eff <=30 BB, by hero seat group; opener all-in opens excluded
| players dealt | eff bin | hero | n | fold | call | re-raise below all-in | all-in | solver fold / call / all-in (mean of S=15,20 or 25,30) |
|---|---|---|---|---|---|---|---|---|
| 4-6 | <=20 | non-blind | 133 | 0.41 | 0.11 | 0.46 | 0.02 | 0.91 / 0.02 / 0.07 |
| 4-6 | <=20 | SB | 155 | 0.21 | 0.11 | 0.67 | 0.01 | 0.72 / 0.19 / 0.09 |
| 4-6 | <=20 | BB | 1154 | 0.04 | 0.17 | 0.79 | 0.01 | 0.00 / 0.93 / 0.07 |
| 4-6 | 20-30 | non-blind | 138 | 0.06 | 0.28 | 0.67 | 0.00 | 0.90 / 0.04 / 0.05 |
| 4-6 | 20-30 | SB | 197 | 0.07 | 0.10 | 0.84 | 0.00 | 0.67 / 0.27 / 0.07 |
| 4-6 | 20-30 | BB | 1002 | 0.04 | 0.14 | 0.82 | 0.00 | 0.00 / 0.93 / 0.07 |
| 2-3 | <=20 | SB | 31 | 0.03 | 0.10 | 0.87 | 0.00 | 0.72 / 0.19 / 0.09 |
| 2-3 | <=20 | BB | 1236 | 0.02 | 0.09 | 0.89 | 0.00 | 0.00 / 0.93 / 0.07 |
| 2-3 | 20-30 | SB | 52 | 0.12 | 0.02 | 0.87 | 0.00 | 0.67 / 0.27 / 0.07 |
| 2-3 | 20-30 | BB | 846 | 0.02 | 0.04 | 0.94 | 0.00 | 0.00 / 0.93 / 0.07 |

opener all-in opens (hero eff<=30): 535 of 5479 vs-open decisions

### C3 facing one open, eff <=30 BB: mean net per decision by response (BB, whole hand) and gain over folding (net + chips already posted), 95% CI over matches (only if >=30 matches)
| scope | response | n | share | mean net BB [CI] | mean gain vs fold BB [CI] | hero busted in the hand |
|---|---|---|---|---|---|---|
| all hero seats | fold | 237 | 0.05 | -0.62 [-0.73, -0.54] | +0.00 [+0.00, +0.00] | 0.000 |
| all hero seats | call | 572 | 0.12 | -0.52 [-0.99, -0.05] | +0.35 [-0.11, +0.80] | 0.009 |
| all hero seats | raise | 4125 | 0.83 | +1.96 [+1.79, +2.12] | +2.88 [+2.72, +3.03] | 0.004 |
| all hero seats | allin | 10 | 0.00 | +4.64 (<30 matches) | +5.29 | 0.100 |
| non-blind | fold | 63 | 0.23 | +0.00 (<30 matches) | +0.00 | 0.000 |
| non-blind | call | 52 | 0.19 | -0.64 (<30 matches) | -0.64 | 0.019 |
| non-blind | raise | 153 | 0.56 | +2.06 [+0.18, +3.73] | +2.06 [+0.10, +3.67] | 0.026 |
| non-blind | allin | 3 | 0.01 | +4.67 (<30 matches) | +4.67 | 0.000 |
| SB | fold | 53 | 0.12 | -0.50 (<30 matches) | +0.00 | 0.000 |
| SB | call | 40 | 0.09 | -1.64 (<30 matches) | -1.14 | 0.025 |
| SB | raise | 341 | 0.78 | +1.87 [+0.99, +2.58] | +2.37 [+1.56, +3.10] | 0.023 |
| SB | allin | 1 | 0.00 | +3.00 (<30 matches) | +3.50 | 0.000 |
| BB | fold | 121 | 0.03 | -1.00 [-1.00, -1.00] | +0.00 [+0.00, +0.00] | 0.000 |
| BB | call | 480 | 0.11 | -0.41 [-0.87, +0.08] | +0.59 [+0.08, +1.10] | 0.006 |
| BB | raise | 3631 | 0.86 | +1.96 [+1.80, +2.14] | +2.96 [+2.78, +3.11] | 0.001 |
| BB | allin | 6 | 0.00 | +4.90 (<30 matches) | +5.90 | 0.167 |

### C4 contribution per 100 of ALL hero hands (all depths); decisions with eff<=30
| set | hero hands | first-in decisions | vs-open decisions | re-raise (below all-in) vs open | re-raise per 100 hero hands | re-raise total net BB per 100 | re-raise gain vs folding BB per 100 | all vs-open total net per 100 | all first-in total net per 100 |
|---|---|---|---|---|---|---|---|---|---|
| bust_ghost | 48224 | 1073 | 686 | 481 | 1.00 | +1.94 | +2.85 | +1.67 | +1.51 |
| bust_house | 55971 | 1058 | 1141 | 903 | 1.61 | +3.15 | +4.63 | +3.06 | +0.93 |
| rec2_ghost | 96255 | 2146 | 1262 | 850 | 0.88 | +1.81 | +2.62 | +1.64 | +1.48 |
| rec2_house | 112419 | 2426 | 2390 | 1891 | 1.68 | +3.24 | +4.79 | +3.00 | +1.10 |
| pooled | 312869 | 6703 | 5479 | 4125 | 1.32 | +2.58 | +3.80 | +2.39 | +1.25 |

Reading C. First-in from non-blind seats: hero opens 37 to 81% against a solved 12 to 27%; SB 84 to 98%. Facing an open: hero re-raises below all-in 46 to 94% (all-in 0 to 2%; solver all-in 5 to 9%). It folds 41% from non-blind seats at 20 BB or less but 6% at 20 to 30 BB, 3 to 21% from SB and 2 to 4% from BB; the solver folds 90% (non-blind) and 67 to 72% (SB). So the probe's finding is real play. Results: re-raise +1.96 BB per decision, call -0.52, fold -0.62 (re-raise +2.88 over folding; hero busts in 0.4% of re-raise hands). Cost: re-raises are 1.32 per 100 hero hands and add +2.6 BB per 100 (+3.8 over folding; ghost sets +1.8 to +1.9, house +3.2). No cost shows in these pools. The probe's risk needs an opponent that 4-bets or calls wide; none here does, and there is no counterfactual.

## D. Weakest phases (rate per hero hand in the cell; contribution per 100 of all hero hands)
| rank | phase | evidence (B tables) | size |
|---|---|---|---|
| 1 | Six-handed at about 100 BB | lowest cell in `bust_house` +54.9 [+36.0, +74.0], `rec2_house` +65.7, `rc2_field` +77.1 [+47.0, +106.9], `v5_20bb` +29.0 [+18.5, +38.9]; 14 to 22% of hands | 33 to 58 BB per 100 below the best phase |
| 2 | Heads-up against ghosts | `bust_ghost` +53.8 [+30.0, +80.9], `rec2_ghost` +53.5 [+38.6, +69.4], against +62 to +84 at 3 to 6 players; contribution +8.1 to +8.6 against +13 to +17; 15 to 16% of hands. House sets do not repeat it (+58.0, +80.1). | 6 to 9 BB per 100 of all hands |
| 3 | Hero stack 40 to 100 BB (down on the start) | +54.6 to +60.5 in the four ghost and house sets against +66.8 to +102.9 above 100 BB; 10 to 11% of hands; contribution +5.8 to +6.3. Not in `rc2_*` (+100.7, +78.5). Effective 10 BB or less: +13.5 [-22.6, +50.8] `rc2_strong`, +22.8 [+16.9, +28.5] `v5_20bb` | thin cells; none negative |
The hypothesis that our bot is weakest short-handed is not supported in the bench: rates at 2 to 3 players are similar to 4 to 5 except heads-up against ghosts, and below 20 BB they are positive. Limits: the real field differs from the bench field; real matches are heads-up for 44% of hands against 15 to 21% in the bench; bench cells under 20 BB hold 1 to 3% of hands, so the depth where real matches end is thinly measured.
