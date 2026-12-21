"""Step 4: big wins (hero net >= 5000 = half a starting stack). Writes results/autopsy/bigwin.md"""
import pickle, sys, collections, statistics
sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
from lib import *
from stats import *
R = pickle.load(open(S2 / "results/autopsy/rows.pkl", "rb"))["hero"]; EQ = pickle.load(open(S2 / "results/autopsy/eq.pkl", "rb"))
bw = [r for r in R if r["bigwin"]]
F = Frame(R); masks = {"ALL": F.sel(SC), "house": F.sel(HOUSE), "ref": F.sel(["reference_bots"])}; ia = F.boot_idx(masks["ALL"])
md = []
v = F.vec(lambda r: "x" if r["bigwin"] else None, lambda r: r["net"])["x"]
lo, hi = ci(v, ia)
md.append("Big wins: %d hands (hero net >= +5000), %d house / %d ref; worth %s BB/100 nominal (house %.1f, ref %.1f). Mean win %.0f BB; hero stack at hand start median %.0f BB." % (
    len(bw), sum(r["scen"] in HOUSE for r in bw), sum(r["scen"] == "reference_bots" for r in bw), fmt(per100(v, masks["ALL"]), lo, hi), per100(v, masks["house"]), per100(v, masks["ref"]),
    statistics.fmean(r["net"] for r in bw) / BB, statistics.median(r["start"] for r in bw) / BB))
def eqc(r):
    e = EQ.get((r["mid"], r["hand"]))
    if not r["showdown"]: return "no showdown (opponents folded)"
    if e is None: return "showdown, eq n/a"
    return "showdown, hero ahead (eq>=55%)" if e >= .55 else ("showdown, coin flip (45-55%)" if e >= .45 else "showdown, hero behind (eq<45%): lucky")
def tbl(title, kf, cols=("n", "share", "mean win BB", "BB/100 ALL")):
    V = F.vec(lambda r: kf(r) if r["bigwin"] else None, lambda r: r["net"]); C = collections.Counter(kf(r) for r in bw)
    md.append("\n**%s**\n\n| | n | share | n house / ref | mean win BB | BB/100 ALL [CI] |\n|---|---|---|---|---|---|" % title)
    for k, n in C.most_common():
        l, h = ci(V[k], ia)
        sub = [r for r in bw if kf(r) == k]
        md.append("| %s | %d | %.0f%% | %d / %d | %.0f | %s |" % (k, n, 100 * n / len(bw), sum(r["scen"] in HOUSE for r in sub), sum(r["scen"] == "reference_bots" for r in sub),
                  statistics.fmean(r["net"] for r in sub) / BB, fmt(per100(V[k], masks["ALL"]), l, h)))
tbl("How the pot ended and the hero's equity at its last chips", eqc)
tbl("Hero's last chips: street and action (aggressive = bet/raise, passive = call)", lambda r: "%s %s%s" % (r["moment"]["street"], r["moment"]["role"], " (all-in)" if r["moment"].get("stack_after") == 0 else "") if r["moment"]["role"] != "blind" else "forced blind")
tbl("Hero role in the hand", lambda r: {"aggressor": "last aggressor (got there betting/raising)", "caller": "caller (got there calling)", "blind-only": "blind-only"}[r["role"]])
tbl("Who pays: opponent that lost most", lambda r: opp_type(r["payer"]) if r["payer"] else "-")
tbl("Hero hole-card class", lambda r: r["hcls"][1])
# hands: hero category vs payer category (showdown)
c = collections.Counter(); cl = collections.Counter()
for r in bw:
    if "hero_cat" in r and r["payer"] in r.get("opp_cat", {}):
        c[(r["hero_cat"].split(":")[0].replace(" (board)", ""), r["opp_cat"][r["payer"]].split(":")[0].replace(" (pair on board)", ""))] += 1
md.append("\n**Hero final hand vs the paying opponent's final hand** (showdown big wins, n=%d)\n\n| hero | opponent | n |\n|---|---|---|" % sum(c.values()))
for (a, b), n in c.most_common(10): md.append("| %s | %s | %d |" % (a, b, n))
# payer's equity at last chips for hero? how often payer was ahead when chips went in
ahead = [r for r in bw if r["showdown"] and EQ.get((r["mid"], r["hand"])) is not None]
md.append("\nOpponents' chips: the paying opponent held a made hand of two pair or better in %d of %d showdown big wins (%.0f%%); hero held two pair or better in %d (%.0f%%)." % (
    sum(1 for r in bw if r["payer"] in r.get("opp_cat", {}) and not (r["opp_cat"][r["payer"]].startswith(("High", "Pair"))) ), len(c and [1]*sum(c.values())),
    100 * sum(1 for r in bw if r["payer"] in r.get("opp_cat", {}) and not (r["opp_cat"][r["payer"]].startswith(("High", "Pair")))) / max(sum(c.values()), 1),
    sum(1 for r in bw if "hero_cat" in r and not r["hero_cat"].startswith(("High", "Pair"))), 100 * sum(1 for r in bw if "hero_cat" in r and not r["hero_cat"].startswith(("High", "Pair"))) / max(sum(c.values()), 1)))
(S2 / "results/autopsy/bigwin.md").write_text("\n".join(md)); print("\n".join(md))
