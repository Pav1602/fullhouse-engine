"""Finding 4 (three outcomes: fold, call, raise), offline sizing only; nothing is built. From season2-handoff/:  .venv/bin/python results/experiments/ev4/size_finding4.py
Writes results/experiments/ev4/finding4_sizing.txt.

Part A, the check the audit proposed: does an opponent's CALL share among its continues predict the value of the continue branch? Rows: the fit rows of rung one (stored probe P1, house,
seeds 1-40, and R1, reference, seeds 1-20: the hero re-raised every lone open to the minimum). Per unit (table; opener type; opener): c = calls / continues, and the stored per-chip value of
the continue branch k = (mean hero net when the opener continued + posted blind) / (mean cost), as v13 defines it. Prediction for a unit, from the OTHER units of its population only:
    two outcomes (what v13 does)   k2 = k of the other units' continue rows
    three outcomes                 k3 = c * k_call + (1 - c) * k_raise, the two per-chip values from the other units' rows
Reported: the weighted root-mean-square error of each against the unit's stored k, and what the difference does to the break-even fold rate of a typical spot.

Part B, in chips: replay of rung one on the stored probe arm of results/experiments/ev11/rec_{dev,ref} (arm B, seeds 1-10, the replay of results/experiments/ev4/replay13.py), v13 against the
same rule with the continue branch split:  q_f * L * W + q_c * (-b + Kc * cost) + q_r * (-b + Kr * cost) > threshold,  (q_f, q_c, q_r) = the opener's own answers so far, shrunk with the
usual weight 2 to (0.647, 0.353 * c0, 0.353 * (1 - c0)), c0 = the mean of the two populations' call shares; Kc / Kr by (group, position) for the house when the branch has 10 or more rows, else
by position, reference by position, populations averaged 0.5 / 0.5 as v13. The tables come from P1 / R1, which contain the replayed seeds: in sample, an upper bound, as replay13.py."""
import csv, gzip, json, sys
from collections import defaultdict, Counter
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(S2))
sys.path.insert(0, str(S2 / "results/experiments/ev11"))
from common import BLIND, GUARD_BB                                   # noqa: E402
from s9.ev_tables12 import M_PRIOR12 as M12                          # noqa: E402
from s9.ev_tables13 import EV13_L, EV13_K, EV13_VCALL                # noqa: E402
PR = S2 / "results/experiments/probe_reraise"
OUT = []
mean = lambda v: sum(v) / len(v) if v else float("nan")


def say(*a):
    line = " ".join(str(x) for x in a)
    print(line)
    OUT.append(line)


def load(fn):
    rows = []
    for r in csv.DictReader(open(PR / fn)):
        if r["opener_response"] in ("none", "fold") or float(r["opener_stack_bb"]) < GUARD_BB:
            continue
        b = BLIND.get(r["hero_pos"], 0)
        rt = r["reraise_to"]
        cost = (float(rt) if rt != "all_in" else float(r["hero_stack_bb"]) * 100) - b
        rows.append({"table": r["scenario"], "type": r["opener_type"], "opener": r["opener_id"], "pos": r["hero_pos"], "group": int(r["group"]), "call": r["opener_response"] == "call",
                     "rel": float(r["hero_net_chips"]) + b, "cost": cost})
    return rows


def kper(rows):
    return sum(r["rel"] for r in rows) / sum(r["cost"] for r in rows) if rows else float("nan")


def part_a(pop, rows):
    say("\n%s: %d continue rows, call share %.3f; per chip: all continues %.3f, called %.3f, raised %.3f" % (
        pop, len(rows), mean([r["call"] for r in rows]), kper(rows), kper([r for r in rows if r["call"]]), kper([r for r in rows if not r["call"]])))
    res = {}
    for unit, minrows in (("table", 30), ("type", 30), ("opener", 30)):
        by = defaultdict(list)
        for r in rows:
            by[r[unit]].append(r)
        units = {u: v for u, v in by.items() if len(v) >= minrows}
        if len(units) < 2:
            say("  by %-6s: %d unit(s) with %d or more continue rows: no test" % (unit, len(units), minrows))
            continue
        e2 = e3 = w = 0.0
        lines = []
        cs, ks = [], []
        for u, v in sorted(units.items()):
            rest = [r for x, vv in units.items() if x != u for r in vv]
            c = mean([r["call"] for r in v])
            k = kper(v)
            k2 = kper(rest)
            k3 = c * kper([r for r in rest if r["call"]]) + (1 - c) * kper([r for r in rest if not r["call"]])
            e2 += len(v) * (k2 - k) ** 2; e3 += len(v) * (k3 - k) ** 2; w += len(v)
            cs.append(c); ks.append(k)
            lines.append("      %-34s rows %5d  call share %.2f  stored k %+.3f  two-outcome %+.3f  three-outcome %+.3f" % (str(u)[:34], len(v), c, k, k2, k3))
        mc, mk = mean(cs), mean(ks)
        den = (sum((a - mc) ** 2 for a in cs) * sum((b - mk) ** 2 for b in ks)) ** 0.5
        corr = sum((a - mc) * (b - mk) for a, b in zip(cs, ks)) / den if den > 0 else float("nan")
        say("  by %-6s: %3d units, call share from %.2f to %.2f; RMS error of k: two outcomes %.3f, three outcomes %.3f; correlation of call share with stored k %+.2f" % (
            unit, len(units), min(cs), max(cs), (e2 / w) ** 0.5, (e3 / w) ** 0.5, corr))
        if len(units) <= 12:
            for ln in lines:
                say(ln)
        res[unit] = ((e2 / w) ** 0.5, (e3 / w) ** 0.5, corr, len(units))
    return res


def part_a_steal():
    """The same check on the steal rung's fit rows (results/experiments/atlas/attempts_steal_all.csv, seeds 1-20; base FOLD, shortest stack behind 3 BB or more, as the table generator):
    unit = table within a population; value = hero net of the continue rows (+50 in the small blind), compared within the hero's seat rank so that the mix of seats does not enter."""
    rows = []
    for r in csv.DictReader(open(S2 / "results/experiments/atlas/attempts_steal_all.csv")):
        if r["base_action"] != "fold" or r["kind"] in ("no_response", "all_fold") or not r["min_behind_bb"] or float(r["min_behind_bb"]) < 3:
            continue
        rows.append({"pop": r["population"], "table": r["scenario"], "rank": r["position"], "call": r["kind"] != "reraised", "rel": float(r["net"]) + (50 if r["position"] == "SB" else 0)})
    for pop in ("house", "reference"):
        pr = [r for r in rows if r["pop"] == pop]
        by = defaultdict(list)
        for r in pr:
            by[r["table"]].append(r)
        say("\nSTEAL rung, %s: %d continue rows, call share %.3f; chips: all continues %.0f, called %.0f, re-raised %.0f" % (
            pop, len(pr), mean([r["call"] for r in pr]), mean([r["rel"] for r in pr]), mean([r["rel"] for r in pr if r["call"]]), mean([r["rel"] for r in pr if not r["call"]])))
        if len(by) < 2:
            say("  one table: no test")
            continue
        e2 = e3 = w = 0.0
        cs, ks = [], []
        for u, v in sorted(by.items()):
            rest = [r for x, vv in by.items() if x != u for r in vv]
            p2 = p3 = 0.0
            for rk in sorted({r["rank"] for r in v}):
                mine, oth = [r for r in v if r["rank"] == rk], [r for r in rest if r["rank"] == rk]
                c = mean([r["call"] for r in mine])
                oc, orr = [r["rel"] for r in oth if r["call"]], [r["rel"] for r in oth if not r["call"]]
                p2 += len(mine) * mean([r["rel"] for r in oth])
                p3 += len(mine) * (c * mean(oc) + (1 - c) * (mean(orr) if orr else mean(oc)))
            k, c = mean([r["rel"] for r in v]), mean([r["call"] for r in v])
            p2, p3 = p2 / len(v), p3 / len(v)
            e2 += len(v) * (p2 - k) ** 2; e3 += len(v) * (p3 - k) ** 2; w += len(v)
            cs.append(c); ks.append(k)
            say("      %-22s rows %5d  call share %.2f  stored value %+7.0f  two-outcome %+7.0f  three-outcome %+7.0f" % (u, len(v), c, k, p2, p3))
        say("  by table: %d units, call share from %.2f to %.2f; RMS error in chips: two outcomes %.0f, three outcomes %.0f" % (len(by), min(cs), max(cs), (e2 / w) ** 0.5, (e3 / w) ** 0.5))
    # across the two populations, within the hero's seat rank: each population's stored value from the OTHER population's values
    say("\nSTEAL rung, each population predicted from the OTHER, by the hero's seat (chips; fold value of the table for the bar: results/experiments/ev2/steal_tables3_diag.json is not read, V_fold taken as +150, +100 in the small blind):")
    e2 = e3 = w = 0.0
    for rk in ("SB", "BTN", "CO", "HJ", "UTG"):
        for pop, oth in (("house", "reference"), ("reference", "house")):
            mine = [r for r in rows if r["pop"] == pop and r["rank"] == rk]
            o = [r for r in rows if r["pop"] == oth and r["rank"] == rk]
            oc, orr = [r["rel"] for r in o if r["call"]], [r["rel"] for r in o if not r["call"]]
            if len(mine) < 30 or len(oc) < 10 or len(orr) < 10:
                continue
            c, k = mean([r["call"] for r in mine]), mean([r["rel"] for r in mine])
            p2, p3 = mean([r["rel"] for r in o]), c * mean(oc) + (1 - c) * mean(orr)
            e2 += len(mine) * (p2 - k) ** 2; e3 += len(mine) * (p3 - k) ** 2; w += len(mine)
            vf = 100.0 if rk == "SB" else 150.0
            be = lambda v: max(0.0, -v) / (vf + max(0.0, -v))
            say("      %-4s %-9s rows %5d  call share %.2f  stored %+5.0f  from the other's one value %+5.0f  from its two values %+5.0f   bar: stored %.2f, one value %.2f, two values %.2f; all callers %.2f, all re-raisers %.2f" % (
                rk, pop, len(mine), c, k, p2, p3, be(k), be(p2), be(p3), be(mean(oc)), be(mean(orr))))
    say("  RMS error in chips over these cells: two outcomes %.0f, three outcomes %.0f" % ((e2 / w) ** 0.5, (e3 / w) ** 0.5))


def branch_tables(H, R):
    """Kc, Kr by (group, pos): house cell with 10+ rows of the branch else house position; reference position (else all reference rows); averaged 0.5 / 0.5."""
    out = {}
    for call in (True, False):
        hc, hp, rp = defaultdict(list), defaultdict(list), defaultdict(list)
        for r in H:
            if r["call"] == call:
                hc[(r["group"], r["pos"])].append(r); hp[r["pos"]].append(r)
        for r in R:
            if r["call"] == call:
                rp[r["pos"]].append(r)
        rall = [r for r in R if r["call"] == call]
        t = {}
        for g in range(1, 11):
            for p in hp:
                h = kper(hc[(g, p)]) if len(hc[(g, p)]) >= 10 else kper(hp[p])
                rr = kper(rp[p]) if len(rp[p]) >= 10 else kper(rall)
                t[(g, p)] = 0.5 * h + 0.5 * rr
        out[call] = t
    return out[True], out[False]


def hero_hands(rec, hero):
    s, n = 10000, 0
    for d in rec["per_hand_net"][hero]:
        n += 1; s += d
        if s <= 0:
            break
    return n


def replay(path, label, Kc, Kr, c0):
    BL = {"small_blind": 50, "big_blind": 100}
    names = ("v13", "v13 three outcomes", "v13, true fold rate known", "three outcomes, true mix known")
    out = defaultdict(float); fires = Counter(); hands = 0; differ = Counter()
    recs = [json.loads(l) for l in gzip.open(path, "rt")]
    truth = defaultdict(lambda: [0, 0, 0])                 # opener -> [folds, calls, raises] over the whole arm (for the oracle line only)
    for rec in recs:
        if rec["spec"]["tag"]["arm"] != "B":
            continue
        for x in rec.get("probe", []):
            if x.get("opener_resp") in ("fold", "call", "raise", "all_in"):
                truth[x["opener"]][0 if x["opener_resp"] == "fold" else (1 if x["opener_resp"] == "call" else 2)] += 1
    for rec in recs:
        t = rec["spec"]["tag"]
        if t["arm"] != "B":
            continue
        hands += hero_hands(rec, t["hero"])
        rows = [x for x in rec.get("probe", []) if x.get("pos") is not None and x.get("opener_start") is not None and not x.get("opener_allin") and x.get("base") in ("fold", "call")
                and x.get("opener_resp") in ("fold", "call", "raise", "all_in") and x["opener_start"] >= 600]
        rows.sort(key=lambda x: x["hand_num"])
        cnt = {n: defaultdict(lambda: [0.0, 0.0, 0.0]) for n in names}
        for x in rows:
            pos, g = x["pos"], x["group"]; b = BL.get(pos, 0)
            W = x["pot"] - b; mn = x["min_raise_to"]; mx = x["hero_stack"] + b; amt = mn if mn < mx else mx; cost = amt - b
            op = x["opener"]
            vcall = EV13_VCALL[(g, pos)]
            thr = -b if x["base"] == "fold" else vcall
            hold = thr
            if thr is None:
                continue
            o = 0 if x["opener_resp"] == "fold" else (1 if x["opener_resp"] == "call" else 2)
            vf = EV13_L[pos] * W
            dec = {}
            for name in names:
                f, c, r = cnt[name][op]
                n = f + c + r
                if name == "v13":
                    q = (f + M12 * 2.0) / (n + 2.0)
                    val = q * vf + (1 - q) * (-b + EV13_K[(g, pos)] * cost)
                elif name == "v13 three outcomes":
                    qf, qc, qr = (f + M12 * 2.0) / (n + 2.0), (c + (1 - M12) * c0 * 2.0) / (n + 2.0), (r + (1 - M12) * (1 - c0) * 2.0) / (n + 2.0)
                    val = qf * vf + qc * (-b + Kc[(g, pos)] * cost) + qr * (-b + Kr[(g, pos)] * cost)
                elif name == "v13, true fold rate known":
                    tf, tc, tr = truth[op]; tn = float(tf + tc + tr)
                    val = tf / tn * vf + (1 - tf / tn) * (-b + EV13_K[(g, pos)] * cost)
                else:
                    tf, tc, tr = truth[op]; tn = float(tf + tc + tr)
                    val = tf / tn * vf + tc / tn * (-b + Kc[(g, pos)] * cost) + tr / tn * (-b + Kr[(g, pos)] * cost)
                fire = val > thr
                dec[name] = fire
                out[name] += x["net"] if fire else hold
                if fire:
                    fires[name] += 1
                    cnt[name][op][o] += 1
            out["never"] += hold
            if dec["v13"] != dec["v13 three outcomes"]:
                differ["three fires, v13 holds" if dec["v13 three outcomes"] else "v13 fires, three holds"] += 1
    say("  %s, hero hands %d" % (label, hands))
    for name in names:
        say("     %-32s fires per 100 hands %5.2f   BB/100 against never firing %+6.2f" % (name, 100.0 * fires[name] / hands, (out[name] - out["never"]) / hands))
    say("     three outcomes minus v13: %+.2f BB/100; decisions that differ per 100 hands: %s" % (
        (out["v13 three outcomes"] - out["v13"]) / hands, ", ".join("%s %.2f" % (k, 100.0 * v / hands) for k, v in sorted(differ.items())) or "none"))
    return (out["v13 three outcomes"] - out["v13"]) / hands, (out[names[3]] - out[names[2]]) / hands


def main():
    H, R = load("attempts_P1.csv"), load("attempts_R1.csv")
    say("Part A. Does the call share among continues predict the stored per-chip value of the continue branch? (fit rows of rung one; units with 30 or more continue rows; each unit predicted from the others)")
    part_a("HOUSE (P1, seeds 1-40)", H)
    part_a("REFERENCE (R1, seeds 1-20)", R)
    both = H + R
    say("\nacross the two populations (%d + %d continue rows): call share %.3f against %.3f, per chip %.3f against %.3f" % (
        len(H), len(R), mean([r["call"] for r in H]), mean([r["call"] for r in R]), kper(H), kper(R)))
    kc_h, kr_h, kc_r, kr_r = kper([r for r in H if r["call"]]), kper([r for r in H if not r["call"]]), kper([r for r in R if r["call"]]), kper([r for r in R if not r["call"]])
    say("   predicting each population from the OTHER: house stored %.3f, from reference's two values and house's call share %.3f, from reference's one value %.3f;" % (
        kper(H), mean([r["call"] for r in H]) * kc_r + (1 - mean([r["call"] for r in H])) * kr_r, kper(R)))
    say("                                              reference stored %.3f, from house's two values and reference's call share %.3f, from house's one value %.3f" % (
        kper(R), mean([r["call"] for r in R]) * kc_h + (1 - mean([r["call"] for r in R])) * kr_h, kper(H)))
    # what a difference in k does to the bar: a typical spot (button against a cutoff open to 250: W = 400, minimum re-raise to 400, cost 400, no blind posted)
    W, cost, L = 400.0, 400.0, EV13_L["button"]
    be = lambda k: (-k * cost) / (L * W - k * cost)
    say("   break-even fold rate of a typical spot (button, W 400, cost 400): all-call opponent %.3f, all-raise opponent %.3f, house mix %.3f, reference mix %.3f, v13's 50/50 value %.3f" % (
        be(0.5 * kc_h + 0.5 * kc_r), be(0.5 * kr_h + 0.5 * kr_r), be(kper(H)), be(kper(R)), be(0.5 * kper(H) + 0.5 * kper(R))))
    part_a_steal()
    Kc, Kr = branch_tables(H, R)
    c0 = 0.5 * mean([r["call"] for r in H]) + 0.5 * mean([r["call"] for r in R])
    say("\nPart B. Replay in chips (arm B of ev11 rec_dev / rec_ref, seeds 1-10; tables in sample). Prior call share among continues c0 = %.3f" % c0)
    dh = replay(S2 / "results/experiments/ev11/rec_dev/matches.jsonl.gz", "HOUSE (five develop tables)", Kc, Kr, c0)
    dr = replay(S2 / "results/experiments/ev11/rec_ref/matches.jsonl.gz", "REFERENCE bots", Kc, Kr, c0)
    say("\nSizing: three outcomes minus v13, learning as it plays: house %+.2f, reference %+.2f BB/100; with every opener's true frequencies known from the first hand (three outcomes minus two): house %+.2f, reference %+.2f." % (dh[0], dr[0], dh[1], dr[1]))
    (S2 / "results/experiments/ev4/finding4_sizing.txt").write_text("\n".join(OUT) + "\n")


main()
