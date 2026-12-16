"""Ghost and shifted-ghost lineups for the fresh seeds 701-720, written to results/experiments/ev4/scn_701.json (the shared pool/scenarios files are only read).
From season2-handoff/:   .venv/bin/python results/experiments/ev4/make_scn_701.py
The lineup of (scenario, seed) is the pure function of pool/scenarios/make_ghost_v0.py (same table construction, same rng_for, same draw); this script first
checks that it reproduces every lineup of pool/scenarios/ghost_v0.json for seeds 1-140 exactly, then draws seeds 701-720. Shifted tables mirror the ghost
tables seat for seat (tools/ghostfield/make_shift.py: same ghost directory name under pool/virtual/ghosts_shifted/s<k>/bots). Never runs a bot."""
import importlib.util, json, os, sys
from pathlib import Path
import numpy as np
S2 = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(S2))
spec = importlib.util.spec_from_file_location("make_ghost_v0", S2 / "pool/scenarios/make_ghost_v0.py")
G0 = importlib.util.module_from_spec(spec); spec.loader.exec_module(G0)
from tools.ghostfield.common import load_tapes, OUR_IDS, GHOSTS      # noqa: E402

SEEDS = range(701, 721)


def tables():
    matches, _ = load_tapes()
    idx = json.load(open(os.path.join(GHOSTS, "profiles", "index.json")))
    fit = {r["bot_id"]: r for r in idx if r["group"] == "fit"}
    st = G0.style(matches)
    ghosts = sorted(fit)
    G = np.array([st[b][:2] for b in ghosts])
    tabs = []
    for m in matches:
        if m["split"] != "fit":
            continue
        bots = [b for b in m["ids"] if b not in OUR_IDS]
        if len(bots) < 5:
            continue
        used, mapped = set(), []
        for b in bots:
            if b in fit and b not in used:
                g = b
            else:
                x = np.array(st.get(b, (0.24, 0.13, 0))[:2])
                order = np.argsort(((G - x) ** 2).sum(1))
                g = next(ghosts[i] for i in order if ghosts[i] not in used)
            used.add(g)
            mapped.append(g)
        tabs.append({"ghosts": mapped, "vpip": float(np.mean([st[g][0] for g in mapped])), "pfr": float(np.mean([st[g][1] for g in mapped]))})
    q = lambda key, p: float(np.percentile([t[key] for t in tabs], p))
    return fit, {"develop_ghost_field": tabs,
                 "develop_ghost_loose": [t for t in tabs if t["vpip"] >= q("vpip", 66.7)],
                 "develop_ghost_tight": [t for t in tabs if t["vpip"] <= q("vpip", 33.3)],
                 "develop_ghost_aggressive": [t for t in tabs if t["pfr"] >= q("pfr", 66.7)]}


def draw(fit, ts, name, seed):
    r = G0.rng_for(name, seed)
    g = list(r.choice(ts)["ghosts"])
    r.shuffle(g)
    return [fit[x]["dir"] for x in g[:5]]


def main():
    fit, sets = tables()
    old = {s["name"]: s for s in json.load(open(S2 / "pool/scenarios/ghost_v0.json"))["scenarios"]}
    n = 0
    for name, ts in sets.items():
        for seed, L in old[name]["lineups"].items():
            assert draw(fit, ts, name, int(seed)) == L, (name, seed)
            n += 1
    scns = []
    for name, ts in sets.items():
        lin = {str(s): draw(fit, ts, name, s) for s in SEEDS}
        scns.append({"name": name, "split": "develop", "kind": "listed", "lineups": lin})
        for k in (1, 2, 3):
            scns.append({"name": "develop_shift%d_%s" % (k, name[len("develop_ghost_"):]), "split": "develop", "kind": "listed",
                         "lineups": {s: ["pool/virtual/ghosts_shifted/s%d/bots/%s" % (k, Path(p).name) for p in L] for s, L in lin.items()}})
    for sc in scns:
        for L in sc["lineups"].values():
            assert all((S2 / p / "bot.py").exists() for p in L), L
    json.dump({"version": "scn_701", "note": "ghost_v0 / ghost_shift_v0 lineups for seeds 701-720, same pure function as pool/scenarios/make_ghost_v0.py", "scenarios": scns},
              open(S2 / "results/experiments/ev4/scn_701.json", "w"), indent=1)
    print("reproduced", n, "existing lineups exactly; wrote", len(scns), "scenarios x", len(SEEDS), "seeds")


main()
