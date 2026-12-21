# ev-postflop v1: bet after a checked-through street, flop bet after raising first

Status: all bars run on seeds 601-610 (P4 on 601-620). 0 matches had a time-out or error. Gain bars are for the container.

## Rule (`s9/ev_postflop.py`, flags `ev_stab`, `ev_cbet`, default off)
Heads-up after the flop, no bet to us, base decision is check. `ev_stab`: turn after a checked-through flop, river after a checked-through turn. `ev_cbet`: flop, we made the last raise before the flop. Bet half the pot (B = P/2) when Q*P - (1-Q)*B > e*P, i.e. Q > (e + 0.5)/1.5. Q = (folds + m*C)/(n + C): n and folds are that opponent's own answers to a first bet in the spot (live key `pb_stab|hu` or `pb_cbet|hu`, recorded for every bettor by `s9/obs.py`), m the population rate below, C = 2 (`ev_tables.C_PRIOR`). e = the base's own showdown equity. A called bet counts as lost. Counters `pb.<flag>.*`: geo, trig, fired (by band, f/l, prior/obs), q_milli, n_obs, e_milli, ans.fold/call/raise/none.

## Population fold rate m (FIT split of 110 real season 1 matches; `s9/ev_postflop_tables.py`, made by `results/real_analysis/postflop_exploits/pf_popq.py`; test split unused)
| spot | we act first (f) | responses, bots | we act last (l) | responses, bots |
|---|---|---|---|---|
| flop c-bet | .4851 | 672, 125 | .6099 | 1328, 117 |
| turn stab | .6259 | 580, 116 | .7026 | 575, 121 |
| river stab | .6424 | 509, 114 | .7467 | 454, 114 |

Obs counts equal the analysis counts (`pf_check_obs.py`: pb_cbet [3243,1844,1233,166], pb_stab [3261,2180,905,176], SAME).

## Builds (flags `ev_reraise=v12,ev_steal=on,ev_rr4=min:ind,guard_can_raise=on,stack_from_game=on` plus the rule flags; `tools/bundle.py --with-tracker --live-model [--debug]`)
Frozen under `results/experiments/ev3/frozen/{ev3s,ev3c,ev3sc}[_debug]/bot.py`; hashes in `frozen.sha256` and `bots/variants/MANIFEST.sha256`.
`ev3s` there is the NEW build (ev3g + `ev_stab`). It differs from the older tracked `bots/variants/ev3s/bot.py` (steal v2). sha256: new `results/experiments/ev3/frozen/ev3s/bot.py` d77ba7da34ddefce69e51a737544bafd91925dbc02c69a2ff666091a9108140b; old `bots/variants/ev3s/bot.py` 6430dbcea9e819a80b77f0ac03d52d7be588143dcd23ef8b27c6b0342db19ccb.
An earlier set of these builds (six street-and-position keys) was replaced before any result was used; its runs are in `results/experiments/ev3/superseded_pb_v0/`.

## Done
- P1: with both flags off, 0 of 10,405 stored replies differ from frozen ev3g (`tests/test_ev_postflop.py`, 15 passed; older suites 61 of 62, see below).
- Shared-file edits are minimal: `s9/obs.py`, `s9/live.py`, `s9/legacy_base.py` (LAST_EQ), `tools/bundle.py`.

## Queued (seeds 601-620, shifted tables 601-610, 400 hands, six rotations, paired against ev3g; `run_arm_pb.py`, at most 3 matches, load below 24, nice 19; `analyze_pb.py` computes the bars)
P2 firing and answers per table family; P3 build minus ev3g at least -2 BB/100 (ghosts, house+reference, shifted steps 1-3); P4 five `never_folds_after_check`, firings after hand 150 under a quarter of those before hand 50, build not below ev3g by more than 3; P5 mirror of five ev3sc with the crude habits plus `checkraise_any`, excess gain at most 5.

## Caveats
`test_skantbot8_debug_counters_default_path_only` failed once (12 of 12 matches failed) under load 25 to 40 with 12 parallel workers; a single match and then the test itself passed on rerun. That test runs `bots/skantbot8_debug`, which does not import `s9`.

## Results (BB/100, 95% bootstrap over table-seed clusters; `results/experiments/ev3/analyze_pb.py`, `pb_summary.json`)
P1 pass (0 of 10,405). P4 (seeds 601-620): `ev3sc` stab 2.71 per 100 hands before hand 50, 0.06 from hand 150 (pass), cbet 0.32 and 0.00 (pass); build minus ev3g -2.1 [-4.6, 0.4] (pass; ev3s and ev3c in `pb_summary.json`).
P3 (build minus ev3g, point bar -2), n = 40 clusters ghosts, 60 house+reference, 40 per shifted step:
| build | ghosts | house+ref | shift1 | shift2 | shift3 |
|---|---|---|---|---|---|
| ev3s | +3.0 [-1.2, 7.4] | +2.9 [-0.3, 6.3] | +4.2 [0.5, 7.8] | +2.6 [-1.5, 6.4] | +0.2 [-3.9, 4.9] |
| ev3c | +0.7 [-3.0, 4.3] | +0.7 [-1.6, 3.1] | +0.4 [-2.6, 3.5] | +2.5 [-0.4, 5.3] | +3.0 [0.1, 5.6] |
| ev3sc | +3.1 [-0.2, 6.5] | +2.8 [-0.9, 6.5] | +4.8 [0.9, 8.6] | +4.4 [0.0, 8.6] | +5.9 [1.7, 10.4] |
All pass.
P5 (excess gain of each crude hero over ev3g at five ev3sc against at five ev3g, bar 5; n = 10 seeds): ev3sc 1.4 [-2.7, 5.5] pass; atlas_fourbet 5.2 [-6.3, 17.9]; atlas_squeeze 7.8 [-5.4, 19.1]; atlas_reraise 9.1 [-4.6, 22.0]; atlas_steal_all 8.9 [-3.1, 19.3]; checkraise_any 11.8 [-1.3, 23.1]; defender_raise 18.9 [3.2, 34.1]. All six crude habits are above 5 at the point; only defender_raise has an interval above zero. P5 FAILS at the point estimate; intervals are wide (10 seeds).
P2: both rules fire in every family; opponents' answers (fold/call/raise) per family are in `pb_summary.json` (for example ev3sc stab, ghosts: 1091 / 757 / 188; never-folds: 0 / 277 / 0).
