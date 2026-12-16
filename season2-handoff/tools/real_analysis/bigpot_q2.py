"""Q2: preflop all-ins that reached showdown: hands shown by role / shover stack / table size.
Run: .venv/bin/python -m tools.real_analysis.bigpot_q2"""
import csv, os
from collections import Counter, defaultdict
from tools.real_analysis.bigpot_common import *

D, META = load()
RK = preflop_rank()   # class -> (eq vs random, cumulative top %, rank)


def bucket(bb):
    return "<15" if bb < 15 else ("15-40" if bb < 40 else ("40-100" if bb <= 100 else ">100"))


def events():
    ev = []
    for d in D:
        h = d["h"]
        if not d["sd"]:
            continue
        pre = [a for a in h.acts if a.street == 0]
        first = None; shoves = []
        for a in pre:
            if a.action in ("small_blind", "big_blind"):
                continue
            if a.all_in_after and a.put > 0 and is_aggr(a):
                shoves.append(a)
        if not shoves:
            continue
        s1 = shoves[0]
        # callers: showdown players who are not shovers, and who put chips in after the first shove (called it)
        idx1 = s1.idx
        shover_ids = {a.bot_id for a in shoves}
        callers = {a.bot_id for a in pre if a.idx > idx1 and a.action in ("call", "all_in") and a.put > 0 and a.bot_id not in shover_ids}
        # a short all-in call (all_in not aggressive) counts as caller; a bot that shoved is never a caller
        for b, cards in h.revealed.items():
            role = None
            if b == s1.bot_id:
                role = "first_shove"; stk = s1.stack_before
            elif b in shover_ids:
                a = [x for x in shoves if x.bot_id == b][0]; role = "re_shove"; stk = a.stack_before
            elif b in callers:
                role = "caller"; stk = s1.stack_before
            else:
                continue
            ev.append(dict(mid=d["mid"], hn=d["hn"], bot=b, role=role, shover_stack_bb=round(stk / BB, 1), bucket=bucket(stk / BB),
                           n=d["n"], cls=hole_class(cards), tracked=d["tracked"], ours=is_ours(b), n_showdown=len(h.revealed),
                           nshoves=len(shoves)))
    return ev


def summarize(rows, label):
    n = len(rows)
    if n < 1:
        return None
    pcts = sorted(RK[r["cls"]][1] for r in rows)
    q = lambda p: pcts[min(n - 1, int(p * n))]
    top10 = sum(p <= 10 for p in pcts) / n
    return dict(label=label, n=n, median=round(q(0.5), 1), p75=round(q(0.75), 1), p90=round(q(0.9), 1), share_top10=round(100 * top10), share_top20=round(100 * sum(p <= 20 for p in pcts) / n),
                mean_eq=round(sum(RK[r["cls"]][0] for r in rows) / n, 3))


if __name__ == "__main__":
    ev = events()
    print("preflop all-in showdown player-events", len(ev), Counter(e["role"] for e in ev), "hands", len({(e["mid"], e["hn"]) for e in ev}))
    print("shove-hands with >2 showdown players", sum(1 for k in {(e['mid'], e['hn'], e['n_showdown']) for e in ev} if k[2] > 2))
    with open(os.path.join(AN, "bigpot_q2_events.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(ev[0])); w.writeheader(); w.writerows(ev)
    out = []
    print("\nrole x stack bucket (tracked matches only for the bucket); pct = top-% of all 1326 starting combos (cumulative, hand's own class edge)")
    trk = [e for e in ev if e["tracked"]]
    print("tracked events", len(trk), "of", len(ev))
    for role in ("first_shove", "re_shove", "caller"):
        for bk in ("<15", "15-40", "40-100", ">100", "all"):
            rows = [e for e in trk if e["role"] == role and (bk == "all" or e["bucket"] == bk)]
            s = summarize(rows, f"{role}|{bk}")
            if s:
                out.append(dict(s, role=role, bucket=bk, ts="all")); print(s)
    print("\nrole x table size (all matches, any stack)")
    for role in ("first_shove", "re_shove", "caller"):
        for lab, ns in (("6-5", (6, 5)), ("4-3", (4, 3)), ("2", (2,))):
            rows = [e for e in ev if e["role"] == role and e["n"] in ns]
            s = summarize(rows, f"{role}|ts{lab}")
            if s:
                out.append(dict(s, role=role, bucket="all", ts=lab)); print(s)
    print("\nrole x bucket x table size (tracked)")
    for role in ("first_shove", "caller"):
        for bk in ("<15", "15-40", "40-100", ">100"):
            for lab, ns in (("6-5", (6, 5)), ("4-3", (4, 3)), ("2", (2,))):
                rows = [e for e in trk if e["role"] == role and e["bucket"] == bk and e["n"] in ns]
                s = summarize(rows, f"{role}|{bk}|ts{lab}")
                if s and s["n"] >= 5:
                    out.append(dict(s, role=role, bucket=bk, ts=lab)); print(s)
    with open(os.path.join(AN, "bigpot_q2_ranges.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["role", "bucket", "ts", "n", "median", "p75", "p90", "share_top10", "share_top20", "mean_eq", "label"]); w.writeheader()
        for r in out:
            w.writerow({k: r[k] for k in w.fieldnames})
    # weakest hands seen
    print("\nweakest hands (by rank) per role, with counts; and share of events that are below the top 50% of hands")
    wk = []
    for role in ("first_shove", "re_shove", "caller"):
        rows = [e for e in ev if e["role"] == role]
        c = Counter(e["cls"] for e in rows)
        worst = sorted(c, key=lambda k: -RK[k][2])[:10]
        print(role, len(rows), "weakest:", [(k, c[k], round(RK[k][1])) for k in worst])
        print("   share in bottom half of hands (cum top pct > 50): %.1f%%; >70: %.1f%%" % (100 * sum(RK[e['cls']][1] > 50 for e in rows) / len(rows), 100 * sum(RK[e['cls']][1] > 70 for e in rows) / len(rows)))
        for k in sorted(c, key=lambda k: -RK[k][2]):
            wk.append([role, k, c[k], RK[k][2], round(RK[k][1], 1)])
    with open(os.path.join(AN, "bigpot_q2_hand_counts.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["role", "cls", "count", "rank", "top_pct_cum"]); w.writerows(wk)
    # share of all-in events that were AA..: pairs vs aces
    for role in ("first_shove", "caller"):
        rows = [e for e in ev if e["role"] == role]
        c = Counter(e["cls"] for e in rows)
        print(role, "top classes", c.most_common(12))
    # ours
    mine = [e for e in ev if e["ours"]]
    print("\nours:", len(mine), Counter(e["role"] for e in mine), Counter(e["cls"] for e in mine).most_common(12))
