#!/bin/bash
# Q4: each variant minus ev6 on ghost tables (table fitted without ghost) and house+reference tables (table fitted without house and ref), seeds 421-440.
cd /home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff/results/experiments/eqcal
P="nice -n 19 ../../../.venv/bin/python"
$P analyze.py runs/q4_base_ghost runs/q4_veto_ghost runs/q4_vcalls_ghost > q4_ghost.json
$P analyze.py runs/q4_base_house,runs/q4_base_ref runs/q4_veto_house,runs/q4_veto_ref runs/q4_vcalls_house,runs/q4_vcalls_ref > q4_houseref.json
for f in q4_ghost.json q4_houseref.json; do python3 -c "
import json; d=json.load(open('$f'))
for k,v in list(d.items())[1:]:
    print('$f',k,{x:v[x] for x in ('pairs','seeds','missing_pairs','diff_bb100','ci_boot','bust_base','bust_arm','by_table')}); print('  ',v['diagnostics']); print('  ',{a:b for a,b in v['per100'].items() if a.startswith('eqc.trig') or a.startswith('eqc.changed')})"; done
