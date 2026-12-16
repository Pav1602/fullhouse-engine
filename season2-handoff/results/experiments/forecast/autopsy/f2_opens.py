"""F2: split the re-raised-opens leak (ev3g, fp2 and fp4) and a what-if that drops opens predicted to lose.
Opens = hero rows of kind 'steal' whose action `our` is a raise (the steal rung fired, or the base logic opened: fired False). rr4 trigger rows = our opens that were re-raised.
Opponent answer to an open = entries of `resp` up to and including the first raise/all_in (later entries answer the raise, not our open).
What-if: drop an open if P(all fold)*G + P(called)*C + P(raised)*Rz < 0, per-opponent rates from the same match's earlier opens, shrunk with weight 2 to the pooled field rate;
G/C/Rz = pooled mean hero net (BB) of opens whose outcome was all-fold / called / raised. Dropped hand scores minus the blind posted (SB: owed==50 -> -50), else 0.
Run from season2-handoff: nice -n 19 .venv/bin/python results/experiments/forecast/autopsy/f2_opens.py ; writes out_f2.md. No new matches; ignores later-in-match consequences."""
import sys, statistics
from collections import defaultdict, Counter
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import autopsy as A
BB = 100.0
def entries(p):
    out = []
    for b, a in (p.get("resp") or []):
        if a is None: break
        a = "raise" if a in ("raise", "all_in") else a
        out.append((b, a))
        if a == "raise": break
    return out
def outcome(ent):
    if any(a == "raise" for b, a in ent): return "raised"
    return "called" if any(a == "call" for b, a in ent) else "all fold"

def run(f, M, L):
    hh = sum(m["hh"] for m in M); f100 = lambda c: 100.0 * c / BB / hh
    opens = []                      # (match idx, hand, row, cat, ent)
    for mi, m in enumerate(M):
        for h, rows in m["rows"].items():
            for p in rows:
                if p.get("kind") == "steal" and not isinstance(p["our"], str):
                    opens.append((mi, h, p, "steal" if p["fired"] else "other", entries(p)))
    steal_hands = {(mi, h) for mi, h, p, c, e in opens if c == "steal"}; open_hands = {(mi, h) for mi, h, p, c, e in opens}
    trig = [(mi, h, p) for mi, m in enumerate(M) for h, rows in m["rows"].items() for p in rows if p.get("kind") == "rr4"]
    L += ["", "### %s: %d hero hands, %d opens (steal rung %d, other %d), %.2f opens per 100 hero hands; re-raised opens %d (%.2f per 100)" % (f, hh, len(opens), len(steal_hands), len(opens) - len(steal_hands), 100.0 * len(opens) / hh, len(trig), 100.0 * len(trig) / hh)]
    cov = sum(1 for mi, h, p in trig if (mi, h) in open_hands)
    L.append("re-raised opens that match a first-in open row: %d of %d (the rest are not first-in opens, e.g. isolation raises)" % (cov, len(trig)))
    # (a) split of the leak
    L += ["", "Re-raised opens by type and re-raiser (per 100 hero hands; response fold cost = sum of hero net over hands where hero folded)", "", "| type | re-raiser | count /100 | hero folds | fold cost BB/100 | mean net when folded | all responses net BB/100 |", "|---|---|---|---|---|---|---|"]
    for cat in ("steal", "other", "not first-in"):
        sel = [(mi, h, p) for mi, h, p in trig if ((mi, h) in steal_hands) == (cat == "steal") and (((mi, h) in open_hands) == (cat != "not first-in"))]
        for o in sorted({p["x"] for _, _, p in sel}) + ["ALL"]:
            s = [p for _, _, p in sel if o == "ALL" or p["x"] == o]
            fo = [p for p in s if p["our"] == "fold"]
            if s: L.append("| %s | %s | %.2f | %d of %d | %+.2f | %+.1f | %+.2f |" % (cat, o, 100.0 * len(s) / hh, len(fo), len(s), f100(sum(p["net"] for p in fo)), statistics.fmean(p["net"] for p in fo) / BB if fo else 0, f100(sum(p["net"] for p in s))))
    # (b) opponent answers
    L += ["", "Opponent answers to our opens when still to act (counts; hero whole-hand net per answer in BB)", "", "| type | opponent | fold | call | raise | mean net: fold / call / raise |", "|---|---|---|---|---|---|"]
    ans = defaultdict(list)
    for mi, h, p, cat, ent in opens:
        for b, a in ent: ans[(cat, b, a)].append(p["net"])
    for cat in ("steal", "other"):
        for o in sorted({b for c, b, a in ans if c == cat}):
            n = {a: len(ans[(cat, o, a)]) for a in ("fold", "call", "raise")}; t = sum(n.values())
            mn = ["%+.1f" % (statistics.fmean(ans[(cat, o, a)]) / BB) if ans[(cat, o, a)] else "-" for a in ("fold", "call", "raise")]
            L.append("| %s | %s | %d (%.0f%%) | %d (%.0f%%) | %d (%.0f%%) | %s |" % (cat, o, n["fold"], 100.0 * n["fold"] / t, n["call"], 100.0 * n["call"] / t, n["raise"], 100.0 * n["raise"] / t, " / ".join(mn)))
    # (c) what-if
    pool = Counter(); oc = defaultdict(list)
    for mi, h, p, cat, ent in opens:
        for b, a in ent: pool[a] += 1
        oc[outcome(ent)].append(p["net"] / BB)
    tot = sum(pool.values()); p0 = {a: pool[a] / tot for a in ("fold", "call", "raise")}
    G, C, Rz = (statistics.fmean(oc[k]) for k in ("all fold", "called", "raised"))
    L += ["", "What-if. Pooled per-answer rates %s; outcome means G (all fold) %+.2f, C (called) %+.2f, Rz (raised) %+.2f BB (n %d / %d / %d)." % ({a: round(v, 3) for a, v in p0.items()}, G, C, Rz, len(oc["all fold"]), len(oc["called"]), len(oc["raised"]))]
    seen = defaultdict(lambda: defaultdict(Counter)); dropped = []; vs = []
    for mi, h, p, cat, ent in sorted(opens, key=lambda x: (x[0], x[1])):
        pa = 1.0; pnr = 1.0
        for o in p["behind"]:
            c = seen[mi][o]; n = sum(c.values())
            fo = (c["fold"] + 2 * p0["fold"]) / (n + 2); ra = (c["raise"] + 2 * p0["raise"]) / (n + 2)
            pa *= fo; pnr *= 1 - ra
        pr = 1 - pnr; pc = max(0.0, 1 - pa - pr); v = pa * G + pc * C + pr * Rz
        vs.append(v)
        if v < 0:
            blind = 50 if p["owed"] == 50 else 0
            dropped.append((cat, p["net"], -blind - p["net"], p["x_open"] if False else None))
        for b, a in ent: seen[mi][b][a] += 1
    n = len(dropped); delta = sum(d[2] for d in dropped)
    L += ["", "| | opens dropped /100 hero hands | share of opens | realised net of those hands BB/100 | change BB/100 hero hands | change BB/100 scheduled hands |", "|---|---|---|---|---|---|",
          "| all | %.2f | %.0f%% | %+.2f | %+.2f | %+.2f |" % (100.0 * n / hh, 100.0 * n / len(opens), f100(sum(d[1] for d in dropped)), f100(delta), f100(delta) * hh / (400 * len(M)))]
    for cat in ("steal", "other"):
        d = [x for x in dropped if x[0] == cat]
        L.append("| %s | %.2f | | %+.2f | %+.2f | |" % (cat, 100.0 * len(d) / hh, f100(sum(x[1] for x in d)), f100(sum(x[2] for x in d))))
    L.append("mean predicted value of all opens %+.2f BB; of dropped %+.2f BB" % (statistics.fmean(vs), statistics.fmean(v for v in vs if v < 0) if n else 0))
    return L
if __name__ == "__main__":
    L = ["# F2 outputs (f2_opens.py)"]
    Ms = {f: A.load(f, "ev3g") for f in ("fp2", "fp4")}
    for f, M in Ms.items(): run(f, M, L)
    run("pooled fp2+fp4", Ms["fp2"] + Ms["fp4"], L)
    (HERE / "out_f2.md").write_text("\n".join(L) + "\n"); print("ok")
