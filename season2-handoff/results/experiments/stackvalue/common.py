"""Shared loader for the stack-value analysis (offline; stored match records only; no matches run).
Normalised match: dict(field, key, seed, ids, H, st[bot] = list of stacks at the START of each hand 0..H-1 (chips), final[bot]).
Forbidden bots t02/t04/t07/t10 are refused. Run with S2/.venv/bin/python under nice -n 19."""
import gzip, json, sys
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
FORBID = ("t02", "t04", "t07", "t10")
START = 10000
SRC = {  # field -> record file per build
    "rival":   {"ev8b": "results/runs/ev8_rival_ev8b/matches.jsonl",   "ev3g": "results/runs/ev8_rival_ev3g/matches.jsonl"},
    "ghost":   {"ev8b": "results/runs/ev8_ghost4_ev8b/matches.jsonl",  "ev3g": "results/runs/ev8_ghost4_ev3g/matches.jsonl"},
    "houseref": {"ev8b": "results/runs/ev8_house5ref_ev8b/matches.jsonl", "ev3g": "results/runs/ev8_house5ref_ev3g/matches.jsonl"},
    "tough":   {"ev8b": "results/experiments/realcode2/ev8b_dbg_develop_strong/matches.jsonl.gz", "ev3g": "results/experiments/realcode2/ev3g_dbg_develop_strong/matches.jsonl.gz"},
    "soft":    {"ev8b": "results/experiments/realcode2/ev8b_dbg_develop_field/matches.jsonl.gz", "ev3g": "results/experiments/realcode2/ev3g_dbg_develop_field/matches.jsonl.gz"},
}
FIELDS = ["rival", "ghost", "houseref", "tough", "soft"]
NAMES = {"rival": "rival develop field", "ghost": "ghost unit", "houseref": "house + reference", "tough": "real entries, tough table", "soft": "real entries, soft field"}

def load(field, build="ev8b"):
    p = S2 / SRC[field][build]
    op = gzip.open if str(p).endswith(".gz") else open
    out, skipped = [], 0
    for l in op(p, "rt"):
        r = json.loads(l)
        if r["status"] != "ok":
            skipped += 1; continue
        spec = r["spec"] if isinstance(r["spec"], dict) else json.loads(r["spec"])
        ids = spec["ids"]
        if any(f in i for i in ids for f in FORBID):
            raise SystemExit("forbidden bot in " + str(p))
        H = r["n_hands_played"]; st = {}
        for b in ids:
            s, v = START, []
            for x in r["per_hand_net"][b][:H]:
                v.append(s); s += x
            assert s == r["final_stacks"][b], (p, b)
            st[b] = v
        out.append(dict(field=field, key=r["key"], seed=spec.get("seed"), ids=ids, H=H, st=st, final=r["final_stacks"]))
    return out, skipped

if __name__ == "__main__":
    for b in ("ev8b", "ev3g"):
        for f in FIELDS:
            M, sk = load(f, b)
            print(b, f, len(M), "skipped", sk, "seeds", len({m["seed"] for m in M}), "hero bust %.2f" % (sum(m["final"]["hero"] == 0 for m in M) / len(M)),
                  "mean hero score %.0f" % (sum(m["final"]["hero"] - START for m in M) / len(M)), "mean H %.0f" % (sum(m["H"] for m in M) / len(M)))
