#!/bin/bash
# builds ev8a, ev8a_nodef and debug twins into bots/variants/ (run from season2-handoff)
F="ev_def3=v2,ev_hold=v2,ev_reraise=v13p,ev_rr4=min:ind:c,ev_rr4_sq=on,ev_steal=v3,ev_lvkeys=on,guard_can_raise=on,stack_from_game=on"
N="ev_hold=v2,ev_reraise=v13p,ev_rr4=min:ind:c,ev_rr4_sq=on,ev_steal=v3,ev_lvkeys=on,guard_can_raise=on,stack_from_game=on"
B="nice -n 19 .venv/bin/python tools/bundle.py --live-model"
$B --flags "$F" --name ev8a
$B --debug --flags "$F" --name ev8a_debug
$B --flags "$N" --name ev8a_nodef
$B --debug --flags "$N" --name ev8a_nodef_debug
