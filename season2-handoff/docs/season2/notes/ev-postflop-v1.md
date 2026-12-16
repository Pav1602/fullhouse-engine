# ev-postflop v1: bet after a checked-through street, flop bet after raising first

Status: code, tests, P1 and frozen builds done. Experiments P2 to P5 are queued, not finished (`results/experiments/ev3/queue_pb.txt`, log `queue_pb.log`, about 70 arms). No gain or harm is claimed yet. Gain bars are for the container.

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
