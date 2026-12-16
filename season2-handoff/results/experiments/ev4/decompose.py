"""Where does a build's difference from ev3g come from? The paired whole-match difference split exactly by the kind of hand. From season2-handoff/:
  .venv/bin/python results/experiments/ev4/decompose.py
Every hand of the hero is put in one class from the hero's own evidence rows of that match (bench/evcollect.py), by what the hand was BEFORE any corrected rule acted:
  rung one decides    a lone open was faced, the base action was fold or call and ev_reraise was asked (opponent eligible, no guard): v12 in the control, v13 / v13p in the build;
  steal decides       no such row; the hero was first in with a base fold and ev_steal was asked (somebody behind eligible): `on` in the control, v3 in the build (the hand's later
                      re-raise-back decision, if the steal is re-raised, stays in this class);
  re-raise back       neither; the hero's own open was re-raised by one player and ev_rr4 was asked with a base fold or call: `min:ind` in the control, `min:ind:c` in the build;
  other               every other hand: no corrected rule can act, so the arms differ here only through earlier hands (stacks, records) - the noise the whole-match difference carries.
Per (table, seed) cluster: the hero's net over the hands of a class, summed over the six rotations and divided by all 2,400 hands, build minus control; the four classes add up to the paired
match difference of results/experiments/ev4/analyze4.py (the "three classes" of an earlier draft are four now). Intervals: 10,000 bootstrap draws over clusters, seed 7. This reading was added after the whole-match interval of bar C2 was seen;
it is a restriction to the hands the changed rules decide, fixed by the cards and the action before the rule, not a new bar. Writes results/experiments/ev4/decompose.txt."""
import sys
from collections import defaultdict
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(S2 / "results/experiments/ev3"))
import lib3                                                   # noqa: E402
lib3.R = S2 / "results/experiments/ev4/runs"
from lib3 import boot, ci, H                                  # noqa: E402
OUT = []
CLASSES = ("rung one decides", "steal decides", "re-raise back", "other")
FAM = [("shift step 1", lambda t: t.startswith("develop_shift1_")), ("shift step 2", lambda t: t.startswith("develop_shift2_")), ("shift step 3", lambda t: t.startswith("develop_shift3_")),
       ("ghost", lambda t: t.startswith("develop_ghost_")), ("house", lambda t: t.startswith(("develop_one_", "develop_mixed"))), ("reference", lambda t: t == "reference_bots"),
       ("mirror ev3g", lambda t: t == "develop_mirror_ev3g_debug"), ("crude re-raisers", lambda t: t == "develop_mirror_atlas_reraise"), ("defender call", lambda t: t == "develop_mirror_defender_call"),
       ("defender raise", lambda t: t == "develop_mirror_defender_raise"), ("sticky re-raiser", lambda t: t == "develop_mirror_sticky_reraiser"), ("mirror ev2g", lambda t: t == "develop_mirror_ev2g")]


def say(*a):
    line = " ".join(str(x) for x in a)
    print(line)
    OUT.append(line)


def by_class(r):
    """class -> (net, hands) of one match"""
    rr, fi, r4 = set(), set(), set()
    for x in r.get("probe", []):
        if x.get("bot") != "hero" or x.get("hand_num") is None:
            continue
        k = x.get("kind", "rr")
        if k == "rr":
            if x.get("opp") and not x.get("guard") and x.get("base") in ("fold", "call"):
                rr.add(x["hand_num"])
        elif k == "steal":
            if x.get("opp") and x.get("base") == "fold":
                fi.add(x["hand_num"])
        elif k == "rr4":
            if x.get("base") in ("fold", "call"):
                r4.add(x["hand_num"])
    out = {c: [0, 0] for c in CLASSES}
    for i, net in enumerate(r["per_hand_net"]["hero"]):
        c = "rung one decides" if i in rr else ("steal decides" if i in fi else ("re-raise back" if i in r4 else "other"))
        out[c][0] += net
        out[c][1] += 1
    return out


def load(names):
    out = {}
    for n in names:
        for r in lib3.load(n) or []:
            t = r["spec"]["tag"]
            out[(t["table"], t["seed"], t["rot"])] = by_class(r)
    return out


def one(ctrl, arm, label):
    C, A = load(ctrl), load(arm)
    if not C or not A:
        return
    say("\n%s minus ev3g, BB/100 [95%%], by the kind of hand (share of the build's hands)" % label)
    for fam, pred in FAM:
        d = defaultdict(lambda: defaultdict(float))
        nrot = defaultdict(int)
        share = defaultdict(float)
        for k in A:
            if not pred(k[0]) or k not in C:
                continue
            ck = (k[0], k[1])
            nrot[ck] += 1
            for c in CLASSES:
                d[ck][c] += A[k][c][0] - C[k][c][0]
                share[c] += A[k][c][1]
        cks = [k for k in sorted(nrot) if nrot[k] == 6]
        if not cks:
            continue
        tot_h = sum(share.values())
        parts = []
        for c in CLASSES:
            parts.append("%s %s (%.0f%%)" % (c, ci(boot([d[k][c] / (6 * H) for k in cks])), 100.0 * share[c] / tot_h))
        total = ci(boot([sum(d[k].values()) / (6 * H) for k in cks]))
        say("  %-16s %3d clusters  total %s | %s" % (fam, len(cks), total, " | ".join(parts)))


C = ["k_ev3g_shift", "k_ev3g_ghost", "k_ev3g_house", "k_ev3g_mir"]
one(C, ["k_ev4_shift", "k_ev4_ghost", "k_ev4_house", "k_ev4_mir"], "ev4")
one(C, ["k_ev4p_shift", "k_ev4p_ghost", "k_ev4p_house", "k_ev4p_mir"], "ev4p")
one(C, ["a_ev4a", "ar_ev4a"], "ev4a (ev_reraise=v13 alone)")
one(C, ["a_ev4b", "ar_ev4b", "k_ev4b_steal"], "ev4b (ev_steal=v3 alone)")
one(C, ["a_ev4c", "ar_ev4c"], "ev4c (ev_rr4=min:ind:c alone)")
(S2 / "results/experiments/ev4/decompose.txt").write_text("\n".join(OUT) + "\n")
