"""Sealed look 1 table, same method and checks as Gate 1 (tools/gate1/gate_table.py: hero key "hero", seats sum to zero, status ok, BB/100 = chips per hand,
4,000-resample bootstrap over seeds, equal-weight family mean).  From season2-handoff/:  .venv/bin/python -m tools.gate1.sealed_table
Runs: house  sealed_sub_skb8_house, sealed_sub_ev2g_house (sealed_one_station, sealed_one_trapper; seeds 301-340)
      container  sealed_skb8_sealed_field, sealed_ev2g_sealed_field (sealed_field; seeds 301-324; written by the other worker)
Reading (EXPERIMENTS.md): "confirms" iff the equal-weight mean of the two family differences has its whole 95% interval above zero AND no scenario is below -5
with its whole interval below zero; otherwise "does not confirm".  PENDING while the container family is incomplete."""
import json, os, sys
from collections import defaultdict
import numpy as np
from tools.gate1 import gate_table as G

HOUSE = ["sealed_one_station", "sealed_one_trapper"]
CONT = ["sealed_field"]
SEEDS = {"house": set(range(301, 341)), "container": set(range(301, 325))}
RIDS = {"house": ("sealed_sub_skb8_house", "sealed_sub_ev2g_house"), "container": ("sealed_skb8_sealed_field", "sealed_ev2g_sealed_field")}
SCN = {"house": HOUSE, "container": CONT}


def main():
    rng = np.random.default_rng(G.BOOT_SEED)
    arms, st, desc, L = {}, {}, {}, []
    P = L.append
    for fam in SCN:
        b, c = (G.Arm([r]) for r in RIDS[fam])
        arms[fam] = (b, c)
        st[fam] = G.family_stats(fam, b, c, SCN[fam], SEEDS[fam], rng)
        desc[fam] = {"skb8": G.arm_desc(b, lambda s, f=fam: SEEDS[f]), "ev2g": G.arm_desc(c, lambda s, f=fam: SEEDS[f])}
    P("## Sealed look 1: ev2g minus skantbot8, BB/100 [95% bootstrap over seeds]")
    P("| family | scenario | seeds | skantbot8 | ev2g | difference [95%] |"); P("|---|---|---|---|---|---|")
    for fam in SCN:
        for s in SCN[fam]:
            r = st[fam]["scenarios"].get(s)
            P("| %s | %s | %d | %+.1f | %+.1f | %s |" % (fam, s, r["n_seeds"], r["base"], r["cand"], G.fmt(r["diff"], r["lo"], r["hi"])) if r else "| %s | %s | 0 | - | - | PENDING |" % (fam, s))
    P(""); P("| row | seeds | skantbot8 level | ev2g level | difference [95%] | bust skantbot8 | bust ev2g | failed |"); P("|---|---|---|---|---|---|---|---|")
    complete = True
    for fam in SCN:
        s_, d = st[fam], desc[fam]
        if "family" in s_ and s_["complete"] and s_["family"]["n_seeds"] == len(SEEDS[fam]):
            f = s_["family"]
            P("| %s | %d | %+.1f | %+.1f | %s | %.3f (%d/%d) | %.3f (%d/%d) | %d |" % (fam, f["n_seeds"], s_["base_level"], s_["cand_level"], G.fmt(f["diff"], f["lo"], f["hi"]),
              d["skb8"]["busts"] / d["skb8"]["matches"], d["skb8"]["busts"], d["skb8"]["matches"], d["ev2g"]["busts"] / d["ev2g"]["matches"], d["ev2g"]["busts"], d["ev2g"]["matches"],
              arms[fam][0].failed + arms[fam][1].failed))
        else:
            complete = False
            P("| %s | %s | - | - | PENDING (%s) | - | - | - |" % (fam, "%d" % s_["family"]["n_seeds"] if "family" in s_ else "0", "run folders incomplete or absent"))
    reading, ov = "PENDING", None
    if complete:
        a1, a2 = (np.asarray(st[f]["seed_diffs"], float) for f in SCN)
        boots = np.zeros(G.NBOOT)
        for a in (a1, a2):
            boots += a[rng.integers(0, len(a), size=(G.NBOOT, len(a)))].mean(axis=1)
        boots /= 2
        ov = (float((a1.mean() + a2.mean()) / 2), float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5)))
        P("| overall (equal-weight mean of the two families) | - | - | - | %s | | | |" % G.fmt(*ov))
        worst = [(st[f]["scenarios"][s]["diff"], s, st[f]["scenarios"][s]) for f in SCN for s in SCN[f]]
        below = [x for x in worst if x[0] < -5 and x[2]["hi"] < 0]
        reading = "confirms" if (ov[1] > 0 and not below) else "does not confirm"
        P(""); P("Worst scenario: %s %s" % (min(worst)[1], G.fmt(min(worst)[0], min(worst)[2]["lo"], min(worst)[2]["hi"])))
    else:
        P("| overall | - | - | - | PENDING |  |  |  |")
    P(""); P("## ev2g counters per 100 hero hands, errors, decision time")
    P("| family | hero hands | re-raise (ev.fired) | steal (evs.fired) | free-check guard | matches w/o counters | hero errors / timeouts (ev2g; skantbot8) | worst decision s | time source |"); P("|---|---|---|---|---|---|---|---|---|")
    for fam in SCN:
        d, b = desc[fam]["ev2g"], desc[fam]["skb8"]
        if not d["matches"]:
            P("| %s | PENDING |||||||" % fam); continue
        h = max(d["hands"], 1)
        P("| %s | %d | %.2f | %.2f | %.3f | %d | %d / %d; %d / %d | %s | %s |" % (fam, d["hands"], 100.0 * d["ctr"]["ev.fired"] / h, 100.0 * d["ctr"]["evs.fired"] / h, 100.0 * d["ctr"]["guard.free_check"] / h,
          d["dbg_missing"], d["errors"], d["timeouts"], b["errors"], b["timeouts"], "-" if d["worst"] is None else "%.4f" % d["worst"], "/".join(sorted(d["time_src"])) or "-"))
    P(""); P("**Reading: %s**" % (reading if ov else "PENDING (container family not complete)"))
    if ov:
        P("(overall %s; scenarios below -5 with whole interval below zero: %s)" % (G.fmt(*ov), [x[1] for x in below] or "none"))
    out = "\n".join(L)
    print(out)
    open(os.path.join(G.S2, "results", "gate1", "sealed_table.md"), "w").write(out + "\n")


if __name__ == "__main__":
    main()
