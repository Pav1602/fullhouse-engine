"""Population action counts per decision key from the FIT half of the real matches (as tools/real_analysis/bpr_f.py builds C). -> popF.json {key: [fold-or-check, call-or-bet, raise] counts}"""
import json, os, sys
sys.path.insert(0, "/home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff/tools/real_analysis")
from bpr_common import *      # noqa  (load_split, S2 path setup)
from tools.ghost.data import count_all
ms = [m for m in load_split() if m["split"] == "fit"]
pop, _ = count_all(ms)
json.dump({k: [float(x) for x in v] for k, v in pop.items()}, open(os.path.join(S2, "results/experiments/bust/popF.json"), "w"))
print(len(ms), "fit matches,", len(pop), "keys")
