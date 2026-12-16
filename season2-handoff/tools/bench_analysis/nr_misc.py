"""nr_misc: small numbers quoted in next-rungs-spec.md: population priors of the keys, firing rates of the rule-shaped subsets, short-handed share."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import nr_common as C, nr_part1 as P1
spec = json.load(open(C.S2 / "s9data/types_v0.json"))
for k in ("pf_own_vs_rr1|r4", "pf_own_vs_rr1|r6", "pf_own_vs_rr1|r2", "pf_vs_multi_notown|r4", "pf_vs_multi_notown|r6", "fb_flop_p1|hu", "fb_flop_p0|hu", "fb_flop_p1|mw"):
    p = spec["pop"].get(k)
    print("pop", k, p if p is None else {"mean": [round(x, 3) for x in p["mean"]], "c": p["c"]})
base_by = {(r["spec"]["tag"]["seed"], r["spec"]["tag"]["rot"]): r for r in C.base_arm() if r["status"] == "ok"}
for pr in ("squeeze", "stab", "cbet_big", "cbet_small"):
    rows, ms, recs, _ = P1.enrich(pr, base_by)
    alive = sum(m["alive"] for m in ms)
    f = lambda rs: round(100.0 * len(rs) / alive, 2)
    if pr == "squeeze":
        print(pr, "alive", alive, "all", f(rows), "base!=raise", f([r for r in rows if r["base_act"] != "raise"]), "n_players==6 share", round(sum(r["n_players"] == 6 for r in rows) / len(rows), 3),
              "opps<=3", f([r for r in rows if r["base_act"] != "raise" and r["opps"] <= 3]))
    else:
        chk = [r for r in rows if r["base_act"] == "check"]
        print(pr, "alive", alive, "base check", f(chk), "HU", f([r for r in chk if r["opps"] == 1]), "<=2 opps", f([r for r in chk if r["opps"] <= 2]), "flop HU", f([r for r in chk if r["opps"] == 1 and r["street"] == "flop"]),
              "turn", f([r for r in chk if r["street"] == "turn"]))
        hu = [r for r in chk if r["opps"] == 1]
        print("   HU base-check: n", len(hu), "all-fold %.3f" % (sum(r["out"] == "fold" for r in hu) / len(hu)), "delta/att %.0f" % (sum(r["delta"] for r in hu) / len(hu)), "per100 %.2f" % (sum(r["delta"] for r in hu) / (72 * 400)),
              "by street", {s: (len([r for r in hu if r["street"] == s]), round(sum(r["delta"] for r in hu if r["street"] == s) / (72 * 400), 2)) for s in ("flop", "turn")})
