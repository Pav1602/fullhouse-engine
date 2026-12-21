# Survival-value call rule: offline pricing

Verdict: **do not build; low priority at best.** Version (a), ev2, house, increment over the chips-only rule: **+1.17 BB per 100 hero hands dealt [0.45, 2.11]** (+0.95 per 100 nominal hands [0.37, 1.68]). Under the 2 bar; "low priority" per hands dealt, "not worth building" per nominal hands. The large figure versus what the bot did (+7.8 [5.6, 10.2]) is not survival value (section 3). Version (c) keeps 0 of (a). Offline pricing only: no bot applying the rule was run.

## Setup
Develop house tables (5) pooled, and `reference_bots`. Hero arms `base_flags_off`, `ev2`. Re-runs: seeds 21-30, 6 rotations, 400 hands, subprocess, 3 workers under `nice -n 10`, **720 matches, 0 failures, all reproducing the stored per-hand nets of every bot exactly** (the stored ev2 arm used `ev2_debug`; re-runs used `bots/variants/ev2`). Hero requests, replies and events are logged; cards come from `bench/decks.py`. Replaying the logged requests through the real bundle with the shim seeding reproduced **708 of 708** recorded replies, so the bot's own `eq` at the decision site (not otherwise logged) is captured faithfully. No validate or sealed scenario touched.

## 1. Continuation value F(h), chips [95% CI, bootstrap over table-seed clusters]
F(h) = mean of hero net over hands h+1..end, over matches where the hero has chips after hand h and the match is still running. Stored matches deduped by key (base 1,440 = 6 tables x 40 seeds x 6 rotations; ev2 720 = seeds 21-40); the 720 re-runs are a subset.

| arm, tables | h=1 | 50 | 100 | 150 | 200 | 250 | 300 | 350 |
|---|---|---|---|---|---|---|---|---|
| base, house | 3975 [2801, 5066] | 4373 [3279, 5538] | 4520 [3460, 5662] | 3619 [2474, 4758] | 3529 [2509, 4525] | 3055 [2122, 3993] | 2143 [1328, 2952] | 1221 [677, 1762] |
| ev2, house | 28873 [27052, 30477] | 27584 [25997, 29143] | 24740 [23475, 25995] | 20317 [19060, 21478] | 15757 [14654, 16911] | 11802 [10869, 12782] | 8325 [7609, 9082] | 4292 [3714, 4898] |
| base, reference | 5746 [3680, 7705] | 6074 [4517, 7638] | 6205 [5239, 7151] | 5644 [4922, 6377] | 4614 [4262, 4976] | 3504 [3152, 3867] | 2327 [2066, 2622] | 1180 [1033, 1332] |
| ev2, reference | 19492 [14601, 24741] | 23641 [20122, 27171] | 23395 [20936, 25677] | 20414 [18539, 22110] | 15533 [13926, 16899] | 10884 [10042, 11698] | 6346 [5752, 7020] | 2807 [2371, 3271] |

By players left (point values; n = hero-alive matches; full set in `F.json`): ev2 house at h=250: 6-5 players 13,828 (n58), 4-3 12,656 (n308), 2 8,178 (n105); base house 2,605 / 2,637 / 4,510. Reference splits are thin (ev2 at 4-3 players n=5-10; no 2-player cell).

## 2. Qualifying decisions
Rule: hero CALL or FOLD facing a bet, the call closing the betting round, and S - c < 25% of hand-start stack. Terminal = river, or hero all-in after the call, or every live opponent all-in; p is exact vs the actual live cards (enumeration if 2 or fewer cards to come, else 20,000 boards; 379 exact, 198 sampled). Non-terminal spots (flop/turn with chips behind) are counted and excluded.

| arm, tables | hero hands dealt | qualifying calls / folds | calls per 100 hands dealt | priced (terminal) | excluded non-terminal |
|---|---|---|---|---|---|
| base, house | 77,269 | 133 / 189 | 0.17 | 256 | 66 |
| ev2, house | 98,015 | 90 / 52 | 0.09 | 128 | 14 |
| base, reference | 15,532 | 20 / 98 | 0.13 | 93 | 25 |
| ev2, reference | 18,021 | 28 / 98 | 0.16 | 100 | 26 |

Per-decision rows (stack, cost, pot, p, bot's `eq`, realised share): `decisions.jsonl`.

## 3. Pricing (BB per 100 hero hands dealt [95% CI over table-seed clusters]; value = expected W of the survival choice minus the comparator's, valued at true p)
| arm, tables, version | calls removed / added vs actual | mean true p in removed | vs actual | vs chips-only rule | vs chips rule shifted by the mean premium (control) |
|---|---|---|---|---|---|
| ev2 house (a) true p, group F | 58 / 5 | 0.12 | 7.81 [5.62, 10.24] | **1.17 [0.45, 2.11]** | 0.63 [0.21, 1.21] |
| ev2 house (b) bot's `eq` (114 priced) | 21 / 6 | 0.25 | 3.89 [1.75, 6.29] | 5.99 [3.63, 8.75] | 1.86 [-0.11, 4.15] |
| ev2 house (c) own-results F | 49 / 12 | 0.03 | 3.23 [2.36, 4.16] | 0.00 [0, 0] | 0.00 |
| base house (a) | 69 / 25 | 0.06 | 7.08 [5.38, 9.19] | 1.35 [0.81, 2.05] | 0.59 [0.31, 0.90] |
| base house (b) | 17 / 7 | 0.32 | 0.39 [-0.32, 1.04] | 1.27 [0.72, 1.93] | 0.07 [-0.65, 0.74] |
| ev2 reference (a) (100 decisions) | 8 / 16 | 0.66 | 9.29 [4.12, 16.51] | 20.4 [5.8, 42.9] | 3.50 [1.28, 6.32] |
| ev2 reference (b) (40 priced) | 14 / 0 | 0.79 | -0.21 [-3.00, 3.95] | -1.78 [-6.98, 4.32] | 1.40 [-0.22, 3.03] |

Reading. (1) "Versus actual" is mostly not survival: 49 of the 58 calls (a) removes in ev2 house have mean true p near 0.1, and the chips-only rule with true p removes them too. That is hindsight on the opponent's cards (the autopsy's "called too light" class); a live bot lacks it. Survival-only removals: **9 of 88 terminal calls (10%), mean true p 0.60**; in hindsight they were worth +360 BB in total, so the rule folds winners. (2) (b): the bot's `eq` overstates equity here (removed calls carry true p 0.25), so any extra caution pays; a flat threshold shift of the same mean size (+0.22) earns most of it (control 1.86, interval includes 0). (b) shows no survival value either. (3) (c): F_hat (own net so far x hands left, floored at 0) is 0 unless the hero is ahead; at these spots it mostly is not (hand-start stack above 10,000 in 55% of ev2 house decisions, 5% in ev2 reference), mean premium 0.03, and (c) differs from the chips rule in 0 (house) and 1 (reference) decisions. It keeps 0% of (a)'s increment; the bar does not require it because (a) is not "build". (4) Reference rows: 100 or fewer decisions, 60 matches; the +20.4 is wide and rests on 59 spots; do not use it.

## 4. Equity needed to call off a full 100 BB stack when covered
p* = (S+F)/(S+P+F), S = c = 10,000, P = 10,000 (heads-up, no dead money), F from section 1 (all players-left pooled). Chips-only: 0.500.
| arm, tables | h=50 | 150 | 250 | 350 |
|---|---|---|---|---|
| base, house | 0.590 | 0.577 | 0.566 | 0.529 |
| ev2, house | 0.790 | 0.752 | 0.686 | 0.588 |
| base, reference | 0.616 | 0.610 | 0.575 | 0.528 |
| ev2, reference | 0.771 | 0.753 | 0.676 | 0.562 |

For ev2 the premium is 25-29 points before hand 150, because F is about 20,000-28,000 chips and does not depend on the stack (as instructed).

## Caveats
Terminal-only pricing (excluded: 66 base house, 14 ev2 house). Side pots approximated by P_eff. Equity vs actual cards, not ranges. Few decisions (128 priced, ev2 house); 50 table-seed clusters.

## Commands (from season2-handoff)
```
.venv/bin/python experiments/survival/fcurve.py                      # section 1, F.json
nice -n 10 .venv/bin/python experiments/survival/run_logged.py 21 30 3 # 720 logged matches -> results/experiments/survival/raw
.venv/bin/python experiments/survival/repro_check.py                 # 720 of 720 identical
nice -n 10 .venv/bin/python experiments/survival/decisions.py 3      # decisions.jsonl, matches.jsonl (equity, replay)
.venv/bin/python experiments/survival/price.py                       # pricing.json
```
