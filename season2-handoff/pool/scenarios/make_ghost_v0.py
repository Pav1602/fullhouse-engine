"""Builds pool/scenarios/ghost_v0.json: develop_ghost_* scenarios, lineups drawn only from ghosts of FIT bots, shaped like real tables.

  .venv/bin/python pool/scenarios/make_ghost_v0.py [--seeds 120]
Recipe.  Table shapes come from the 77 real FIT matches (never TEST matches): each real table's bots are mapped to FIT ghosts (the bot's own
ghost if it has one, else the unused FIT ghost nearest in (VPIP, PFR, 3-bet, fold-to-3-bet-free style vector) measured on FIT matches).  Scenario
`develop_ghost_field`: a random real table with one seat dropped (the hero's).  `_loose`, `_tight`, `_aggressive`: the same draw restricted to the
tables in the top third by mean VPIP, bottom third by mean VPIP, top third by mean PFR.  Lineups are a pure function of (scenario name, seed).
No TEST-bot ghost and no validate/sealed scenario is created.  Never runs a bot.
"""
import argparse, hashlib, json, os, random, sys
from collections import defaultdict
import numpy as np
S2 = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, S2)
from tools.ghostfield.common import load_tapes, OUR_IDS, GHOSTS      # noqa: E402


def rng_for(name, seed):
    return random.Random(int(hashlib.sha256(("%s|%d" % (name, seed)).encode()).hexdigest()[:16], 16))


def style(matches):
    """bot -> (vpip, pfr, hands) over FIT matches."""
    h = defaultdict(int); v = defaultdict(int); p = defaultdict(int)
    for m in matches:
        if m["split"] != "fit":
            continue
        for hd in m["hands"]:
            rec = hd["rec"]
            for b in rec["players"]:
                h[b] += 1
            vol, rai = set(), set()
            for a in rec["actions"]:
                if a["street"] != 0:
                    continue
                if a["action"] in ("call", "raise", "all_in") and a["put_in"] > 0:
                    vol.add(a["bot_id"])
                if a["action"] == "raise" or (a["action"] == "all_in" and a["put_in"] > a["to_call"]):
                    rai.add(a["bot_id"])
            for b in vol:
                v[b] += 1
            for b in rai:
                p[b] += 1
    return {b: (v[b] / h[b], p[b] / h[b], h[b]) for b in h}


def main(a):
    matches, _ = load_tapes()
    idx = json.load(open(os.path.join(GHOSTS, "profiles", "index.json")))
    fit = {r["bot_id"]: r for r in idx if r["group"] == "fit"}
    st = style(matches)
    ghosts = sorted(fit)
    G = np.array([st[b][:2] for b in ghosts])
    tables = []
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
        tables.append({"match": m["match_id"], "ghosts": mapped, "own": sum(1 for b in bots if b in fit),
                       "vpip": float(np.mean([st[g][0] for g in mapped])), "pfr": float(np.mean([st[g][1] for g in mapped]))})
    q = lambda key, p: float(np.percentile([t[key] for t in tables], p))
    sets = {"develop_ghost_field": tables,
            "develop_ghost_loose": [t for t in tables if t["vpip"] >= q("vpip", 66.7)],
            "develop_ghost_tight": [t for t in tables if t["vpip"] <= q("vpip", 33.3)],
            "develop_ghost_aggressive": [t for t in tables if t["pfr"] >= q("pfr", 66.7)]}
    recipes = {"develop_ghost_field": "a random real FIT table (seat of one bot dropped), each bot replaced by its FIT ghost or the nearest unused FIT ghost in (VPIP, PFR)",
               "develop_ghost_loose": "as develop_ghost_field, tables in the top third by mean VPIP",
               "develop_ghost_tight": "as develop_ghost_field, tables in the bottom third by mean VPIP",
               "develop_ghost_aggressive": "as develop_ghost_field, tables in the top third by mean PFR"}
    scns = []
    for name, ts in sets.items():
        lin = {}
        for seed in range(1, a.seeds + 1):
            r = rng_for(name, seed)
            t = r.choice(ts)
            g = list(t["ghosts"])
            r.shuffle(g)
            g = g[:5]
            assert all(fit[x]["group"] == "fit" for x in g)
            lin[str(seed)] = [fit[x]["dir"] for x in g]
        scns.append({"name": name, "split": "develop", "kind": "listed", "recipe": recipes[name], "tables": len(ts), "lineups": lin})
    out = {"version": "ghost_v0", "built": "2026-12-15", "note": "kind \"listed\": lineups[seed] = five opponent directories (relative to season2-handoff), "
           "ghosts of FIT bots only (profiles fitted on the 77 FIT matches), see docs/season2/notes/ghost-field-v1.md. Ghosts of TEST bots are excluded.",
           "fit_ghosts": len(fit), "real_fit_tables": len(tables),
           "targets": {"vpip_mean_over_tables": float(np.mean([t["vpip"] for t in tables])), "pfr_mean_over_tables": float(np.mean([t["pfr"] for t in tables]))},
           "scenarios": scns}
    json.dump(out, open(os.path.join(S2, "pool", "scenarios", "ghost_v0.json"), "w"), indent=1)
    print({k: len(v) for k, v in sets.items()}, out["targets"], len(fit))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=120)
    main(ap.parse_args())
