"""Q1 shape of every bust; Q4 behaviour in the 20 hands before. Run: .venv/bin/python -m tools.real_analysis.bust_q1
Busts: hand where a player had chips at the start and none at the end. Bust action = the action that took its stack to 0
(forced blind if the blind did). Only hands_ok hands (same set as real-data-endgame-and-deaths.md)."""
import csv, os, random, statistics as st
from collections import Counter, defaultdict
from tools.real_analysis.bust_common import *

hands, meta = load()
H = defaultdict(list)
for h in hands:
    H[h["mid"]].append(h)
for v in H.values():
    v.sort(key=lambda x: x["hn"])

busts = []
stack_at = {}          # (mid,bot) -> sorted [(hn, start_stack)]
for mid, hs in H.items():
    for h in hs:
        for b, s in h["start"].items():
            stack_at.setdefault((mid, b), []).append((h["hn"], s))
for mid, hs in H.items():
    for h in hs:
        for b, s0 in h["start"].items():
            if s0 > 0 and h["end"][b] == 0:
                rows = [r for r in h["rows"] if r["bot"] == b]
                cum = 0; bust_r = None
                # bust action = first action after which cumulative put >= start (blinds counted via contrib_before)
                for r in rows:
                    if r["contrib_before"] + r["put"] >= s0 and r["put"] > 0:
                        bust_r = r; break
                if bust_r is None:
                    kind, street = "blind", 0      # blind post took the stack
                else:
                    kind = "aggressor" if bust_r["aggr"] else "caller"
                    street = bust_r["street"]
                # stack 20 hands earlier
                hist = stack_at[(mid, b)]
                tgt = h["hn"] - 20
                prev = 10000 if tgt < 0 else next((s for hn, s in reversed(hist) if hn <= tgt), 10000)
                lost_half = (prev - s0) > 0.5 * prev
                busts.append(dict(mid=mid, hn=h["hn"], bot=b, target=meta[mid]["target"], tracked=meta[mid]["tracked"],
                                  kind=kind, pre=(street == 0), street=street, stack_bb=s0 / BB, n_alive=h["n_alive"],
                                  lost_half20=lost_half, prev20=prev))
with open(os.path.join(OUT, "bust_events.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(busts[0])); w.writeheader(); w.writerows(busts)


def sh(n, d):
    return "%d/%d = %.1f%%" % (n, d, 100 * n / d) if d else "n/a"


def boot(rows, f, B=2000, seed=3):
    """95% bootstrap by match of the share f(row) among rows"""
    by = defaultdict(list)
    for r in rows:
        by[r["mid"]].append(f(r))
    ms = list(by)
    rng = random.Random(seed); v = []
    for _ in range(B):
        s = n = 0
        for m in (rng.choice(ms) for _ in ms):
            s += sum(by[m]); n += len(by[m])
        if n: v.append(s / n)
    v.sort()
    return v[int(.025 * len(v))], v[int(.975 * len(v))]


print("busts located:", len(busts), "tracked-chip busts:", sum(b["tracked"] for b in busts))
for lab, sel in (("400-hand", lambda b: b["target"] == 400), ("800-hand", lambda b: b["target"] == 800), ("all", lambda b: True)):
    B = [b for b in busts if sel(b)]
    if not B: continue
    n = len(B)
    print("\n== %s: %d busts in %d matches" % (lab, n, len({b['mid'] for b in B})))
    def line(name, f):
        lo, hi = boot(B, lambda r: 1 if f(r) else 0)
        k = sum(1 for r in B if f(r))
        print("  %-42s %s  CI %.0f-%.0f%%" % (name, sh(k, n), 100 * lo, 100 * hi))
    line("money in preflop (incl. blind-forced)", lambda r: r["pre"])
    line("money in postflop", lambda r: not r["pre"])
    line("forced by a blind post", lambda r: r["kind"] == "blind")
    line("bust player made last raise (aggressor)", lambda r: r["kind"] == "aggressor")
    line("bust player called (caller)", lambda r: r["kind"] == "caller")
    T = [b for b in B if b["tracked"]]
    nt = len(T)
    sb = sorted(b["stack_bb"] for b in T)
    print("  start-of-hand stack BB (chip-tracked n=%d): median %.1f, quartiles %.1f / %.1f; <=10BB %s; 10-30 %s; 30-60 %s; >60 %s" % (
        nt, sb[nt // 2], sb[nt // 4], sb[3 * nt // 4],
        sh(sum(1 for x in sb if x <= 10), nt), sh(sum(1 for x in sb if 10 < x <= 30), nt),
        sh(sum(1 for x in sb if 30 < x <= 60), nt), sh(sum(1 for x in sb if x > 60), nt)))
    c = Counter(b["n_alive"] for b in B)
    print("  players still in match (dealt in), count:", dict(sorted(c.items())), " mean %.2f" % st.mean(b["n_alive"] for b in B))
    lo, hi = boot(T, lambda r: 1 if r["lost_half20"] else 0)
    print("  lost >half of its stack in previous 20 hands (chip-tracked): %s  CI %.0f-%.0f%%" % (
        sh(sum(b["lost_half20"] for b in T), nt), 100 * lo, 100 * hi))
    # cross: preflop vs postflop by role, excluding blind
    V = [b for b in B if b["kind"] != "blind"]
    for pre in (True, False):
        for k in ("aggressor", "caller"):
            print("    %s %s: %d" % ("preflop" if pre else "postflop", k, sum(1 for b in V if b["pre"] == pre and b["kind"] == k)))

# --------- Q4: 20 hands before the bust
print("\n\n== Q4: the 20 hands before a bust (busters with >=5 hands in the window), vs matched control")
rng = random.Random(5)
def window_stats(mid, bot, hn):
    hs = [h for h in H[mid] if hn - 20 <= h["hn"] < hn and bot in h["start"]]
    if len(hs) < 5: return None
    c = Counter(); c["hands"] = len(hs)
    for h in hs:
        vp = pf = False; shove = False; lc = False; had = False
        for r in h["rows"]:
            if r["bot"] != bot or r["stack"] <= 0: continue
            had = True
            if r["street"] == 0 and r["action"] in ("call", "raise", "all_in") and r["put"] > 0: vp = True
            if r["street"] == 0 and r["aggr"]: pf = True
            open_ = r["aggr"] and r["allin"] and (r["to_call"] == 0 or (r["street"] == 0 and r["cur"] <= BB))
            if open_: shove = True
            if r["aggr"] and r["allin"] and r["street"] == 0: c["h_pre_allin"] += 0
            if r["big_face"] and r["action"] == "call": lc = True
        c["vpip"] += vp; c["pfr"] += pf; c["open_shove_h"] += shove; c["large_call_h"] += lc
    return c
def feats(c):
    n = c["hands"]
    return dict(open_shove=c["open_shove_h"] > 0, large_call=c["large_call_h"] > 0,
                pfr_gt_40=c["pfr"] / n > 0.40, vpip_gt_50=c["vpip"] / n > 0.50, vpip_lt_10=c["vpip"] / n < 0.10,
                vpip=c["vpip"] / n, pfr=c["pfr"] / n)
bw, cw = [], []
for b in busts:
    ws = window_stats(b["mid"], b["bot"], b["hn"])
    if ws is None: continue
    bw.append((b, feats(ws), ws["hands"]))
    cand = [x for x in H[b["mid"]] if x["hn"] == b["hn"]][0]["start"]
    others = sorted(x for x in cand if x != b["bot"] and cand[x] > 0)
    rng.shuffle(others)
    for o in others:
        wo = window_stats(b["mid"], o, b["hn"])
        if wo is not None and not any(bb["mid"] == b["mid"] and bb["bot"] == o and bb["hn"] == b["hn"] for bb in busts):
            cw.append((o, feats(wo))); break
nb, nc = len(bw), len(cw)
print("busters with window: %d of %d busts; controls %d" % (nb, len(busts), nc))
for k in ("open_shove", "large_call", "pfr_gt_40", "vpip_gt_50", "vpip_lt_10"):
    kb = sum(1 for _, f, _ in bw if f[k]); kc = sum(1 for _, f in cw if f[k])
    print("  %-12s busters %s | controls %s" % (k, sh(kb, nb), sh(kc, nc)))
print("  mean VPIP busters %.3f controls %.3f; mean PFR busters %.3f controls %.3f" % (
    st.mean(f["vpip"] for _, f, _ in bw), st.mean(f["vpip"] for _, f in cw), st.mean(f["pfr"] for _, f, _ in bw), st.mean(f["pfr"] for _, f in cw)))
lh = sum(1 for b, _, _ in bw if b["tracked"] and b["lost_half20"]); nt = sum(1 for b, _, _ in bw if b["tracked"])
print("  busters that lost >half stack in window (tracked):", sh(lh, nt))
