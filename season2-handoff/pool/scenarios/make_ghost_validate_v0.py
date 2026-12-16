"""Builds pool/scenarios/ghost_validate_v0.json: validate_ghost_* scenarios, lineups drawn only from ghosts of the 27 TEST bots.

  .venv/bin/python pool/scenarios/make_ghost_validate_v0.py [--seeds 300]
Same recipe as make_ghost_v0.py (develop_ghost_*), with FIT and TEST swapped: table shapes come from the real TEST matches (split "test"), each real
table's bots are mapped to TEST ghosts (the bot's own ghost if it has one and it is unused, else the unused TEST ghost nearest in (VPIP, PFR)).
Difference from make_ghost_v0.py: the VPIP/PFR style vector is measured over all 110 real matches (a TEST ghost has only about 125 FIT hands, too few
to place it), used only to choose which TEST ghost fills a seat, nothing is fitted.  The develop recipe has no field-average ghost for missing
seats (it uses the nearest unused FIT ghost), and neither does this one: no field-average ghost appears.  Four scenarios: field, loose (top third by
mean VPIP), tight (bottom third), aggressive (top third by mean PFR).  Lineups are a pure function of (scenario name, seed).
Never runs a bot; creates no sealed scenario.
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
    """bot -> (vpip, pfr, hands) over the given matches (all splits)."""
    h = defaultdict(int); v = defaultdict(int); p = defaultdict(int)
    for m in matches:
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
    test = {r["bot_id"]: r for r in idx if r["group"] == "test"}
    assert len(test) == 27, len(test)
    st = style(matches)
    ghosts = sorted(test)
    G = np.array([st[b][:2] for b in ghosts])
    tables = []
    for m in matches:
        if m["split"] != "test":
            continue
        bots = [b for b in m["ids"] if b not in OUR_IDS]
        if len(bots) < 5:
            continue
        used, mapped = set(), []
        for b in bots:
            if b in test and b not in used:
                g = b
            else:
                x = np.array(st.get(b, (0.24, 0.13, 0))[:2])
                order = np.argsort(((G - x) ** 2).sum(1))
                g = next(ghosts[i] for i in order if ghosts[i] not in used)
            used.add(g)
            mapped.append(g)
        tables.append({"match": m["match_id"], "ghosts": mapped, "own": sum(1 for b in bots if b in test),
                       "vpip": float(np.mean([st[g][0] for g in mapped])), "pfr": float(np.mean([st[g][1] for g in mapped]))})
    q = lambda key, p: float(np.percentile([t[key] for t in tables], p))
    sets = {"validate_ghost_field": tables,
            "validate_ghost_loose": [t for t in tables if t["vpip"] >= q("vpip", 66.7)],
            "validate_ghost_tight": [t for t in tables if t["vpip"] <= q("vpip", 33.3)],
            "validate_ghost_aggressive": [t for t in tables if t["pfr"] >= q("pfr", 66.7)]}
    recipes = {"validate_ghost_field": "a random real TEST table (seat of one bot dropped), each bot replaced by its TEST ghost or the nearest unused TEST ghost in (VPIP, PFR)",
               "validate_ghost_loose": "as validate_ghost_field, tables in the top third by mean VPIP",
               "validate_ghost_tight": "as validate_ghost_field, tables in the bottom third by mean VPIP",
               "validate_ghost_aggressive": "as validate_ghost_field, tables in the top third by mean PFR"}
    scns = []
    for name, ts in sets.items():
        lin = {}
        for seed in range(1, a.seeds + 1):
            r = rng_for(name, seed)
            t = r.choice(ts)
            g = list(t["ghosts"])
            r.shuffle(g)
            g = g[:5]
            assert all(x in test and test[x]["group"] == "test" for x in g)
            lin[str(seed)] = [test[x]["dir"] for x in g]
        scns.append({"name": name, "split": "validate", "kind": "listed", "recipe": recipes[name], "tables": len(ts), "lineups": lin})
    out = {"version": "ghost_validate_v0", "built": "2026-12-16", "note": "kind \"listed\": lineups[seed] = five opponent directories (relative to season2-handoff), "
           "ghosts of TEST bots only (the 27 TEST ghosts; profiles fitted on FIT matches), see docs/season2/notes/gate1.md.  No FIT ghost and no field-average ghost.",
           "test_ghosts": len(test), "real_test_tables": len(tables),
           "targets": {"vpip_mean_over_tables": float(np.mean([t["vpip"] for t in tables])), "pfr_mean_over_tables": float(np.mean([t["pfr"] for t in tables]))},
           "scenarios": scns}
    json.dump(out, open(os.path.join(S2, "pool", "scenarios", "ghost_validate_v0.json"), "w"), indent=1)
    print({k: len(v) for k, v in sets.items()}, out["targets"], len(test))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=300)
    main(ap.parse_args())
