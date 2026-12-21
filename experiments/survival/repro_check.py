"""Every logged re-run must reproduce the stored per-hand nets of every bot exactly (results/runs/ev2_base, ev2_ev2)."""
import gzip, json, glob
from pathlib import Path
S2 = Path(__file__).resolve().parents[2]
st = {}
for run in ("ev2_base", "ev2_ev2"):
    for l in open(str(S2 / "results/runs") + "/%s/matches.jsonl" % run):
        r = json.loads(l); st[(run, r["spec"]["match_id"], r["spec"]["tag"]["table"])] = r
bad = tot = 0
for f in glob.glob(str(S2 / "results/experiments/survival/raw/*.json.gz")):
    a, mid, t = Path(f).name[:-8].split("__"); t = int(t[1:])
    m = json.load(gzip.open(f)); s = st[("ev2_base" if a == "base" else "ev2_ev2", mid, t)]
    tot += 1
    if m["per_hand_net"] != s["per_hand_net"]: bad += 1; print("DIFF", f)
print("matches", tot, "differing", bad)
