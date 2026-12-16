"""What do the re-raises that only v13 makes earn? A sharper reading of bar C2 than the whole-match difference. From season2-handoff/:  .venv/bin/python results/experiments/ev4/newfires.py
Rows: the hero's evidence rows of rung one (bench/evcollect.py: every lone open the rule was asked about, with the fold estimate it used, the base action, what was done and the hand's net)
in two arms on the same tables, seeds and decks: the control (ev3g, v1.2) and a build with v13. A row is a NEW spot when v13's values fire at the row's estimate and v1.2's hold, an OLD spot
when both fire. In the v13 arm a NEW spot was re-raised; in the control arm the base action was played. So, per family of tables:
    gain per NEW spot = mean net of NEW spots in the v13 arm - mean net of NEW spots in the control arm (measured, both sides; split by the base action),
    BB/100 = the same difference of sums per hero hand, bootstrap over (table, seed) clusters, both arms resampled together (10,000 draws, seed 7).
OLD spots are re-raised in both arms and should differ by nothing: the check of the method. Same-hand results only: later hands are not in it.
A re-raise changes the opener's record, so a spot can change class between the arms; "ANY rule fires" (NEW, OLD or v12 only) and "EVERY lone open asked" (every row the rule classed, fired
or not) do not depend on the class and carry the whole effect of the rule on these hands, with more noise.
Also printed: how often the offline classing agrees with what the bot did. Writes results/experiments/ev4/newfires.txt."""
import random, statistics, sys
from collections import defaultdict
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(S2)); sys.path.insert(0, str(S2 / "results/experiments/ev3"))
import lib3                                                   # noqa: E402
lib3.R = S2 / "results/experiments/ev4/runs"
from lib3 import alive                                        # noqa: E402
from s9.ev_tables12 import EV_TABLE12 as T12                  # noqa: E402
from s9.ev_tables13 import EV13_L, EV13_K, EV13_VCALL         # noqa: E402
BL = {"small_blind": 50, "big_blind": 100}
OUT = []
FAM = [("shift1", lambda t: t.startswith("develop_shift1_")), ("shift2", lambda t: t.startswith("develop_shift2_")), ("shift3", lambda t: t.startswith("develop_shift3_")),
       ("ghost", lambda t: t.startswith("develop_ghost_")), ("house", lambda t: t.startswith(("develop_one_", "develop_mixed"))), ("reference", lambda t: t == "reference_bots")]


def say(*a):
    line = " ".join(str(x) for x in a)
    print(line)
    OUT.append(line)


def classify(x):
    """(v12 fires, v13 fires) at the row's own estimate, or None."""
    pos, g = x.get("pos"), x.get("group")
    cell = T12.get((g, pos))
    if cell is None or x.get("p_milli") is None or x.get("base") not in ("fold", "call") or (g, pos) not in EV13_K:
        return None
    b = BL.get(pos, 0)
    q = x["p_milli"] / 1000.0
    mn, mx = x["min_raise_to"], x["hero_stack"] + b
    amt = mn if mn < mx else mx
    W, cost = x["pot"] - b, amt - b
    if W <= 0 or cost <= 0:
        return None
    thr12 = 0.0 if x["base"] == "fold" else cell[5]
    thr13 = -b if x["base"] == "fold" else EV13_VCALL.get((g, pos))
    f12 = thr12 is not None and q * (cell[1] * W / cell[3]) + (1 - q) * (cell[2] * cost / cell[4]) > thr12
    f13 = thr13 is not None and q * EV13_L[pos] * W + (1 - q) * (-b + EV13_K[(g, pos)] * cost) > thr13
    return f12, f13


def spots(recs, pred, v13):
    """cluster -> {kind: [sum net, rows]}, cluster -> hero hands, agreement counts"""
    cl, hh = defaultdict(lambda: defaultdict(lambda: [0.0, 0])), defaultdict(int)
    agree = [0, 0]
    for r in recs:
        t = r["spec"]["tag"]
        if not pred(t["table"]):
            continue
        ck = (t["table"], t["seed"])
        hh[ck] += sum(alive(r))
        for x in r.get("probe", []):
            if x.get("bot") != "hero" or x.get("kind", "rr") != "rr" or not x.get("opp") or x.get("guard"):
                continue
            c = classify(x)
            if c is None:
                continue
            f12, f13 = c
            agree[1] += 1
            agree[0] += bool(x.get("fired")) == (f13 if v13 else f12)
            kind = ("NEW" if (f13 and not f12) else "OLD" if (f13 and f12) else "v12 only" if f12 else None)
            keys = ["EVERY lone open asked"]
            if kind is not None:
                keys += [kind + ", base " + x["base"], kind + ", all", "ANY rule fires"]
            for k in keys:
                cl[ck][k][0] += x["net"]; cl[ck][k][1] += 1
    return cl, hh, agree


def one(ctrl_names, arm_names, label):
    C, A = [], []
    for n in ctrl_names:
        C += lib3.load(n) or []
    for n in arm_names:
        A += lib3.load(n) or []
    if not C or not A:
        return
    say("\n%s (arms %s) against the control (arms %s)" % (label, ", ".join(arm_names), ", ".join(ctrl_names)))
    for fam, pred in FAM:
        a, ha, ag_a = spots(A, pred, True)
        c, hc, ag_c = spots(C, pred, False)
        cks = sorted(set(ha) & set(hc))
        if not cks:
            continue
        say("  %-9s %d clusters; hero hands %d and %d; offline classing agrees with the bot on %.1f%% (v13 arm) and %.1f%% (control) of rows" % (
            fam, len(cks), sum(ha[k] for k in cks), sum(hc[k] for k in cks), 100.0 * ag_a[0] / max(1, ag_a[1]), 100.0 * ag_c[0] / max(1, ag_c[1])))
        for kind in ("NEW, base fold", "NEW, base call", "NEW, all", "OLD, all", "v12 only, all", "ANY rule fires", "EVERY lone open asked"):
            def stat(keys):
                sa = sum(a[k][kind][0] for k in keys); na = sum(a[k][kind][1] for k in keys); hha = sum(ha[k] for k in keys)
                sc = sum(c[k][kind][0] for k in keys); nc = sum(c[k][kind][1] for k in keys); hhc = sum(hc[k] for k in keys)
                return sa / hha - sc / hhc, na, nc, (sa / na if na else float("nan")), (sc / nc if nc else float("nan")), 100.0 * na / hha, 100.0 * nc / hhc
            d, na, nc, ma, mc, ra, rc = stat(cks)
            if na + nc == 0:
                continue
            rnd = random.Random(7)
            bs = sorted(stat([cks[rnd.randrange(len(cks))] for _ in cks])[0] for _ in range(10000))
            say("      %-22s v13 arm: %5d spots (%.2f per 100 hands), mean net %+7.1f | control: %5d spots (%.2f), mean net %+7.1f | difference %+.2f BB/100 [%+.2f, %+.2f]" % (
                kind, na, ra, ma, nc, rc, mc, d, bs[249], bs[9749]))


one(["k_ev3g_shift", "k_ev3g_ghost", "k_ev3g_house"], ["k_ev4_shift", "k_ev4_ghost", "k_ev4_house"], "ev4 (v13)")
one(["k_ev3g_shift", "k_ev3g_ghost", "k_ev3g_house"], ["k_ev4p_shift", "k_ev4p_ghost", "k_ev4p_house"], "ev4p (v13p)")
one(["k_ev3g_ghost", "k_ev3g_house"], ["a_ev4a", "ar_ev4a"], "ev4a (v13 alone; house and ghost tables on seeds 701-710)")
(S2 / "results/experiments/ev4/newfires.txt").write_text("\n".join(OUT) + "\n")
