"""Step 7 (ranked situations) + all-in luck. Writes results/autopsy/situations.md"""
import pickle, json, sys, collections, statistics
sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
from lib import *
from stats import *
R = pickle.load(open(S2 / "results/autopsy/rows.pkl", "rb"))
rows = R["hero"]; EQ = pickle.load(open(S2 / "results/autopsy/eq.pkl", "rb"))
F = Frame(rows)
masks = {"ALL": F.sel(SC), "house": F.sel(HOUSE), "ref": F.sel(["reference_bots"])}
ia, ih, ir = F.boot_idx(masks["ALL"]), F.boot_idx(masks["house"]), F.boot_idx(masks["ref"])
def key(r):
    e = EQ.get((r["mid"], r["hand"]))
    if r["allin"] and r["showdown"] and not r["hero_folded"] and e is not None:
        return "ALL-IN SHOWDOWN, hero equity %s at its last chips (hindsight)" % ("<20%" if e < .2 else "20-55%" if e < .55 else "55-80%" if e < .8 else ">=80%")
    if r["role"] == "blind-only":
        return "blind-only, folded" if r["hero_folded"] else "blind-only, no fold (BB walk/check)"
    mo = r["moment"]
    street = mo["street"]; a = mo["role"]
    ai = " all-in" if r["allin"] else ""
    end = "-> hero folds later" if r["hero_folded"] else ("-> showdown" if r["showdown"] else "-> all others fold")
    return "%s: last chips %s %s%s %s" % (r["role"], street, a, ai, end)
V = F.vec(key, lambda r: r["net"]); Cn = F.vec(key, lambda r: 1)
ntot = lambda m: NOM * m.sum()
res = []
for k in V:
    v = V[k]
    a = per100(v, masks["ALL"]); lo, hi = ci(v, ia)
    h = per100(v, masks["house"]); hl, hh = ci(v, ih)
    f_ = per100(v, masks["ref"]); fl, fh = ci(v, ir)
    # diff house - ref bootstrap (independent)
    bd = (v[ih].sum(axis=1) / ih.shape[1] - v[ir].sum(axis=1) / ir.shape[1]) / BB / NOM * 100 if False else None
    mh = v[ih].sum(axis=1) / ih.shape[1] / BB / NOM * 100
    mr = v[ir].sum(axis=1) / ir.shape[1] / BB / NOM * 100
    d = mh - mr; dl, dh = np.percentile(d, [2.5, 97.5])
    fr = Cn[k][masks["ALL"]].sum() / ntot(masks["ALL"]) * 100
    fh_ = Cn[k][masks["house"]].sum() / ntot(masks["house"]) * 100; fr_ = Cn[k][masks["ref"]].sum() / ntot(masks["ref"]) * 100
    res.append({"k": k, "all": a, "lo": lo, "hi": hi, "house": h, "ref": f_, "hl": hl, "hh": hh, "rl": fl, "rh": fh, "d": h - f_, "dl": dl, "dh": dh, "freq": fr, "fh": fh_, "fr": fr_})
md = ["**Situation catalogue** (every hand falls in exactly one cell; value = BB per 100 nominal hands, so cells sum to the hero's total %.1f; frequency = hands per 100 nominal hands). Situations with < 0.15 hands/100 are not ranked.\n" % (sum(r["all"] for r in res))]
def line(r):
    sig = "yes" if (r["dl"] > 0 or r["dh"] < 0) else "no"
    return "| %s | %.1f (h %.1f / r %.1f) | %s | %s | %s | %.1f [%.1f, %.1f] %s |" % (r["k"], r["freq"], r["fh"], r["fr"], fmt(r["all"], r["lo"], r["hi"]), fmt(r["house"], r["hl"], r["hh"]), fmt(r["ref"], r["rl"], r["rh"]), r["d"], r["dl"], r["dh"], sig)
H = "| situation | freq /100h (house / ref) | BB/100 ALL [CI] | house [CI] | ref [CI] | house minus ref [CI] differs? |\n|---|---|---|---|---|---|"
rk = [r for r in res if r["freq"] >= 0.15]
md.append("**Five costliest** (excluding forced blind losses, reported below)\n"); md.append(H)
forced = [r for r in res if r["k"].startswith("blind-only")]
cost = sorted([r for r in rk if not r["k"].startswith("blind-only")], key=lambda r: r["all"])[:5]
earn = sorted([r for r in rk if not r["k"].startswith("blind-only")], key=lambda r: -r["all"])[:5]
for r in cost: md.append(line(r))
md.append("\n**Five most profitable**\n"); md.append(H)
for r in earn: md.append(line(r))
md.append("\n**Blind-only cells (forced)**\n"); md.append(H)
for r in forced: md.append(line(r))
md.append("\n**All cells with ((>= 0.15 hands/100))**, sorted by value\n"); md.append(H)
for r in sorted(rk, key=lambda r: r["all"]): md.append(line(r))
json.dump(res, open(S2 / "results/autopsy/situations.json", "w"), indent=1, default=float)

# ---- gross profit/loss in all-in pots and luck
md.append("\n## All-in pots\n")
def share_tbl(sc, name):
    rs = [r for r in rows if r["scen"] in sc]
    w = sum(r["net"] for r in rs if r["net"] > 0); l = -sum(r["net"] for r in rs if r["net"] < 0)
    wa = sum(r["net"] for r in rs if r["net"] > 0 and r["allin"]); la = -sum(r["net"] for r in rs if r["net"] < 0 and r["allin"])
    na = sum(r["net"] for r in rs if r["allin"])
    nm = max(len({r["mid"] for r in rs}), 1)
    return "| %s | %d | %.1f%% | %.1f%% | %.1f | %.1f | %.2f |" % (name, sum(r["allin"] for r in rs), 100 * wa / w, 100 * la / l, na / BB / nm / 4, (sum(r["net"] for r in rs) - na) / BB / nm / 4, sum(1 for r in rs if r["allin"]) / nm)
md.append("| set | all-in hands | share of gross winnings in all-in pots | share of gross losses in all-in pots | all-in net BB/100 | non-all-in net BB/100 | all-in hands per match |"); md.append("|---|---|---|---|---|---|---|")
for sc, name in ((SC, "ALL"), (HOUSE, "house"), (["reference_bots"], "ref")): md.append(share_tbl(sc, name))
# luck: all-in showdowns with eq
sd = [r for r in rows if r["allin"] and r["showdown"] and not r["hero_folded"] and (r["mid"], r["hand"]) in EQ]
for r in sd:
    e = EQ[(r["mid"], r["hand"])]
    risk = min(r["inv"], r["opp_inv_max"])                 # chips the hero can lose; any excess over the biggest opponent comes back
    r["exp_net"] = e * (risk + r["contested"] - r["inv"]) - risk
    r["luck"] = r["net"] - r["exp_net"]
Lk = F.vec(lambda r: "x" if "luck" in r else None, lambda r: r["luck"])["x"]; Ex = F.vec(lambda r: "x" if "exp_net" in r else None, lambda r: r["exp_net"])["x"]; Ac = F.vec(lambda r: "x" if "exp_net" in r else None, lambda r: r["net"])["x"]
md.append("\nAll-in showdowns with exact equity (n=%d): actual net %s BB/100, equity-expected net %s, luck (actual minus expected) %s. Expected net = equity x contested pot minus chips in (contested pot = hero's at-risk chips + sum over opponents of min(their chips, hero's chips); at-risk = min(hero chips, biggest opponent chips)); a main-pot approximation that ignores side-pot structure among several opponents." % (
    len(sd), fmt(per100(Ac, masks["ALL"]), *ci(Ac, ia)), fmt(per100(Ex, masks["ALL"]), *ci(Ex, ia)), fmt(per100(Lk, masks["ALL"]), *ci(Lk, ia))))
eb = collections.Counter(); ebn = collections.defaultdict(float)
for r in sd:
    e = EQ[(r["mid"], r["hand"])]
    b = "<20%" if e < .2 else "20-45%" if e < .45 else "45-55%" if e < .55 else "55-80%" if e < .8 else ">=80%"
    eb[b] += 1; ebn[b] += r["net"] / BB
md.append("\n| equity at last chips | all-in showdowns | per 100 nominal hands | net BB total | mean net BB |"); md.append("|---|---|---|---|---|")
nm = len(F.clusters) * NOM
for b in ["<20%", "20-45%", "45-55%", "55-80%", ">=80%"]:
    md.append("| %s | %d | %.2f | %.0f | %.1f |" % (b, eb[b], eb[b] / nm * 100, ebn[b], ebn[b] / max(eb[b], 1)))
(S2 / "results/autopsy/situations.md").write_text("\n".join(md))
print("\n".join(md))
