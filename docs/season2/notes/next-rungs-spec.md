# Next rungs: squeeze and first bet after the flop

Source: Batch C records (TOUGH = `develop_strong`, seeds 1-12, 72 matches per probe, `results/runs/rc_c_<probe>_develop_strong`); no new matches. Scripts `tools/bench_analysis/nr_*.py`; full tables `results/experiments/next_rungs/part1.md, part1b.md, part2.md`. **Outcome** = opponents' replies in the same betting round (`atlas.resp`, `bench/atlascollect.py:summarize`); **net** = hero's whole-hand chips; **delta** = net minus the base arm's net in the same (seed, rotation, hand); hands before a match's first firing equal base in 72 of 72 matches. "Per 100" = chips per nominal hand (72 x 400), the benchmark's BB/100.

## 1. Where the probes earn
| probe | attempts, per 100 alive hero hands | fold / called / raised % | mean net: fold / called / raised | whole-hand net per 100 | paired delta, firing hands [95%] | benchmark diff |
|---|---|---|---|---|---|---|
| squeeze | 1,144, 5.46 | 66 / 25 / 9 | +633 / -163 / -1,098 | +11.2 | +11.3 [+6.6, +17.8] | +21.4 [+9.3, +35.5] |
| stab | 1,093, 4.88 | 66 / 31 / 0.3 | +398 / +23 / +3,022 (3 rows) | +10.7 | +7.9 [+5.6, +10.0] | +11.9 [+6.7, +17.3] |
| value_big | 1,198, 5.92 | 60 / 31 / 6 | +556 / +2,854 / +763 | +53.9 | +20.4 [+8.0, +34.0] | +5.6 [-4.4, +15.4] |
| float | 678, 3.10 | call; 64% no reply | | +7.3 | +3.5 [-0.3, +7.4] | +4.1 |
| cbet_big | 1,081, 5.28 | 65 / 34 / 1 | +320 / +61 / -352 | +8.5 | +2.4 [-0.7, +6.1] | +4.0 |
| cbet_small | 1,104, 5.27 | 52 / 46 / 1 | +319 / +160 / +287 | +9.0 | +3.6 [-0.2, +7.3] | +2.3 |

**Accounting** (`nr_part1b.py`, `nr_rest.py`). Firing hands explain 53% of the squeeze benchmark and 66% of stab. The rest (squeeze +10.2 [-0.7, +22.2]) sits in the 19 matches where base busts and the probe survives (+15.5 per 100 there). **value_big does not add up**: rest -14.8 [-22.7, -6.4], still -10.5 where nobody busts; cause unknown. 64% of squeezes replace a base call, 29% a fold, 7% a raise (delta per attempt +184 / +477 / +418). 70% of stabs replace a check (+164), 30% another bet size (+307).

**Per opponent.** Squeeze, by the opener: fold / called / raised, delta per attempt: gunslinger 62/26/13, +493; q1 66/25/9, +363; dutch 76/22/2, +438; v16_ship 62/28/11, +185; v16_sqC 71/22/7, +206. All five pay about 2 per 100.

| condition | squeeze: delta per attempt (per 100), all-fold | stab |
|---|---|---|
| opponents in | 2: +396 (8.97), 72%; 3: +262 (2.82), 63%; 4: +105 (0.56), 53%; 5: -1,084 (n=29), 38% | 1: +233 (6.65), 73%; 2: +194 (1.38), 51%; 3: -66, 37% |
| street | preflop | flop +173 (6.10); turn +638 (1.75, n=79) |
| position (6 alive only: 36% of squeeze rows) | BB +493 (3.78); BTN +84; SB 0; CO -679 (n=20) | BTN +340 (1.51); rest small n |
| size | 4.0 x open in 1,139 of 1,144 | 0.5 pot in 1,089 of 1,093 |
| hundred-hand band, all-fold % | 60 / 70 / 72 / 75 (fires 8.1, 6.1, 4.1, 2.3) | 66 / 65 / 62 / 75 (fires 4.8, 5.5, 4.7, 4.4) |

No fold-rate decay as the habit repeats; the squeeze trends track busts.

**Learning speed** (360 match-opponent pairs, zeros kept). Squeeze attempts per opponent per match as opener: median 1, p10 0 (40% zero); counting every opponent in the squeezed pot: median 6, p10 1. Stab, opponent in pot: median 1, p10 0, 31% zero. Opponents differ (squeeze reply fold 80% gunslinger to 96% q1, chi-square 63.9; stab 58% to 82%, chi-square 56.3, 4 df). Per-opponent learning matters most for stab. **Product of folds** for the squeeze: predicted all-fold 0.670, realised 0.663; by opponents 2/3/4: 0.719/0.639/0.558 vs 0.724/0.626/0.529; lowest-prediction quartile 0.556 vs 0.493. **Opener's fold to squeeze vs rung one's minimum re-raise** (`diag_rr_develop_strong.json`): gunslinger 78 vs 59, dutch 93 vs 67, q1 92 vs 95, v16_ship 81 vs 89, v16_sqC 85 vs 88.

## 2. What the model measures today (`s9/obs.py`)
Keys: `pf_first_b*`, `pf_vs_raise_*` (176-179), `pf_own_vs_rr1|reg` (opener answers a re-raise, 180-182), `pf_vs_multi_notown|reg` (anyone else facing 2+ raises, 183-184), `sz_*`, `cbet_/probe_` (bet frequency, 196-197), `fb_<flop|late>_p0..2|hu/mw` (answer to a bet by bet/pot bucket, 203-204), `rrbet_`, `crash`. Counts: 30 real season-1 matches of 350-449 hands, 93 match-bot pairs, per 400 hands (`nr_part2.py`; runs store no action logs, and the container debug counters give only family totals including hero and ev2's own provoked answers, so they cannot be used).
| need | key today | per opponent per match: median / mean / p10 | missing |
|---|---|---|---|
| squeeze: opener's fold | `pf_own_vs_rr1` (`keymap.py:44-49`) | 4 / 6.4 / 0; with callers in pot 0.6 mean | caller flag; size split |
| squeeze: callers' and cold players' fold | `pf_vs_multi_notown` | 2.9 / 4.1 / 0; caller-only 0.5 | callers vs cold players; a `squeeze_answer_keys` in keymap |
| stab: checker's fold to a closing bet | `fb_flop_p1|hu` | 8 / 11.3 / 0; stab geometry only 2 / 5.2 / 0 | "checked first", "bettor not aggressor" |
| c-bet: fold to the aggressor | `fb_flop_*|hu` | 15 / 19.5 / 1; c-bet geometry 3 / 7.2 / 0 | aggressor flag |

## 3a. Squeeze rung (`ev_squeeze`)
**Trigger**: preflop, exactly one raise, at least one flat call, hero owes chips, base FOLD or CALL (base raise untouched), opener not all-in, steal's 3 BB guard. Geometry is disjoint from rung one (`keymap.py:30` rejects any call).
**Fold probability**: `Q = q_opener x product of q_i` over callers and players still to act; `q = (folds + m*c)/(n + c)` (`live.py:271-294`, as `ev_engine.py:21`); opener from `pf_own_vs_rr1` (m 0.66-0.73), others from `pf_vs_multi_notown` (m 0.90); c about 2.5 and 5.
**Size**: 4 x the open (the only size recorded; the key pools sizes, see the 26-point gap above).
**Value**: `E = Q*V_fold + (1-Q)*V_cont`; fire iff `E > 0` (base FOLD) or `E > V_call` (base CALL), as `ev_engine.py:247`. V_cont = mean delta of squeezes that did not all-fold, by hero equity bin and opponents in; records: V_fold +592, V_cont -321, break-even Q 0.35 against 0.66 observed; V_cont +284 above 0.65 equity, -706 at 0.35-0.5. Leave-one-seed-out replay of this gate (q from the hero's own attempts only): fires on 92-97%, +10.6 to +10.9 [+6.6, +16.7] per 100 vs fire-all +11.3. On TOUGH nothing is filtered; the gate is for other tables.
**Firings**: 4.3 to 5.1 per 100 hero hands on TOUGH (5.09 without base raises; 4.27 with at most three opponents); about 1.6 on the house tables.
**Gain on TOUGH**: +5 to +15 BB/100 over ev2, centre +10. Firing-hand delta is +11.3 [+6.6, +17.8]; the other +10 is survival, which ev2 already takes (bust .36 vs .49). Assumes replies stay as measured and the gated rule pays about what fire-all pays.
**Cheapest kill**: paired ev2+squeeze vs ev2 on reference_bots and house loose/aggressive tables, 6 seeds; kill if any lower bound is below -3.
**Likely losses**: loose and aggressive house tables (crude: -1.3 pooled, re-raised 21% at -977, called 19% at -620); never-folding reference bots (+0.6, so the gate must stay silent); copies of our own build (reply to a 4x re-raise unmeasured); 4+ opponents; BTN and CO; ghosts of last season's field (no data).

## 3b. First bet after the flop (`ev_bet1`)
**One rule covers stab and c-bet in form, not in value tables.** Base = check subset, heads-up: stab 573 rows, all-fold 72%, V_fold +320, V_cont -76, break-even q 0.19, +4.19 per 100; cbet_big 191, 70%, +238 / -492, q 0.67, +0.11; cbet_small 170, 55%, +238 / -251, q 0.51, +0.10. The c-bet at base-check spots is worth about zero; the stab (hero closes after a check-through) earns. V_cont depends on strength (stab, all opponents: -325 below 0.35 equity, +262 above 0.65).
**Trigger**: flop (turn adds 40 HU rows, +1.07, same rule), nobody has bet, base would check, **one opponent left**, hero not last aggressor. Two opponents: hold (+0.37 per 100, all-fold 50%); three or more: negative.
**Size**: 0.5 pot (1,089 of 1,093 stab rows). No within-spot size comparison exists (c-bets were 1/3 and 2/3 pot), so size is unsupported.
**q**: checker's fold to a bet, prior `fb_flop_p1|hu` (m 0.557, c 4.4), shrunk per opponent. **Needs a new key** `fbc_flop|hu` ("answered a bet after checking this street"), split by whether the bettor was the aggressor; the pooled key blends 0.19 and 0.67 break-evens. **V_cont offline**: mean delta of non-all-fold bets by (spot kind, equity bin) from `attempts_stab.csv`, `attempts_cbet_*.csv` joined with `resp`; equity from eval7 on hole + board (`nr_part1b.py`).
**Firings**: 2.6 per 100 hero hands (HU, base check; stab geometry 2.4 on the flop); up to 0.9 more where the c-bet cell passes.
**Gain on TOUGH**: +2 to +5 BB/100, centre +3.5. The crude +11.9 is not available: 30% of crude stabs replace a base bet (+3.5 of 7.9), the rest is survival (+4.1 [-0.7, +9.0]). Replay of the gate on stab rows: keeps 95%, +4.6 [+3.4, +6.0].
**Cheapest kill**: paired ev2+bet1 vs ev2 on reference_bots, 6 seeds; kill if the lower bound is below -2.
**Likely losses**: never-folding tables (reference bots: crude stab +0.8, cbet_big +1.7); calling stations (cbet_small reply fold 48% q1, 54% dutch); multiway; house tables pooled (crude stab +1.6, cbet_big -1.4, `probe-atlas.md`).

Position is known only at 6 alive (`hand_num % 6` dealer, `bench/decks.py:66`).
