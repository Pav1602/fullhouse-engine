"""Q2: phases by players remaining. Run: .venv/bin/python -m tools.real_analysis.eg_q2"""
import os, sys, csv, random, statistics as st
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from collections import Counter, defaultdict
from tools.real_analysis.eg_build import build
AN = os.path.join(ROOT, "data", "real_s1", "analysis")


def hand_delta(h):
    """{bot: stack change over the hand} for players dealt in."""
    return {s["bot_id"]: h.stack_end[s["bot_id"]] - s["stack"] for s in h.seats}


def main():
    M, excl, ed = build()
    grp = lambda m: str(m["target"])
    # ---- share of hands by table size (raw alive; all valid matches incl. truncated logs) ----
    for name, ms in (("400", [m for m in M if m["target"] == 400]), ("800", [m for m in M if m["target"] == 800]), ("all", M)):
        c = Counter(); tot = 0
        for m in ms:
            for h in m["hn"]:
                c[m["ra"][h]] += 1; tot += 1
        print(name, "hands", tot, {k: round(c[k] / tot, 3) for k in (6, 5, 4, 3, 2)}, "<=3:", round(sum(c[k] for k in (2, 3)) / tot, 3))
    # ---- chips changing hands and winner profit by phase, on fully chip-tracked matches ----
    rows = []
    flow = {g: Counter() for g in ("400", "800", "all")}
    hands_ct = {g: Counter() for g in ("400", "800", "all")}
    wprof = {g: Counter() for g in ("400", "800", "all")}
    wtot = Counter()
    permatch = []
    ntr = Counter()
    for m in M:
        if not m["chip_tracked"]:
            continue
        g = grp(m)
        ntr[g] += 1
        win = max(m["fin"], key=lambda b: m["fin"][b])
        wp = Counter()
        for h in m["hands"]:
            if not h.seats:
                continue
            n = m["ra"][h.hand_num]
            d = hand_delta(h)
            ch = sum(v for v in d.values() if v > 0)
            for gg in (g, "all"):
                flow[gg][n] += ch
                hands_ct[gg][n] += 1
                wprof[gg][n] += d.get(win, 0)
            wp[n] += d.get(win, 0)
        for gg in (g, "all"):
            wtot[gg] += m["fin"][win] - 10000
        permatch.append((m["mid"][:8], g, m["fin"][win] - 10000, dict(wp)))
    print("chip-tracked matches", dict(ntr), "of", len(M))
    out = []
    for gg in ("400", "800", "all"):
        tot = sum(flow[gg].values())
        th = sum(hands_ct[gg].values())
        print(gg, "tracked hands", th, "chips moved", tot)
        for n in (6, 5, 4, 3, 2):
            print("  n=%d hand share %.3f  chips-moved share %.3f  winner profit %d (share of winner final profit %.3f)" % (n, hands_ct[gg][n] / th, flow[gg][n] / tot, wprof[gg][n], wprof[gg][n] / wtot[gg]))
            out.append((gg, n, hands_ct[gg][n], round(hands_ct[gg][n] / th, 4), flow[gg][n], round(flow[gg][n] / tot, 4), wprof[gg][n], round(wprof[gg][n] / wtot[gg], 4)))
        print("  <=3 players chips share %.3f" % ((flow[gg][3] + flow[gg][2]) / tot), " winner profit share <=3: %.3f" % ((wprof[gg][3] + wprof[gg][2]) / wtot[gg]))
    with open(os.path.join(AN, "eg_phase_shares.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["group", "players_remaining", "hands", "hand_share", "chips_changed_hands", "chips_share", "winner_profit_chips", "winner_profit_share"]); w.writerows(out)
    # bootstrap CI over matches for chips share <=3 (all)
    random.seed(1)
    pm = []
    for m in M:
        if not m["chip_tracked"]:
            continue
        a = Counter()
        for h in m["hands"]:
            if h.seats:
                a[m["ra"][h.hand_num]] += sum(v for v in hand_delta(h).values() if v > 0)
        pm.append(a)
    bs = []
    for _ in range(2000):
        s = [random.choice(pm) for _ in pm]
        t = sum(sum(x.values()) for x in s); l = sum(x[2] + x[3] for x in s)
        bs.append(l / t)
    bs.sort(); print("chips share <=3 bootstrap 95%% CI (by match): %.3f-%.3f" % (bs[50], bs[1949]))
    # winner profit share by match median
    # ---- heads-up phases ----
    hu = []
    for m in M:
        hn, ra = m["hn"], m["ra"]
        idx = [h for h in hn if ra[h] == 2]
        if not idx:
            continue
        start = idx[0]
        length = len(idx)
        ended_by_bust = m["single_end"]
        censored = not ended_by_bust            # reached hand limit (or truncated log) with 2 left
        # leader at start from tracked stacks
        lead = None; share = None
        H = {h.hand_num: h for h in m["hands"]}
        h0 = H[start]
        if m["hands_ok"].get(start) and len(h0.seats) == 2:
            s = {x["bot_id"]: x["stack"] for x in h0.seats}
            a, b = list(s)
            if s[a] != s[b]:
                lead = a if s[a] > s[b] else b
                other = b if lead == a else a
                share = s[lead] / (s[a] + s[b])
                lead_wins = m["fin"][lead] > m["fin"][other]
        hu.append(dict(mid=m["mid"][:8], src=m["src"], target=m["target"], start=start, length=length, bust_end=ended_by_bust,
                       truncated=m["truncated"], lead=lead, share=share, lead_wins=(lead_wins if lead else None),
                       lead_is_winner=(lead is not None and m["fin"][lead] == max(m["fin"].values()))))
    with open(os.path.join(AN, "eg_heads_up_phases.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["match", "source", "target", "start_hand", "hu_hands_logged", "ended_by_bust", "log_truncated", "leader_start_share", "leader_won"])
        for r in hu: w.writerow([r["mid"], r["src"], r["target"], r["start"], r["length"], r["bust_end"], r["truncated"], r["share"] and round(r["share"], 3), r["lead_wins"]])
    print("matches reaching heads-up:", len(hu), "of", len(M))
    for name, f in (("400", lambda r: r["target"] == 400), ("800", lambda r: r["target"] == 800), ("all", lambda r: True)):
        sub = [r for r in hu if f(r) and not r["truncated"]]
        done = [r for r in sub if r["bust_end"]]
        cens = [r for r in sub if not r["bust_end"]]
        L = [r["length"] for r in done]
        print(name, "HU reached", len(sub), "finished by bust", len(done), "reached hand limit still HU", len(cens),
              "len of finished: median", st.median(L) if L else None, "mean", round(st.mean(L), 1) if L else None, "quartiles", st.quantiles(L, n=4) if len(L) > 3 else None,
              " all (incl censored) median", st.median([r["length"] for r in sub]))
        ld = [r for r in sub if r["lead"]]
        w = sum(r["lead_wins"] for r in ld)
        wd = [r for r in ld if r["bust_end"]]
        print("   leader known", len(ld), "leader won (final stack > other)", w, "= %.3f" % (w / len(ld)) if ld else "", " | finished-by-bust only", sum(r["lead_wins"] for r in wd), "/", len(wd))
        if ld:
            exp = sum(r["share"] for r in ld) / len(ld)
            print("   mean start chip share of leader %.3f (martingale benchmark: leader wins match ~ this share if bots equal)" % exp)
            for lo, hi in ((0.5, 0.6), (0.6, 0.7), (0.7, 1.01)):
                b = [r for r in ld if lo <= r["share"] < hi]
                print("     leader share %.1f-%.1f: n=%d won %d" % (lo, hi, len(b), sum(r["lead_wins"] for r in b)))


if __name__ == "__main__":
    main()
