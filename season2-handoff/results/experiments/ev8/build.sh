#!/bin/bash
# builds ev8a, ev8a_nodef and debug twins into bots/variants/ (run from season2-handoff)
F="ev_def3=v2,ev_hold=v2,ev_reraise=v13p,ev_rr4=min:ind:c,ev_rr4_sq=on,ev_steal=v3,ev_lvkeys=on,guard_can_raise=on,stack_from_game=on"
N="ev_hold=v2,ev_reraise=v13p,ev_rr4=min:ind:c,ev_rr4_sq=on,ev_steal=v3,ev_lvkeys=on,guard_can_raise=on,stack_from_game=on"
B="nice -n 19 .venv/bin/python tools/bundle.py --live-model"
$B --flags "$F" --name ev8a
$B --debug --flags "$F" --name ev8a_debug
$B --flags "$N" --name ev8a_nodef
$B --debug --flags "$N" --name ev8a_nodef_debug
# ev8b = ev8a + eq_cal=veto ; ev8c = ev7b flags + eq_cal=veto ; check = rebuild of frozen ev6q_veto
$B --flags "$F,eq_cal=veto" --name ev8b
$B --debug --flags "$F,eq_cal=veto" --name ev8b_debug
$B --flags "ev_def3=v2,ev_hold=v2,ev_reraise=v12,ev_rr4=min:ind,ev_rr4_sq=on,ev_steal=on,guard_can_raise=on,stack_from_game=on,eq_cal=veto" --name ev8c
$B --debug --flags "ev_def3=v2,ev_hold=v2,ev_reraise=v12,ev_rr4=min:ind,ev_rr4_sq=on,ev_steal=on,guard_can_raise=on,stack_from_game=on,eq_cal=veto" --name ev8c_debug
$B --flags "eq_cal=veto,ev_hold=v2,ev_reraise=v12,ev_rr4=min:ind,ev_rr4_sq=on,ev_steal=on,guard_can_raise=on,stack_from_game=on" --name ev6q_veto_check
# ev8d: nice -n 19 .venv/bin/python tools/bundle.py --live-model --flags ev_def3=v2,ev_hold=v2,ev_reraise=v13p,ev_rr4=min:ind:c,ev_rr4_sq=on,ev_steal=v3,ev_lvkeys=on,guard_can_raise=on,stack_from_game=on,eq_cal=veto_calls --name ev8d (and --debug)
# ev8f: nice -n 19 .venv/bin/python tools/bundle.py --live-model --flags ev_def3=v2,ev_hold=v2,ev_reraise=v13p,ev_rr4=min:ind:c,ev_rr4_sq=on,ev_steal=on,ev_lvkeys=on,guard_can_raise=on,stack_from_game=on,eq_cal=veto --name ev8f (and --debug)
# ev8t = ev8b flags + reanchor=on (tracker re-anchors chained start stacks on the request; docs/season2/notes/format-assumptions.md); frozen copies under results/experiments/ev3/frozen/ev8t[_debug]
# nice -n 19 .venv/bin/python tools/bundle.py --live-model --flags "ev_def3=v2,ev_hold=v2,ev_reraise=v13p,ev_rr4=min:ind:c,ev_rr4_sq=on,ev_steal=v3,ev_lvkeys=on,guard_can_raise=on,stack_from_game=on,eq_cal=veto,reanchor=on" --name ev8t   (and --debug ... --name ev8t_debug)
# ev8u2 = ev8t flags + newmatch=reset + anymsg=act (frozen as ev8u2[_debug]); ev8u = ev8u2 flags + shortraise=allin (docs/season2/notes/format-assumptions.md, section "Two robustness flags")
# U="ev_def3=v2,ev_hold=v2,ev_reraise=v13p,ev_rr4=min:ind:c,ev_rr4_sq=on,ev_steal=v3,ev_lvkeys=on,guard_can_raise=on,stack_from_game=on,eq_cal=veto,reanchor=on,newmatch=reset,anymsg=act"
# nice -n 19 .venv/bin/python tools/bundle.py --live-model --flags "$U" --name ev8u2   (and --debug ... --name ev8u2_debug)
# nice -n 19 .venv/bin/python tools/bundle.py --live-model --flags "$U,shortraise=allin" --name ev8u   (and --debug ... --name ev8u_debug)
