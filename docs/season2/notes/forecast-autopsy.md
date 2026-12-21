# Forecast autopsy: where ev3g loses chips and why it busts

Source: stored records only, no new matches. Fields: `fp2` (develop field, seeds 101-124, 144 matches per arm) and `fp4` (tough table, seeds 301-324, 144 matches). Arms: ev3g and base (ev2g). One script, `results/experiments/forecast/autopsy/autopsy.py`, writes `out_q1.md` to `out_q5.md` in the same folder (`nice -n 19 .venv/bin/python results/experiments/forecast/autopsy/autopsy.py`, 3 seconds). Hero plays about 0.53 hands per scheduled hand (it is dead after a bust), so "per 100 hero hands" figures are about 1.9 times the "per 100 scheduled hands" ones.

**What the records cannot give.** They hold each bot's net per hand, plus one host-side probe row per rung decision (hand number, our action, the opponent's answer, `saw_flop`, hero net). There are no cards, boards, action logs, streets or per-decision equity (`dbg` holds counters only). So: no pairwise chip ledger, no pre-flop/flop split for hands with no probe row, and no street, action-type, "facing" or equity columns in Q3. They were not guessed.

## Findings, in order of chips

**1. Our opens get re-raised and we fold (Q2, `out_q2.md`).** Re-raised opens: 6.9 (fp2) and 8.7 (fp4) per 100 hero hands. Hero folds 83% / 82% of them at -2.2 BB each: -12.5 / -15.5 BB per 100 hero hands. The re-raise-back rung (`ev4`) wins +5.8 / +10.6 of it back. Net of re-raised opens: -4.8 / -4.1 per 100 hero hands. Worst opponent: t06_equity (3.4 per 100 in fp4, fold costs -6.1).

**2. t06_equity is the biggest net sink (Q1, `out_q1.md`).** Hero loses -21.8 BB/100 together in fp2 and -13.7 in fp4 (-2.2 / -2.1 per 100 scheduled hands; the interval spans zero in fp2). The loss is in pots that ended before the flop (-42 / -48) and in small pots under 20 BB (-67): t06 raises 248 of 249 steals and 3-bets our opens often (its design note says it ignores re-raises, so it does not fear ours). ev2g lost -44 to t06 in fp4, so the re-raise-back rung recovered about 30 BB/100.

**3. t01_theory, flop pots (Q1).** -3.5 (fp2) / -2.4 (fp4) together, -0.9 / -0.8 scheduled. Flop pots -10 / -11, pre-flop +8. It calls our 3-bets (313 of 538 re-raise firings, -4.0 BB each) and wins at showdown. Only these two are net sinks; t03_rebuild is level (+0.4 / -0.1). Positive sources: t12, t09, t08, t11, in that order of reliability.

**Pot-size view.** Against every opponent hero loses 9-35 BB/100 in pots of 20 BB or more and wins it back in the big wins (+20 to +75). Stack size, not opponent, drives the result (Q5).

## Q2 rung summary (ev3g; fires per 100 hero hands; mean net BB per firing)
| rung | field | fires | all fold / opener folds | called | raised | total BB/100 hero hands |
|---|---|---|---|---|---|---|
| re-raise (3-bet) | fp2 | 10.6 | 57%: +2.4 | 32%: -2.0 | 10%: -4.2 | +3.35 |
| | fp4 | 11.6 | 61%: +2.3 | 29%: -3.5 | 11%: -4.0 | -0.68 |
| steal | fp2 | 16.6 | 57%: +1.2 | 24%: 0.0 | 19%: -1.5 | +6.43 |
| | fp4 | 11.6 | 39%: +1.1 | 34%: +0.5 | 27%: -1.4 | +2.29 |
| re-raise back | fp2 | 0.80 | 34%: +8.5 | 55%: +1.4 | 11%: -13.0 | +1.77 |
| | fp4 | 1.07 | 38%: +8.4 | 53%: +4.9 | 9%: -13.8 | +4.88 |

By opponent: the 3-bet rung makes its money against t09_pressure (4.2-5.8 per 100, +7.5 BB/100, folds 87%) and loses against t01 (-2.4 to -3.3) and t06 (-3.3 in fp4). Steals are positive only when everyone folds (+11 BB/100 in fp2); every answered steal loses against t06 (-1.4 to -2.3), t09 (fp2 -1.7) and t01. Full tables: `out_q2.md`.

## Q3 busts (bust hand = hand that took the stack; `out_q3.md`)
Hero busts in 90 of 144 (fp2) and 99 of 144 (fp4); 115 / 94 more hands cost at least half a stack without a bust.
| bust hand | fp2 | fp4 |
|---|---|---|
| rung fired in the hand (fp2: re-raise 17, back 4, steal 3; fp4: 22, 4, 4 plus 3 back+steal) | 27% | 30% |
| rung row present, not fired, flop seen | 43% | 43% |
| no probe row | 30% | 26% |
| hero start stack, BB: <=10 / 10-20 / 20-40 / 40-100 / >100 | 31 / 8 / 12 / 28 / 21% | 35 / 8 / 10 / 34 / 12% |
| bust in hands 0-149 | 73% | 68% |
| winner: largest two | t06 19%, t01 17% | t01 25%, t08 22% |

In every bust hand with a fired rung the flop was seen and the opponent had called (16 of 17 re-raise firings in fp2). Pre-flop re-raises by our rungs are the pot at stake in about a quarter of busts. Street, action, and both equities: not available (see above). Prior bust-autopsy classes (`bust-autopsy-ev3g.md`) came from a different, softer field and cannot be mapped onto these records.

## Q4 survive or bust (`out_q4.md`)
| | fp2 ev3g | fp2 base | fp4 ev3g | fp4 base |
|---|---|---|---|---|
| bust rate | 62% | 61% | 69% | 72% |
| mean final stack when surviving | 421 BB | 412 BB | 374 BB | 323 BB |
| largest stack at end | 31% | 31% | 23% | 16% |
| survivors who are largest | 83% | 80% | 73% | 56% |
| matches ending before hand 400 | 47 | 55 | 54 | 50 |
| score, BB/100 scheduled | +14.4 | +15.1 | +4.2 | -2.0 |

Rival bust rates, fp2 ev3g: t01 49%, t11 60%, t12 74%, t08 78%, t06 79%, t09 80%, t05 82%, t03 57%. Players left at the end: 1 in 49 matches, 2 in 68, 3 in 23, 4 in 4 (fp2). Hero's result is a snowball: it either takes the table or is the first to go.

## Q5 phase (ev3g; `out_q5.md`; net BB/100 own hands, seed-bootstrap interval)
| players dealt | share fp2 | BB/100 fp2 | share fp4 | BB/100 fp4 |
|---|---|---|---|---|
| 6 | 17% | +7.9 [-20.8, +33.3] | 13% | -10.5 |
| 5 | 19% | -10.3 | 17% | -7.8 |
| 4 | 22% | +41.1 | 22% | -3.8 |
| 3 | 24% | +33.8 | 26% | +12.1 |
| 2 | 17% | +61.9 | 21% | +41.4 |

| hero stack, BB | share fp2 | BB/100 fp2 | share fp4 | BB/100 fp4 |
|---|---|---|---|---|
| <=10 | 1.6% | -19.3 | 1.3% | -52.9 |
| 10-20 | 1.7% | -11.4 | 1.2% | -28.0 |
| 20-40 | 4.5% | +4.5 | 3.8% | -16.5 |
| 40-100 | 23.4% | +2.6 | 28.1% | -19.1 |
| 100-200 | 26.6% | +13.2 | 28.0% | +17.2 |
| >200 | 42.1% | +55.8 [+40.6, +73.8] | 37.6% | +28.0 |

Headline: stacks over 200 BB (42% of hero hands in fp2) give +12.4 of the +14.4 BB/100 scheduled; at 100 BB or less the bot earns about nothing in fp2 and loses 16-53 BB/100 in fp4. Six- and five-handed play is flat to negative; the money is made 4-handed and fewer.

## Caveats
Pairwise flow is an attribution (each hand's hero net split over opponents with the opposite sign; 54-73% of chips had a single counterparty). Pot-class columns cover only hands with a probe row (about three quarters of hero hands with a nonzero result). Intervals are bootstrap over seeds; many cells include zero.

## F1. What a stack is worth (`f1_value.py`, `out_f1.md`)
V = mean final stack in BB given hand band x stack band, first entry per match (per seat for rivals), 400 bootstrap resamples of matches, cells under 15 matches blank. Full V tables (also split by players left 6-5 / 4 / 3-2) are in `out_f1.md`. Hero pooled V, hand 0-49: 25-60 BB stack 51, 90-110 BB 137, 160-250 BB 222, 250-400 BB 398; at hand 100-149: 38, 115, 299, 384. e* = V(s)/V(2s), all-in for the whole stack against a cover; stack bands stand in for s (25-60 for 50, 90-110 for 100).

| e*, s=50 / s=100 | hands 0-49 | 50-99 | 100-149 |
|---|---|---|---|
| hero ev3g, fp2+fp4 | .37 [.19,.57] / .62 [.52,.76] | .39 [.20,.59] / .45 [.32,.62] | .33 [.14,.52] / .39 [.23,.55] |
| hero fp2 / fp4 | .23 / .58 ; .58 / .70 | .36 / .47 ; .42 / .43 | .23 / .36 ; .43 / .44 |
| rival seats pooled | .47 [.33,.61] / .49 [.45,.53] | .48 / .48 [.40,.57] | .42 / .49 [.40,.60] |
| t01_theory | .67 [.39,.93] / .54 [.44,.69] | .66 [.44,.93] / .62 [.43,.85] | .41 [.22,.71] / .53 [.35,.72] |
| hero ev2g | .36 / .59 | .28 / .46 | .27 / .37 |
| hero ev3g, real TOUGH table | .69 [.41,.96] / .74 [.66,.82] | .99 [.61,1.35] / .62 [.45,.82] | .60 [.25,1.02] / .58 [.36,.81] |

Lose half vs double, hero pooled: s=100 .50 [.38,.66], .33 [.20,.52], .30 [.15,.47]; s=50 .36 [.18,.57], .25 [-.01,.46], .12 [-.33,.39]. Rivals pooled s=100: .33 in all three bands. Real TOUGH table: s=50 cells too thin.

On the forecast fields a stack is convex for the hero (V doubles more than doubles) except 100 BB in the first 50 hands, so coin flips are welcome from hand 50 on; on the real tough table e* sits at 0.6-0.7, the opposite advice. V is observational: low-stack cells include the weaker spots that led there.

P(hero ends largest), by hero stack at hand start (ev3g fp2+fp4, 288 matches; busted = 0%):
| stack BB | hand 50 | hand 100 | hand 150 |
|---|---|---|---|
| <=25 / 25-60 | 10% (2/20) / 5% (2/38) | 5% (2/38, 25-60) | |
| 60-90 | 21% (10/47) | 15% (4/27) | |
| 110-160 | 38% (20/52) | 51% (19/37) | 40% (8/20) |
| 160-250 | 58% (23/40) | 65% (24/37) | 67% (22/33) |
| 250-400 | 70% (14/20) | 68% (19/28) | 77% (27/35) |

## F2. The re-raised-open leak (`f2_opens.py`, `out_f2.md`)
Fold cost of re-raised opens, pooled, per 100 hero hands: steal-rung opens -5.7 (2.7 re-raised), other opens -8.3 (5.1 re-raised); every first-in open is covered. Largest re-raiser: t06 (steal -1.4, other -3.5, together 61% of cost with t09 and t01 next at -1.2 / -1.0 steal, -1.0 other). t06 answers 98% of our steals and 89% of other opens with a raise; the rest of the field folds 53-96% and raises 2-17% (t03 calls 42-51%). The hero's net over all responses to t06's re-raises of other opens is +0.46 BB/100 (fold cost offset by continuing hands), -1.12 for steals. Per-opponent counts and nets are in `out_f2.md`.

What-if (drop an open if P(all fold)G + P(called)C + P(raised)Rz < 0; G +1.18, C +0.60, Rz -0.59 BB pooled, in sample; per-opponent rates from the match so far, weight-2 shrink to the field rate):
| field | dropped /100 hero hands | change BB/100 hero hands (steal / other) |
|---|---|---|
| fp2 | 3.3 (10% of opens) | +1.71 (+0.89 / +0.82) |
| fp4 | 4.5 (15%) | -0.99 (+2.01 / -3.00) |
| pooled | 3.9 (12%) | +0.54 (+1.53 / -0.99) |

This ignores what the dropped hands would have done later in the match (stacks, bust risk, information). Only the steal-open part has the same sign in both fields.
