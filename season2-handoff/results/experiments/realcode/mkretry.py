"""print the --only list of failed (seed:rot) of run rc_<name>_<scn> not yet covered by an ok record (arc.load merges retry runs)"""
import sys, json
from arc import *
name, scn = sys.argv[1:3]
p = S2 / "results/runs" / ("rc_%s_%s" % (name, scn)) / "matches.jsonl"
rs = [json.loads(l) for l in p.read_text().splitlines()]
ok = {(r["spec"]["tag"]["seed"], r["spec"]["tag"]["rot"]) for r in load(name, scn) if r["status"] == "ok"}
need = sorted({(r["spec"]["tag"]["seed"], r["spec"]["tag"]["rot"]) for r in rs} - ok)
print(",".join("%d:%d" % x for x in need))
