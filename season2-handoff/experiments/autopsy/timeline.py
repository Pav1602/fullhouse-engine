"""Steps 5 and 6: stack timeline, three-handed split, opponents' busts. Writes results/autopsy/timeline.md"""
import pickle, json, sys, collections, statistics
sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
from lib import *
from stats import *
R = pickle.load(open(S2 / "results/autopsy/rows.pkl", "rb"))
M = R["match"]; BU = R["bust"]; HR = R["hero"]
md = []
def stack_at(m, N):
    s = m["hero_stack_after"]
    if not s: return 10000
    return s[N - 1] if len(s) >= N else s[-1]
groups = {"house": [m for m in M if m["scen"] in HOUSE], "ref": [m for m in M if m["scen"] == "reference_bots"], "ALL": M}
md.append("**Hero stack after N hands** (chips; 0 = busted; stacks carry forward after the match ends). 10th/25th/50th/75th/90th percentile, mean, share busted, share above 10,000.\n")
md.append("| group | N | p10 | p25 | p50 | p75 | p90 | mean | busted | above start |"); md.append("|---|---|---|---|---|---|---|---|---|---|")
tl = {}
for g, ms in groups.items():
    for N in (50, 100, 200, 400):
        v = np.array([stack_at(m, N) for m in ms])
        q = np.percentile(v, [10, 25, 50, 75, 90])
        md.append("| %s (n=%d) | %d | %s | %.0f | %.0f%% | %.0f%% |" % (g, len(ms), N, " | ".join("%.0f" % x for x in q), v.mean(), 100 * (v == 0).mean(), 100 * (v > 10000).mean()))
        tl[(g, N)] = v
# three-handed
md.append("\n**Before and after the table first drops to three players** (first hand with <= 3 alive; hero chips counted only while hero is alive)\n")
md.append("| group | matches | reach 3 players | hero alive then | hero net before (BB/match) | after (BB/match) | BB/100 hands played before | after | hero top stack at end, of alive-at-3 |")
md.append("|---|---|---|---|---|---|---|---|---|")
for g, ms in groups.items():
    reach = [m for m in ms if m["first3"] is not None]
    alive3 = [m for m in reach if len(m["hero_stack_after"]) > m["first3"] and m["first3"] < len(m["hero_stack_after"])]
    # hero alive at hand first3 iff it has a stack entry for that hand index (rows exist for alive hands only)
    def split(m):
        f = m["first3"]; s = [10000] + m["hero_stack_after"]
        if f is None: return s[-1] - 10000, 0, len(s) - 1, 0
        # hero hands: entries are only for alive hands, indexed by order, map hand index -> entry via alive_ct length parity: hero is alive from hand 0 until bust
        k = min(f, len(s) - 1)
        return s[k] - 10000, s[-1] - s[k], k, len(s) - 1 - k
    bef = []; aft = []; hb = ha = 0
    for m in ms:
        b, a, nb, na = split(m); bef.append(b); aft.append(a); hb += nb; ha += na
    top = [m["top"] for m in alive3]
    md.append("| %s | %d | %d (%.0f%%) | %d | %.0f | %.0f | %.1f | %.1f | %s |" % (g, len(ms), len(reach), 100 * len(reach) / len(ms), len(alive3),
              sum(bef) / len(ms) / BB, sum(aft) / len(ms) / BB, sum(bef) / BB / max(hb, 1) * 100, sum(aft) / BB / max(ha, 1) * 100,
              ("%d of %d = %.0f%%" % (sum(top), len(top), 100 * sum(top) / max(len(top), 1))) if top else "-"))
# hero bust hand distribution
bh = [m["bust_hand"] for m in M if m["hero_bust"]]
md.append("\nHero busts in %d of %d matches (%.0f%%), mean hand %.0f, median %.0f. Hero alive at the end: %d; hero final stack above the start: %d." % (
    len(bh), len(M), 100 * len(bh) / len(M), statistics.fmean(bh), statistics.median(bh), sum(not m["hero_bust"] for m in M), sum(m["hero_final"] > 10000 for m in M)))
# among matches where hero reached 3 alive: of those, bust anyway later etc.
a3 = [m for m in M if m["first3"] is not None and len(m["hero_stack_after"]) > m["first3"]]
md.append("Hero alive at three players: %d matches; of these hero finishes with the largest stack in %d (%.0f%%), busts later in %d (%.0f%%)." % (
    len(a3), sum(m["top"] for m in a3), 100 * sum(m["top"] for m in a3) / max(len(a3), 1), sum(m["hero_bust"] for m in a3), 100 * sum(m["hero_bust"] for m in a3) / max(len(a3), 1)))

# ---- Step 6: opponents bust each other
md.append("\n## Opponents' busts (hands in which a non-hero bot loses its whole stack)\n")
nb = len(BU)
md.append("Busts: %d in %d matches (%.2f per match). Chips leaving busted opponents in those hands: %d BB-stacks total (%.0f BB)." % (nb, len(M), nb / len(M), nb, sum(b["S"] for b in BU) / BB))
def share(rs):
    S = sum(b["S"] for b in rs)
    h = sum(b["S"] * (b["hero_gain"] / b["gain_tot"] if b["gain_tot"] else 0) for b in rs)
    return h / S if S else float("nan"), S
def boot_share(rs, B=2000):
    cl = collections.defaultdict(lambda: [0.0, 0.0])
    for b in rs:
        c = cl[(b["scen"], b["seed"])]; c[0] += b["S"] * (b["hero_gain"] / b["gain_tot"] if b["gain_tot"] else 0); c[1] += b["S"]
    arr = np.array(list(cl.values())); rng = np.random.default_rng(7)
    ids = rng.integers(0, len(arr), (B, len(arr)))
    s = arr[ids][:, :, 0].sum(1) / arr[ids][:, :, 1].sum(1)
    return np.percentile(s, [2.5, 97.5])
md.append("\n**Share of busted opponents' chips captured by the hero** (each bust: the opponent's start-of-hand stack, split among the hand's winners in proportion to their net gain; hero share = hero gain / all winners' gains).\n")
md.append("| set | busts | chips (BB) | hero share [95% CI] | other opponents' share | hero in hand at the end | hero wins any of it |"); md.append("|---|---|---|---|---|---|---|")
for g, rs in (("ALL", BU), ("house", [b for b in BU if b["scen"] in HOUSE]), ("ref", [b for b in BU if b["scen"] == "reference_bots"])):
    s, S = share(rs); lo, hi = boot_share(rs)
    md.append("| %s | %d | %.0f | %.1f%% [%.1f, %.1f] | %.1f%% | %.0f%% | %.0f%% |" % (g, len(rs), S / BB, 100 * s, 100 * lo, 100 * hi, 100 * (1 - s),
              100 * sum(b["hero_in"] for b in rs) / len(rs), 100 * sum(b["hero_gain"] > 0 for b in rs) / len(rs)))
ba = [b for b in BU if b["hero_alive"]]
sa, Sa = share(ba); la, ha_ = boot_share(ba)
fair = sum(b["S"] / (b["np"] - 1) for b in ba) / Sa
md.append("\nWhen the hero is still alive (n=%d busts, %.0f BB): hero captures %.1f%% [%.1f, %.1f]; an equal split among the other seats would give %.1f%%." % (len(ba), Sa / BB, 100 * sa, 100 * la, 100 * ha_, 100 * fair))
md.append("\n**Busts by the type of the bot that busts**\n\n| bot type | busts | hero share of its chips |\n|---|---|---|")
ct = collections.defaultdict(list)
for b in BU: ct[b["type"]].append(b)
for k, rs in sorted(ct.items(), key=lambda x: -len(x[1])):
    s_, S_ = share(rs); md.append("| %s | %d | %.0f%% |" % (k, len(rs), 100 * s_))
# by hero involvement
md.append("\n**How opponents bust, by whether the hero is in the hand**\n")
md.append("| situation | busts | share | chips BB | hero share of those chips | mean players | all-in | preflop-ended | showdown |"); md.append("|---|---|---|---|---|---|---|---|---|")
def sit(b):
    if not b["hero_alive"]: return "hero already out"
    if b["hero_gain"] > 0: return "hero wins (part of) it"
    if b["hero_in"]: return "hero in at the end, loses too"
    return "hero folded / watching"
cs = collections.defaultdict(list)
for b in BU: cs[sit(b)].append(b)
for k, rs in sorted(cs.items(), key=lambda x: -len(x[1])):
    s, S = share(rs)
    md.append("| %s | %d | %.0f%% | %.0f | %.0f%% | %.1f | %.0f%% | %.0f%% | %.0f%% |" % (k, len(rs), 100 * len(rs) / nb, S / BB, 100 * s, statistics.fmean(b["np"] for b in rs),
              100 * sum(b["allin"] for b in rs) / len(rs), 100 * sum(b["end_street"] == "preflop" for b in rs) / len(rs), 100 * sum(b["showdown"] for b in rs) / len(rs)))
md.append("\n**Bust events by players at the table and street the betting ended**\n")
md.append("| players | busts | preflop | flop | turn | river |"); md.append("|---|---|---|---|---|---|")
for n in (6, 5, 4, 3, 2):
    rs = [b for b in BU if b["np"] == n]
    if rs: md.append("| %d | %d | %s |" % (n, len(rs), " | ".join(str(sum(b["end_street"] == st for b in rs)) for st in ("preflop", "flop", "turn", "river"))))
# big pots: hero involvement
md.append("\n**Big pots (final pot >= 50 BB): is the hero in them?**\n")
md.append("| set | big pots with hero dealt in | hero still in at the end | expected if hero were an average seat | hero put chips in beyond blinds | hero net in those pots (BB per 100 nominal hands) |"); md.append("|---|---|---|---|---|---|")
F = Frame(HR)
for g, sc in (("ALL", SC), ("house", HOUSE), ("ref", ["reference_bots"])):
    rs = [r for r in HR if r["pot"] >= 5000 and r["scen"] in sc]
    inn = sum(not r["hero_folded"] for r in rs)
    exp = statistics.fmean(r["n_live_end"] / r["np"] for r in rs)
    mk = F.sel(sc); v = F.vec(lambda r: "x" if r["pot"] >= 5000 else None, lambda r: r["net"])["x"]
    md.append("| %s | %d | %.0f%% | %.0f%% | %.0f%% | %.1f |" % (g, len(rs), 100 * inn / len(rs), 100 * exp, 100 * sum(r["vol"] > 0 for r in rs) / len(rs), per100(v, mk)))
(S2 / "results/autopsy/timeline.md").write_text("\n".join(md))
print("\n".join(md))
