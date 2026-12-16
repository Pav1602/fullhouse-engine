"""Where the two remaining mirror holes come from: hero atlas_fourbet / atlas_squeeze against five copies of ev3_rr_min_ind_debug, seeds 1-10, versus the control hero base_flags_off on the same deals.
From season2-handoff/:  .venv/bin/python results/experiments/ev3/analyze_holes.py
Contribution of a set S of hands = sum over S of (hero net in this arm - hero net in the control on the same (seed, rotation, hand number); 0 when that hand was not played) / nominal hands (400 per match) -> BB/100 (chips per nominal hand,
BB = 100). The sets are chosen from the arm's own action sequence; they partition the hands, so the contributions add up to the level difference."""
import sys, statistics, collections
sys.path.insert(0, "/home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff/results/experiments/ev3")
from lib3 import *
T = {"develop_mirror_ev3_rr_min_ind_debug"}
BANDS = ((0, 100), (100, 200), (200, 300), (300, 400))


def hands_of(recs):
    """{(seed, rot, hand_num): row} of the hero's hand rows, and {(seed, rot, hand_id): [rr rows of copies]}"""
    H, R = {}, collections.defaultdict(list)
    for r in recs:
        t = r["spec"]["tag"]
        for p in r.get("probe", []):
            if p.get("kind") == "hand":
                H[(t["seed"], t["rot"], p["hand_num"])] = p
            elif p.get("bot") != "hero" and p.get("kind", "rr") == "rr" and p.get("opener") == "hero":
                R[(t["seed"], t["rot"], p["hand_id"])].append(p)
    return H, R


def pf_actions(row):
    return [(b, a, amt) for b, a, amt in row["pf"] if a not in ("small_blind", "big_blind")]


def classify_fourbet(row, rr_rows):
    acts = pf_actions(row)
    rs = [i for i, (b, a, _) in enumerate(acts) if a in ("raise", "all_in")]
    if len(rs) >= 3 and acts[rs[0]][0] == "hero" and acts[rs[1]][0] != "hero" and acts[rs[2]][0] == "hero" and all(a[1] == "fold" for a in acts[:rs[0]]):
        c = acts[rs[1]][0]
        fired = any(p["bot"] == c and p.get("fired") for p in rr_rows)
        ans = next((a for b, a, _ in acts[rs[2] + 1:] if b == c), None)
        return ("a" if fired else "b"), c, ans
    return "c", None, None


def classify_squeeze(row):
    acts = pf_actions(row)
    for i, (b, a, _) in enumerate(acts):
        if b == "hero":
            before = acts[:i]
            raises = [x for x in before if x[1] in ("raise", "all_in")]
            calls = [x for x in before if x[1] == "call"]
            if a in ("raise", "all_in") and len(raises) == 1 and calls:
                opener = raises[0][0]
                after = acts[i + 1:]
                first = {}
                for bb, aa, _ in after:
                    if bb == "hero":
                        break
                    first.setdefault(bb, aa)
                return "s", opener, [x[0] for x in calls], first
            return "c", None, None, None
    return "c", None, None, None


def split(arm, ctrl, kind):
    H, R = hands_of(arm)
    Hc, _ = hands_of(ctrl)
    n_matches = len(arm)
    nominal = 400.0 * n_matches
    keys = set(H) | set(Hc)
    contrib = collections.defaultdict(float)
    band_c = collections.defaultdict(float)
    cnt = collections.Counter()
    rows_by = collections.defaultdict(list)
    for k in keys:
        a, c = H.get(k), Hc.get(k)
        net_a = a["net"] if a else 0
        net_c = c["net"] if c else 0
        if a is None:
            cls, info = "c", None
        elif kind == "fourbet":
            cls, cop, ans = classify_fourbet(a, R.get((k[0], k[1], a["hand_id"]), []))
            info = (cop, ans)
        else:
            cls, op, callers, first = classify_squeeze(a)
            info = (op, callers, first)
        d = net_a - net_c
        contrib[cls] += d
        b = next(i for i, (lo, hi) in enumerate(BANDS) if lo <= k[2] < hi)
        band_c[(cls, b)] += d
        cnt[cls] += 1
        rows_by[cls].append((net_a, net_c, info, k))
    return H, R, contrib, band_c, cnt, rows_by, nominal


def main():
    ctrl = load("h_base_flags_off")
    for arm_name, kind in (("h_atlas_fourbet_debug", "fourbet"), ("h_atlas_squeeze_debug", "squeeze")):
        arm = load(arm_name)
        if arm is None or ctrl is None:
            print(arm_name, "not run"); continue
        assert check(arm) + check(ctrl) == 0
        d = paired(arm, ctrl, T)
        H, R, contrib, band_c, cnt, rows_by, nominal = split(arm, ctrl, kind)
        print("\n### %s minus base_flags_off: %s (level %s vs %s)" % (arm_name, ci(d), f1(level(arm, T)[0]), f1(level(ctrl, T)[0])))
        names = {"a": "(a) copy's light re-raise (rung one fired), hero re-raised back", "b": "(b) copy's ordinary re-raise (rung did not fire), hero re-raised back", "c": "(c) every other hand",
                 "s": "(s) hero squeezed"}
        print("| set | hands | contribution BB/100 | hero mean net | control mean net, same hands | by band 1-100 / 101-200 / 201-300 / 301-400 |\n|---|---|---|---|---|---|")
        for cls in (("a", "b", "c") if kind == "fourbet" else ("s", "c")):
            rs = rows_by.get(cls, [])
            print("| %s | %d | %.1f | %s | %s | %s |" % (names[cls], cnt[cls], contrib[cls] / nominal * 100 / 100 * 100 if False else contrib[cls] / nominal,
                  f1(statistics.fmean(x[0] for x in rs)) if rs else "-", f1(statistics.fmean(x[1] for x in rs)) if rs else "-",
                  " / ".join("%.1f" % (band_c[(cls, b)] / nominal * 4) for b in range(4))))
        print("(contributions are chips per nominal hand = BB/100; the band columns are each band's contribution scaled to a full 400-hand match, so they average to the row)")
        if kind == "fourbet":
            for cls in ("a", "b"):
                ans = collections.Counter(x[2][1] for x in rows_by.get(cls, []))
                n = sum(ans.values())
                print("copy's answer to the hero's re-raise-back, set %s: n %d, %s" % (cls, n, {k: round(v / n, 3) for k, v in ans.items()} if n else {}))
            # per copy: light re-raises sent at the hero (rung one fired), per (match, copy)
            per = collections.defaultdict(list)
            for r in arm:
                t = r["spec"]["tag"]
                for p in r.get("probe", []):
                    if p.get("bot") != "hero" and p.get("kind", "rr") == "rr" and p.get("opener") == "hero" and p.get("fired"):
                        per[(t["seed"], t["rot"], p["bot"])].append(p["hand_num"])
            vals = sorted(len(v) for v in per.values())
            late = sorted(sum(1 for h in v if h >= 300) for v in per.values())
            pairs = 5 * len(arm)
            print("light re-raises (rung one fired) sent at the hero per (match, copy), pairs that sent any: %d of %d; median %.1f, mean %.1f, worst %d; those sent in hands 301-400: median %.1f, worst %d; last firing hand median %d" %
                  (len(vals), pairs, statistics.median(vals), statistics.fmean(vals), vals[-1], statistics.median(late), late[-1], statistics.median(max(v) for v in per.values())))
            tot = [sum(1 for v in per.values() for h in v if lo <= h < hi) for lo, hi in BANDS]
            print("light re-raises by band (all copies, all matches): %s" % tot)
        else:
            rs = rows_by.get("s", [])
            opn = collections.Counter(x[2][2].get(x[2][0]) for x in rs)
            cal = collections.Counter(a for x in rs for c in x[2][1] for a in [x[2][2].get(c)])
            print("opener's first answer to the squeeze:", {k: round(v / len(rs), 3) for k, v in opn.items()}, "| callers' first answers:", {k: round(v / sum(cal.values()), 3) for k, v in cal.items()}, "n", len(rs))
            grp = collections.defaultdict(list)
            for net_a, net_c, (op, callers, first), k in rs:
                o = first.get(op)
                allf = all(first.get(c) == "fold" for c in callers) and o == "fold"
                key = "all fold" if allf else ("opener folded, a caller continued" if o == "fold" else "opener continued")
                grp[key].append(net_a)
            for k, v in grp.items():
                print("  %s: n %d (%.3f), hero mean net %s" % (k, len(v), len(v) / len(rs), f1(statistics.fmean(v))))
            per = collections.Counter()
            for net_a, net_c, (op, callers, first), k in rs:
                per[k[2] // 100] += 1
            print("squeezes by hundred-hand band:", [per[b] for b in range(4)])


main()
