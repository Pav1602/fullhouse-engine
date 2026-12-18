"""Do the rung tables need a stack-depth dimension, or a cut-off? Existing records only, no new matches. From season2-handoff/:
  nice -n 19 .venv/bin/python results/experiments/ev4/depth_split.py            (writes results/experiments/ev4/depth_split.txt)
Effective stack = the smaller of the hero's and the opponent's stack at the start of the hand, in big blinds (rung one: the opener; steal: the LARGEST stack still to act, and a second
split by the SHORTEST one; re-raise back: the re-raiser X). Buckets: 20 or less, 20-40, 40-70, over 70.

Part A  the fit rows of each rung (crude probes: they act at every trigger, so nothing is selected by the hero's own choice), split by depth:
  rung one       results/experiments/probe_reraise/attempts_P1.csv (house, seeds 1-40) and attempts_R1.csv (reference, 1-20), filtered as results/experiments/ev2/make_tables13.py;
  steal          results/experiments/atlas/attempts_steal_all.csv (seeds 1-20), filtered as results/experiments/ev2/make_steal_tables3.py;
  re-raise back  results/experiments/ev3/runs/meas_probe_min.jsonl.gz (seeds 1-16), rows as results/experiments/ev3/make_rr4_tables2.py.
  Per bucket: rows; share answered by a fold; fold value and continue value as MEASURED in the bucket against the STORED table value for the same rows (rung one: L and K per chip;
  steal: chips; re-raise back: per chip); the value of the probe per row over folding (any two cards); and the table's error per row = measured - stored, taking the answers as they came.
Part B  what the rungs realised when they FIRED in the test arms of this session (seeds 701-720, shifted tables 701-710; builds ev3g, ev4 and ev4p; frozen bundles), by depth:
  firings per 100 hero hands; value per firing over the base action (base fold: net + chips already in, exact; rung one with a base call: net - the table's V_call; re-raise back with a
  base call: over folding, so too high); the same as BB/100 of the match with a 95% interval (bootstrap over (table, seed) clusters, 10,000 draws, seed 7); the share of firings after
  which the hero had no chips left. Also per build and family: the share of hero hands by the hero's own stack, the hero's net per 100 hands at that stack, and the busts.
Chips per hand = BB/100 (big blind 100)."""
import csv, gzip, json, random, sys
from collections import defaultdict
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(S2)); sys.path.insert(0, str(S2 / "results/experiments/ev3")); sys.path.insert(0, str(S2 / "results/experiments/ev11"))
import lib3                                                   # noqa: E402
lib3.R = S2 / "results/experiments/ev4/runs"
from common import BLIND, GUARD_BB                            # noqa: E402
from s9.ev_tables13 import EV13_L, EV13_K, EV13_VCALL         # noqa: E402
from s9.ev_steal_tables import STEAL_GUARD_BB                 # noqa: E402
from s9.ev_steal_tables3 import STEAL_TABLE3                  # noqa: E402
from s9.ev_rr4_tables2 import RR4C_K, RR4C_L                  # noqa: E402
BK = ((20.0, "20 or less"), (40.0, "20-40"), (70.0, "40-70"), (1e12, "over 70"))
OUT = []


def say(*a):
    line = " ".join(str(x) for x in a)
    print(line)
    OUT.append(line)


def bk(bb):
    for i, (hi, _) in enumerate(BK):
        if bb <= hi:
            return i


def se(s1, s2, n):
    """standard error of a mean from the sum, the sum of squares and the count"""
    if n < 2:
        return float("nan")
    v = max(0.0, (s2 - s1 * s1 / n) / (n - 1))
    return (v / n) ** 0.5


def show(title, acc, per_chip):
    say("  " + title)
    for i, (_, name) in enumerate(BK):
        a = acc[i]
        n = int(a["n"])
        if not n:
            say("      %-10s no rows" % name)
            continue
        f, c = int(a["f"]), int(a["c"])
        s = "      %-10s rows %6d  folded %.3f" % (name, n, f / n)
        if f:
            s += "  | fold value: measured %.3f, stored %.3f (x pot)" % (a["f_val"] / a["f_w"], a["f_pred"] / a["f_w"]) if per_chip else "  | fold value: measured %+.0f, stored %+.0f chips" % (a["f_val"] / f, a["f_pred"] / f)
        if c:
            if per_chip:
                s += "  | continue value per chip: measured %+.3f (SE %.3f), stored %+.3f, rows %d, re-raised share %.2f" % (
                    a["c_val"] / a["c_cost"], se(a["c_val"], a["c_val2"], c) / (a["c_cost"] / c), a["c_pred"] / a["c_cost"], c, a["c_raise"] / c)
            else:
                s += "  | continue value: measured %+.0f (SE %.0f), stored %+.0f chips, rows %d, re-raised share %.2f" % (a["c_val"] / c, se(a["c_val"], a["c_val2"], c), a["c_pred"] / c, c, a["c_raise"] / c)
        s += "  | probe value per row %+.0f (SE %.0f); table error per row %+.0f chips" % (a["val"] / n, se(a["val"], a["val2"], n), (a["val"] - a["pred"]) / n)
        if a["allin"]:
            s += "  | hero all-in %.2f" % (a["allin"] / n)
        say(s)


def part_a():
    say("PART A  the fit rows of each rung by effective stack (probes that act at every trigger)")
    # ---- rung one
    for fn, pop in (("attempts_P1.csv", "house, seeds 1-40"), ("attempts_R1.csv", "reference, seeds 1-20")):
        acc = [defaultdict(float) for _ in BK]
        for r in csv.DictReader(open(S2 / "results/experiments/probe_reraise" / fn)):
            if r["opener_response"] == "none" or float(r["opener_stack_bb"]) < GUARD_BB:
                continue
            p, g, b, ot = r["hero_pos"], int(r["group"]), BLIND.get(r["hero_pos"], 0), float(r["open_to"])
            if (g, p) not in EV13_K:
                continue
            pot = (100 + ot) if r["opener_pos"] == "small_blind" else (150 + ot)
            W = pot - b
            rt = r["reraise_to"]
            cost = (float(rt) if rt != "all_in" else float(r["hero_stack_bb"]) * 100) - b
            v = float(r["hero_net_chips"]) + b                 # over folding
            a = acc[bk(min(float(r["hero_stack_bb"]), float(r["opener_stack_bb"])))]
            a["n"] += 1; a["val"] += v; a["val2"] += v * v; a["allin"] += rt == "all_in"
            if r["opener_response"] == "fold":                 # the table's V_fold = L x W is a NET; over folding it is L x W + blind
                a["f"] += 1; a["f_val"] += v - b; a["f_w"] += W; a["f_pred"] += EV13_L[p] * W; a["pred"] += EV13_L[p] * W + b
            else:
                a["c"] += 1; a["c_val"] += v; a["c_val2"] += v * v; a["c_cost"] += cost; a["c_pred"] += EV13_K[(g, p)] * cost; a["pred"] += EV13_K[(g, p)] * cost
                a["c_raise"] += r["opener_response"] == "raise"
        show("RUNG ONE (%s): the minimum re-raise of every lone open; fold value = net / (pot - blind), stored L[seat]; continue value = (net + blind) / chips added, stored K[group, seat]" % pop, acc, True)
    # ---- steal
    RANK = {"SB": 1, "BTN": 2, "CO": 3, "HJ": 4, "UTG": 5}
    for which, label in (("max", "effective stack against the LARGEST stack still to act"), ("min", "effective stack against the SHORTEST stack still to act")):
        accs = defaultdict(lambda: [defaultdict(float) for _ in BK])
        for r in csv.DictReader(open(S2 / "results/experiments/atlas/attempts_steal_all.csv")):
            if r["base_action"] != "fold" or r["kind"] == "no_response" or r["position"] not in RANK:
                continue
            if not r["min_behind_bb"] or float(r["min_behind_bb"]) < STEAL_GUARD_BB:
                continue
            rk, g = RANK[r["position"]], int(r["group"])
            if (g, rk) not in STEAL_TABLE3:
                continue
            _, vf, vc = STEAL_TABLE3[(g, rk)]
            v = float(r["net"]) + (50 if rk == 1 else 0)
            other = float(r["max_behind_bb"]) if which == "max" else float(r["min_behind_bb"])
            a = accs[r["population"]][bk(min(float(r["hero_stack_bb"]), other))]
            a["n"] += 1; a["val"] += v; a["val2"] += v * v
            if r["kind"] == "all_fold":
                a["f"] += 1; a["f_val"] += v; a["f_pred"] += vf; a["f_w"] += 1; a["pred"] += vf
            else:
                a["c"] += 1; a["c_val"] += v; a["c_val2"] += v * v; a["c_pred"] += vc; a["c_cost"] += 1; a["c_raise"] += r["kind"] == "reraised"; a["pred"] += vc
        for pop in ("house", "reference"):
            show("STEAL (%s, seeds 1-20), %s: first-in raise where the base folds; values in chips over folding" % (pop, label), accs[pop], False)
    # ---- re-raise back
    accs = defaultdict(lambda: [defaultdict(float) for _ in BK])
    for line in gzip.open(S2 / "results/experiments/ev3/runs/meas_probe_min.jsonl.gz", "rt"):
        r = json.loads(line)
        pop = "reference" if r["spec"]["tag"]["table"] == "reference_bots" else "house"
        for p in r.get("probe", []):
            if p.get("kind") == "rr4" and p.get("bot") == "hero" and p["base"] in ("fold", "call") and p["our"] not in ("fold", "call", "check") and p.get("x_resp") is not None:
                allin = p["our"] == "all_in"
                to = p["hero_stack"] + p["bet"] if allin else p["our"]
                v, cost = p["net"] + p["bet"], to - p["bet"]
                a = accs[pop][bk(min(p["hero_stack"] + p["bet"], p.get("x_start") or 10 ** 9) / 100.0)]
                a["n"] += 1; a["val"] += v; a["val2"] += v * v; a["allin"] += allin
                if p["x_resp"] == "fold":
                    a["f"] += 1; a["f_val"] += v; a["f_w"] += p["pot"]; a["f_pred"] += RR4C_L * p["pot"]; a["pred"] += RR4C_L * p["pot"]
                else:
                    a["c"] += 1; a["c_val"] += v; a["c_val2"] += v * v; a["c_cost"] += cost; a["c_pred"] += RR4C_K[p["group"]] * cost; a["pred"] += RR4C_K[p["group"]] * cost
                    a["c_raise"] += p["x_resp"] not in ("call",)
    for pop in ("house", "reference"):
        show("RE-RAISE BACK (%s, seeds 1-16): the minimum re-raise back at every trigger; fold value = (net + own bet) / pot; continue value per chip added, stored K[group] (not all-in)" % pop, accs[pop], True)


def boot_sum(num, den, keys):
    """ratio of sums over clusters with a bootstrap interval"""
    if not keys:
        return None
    rnd = random.Random(7)
    pt = sum(num.get(k, 0.0) for k in keys) / sum(den[k] for k in keys)
    bs = []
    for _ in range(10000):
        ks = [keys[rnd.randrange(len(keys))] for _ in keys]
        bs.append(sum(num.get(k, 0.0) for k in ks) / sum(den[k] for k in ks))
    bs.sort()
    return pt, bs[249], bs[9749]


FAM = [("ghost tables", lambda t: t.startswith("develop_ghost_")), ("shifted tables", lambda t: t.startswith("develop_shift")),
       ("house tables", lambda t: t.startswith(("develop_one_", "develop_mixed"))), ("reference table", lambda t: t == "reference_bots")]


def part_b():
    say("\nPART B  what the rungs realised when they fired, test arms of this session (seeds 701-720, shifted 701-710), by effective stack")
    for build, arms in (("ev3g", ["k_ev3g_ghost", "k_ev3g_shift", "k_ev3g_house"]), ("ev4", ["k_ev4_ghost", "k_ev4_shift", "k_ev4_house"]),
                        ("ev4p", ["k_ev4p_ghost", "k_ev4p_shift", "k_ev4p_house"])):
        recs = []
        for n in arms:
            recs += lib3.load(n) or []
        for fam, pred in FAM:
            rr = [r for r in recs if pred(r["spec"]["tag"]["table"])]
            if not rr:
                continue
            hands = defaultdict(int)                            # cluster -> hero hands
            num = defaultdict(lambda: defaultdict(float))       # (rung, bucket) -> cluster -> sum of value
            cnt = defaultdict(lambda: defaultdict(float))       # (rung, bucket) -> [n, busts, sum, sum2]
            own = [defaultdict(float) for _ in BK]              # hero's own stack bucket: hands, net
            own_num = [defaultdict(float) for _ in BK]
            own_den = [defaultdict(float) for _ in BK]
            busts, bust_hand, bust_fired = 0, [], 0
            lost = defaultdict(float)
            for r in rr:
                t = r["spec"]["tag"]
                ck = (t["table"], t["seed"])
                st = {}
                for b, v in r["per_hand_net"].items():
                    c, s = 10000, []
                    for x in v:
                        s.append(c); c += x
                    st[b] = s
                hs, hn = st["hero"], r["per_hand_net"]["hero"]
                bust_at = None
                fired_any = set()
                for x in r.get("probe", []):
                    if x.get("bot") != "hero" or x.get("hand_num") is None:
                        continue
                    k, i = x.get("kind", "rr"), x["hand_num"]
                    if k not in ("rr", "steal", "rr4"):
                        continue
                    asked = (x.get("opp") and not x.get("guard") and x.get("base") in ("fold", "call")) if k == "rr" else (
                        (x.get("opp") and x.get("base") == "fold") if k == "steal" else x.get("base") in ("fold", "call"))
                    if asked or x.get("fired"):
                        j = bk(hs[i] / 100.0)
                        own[j]["asked_" + k] += 1; own[j]["fired_" + k] += bool(x.get("fired"))
                    if x.get("fired"):
                        fired_any.add(i)
                for i, c in enumerate(hs):
                    if c <= 0:
                        break
                    hands[ck] += 1
                    j = bk(c / 100.0)
                    own[j]["hands"] += 1; own[j]["net"] += hn[i]
                    own[j]["hands_f"] += i in fired_any; own[j]["net_f"] += hn[i] if i in fired_any else 0
                    own_num[j][ck] += hn[i]; own_den[j][ck] += 1
                    if c + hn[i] <= 0:
                        bust_at = i
                        own[j]["bust"] += 1; own[j]["bust_f"] += i in fired_any
                if bust_at is not None:
                    busts += 1; bust_hand.append(bust_at)
                    left = 400 - bust_at - 1                        # hands of a 400-hand match the hero did not play (a match stops early once one player holds every chip)
                    lost["all"] += left
                    lost["fired"] += left if bust_at in fired_any else 0
                    lost["short"] += left if hs[bust_at] <= 2000 else 0
                fired_hands = set()
                for x in r.get("probe", []):
                    if x.get("bot") != "hero" or not x.get("fired") or x.get("hand_num") is None:
                        continue
                    k, i = x.get("kind", "rr"), x["hand_num"]
                    if k == "rr":
                        b = BLIND.get(x["pos"], 0)
                        eff = min(hs[i], x.get("opener_start") or 10 ** 9) / 100.0
                        if x["base"] == "fold":
                            v = x["net"] + b
                        else:
                            vc = EV13_VCALL.get((x["group"], x["pos"]))
                            if vc is None:
                                continue
                            v = x["net"] - vc
                        rung = "rung one"
                    elif k == "steal":
                        eff = min(hs[i], max([st[o][i] for o in x.get("behind", []) if o in st] or [10 ** 9])) / 100.0
                        v = x["net"] + (50 if x.get("rank") == 1 else 0)
                        rung = "steal"
                    elif k == "rr4":
                        eff = min(hs[i], x.get("x_start") or 10 ** 9) / 100.0
                        v = x["net"] + x["bet"]
                        rung = "re-raise back"
                    else:
                        continue
                    key = (rung, bk(eff))
                    num[key][ck] += v
                    c = cnt[key]
                    c["n"] += 1; c["s"] += v; c["s2"] += v * v
                    gone = hs[i] + hn[i] <= 0
                    c["bust"] += gone
                    if gone and i not in fired_hands:
                        bust_fired += 1
                    fired_hands.add(i)
            cks = sorted(hands)
            H = sum(hands.values())
            say("\n  %s, %s: %d matches, %d clusters, %d hero hands; the hero lost its whole stack in %d matches (%.0f%%), median hand %s; %d of those busts came in a hand where a rung fired" % (
                build, fam, len(rr), len(cks), H, busts, 100.0 * busts / len(rr), (sorted(bust_hand)[len(bust_hand) // 2] if bust_hand else "-"), bust_fired))
            rate = sum(o["net"] for o in own) / H                 # the hero's chips per hand played on this family
            full = 400.0 * len(rr)
            say("      hands not played after a bust: %.1f%% of the hands of the matches; at the hero's average %+.1f BB/100 while it plays that is %.1f BB/100 of a full match forgone "
                "(%.1f after busts in a hand where a rung fired, %.1f after busts from a stack of 20 BB or less) - an upper figure: it assumes the stack would have earned the average" % (
                    100.0 * lost["all"] / full, rate, lost["all"] * rate / full, lost["fired"] * rate / full, lost["short"] * rate / full))
            for j, (_, name) in enumerate(BK):
                if own[j]["hands"]:
                    b3 = boot_sum(own_num[j], own_den[j], [k for k in cks if own_den[j].get(k)])
                    o = own[j]
                    say("      hero's own stack %-10s %5.1f%% of hero hands, net %+.1f BB/100 [%+.1f, %+.1f] at that stack = %+.1f from the %.0f%% of hands where a rung fired and %+.1f from the rest; "
                        "busts from here %d (%d in a hand where a rung fired); fired / asked: rung one %d/%d (%.0f%%), steal %d/%d (%.0f%%), re-raise back %d/%d (%.0f%%)" % (
                            name, 100.0 * o["hands"] / H, b3[0], b3[1], b3[2], o["net_f"] / o["hands"], 100.0 * o["hands_f"] / o["hands"], (o["net"] - o["net_f"]) / o["hands"],
                            o["bust"], o["bust_f"], o["fired_rr"], o["asked_rr"], 100.0 * o["fired_rr"] / max(1, o["asked_rr"]), o["fired_steal"], o["asked_steal"],
                            100.0 * o["fired_steal"] / max(1, o["asked_steal"]), o["fired_rr4"], o["asked_rr4"], 100.0 * o["fired_rr4"] / max(1, o["asked_rr4"])))
            for rung in ("rung one", "steal", "re-raise back"):
                for j, (_, name) in enumerate(BK):
                    c = cnt.get((rung, j))
                    if not c or not c["n"]:
                        continue
                    b3 = boot_sum(num[(rung, j)], hands, cks)
                    say("      %-13s %-10s firings %6d (%.3f per 100 hands)  value per firing %+7.0f chips (SE %.0f)  = %+.2f BB/100 [%+.2f, %+.2f]  hero out of chips after %.1f%% of them" % (
                        rung, name, c["n"], 100.0 * c["n"] / H, c["s"] / c["n"], se(c["s"], c["s2"], c["n"]), b3[0], b3[1], b3[2], 100.0 * c["bust"] / c["n"]))


part_a()
part_b()
(S2 / "results/experiments/ev4/depth_split.txt").write_text("\n".join(OUT) + "\n")
