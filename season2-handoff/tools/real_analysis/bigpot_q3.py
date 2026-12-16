"""Q3: equity when stacks went in, per player and per bot; luck; relation to match results.
Run: .venv/bin/python -m tools.real_analysis.bigpot_q3   (writes bigpot_allin_events.csv, bigpot_bot_equity.csv)"""
import csv, os, random, statistics as st
from collections import Counter, defaultdict
from tools.real_analysis.bigpot_common import *

D, META = load()
OUT_EV = os.path.join(AN, "bigpot_allin_events.csv")


def all_in_events():
    rows = []
    for d in D:
        h = d["h"]
        if not d["sd"] or d["first_allin_street"] is None:
            continue
        s = d["first_allin_street"]
        sd_players = list(h.revealed)
        # the all-in moment must still involve >=2 showdown players: all revealed players are alive at the end
        board = street_board(h.board, s)
        acts_s = [a for a in h.acts if a.street == s]
        later_bets = any(a.street > s and a.put > 0 for a in h.acts)
        # last aggressor on street s among showdown players
        la = [a for a in acts_s if is_aggr(a) and a.bot_id in h.revealed and a.action != "big_blind" and a.action != "small_blind"]
        aggr = la[-1].bot_id if la else None
        # price paid by callers: chips they put on street s; pot before the last aggressive action
        exp_pay, share = event_equity(d, board)
        for b in sd_players:
            role = "aggressor" if b == aggr else ("caller" if aggr else "none")
            rows.append(dict(mid=d["mid"], hn=d["hn"], bot=b, ours=is_ours(b), street=s, n=d["n"], nsd=len(sd_players), role=role,
                             equity=round(share[b], 4), exp_pay=round(exp_pay[b], 1), contrib=d["contrib"][b], pay=d["pay"].get(b, 0),
                             actual_net=d["pay"].get(b, 0) - d["contrib"][b], exp_net=round(exp_pay[b] - d["contrib"][b], 1),
                             later_bets=later_bets, contested=d["contested"], cls=hole_class(h.revealed[b]), tracked=d["tracked"],
                             start_stack=d["start"][b]))
    return rows


def rank(x):
    o = sorted(range(len(x)), key=lambda i: x[i]); r = [0.0] * len(x); i = 0
    while i < len(o):
        j = i
        while j + 1 < len(o) and x[o[j + 1]] == x[o[i]]:
            j += 1
        for k in range(i, j + 1):
            r[o[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def spearman(x, y):
    if len(x) < 4:
        return float("nan")
    rx, ry = rank(x), rank(y)
    mx, my = st.mean(rx), st.mean(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = (sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry)) ** 0.5
    return num / den if den else float("nan")


if __name__ == "__main__":
    ev = all_in_events()
    print("showdown all-in player-events", len(ev), "hands", len({(e['mid'], e['hn']) for e in ev}))
    print("roles", Counter(e["role"] for e in ev), "later_bets", sum(e["later_bets"] for e in ev), "streets", Counter(e["street"] for e in ev))
    with open(OUT_EV, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(ev[0])); w.writeheader(); w.writerows(ev)
    # sanity: equities in a hand sum to ~1; overall mean equity 1/n; luck sums
    byh = defaultdict(float)
    for e in ev:
        byh[(e["mid"], e["hn"])] += e["equity"]
    print("equity sums per hand: min %.3f max %.3f" % (min(byh.values()), max(byh.values())))
    clean = [e for e in ev if not e["later_bets"]]
    print("clean events (no chips after all-in street)", len(clean), "sum actual_net %.0f  sum exp_net %.0f" % (sum(e["actual_net"] for e in clean), sum(e["exp_net"] for e in clean)))
    # field summary
    for role in ("aggressor", "caller", "none"):
        r = [e for e in ev if e["role"] == role]
        if r:
            print(role, len(r), "mean equity %.3f" % st.mean(e["equity"] for e in r), " heads-up only: %.3f" % st.mean([e["equity"] for e in r if e["nsd"] == 2] or [0]))
    for s in (0, 1, 2, 3):
        for role in ("aggressor", "caller"):
            r = [e for e in ev if e["role"] == role and e["street"] == s and e["nsd"] == 2]
            if r:
                print(" street", s, role, len(r), "mean equity (HU) %.3f" % st.mean(e["equity"] for e in r))
    # per bot
    names = {}
    score = defaultdict(list)
    for mid, m in META.items():
        for b, f in m["fin"].items():
            score[b].append(f - 10000)
        names.update({b: n for b, n in m["names"].items() if n})
    bots = defaultdict(list)
    for e in ev:
        bots[e["bot"]].append(e)
    # frequency measures for same bots (bot-level, computed by bigpot_q5 style from D)
    hands_n = Counter(); vp = Counter(); pf = Counter(); allin_h = Counter()
    for d in D:
        h = d["h"]
        pre_v, pre_r, ai = set(), set(), set()
        for a in h.acts:
            if a.street == 0 and a.action in ("call", "raise", "all_in") and a.put > 0:
                pre_v.add(a.bot_id)
            if a.street == 0 and is_aggr(a):
                pre_r.add(a.bot_id)
            if a.all_in_after and a.put > 0 and a.action not in ("small_blind", "big_blind"):
                ai.add(a.bot_id)
        for b in d["start"]:
            hands_n[b] += 1
            vp[b] += b in pre_v; pf[b] += b in pre_r; allin_h[b] += b in ai
    rows = []
    for b, E in bots.items():
        n = len(E)
        A = [e for e in E if e["role"] == "aggressor"]; K = [e for e in E if e["role"] == "caller"]
        Cl = [e for e in E if not e["later_bets"]]
        rows.append(dict(bot=b[:8], name=names.get(b, ""), ours=is_ours(b), events=n, n_aggr=len(A), n_call=len(K),
                         eq_all=round(st.mean(e["equity"] for e in E), 3),
                         eq_aggr=round(st.mean(e["equity"] for e in A), 3) if A else "", eq_call=round(st.mean(e["equity"] for e in K), 3) if K else "",
                         clean=len(Cl), actual_net=sum(e["actual_net"] for e in Cl), exp_net=round(sum(e["exp_net"] for e in Cl)),
                         luck_per_event=round((sum(e["actual_net"] for e in Cl) - sum(e["exp_net"] for e in Cl)) / max(1, len(Cl))),
                         ev_per_event=round(sum(e["exp_net"] for e in Cl) / max(1, len(Cl))),
                         matches=len(score[b]), mean_score=round(st.mean(score[b])), hands=hands_n[b], vpip=round(vp[b] / hands_n[b], 3),
                         pfr=round(pf[b] / hands_n[b], 3), allin_rate=round(allin_h[b] / hands_n[b], 4), full_id=b))
    rows.sort(key=lambda r: -r["events"])
    with open(os.path.join(AN, "bigpot_bot_equity.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    R = [r for r in rows if r["events"] >= 8]
    print("\nbots with >=8 events:", len(R), "of", len(rows), "; events covered", sum(r["events"] for r in R), "of", len(ev))
    sd_eq = st.pstdev([r["eq_all"] for r in R]); print("sd of bot mean equity %.3f ; expected sampling sd ~ %.3f" % (sd_eq, (0.5 * 0.5 / 3) ** 0.5 / (st.mean(r["events"] for r in R)) ** 0.5))
    print("mean equity of bots: %.3f; median events %d" % (st.mean(r["eq_all"] for r in R), st.median(r["events"] for r in R)))
    for r in sorted(R, key=lambda r: -r["eq_all"])[:6] + sorted(R, key=lambda r: r["eq_all"])[:6]:
        print({k: r[k] for k in ("bot", "name", "events", "eq_all", "eq_aggr", "eq_call", "luck_per_event", "ev_per_event", "mean_score", "matches")})
    rng = random.Random(3)
    def boot(xs, ys, B=2000):
        n = len(xs); out = []
        for _ in range(B):
            idx = [rng.randrange(n) for _ in range(n)]
            out.append(spearman([xs[i] for i in idx], [ys[i] for i in idx]))
        out = sorted(v for v in out if v == v)
        return out[int(0.025 * len(out))], out[int(0.975 * len(out))]
    print("\nSpearman with mean match score (bot level); 95% bootstrap over bots")
    sc = [r["mean_score"] for r in R]
    for lab, key in (("equity all", "eq_all"), ("equity as aggressor", "eq_aggr"), ("equity as caller", "eq_call"), ("EV per event", "ev_per_event"), ("luck per event", "luck_per_event"),
                     ("VPIP", "vpip"), ("PFR", "pfr"), ("all-in rate/hand", "allin_rate"), ("events (count)", "events")):
        sub = [r for r in R if r[key] != ""]
        x = [r[key] for r in sub]; y = [r["mean_score"] for r in sub]
        lo, hi = boot(x, y, 800)
        print("  %-22s n=%3d rho=%+.2f  (%.2f, %.2f)" % (lab, len(sub), spearman(x, y), lo, hi))
    # restricted: 5+ matches? bots with >=15 events
    R2 = [r for r in R if r["events"] >= 15]
    print("  bots>=15 events:", len(R2), "equity rho %+.2f, ev rho %+.2f, vpip %+.2f" % (spearman([r["eq_all"] for r in R2], [r["mean_score"] for r in R2]), spearman([r["ev_per_event"] for r in R2], [r["mean_score"] for r in R2]), spearman([r["vpip"] for r in R2], [r["mean_score"] for r in R2])))
    print("\nours:", [(r["bot"], r["events"], r["eq_all"], r["eq_aggr"], r["eq_call"], r["luck_per_event"], r["actual_net"], r["exp_net"]) for r in rows if r["ours"]])

    # ---------------- robustness: remove each bot's own busting all-in (outcome-selected), noise-adjusted spread
    print("\n--- robustness ---")
    busted = set()
    for d in D:
        for b, s0 in d["start"].items():
            if s0 > 0 and d["h"].stack_end.get(b, 1) == 0:
                busted.add((d["mid"], d["hn"], b))
    ev2 = [e for e in ev if (e["mid"], e["hn"], e["bot"]) not in busted]
    print("events dropped (the all-in in which the bot lost its stack):", len(ev) - len(ev2))
    b2 = defaultdict(list)
    for e in ev2:
        b2[e["bot"]].append(e)
    R3 = []
    for r in R:
        E = b2.get(r["full_id"], [])
        if len(E) >= 6:
            R3.append(dict(r, eq_ex=st.mean(e["equity"] for e in E), n_ex=len(E)))
    sc3 = [r["mean_score"] for r in R3]
    print("bots with >=6 events after dropping bust events:", len(R3))
    lo, hi = boot([r["eq_ex"] for r in R3], sc3, 800)
    print("  equity (ex bust event) rho %+.2f (%.2f, %.2f)   VPIP rho %+.2f   PFR rho %+.2f" % (spearman([r["eq_ex"] for r in R3], sc3), lo, hi, spearman([r["vpip"] for r in R3], sc3), spearman([r["pfr"] for r in R3], sc3)))
    # same, using only events in the first 150 hands of each match, score as outcome
    ev3 = [e for e in ev2 if e["hn"] < 150]
    b3 = defaultdict(list)
    for e in ev3:
        b3[e["bot"]].append(e)
    R4 = [dict(r, eq_early=st.mean(e["equity"] for e in b3[r["full_id"]])) for r in R if len(b3.get(r["full_id"], [])) >= 4]
    print("  early (hand<150, ex bust) events, bots with >=4: n=%d rho %+.2f" % (len(R4), spearman([r["eq_early"] for r in R4], [r["mean_score"] for r in R4])))
    # noise: within-bot variance of equity per event / n
    nv = st.mean([st.pvariance([e["equity"] for e in bots[r["full_id"]]]) / r["events"] for r in R])
    tv = st.pvariance([r["eq_all"] for r in R])
    print("  var of bot means %.4f, mean sampling var %.4f -> true sd %.3f (observed sd %.3f)" % (tv, nv, max(0, tv - nv) ** 0.5, tv ** 0.5))
    # luck vs ev
    print("  all bots: sum luck over clean events by bots>=8: ", round(sum(r["actual_net"] - r["exp_net"] for r in R)))
    for r in rows:
        if r["ours"]:
            print("  ours", r["bot"], {k: r[k] for k in ("events", "n_aggr", "n_call", "eq_aggr", "eq_call", "clean", "actual_net", "exp_net")})
    print("  TheGong events:", [(e["street"], e["role"], e["equity"], e["cls"], e["nsd"]) for e in bots[[r['full_id'] for r in rows if r['name'] == 'TheGong'][0]]])
    nn = [e for e in ev if e["role"] == "none"][:3]
    print("  'none' examples", [(e["mid"][:6], e["hn"], e["street"], e["nsd"]) for e in nn])

    # ---------------- pre-river version: river equity is 0/1 (the result itself), so skill is read from flop/turn/preflop all-ins
    print("\n--- pre-river (street<=2) events: equity not yet the result ---")
    pre = [e for e in ev if e["street"] <= 2]
    print("events", len(pre), "river events", len(ev) - len(pre), " river: aggressor win rate (HU)", round(st.mean([e['equity'] for e in ev if e['street'] == 3 and e['role'] == 'aggressor' and e['nsd'] == 2]), 3))
    bp = defaultdict(list)
    for e in pre:
        bp[e["bot"]].append(e)
    rowsp = []
    for b, E in bp.items():
        A = [e for e in E if e["role"] == "aggressor"]; K = [e for e in E if e["role"] == "caller"]
        Cl = [e for e in E if not e["later_bets"]]
        rowsp.append(dict(bot=b[:8], name=names.get(b, ""), ours=is_ours(b), events=len(E), n_aggr=len(A), n_call=len(K), eq_all=round(st.mean(e["equity"] for e in E), 3),
                          eq_aggr=round(st.mean(e["equity"] for e in A), 3) if A else "", eq_call=round(st.mean(e["equity"] for e in K), 3) if K else "",
                          clean=len(Cl), luck_per_event=round((sum(e["actual_net"] - e["exp_net"] for e in Cl)) / max(1, len(Cl))),
                          ev_per_event=round(sum(e["exp_net"] for e in Cl) / max(1, len(Cl))), mean_score=round(st.mean(score[b])), matches=len(score[b]),
                          vpip=round(vp[b] / hands_n[b], 3), pfr=round(pf[b] / hands_n[b], 3), allin_rate=round(allin_h[b] / hands_n[b], 4), full_id=b))
    rowsp.sort(key=lambda r: -r["events"])
    with open(os.path.join(AN, "bigpot_bot_equity_prerriver.csv".replace("prerriver", "preriver")), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rowsp[0])); w.writeheader(); w.writerows(rowsp)
    for thr in (8, 5):
        RP = [r for r in rowsp if r["events"] >= thr]
        sc = [r["mean_score"] for r in RP]
        print("bots with >=%d pre-river events: %d (events %d)" % (thr, len(RP), sum(r["events"] for r in RP)))
        for lab, key in (("equity all", "eq_all"), ("equity as aggressor", "eq_aggr"), ("equity as caller", "eq_call"), ("luck per event", "luck_per_event"), ("VPIP", "vpip"), ("PFR", "pfr"), ("all-in rate", "allin_rate")):
            sub = [r for r in RP if r[key] != ""]
            x = [r[key] for r in sub]; y = [r["mean_score"] for r in sub]
            lo, hi = boot(x, y, 800)
            print("   %-20s n=%3d rho=%+.2f (%.2f, %.2f)" % (lab, len(sub), spearman(x, y), lo, hi))
        if thr == 8:
            nv = st.mean([st.pvariance([e["equity"] for e in bp[r["full_id"]]]) / r["events"] for r in RP]); tv = st.pvariance([r["eq_all"] for r in RP])
            print("   pre-river: observed sd of bot mean equity %.3f, noise var %.4f, true sd %.3f" % (tv ** .5, nv, max(0, tv - nv) ** .5))
            # same but excluding the bot's busting all-in
            bx = defaultdict(list)
            for e in pre:
                if (e["mid"], e["hn"], e["bot"]) not in busted:
                    bx[e["bot"]].append(e)
            RX = [dict(r, eqx=st.mean(e["equity"] for e in bx[r["full_id"]])) for r in RP if len(bx.get(r["full_id"], [])) >= 5]
            print("   ex-bust events (>=5 left) n=%d: equity rho %+.2f, VPIP rho %+.2f" % (len(RX), spearman([r["eqx"] for r in RX], [r["mean_score"] for r in RX]), spearman([r["vpip"] for r in RX], [r["mean_score"] for r in RX])))
    for r in rowsp:
        if r["ours"]:
            print("  ours pre-river:", {k: r[k] for k in ("bot", "events", "n_aggr", "n_call", "eq_all", "eq_aggr", "eq_call", "clean", "luck_per_event", "ev_per_event")})
    # top/bottom pre-river
    RP = [r for r in rowsp if r["events"] >= 8]
    for r in sorted(RP, key=lambda r: -r["eq_all"])[:5] + sorted(RP, key=lambda r: r["eq_all"])[:5]:
        print("   ", {k: r[k] for k in ("name", "events", "eq_all", "eq_aggr", "eq_call", "luck_per_event", "mean_score", "matches")})
