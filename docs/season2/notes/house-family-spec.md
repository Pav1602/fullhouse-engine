# House-family spec: the FHR3 heuristic agents

Clone `pool/src/organisers__fullhouse-research-03`; branches main (m) and `origin/research/fhr3b-swiss-baseline` (sw). Tags: H=`src/fhr3/agents/heuristic.py`, F=`agents/features.py`, B=`agents/base.py`, G=`games/base.py`, T=`sw:src/fhr3/tournament/agents.py`, FL=`sw:.../tournament/fields.py`, M=`sw:.../tournament/match.py`. DERIVED = my arithmetic, or my own re-implementation of H/F (scratchpad, not repo code). SIM-HU = that re-implementation, 100 bb, BTN opener vs BB caller, two copies of an archetype, 27k hands each, so results are conditional on that line.

## 1. Provenance
- **Authorship caveat.** Remote `github.com/hdccode/fullhouse-research-03`; all 42 commits are by Henry De Courcy Thompson. It is "FullHouse Research #3", a sample-complexity study (`README.md:1`). The audit names the contest organiser as `uzlez`/"Misha B" (`sw:docs/fhr3b/2026_protocol_audit.md:43`). Nothing I read says the organisers wrote these agents. `sw:docs/variants.md:3-4`: "not declarations of FullHouse 2027 competition modes".
- SHAs: main `3590dfcf`; fhr3-final-analysis `f4935799`; fhr3-formats-estimators `57db6efd`; fhr3-rq6-rq7 `ac3cd5f0`; swiss-baseline `c9337474`. The first three are ancestors of main.
- Agent code is identical on all five: tree `src/fhr3/agents` = `e1fb55d3`, `docs/agents.md` blob `196b1c13`. Swiss adds only `src/fhr3/tournament/` (27 files) within `src/`. `T:1-96` defines `fhr3b_heuristic`: H with heads-up blind roles fixed (T:7-13, 41-45, 51-80), identical for 3+ players (T:53-54). Main has no `tournament/`.
- **Licence: none.** No LICENSE at any branch root, none in `pyproject.toml` or README. Only `sw:tests/data/fhr3b/fullhouse_engine_a80b269/LICENSE` (MIT, Fullhouse Hackathon), covering the vendored contest engine. Default copyright applies: reimplement from this spec.

## 2. Inputs
`Observation` (G:136-166): seat (0=SB, 1=BB, k-1=BTN; heads-up 1=BTN=SB), player_count, street, hole_cards, board, stacks behind, bets this street, pot (includes uncollected bets, G:147), active flags, starting_stacks, bb_chips, this hand's `history`, `extra`. `LegalActions` (G:93-109): can_fold, call_amount, raise_min/raise_max (raise-to totals).

| Input | Used? |
|---|---|
| Hole cards, board | yes |
| Own stack | only the jam test, committed = stack + own bet (H:127-128) |
| Opponent or effective stacks, SPR | no |
| Position | preflop only (H:165-172) |
| Player count | preflop open-table index (H:170); postflop `n_active-1` (H:236) |
| Size of bet faced | postflop only through pot odds (H:253, 257). Preflop never: only the raise count (H:159) |
| Who bet / aggressor | no |
| Earlier actions this hand | preflop raise and limp counts only (H:158-160) |
| Other hands | no: stateless (B:1-8, `docs/agents.md:10-11`); `extra.match_history` exists (M:33-48) but is ignored; nothing adapts (`FIELD_CALIBRATION_REVIEW.md:278-281`) |

## 3. Decision procedure
`σ(x)=1/(1+e^-x)`; `in(s,p,t)` = 0 if p≤0, 1 if p≥1, else `σ((s-(1-p))/t)` (H:113-120). Parameters: `StyleParams` (H:37-64).

**Draw.** One `u=rng.random()` per decision; inverse CDF over [fold, check/call, raise], normalised (B:47-63, H:146-151). Stream `DecisionRNG("fhr3b-decision", decision_seed, round, table, hand, bot_id, ordinal)`, BLAKE2b counter, no state (M:27-28, 174-179; `src/fhr3/rng.py:56-112`).

**finalize(pr, pc, raise_ok)** (H:133-152): clip to [0,1]; if raise illegal `pc=clip(pc+pr)`, `pr=0`; if pr+pc>1 `pc=1-pr`; `pf=1-pr-pc`; if free check, `pc+=pf`, `pf=0` (never folds when it can check).

**raise_to(target)** (H:122-131): `a=int(round(target))` (half to even); `committed=stack+own_bet`; if `a ≥ allin_commit_fraction·committed` then `a=raise_max`; return `clamp(a, raise_min, raise_max)`.

**Preflop** (H:155-189). `s` = percentile among all 1326 combos by key (chen, hi, lo, suited), mid-rank CDF (F:24-63). Chen: A10 K8 Q7 J6 else rank/2 (T=5); pair max(5, 2×); suited +2; gap penalty {0:0,1:1,2:2,3:4,else 5}; +1 if gap≤1 and high below Q; ceil. `R`=raises this preflop, `limp`=calls before the first raise, `mb=max(bets)`, `L=looseness`, `t=preflop_temperature`.
```
R==0: pct = sb_open_pct if seat==0 and k>2 | 2*threebet_pct if seat==1 (BB iso vs limps) | open_tab[min(k-1-seat,7)]
      pr=in(s,pct*L,t); pc=0; target=(open_size_bb+limp)*bb
R==1: call=bb_defend_pct if seat==1 else call_open_pct; rz=threebet_pct*aggression; target=threebet_mult*mb
R==2: call=call_3bet_pct; rz=fourbet_pct*aggression; target=fourbet_mult*mb
R>=3: call=call_4bet_pct; rz=0.6*fourbet_pct;        target=100*mb   (a jam)
R>=1: pr=in(s,rz*L,t); pcont=in(s,max(call,rz)*L,t); pc=pcont-pr
```
It never limps and never calls an unopened pot except the BB check. Heads-up (T:64-80): seat 1 is SB (`sb_open_pct`), seat 0 BB (`bb_defend_pct`).

**Postflop** (H:192-262, F:111-150). Strength `s` vs one random hand; `improves = cat > board_cat`.
- not improves, or high card: `0.10+0.14·hi/12` (hi 0..12).
- one pair: pocket pair above board `0.70+0.10·hi/12`; top pair `0.56+0.12·kicker/12`; second pair `.44`; else `.34`.
- two pair: both hole cards pair the board `.84`, else `.60`. Trips: set `.90`, else `.82`. Straight .91, flush .94, full house .97, better .99.
- if cat≤trips: −.10 if board has 3+ of a suit, −.05 if straighty (3 ranks in a 5-window); if cat≤pair also −.04 if board paired.
- Draw: `outs=9·[4 to a flush with a hole card]+4·min(straight-completing ranks,2)`; ×.04 flop, ×.02 turn, 0 river; `has_draw = draw>.1`.

`n_opp=max(1,n_active-1)`; `eq=s^(1+mw_exp·(n_opp-1))`; `eq+=(1-eq)·draw`; `T=postflop_temperature`; `pot=obs.pot` (includes the bet faced).
```
to_call==0: pv=σ((eq-value_thr)/T)
            other = semibluff*aggr if has_draw else bluff*aggr if (n_opp==1 and eq<.3) else 0
            p_bet=pv+(1-pv)*clip(other); target=max(bets)+bet_fraction*pot
facing:     odds=to_call/(pot+to_call)
            pr=σ((eq-raise_thr)/T); if has_draw: pr+=(1-pr)*clip(.25*semibluff*aggr)
            pcont=max(σ((eq-odds-call_margin)/T), pr); pc=pcont-pr
            target=max(bets)+raise_pot_fraction*(pot+to_call)
```
Unperturbed amounts: open 250 (+100 per limper), 3-bet 3.2× (800 over 250), 4-bet 2.3× (1840 over 800), then jam; bet .66·pot (maniac .90); raise-to = bet + .9·(pot+call). Any rounded target ≥ .45·(stack+bet) becomes a jam, so jams are SPR-driven. No raise cap.

## 4. Parameters
Defaults H:38-64, styles H:76-83, archetype overrides FL:103-115. Constant across archetypes unless listed: sb_open .36, call_open .11, bb_defend .30, 3bet .05, call_3bet .05, 4bet .022, call_4bet .03, pre-temp .015, post-temp .04, open 2.5bb, ×3.2, ×2.3, raise_frac .9, mw_exp .5, commit .45, open table (.45,.28,.20,.16,.14,.12,.11,.10).

| archetype | base style | L | aggr | call_margin | bluff | semibluff | bet_frac | value_thr | raise_thr |
|---|---|---|---|---|---|---|---|---|---|
| neutral | neutral | 1 | 1 | 0 | .10 | .45 | .66 | .6 | .84 |
| tight | tight | .75 | .9 | +.03 | .10 | .45 | .66 | .6 | .84 |
| loose | loose | 1.35 | 1 | −.03 | .08 | .45 | .66 | .6 | .84 |
| aggressive | aggressive | 1.15 | 1.4 | 0 | .16 | .6 | .66 | .6 | .84 |
| nit | tight | .55 | .8 | +.06 | .04 | .45 | .66 | .6 | .84 |
| station | loose | 1.3 | .6 | −.08 | .02 | .2 | .66 | .6 | .84 |
| maniac | aggressive | 1.6 | 1.9 | 0 | .28 | .8 | **.90** | .6 | .84 |
| trapper | neutral | 1 | .7 | −.02 | .04 | .45 | .66 | **.7** | **.92** |

**Perturbation** (FL:137-189). Scales e0..e3 = ε 0, .10, .25, .45 with 1, 3, 4, 4 seeds. Every `StyleParams` field, centred on the archetype value: `v·exp(ε·z)`, z a Box-Muller normal from `KeyedStream("fhr3b-agent-construction","fhr3b-2026","heuristic",archetype,scale,seed,param)`; `call_margin` additive `v+0.2·ε·z`; the open table scaled by one common factor. Clipped (looseness .3-2.5, aggression .2-3, bet_fraction .25-1.5, commit .2-.9, pct/freq/threshold .001-.95), rounded to 5 decimals. Measured log-spread ≈ε. 8 × 12 = 96 agents; NLHE4 and NLHE6 pools share all vectors (`FIELDS.md:35-37`). At e2/e3 many drift out of their archetype (`FIELDS.md:39-41`).

**Populations.** `mixed5-v1`=[tight, neutral, loose, aggressive, neutral] (`sw:configs/nlhe_6max_100bb.yaml:44`); `mixed3-v1`=[tight, loose, aggressive] (`sw:configs/nlhe_4max_100bb.yaml:46`); the 40/20/20/20 cycle=[neutral, neutral, tight, loose, aggressive], slot j in block b is cycle[(b+j) mod 5] (`sw:docs/table_size.md:65-78`). All plain e0 styles. 60-bot pool fields: `configs/fhr3b/fields/nlhe6/{spread(held),crowded_cutoff,style_diverse,separated_control}.json` (`FROZEN.yaml`).

## 5. CSV
`pool/house_family/params.csv`: 96 rows; archetype, scale, ε, seed, all 24 parameters (open table as `open_pct_behind_0..7`), version, flag. My resolved vectors reproduce the `version` hash of 96/96 agents (`params_hash`, B:66-68), which checks the defaults and styles above.

## 6. Implied statistics (DERIVED unless marked)
Preflop, exact over 1326 combos, 6-max, e0. T=.015 makes ranges nearly sharp.

| | nit | tight | neutral (=trapper) | aggr | station | loose | maniac |
|---|---|---|---|---|---|---|---|
| open UTG / CO | .09/.15 | .12/.21 | .16/.28 | .18/.32 | .21/.36 | .22/.38 | .26/.45 |
| open BTN / SB | .25/.20 | .34/.27 | .45/.36 | .52/.41 | .59/.47 | .61/.49 | .72/.58 |
| 3-bet vs open | .025 | .035 | .051 (trapper .036) | .081 | .040 | .068 | .152 |
| BB folds to open | .84 | .78 | .70 | .66 | .61 | .60 | .52 |
| 4-bet vs 3-bet (BTN) | .065 | .058 | .056 | .071 | .036 | .052 | .093 |

Opener folds to a 3-bet .68 (UTG) / .82 (CO) / .89 (BTN) for every archetype, independent of 3-bet size. 3-bettor folds to a 4-bet .35-.68, jams .16-.39. MEASURED VPIP/PFR (`sw:reports/fhr3b/field-calibration/nlhe6/behaviour.csv`): nit .14/.10, tight .20/.15, neutral .26/.20, trapper .26/.19, aggr .30/.24, station .35/.25, loose .37/.29, maniac .45/.39. My 6-handed self-table gives neutral VPIP .21 and 3-bet .047 (measured .051); at 3-4 handed .27-.31, so the gap is short-handed play after busts.

SIM-HU, flop/turn/river. Bet when checked to (also the donk rate: the agent does not know it was the raiser): neutral .30/.30/.27, nit .30/.28/.23, aggressive .41/.41/.35, station .19/.21/.22, maniac .55/.53/.50, trapper .17/.17/.17. Fold to a .66-pot bet: neutral .44/.42/.47, tight .48/.46/.49, nit .51/.51/.52, loose .39/.37/.44, station .25/.26/.38, maniac .46/.35/.36, trapper .39/.37/.44. Raise vs bet 3-8%. Fold to a bet of x pot on the flop:

| x | .25 | .5 | .66 | 1 | 2 | 10 |
|---|---|---|---|---|---|---|
| neutral | .15 | .36 | .44 | .53 | .63 | .70 |
| nit | .27 | .45 | .51 | .57 | .64 | .72 |
| station | .04 | .17 | .25 | .38 | .52 | .64 |
| maniac | .18 | .39 | .46 | .55 | .64 | .72 |

Rule: continue iff `eq > x/(1+2x) + call_margin` (±.04). Pot odds: x .25→.167, .5→.25, .66→.284, 1→.333, 2→.40, ∞→.50. Weak pair (.34) calls up to x≈1.06, second pair (.44) up to x≈3.7, **s≳.58 calls any size** (curve flat near .65-.75 out to 50×). HU air (≤.24) folds from x≥.5. Multiway a top pair .62 becomes .49 with two opponents.

River bets from the bluff path (HU, eq<.3): neutral .21, tight .18, loose .18, aggressive .33, nit .075, station .03, maniac .50, trapper .09. Strength-≥.7 share: trapper .80, station .65, nit .57, neutral .51, maniac .31.

## 7. Recognition
- **Sizes do not separate archetypes at e0**: open 2.5bb, 3-bet 3.2×, 4-bet 2.3×, bet .66 pot, raise .9×(pot+call) everywhere. Only the maniac bets .90 pot (visible at its first bet). At e1-e3 each agent has its own sizes (bet_frac .25-1.19, open 2.0-4.4bb in the pool), which identify an agent, not a type.
- Fastest frequencies: postflop bet rate when checked to (maniac .5, aggressive .4, middle .3, station .19, trapper .17); unopened open rate by position; 3-bet rate; fold-to-bet by size.
- 20 hands give about 12 unopened first actions. Two-sigma needs n≈4p̄(1−p̄)/Δ²: nit vs maniac (open .14 vs .37) n≈14. Adjacent types (nit/tight, station/loose) need 50-130. Neutral and trapper differ only in aggression and call margin, so only postflop passivity (.17 vs .30) or 3-bet (.036 vs .051) separates them.

## 8. Exploits
Everything is a function of (hand, pot odds, raise count). No adaptation, no slow-play except trapper, no bluff-raise: a raise means eq≳.8, except flop/turn draw semi-bluffs (`.25·semibluff·aggr`, .11 neutral). They bluff only HU, only with eq<.3.
1. **3-bet bluff, all archetypes (best).** Smallest legal 3-bet (400 over a 250 open; D=400, R=400). F = opener .82 × two blinds (1−.05)² = .74 neutral; EV ≥ F·D−(1−F)·R = **+190 chips** (nit +208, maniac +156), before equity when called. Break-even F=50%. Vs a UTG open F=.62, +94. At 20 bb a shove (R=2000) needs F>83%, so profit is only about +100 from ~30% equity when called.
2. **Steal.** Blinds fold to a BTN open: nit .78, tight .71, neutral .62, aggressive .57, station .52, loose .51, maniac .43. A min-open (200 into 150) needs F>57%: +74 nit, +49 tight, +18 neutral, negative vs loose, station, maniac.
3. **Nit, tight.** Pure bluffs, EV=f−(1−f)x pot (SIM-HU): flop/turn x=.5-.75 +.18 nit, +.14 tight; river x=.33-.5 +.24, +.17. Fold to nit river bets (92% value).
4. **Neutral, aggressive, trapper.** River bluff x≈.5: +.13, +.06, +.09 pot; flop/turn near zero. Trapper bets only eq≳.7 (80% of river bets) and rarely raises below eq≈.85: fold bluff-catchers to its bets, bet its checks. Maniac and aggressive: call down any pair (half their river bets are air; odds .32 at x=.9).
5. **Station, loose.** Never bluff (station EV −.2 pot flop). Value-bet every pair-plus, x=1-2; hold the nuts for a jam. Station river bets are 65% eq≥.7: fold bluff-catchers.
6. **Their raise** is value: continue only with sets, straights, flushes or better.
7. **Multiway.** They never bluff and eq shrinks, so a bet into 2+ is value and they fold more to ours.
8. **Heads-up, short-handed, 20 bb.** HU opener folds to a 3-bet ≈1−.05/.36=.86 (neutral). Open rates widen with fewer players: neutral .25 (6), .33 (4), .37 (3). Ranges ignore depth (`FIELD_CALIBRATION_REVIEW.md:106-111`, VPIP 28-30% at all depths); only the jam rule moves: 47% of neutral turn raises are jams at 20 bb against 2.6% at 100 bb (SIM-HU). At ≤5.5 bb every open is a jam.
9. **Hard cut-offs:** jam at ≥45% committed; raise-count buckets 0/1/2/3+; always calls above eq .5+margin.

## 9. Running them in the contest engine
Mapping and adapter: `docs/season2/notes/house-adapter-notes.md`. Fields: hole=`your_cards`, board=`community_cards`, stacks/bets=`players[]`, pot=`pot`, seat = offset from the small blind in `action_log`, k=players in request, bb=100, preflop history from `action_log`, call=`amount_owed`, raise_min=`min_raise_to`, raise_max=stack+bet. Gaps: no `starting_stacks` (unused); PokerKit vs eval7 min-raise and illegal-action rules (`2026_protocol_audit.md:~139`); `all_in` in the log is ambiguous. Information: house agents see only table state and ignore bot ids and match history; we see raw `match_action_log` replies, no showdowns, and know their rules.

## 10. Other hints
- "adversarial" appears once (`sw:configs/fhr3b/protocols/fhr3b_baseline.yaml:2`, "adversarial Swiss evaluation paradigm", i.e. pairing). No agent is labelled exploiter or adversary; `FIELDS.md:5`: "No bot has a skill label". "Held-out" means data halves (`sw:.../spread_v2.py:18,175`), not agents.
- `docs/agents.md:47-49`: baselines; "strong or learned agents are validation agents for later". `docs/agents.md:65-70`: a non-heuristic `aof_policy`, "FullHouse 4-max 8BB production policy v2". Formats studied: AoF, NLHE 20/50/100bb, nit game, bomb pot, PLO, crazy pineapple (`sw:docs/variants.md:15-19`).
- Stateless agents are an accepted limitation, D5 (`FIELD_CALIBRATION_REVIEW.md:24`, `FROZEN.yaml:60`).
- Mean mu_field per 400 hands (BB, `nlhe6/pool_bots.csv`): loose +10.3, aggressive +7.0, neutral +2.8, trapper +1.0, station +0.3, tight +0.3, maniac −6.8, nit −14.9.
