"""Steps 3 and 4: fatal hands and big wins. Needs rows.pkl, eq.pkl. Writes results/autopsy/fatal.md, bigwin.md, fatal_rows.json."""
import pickle, json, sys, collections, statistics
sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
from lib import *
from stats import *
R = pickle.load(open(S2 / "results/autopsy/rows.pkl", "rb"))
rows = R["hero"]
EQ = pickle.load(open(S2 / "results/autopsy/eq.pkl", "rb"))
F = Frame(rows)
masks = {SHORT[s]: F.sel([s]) for s in SC}; masks["house"] = F.sel(HOUSE); masks["ALL"] = F.sel(SC)
idx_all = F.boot_idx(masks["ALL"]); idx_house = F.boot_idx(masks["house"]); idx_ref = F.boot_idx(masks["ref"])

CLASSES = ["A ahead, unlucky (eq>=55%)", "B coin flip (45-55%)", "C behind, correctly priced caller", "D called too light",
           "E bluff/semi-bluff into hand that never folds", "F value bet/raise, behind the hands that call",
           "G committed then folded", "H forced / no equity"]

def classify(r):
    e = EQ.get((r["mid"], r["hand"]))
    mo = r["moment"]
    if r["hero_folded"]:
        return CLASSES[6], e
    if e is None:
        return CLASSES[7], e
    if e >= 0.55: return CLASSES[0], e
    if e >= 0.45: return CLASSES[1], e
    if mo["role"] == "call":
        return (CLASSES[2] if e >= r["req_eq"] else CLASSES[3]), e
    if mo["role"] in ("bet", "raise"):
        return (CLASSES[5] if is_made_value(r["hole"], r["mo_board"]) else CLASSES[4]), e
    return CLASSES[7], e

fat = [r for r in rows if r["fatal"]]
for r in fat:
    r["cls"], r["eq"] = classify(r)
    r["bust"] = r["start"] + r["net"] == 0
# ---- class table
V = F.vec(lambda r: r["cls"] if r["fatal"] else None, lambda r: r["net"]); Cn = F.vec(lambda r: r["cls"] if r["fatal"] else None, lambda r: 1)
md = ["**Fatal hands by class** (hero loses >= half of its hand-start stack, or its last chips). n fatal = %d in %d clusters. BB/100 = chips lost per 100 nominal hands, in BB; ALL has a 95%% CI (bootstrap over seeds).\n" % (len(fat), len(F.clusters)),
      "| class | n ALL | share | n house | n ref | BB/100 ALL [CI] | house | ref | mean eq | mean loss BB |", "|---|---|---|---|---|---|---|---|---|---|"]
tot_n = len(fat)
cls_out = {}
for k in CLASSES:
    if k not in V: continue
    sub = [r for r in fat if r["cls"] == k]
    eqs = [r["eq"] for r in sub if r["eq"] is not None]
    lo, hi = ci(V[k], idx_all)
    md.append("| %s | %d | %.0f%% | %d | %d | %s | %.1f | %.1f | %s | %.0f |" % (k, len(sub), 100 * len(sub) / tot_n,
              sum(1 for r in sub if r["scen"] in HOUSE), sum(1 for r in sub if r["scen"] == "reference_bots"),
              fmt(per100(V[k], masks["ALL"]), lo, hi), per100(V[k], masks["house"]), per100(V[k], masks["ref"]),
              ("%.2f" % statistics.fmean(eqs)) if eqs else "-", -statistics.fmean(r["net"] for r in sub) / BB))
    cls_out[k] = {"n": len(sub), "bb100": per100(V[k], masks["ALL"]), "lo": lo, "hi": hi, "house": per100(V[k], masks["house"]), "ref": per100(V[k], masks["ref"])}
tv = np.sum([V[k] for k in V], axis=0)
lo, hi = ci(tv, idx_all)
md.append("| **all fatal** | %d | 100%% | %d | %d | %s | %.1f | %.1f | | %.0f |" % (tot_n, sum(1 for r in fat if r["scen"] in HOUSE), sum(1 for r in fat if r["scen"] == "reference_bots"),
          fmt(per100(tv, masks["ALL"]), lo, hi), per100(tv, masks["house"]), per100(tv, masks["ref"]), -statistics.fmean(r["net"] for r in fat) / BB))
# total hero net for context
tn = F.vec(lambda r: "t", lambda r: r["net"])["t"]
md.append("\nAll hands: hero net %.1f BB/100 (ALL); fatal hands %.1f; all other hands %.1f. Fatal hands that bust the hero: %d of %d; hero busts per match %.2f." % (
    per100(tn, masks["ALL"]), per100(tv, masks["ALL"]), per100(tn - tv, masks["ALL"]), sum(r["bust"] for r in fat), tot_n,
    sum(r["bust"] for r in fat) / len({r["mid"] for r in rows})))
# ---- descriptors
def tbl(title, keyfn, rowset, extra=None):
    c = collections.Counter(); l = collections.defaultdict(float)
    for r in rowset:
        k = keyfn(r)
        c[k] += 1; l[k] += -r["net"] / BB
    md.append("\n**%s**\n\n| | n | share | mean loss BB |\n|---|---|---|---|" % title)
    for k, n in sorted(c.items(), key=lambda x: -x[1]):
        md.append("| %s | %d | %.0f%% | %.0f |" % (k, n, 100 * n / len(rowset), l[k] / n))
tbl("Street on which the last chips went in x hero action", lambda r: "%s %s%s" % (r["moment"]["street"], r["moment"]["role"], " (all-in)" if r["moment"]["stack_after"] == 0 else "") if r["moment"].get("stack_after") is not None else "forced blind", fat)
tbl("Opponent who won most (type)", lambda r: opp_type(r["top_winner"]) if r["top_winner"] else "-", fat)
tbl("Hero hole-card class", lambda r: r["hcls"][1], fat)
dep = sorted(r["start"] / BB for r in fat)
md.append("\nHero stack at hand start (BB): median %.0f, quartiles %.0f / %.0f; share under 30 BB %.0f%%, over 100 BB %.0f%%." % (
    statistics.median(dep), dep[len(dep) // 4], dep[3 * len(dep) // 4], 100 * sum(d < 30 for d in dep) / len(dep), 100 * sum(d > 100 for d in dep) / len(dep)))
mo_ok = sum(1 for r in fat if r["moment"].get("stack_after") == 0)
md.append("Hero was all-in when its last chips went in: %d of %d (%.0f%%); showdown reached: %d of %d." % (mo_ok, tot_n, 100 * mo_ok / tot_n, sum(r["showdown"] for r in fat), tot_n))
# equity histogram of all-in fatal
bk = collections.Counter()
for r in fat:
    if r["eq"] is not None and not r["hero_folded"]:
        bk["<20" if r["eq"] < .2 else "20-45" if r["eq"] < .45 else "45-55" if r["eq"] < .55 else "55-80" if r["eq"] < .8 else ">=80"] += 1
md.append("Equity at last chips, fatal hands that were not folded: " + ", ".join("%s%%: %d" % (k, bk[k]) for k in ["<20", "20-45", "45-55", "55-80", ">=80"]))

# ---- replay of last-chip decisions for fatal and big-win hands
import replay as RP
def fmt_hand(raw, r):
    """one-line action history from raw events"""
    hh = raw["hands"][r["hand"]]
    ids = hh["alive"]
    nm = lambda s: ("HERO" if ids[s] == raw["hero"] else opp_type(ids[s]) + "#%d" % s)
    out = []; street = None
    for e in hh["ev"]:
        if e[0] == "s":
            street = e[1]
            out.append("| %s %s" % (street.upper(), " ".join(e[2])))
        elif e[0] == "a":
            out.append("%s %s%s" % (nm(e[1]), e[3], (" " + str(e[4])) if e[3] not in ("fold", "check") else ""))
    return " ".join(out)

def replay_rows(sub, label, cache={}):
    res = []
    byfile = collections.defaultdict(list)
    for r in sub: byfile[r["mid"]].append(r)
    nmatch = ntot = 0
    for mid, rs in byfile.items():
        raw = json.load(open(RAW / (mid + ".json")))
        for r in rs:
            hid = raw["hands"][r["hand"]].get("hand_id") or (mid + "_h" + str(r["hand"]).zfill(4))
            hid = mid + "_h" + str(r["hand"]).zfill(4)
            dec = RP.replay_hand(raw, hid)
            ntot += len(dec); nmatch += sum(d["match"] for d in dec)
            r["replay"] = dec
            r["history"] = fmt_hand(raw, r)
    return ntot, nmatch

bw = [r for r in rows if r["bigwin"]]
for r in bw:
    r["cls"], r["eq"] = classify(r) if not r["hero_folded"] else ("-", None)
if "--no-replay" not in sys.argv:
    t1, m1 = replay_rows(fat, "fatal")
    md.append("\nReplay through s9/legacy_base.py (OLD_SEEDING, shim seeding): %d of %d recorded hero decisions in fatal hands reproduced (action and amount)." % (m1, t1))
    # decision lines of last-chip decision by class
    def last_chip_dec(r):
        for d in reversed(r.get("replay", [])):
            if d["rec"].get("action") in ("call", "raise", "all_in"):
                return d
        return None
    src = open(S2 / "s9/legacy_base.py").read().split("\n")
    md.append("\n**Decision lines in s9/legacy_base.py (call site of `_log_decision` that returned the last-chip action), by class**\n")
    for k in CLASSES:
        sub = [r for r in fat if r["cls"] == k]
        if not sub: continue
        c = collections.Counter()
        for r in sub:
            d = last_chip_dec(r)
            if d: c[(d["line"], d["func"])] += 1
        md.append("- %s (n=%d): " % (k, len(sub)) + "; ".join("L%d %s x%d" % (ln, fn, n) for (ln, fn), n in c.most_common(6)))

    LABEL = {1344: "preflop open-raise", 1387: "preflop 3-bet", 1507: "preflop TIGHT_MONSTERS jam", 1627: "HU preflop 3-bet", 1718: "HU jam vs 4-bet", 1730: "HU jam vs 5-bet",
             1780: "river MDF call (eq >= 1 - 1.178*MDF)", 1792: "river strong value raise (eq >= .750)", 1798: "river thin value raise (eq >= .614)", 1821: "river bluff (eq < .20)",
             1903: "postflop value bet when checked to (eq >= equity_value_bet)", 1927: "flop c-bet", 1982: "postflop thin bluff", 2017: "postflop raise vs bet (eq >= equity_raise_threshold)",
             2023: "postflop call (eq >= pot odds + buffer + variance)", 1956: "postflop bluff/c-bet branch", 1965: "postflop branch 1965"}
    md.append("\nLine labels: " + "; ".join("L%d %s" % (k, v) for k, v in sorted(LABEL.items())))
    # estimated vs true equity at the last-chip decision, per class
    md.append("\n**Bot's own equity estimate at the last-chip decision vs the exact equity against the actual hands**\n\n| class | n | bot estimate | exact vs actual hands | pot-odds requirement (calls) |\n|---|---|---|---|---|")
    for k in CLASSES:
        sub = [r for r in fat if r["cls"] == k]
        est = [last_chip_dec(r).get("eq") for r in sub if last_chip_dec(r) and isinstance(last_chip_dec(r).get("eq"), float)]
        tr = [r["eq"] for r in sub if last_chip_dec(r) and isinstance(last_chip_dec(r).get("eq"), float) and r["eq"] is not None]
        rq = [r["req_eq"] for r in sub if "req_eq" in r]
        if est: md.append("| %s | %d | %.2f | %.2f | %s |" % (k, len(est), statistics.fmean(est), statistics.fmean(tr), ("%.2f" % statistics.fmean(rq)) if rq else "-"))
    # examples
    def pick(sub):
        sub = sorted(sub, key=lambda r: r["net"])
        n = len(sub)
        return [sub[int(n * f)] for f in (1 / 6, 3 / 6, 5 / 6)] if n >= 3 else sub
    md.append("\n**Examples** (class sorted by chips lost; picks at the 1/6, 3/6, 5/6 positions). Format: hero cards; opponents; board at the end; equity at last chips; history; decision lines.\n")
    for k in (CLASSES[3], CLASSES[5]):
        md.append("*%s*\n" % k)
        for r in pick([x for x in fat if x["cls"] == k]):
            d = last_chip_dec(r) or {}
            md.append("- %s hand %d: HERO %s stack %.0f BB vs %s; board %s; exact equity %.2f%s; net %.0f BB. Bot estimated eq %s. Lines: %s. History: %s" % (
                r["mid"], r["hand"], "".join(r["hole"]), r["start"] / BB,
                ", ".join("%s %s" % (t, "".join(h)) for t, h in zip(r["opp_types"], r["opp_hole"])), " ".join(r["board5"]), r["eq"],
                (", pot odds needed %.2f" % r["req_eq"]) if "req_eq" in r else "", r["net"] / BB, d.get("eq"),
                "; ".join("%s L%s" % (dd["street"], dd.get("line")) for dd in r["replay"]), r["history"]))
        md.append("")
    # control: all hero showdown hands where hero put chips in and did not fold: hindsight value of the last-chip call
    ctl = collections.defaultdict(list)
    for r in rows:
        e = EQ.get((r["mid"], r["hand"]))
        if e is None or r["hero_folded"] or not r["showdown"] or r["vol"] == 0: continue
        mo = r["moment"]
        if mo.get("role") == "blind": continue
        ctl[(mo["street"], mo["role"])].append((e, mo, r))
    md.append("\n**Control: every hero hand that reached showdown with chips put in, by street and action of the last chips** (hindsight against the actual hands; calls: EV of the call vs folding = eq x pot after the call - chips paid, exact on the river). Fatal = lost half the stack.\n")
    md.append("| street / action | n | mean exact eq | mean pot-odds req | calls with eq < req | hindsight EV of the call, BB each | total BB/100 nominal | of which fatal hands |")
    md.append("|---|---|---|---|---|---|---|---|")
    nn = len({(r["scen"], r["seed"]) for r in rows}) * NOM
    for (st, ro), v in sorted(ctl.items(), key=lambda x: ({"preflop": 0, "flop": 1, "turn": 2, "river": 3}[x[0][0]], x[0][1])):
        if len(v) < 30: continue
        if ro == "call":
            evs = [(e * m["pot_after"] - m["chips"]) / BB for e, m, r in v]
            bad = sum(1 for e, m, r in v if e < m["chips"] / m["pot_after"])
            md.append("| %s %s | %d | %.2f | %.2f | %d (%.0f%%) | %.1f | %.2f | %d |" % (st, ro, len(v), statistics.fmean(e for e, m, r in v), statistics.fmean(m["chips"] / m["pot_after"] for e, m, r in v), bad, 100 * bad / len(v), statistics.fmean(evs), sum(evs) / nn * 100, sum(r["fatal"] for e, m, r in v)))
        else:
            md.append("| %s %s | %d | %.2f | - | - | - | - | %d |" % (st, ro, len(v), statistics.fmean(e for e, m, r in v), sum(r["fatal"] for e, m, r in v)))
    pickle.dump({"fat": fat, "bw": bw}, open(S2 / "results/autopsy/fatal_rows.pkl", "wb"))
(S2 / "results/autopsy/fatal.md").write_text("\n".join(md))
print("\n".join(md))
