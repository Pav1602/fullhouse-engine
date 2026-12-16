# Scouting rehearsal: do habits carry over, and what is day-one knowledge worth?

Analysis only; no new matches, no bot code. Code `tools/ghostfield/stability.py` (Parts 0-1) and `tools/ghostfield/bands.py` (Part 2), raw output `results/experiments/scouting/{stability,bands}.json`, one process each.

## Part 0: inventory (110 real matches, 52,383 clean hands)
The logs divide by the `tournament` field and date. Stage hands are clean hands.

| stage | matches | hands | bots (>= 300 hands) | dates | FIT / TEST matches |
|---|---|---|---|---|---|
| Q1: 12 `INTERNAL-*` tournaments (our Q1 logs) | 71 | 35,402 | 197 (122) | 1-2 Jun 2026 | 50 / 21 |
| Day 1 (`Fullhouse 2026 - Day 1`) | 5 | 947 | 11 (2) | 3 Jun | 2 / 3 |
| Qualifier II (public repos of other entrants) | 34 | 16,034 | 102 (41) | 3-4 Jun | 25 / 9 |

Bots with >= 300 hands in an earlier and in a later stage: **8** (Q1 and Q2: 7; Q1 and Day 1: 2; Day 1 and Q2: 1; 8 counting Q1 against Day 1 plus Q2). Stage overlap is too small to be the main test. The FIT/TEST split is by match at random (seed 20261215), so the 131 FIT and 27 TEST ghosts were fitted on matches from all three stages (77 FIT matches: 50 Q1, 25 Q2, 2 Day 1). I therefore split **each bot's own matches in time**: ordered by completion time, cut nearest to half its hands, both sides at least 300 hands: **59 bots**. Stage split (Q1 against Day 1 + Q2): 8 bots, shown as a check.

## Part 1: stability
Fit: `build_profiles.count_all` and `shrink` unchanged (prior weight 5 to the field; field built as in `build`, from all 110 matches). Measures are the profile frequencies of the `s9.obs` keys, aggregated with fixed weights (field decision counts): `open` = raise share of `pf_first_b*`; `fold_rr` = fold share of `pf_own_vs_rr1`; `rr_vs_open` = raise share of `pf_vs_raise_*`; `fold_multi` = fold share of `pf_vs_multi_notown` (no separate "re-raise-back" key: `pf_own_vs_rr2` is merged into rr1, `s9/obs.py:81`); `fold_steal` = fold share of `pf_vs_raise_bl_late`. Noise floor: from each bot's larger side, two disjoint random subsets of hands with the sizes of its early and late sides (scaled by t <= 1 when the side is too small), 100 draws.

| measure (59 bots) | corr early-late | noise corr [5, 95%] | mean abs change | noise | population mean early to late |
|---|---|---|---|---|---|
| fold_rr (re-raise rung) | 0.70 | 0.65 [0.55, 0.74] | 0.060 | 0.049 | 0.657 to 0.679 |
| fold_steal (steal rung) | 0.75 | 0.95 [0.93, 0.97] | 0.078 | 0.038 | 0.727 to 0.726 |
| rr_vs_open (counter-risk) | 0.56 | 0.59 [0.47, 0.68] | 0.016 | 0.016 | 0.049 to 0.053 |
| open | 0.90 | 0.98 [0.97, 0.98] | 0.040 | 0.024 | 0.203 to 0.195 |
| fold_multi | 0.44 | 0.36 [0.20, 0.53] | 0.041 | 0.033 | 0.898 to 0.907 |

Habits carry over about as far as the noise allows for the re-raise measures; the steal fold and the open share drift beyond it (change about twice the noise) with no movement of the population mean.

Identification (late profile against all 59 early profiles; chance: first 1.7%, top five 8.5%):

| distance | own early ranked first | in top five | closer than early population mean | noise-only first / top five |
|---|---|---|---|---|
| 5 measures, standardised | 24% | 47% | 69% | 30% / 58% |
| full profile (all keys, field weights) | 56% | 81% | 86% | 80% / 96% |

**Changed bots.** Rule fixed before computing: a bot is flagged if the standardised distance between its early and late 5-measure vectors exceeds the 95th percentile of its own 100 noise draws. Result: **15 of 59** flagged (3 expected by chance); 14 at the 99th percentile (0.6 expected); median distance 1.54 against a noise median of 1.12. Caveat: the noise draws come from one side, so changes in the tables' composition or in bet sizes, not only bot changes, can flag a bot. Stage split (8 bots): 1 flagged (0.4 expected); correlations 0.73 to 0.93 against noise 0.64 to 0.97; own early profile first for 6 of 8.

## Part 2: ceiling for day-one knowledge
BB/100 per 100 hands dealt to the hero in the band; arm minus `base_flags_off`, same decks, 95% bootstrap over seeds. Gap = band 4 minus band 1; ceiling = gap/4 (400-hand match) or gap/8 (800-hand match), the first hundred hands lifted to the last band's level.

| paired runs | band 1 | band 2 | band 3 | band 4 | gap [95%] | ceiling 400 h | ceiling 800 h |
|---|---|---|---|---|---|---|---|
| `ev2g_debug`, ghost tables, 10 seeds (`shift_*` s0) | +39.5 [25, 55] | +57.9 [48, 67] | +43.7 [31, 55] | +54.6 [29, 80] | +15.1 [-17, +49] | **+3.8 [-4.2, +12.3]** | +1.9 [-2.1, +6.2] |
| `ev2_debug`, ghost tables, 20 seeds | +46.1 [41, 52] | +49.5 [40, 59] | +48.1 [36, 61] | +44.4 [28, 59] | -1.7 [-19, +14] | -0.4 [-4.9, +3.5] | -0.2 [-2.4, +1.8] |
| `ev2`, tough table (`rc_*`, 48 seeds) | +85.7 [72, 99] | +79.5 [60, 99] | +58.3 [39, 77] | +95.0 [69, 122] | +9.3 [-19, +38] | +2.3 [-4.7, +9.5] | +1.2 [-2.4, +4.7] |

The rungs already pay in hands 1-100 (+40 to +86), so a model that starts from population means is not far behind a model that knows the table. Every ceiling interval includes 0; the point estimates run from -0.4 to +3.8 BB/100 over 400 hands.

Busts change the later bands: players alive at the start of bands 1-4 are 6.0, 4.5, 3.4, 2.7 (ghost tables) and 6.0, 4.4, 3.3, 2.3 (tough table); hands dealt to the hero per match in bands 1-4 are 93, 85, 80, 71 (ghost) and 87, 71, 59, 38 (tough); 25% (ghost) and 43% (tough) of the matches end before hand 400. So the late bands are short-handed, and the arm's band-4 level mixes fewer opponents with different hero stacks. "Before the first bust at the table": the first bust comes after about 47 hands on average, so only band 1 has data (47 hands per match, 8 in band 2, 1 in band 3): band 1 before the first bust +40.4 [29, 51] (ghost), +39.7 [32, 47] (ghost, 20 seeds), +65.3 [50, 80] (tough). No ceiling can be read from that table.

Limits: the time split compares a bot's own earlier and later matches, which are against different opponents; 59 bots; ghost-table runs measure the rungs against habit tables that do not adapt.
