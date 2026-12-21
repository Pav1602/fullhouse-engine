"""Step 2: chip-flow cells. Output markdown to results/autopsy/flow.md and json to flow.json."""
import pickle, json, sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
from lib import S2
from stats import *
R = pickle.load(open(S2 / "results/autopsy/rows.pkl", "rb"))
rows = R["hero"]
F = Frame(rows)
masks = {SHORT[s]: F.sel([s]) for s in SC}
masks["house"] = F.sel(HOUSE); masks["ALL"] = F.sel(SC)
idx_all = F.boot_idx(masks["ALL"])
cols = list(masks)

def pot_b(r):
    p = r["pot"]
    return "1 pot <10BB" if p < 1000 else ("2 pot 10-50BB" if p < 5000 else ("3 pot 50-150BB" if p < 15000 else "4 pot >150BB"))
def dims():
    return {
     "pot size x all-in": lambda r: pot_b(r) + (" all-in" if r["allin"] else " no all-in"),
     "street betting ended x showdown": lambda r: {"preflop": "1 preflop", "flop": "2 flop", "turn": "3 turn", "river": "4 river"}[r["end_street"]] + (" showdown" if r["showdown"] else " no showdown"),
     "hero role": lambda r: {"blind-only": "1 blind-only (no chips beyond blinds)", "aggressor": "2 last aggressor", "caller": "3 caller (put chips in, not last aggressor)"}[r["role"]] + (" - hero folded" if r["hero_folded"] else ""),
     "players at table": lambda r: "%d players" % r["np"],
    }
out = {}; md = []
nhands_all = {}
for dn, kf in dims().items():
    V = F.vec(kf, lambda r: r["net"]); Cn = F.vec(kf, lambda r: 1)
    md.append("\n**%s** (BB per 100 nominal hands; last columns: ALL with 95%% CI, hands per 100 nominal hands in ALL)\n" % dn)
    md.append("| cell | " + " | ".join(cols) + " | ALL 95% CI | freq/100h |")
    md.append("|---|" + "---|" * (len(cols) + 2))
    tot = {c: 0.0 for c in cols}; totv = 0
    for k in sorted(V):
        vals = [per100(V[k], masks[c]) for c in cols]
        for c, v in zip(cols, vals): tot[c] += v
        lo, hi = ci(V[k], idx_all)
        fr = Cn[k][masks["ALL"]].sum() / (NOM * masks["ALL"].sum()) * 100
        md.append("| %s | %s | %s | %.1f |" % (k, " | ".join("%.1f" % v for v in vals), fmt(vals[-1], lo, hi), fr))
        out.setdefault(dn, {})[k] = {"ALL": vals[-1], "lo": lo, "hi": hi, "freq": fr, **{c: v for c, v in zip(cols, vals)}}
    md.append("| **total** | %s | | |" % " | ".join("%.1f" % tot[c] for c in cols))
    out[dn]["_total"] = tot
# rate per hand played at each table size
md.append("\n**Hero rate per 100 hands played, by players at table** (ratio of totals; 95% CI bootstrap over seeds; hands = hands hero was dealt in)\n")
md.append("| players | hands (ALL) | ALL BB/100 played [CI] | house | ref | hero VPIP-ish: share of hands with chips beyond blinds |")
md.append("|---|---|---|---|---|---|")
V = F.vec(lambda r: r["np"], lambda r: r["net"]); Cn = F.vec(lambda r: r["np"], lambda r: 1); Vol = F.vec(lambda r: r["np"], lambda r: r["vol"] > 0)
rate = {}
for k in sorted(V, reverse=True):
    def rr(mask):
        return V[k][mask].sum() / 100 / max(Cn[k][mask].sum(), 1) * 100
    idx = idx_all
    bs = V[k][idx].sum(axis=1) / np.maximum(Cn[k][idx].sum(axis=1), 1) / 100 * 100
    lo, hi = np.percentile(bs, [2.5, 97.5])
    rate[k] = {"hands": int(Cn[k][masks["ALL"]].sum()), "rate": rr(masks["ALL"]), "lo": lo, "hi": hi, "house": rr(masks["house"]), "ref": rr(masks["ref"]),
               "vol": Vol[k][masks["ALL"]].sum() / Cn[k][masks["ALL"]].sum()}
    md.append("| %d | %d | %s | %.1f | %.1f | %.2f |" % (k, rate[k]["hands"], fmt(rate[k]["rate"], lo, hi), rate[k]["house"], rate[k]["ref"], rate[k]["vol"]))
out["rate_by_np"] = {str(k): v for k, v in rate.items()}
# sanity: total vs baseline subset
md.append("")
(S2 / "results/autopsy/flow.md").write_text("\n".join(md))
json.dump(out, open(S2 / "results/autopsy/flow.json", "w"), indent=1, default=float)
print("\n".join(md))
